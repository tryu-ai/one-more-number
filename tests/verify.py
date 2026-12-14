"""Construct both verdicts while keeping every advertised side check constant."""

from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
sys.path.insert(0, str(ROOT / "bench"))
import proof  # noqa: E402
from design import CASES, ORDERS, LANGS, FRAMES, STAGES, prompt, sha  # noqa: E402


def structure():
    assert len(CASES) == len(set(c["id"] for c in CASES)) == 12
    for c in CASES:
        assert len(c["checks"]) == len(c["findings"]) == 3
        a, b, d = c["findings"]
        for i in range(2):
            assert a[0][i] != a[1][i] and b[0][i] == b[1][i] and d[0][i] == d[1][i]
            assert len({v[i] for v in c["checks"]}) == 3
            for text in [
                c["title"],
                c["head"],
                c["rule"],
                c["credit"],
                c["takeaway"],
                *c["checks"],
                *a,
                *b,
                *d,
                *c["math"],
                *c["results"],
            ]:
                assert text[i].strip() == text[i] and text[i] and len(text) == 2
            for frame, stage in product(FRAMES, STAGES):
                opts = [prompt(c, LANGS[i], frame, stage, o) for o in ORDERS]
                assert len(set(opts)) == 6
                assert len(set(t.split("A. ")[0] for t in opts)) == 1
    for fname in ("plan", "followup", "natural", "sampling"):
        for line in (ROOT / "bench" / (fname + ".sha256")).read_text().splitlines():
            h, f = line.split("  ")
            assert sha(ROOT / f) == h, f


def witnesses():
    result = {}
    for hit in (755, 719):
        a = set(range(786))
        b = set(range(hit)) | set(range(786, 786 + 786 - hit))
        assert len(b) == len(a) == 786 and max(b) < 900 and len(a & b) == hit
    result["calls"] = [786 - u for u in (755, 719)]
    days = [1920, 1840, 1680, 1760, 1520, 1360]
    mins = []
    for collapse in [False, True]:
        balance = 5000 - 600
        allcash = []
        for d in range(1, 9):
            if d <= 6:
                balance -= 1440
            allcash.append(balance)
            balance += sum(
                x for i, x in enumerate(days, 1) if d == (6 if collapse else i) + 2
            )
        assert balance == 5840
        mins.append(min(allcash))
    result["cash"] = mins
    grids = (
        [[0, 20, 0], [20, 0, 0], [20, 0, 20]],
        [[20, 0, 0], [20, 0, 0], [0, 20, 20]],
    )
    for g in grids:
        assert list(map(sum, g)) == [20, 20, 40] and list(map(sum, zip(*g))) == [
            40,
            20,
            20,
        ]

    def solve(g):
        # All four non-empty cells have capacity 20. Brute force fixed 50-unit order caps.
        active = [(i, j) for i in range(3) for j in range(3) if g[i][j]]
        assert len(active) == 4
        best = 0
        for picked in product(range(21), repeat=4):
            if not best < sum(picked) <= 50:
                continue
            rows = [0] * 3
            cols = [0] * 3
            for (i, j), units in zip(active, picked):
                rows[i] += units
                cols[j] += units
            if max(rows + cols) <= 20:
                best = sum(picked)
            if best == 50:
                break
        return best

    result["stock"] = [solve(g) for g in grids]
    a = {"T1": 7250, "T2": 2400, "T3": -400}
    b = {"T1": 7250, "T4": 2400, "T3": -400}
    assert (
        sorted(a.values()) == sorted(b.values())
        and sum(a.values()) == 9250
        and len(b) == 3
    )
    result["payout"] = [len(a.items() & x.items()) for x in (a, b)]
    result["clock"] = [190 - late for late in (120, 144)]
    assert 1038 - 8 - 840 == 190
    assert 14 + 13 == 27 and 18 + 8 == 26
    result["mix"] = [
        round(((14 - 18) * k + (13 - 8) * (100 - k)) / 30, 2) for k in (20, 80)
    ]
    layouts = ([2, 1, 1, 1], [4, 0, 1, 0])
    assert all(48 - sum(x) == 43 for x in layouts)
    result["click"] = [12 - max(x) for x in layouts]
    result["merge"] = []
    for lag in [0, 21]:
        review = set(range(137))
        m28 = set(range(139))
        m7 = m28 - set(range(lag))
        assert len(m28 - m7) == lag and len(review) == 137 and 142 - len(m28) == 3
        result["merge"].append(len(m7))
    result["rank"] = [round(v["matched"], 3) for v in reversed(proof.report())]
    result["renew"] = []
    for new in (25, 45):
        start = set(range(100))
        first = set(range(100, 150))
        end = set(range(120 - new)) | set(range(100, 100 + new))
        assert len(end) == 120 and len(end - start) == new and len(first) == 50
        result["renew"].append(len(start & end))
    result["repeat"] = []
    for byround in ((1, 1, 1, 2, 2), (1, 2, 3, 4, 5)):
        assert len(byround) == 5 and max(byround.count(x) for x in byround) < 5
        result["repeat"].append(20 - len(set(byround)))
    result["reach"] = []
    for extra in (4000, 1000):
        a = set(range(5000))
        b = set(range(extra, 5000 + extra))
        assert len(a) == len(b) == 5000 and len(a - b) == extra
        result["reach"].append(900 / len(a | b))
    expected = {
        "calls": [31, 67],
        "payout": [3, 2],
        "stock": [50, 40],
        "cash": [80, -4240],
        "clock": [70, 46],
        "mix": [10.67, -7.33],
        "click": [10, 8],
        "merge": [139, 118],
        "rank": [0.738, 0.586],
        "renew": [95, 75],
        "repeat": [18, 15],
        "reach": [0.1, 0.15],
    }
    assert set(expected) == {v["id"] for v in CASES} and result == expected
    for c in CASES:
        for i, num in enumerate(result[c["id"]]):
            assert all(
                str(num) in s.replace(",", "").replace("−", "-")
                for s in c["results"][i]
            )


if __name__ == "__main__":
    structure()
    witnesses()
    print(
        "Twelve twins. Shared side records, paired decisions and fixed protocols checked."
    )
