"""Small, audit-friendly data for the read-only study and the local scorer."""

from __future__ import annotations

import csv
import json
import sys
from itertools import permutations

from .layout import BASE, RAW, path
from .words import NAMES

BENCH = BASE / "bench"
OBS = BENCH / "results"
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))
from portable import bank, dump, score, STATES, STAGES  # noqa: E402
from sample import results  # noqa: E402

MODELS = {"mini": "Qwen3 · 0.6B", "four": "Qwen3 · 4B", "next": "Qwen3.5 · 4B"}
FRAMES = ["plain", "contrast"]
LANGS = ["zh", "en"]
ORDER = ["".join(p) for p in permutations("012")]


def readrows(name):
    with (OBS / (name + ".csv")).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def subset():
    full = json.loads((OBS / "recount.json").read_text(encoding="utf8"))
    rows = readrows("totals")
    for m in MODELS:
        for frame in FRAMES:
            r = full["forced"][m + "-" + frame]
            (row,) = [
                x
                for x in rows
                if x["model"] == m and x["lang"] == "both" and x["frame"] == frame
            ]
            for field in [
                "joint",
                "ask",
                "paired",
                "pass",
                "fail",
                "bare",
                "side1",
                "side2",
            ]:
                assert r[field] == int(row[field])
            for field in ["ties", "outside", "first", "length", "overlap", "robust"]:
                r[field] = int(row[field])
            assert len(r["items"]) == 24
            assert r["paired"] == sum(
                s == "01" for it in r["items"] for s in it["choices"]
            )
    return full


def labels(taskmap, rows):
    index = {
        (r["case"], r["lang"], r["stage"], r["order"]): r["final_letter"] for r in rows
    }
    assert len(index) == len(rows) == len(taskmap) == 144
    answers = {
        key: index[v["case"], v["lang"], v["stage"], v["order"]]
        for key, v in taskmap.items()
    }
    assert all(a in STATES for a in answers.values())
    return answers


def study(i, require_sampling=True):
    data = subset()
    tasks = bank()
    assert dump("requests").encode() == (BENCH / "requests.jsonl").read_bytes()
    assert dump("example").encode() == (BENCH / "example.jsonl").read_bytes()
    fixtures = {}
    sample = []
    for mode in ("quick", "reason"):
        key = "next-" + mode
        fixtures[key] = labels(tasks, readrows(key))
        r = score(fixtures[key])["total"]
        assert all(
            v == r[k] for k, v in data["natural"][mode].items() if k != "generated"
        )
    for mode in ("quick", "reason"):
        key = "sample-" + mode
        src = OBS / (key + ".csv")
        if not require_sampling and not src.exists():
            continue
        runs = list(results(mode, src))
        fixtures[key] = labels(tasks, readrows(key))
        r = score(fixtures[key])["total"]
        assert all(
            v == r[k] for k, v in runs[-1].items() if k not in ("tokens", "mode", "cap")
        )
        sample.extend(runs)
    cards = [
        dict(
            id=c["id"],
            name=NAMES[c["id"]][i],
            link="../../" + path(i, c["id"]) + "index.html",
        )
        for c in RAW
    ]
    return dict(
        cards=cards,
        orders=ORDER,
        frames=FRAMES,
        models=MODELS,
        types=STAGES,
        tasks=tasks,
        fixtures=fixtures,
        sampling=sample,
        **data,
    )
