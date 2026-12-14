"""Natural answer-format check with and without a reasoning budget. Only final labels are retained."""

import csv
import argparse
import hashlib
from pathlib import Path
import re

from design import BASE, CASES, LANGS, STAGES, ORDERS, LETTERS, TRUTH, prompt, sha
from run import check
from analyze import read

TOKENS = {"quick": 96, "reason": 1536}
FIELDS = "case,lang,mode,stage,order,input_sha256,prompt_tokens,generated,stop,final_letter".split(
    ","
)


def inputs():
    for i, c in enumerate(CASES):
        for li, lang in enumerate(LANGS):
            for stage in STAGES:
                j = (i if stage == "ask" else 5 * i + 1) + 3 * li
                order = ORDERS[j % 6]
                yield (
                    (c["id"], lang, stage, order),
                    prompt(c, lang, "plain", stage, order),
                )


def extract(text, mode, stop):
    if stop != "stop":
        return "limit"
    if mode == "reason" and "</think>" not in text:
        return "format"
    answer = text.rsplit("</think>", 1)[-1].strip()
    if re.fullmatch("[ABC]", answer):
        return answer
    return "format"


def run(model_dir, folder):
    import mlx.core as mx
    from mlx_lm import load, stream_generate

    mx.set_cache_limit(384 * 1024**2)
    m, t = load(str(model_dir.resolve()), tokenizer_config={"trust_remote_code": False})
    m.eval()
    for mode in TOKENS:
        fn = folder / ("next-" + mode + ".csv")
        with fn.open("x", newline="", encoding="utf8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(FIELDS)
            for n, ((name, lang, stage, order), question) in enumerate(inputs(), 1):
                p = t.apply_chat_template(
                    [{"role": "user", "content": question}],
                    tokenize=False,
                    add_generation_prompt=True,
                    enable_thinking=(mode == "reason"),
                )
                assert p.endswith("<think>\n" if mode == "reason" else "</think>\n\n")
                ids = t.encode(p, add_special_tokens=False)
                digest = hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest()
                segments = []
                for out in stream_generate(
                    m,
                    t,
                    ids,
                    max_tokens=TOKENS[mode],
                    sampler=lambda z: mx.argmax(z, axis=-1),
                ):
                    segments.append(out.text)
                flag = extract("".join(segments), mode, out.finish_reason)
                del segments
                w.writerow(
                    [
                        name,
                        lang,
                        mode,
                        stage,
                        order,
                        digest,
                        len(ids),
                        out.generation_tokens,
                        out.finish_reason,
                        flag,
                    ]
                )
                f.flush()
                if n % 6 == 0:
                    print(mode, n, "requests complete", flush=True)


def tabulate(folder):
    constrained, _ = read("next", folder)
    for mode in ("direct", *TOKENS):
        guesses = {}
        bad, limit, lengths = 0, 0, []
        if mode == "direct":
            for (c, lng, s, o), _ in inputs():
                guesses[c, lng, s] = constrained[c, lng, "plain", s, o]
        else:
            with (folder / ("next-" + mode + ".csv")).open() as f:
                rows = csv.DictReader(f)
                assert rows.fieldnames == FIELDS
                for r, ((c, lng, s, o), _) in zip(rows, inputs(), strict=True):
                    assert (r["case"], r["lang"], r["stage"], r["order"]) == (
                        c,
                        lng,
                        s,
                        o,
                    )
                    assert r["mode"] == mode and r["stop"] in ["stop", "length"]
                    assert len(bytes.fromhex(r["input_sha256"])) == 32
                    val = r["final_letter"]
                    assert val in [*LETTERS, "format", "limit"]
                    assert (r["stop"] == "length") == (val == "limit")
                    limit += val == "limit"
                    bad += val == "format"
                    lengths.append(int(r["generated"]))
                    assert 0 < lengths[-1] <= TOKENS[mode]
                    guesses[c, lng, s] = (
                        int(o[LETTERS.index(val)]) if val in LETTERS else -1
                    )
        rows = []
        for card in CASES:
            for lang in LANGS:
                answers = {
                    s: guesses[card["id"], lang, s] == TRUTH[i]
                    for i, s in enumerate(STAGES)
                }
                pair = answers["pass"] and answers["fail"]
                rows.append(dict(**answers, paired=pair, joint=answers["ask"] and pair))
        yield dict(
            mode=mode,
            n=len(rows),
            **{s: sum(r[s] for r in rows) for s in rows[0]},
            limit=limit,
            format=bad,
            tokens=sum(lengths),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("verb", choices=["check", "run", "results"])
    p.add_argument("--model", type=Path)
    p.add_argument("--folder", type=Path, default=BASE / "bench" / "results")
    a = p.parse_args()
    for record in (BASE / "bench" / "natural.sha256").read_text().splitlines():
        digest, name = record.split("  ")
        assert sha(BASE / name) == digest
    if a.verb == "run":
        check("next", a.model)
        run(a.model, a.folder)
    elif a.verb == "check":
        print(len(list(inputs())), "requests per mode")
    else:
        for result in tabulate(a.folder):
            print(result)
