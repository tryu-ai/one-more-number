"""Render the model comparisons and a local-only two-run scoring tool."""

from __future__ import annotations
from html import escape
import json
from .layout import head, mast, bottom, BASE, CODE, path
from .labdata import study
from .words import TITLE


def src(f):
    return (BASE / "src" / f).read_text(encoding="utf8").strip()


def report(i, require_sampling=True):
    def t(a, b):
        return (a, b)[i]

    def link(dest, label):
        return f'<a href="{escape(dest, quote=True)}">{escape(label)}</a>'

    def file(f, label):
        return link(CODE + "/blob/main/" + f, label)

    def group(k, labels, current, name):
        choices = "".join(
            f'<button type="button" data-{k}="{key}" aria-pressed="{str(key == current).lower()}">{label}</button>'
            for key, label in labels
        )
        return f'<div role="group" class="switcher" aria-label="{name}">{choices}</div>'

    def table(title, headings, rows):
        cols = "".join('<th scope="col">' + escape(x) + "</th>" for x in headings)
        s = ""
        for name, *nums in rows:
            s += (
                '<tr><th scope="row">'
                + escape(name)
                + "</th>"
                + "".join(f"<td>{n:,}</td>" for n in nums)
                + "</tr>"
            )
        return f'<div class="tablewrap" role="region" aria-label="{title}" tabindex="0"><table><caption>{title}</caption><thead><tr>{cols}</tr></thead><tbody>{s}</tbody></table></div>'

    def section(k, tit, sub):
        return f'<div class="lhead"><p class="eyebrow">{k}</p><h2>{tit}</h2><p>{sub}</p></div>'

    d = study(i, require_sampling)
    title = t("会提问，也会改判吗？", "Will the verdict change?")
    subtitle = t(
        "同一个题面。只改关键记录，正确结论就应该从通过变成未通过。把两个版本分开问，模型能把两边都做对吗？",
        "Hold the rule fixed. Change one record so the verdict must flip. Ask in separate conversations. Does the model get both right?",
    )
    desc = t(
        "用相同题面、相反证据复测 3 个本地小模型。中英文完整结果和 144 条可导出的测试请求，支持本机评分和对比两个版本。",
        "One headline, two opposite verdicts. Test three small models on paired examples. Export 144 prompts, score offline and compare your own runs.",
    )
    labels = [
        ("plain", t("直接问", "Plain")),
        ("contrast", t("提醒考虑反例", "Consider opposites")),
    ]
    models = list(reversed(d["models"].items()))
    top = group("model", models, "next", t("测试模型", "Model"))
    frames = group("frame", labels, "plain", t("提问方式", "Instruction"))
    orders = t(
        "每格是一道题在一种语言和一种选项顺序下的两次判断。每行 12 格，左半中文，右半英文。",
        "Each cell represents a pair with the same answer order. One case per row. Six orders in Chinese, then six in English.",
    )
    comparison = []
    for m, name in d["models"].items():
        for key, short in labels:
            r = d["forced"][m + "-" + key]
            comparison.append(
                [
                    name + " · " + short,
                    *[r[k] for k in ("ask", "alt", "paired", "same", "joint")],
                ]
            )
    table1 = table(
        t("三份权重，两种问法", "Three checkpoints, two instructions"),
        [
            t("模型与问法", "Checkpoint and instruction"),
            t("选对问题", "Check"),
            t("等长改写", "Short"),
            t("两面都对", "Both right"),
            t("两面同答", "Same"),
            t("三项都对", "Joint"),
        ],
        comparison,
    )
    natural = []
    for name, mode in [
        (t("首字母限选", "Next letter"), "direct"),
        (t("直接生成", "Greedy"), "quick"),
        (t("开启思考", "Greedy + thinking"), "reason"),
    ]:
        info = d["natural"][mode]
        natural.append(
            [
                name,
                {"direct": 1, "quick": 96, "reason": 1536}[mode],
                *[
                    info[k]
                    for k in (
                        "valid",
                        "limit",
                        "format",
                        "ask",
                        "paired",
                        "joint",
                        "correct",
                        "generated",
                    )
                ],
            ]
        )
    sample = [
        [
            t("采样", "Sampled")
            + (t(" · 思考", " + thinking") if a["mode"] == "reason" else "")
            + (" *" if a["cap"] < 32768 else ""),
            a["cap"],
            *[
                a[k]
                for k in (
                    "valid",
                    "limit",
                    "format",
                    "ask",
                    "paired",
                    "joint",
                    "correct",
                    "tokens",
                )
            ],
        ]
        for a in d["sampling"]
    ]
    tab2 = table(
        t("Qwen3.5 · 4B，固定一套题序", "Qwen3.5 · 4B, one fixed set of orders"),
        [
            t("输出方式", "Decoding"),
            t("上限", "Cap"),
            t("有效", "Valid"),
            t("截断", "Limit"),
            t("格式错", "Format"),
            t("选问", "Check"),
            t("两面", "Both"),
            t("三项", "Joint"),
            t("答对", "Correct"),
            t("生成量", "Tokens"),
        ],
        natural + sample,
    )
    budget_intro = t("给更多时间呢？", "What if it can reason?")
    second_run = ""
    if d["sampling"]:
        fresh = d["sampling"][-1]
        assert (fresh["mode"], fresh["cap"]) == ("reason", 32768)
        budget_intro = t(
            f"另测 Qwen3.5 4B · 思考采样答对 {fresh['paired']} / 24 对",
            f"Qwen3.5 4B · Thinking + sampling, {fresh['paired']} / 24 pairs",
        )
        second_run = f"""<div class="bigclaim longrun">
         <div><b>{fresh["valid"]} / 144</b><span>{t("32,768 词元内的有效回答", "Valid replies within 32,768 tokens")}</span></div>
         <p>{t(f"同样开启思考，按模型卡通用参数采样并放宽上限。{fresh['limit']} 次截断，{fresh['format']} 次格式错。144 次里答对 {fresh['correct']} 次。24 对里正反都判对 {fresh['paired']} 对，其中还选对问题的有 {fresh['joint']} 对。每个请求只采样一次，同时改了两项设置。", f"Keep thinking on, switch to the model card’s general sampling settings and raise the cap. {fresh['limit']} length stops, {fresh['format']} malformed. {fresh['correct']} of 144 correct. Both verdicts were right in {fresh['paired']} of 24 pairs, including {fresh['joint']} with the right check. One sample per prompt. Two settings changed together.")}</p>
        </div>"""
    r = d["forced"]["next-plain"]
    intro = t(
        f"限定下一步只能选 A、B、C。Qwen3.5 4B 的 4 位版本在 144 次展示里选对了 {r['ask']} 次问题。即使直接给出关键记录，正反两面都判对的只有 {r['paired']} 对。",
        f"Choose the next letter from A, B or C. The 4-bit Qwen3.5 4B picked the decisive question on {r['ask']} of 144 displays. Given both records separately, it got both verdicts right in {r['paired']} pairs.",
    )
    setting = t(
        "均为 MLX 4 位文本测试。教学题共 12 道，双语与选项顺序都是重复观察。下方另测完整生成。",
        "All runs use 4-bit MLX in text mode. Only 12 authored cases. Languages and orders are repeated views. See free generation below.",
    )
    short = t("选对问题", "Correct check")
    correct = t("两面都对", "Both right")
    unchanged = t("两面同答", "Same verdict")
    elsewhere = t("不同但没全对", "Different, partly wrong")
    descLinks = " · ".join(
        [
            file("bench/plan.md", t("原计划", "Plan")),
            file("bench/models.json", t("权重版本", "Revisions")),
            file("bench/results/totals.csv", t("分语言结果", "Totals")),
            file("bench/results/detail.csv", t("每题明细", "Each item")),
            file("tests/recount.py", t("独立复算", "Recount")),
        ]
    )
    filelinks = " · ".join(
        file("bench/" + f, t(a, b))
        for f, a, b in [
            ("natural.md", "固定顺序", "Fixed orders"),
            ("sampling.md", "追加采样方案", "Sampling check"),
            ("free.py", "提取规则", "Extraction"),
            ("sample.py", "采样代码", "Sampler"),
        ]
    )

    def picker(v):
        name = t("第一份", "First run") if v == "a" else t("第二份", "Second run")
        return f"""<div class="fileblock"><label for="file-{v}" class="filepick">{name}<span>{t("选择文件", "Choose file")} ↗</span></label>
      <input type="file" class="readlabels" id="file-{v}" accept=".jsonl,.ndjson,.txt" aria-describedby="privacy status-{v}">
      <label class="choose preset" for="preset-{v}">{t("或选择实测", "Or use a saved run")}
      <select id="preset-{v}" aria-label="{name} · {t("内置实测", "Saved run")}"><option value="">{t("选择实测", "Select run")}</option></select></label>
      <div><span class="loadstatus" id="status-{v}" aria-live="polite"></span><button type="button" class="und" id="clear-{v}">{t("清除", "Clear")}</button></div></div>"""

    feedback = file(
        "CONTRIBUTING.md",
        t(
            "如何提交可公开的反例或运行记录",
            "Contribute a fictional case or a reproducible run",
        ),
    )
    data = (
        json.dumps(d, separators=(",", ":"), ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace("&", "\\u0026")
    )
    demo = (
        t("试试两次运行", "Compare two runs")
        if len(sample)
        else t("试试示例", "Try example")
    )
    online = t("独立实验，2026 年 12 月 14 日", "Independent experiment · 14 Dec 2026")
    return (
        head(
            i,
            "../../",
            "lab",
            title + " · " + TITLE[i],
            desc,
            src("style.css") + "\n" + src("lab.css"),
        )
        + f"""
<body class="lab">
{mast(i, "../../", "lab", "lab")}
<main id="main" class="bound">
<section class="lhero">
 <div>
 <p class="eyebrow">{online}</p>
 <h1>{title}</h1>
 <p class="lede">{subtitle}</p>
 <p id="story">{intro}</p>
 <div class="entrylinks"><a href="#score" class="labprimary">{t("试自己的模型", "Test your model")} ↓</a>{link("#budget", budget_intro)}</div>
 <p class="muted little">{setting}</p>
 </div>
 <article class="decisions">
  <p class="eyebrow">{t("首字母限选 · 关键证据分别给出", "Next letter · Each record supplied")}</p>
  <h2 id="modelname">Qwen3.5 · 4B<span> · {t("直接问", "Plain")}</span></h2>
  <div id="summaryStats" aria-live="polite" aria-atomic="true">
   <div class="displaydata"><strong id="npaired">2</strong><span>/ 144 {correct}</span></div>
   <div class="bars" aria-hidden="true" id="bargraph"></div>
   <div id="colorKey">
    <span><i class="ok"></i>{correct}<b id="paircount">2</b></span>
    <span><i class="miss"></i>{unchanged}<b id="samecount">131</b></span>
    <span><i class="mixed"></i>{elsewhere}<b id="mixcount">11</b></span>
   </div>
  </div>
  <p id="pairdesc">{t("固定选项顺序。第一份记录应该通过，第二份记录应该不通过。相同回答最多只能答对一面。", "At the same choice order, the first must pass and the second must fail. Repeating a verdict can get at most one right.")}</p>
 </article>
</section>
<section id="inspect">
 <div class="dplay">{top}{frames}</div>
 <div class="splitmetrics" id="keyStats" aria-live="polite">
 <div><span>{short}</span><b id="nask">105 / 144</b></div>
 <div><span>{t("改成等长选项后", "After matching length")}</span><b id="nalt">82 / 144</b></div>
 <div><span>{t("无证据时正确暂缓", "Abstain when missing")}</span><b id="nbare">83 / 144</b></div>
 <div><span>{t("选问和两判都对", "Check and both verdicts")}</span><b id="njoint">8 / 864</b></div>
 </div>
 <p class="explain">{t("144 次展示来自 12 道题 × 2 种语言 × 6 种排列。问哪一项和如何判定分别更换排列，所以联合分母是 24 × 6 × 6。用原问题计算联合结果。", "144 displays come from 12 cases × 2 languages × 6 permutations. Reorder question choices and verdict choices independently, so the joint denominator is 24 × 6 × 6. Joint scores use the original wording.")}</p>
 <details id="caseslist">
  <summary>{t("逐题查看 144 对判定", "Inspect all 144 paired decisions")}</summary>
  <p>{orders}</p>
  <p class="muted">{t("格内先写应通过时的回答，再写应不通过时的回答。✓ 通过，× 未通过，? 证据不足。选题名可打开原题。", "Each cell shows what the model said on the pass side, then the fail side. ✓ pass, × fail, ? insufficient evidence. Open a case by name.")}</p>
  <div id="casegrid"></div>
  <p id="breakdown"></p>
 </details>
 <noscript>{t("完整表格可直接阅读。改变设置和离线评分需要 JavaScript。", "The tables below are static. Interactive controls and scoring require JavaScript.")}</noscript>
</section>
<section id="order">
 {section("01 / 03", t("选对问题不代表用对信息", "Asking and using the answer"), t("两个语音系统各完成相同 900 道题中的 786 道。若替换后最多能丢 50 道旧能力，你会放行吗？还缺共同完成数。", "Two voice systems each succeed on 786 of the same 900 calls. The allowed loss is 50 calls the old system handled. To decide, ask for the overlap."))}
 <div class="passboards">
   <div><p>{t("共同完成 755 道", "755 in common")}</p><b>786 − 755 = 31</b><span>✓ {t("通过 · 构造对照", "Pass · constructed")}</span></div>
   <div><p>{t("共同完成 719 道", "719 in common")}</p><b>786 − 719 = 67</b><span>× {t("未通过 · 模拟记录", "Fail · simulation record")}</span></div>
 </div>
 <p class="explain">{link("../../" + path(i, "calls") + "index.html", t("打开语音题和来源", "Open the voice case and source"))} · {t("把两份记录分开问，每次只给其中一份。先前答案不会出现在下一题。", "Each call sees just one record and no previous answer.")}</p>
 {table1}
 <div class="reading">
  <p><strong>{t("短选项也会影响结果。", "Wording matters.")}</strong> {t("按字符数选最长项就能选对 98 / 144。把每题三项改为等长短语后，同样策略只有 48 / 144。按字词重合度选从 94 降至 66。这项追加测试也改变了措辞与具体程度，不能把变化都归因于长度。", "Taking the longest check alone scored 98 / 144. Rewriting each triple with equal character lengths brought that rule to 48 / 144. Lexical overlap went from 94 to 66. This follow-up also changes syntax and specificity, so it cannot isolate length.")}</p>
  <p><strong>{t("读表时先看输出方式。", "Check the output protocol.")}</strong> {t("每次都关掉思考，在 A、B、C 三个候选的下一词元分数中取最高分，并列按显示顺序。前四个分数满分各 144，最后一列满分 864。选项顺序、词元偏好和并列都可能影响结果。", "Thinking disabled. Take the highest next-token score among A, B and C. Resolve ties in display order. First four columns out of 144, last out of 864. Order, token preferences and ties can affect results.")}</p>
 </div>
 <p class="linksrow">{descLinks}</p>
</section>

<section id="budget">
 {section("02 / 03", t("允许生成后，先看答完了多少", "How often did it finish?"), t("固定每题每种语言的一套排列。每组独立问六次，24 组共 144 个请求。对比一字母限选与自由生成，格式不符和超过预算都算没答对。", "Fix one set of orders per case and language. Six fresh requests in each of 24 groups make 144 calls. Compare a constrained letter with free generation. Incorrect format and length stops both count as misses."))}
 <div class="bigclaim">
  <div><b>11 / 144</b><span>{t("1,536 词元内的有效回答", "Valid replies within 1,536 tokens")}</span></div>
  <p>{t("开启思考并贪心生成，只有 11 次给出有效字母，11 次都答对了。另 133 次达到长度上限。只统计完成者会得到 100%，以所有请求为分母只有 7.64%。", "With thinking enabled and greedy decoding, 11 responses returned valid letters. All 11 were right. The other 133 hit the limit. Accuracy among finishers was 100%, compared with 7.64% across requests.")}</p>
 </div>
 {second_run}
 {tab2}
 <p class="explain">{t("选问、两面、三项的分母各为 24。有效、截断、格式错、答对的分母各为 144。上限和生成量的单位都是词元。限选只读下一步分数，生成量记零。宽表可横向滚动。", "Check, Both and Joint are out of 24 each. Valid, Limit, Format and Correct are out of 144. Cap and Tokens count tokens. The first row only reads logits and generates no tokens. Scroll the table horizontally if needed.")}</p>
 <div class="reading">
 <p>{t("固定顺序下，直接限选与关闭思考的 96 词元贪心生成均选对 17 / 24 个问题，两面都对 1 / 24。开启思考时，模板和预算一起变了，独立效果没有分离。", "At these fixed orders, both the constrained choice and 96-token greedy run without thinking picked 17 of 24 checks and got both sides right in 1 of 24. Enabling thinking also changed the template and budget.")}</p>
 <p>{t("追加抽样用同一份 4 位权重，每种设置每题只跑一个种子。带 * 的行从较长记录按短上限截算，没有另外重跑。生成量含思考部分。只保留最终标签、终止方式与计数等元数据。", "The additional sampling check uses the same 4-bit checkpoint with a single seed per input and mode. Starred rows approximate shorter caps from those same traces. Token counts include thinking. Only labels and run metadata were retained.")}</p>
 </div>
 <p class="linksrow">{filelinks}</p>
</section>
<section id="score">
 {section("03 / 03", t("换成你的模型", "Test your own model"), t("拿走 144 个请求，每个请求开新对话。带回一份或两份答案，检查哪道题变好、哪道题丢了。网页在本机计分，不调用模型。", "Take 144 requests and start each in a fresh conversation. Return one or two sets of labels to find gains and losses. Scoring runs here. The page never calls a model."))}
 <div class="local">
  <div class="entrylinks">
   <button type="button" id="exportJobs" class="labprimary">{t("下载 144 题", "Get 144 prompts")} ↓</button>
   <button type="button" id="example" class="und">{demo}</button>
   <button type="button" id="format" class="und">{t("示例答案文件", "Example output file")} ↓</button>
  </div>
  <details id="schema">
   <summary>{t("模型怎么跑？文件长什么样？", "How to run and format the answers")}</summary>
   <p>{t("请求文件按不透明编号排序，每行只有 id 和 prompt。按原样输入提示，别把答案、关联题或上轮对话带给模型。示例答案来自 96 词元那次实测，包含错误。", "Requests are sorted by opaque ID with only id and prompt. Pass each prompt unchanged, without solutions, related cases or chat history. Example labels are the actual 96-token run, including its mistakes.")}</p>
   <pre><code>{escape(json.dumps(dict(id=next(iter(d["tasks"])), answer="A"), separators=(",", ":")))}</code></pre>
   <p>{t("上面只示范格式。答案为 UTF-8 JSONL，最多 128 KiB。每行用题目原 id，只允许 A、B、C、limit、format、error。不要贴推理或原文。漏答计错。重复编号和未知字段会拒绝整份文件。", "Example shape only. Use UTF-8 JSONL up to 128 KiB with the original id. Allowed labels are A, B, C, limit, format and error. Omit prose and reasoning. Missing answers count as incorrect. Duplicate IDs or extra fields invalidate the file.")}</p>
   <p>{link(CODE + "/tree/main/bench", t("命令行与本地服务示例", "CLI and local server notes"))} · {file("bench/portable.py", t("标准库评分器", "Standard-library scorer"))}</p>
  </details>
  <p class="little muted">{t("内置实测均来自 Qwen3.5 4B 四位量化版。名称里的数是最大输出词元数。选择实测会替换这一栏的现有结果。", "Saved runs use the 4-bit Qwen3.5 4B. Numbers denote output caps. Choosing a run replaces that column.")}</p>
  <div class="filechoices">{picker("a")}{picker("b")}</div>
  <p class="little muted" id="privacy">{t("只导入答案标签，别选聊天导出或日志。网页不上传文件，也不自动保存。关闭页面前可另存计分结果。", "Choose only labels. Keep chat exports and logs out. The page neither uploads files nor saves them automatically. Save a score report before closing if needed.")}</p>
  <p role="alert" id="scoreError" hidden></p>
  <div id="scores" hidden>
   <h3 tabindex="-1" id="rhead">{t("本次复核", "Run summary")}</h3>
   <p id="rcontext" aria-live="polite"></p>
   <div id="rrows"></div>
   <div id="swings"></div>
   <p id="fourth" class="muted"></p>
   <details id="checkeach"><summary>{t("逐条核原题和字母", "Review prompts and labels")}</summary>
   <label class="choose" for="taskid">{t("题目与语言", "Case and language")}<select id="taskid"></select></label>
   <div id="prompts"></div></details>
   <button class="labprimary" id="exportScores" type="button">{t("下载复核结果", "Save results")} ↓</button>
  </div>
 </div>
 <div class="caveats">
  <h3>{t("别把它当成通用排名", "Limits of this test")}</h3>
  <p>{t("原计划是小型诊断。完整生成、等长问法和采样都是后续检查。这些公开题可被记住，量化误差、模板和语言都会改变结果。选项固定、只有十二类题，不能代表生产环境、人类表现或其他模型。不得从小样本推断普遍能力。", "The first protocol is a small diagnostic. Free generation, short labels and sampling are follow-ups. Public cases can be memorized. Quantization, templates and language matter. Twelve fixed cases cannot stand in for deployments, humans or other models.")}</p>
  <p>{t("如果要检验实际助手，先写自己的验收标准，为相同题面构造两份能独立复核且结论相反的记录，再加一份只能回答证据不足的记录。测试前留出未公开的题。", "For an actual assistant, write your acceptance rule first. Make two verifiable records that force opposite answers under the same headline. Add one where the evidence cannot decide. Reserve unseen cases before testing.")}</p>
  <p class="linksrow">{feedback} · {file("bench/README.md", t("复现与相关工作", "Methods and related work"))} · {link("../../" + path(i, "class") + "index.html", t("课堂纸质版", "Print for class"))}</p>
 </div>
</section>
</main>
{bottom(i, "../../", "lab")}
<script type="application/json" id="labdata">{data}</script>
<script>{src("score.js")}
{src("lab.js")}</script></body></html>
"""
    )
