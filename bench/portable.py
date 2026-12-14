"""Export blind tasks or compare two saved sets of answers. Python 3.11+, no packages."""

from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
from free import inputs
from design import CASES, LANGS, STAGES, TRUTH

HERE = Path(__file__).resolve().parent
LETTERS = ("A", "B", "C")
STATES = LETTERS + ("limit", "format", "error")
SIZE = 144


def bank():
    out = {}
    for (case, lang, stage, order), question in inputs():
        key = hashlib.sha256(("omn-v1\n" + question).encode()).hexdigest()[:24]
        truth = TRUTH[STAGES.index(stage)]
        out[key] = dict(
            prompt=question,
            lang=lang,
            case=case,
            stage=stage,
            order=order,
            right=LETTERS[order.index(str(truth))],
        )
    if len(out) != SIZE:
        raise ValueError("Incomplete task set or ID collision")
    return dict(sorted(out.items()))


def records(kind):
    tasks = bank()
    recorded = {}
    if kind == "example":
        with (HERE / "results/next-quick.csv").open(encoding="utf8") as f:
            for r in csv.DictReader(f):
                recorded[r["case"], r["lang"], r["stage"], r["order"]] = r[
                    "final_letter"
                ]
    for key, t in tasks.items():
        if kind == "requests":
            yield dict(id=key, prompt=t["prompt"])
        elif kind == "example":
            letter = recorded[t["case"], t["lang"], t["stage"], t["order"]]
            yield dict(id=key, answer=letter)
        else:
            raise ValueError("Unknown format")


def dump(kind):
    return "".join(
        json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n"
        for row in records(kind)
    )


def clean_fields(pairs):
    if len(set(k for k, _ in pairs)) != len(pairs):
        raise ValueError("Repeated field")
    return dict(pairs)


def read_answers(path):
    tasks = bank()
    result = {}
    with path.open("rb") as f:
        raw = f.read(128 * 1024 + 1)
    if len(raw) > 128 * 1024:
        raise ValueError("The label file must fit in 128 KiB")
    for n, line in enumerate(raw.decode("utf-8-sig").split("\n"), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=clean_fields)
            if not isinstance(row, dict) or set(row) != {"id", "answer"}:
                raise ValueError("Two fields required")
            key = row["id"]
            if key not in tasks or key in result or row["answer"] not in STATES:
                raise ValueError("Bad key or answer")
            result[key] = row["answer"]
        except (ValueError, KeyError, TypeError, RecursionError):
            raise ValueError(
                f"Line {n} must have a unique task id and an allowed answer"
            ) from None
    if not result:
        raise ValueError("No records")
    return result


def score(answers):
    tasks = bank()
    if not set(answers) <= set(tasks) or not all(a in STATES for a in answers.values()):
        raise ValueError("Unknown task or label")
    obs = {}
    fields = [*STAGES, "paired", "joint", "all", "stuck", "reverse", "incomplete_pair"]
    total = dict.fromkeys(fields, 0)
    details = []
    for key, t in tasks.items():
        letter = answers.get(key, "missing")
        obs[t["case"], t["lang"], t["stage"]] = letter, t["right"]
    for name in (c["id"] for c in CASES):
        for lang in LANGS:
            pair = {stage: obs[name, lang, stage] for stage in STAGES}
            good = {s: got == wanted for s, (got, wanted) in pair.items()}
            yes, no = (pair[k][0] for k in ("pass", "fail"))
            paired = good["pass"] and good["fail"]
            incomplete = yes not in LETTERS or no not in LETTERS
            good.update(
                paired=paired,
                joint=paired and good["ask"],
                all=all(good.values()),
                stuck=not incomplete and yes == no,
                reverse=yes == pair["fail"][1] and no == pair["pass"][1],
                incomplete_pair=incomplete,
            )
            for k in fields:
                total[k] += int(good[k])
            details.append(
                dict(
                    case=name,
                    lang=lang,
                    answers=[pair[k][0] for k in STAGES],
                    expected=[pair[k][1] for k in STAGES],
                    **good,
                )
            )
    total["correct"] = sum(total[k] for k in STAGES)
    total["valid"] = sum(a in LETTERS for a in answers.values())
    total["missing"] = SIZE - len(answers)
    for key in STATES[3:]:
        total[key] = sum(a == key for a in answers.values())
    return dict(
        tasks=SIZE,
        cases=len(CASES),
        languages=list(LANGS),
        stages=list(STAGES),
        total=total,
        details=details,
    )


def compare(left, right):
    changes = {}
    for field in ["ask", "paired", "joint", "all"]:
        tags = {"gained": [], "lost": []}
        for a, b in zip(left["details"], right["details"], strict=True):
            if a[field] != b[field]:
                tags["gained" if b[field] else "lost"].append(
                    a["case"] + "/" + a["lang"]
                )
        changes[field] = tags
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("export")
    p.add_argument("kind", choices=["requests", "example"])
    p.add_argument("dest", type=Path)
    q = sub.add_parser("score")
    q.add_argument("answers", type=Path)
    q.add_argument("other", nargs="?", type=Path)
    a = parser.parse_args()
    try:
        if a.cmd == "export":
            with a.dest.open("x", encoding="utf8", newline="\n") as f:
                f.write(dump(a.kind))
        else:
            doc = score(read_answers(a.answers))
            if a.other:
                other = score(read_answers(a.other))
                doc = dict(first=doc, second=other, changes=compare(doc, other))
            print(json.dumps(doc, indent=2))
    except (ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
