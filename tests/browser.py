"""Offline acceptance checks with local Chromium or Chrome. Run from a source checkout."""

from pathlib import Path
from collections import Counter
from itertools import product
import argparse
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.layout import path, deck, SITE  # noqa: E402
from src.teach import paired  # noqa: E402


def fits(pg):
    return pg.evaluate("""() => {
      const bad=[...document.querySelectorAll('h1,h2,header,main,.world,.option,.plot,.askbox,.exercise,td,th,.sheetpage,.sheet, .kit-controls, .scan')]
        .filter(n=>n.offsetWidth>0&&n.scrollWidth>n.clientWidth+3);
      return [document.documentElement.scrollWidth-innerWidth,bad.map(x=>x.className||x.tagName).slice(0,5)]
    }""")


def check_layout(pg):
    px, bad = fits(pg)
    assert px <= 1 and not bad, (pg.url, pg.viewport_size, px, bad)


def game(pg, i, n, group, weak, w=390):
    c = deck(i)[n]
    menu, v, seeds = paired(n)
    truth = v ^ group
    loc = (
        (ROOT / path(i, c["id"]) / "index.html").as_uri()
        + "?round="
        + str(seeds[group])
    )
    pg.set_viewport_size({"width": w, "height": 821})
    pg.goto(loc)
    assert pg.title().startswith(c["title"])
    assert (
        pg.locator("#poster").get_attribute("href")
        == SITE + path(i, c["id"]) + "pair.png"
    )
    assert pg.locator(".menu .option>span:first-of-type").all_text_contents() == [
        c["choices"][p] for p in menu
    ]
    assert pg.locator(".locale").get_attribute("href") == SITE + path(
        1 - i, c["id"]
    ) + "?round=" + str(seeds[group])
    check_layout(pg)
    pg.keyboard.press(str(menu.index(weak) + 1))
    assert c["answers"][weak][truth] in pg.locator(".sheet").text_content()
    check_layout(pg)
    pg.keyboard.press(str(3 if weak else truth + 1))
    assert pg.locator("#tally").text_content() == str(1 if weak else 2)
    assert pg.locator(".world h3").all_text_contents() == [
        c["results"][truth],
        c["results"][1 - truth],
    ]
    assert pg.locator(".world .plot").count() == 2
    check_layout(pg)
    pg.locator("[data-act=practice]").click()
    pg.keyboard.press(str(menu.index(0) + 1))
    pg.keyboard.press(str(2 - truth))
    assert pg.locator("#tally").text_content() == str(1 if weak else 2)
    assert pg.locator(".points strong").text_content() == "1"
    pg.locator("#balance").click()
    assert pg.locator("#results").is_visible()
    pg.keyboard.press("Escape")


def offline_round(pg, i):
    pg.set_viewport_size({"width": 1280, "height": 922})
    pg.goto((ROOT / path(i) / "index.html").as_uri())
    pg.locator("#how").click()
    assert pg.locator("#help").is_visible()
    pg.keyboard.press("Escape")
    for j, c in enumerate(deck(i)):
        assert pg.locator("h1").text_content() == c["title"]
        assert (
            pg.locator("#poster").get_attribute("href")
            == SITE + path(i, c["id"]) + "pair.png"
        )
        pg.keyboard.press("1")
        pg.keyboard.press("3")
        assert pg.locator(".solved").count() == j + 1
        pg.locator(".askbox [data-act=continue]").click()
    assert pg.locator("#results").is_visible()
    assert pg.locator("#tally").text_content() == "12"
    pg.once("dialog", lambda d: d.accept())
    pg.locator("[data-act=refresh]").click()
    assert pg.locator("#tally").text_content() == "0"
    assert pg.locator(".case-title").text_content() == deck(i)[0]["title"]
    pg.locator("[data-case='7']").click()
    assert pg.locator(".case-title").text_content() == deck(i)[7]["title"]


def classroom(pg, i):
    pg.goto((ROOT / path(i, "class") / "index.html").as_uri())
    assert pg.locator(".student:visible").count() == 12
    assert pg.locator(".instructor:visible").count() == 0
    pg.locator(".posters summary").click()
    assert pg.locator(".posters a:visible").count() == 12
    assert pg.locator(".posters a").evaluate_all("els=>els.map(e=>e.href)") == [
        (ROOT / path(i, c["id"]) / "pair.png").as_uri() for c in deck(i)
    ]
    for w in [320, 375, 690, 1024, 1440]:
        pg.set_viewport_size({"width": w, "height": 870})
        check_layout(pg)
    for n, c in enumerate(deck(i)):
        pg.select_option("#pickcase", str(n + 1))
        menu, a, seeds = paired(n)
        assert pg.locator(".student:visible").count() == 1
        assert pg.locator(".codes:visible a").evaluate_all(
            "els=>els.map(e=>e.href)"
        ) == [SITE + path(i, c["id"]) + "?round=" + str(s) for s in seeds]
        pg.select_option("#kind", "both")
        assert pg.locator(".instructor:visible").count() == 1
        assert c["math"][a] in pg.locator(".work:visible p").first.text_content()
        assert c["q"][0] in pg.locator(".instructor:visible h2").text_content()
        pg.select_option("#kind", "student")


def noscript(pg):
    for i in (0, 1):
        for c in deck(i):
            pg.goto((ROOT / path(i, c["id"]) / "index.html").as_uri())
            assert pg.locator("h1").text_content() == c["title"]
            pg.locator("summary").first.click()
            assert pg.locator(".world:visible").count() == 2
            assert c["math"][0] in pg.locator(".plain-solution").inner_text()
            check_layout(pg)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--channel")
    args = cli.parse_args()
    cnt = Counter((paired(j)[0].index(0), paired(j)[1]) for j in range(12))
    assert len(cnt) == 6 and set(cnt.values()) == {2}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel, headless=True)
        errs = []

        def open_page(scripts):
            pg = browser.new_page(
                viewport={"width": 360, "height": 842}, java_script_enabled=scripts
            )
            pg.set_default_timeout(3000)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on(
                "request",
                lambda r: errs.append(r.url) if r.url.startswith("http") else None,
            )
            return pg

        p0 = open_page(False)
        noscript(p0)
        p0.close()
        print("24 script-free pages passed", flush=True)
        pg = open_page(True)
        for lang in (0, 1):
            classroom(pg, lang)
            offline_round(pg, lang)
            for n, group in product(range(12), range(2)):
                game(pg, lang, n, group, 0, (320, 390, 768, 980, 1440)[n % 5])
                game(pg, lang, n, group, 1 + group, 375)
            print("Edition", lang, "passed", flush=True)
        browser.close()
        assert not errs, errs[:5]
        print(
            "48 classroom links × two checks, both offline rounds, score retention and no external requests."
        )
