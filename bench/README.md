# Can a model use the fact it asked for?

[Play a case](https://tryu-ai.github.io/one-more-number/en/calls/) · [Inspect all results](https://tryu-ai.github.io/one-more-number/en/lab/) · [Score locally](https://tryu-ai.github.io/one-more-number/en/lab/#score) · [中文实测](https://tryu-ai.github.io/one-more-number/zh/lab/)

Two systems both complete 786 of 900 tasks. A team can tolerate losing at most 50 that its old system handled. The systems might share 755 successes or just 719. Only the first case passes. A model might ask for the right count, then give the very same verdict on both records. A raw average can hide this.

Try this with your own model before reading the answer key. Twelve cases, two languages and six independent requests per case and language. The labels are public. Use unseen examples to gate a deployment.

## Make one local comparison

[requests.jsonl](requests.jsonl) contains only an opaque ID and the user prompt for each request. [example.jsonl](example.jsonl) is an actual set of labels from the short greedy run. It includes mistakes. No model, credentials or network access needed for scoring. Use Python 3.11+ from the repository root.

```sh
python3 bench/portable.py score bench/example.jsonl > summary.json
python3 bench/portable.py export requests local-prompts.jsonl
```

1. Use a fresh conversation for each prompt. Supply only `prompt`, leaving the opaque ID with the evaluator. Do not pass the answer key, other versions or any surrounding files.
2. Return one JSON object per line. Use the exact request ID and an `answer` string. Accept a trimmed final A, B or C. Use `limit` for length stops, `format` for bad final text and `error` for other failures. No thoughts, raw responses, prompts or extra metadata in this file.
3. Compare the two runs in [the offline page](https://tryu-ai.github.io/one-more-number/en/lab/#score) or by command. Check the lost cases and how many answers finished. A missing response counts as incorrect. Duplicate or unknown IDs and extra fields invalidate the file. The limit is 128 KiB per answer set.

```sh
python3 bench/portable.py score before.jsonl after.jsonl > comparison.json
```

To use an **already running, trusted local** OpenAI-compatible chat server, substitute its local model name and port below. This optional command sends 144 single-message requests over loopback, takes a new output filename and retains labels only. A server can log or relay prompts, so check its configuration first. No automatic downloads or external API keys. Checkpoint settings, hidden system prompts and how a server separates reasoning all matter.

```sh
python3 bench/loopback.py mine.jsonl --port 1234 --model local-name --tokens 4096
python3 bench/portable.py score bench/example.jsonl mine.jsonl
```

The browser and Python scorer join by the first 24 lowercase hex digits of SHA-256 of UTF-8 `omn-v1`, a line feed and the exact prompt. All 144 IDs must be distinct. Each item is a case and language. `ask` counts the decisive check, `paired` counts correct opposite verdicts when given the decisive evidence, `joint` requires all three and `all` additionally requires abstaining with the headline alone and with each of the two non-decisive checks. Each is out of 24. Request accuracy and completion are out of 144. The comparison lists improved and regressed items separately.

## What changed the answer

With one fixed option order per case and language, changing response generation strongly affects what you see. Compare these runs on **the same 144 prompts** of Qwen3.5 4B in 4-bit MLX. The alternative wording test is separate.

| Output rule | Cap | Valid | Length | Format | Check /24 | Both /24 | Joint /24 | Correct /144 | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Highest next letter | 1 | 144 | 0 | 0 | 17 | 1 | 1 | 70 | 0 |
| Greedy | 96 | 144 | 0 | 0 | 17 | 1 | 1 | 70 | 288 |
| Greedy with thinking | 1,536 | 11 | 133 | 0 | 1 | 0 | 0 | 11 | 216,045 |
| Sample \* | 96 | 144 | 0 | 0 | 17 | 0 | 0 | 73 | 288 |
| Sample | 32,768 | 144 | 0 | 0 | 17 | 0 | 0 | 73 | 288 |
| Sample with thinking \* | 1,536 | 8 | 136 | 0 | 1 | 0 | 0 | 8 | 217,434 |
| Sample with thinking | 32,768 | 120 | 0 | 24 | 19 | 16 | 14 | 111 | 882,735 |

A short output cap can make a large change in reasoning look invisible. All 11 valid responses in the 1,536-token greedy setting were correct, only 11 out of 144 attempts. With a longer allowance and sampling, the thinking run returned 120 valid labels, got 111 of 144 responses correct and solved both sides in 16 of 24 pairs. The cap counts thinking. The two starred rows are approximations obtained by cutting the longer traces at a shorter budget. They use no additional samples. In the sampled conditions there is a single deterministic seed per input and mode. Temperature, sampling, the template and the cap change together in some comparisons. Never subtract rows to infer the causal effect of one parameter.

[Greedy design](natural.md) · [Sampling design](sampling.md) · [Sample totals](results/sampling.json) · [Extraction rules](free.py) · [Sampling code](sample.py) · [Independent budget check](../tests/budget.py)

## Primary protocol and controls

The [original protocol](plan.md) fixes a different question. How frequently is a complete decision correct over **all** possible orders of the three choices under next-letter scoring? Each request is a new, single-turn context. No chain of conversations is evaluated. Supply the decisive record in the verdict calls regardless of whether the model chose it in the check call. That separates finding the question from using the fact.

For each of 24 items, permute the three checks six ways, then separately permute the three verdict labels six ways. The pass and fail versions share the same verdict order. Require the correct check and two correct verdicts simultaneously. Count the 36 combinations per item, then sum over the 24 items. All counts are repeated presentations of **12 authored problems**. Orders and translations do not provide 864 independent observations.

| MLX 4-bit | Instruction | Check /144 | Shorter wording /144 | Both /144 | Joint /864 | Abstain on bare /144 | Tied top /864 | Unrestricted top outside ABC /864 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3 0.6B | Plain | 49 | 48 | 0 | 0 | 60 | 2 | 284 |
| Qwen3 4B | Plain | 87 | 80 | 4 | 15 | 53 | 17 | 29 |
| Qwen3.5 4B | Plain | 105 | 82 | 2 | 8 | 83 | 26 | 0 |
| Qwen3 0.6B | Consider opposites | 48 | 48 | 0 | 0 | 50 | 2 | 350 |
| Qwen3 4B | Consider opposites | 88 | 77 | 1 | 2 | 71 | 13 | 67 |
| Qwen3.5 4B | Consider opposites | 97 | 76 | 0 | 0 | 101 | 16 | 0 |

Think-off text template, no added system prompt, batch size one. Take the largest logit of the next A, B or C at the answer boundary. Tie breaks use the first displayed letter. Store the unconstrained best token ID as a warning when the model would have produced something else. `Consider opposites` adds an instruction to consider whether the other verdict is possible. [Totals by language](results/totals.csv) · [Per item](results/detail.csv) · [Independent recount](results/recount.json).

One trivial baseline selects the longest question and gets 98/144. A simple text-overlap rule gets 94/144. The [wording follow-up](followup.md) shortens options to the same character count within a language and item, also matching word counts in English. The baselines fall to 48 and 66. This also changes meaning cues and specificity. The web game shows short labels, with the full question in the explanation. Joint counts here always use the original checks.

### Limits

Only the initial next-letter protocol was designed before the test. The shorter wording, greedy answer generation and sampled runs were added in that order after seeing earlier evidence. The SHA-256 manifests lock local revisions without proving a public timestamp. Only labels, counts, scores and diagnostic metadata were saved. You can recount the labels, but you cannot recover unretained text to try a different parser.

These tasks and thresholds were authored with AI assistance for this project. They combine fictional decisions and public observations. Results depend on choice order, quantization, language, implementation, scoring convention and compute. This exercise neither rates model families nor measures deployment safety or human ability. Publish unexpected cases, including regressions, before choosing a production test.

### Related work

[Ask2Decide](https://arxiv.org/abs/2611.13015) examines whether questions acquire decision-relevant information in planning. [AskBench](https://aclanthology.org/2026.findings-acl.845/) examines clarification in interactive tasks. [MT-InfoSeek](https://github.com/mims-harvard/MT-InfoSeek) studies multi-turn information gathering. [My Answer is C](https://arxiv.org/abs/2402.14499) motivates checking generated answers in addition to first-token probabilities. This project offers short bilingual exercises, matched opposite outcomes and visible arithmetic for an auditor. No data from those benchmarks are repackaged.

## Recount or reproduce

The repository includes the observations, scripts, [model revisions and file hashes](models.json) and four design records. From the repository root the following use no model runtime.

```sh
python3 tests/verify.py
python3 bench/analyze.py
python3 bench/equal.py summary
python3 bench/free.py results
python3 bench/sample.py results
python3 tests/recount.py
python3 tests/budget.py
python3 tests/portable_check.py
```

For the optional inference runs, use a separate MLX environment on compatible hardware and [these packages](requirements.txt). Obtain the exact files from [Qwen3 0.6B](https://huggingface.co/Qwen/Qwen3-0.6B-MLX-4bit), [Qwen3 4B](https://huggingface.co/Qwen/Qwen3-4B-MLX-4bit) and [Qwen3.5 4B](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit) at the pinned revisions. Keep weights outside this repository. Set the three directory variables to those directories. Use a **fresh** output directory. The sampled check uses the published greedy input hashes as a reference. Full free generation can take hours.

```sh
mkdir -p local/replay
python3 bench/run.py mini "$MINI_DIR" local/replay/mini.csv
python3 bench/run.py four "$FOUR_DIR" local/replay/four.csv
python3 bench/run.py next "$NEXT_DIR" local/replay/next.csv
python3 bench/analyze.py local/replay --write
python3 bench/equal.py mini --model-path "$MINI_DIR" --folder local/replay
python3 bench/equal.py four --model-path "$FOUR_DIR" --folder local/replay
python3 bench/equal.py next --model-path "$NEXT_DIR" --folder local/replay
python3 bench/equal.py summary --folder local/replay
python3 bench/free.py run --model "$NEXT_DIR" --folder local/replay
python3 bench/free.py results --folder local/replay
python3 bench/sample.py run --model "$NEXT_DIR" --folder local/replay
python3 bench/sample.py results --folder local/replay
```

The numerical backend may vary even with matching weights and seeds. Keep new results separate from the published run. To propose an alternative interpretation, see [Contributing](../CONTRIBUTING.md).
