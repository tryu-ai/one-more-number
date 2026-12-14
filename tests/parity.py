"""Check the browser and Python scorers agree on entire reports, including changes."""

from __future__ import annotations
from pathlib import Path
import argparse
from tempfile import TemporaryDirectory
import json
import random
import subprocess
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from src.labdata import study  # noqa: E402
from portable import compare, score, read_answers, STATES  # noqa: E402


def check(data, folder):
    rng = random.Random(20261214)
    values = data["tasks"]
    perfect = {k: r["right"] for k, r in values.items()}
    examples = []

    def add(a):
        rows = list(a.items())
        rng.shuffle(rows)
        records = []
        for k, v in rows:
            b = dict(id=k, answer=v)
            if rng.randrange(2):
                b = dict(reversed(list(b.items())))
            records.append(json.dumps(b, ensure_ascii=False))
        text = "\ufeff" + "\r\n\n".join(records) + "\n"
        target = folder / "answers.jsonl"
        target.write_bytes(text.encode())
        labels = read_answers(target)
        assert labels == a
        rep = score(labels)
        base = examples[0]["expected"] if examples else rep
        examples.append(dict(labels=text, expected=rep, vs=compare(rep, base)))

    add(data["fixtures"]["next-quick"])
    add(perfect)
    for labels in list(data["fixtures"].values())[1:]:
        add(labels)
    for v in STATES:
        add({k: v for k in values})
    for _ in range(100):
        subset = rng.sample(list(values), k=rng.randint(1, 144))
        add({k: rng.choice([*STATES, perfect[k], perfect[k]]) for k in subset})
    src = dict(data=data, examples=examples)
    subprocess.run(
        ["node", str(BASE / "tests/parity.cjs")],
        input=json.dumps(src, ensure_ascii=False).encode(),
        check=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--primary-only", action="store_true")
    opt = cli.parse_args()
    with TemporaryDirectory() as tmp:
        check(study(1, not opt.primary_only), Path(tmp))
