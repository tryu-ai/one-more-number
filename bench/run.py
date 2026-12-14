"""Collect fresh next-token logits from an already downloaded model, offline."""

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path

from design import BASE, LETTERS, items, sha

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

MODELS = json.loads((BASE / "bench" / "models.json").read_text())
HEADER = "case,lang,frame,stage,order,tokens,token_sha256,A,B,C,top".split(",")


def check(tag, folder):
    spec = MODELS[tag]["files"]
    assert {p.name for p in folder.iterdir() if p.is_file()} - set(spec) <= {
        "README.md",
        "LICENSE",
        ".gitattributes",
        "preprocessor_config.json",
        "processor_config.json",
        "video_preprocessor_config.json",
    }
    for name, digest in spec.items():
        with (folder / name).open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == digest
    for entry in (BASE / "bench" / "plan.sha256").read_text().splitlines():
        digest, p = entry.split("  ")
        assert sha(BASE / p) == digest, p


def run(folder, output):
    import mlx.core as mx
    from mlx_lm import load

    mx.set_cache_limit(384 * 1024**2)
    model, tokenizer = load(
        str(folder.resolve()), tokenizer_config={"trust_remote_code": False}
    )
    model.eval()
    ids = [tokenizer.encode(c, add_special_tokens=False) for c in LETTERS]
    assert all(len(v) == 1 for v in ids)
    idx = [x[0] for x in ids]
    with output.open("x", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(HEADER)
        for count, (key, text) in enumerate(items(), 1):
            chat = tokenizer.apply_chat_template(
                [{"role": "user", "content": text}],
                add_generation_prompt=True,
                enable_thinking=False,
                tokenize=False,
            )
            tokens = tokenizer.encode(chat, add_special_tokens=False)
            assert all(
                tokenizer.encode(chat + letter, add_special_tokens=False) == tokens + t
                for letter, t in zip(LETTERS, ids)
            )
            digest = hashlib.sha256(",".join(map(str, tokens)).encode()).hexdigest()
            scores = model(mx.array([tokens]))[0, -1, :].astype(mx.float32)
            vals = scores[idx].tolist()
            assert all(map(math.isfinite, vals))
            w.writerow([*key, len(tokens), digest, *vals, mx.argmax(scores).item()])
            if count % 72 == 0:
                f.flush()
                print(count, "requests completed", flush=True)


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("model", choices=MODELS)
    cmd.add_argument("folder", type=Path)
    cmd.add_argument("output", type=Path)
    args = cmd.parse_args()
    check(args.model, args.folder)
    run(args.folder, args.output)
