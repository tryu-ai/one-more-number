"""Check the two rank worlds using only dense score ranks. No third-party packages."""

from collections import Counter
from pathlib import Path
from random import Random
import json

HERE = Path(__file__).resolve().parent


def worlds():
    cells = json.loads((HERE / "ranks.json").read_text())
    assert len(cells) == 51 and all(
        min(map(len, c)) >= 5 and len(c) == 2 for c in cells
    )
    buckets = [[r for cell in cells for r in cell[i]] for i in (0, 1)]
    assert [len(z) for z in buckets] == [648, 1196]
    # Shuffle positive scores among positives and the remainder among the rest.
    # Both shuffles use known outcomes. This cannot stand in for a forecast.
    for pool, seed in zip(buckets, [0, 8]):
        Random(seed).shuffle(pool)
    it = [iter(v) for v in buckets]
    other = [
        [[next(it[i]) for _ in part] for i, part in enumerate(group)] for group in cells
    ]
    assert all(next(s, None) is None for s in it)
    return cells, other


def points2(pos, neg):
    return sum((a > b) + (a >= b) for a in pos for b in neg)


def distributions(cells):
    return [Counter(v for cell in cells for v in cell[i]) for i in range(2)]


def report():
    before, after = worlds()
    # Equivalent to the same two-by-two table at every global cut.
    assert distributions(before) == distributions(after)
    result = []
    for cells in (before, after):
        p, n = distributions(cells)
        total = points2(list(p.elements()), list(n.elements()))
        count = p.total() * n.total()
        same = sum(len(p) * len(n) for p, n in cells)
        wins = sum(points2(p, n) for p, n in cells)
        assert (total, count, same) == (1137226, 775008, 12777)
        result.append(
            dict(
                pairs=count,
                pooledWins=total / 2,
                pooled=total / (2 * count),
                same=same,
                sameWins=wins / 2,
                matched=wins / (2 * same),
                crossing=(total - wins) / (2 * (count - same)),
            )
        )
    assert result[0]["sameWins"] == 7482 and result[1]["sameWins"] == 9433
    assert result[0]["matched"] < 0.7 <= result[1]["matched"]
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
