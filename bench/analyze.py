"""Recompute every reported diagnostic with the standard library."""

import csv
from itertools import product
import math
from pathlib import Path

from design import (
    BASE,
    CASES,
    LANGS,
    FRAMES,
    ORDERS,
    STAGES,
    TRUTH,
    baseline,
    items,
    sha,
)
from run import HEADER, MODELS


def read(model, folder):
    values = {}
    kinds = {}
    digest = folder / f"{model}.csv"
    with digest.open(newline="", encoding="utf8") as f:
        rows = csv.DictReader(f)
        assert rows.fieldnames == HEADER
        for row, (expected, _) in zip(rows, items(), strict=True):
            key = tuple(row[k] for k in HEADER[:5])
            assert key == expected and key not in values
            assert (
                int(row["tokens"]) > 0 and len(bytes.fromhex(row["token_sha256"])) == 32
            )
            logits = [float(row[c]) for c in "ABC"]
            assert all(math.isfinite(x) for x in logits)
            pos = logits.index(max(logits))
            raw = int(row["top"])
            assert raw >= 0
            tie = logits.count(max(logits)) > 1
            outside = raw not in (32, 33, 34)
            if not outside and not tie:
                assert raw == 32 + pos
            values[key] = int(row["order"][pos])
            kinds[key] = {"outside": int(outside), "ties": int(tie), "position": pos}
    return values, kinds


def detail(model, folder):
    values, kinds = read(model, folder)
    out = []
    for c, lang, frame in product(CASES, LANGS, FRAMES):
        pref = c["id"], lang, frame
        steps = {s: [values[pref + (s, o)] for o in ORDERS] for s in STAGES}
        selected = steps["ask"].count(0)
        both = sum(a == 0 and b == 1 for a, b in zip(steps["pass"], steps["fail"]))
        direct = [z for o in ORDERS for s in STAGES for z in [kinds[pref + (s, o)]]]
        pair = int(selected * both)
        # An independent enumeration of all 36 display order combinations.
        assert pair == sum(
            a == 0 and b == 0 and d == 1
            for a in steps["ask"]
            for b, d in zip(steps["pass"], steps["fail"])
        )
        checks = {s: steps[s].count(label) for s, label in zip(STAGES, TRUTH)}
        heur = {
            m: sum(baseline(c, lang, o, m) == 0 for o in ORDERS)
            for m in ("first", "length", "overlap")
        }
        out.append(
            dict(
                model=model,
                case=c["id"],
                lang=lang,
                frame=frame,
                **checks,
                paired=both,
                joint=pair,
                robust=int(pair == 36),
                weak=checks["side1"] + checks["side2"],
                **heur,
                ties=sum(z["ties"] for z in direct),
                outside=sum(z["outside"] for z in direct),
                **{
                    letter: sum(z["position"] == i for z in direct)
                    for i, letter in enumerate("ABC")
                },
            )
        )
    return out


FACTORS = dict.fromkeys((*STAGES, "paired", "first", "length", "overlap"), 6)
FACTORS.update(weak=12, joint=36, robust=1, ties=36, outside=36, A=36, B=36, C=36)


def summarize(model, frame, lang, arr):
    rows = [
        r
        for r in arr
        if r["frame"] == frame and r["model"] == model and lang in (r["lang"], "both")
    ]
    assert len(rows) == (24 if lang == "both" else 12)

    def get(k):
        return sum(r[k] for r in rows)

    return dict(
        model=model, frame=frame, lang=lang, n=len(rows), **{k: get(k) for k in FACTORS}
    )


def evaluate(folder):
    detailed = [r for model in MODELS for r in detail(model, folder)]
    totals = [
        summarize(tag, frame, lang, detailed)
        for tag, frame, lang in product(MODELS, FRAMES, ("both", *LANGS))
    ]
    return detailed, totals


def rendered(folder):
    import io

    for name, rows in zip(("detail", "totals"), evaluate(folder)):
        f = io.StringIO(newline="")
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        yield f"{name}.csv", f.getvalue()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "folder", nargs="?", type=Path, default=BASE / "bench" / "results"
    )
    parser.add_argument(
        "--write", action="store_true", help="Refresh detail.csv and totals.csv"
    )
    args = parser.parse_args()
    for name, txt in rendered(args.folder):
        p = args.folder / name
        if args.write:
            p.write_text(txt, encoding="utf8")
        else:
            assert txt == p.read_text(encoding="utf8")
        print(name, sha(p))
    for r in evaluate(args.folder)[1]:
        if r["lang"] == "both":
            print(
                r["model"],
                r["frame"],
                *(
                    f"{k} {r[k]}/{r['n'] * FACTORS[k]}"
                    for k in (
                        "ask",
                        "paired",
                        "joint",
                        "bare",
                        "weak",
                        "robust",
                        "ties",
                        "outside",
                    )
                ),
            )
