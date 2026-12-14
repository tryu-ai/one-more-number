"""Reconstruct the observed halves from published files. No access to other paths."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).parent
SOURCES = json.loads((HERE / "sources.json").read_text())
ORG = "https://raw.githubusercontent.com/tryu-ai/"


def get(key, root=None):
    rev, n, h = SOURCES[key]
    repo, path = key.split("/", 1)
    if root is not None:
        data = (root / key).read_bytes()
    else:
        with urlopen(ORG + repo + "/" + rev + "/" + path, timeout=40) as f:
            data = f.read(n + 1)
    assert len(data) == n and hashlib.sha256(data).hexdigest() == h, key
    return data


def compact(records):
    parts = defaultdict(lambda: ([], []))
    for r in records:
        i = int(r["outcome"] != "successful")
        parts[(r["task"], r["policy"])][i].append(r["interleave"])
    pairs = [group for _, group in sorted(parts.items()) if min(map(len, group)) >= 5]
    vals = sorted(set(v for group in pairs for part in group for v in part))
    ranks = {v: i + 1 for i, v in enumerate(vals)}
    return [[[ranks[v] for v in part] for part in group] for group in pairs]


def verify(files):
    def read(key):
        return list(csv.DictReader(io.StringIO(files[key].decode("utf8"))))

    (both,) = [
        r
        for r in read("same-call/comparisons.csv")
        if (r["level"], r["left"], r["right"]) == ("overall", "Ava Zero", "phonic-1.1")
    ]
    assert [int(both[k]) for k in ("slots", "T_PP", "T_PF", "T_FP", "T_FF")] == [
        900,
        719,
        67,
        67,
        47,
    ]
    tests = json.loads(files["twinclick/results/score.json"])["phases"]["holdout"][
        "new-subtitle"
    ]
    assert (tests["observations"], tests["counts"]["hit"]) == (48, 43)
    assert tests["by_layout"] == dict(books=10, desk=11, music=11, photo=11)
    base = "robot-data-planner/"
    assert [
        (v["site"], v["collector"], int(v["units"])) for v in read(base + "tiny.csv")
    ] == [("S1", "C1", 20), ("S2", "C1", 20), ("S3", "C2", 20), ("S3", "C3", 20)]
    days = read(base + "terms/example.csv")
    assert [int(d["old_min"]) * 40 // 60 for d in days] == [
        1920,
        1840,
        1680,
        1760,
        1520,
        1360,
    ]
    assert [int(d["paid_min"]) * 24 // 60 for d in days] == [1440] * 6
    from decimal import Decimal

    for suffix, mid in zip("ab", ["T2", "T4"]):
        p = [
            r
            for r in read("same-total/example-" + suffix + ".csv")
            if r["automatic_payout_id"] == "P1"
        ]
        assert [
            (r["currency"], r["balance_transaction_id"], Decimal(r["net"]) * 100)
            for r in p
        ] == [("usd", "T1", 7250), ("usd", mid, 2400), ("usd", "T3", -400)]
    kits = read("robot-queue-replay/deadline/data/kits.csv")
    ok = [r for r in kits if int(r["failure_step"]) == 0]
    late = [r for r in ok if int(r["finish_ms"]) > int(r["allow_ms"])]
    assert (
        len(kits),
        len(ok),
        len(late),
        sum(int(r["start_ms"]) > int(r["allow_ms"]) for r in late),
    ) == (1038, 1030, 190, 144)
    db = read("robot-shiftmix/data/armnet.csv")
    for name, counts in (("π0.5", [14, 13]), ("GR00T N1.7", [18, 8])):
        for k, u in zip(["ring", "stack"], counts):
            (s,) = [r for r in db if r["task"] == k and r["policy"] == name]
            assert (
                int(s["clean"]) == u
                and sum(int(s[q]) for q in ["clean", "partial", "failed"]) == 30
            )
    rows = json.loads(files["where-to-contribute/cohorts.json"])
    (r,) = [
        v
        for v in rows
        if v["repo"] == "openai/openai-agents-python"
        and v["window"] == ["2026-10-12", "2026-11-08"]
    ]
    samples = [t for t in r["counts"] if t[:2] == ["outside", 0]]
    assert sum(x[-1] for x in samples) == 142
    assert min(v[3] for v in samples) >= 0
    assert [sum(t[i] * t[-1] for t in samples) for i in (3, 4, 5)] == [137, 139, 139]
    ranks = compact(json.loads(files["first-three/results/forecasts.json"]))
    assert len(ranks) == 51 and [sum(len(v[i]) for v in ranks) for i in (0, 1)] == [
        648,
        1196,
    ]
    return ranks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--root",
        type=Path,
        help="Directory of public repository copies, named by repository",
    )
    group.add_argument(
        "--fetch", action="store_true", help="Download the ten pinned public inputs"
    )
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with ThreadPoolExecutor(3) as pool:
        files = dict(zip(SOURCES, pool.map(lambda key: get(key, args.root), SOURCES)))
    ranks = verify(files)
    p = HERE / "ranks.json"
    if args.write:
        p.write_text(json.dumps(ranks, separators=(",", ":")) + "\n")
    assert ranks == json.loads(p.read_text())
    print(len(files), "published inputs checked, dense ranks match")
