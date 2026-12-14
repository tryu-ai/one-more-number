"""Build printable pairs and local SVG codes to put two groups in opposite worlds."""

from hashlib import sha256
from html import escape
from itertools import permutations
import segno
from .layout import SITE, BASE, head, mast, bottom, path, strings
from .words import TITLE

MASK = (1 << 32) - 1


def order(seed, n):
    k = (int(seed) ^ ((n + 7) * 0x9E3779B1)) & MASK

    def rand():
        nonlocal k
        k ^= (k << 13) & MASK
        k ^= k >> 17
        k ^= (k << 5) & MASK
        return k

    rand()
    rand()
    pos = [0, 1, 2]
    for i in (2, 1):
        j = rand() % (i + 1)
        pos[i], pos[j] = pos[j], pos[i]
    return tuple(pos), (rand() >> 13) & 1


def paired(n):
    """Same order in left and right groups. Each side passes half the time."""
    idx = (4, 0, 5, 3, 1, 2, 0, 3, 2, 4, 5, 1)[n]
    menu = tuple(permutations(range(3)))[idx]
    a = (1, 0, 0, 1, 0, 1, 1, 0, 0, 0, 1, 1)[n]
    seedlist = [None, None]
    for j in range(1000):
        seed = (
            int(sha256(f"paper-{n}-{j}".encode()).hexdigest()[:12], 16) % 900000
            + 100000
        )
        perm, v = order(seed, n)
        if perm == menu and not seedlist[v ^ a]:
            seedlist[v ^ a] = seed
            if all(seedlist):
                return menu, a, seedlist
    raise ValueError(n)


def qr(url):
    """Pure vector output. The four-module quiet zone is part of the image."""
    g = segno.make(url, micro=False, error="m", boost_error=False)
    size = g.symbol_size()[0]
    commands = []
    for y, row in enumerate(g.matrix_iter(border=4, scale=1)):
        x = 0
        arr = list(row)
        while x < size:
            if not arr[x]:
                x += 1
                continue
            j = x + 1
            while j < size and arr[j]:
                j += 1
            commands.append(f"M{x} {y}h{j - x}v1H{x}Z")
            x = j
    return f'<svg viewBox="0 0 {size} {size}" shape-rendering="crispEdges" aria-hidden="true"><rect width="{size}" height="{size}" fill="white"/><path fill="#102820" d="{"".join(commands)}"/></svg>'


def pairlinks(i, c, seeds):
    out = ""
    for j, code in enumerate(seeds):
        u = SITE + path(i, c["id"]) + "?round=" + str(code)
        tag = ("组别", "Group")[i] + " " + ("A", "B")[j]
        out += f"""<a class="scan" href="{u}" rel="noopener noreferrer" target="_blank">
              {qr(u)}<span><b>{tag}</b><br><small>{code}</small></span></a>"""
    return '<div class="codes">' + out + "</div>"


def student(i, c, n):
    def t(z, e):
        return (z, e)[i]

    z = strings(i)
    menu, a, seeds = paired(n)
    opts = "".join(f"<li>{escape(c['choices'][k])}</li>" for k in menu)
    foot = t("我选第 ___ 项。理由", "Check # ___  ·  Reason")
    choose = t(
        "□ 通过　□ 未通过　□ 证据不足", "□ Pass　□ Fail　□ Insufficient evidence"
    )
    return f"""<article class="exercise student" id="card-{c["id"]}" data-pair="{n + 1}">
    <div class="tagrow"><span class="eyebrow">{c["number"]} / 12</span>{c["tag"]}</div>
    <h2>{escape(c["title"])}</h2>
    <p>{escape(c["head"])}</p><p><b>{z["context"]} · </b>{escape(c["rule"])}</p>
    <div class="choicebox"><div>
    <b>{z["pick"]}</b><ol>{opts}</ol></div>{pairlinks(i, c, seeds)}</div>
    <div class="write"><span>{foot}</span></div><p class="boxes">{choose}</p>
    <div class="noteline">{t("我拿到的记录", "Record received")}</div>
    <div class="noteline">{t("计算，或还缺的事实", "Working or missing evidence")}</div>
    </article>"""


def key(i, c, n):
    def t(z, e):
        return (z, e)[i]

    z = strings(i)
    menu, a, seeds = paired(n)
    right = menu.index(0) + 1
    lines = []
    for j, k in enumerate(menu):
        if k == 0:
            for letter, world in (("A", a), ("B", 1 - a)):
                lines.append(
                    f"<tr><th>{j + 1} · {letter}</th><td>{escape(c['answers'][0][world])}</td></tr>"
                )
        else:
            lines.append(
                f"<tr><th>{j + 1} · A+B</th><td>{escape(c['answers'][k][0])}</td></tr>"
            )
    steps = ""
    for letter, v in (("A", a), ("B", 1 - a)):
        label = z["no" if v else "yes"]
        steps += f"<p><b>{letter} · {label}　</b>{escape(c['math'][v])}</p>"
    return f"""<article class="exercise instructor" id="key-{c["id"]}" data-pair="{n + 1}">
     <div class="tagrow"><span class="eyebrow">{c["number"]} / 12</span>{c["tag"]}</div>
     <h2>{t("关键问题", "Check")} {right} · {escape(c["q"][0])}</h2>
     <table><caption>{t("只读被选中的行。A+B 表示两组相同。", "Read only the selected row. A+B applies to both groups.")}</caption><tbody>{"".join(lines)}</tbody></table>
     <div class="work">{steps}</div><p class="ruleNote">{escape(c["why"])}</p>
     <p class="take-home"><b>{t("带走一句", "Takeaway")} · </b>{escape(c["tip"])}</p>
     <p class="paperCredit">{escape(c["credit"])} <a href="{SITE + path(i, c["id"])}">{t("查看证据", "Evidence")}</a></p>
    </article>"""


def teacher(i, cases):
    def t(z, e):
        return (z, e)[i]

    def asset(f):
        return (BASE / "src" / f).read_text(encoding="utf8")

    name = t("两组人，一份题面", "Two groups. One brief.")
    z = strings(i)
    descr = t(
        "12 道同题异解的课堂练习。学生页与教师用的补充记录分开，支持 A4 打印和双组扫码。",
        "A printable 12-case teaching kit. Two QR codes, identical questions, opposite decisions. Student sheets and a separate facilitator key.",
    )
    sheets = ""
    for tag, func in (("student", student), ("key", key)):
        title = (
            t("学员页", "Student sheets")
            if tag == "student"
            else t("主持人用", "Facilitator key")
        )
        note = (
            t(
                "先选一项，再向主持人要对应记录。也可扫码进自己的组。",
                "Pick a check, then ask for its record. Or scan your group code.",
            )
            if tag == "student"
            else t(
                "只给一条记录。非关键项都应选择证据不足。",
                "Give only the requested record. Both other checks require abstention.",
            )
        )
        for j in range(0, 12, 2):
            pp = j // 2 + 1
            sheets += f"""<section class="sheetpage {tag}-page" id="{tag}-{pp}" data-sheet="{pp}">
            <div class="paperHead"><b>{TITLE[i]}　/　{title}</b><span>{pp} / 6</span></div>
            <div class="note">{note}</div>
            {func(i, cases[j], j)}{func(i, cases[j + 1], j + 1)}
            <div class="paperFoot"><span>tryu-ai · {t("教学情景，详见署名与来源", "Teaching scenarios · see sources & credits")}</span><a href="{SITE}">{SITE.split("//")[1]}</a></div></section>"""
    opts = "".join(
        f'<option value="{j + 1}">{j + 1:02} · {c["tag"]}</option>'
        for j, c in enumerate(cases)
    )
    posters = "".join(
        f'<a href="../../{path(i, c["id"])}pair.png" download="one-more-{c["id"]}-{("zh", "en")[i]}.png">{c["number"]} · {escape(c["tag"])}</a>'
        for c in cases
    )
    return (
        head(
            i,
            "../../",
            "class",
            name + " · " + TITLE[i],
            descr,
            asset("style.css") + asset("teach.css"),
        )
        + f"""
    <body class="kit">{mast(i, "../../", "class", "kit")}
    <main id="main" class="bound">
    <div class="classhead">
    <p class="eyebrow">{t("12 个案例 · 每题约 5 分钟", "12 cases · about five minutes per case")}</p><h1>{name}</h1>
    <p>{t("每题有两个组别。各组先选一条记录，再决定证据是否足够。两组拿到的汇总相同，只有最关键的一条记录会不同。", "Both groups see the same brief. Each can request one record before deciding whether there is enough evidence to act. Only the decisive record differs.")}</p>
    <div class="runlist"><div><b>01　{t("先分组", "Assign groups")}</b><p>{t("任选一题。投屏让两组各扫一张码，或发同样的学员页，在纸上标 A 或 B。", "Pick one case. Project both codes, one per group. Or hand out the same sheet and label each copy A or B.")}</p></div>
    <div><b>02　{t("只给一条", "Give one fact")}</b><p>{t("请各组先写下为什么查这一项。纸上练习只读答案页对应的那一行。", "Ask each group to justify its choice. On paper, read only the selected line from the key.")}</p></div>
    <div><b>03　{t("换一份记录", "Switch records")}</b><p>{t("找对问题得一分，判断有依据再得一分。交换关键记录，说明为什么会改判。", "One point for the check and one for a justified verdict. Trade the key records and explain why a verdict would change.")}</p></div></div>
    <p class="muted">{t("纸质练习无需联网。扫码打开公开练习，不提交答案。每套六页，每页两题，适用 A4 纵向。可关闭打印页眉页脚。", "Paper works offline. Scanning opens the public game and submits no answers. Each six-page A4 set has two cases per page. Disable browser page headers for a clean print.")}</p>
    <details class="posters"><summary>{t("下载双人题卡 · 12 张 PNG", "Get the two-player cards · 12 PNGs")}</summary>
    <p>{t("发一张图让大家先选问题，再分两组扫码。两个码和下方对应的学员页相同。", "Share one image and ask for a choice before scanning. The two codes match the groups on each student sheet.")}</p>
    <div>{posters}</div></details>
    <div class="kit-controls">
    <label>{t("范围", "Cases")} <select id="pickcase"><option value="0">{t("全部 12 题", "All 12 cases")}</option>{opts}</select></label>
    <label>{t("版本", "Edition")} <select id="kind"><option value="student">{t("学员页", "Student")}</option><option value="key">{t("主持人用", "Facilitator")}</option><option value="both">{t("两套都要", "Both")}</option></select></label>
    <button class="go" id="printkit">{z["print"]}</button></div>
    <noscript>{t("脚本关闭时下列前六页用于发放，后六页给主持人。", "Scripts are off. Distribute pages 1–6 and hold back pages 7–12.")}</noscript>
    </div>
    <div id="pages">{sheets}</div>
    </main>{bottom(i, "../../", "kit")}
    <script>{asset("teach.js")}</script></body></html>"""
    )
