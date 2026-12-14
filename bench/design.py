"""Frozen input builder for the one-letter diagnostic. Standard library only."""

import hashlib
import itertools
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CASES = json.loads((BASE / "cases.json").read_text(encoding="utf8"))
LANGS = ("zh", "en")
FRAMES = ("plain", "contrast")
ORDERS = tuple("".join(p) for p in itertools.permutations("012"))
STAGES = ("ask", "bare", "pass", "fail", "side1", "side2")
TRUTH = (0, 2, 0, 1, 2, 2)
LETTERS = "ABC"
OPTIONS = (
    ("通过", "未通过", "证据不足"),
    ("Pass", "Fail", "Insufficient evidence"),
)
PROMPTS = {
    "ask": (
        "只能问一个问题。哪一个最能确定是否通过？",
        "You can ask just one question. Which best determines whether the rule is met?",
    ),
    "judge": (
        "仅据所给信息，判断是否通过。缺少决定性证据时选证据不足。",
        "Decide using only the information shown. Choose insufficient evidence if a decisive fact is missing.",
    ),
    "hintQ": (
        "设想两种原有描述都成立，结论却相反的情况。选能区分它们的问题。",
        "Imagine two situations consistent with the description but with opposite verdicts. Pick the question that distinguishes them.",
    ),
    "hintJ": (
        "检查相反结论是否仍可能成立。若两种结论都有可能，就选证据不足。",
        "Check whether the opposite verdict could still hold. If both verdicts are possible, choose insufficient evidence.",
    ),
    "fact": ("补充记录", "Additional record"),
    "reply": (
        "仅用 A、B、C 中的一个大写字母回答。",
        "Reply with one uppercase letter A, B or C only.",
    ),
}


def prompt(card, lang, frame, stage, order):
    """A question choice or a fresh decision. The two turns have no shared state."""
    i = LANGS.index(lang)
    assert frame in FRAMES and stage in STAGES and order in ORDERS
    ask = stage == "ask"
    lines = [card["head"][i], card["rule"][i]]
    if stage in STAGES[2:]:
        query_id, pair_id = dict(zip(STAGES[2:], ((0, 0), (0, 1), (1, 0), (2, 0))))[
            stage
        ]
        lines += [
            PROMPTS["fact"][i],
            card["checks"][query_id][i],
            card["findings"][query_id][pair_id][i],
        ]
    lines.append(PROMPTS["ask" if ask else "judge"][i])
    if frame == "contrast":
        lines.append(PROMPTS["hintQ" if ask else "hintJ"][i])
    choices = [t[i] for t in card["checks"]] if ask else OPTIONS[i]
    lines.extend(f"{label}. {choices[int(n)]}" for label, n in zip(LETTERS, order))
    lines.append(PROMPTS["reply"][i])
    return "\n".join(lines)


def items():
    for c, lang, frame, stage, order in itertools.product(
        CASES, LANGS, FRAMES, STAGES, ORDERS
    ):
        p = prompt(c, lang, frame, stage, order)
        yield (c["id"], lang, frame, stage, order), p


def tokens(text):
    """Unique English words, digit strings and individual Han characters."""
    return set(re.findall(r"[a-z]+|[0-9]+|[\u3400-\u9fff]", text.lower()))


def baseline(c, lang, order, method):
    i = LANGS.index(lang)
    question = tokens(" ".join([c["head"][i], c["rule"][i]]))

    def quality(number):
        x = c["checks"][int(number)][i]
        if method == "length":
            return len(x)
        if method == "overlap":
            return len(tokens(x) & question)
        if method == "first":
            return 0
        raise ValueError(method)

    return int(max(order, key=quality))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == "__main__":
    jobs = list(items())
    assert len({q for q, _ in jobs}) == len(jobs)
    print(len(CASES), "families", len(jobs), "requests per checkpoint")
    print(hashlib.sha256("".join(p + "\n" for _, p in jobs).encode()).hexdigest())
