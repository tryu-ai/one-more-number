"""Post hoc decoding check. Retain answer letters and metadata, no generated prose."""

from pathlib import Path
import argparse
import csv
import hashlib
import json
from free import inputs, extract, FIELDS, TOKENS
from design import BASE, CASES, LANGS, TRUTH, STAGES, LETTERS, sha
from run import check

MAX_OUT = 32768
SEED = 810000
HEADER = FIELDS + ["seed"]
SETTINGS = {"quick": (0.7, 0.8), "reason": (1.0, 0.95)}
RESULTS = Path(__file__).resolve().parent / "results"


def previous(mode):
    with (RESULTS / f"next-{mode}.csv").open() as f:
        return list(csv.DictReader(f))


def validate(mode, path, partial=False):
    with path.open(encoding="utf8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == HEADER
        rows = list(reader)
    source = previous(mode)
    assert len(rows) <= len(source) == 144 and (partial or len(rows) == 144)
    for i, (r, prior) in enumerate(zip(rows, source), 1):
        for k in FIELDS[:7]:
            assert r[k] == prior[k], k
        assert int(r["seed"]) == SEED + i
        assert r["stop"] in ("length", "stop")
        assert (r["stop"] == "length") == (r["final_letter"] == "limit")
        assert r["final_letter"] in [*LETTERS, "limit", "format"]
        assert 0 < int(r["generated"]) <= MAX_OUT
    return rows


def results(mode, path):
    saved = validate(mode, path)
    for cap in (TOKENS[mode], MAX_OUT):
        obs = {}
        stops = valid = right = bad = 0
        for row in saved:
            pick = row["final_letter"]
            if int(row["generated"]) > cap:
                pick = "limit"
            order = row["order"]
            s = row["stage"]
            decision = int(order[LETTERS.index(pick)]) if pick in LETTERS else -1
            stops += pick == "limit"
            bad += pick == "format"
            valid += decision >= 0
            good = decision == TRUTH[STAGES.index(s)]
            right += good
            obs[row["case"], row["lang"], s] = good
        total = {s: 0 for s in [*STAGES, "paired", "joint"]}
        for c in CASES:
            for g in LANGS:
                one = {s: obs[c["id"], g, s] for s in STAGES}
                one["paired"] = one["pass"] and one["fail"]
                one["joint"] = one["paired"] and one["ask"]
                for k, n in one.items():
                    total[k] += int(n)
        assert len(obs) == valid + stops + bad == 144
        yield dict(
            mode=mode,
            cap=cap,
            valid=valid,
            limit=stops,
            format=bad,
            correct=right,
            **total,
            tokens=sum(min(cap, int(r["generated"])) for r in saved),
        )


def run(path, folder):
    import mlx.core as mx
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler, make_presence_penalty

    check("next", path)
    folder.mkdir(exist_ok=True, parents=True)
    mx.set_cache_limit(384 * 1024 * 1024)
    model, tokenizer = load(
        str(path.resolve()), tokenizer_config={"trust_remote_code": False}
    )
    model.eval()
    for mode, (temp, top_p) in SETTINGS.items():
        samples = folder / f"sample-{mode}.csv"
        recorded = len(validate(mode, samples, True)) if samples.exists() else 0
        source = previous(mode)
        with samples.open(
            "a" if samples.exists() else "x", newline="", encoding="utf8"
        ) as f:
            w = csv.writer(f, lineterminator="\n")
            if not f.tell():
                w.writerow(HEADER)
            for i, ((code, lang, stage, order), question) in enumerate(inputs(), 1):
                if i <= recorded:
                    continue
                rendered = tokenizer.apply_chat_template(
                    [dict(role="user", content=question)],
                    tokenize=False,
                    add_generation_prompt=True,
                    enable_thinking=(mode == "reason"),
                )
                ids = tokenizer.encode(rendered, add_special_tokens=False)
                digest = hashlib.sha256(",".join(map(str, ids)).encode()).hexdigest()
                assert digest == source[i - 1]["input_sha256"]
                penalty = make_presence_penalty(1.5, context_size=MAX_OUT)

                def adjust(tokens, logits):
                    assert len(tokens) >= len(ids)
                    return penalty(tokens[len(ids) :], logits)

                sample = make_sampler(temp=temp, top_k=20, top_p=top_p, min_p=0.0)
                seed = SEED + i
                mx.random.seed(seed)
                segments = []
                for resp in stream_generate(
                    model,
                    tokenizer,
                    ids,
                    max_tokens=MAX_OUT,
                    sampler=sample,
                    logits_processors=[adjust],
                ):
                    segments.append(resp.text)
                result = extract("".join(segments), mode, resp.finish_reason)
                del segments
                w.writerow(
                    [
                        code,
                        lang,
                        mode,
                        stage,
                        order,
                        digest,
                        len(ids),
                        resp.generation_tokens,
                        resp.finish_reason,
                        result,
                        seed,
                    ]
                )
                f.flush()
                if i in (1, 2) or i % 6 == 0:
                    print(mode, i, "requests complete", flush=True)
        validate(mode, samples)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("verb", choices=["check", "run", "results"])
    cli.add_argument("--model", type=Path)
    cli.add_argument("--folder", type=Path, default=RESULTS)
    opt = cli.parse_args()
    for stub in ["plan", "natural", "sampling"]:
        for entry in (BASE / "bench" / (stub + ".sha256")).read_text().splitlines():
            dig, n = entry.split("  ")
            assert sha(BASE / n) == dig, n
    if opt.verb == "run":
        if not opt.model:
            cli.error("--model is required")
        run(opt.model, opt.folder)
    elif opt.verb == "results":
        print(
            json.dumps(
                [
                    r
                    for k in SETTINGS
                    for r in results(k, opt.folder / f"sample-{k}.csv")
                ],
                indent=2,
            )
        )
    else:
        print(
            len(list(inputs())),
            "inputs per mode, same inputs as the preceding budget check",
        )
