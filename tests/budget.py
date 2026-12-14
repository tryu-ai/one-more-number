"""Recount the sampled runs from the fixed input order, independent of the MLX code.

No model downloads or inference. Verify metadata and the strict recorded final
labels. Free-form output is not stored and cannot be re-parsed after a run.
"""

import csv
from pathlib import Path
from itertools import permutations, product
from hashlib import sha256
from collections import Counter
import json
import argparse

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "bench" / "results"
CASES = [v["id"] for v in json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))]
ORDER = ["".join(s) for s in permutations("012")]
KINDS = ["ask", "bare", "pass", "fail", "side1", "side2"]
TRUE = [0, 2, 0, 1, 2, 2]
FINAL = ["A", "B", "C"]
KEYS = list(product(CASES, ["zh", "en"], KINDS))


def read(p):
    with p.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 144
    return rows


def tally(mode, folder, cap):
    rows = read(folder / ("sample-" + mode + ".csv"))
    reference = read(DATA / ("next-" + mode + ".csv"))
    stats = Counter(
        dict.fromkeys(
            [
                "format",
                "valid",
                "correct",
                "limit",
                "tokens",
                "paired",
                "joint",
                *KINDS,
            ],
            0,
        )
    )
    passed = {}
    for j, (r, g, (name, language, kind)) in enumerate(
        zip(rows, reference, KEYS, strict=True)
    ):
        assert r["mode"] == mode
        assert {k: r[k] for k in list(g)[:7]} == {k: g[k] for k in list(g)[:7]}
        assert list(r) == list(g) + ["seed"]
        assert (name, language, kind) == tuple(r[k] for k in ("case", "lang", "stage"))
        assert int(r["seed"]) == 810001 + j
        code = CASES.index(name)
        ordering = ORDER[
            ((code if kind == "ask" else 5 * code + 1) + 3 * (language == "en")) % 6
        ]
        assert ordering == r["order"]
        expect = FINAL[ordering.index(str(TRUE[KINDS.index(kind)]))]
        n = int(r["generated"])
        assert 1 <= n <= 32768
        state = r["final_letter"]
        assert r["stop"] in ("stop", "length") and (r["stop"] == "length") == (
            state == "limit"
        )
        assert state in [*FINAL, "format", "limit"]
        if n > cap:
            state = "limit"
        stats["valid" if state in FINAL else state] += 1
        stats["tokens"] += min(cap, n)
        correct = state == expect
        stats["correct"] += int(correct)
        stats[kind] += int(correct)
        passed[name, language, kind] = correct
    for c, lang in product(CASES, ["zh", "en"]):
        ok = passed[c, lang, "pass"] and passed[c, lang, "fail"]
        stats["paired"] += int(ok)
        stats["joint"] += int(ok and passed[c, lang, "ask"])
    assert stats["valid"] + stats["format"] + stats["limit"] == 144
    return dict(mode=mode, cap=cap, **dict(stats))


def audit(folder):
    for stub in ("plan", "followup", "sampling", "natural"):
        for v in (ROOT / "bench" / (stub + ".sha256")).read_text().splitlines():
            dig, f = v.split("  ")
            assert sha256((ROOT / f).read_bytes()).hexdigest() == dig
    result = [
        tally(m, folder, n)
        for m, b in [("quick", 96), ("reason", 1536)]
        for n in (b, 32768)
    ]
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path, default=DATA)
    p.add_argument("--check", type=Path, default=DATA / "sampling.json")
    args = p.parse_args()
    result = audit(args.folder)
    assert result == json.loads(args.check.read_text(encoding="utf8"))
    print("Checked 288 sampled responses and two shorter readouts.")
