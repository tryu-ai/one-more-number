# Bring a counterexample · 欢迎提交反例

One useful contribution is a case where the same headline fits two stories. Make both checkable in a minute. You can also show an error in an existing case, or report a run of the [144 prompts](bench/README.md). [Open a public issue](https://github.com/tryu-ai/one-more-number/issues/new) in either language. It is fine to write in plain text.

## A new case

1. What must someone decide? State one exact rule and the shared quantities, including units, scope and time.
2. List three records we could ask for. Just one can resolve the question.
3. Show two feasible sets of numbers. The decisive record gives opposite verdicts. The other two records must each remain identical across both sets.
4. Work both answers by hand. Include an equality case if the boundary matters.
5. Use invented numbers or cite an openly licensed public source with permission for adaptation. Label changes. Include a counterexample if a more obvious test fails.

## A run

Give the public model and revision, protocol, sampling settings, output cap, template and token extraction rule. Report how many of 144 were valid, cut off, malformed, failed or missing. Count correct checks, both verdicts and all three separately out of 24. Include regressions. Label any prompt changes separately. The optional [loopback client](bench/loopback.py) keeps answer labels only.

## Privacy

GitHub issues are public. Skip names, affiliations, contact details, log files, conversation text, hidden reasoning, billing data and identifiers. A made-up input that reproduces an error is ideal. Use the Apache-2.0 license for original contributions and preserve third-party terms. No need for a promotional link.

## 中文

适合的题能在一分钟里看懂。有一条判据、一组公开汇总、三个可选问题。给出两份算得通的底稿。关键问题的回答会令结论翻转，另外两项在两份底稿里各自保持一致。写清单位、时间、边界和算式。尽量用虚构数字，改编时注明来源、许可和改动。

复跑时说明模型与版本、模板、采样设置、输出上限和答案提取方法。把截断、格式错、缺失和请求出错单列。给出 144 次中答对数，再给出 24 对中的提问、双判和三项都对数。保留退步项。

公开反馈请用[项目讨论入口](https://github.com/tryu-ai/one-more-number/issues/new)。不要提交个人经历、机构名称、聊天记录、内部题库、真实账单或联系方式。若只需本机复核，直接使用[离线评分页](https://tryu-ai.github.io/one-more-number/zh/lab/#score)。
