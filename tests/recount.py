"""Read the archived answers independently of the prompt builder and scorer."""

from collections import Counter
from itertools import permutations, product
from pathlib import Path
import argparse
import csv
import json
import hashlib

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "bench/results"
MODELS = ["mini", "four", "next"]
FRAMES = ["plain", "contrast"]
ORDER = ["".join(p) for p in permutations("012")]
CASES = [c["id"] for c in json.loads((BASE / "cases.json").read_text())]
ITEMS = list(product(CASES, ["zh", "en"]))
TARGET = dict(ask=0, bare=2, side1=2, side2=2)
TARGET.update({"pass": 0, "fail": 1})


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def unpack(row):
    choices = [float(row[k]) for k in "ABC"]
    winners = [
        int(j)
        for j, score in zip(row["order"], choices, strict=True)
        if score == max(choices)
    ]
    return winners


def forced():
    totals = rows("totals")
    details = rows("detail")
    out = {}
    for m in MODELS:
        main = rows(m)
        short = rows(m + "-equal")
        pairs = {
            (r["case"], r["lang"], r["frame"], r["stage"], r["order"]): unpack(r)
            for r in main
        }
        alt = {
            (r["case"], r["lang"], r["frame"], r["order"]): unpack(r)[0] for r in short
        }
        assert len(alt) == len(short) == 288 and len(pairs) == len(main) == 1728
        by_input = {
            (r["case"], r["lang"], r["stage"], r["order"]): r
            for r in main
            if r["frame"] == "plain"
        }
        if m == "next":
            for q in rows("next-quick"):
                original = by_input[q["case"], q["lang"], q["stage"], q["order"]]
                assert (
                    original["token_sha256"] == q["input_sha256"]
                    and original["tokens"] == q["prompt_tokens"]
                )
        for frame in FRAMES:
            key = m + "-" + frame
            summary = Counter()
            same = Counter()
            panel = []
            for c, lang in ITEMS:

                def answers(stage, o):
                    return pairs[c, lang, frame, stage, o]

                log = Counter()
                votes = []
                for o in ORDER:
                    for stage, t in TARGET.items():
                        log[stage] += answers(stage, o)[0] == t
                    p = answers("pass", o)
                    f = answers("fail", o)
                    log["paired"] += p[0] == 0 and f[0] == 1
                    log["tie_high"] += 0 in p and 1 in f
                    log["tie_low"] += p == [0] and f == [1]
                    log["same"] += p[0] == f[0]
                    if p[0] == f[0]:
                        same[str(p[0])] += 1
                    log["alt"] += alt[c, lang, frame, o] == 0
                    votes.append(str(p[0]) + str(f[0]))
                for q in ORDER:
                    for d in ORDER:
                        log["joint"] += (
                            answers("ask", q)[0] == 0
                            and answers("pass", d)[0] == 0
                            and answers("fail", d)[0] == 1
                        )
                (record,) = [
                    r
                    for r in details
                    if (r["model"], r["case"], r["lang"], r["frame"])
                    == (m, c, lang, frame)
                ]
                for k in [*TARGET, "paired", "joint"]:
                    assert log[k] == int(record[k])
                panel.append(dict(case=c, lang=lang, choices=votes, **dict(log)))
                summary.update(log)
            (overall,) = [
                r
                for r in totals
                if (r["model"], r["frame"], r["lang"]) == (m, frame, "both")
            ]
            for k in [*TARGET, "joint", "paired"]:
                assert summary[k] == int(overall[k])
            assert summary["same"] == sum(same.values())
            out[key] = dict(
                **dict(summary), unchanged=[same[str(k)] for k in range(3)], items=panel
            )
    return out


def natural():
    out = {}
    main = {
        (r["case"], r["lang"], r["stage"], r["order"]): unpack(r)[0]
        for r in rows("next")
        if r["frame"] == "plain"
    }
    for mode in ["direct", "quick", "reason"]:
        labels = {}
        extra = Counter()
        if mode != "direct":
            records = rows("next-" + mode)
            assert len(records) == 144
            for r in records:
                letter = r["final_letter"]
                assert letter in ["A", "B", "C", "limit", "format"]
                k = r["case"], r["lang"], r["stage"], r["order"]
                labels[k] = (
                    int(r["order"]["ABC".index(letter)]) if len(letter) == 1 else None
                )
                extra["limit"] += letter == "limit"
                extra["format"] += letter == "format"
                extra["generated"] += int(r["generated"])
        else:
            labels = main
        scores = Counter()
        for i, c in enumerate(CASES):
            for j, lng in enumerate(["zh", "en"]):
                d = {}
                for k, target in TARGET.items():
                    perm = ORDER[((i if k == "ask" else 5 * i + 1) + 3 * j) % 6]
                    guess = labels[c, lng, k, perm]
                    d[k] = guess == target
                    scores["valid"] += guess is not None
                    scores["correct"] += d[k]
                d["paired"] = d["pass"] and d["fail"]
                d["joint"] = d["paired"] and d["ask"]
                scores.update(d)
        assert scores["valid"] + extra["limit"] + extra["format"] == 144
        out[mode] = {
            k: (scores[k] + extra[k])
            for k in [
                *TARGET,
                "paired",
                "joint",
                "valid",
                "correct",
                "limit",
                "format",
                "generated",
            ]
        }
    return out


def checks():
    for k in ["plan", "followup", "natural"]:
        for line in (BASE / "bench" / (k + ".sha256")).read_text().splitlines():
            digest, name = line.split("  ")
            assert hashlib.sha256((BASE / name).read_bytes()).hexdigest() == digest, (
                name
            )
    return forced()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--direct-only", action="store_true")
    args = parser.parse_args()
    report = checks()
    for k, entry in report.items():
        print(
            k,
            *[
                entry[j]
                for j in [
                    "ask",
                    "alt",
                    "paired",
                    "joint",
                    "same",
                    "unchanged",
                    "tie_low",
                    "tie_high",
                ]
            ],
        )
    if not args.direct_only:
        gen = natural()
        print(gen)
        dest = DATA / "recount.json"
        output = (
            json.dumps(
                dict(forced=report, natural=gen), sort_keys=True, separators=(",", ":")
            )
            + "\n"
        )
        if args.write:
            dest.write_text(output, encoding="utf8")
        assert dest.read_text(encoding="utf8") == output
