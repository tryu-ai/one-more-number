# One More Number

**Two voice agents. Each handles 786 of 900 calls. Which number would you check before replacing one?**

[Play the first case](https://tryu-ai.github.io/one-more-number/en/calls/)　·　[All 12](https://tryu-ai.github.io/one-more-number/#catalog)　·　[Teach a class](https://tryu-ai.github.io/one-more-number/en/class/)　·　[Compare models](https://tryu-ai.github.io/one-more-number/en/lab/)　·　[中文](README.zh.md)

[![One More Number. Same numbers, opposite decisions.](preview.png)](https://tryu-ai.github.io/one-more-number/)

## A five-minute challenge

You can check **one** record. Ask for the most useful fact, then pass, fail or withhold judgment. Earn a point for finding the check and a point for a justified decision. An honest “not enough information” earns the second point when the record really is insufficient.

Try it with another person. Take [A](https://tryu-ai.github.io/one-more-number/en/calls/?round=498926) and [B](https://tryu-ai.github.io/one-more-number/en/calls/?round=130023) separately. Agree on what to ask before opening a record. Compare the two decisions afterward.

<details>
<summary>The answer to the first case</summary>

The team can lose at most 50 tasks that the old system completed. With 755 successes in common, the replacement loses 31. With 719 in common, it loses 67. The same two headline scores support either decision. The latter overlap comes from a pair of public voice simulations. The other is constructed. Neither is a production deployment.

</details>

| If you want to… | Jump in |
|---|---|
| Make a money decision | [Cash before payment](https://tryu-ai.github.io/one-more-number/en/cash/) · [Payouts](https://tryu-ai.github.io/one-more-number/en/payout/) · [Retention](https://tryu-ai.github.io/one-more-number/en/renew/) · [Reach](https://tryu-ai.github.io/one-more-number/en/reach/) |
| Check a robot or model | [Next shift](https://tryu-ai.github.io/one-more-number/en/mix/) · [Deadline](https://tryu-ai.github.io/one-more-number/en/clock/) · [Ranking](https://tryu-ai.github.io/one-more-number/en/rank/) · [Repeatability](https://tryu-ai.github.io/one-more-number/en/repeat/) |
| Decide what to release | [Calls](https://tryu-ai.github.io/one-more-number/en/calls/) · [UI clicks](https://tryu-ai.github.io/one-more-number/en/click/) · [Data delivery](https://tryu-ai.github.io/one-more-number/en/stock/) · [Open source](https://tryu-ai.github.io/one-more-number/en/merge/) |

## Use it without an account

- **One person.** Save [index.html](index.html) as a file or use the download in the game footer. Open it in a browser. All 12 cases, arithmetic and diagrams work offline. Use the buttons or keys 1, 2 and 3. The first answer for each case counts. Reloading or changing pages clears the score.
- **A group.** Use a [two-code card](en/calls/pair.png) or the [printable kit](https://tryu-ai.github.io/one-more-number/en/class/). Hand out the six student pages. Keep the six facilitator pages. Assign the two codes to different groups. On paper, read only the requested row. A shared-round link gives everyone the same record, while the cards deliberately split them.
- **A model.** Get [144 prompts](bench/requests.jsonl). Ask each in a fresh conversation, return labels only and check gains and losses in the [local scorer](https://tryu-ai.github.io/one-more-number/en/lab/#score). Try the saved runs without running a model. [Full instructions](bench/README.md).

The site has no sign-in, advertising or analytics. Answers stay in page memory and the scorer reads local files without uploading them. QR codes open the public site. Hosting providers may keep ordinary access logs. External references and downloading separate pages or images require connectivity.

## Why use pairs?

**The same ranking score can conceal different decisions.** An existing offline forecast on 1,844 ArmnetBench trials scored 568,613 points over 775,008 possible success vs non-success pairs. Only 12,777 pairs share both task and policy family. The within-group score was 0.586. Shuffle the scores **within each known outcome** and the pooled score stays exactly the same, but the within-group score becomes 0.738. That crosses a 0.70 teaching threshold. This is a constructive counterexample using labels, unsuitable as a predictor. [Recompute both](study/proof.py).

**The response protocol matters.** With one fixed option order per case and language, the 4-bit MLX Qwen3.5 4B run with a short, greedy answer got both verdicts right in 1 of 24 pairs. With thinking, sampling and a 32,768-token cap it got 16 of 24 pairs right, including 14 with the right check. Several settings change together. A different experiment using all six orders and next-letter logits is [reported separately](bench/README.md). Twelve written cases and repeated views cannot establish general model ability. Keep private, unseen cases for actual acceptance tests.

## Verify a checkout

The checked-in pages are ready to use. Basic scoring needs only Python 3.11+. For a rebuild use Python 3.14, [the listed packages](requirements.txt), a Playwright browser and Node for cross-language parity. Run at the root of a checkout. Use `--channel chrome` on browser scripts for an existing Chrome installation.

```sh
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
python3 build.py --check
python3 tests/verify.py
python3 tests/links.py
python3 tests/recount.py
python3 tests/budget.py
python3 tests/portable_check.py
python3 tests/parity.py
python3 tests/browser.py
python3 tests/lab_browser.py
python3 tests/cards.py --small
python3 study/proof.py
```

Run `python3 build.py` after editing templates. Regenerate previews with `python3 tests/cards.py --render --small`. Install fonts that support both English and Simplified Chinese first. Image rasterization can differ across systems. The optional `python3 study/check_sources.py --fetch` retrieves ten pinned public inputs for a source audit. No model download is required by these checks.

[Suggest a reproducible case](CONTRIBUTING.md) · [Source hashes](study/sources.json) · [Method and prior work](bench/README.md) · [Credits and changes](NOTICE)

Independent, AI-assisted work. [Apache 2.0](LICENSE) for original software and exercises. The adapted MoRoOp observations and graphics retain [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Sierra notice](LICENSE-sierra). Teaching thresholds are illustrative. Do not use a game result to accept real systems or bills.
