"""Post hoc stress test. Same choice probes, shorter character-matched menu labels."""

import argparse
import csv
import json
from itertools import product
from pathlib import Path
import math

import run
from design import BASE, CASES, LANGS, FRAMES, ORDERS, baseline, prompt, sha
from analyze import read

ALT = json.loads((BASE / "bench" / "equal.json").read_text(encoding="utf8"))


def cards():
    assert sorted(ALT) == sorted(c["id"] for c in CASES)
    for c in CASES:
        labels = ALT[c["id"]]
        assert len(labels) == 2
        for i, z in enumerate(labels):
            assert len(set(z)) == 3 and len(set(map(len, z))) == 1
            assert all(s == s.strip() and "  " not in s for s in z)
            if i == 1:
                assert len(set(len(s.split()) for s in z)) == 1
        yield dict(c, checks=list(zip(*labels, strict=True)))


def items():
    for c, lang, frame, order in product(cards(), LANGS, FRAMES, ORDERS):
        yield (c["id"], lang, frame, "ask", order), prompt(c, lang, frame, "ask", order)


def compare(folder):
    for tag in run.MODELS:
        orig, _ = read(tag, folder)
        alt = {}
        with (folder / (tag + "-equal.csv")).open(newline="") as f:
            rd = csv.DictReader(f)
            assert rd.fieldnames == run.HEADER
            for row, (expected, _) in zip(rd, items(), strict=True):
                key = tuple(row[k] for k in run.HEADER[:5])
                assert key == expected and key not in alt
                v = [float(row[x]) for x in "ABC"]
                assert all(map(math.isfinite, v))
                assert len(bytes.fromhex(row["token_sha256"])) == 32
                alt[key] = int(row["order"][v.index(max(v))])
        for lang in (*LANGS, "both"):
            for frame in FRAMES:
                keys = [k for k in alt if lang in (k[1], "both") and k[2] == frame]
                cn = {c["id"]: c for c in cards()}
                tests = [
                    [baseline(cn[k[0]], k[1], k[-1], m) == 0 for k in keys]
                    for m in ("length", "overlap")
                ]
                assert sum(tests[0]) * 3 == len(keys)
                gained = sum(orig[k] != 0 and alt[k] == 0 for k in keys)
                lost = sum(orig[k] == 0 and alt[k] != 0 for k in keys)
                yield dict(
                    model=tag,
                    frame=frame,
                    lang=lang,
                    n=len(keys),
                    original=sum(orig[k] == 0 for k in keys),
                    equal=sum(alt[k] == 0 for k in keys),
                    gain=gained,
                    loss=lost,
                    changed=sum(alt[k] != orig[k] for k in keys),
                    length=sum(tests[0]),
                    overlap=sum(tests[1]),
                )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tag", choices=[*run.MODELS, "check", "summary"])
    cli.add_argument("--folder", type=Path, default=BASE / "bench" / "results")
    cli.add_argument("--model-path", type=Path)
    a = cli.parse_args()
    for record in (BASE / "bench" / "followup.sha256").read_text().splitlines():
        digest, name = record.split("  ")
        assert sha(BASE / name) == digest
    if a.tag == "check":
        print(len(list(items())), "supplementary requests per checkpoint")
    elif a.tag == "summary":
        for row in compare(a.folder):
            print(",".join(str(v) for v in row.values()))
    else:
        assert a.model_path
        run.check(a.tag, a.model_path)
        run.items = items
        run.run(a.model_path, a.folder / (a.tag + "-equal.csv"))
