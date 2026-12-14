"""Exercise all six settings, label and prompt exports and scoring, fully offline."""

from __future__ import annotations
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
import portable  # noqa: E402


def validate(g, path, tmp):
    g.set_default_timeout(4000)
    g.goto(path.as_uri())
    L = g.locator

    def read(name):
        return L("#" + name).inner_text()

    def dims():
        for w in [320, 375, 425, 540, 767, 890, 1170, 1440]:
            g.set_viewport_size({"width": w, "height": 840})
            assert g.evaluate("document.documentElement.scrollWidth") <= w, w

    def download(button, out):
        with g.expect_download() as dl:
            L("#" + button).click()
        assert dl.value.suggested_filename == out
        p = tmp / out
        dl.value.save_as(p)
        return p.read_bytes()

    def give(k, raw):
        L("#file-" + k).set_input_files(
            dict(
                name="ignore-the-name.jsonl",
                mimeType="application/x-ndjson",
                buffer=raw,
            )
        )

    def none():
        expect(L("#scores")).to_be_hidden()
        assert L("#exportScores").is_disabled()
        assert not L("#rrows").text_content() and not L("#prompts").text_content()

    dims()
    assert read("samecount") == "131" and read("npaired") == "2"
    L("#caseslist summary").click()
    data = json.loads(L("#labdata").text_content())
    expect(L("#bargraph i")).to_have_count(144)
    for m in ["next", "four", "mini"]:
        for mode in ["plain", "contrast"]:
            L("[data-model=" + m + "]").click()
            L("[data-frame=" + mode + "]").click()
            s = data["forced"][m + "-" + mode]
            assert read("nask") == f"{s['ask']} / 144"
            assert read("njoint") == f"{s['joint']} / 864"
            assert read("npaired") == str(s["paired"])
            assert L("#casegrid a").count() == 12 and L(".cgbar").count() == 24
            assert L(".cgbar>.ok").count() == L("#bargraph>.ok").count() == s["paired"]
            assert (
                L(".cgbar>.miss").count() == L("#bargraph>.miss").count() == s["same"]
            )
    dims()
    L("#schema summary").click()
    assert (
        download("exportJobs", "requests.jsonl") == portable.dump("requests").encode()
    )
    example = download("format", "example.jsonl")
    assert example == portable.dump("example").encode()
    for source, labels in data["fixtures"].items():
        L("#preset-a").select_option(source)
        assert L("#preset-a").input_value() == source
        result = portable.score(labels)["total"]
        assert L(".scard .highlight").inner_text() == f"{result['joint']} / 24"
        assert L(".scard dd").all_inner_texts() == [
            f"{result[k]} / {144 if k in ('correct', 'valid') else 24}"
            for k in ("ask", "paired", "all", "bare", "stuck", "correct", "valid")
        ]
    L("#preset-a").select_option("")
    none()
    L("#example").click()
    if "sample-reason" in data["fixtures"]:
        expected = portable.score(data["fixtures"]["sample-reason"])
        actual = json.loads(download("exportScores", "scores.json"))
        assert actual["second"] == expected
        L("#clear-b").click()
        assert L("#preset-b").input_value() == ""
    origin = portable.score(portable.read_answers(tmp / "example.jsonl"))
    single = json.loads(download("exportScores", "scores.json"))
    assert single == origin and single["total"]["joint"] == 1
    perfect = {key: t["right"] for key, t in portable.bank().items()}
    target = portable.score(perfect)
    encoded = "\n".join(
        json.dumps({"id": k, "answer": v}) for k, v in perfect.items()
    ).encode()
    give("b", encoded)
    expect(L(".scard")).to_have_count(2)
    doc = json.loads(download("exportScores", "scores.json"))
    assert doc == dict(
        first=origin, second=target, changes=portable.compare(origin, target)
    )
    assert doc["changes"]["joint"]["gained"] and not doc["changes"]["joint"]["lost"]
    assert "ignore-the-name" not in L("body").text_content()
    L("#swings details").nth(2).locator("summary").click()
    L("#swings details").nth(2).locator("button").first.click()
    assert L("#taskid").is_visible()
    for c in data["cards"]:
        for lg in ["zh", "en"]:
            L("#taskid").select_option(c["id"] + "/" + lg)
            assert (
                L("#prompts details").count() == 6
                and L("#prompts summary .good").count() >= 6
            )
            ps = [
                data["tasks"][k]
                for k in data["tasks"]
                if data["tasks"][k]["case"] == c["id"]
                and data["tasks"][k]["lang"] == lg
            ]
            assert sorted(p["prompt"] for p in ps) == sorted(
                L("#prompts pre").all_text_contents()
            )
    L("#prompts summary").nth(2).click()
    dims()
    for invalid in [
        b"{}",
        b"",
        b"\xff",
        example + example,
        example + b'{"id":0}',
        b" " * 131073,
        b'{"id":"x","answer":"<div>"}',
    ]:
        give("a", invalid)
        expect(L("#scoreError")).to_be_visible()
        none()
        L("#clear-a").click()
        expect(L("#scores")).to_be_visible()
        assert L(".scard .highlight").inner_text() == "24 / 24"
        expect(L("#exportScores")).to_be_enabled()
    assert json.loads(download("exportScores", "scores.json")) == target
    give("a", example.splitlines()[0])
    expect(L(".scard")).to_have_count(2)
    assert L("#rcontext.bad").is_visible() and "143" in read("rcontext")
    assert (
        json.loads(download("exportScores", "scores.json"))["first"]["total"]["missing"]
        == 143
    )
    L("#clear-b").click()
    L("#clear-a").click()
    none()
    assert not L("#file-a").input_value() and not L("#file-b").input_value()
    assert g.evaluate(
        "new Set(Array.from(document.querySelectorAll('[id]'),e=>e.id)).size===document.querySelectorAll('[id]').length"
    )


def run():
    cli = argparse.ArgumentParser()
    cli.add_argument("--channel")
    args = cli.parse_args()
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        br = pw.chromium.launch(channel=args.channel)
        for lang in ("zh", "en"):
            g = br.new_page(accept_downloads=True, offline=True)
            issues = []
            g.on("pageerror", lambda e: issues.append(str(e)))
            g.on(
                "request",
                lambda r: (
                    issues.append("Network access")
                    if r.url.startswith(("http:", "https:"))
                    else None
                ),
            )
            g.on(
                "console",
                lambda m: issues.append(m.text) if m.type == "error" else None,
            )
            path = ROOT / lang / "lab" / "index.html"
            validate(g, path, Path(tmp))
            assert not issues, issues[:3]
            g.close()
            page = br.new_page(offline=True, java_script_enabled=False)
            page.goto(path.as_uri())
            assert page.locator("table").count() == 2
            assert page.locator("#order tbody tr").count() == 6
            assert page.locator("#budget tbody tr").count() == 7
            page.close()
            print(
                lang,
                "passed at eight widths. Exports, six settings, all 144 prompts and invalid files.",
            )
        br.close()


if __name__ == "__main__":
    run()
