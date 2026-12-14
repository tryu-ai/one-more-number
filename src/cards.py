"""Self-contained layout for the static sharing cards. Render with tests/cards.py."""

from html import escape
from .layout import BASE, SITE, logo
from .teach import paired, qr
from .words import TITLE, SUB


def base(i, content, shape):
    lang = ("zh-Hans", "en")[i]
    style = (BASE / "src/cards.css").read_text(encoding="utf8")
    return f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><style>{style}</style><title>{TITLE[i]}</title></head><body class="{shape}">{content}</body></html>'


def brand(i, c, text=None):
    return f"<header>{logo()}<strong>{TITLE[i]}</strong><span>{text or c['tag']}</span><b>{c['number']} / 12</b></header>"


def credit(i, c):
    if c["id"] == "clock":
        return (
            "改编自 Jan-Felix Klein · MoRoOp (2026) · CC BY 4.0",
            "Adapted from Jan-Felix Klein · MoRoOp (2026) · CC BY 4.0",
        )[i]
    if c["id"] == "calls":
        return (
            "Sierra τ³-Voice · 模拟数据与构造情景",
            "Sierra τ³-Voice · simulated and constructed",
        )[i]
    if c["id"] in ["rank", "mix"]:
        return ("ArmnetBench · 教学改编", "Adapted from ArmnetBench")[i]
    return (
        "教学情景 · 游戏内附来源和条件",
        "Teaching case · sources and limits in the game",
    )[i]


def poster(i, c, j):
    def t(a, b):
        return (a, b)[i]

    menu, _, seeds = paired(j)
    where = SITE + ("zh", "en")[i] + "/" + c["id"] + "/"
    qs = "".join(
        f"<li><b>{n + 1}</b><span>{escape(c['choices'][k])}</span></li>"
        for n, k in enumerate(menu)
    )
    codes = ""
    for letter, seed in zip("AB", seeds):
        url = where + "?round=" + str(seed)
        codes += f'<div class="code">{qr(url)}<strong>{letter}</strong><small>{seed}</small></div>'
    return base(
        i,
        f"""{brand(i, c)}
    <main>
    <h1>{escape(c["title"])}</h1>
    <div class="plate"><div><b>{c["stat"]}</b><span>{c["caption"]}</span></div>{c["art"]}</div>
    <div class="facts"><p>{escape(c["head"])}</p><p><b>{t("条件", "Rule")}　</b>{escape(c["rule"])}</p></div>
    <section><h2>{t("只能再查一项，你会选哪个？", "You can check one fact. Which one?")}</h2><ol>{qs}</ol></section>
    </main>
    <div class="row">
      <div class="pitch"><h2>{t("同一题，两份记录", "One brief. Two records.")}</h2>
       <p>{t("各扫一个码，做完再对答案。", "Scan different codes. Compare answers.")}</p>
       <p class="site">{where.split("//")[1]}</p></div>
      {codes}
    </div>
    <footer><span>{credit(i, c)}</span><b>tryu-ai</b></footer>""",
        "tall",
    )


def cover(i, c, flavor="case"):
    def t(a, b):
        return (a, b)[i]

    common = flavor in ("home", "class", "lab")
    title = (
        t("只能再问一项，<br>你会选哪个？", "One more fact.<br>Which one?")
        if flavor == "home"
        else t("两组人，<br>一份题面。", "Two groups.<br>One brief.")
        if flavor == "class"
        else t("会提问，<br>也会改判吗？", "Will the verdict<br>change?")
        if flavor == "lab"
        else escape(c["title"])
    )
    meter = (
        t("12 题", "12")
        if flavor in ("home", "class")
        else "144"
        if flavor == "lab"
        else c["stat"]
    )
    unit = (
        t("同题异解", "bilingual puzzles")
        if flavor == "home"
        else t("每题双组扫码", "pairs of group codes")
        if flavor == "class"
        else t("条可导出请求", "exportable prompts")
        if flavor == "lab"
        else c["caption"]
    )
    topic = (
        t("双语挑战", "The challenge")
        if flavor == "home"
        else t("课堂版", "Teaching kit")
        if flavor == "class"
        else t("模型实测", "Model study")
        if flavor == "lab"
        else c["tag"]
    )
    hint = (
        t("三组小模型实测 · 支持本机评分", "Three local checkpoints · score your own")
        if flavor == "lab"
        else t(
            "双语练习 · 学员和主持人分册", "Printable learner sheets and answer keys"
        )
        if flavor == "class"
        else SUB[i]
        if common
        else t("你只能再查一项。", "You have one check left.")
    )
    ck = t("在线玩 · 可离线", "Play online or offline") if common else credit(i, c)
    topper = (
        brand(i, {**c, "number": "12"}, topic).replace(
            "<b>12 / 12</b>", "<b>ZH + EN</b>"
        )
        if common
        else brand(i, c)
    )
    return base(
        i,
        f"""{topper}
    <main><article><h1>{title}</h1><p>{hint}</p></article>
    <div class="plate"><div><b>{meter}</b><span>{unit}</span></div>{c["art"]}</div>
    </main>
    <footer><span>{ck}</span><b>tryu-ai</b></footer>""",
        "wide",
    )
