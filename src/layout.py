"""Shared static components for the web, reader and paper editions."""

from html import escape
from pathlib import Path
import json
from .charts import chart
from .art import art, CAPTIONS
from .words import KINDS, NAMES, TITLE, STRINGS

BASE = Path(__file__).resolve().parents[1]
SITE = "https://tryu-ai.github.io/one-more-number/"
CODE = "https://github.com/tryu-ai/one-more-number"
OWNER = "https://tryu-ai.github.io/"
RAW = json.loads((BASE / "cases.json").read_text(encoding="utf8"))
MENUS = json.loads((BASE / "bench/equal.json").read_text(encoding="utf8"))
SOURCE_FILES = {
    "calls": "same-call/comparisons.csv",
    "cash": "robot-data-planner/terms/example.csv",
    "stock": "robot-data-planner/tiny.csv",
    "rank": "first-three/results/forecasts.json",
    "click": "twinclick/results/score.json",
    "merge": "where-to-contribute/cohorts.json",
    "mix": "robot-shiftmix/data/armnet.csv",
    "clock": "robot-queue-replay/deadline/data/kits.csv",
    "payout": "same-total/example-a.csv",
}
MANIFEST = json.loads((BASE / "study/sources.json").read_text())


def url_for(key):
    rev = MANIFEST[key][0]
    repo, rest = key.split("/", 1)
    return f"https://github.com/tryu-ai/{repo}/blob/{rev}/{rest}"


def strings(i):
    return {k: v[i] for k, v in STRINGS.items()}


def path(i, slug=""):
    if slug:
        return ("zh/", "en/")[i] + slug + "/"
    return ("zh/", "")[i]


def suffix(i):
    return ("zh", "en")[i]


def logo():
    return '<span class="logo" aria-hidden="true"><svg viewBox="0 0 40 40"><path fill="#133e39" d="M0 4h16v32H0z"/><path fill="#e66240" d="M21 4a16 16 0 0 1 0 32z"/><circle fill="#f8f7ef" cx="8" cy="13" r="3"/></svg></span>'


def landing_link(i, up):
    return up + path(i) + "index.html"


def mast(i, up, slug="", mode="game"):
    z = strings(i)
    back = landing_link(i, up)
    jump = "#catalog" if mode == "game" else back + "#catalog"
    dest = up + path(1 - i, slug) + "index.html"
    home = (
        f'<a class="brand file-link" href="{back}">{logo()}<span>{TITLE[i]}</span></a>'
    )
    nav = f'<a class="nav-cases" href="{jump}">{z["all"]}</a>'
    for name, key in (("class", "guide"), ("lab", "lab")):
        if slug != name:
            nav += f'<a class="nav-{name} file-link" href="{up + path(i, name)}index.html">{z[key]}</a>'
    if mode == "game":
        nav += f'<button class="only-js quiet" id="how" aria-haspopup="dialog">{z["how"]}</button>'
    langtag = ("en", "zh-Hans")[i]
    nav += f'<a lang="{langtag}" hreflang="{langtag}" class="locale file-link" href="{dest}">{z["lang"]} <span aria-hidden="true">↗</span></a>'
    return f'<a class="skip" href="#main">{z["skip"]}</a><header class="top"><div class="bound topin">{home}<nav aria-label="{z["jump"]}">{nav}</nav></div></header>'


def head(i, up, slug, title, desc, css, picture=""):
    link = SITE + path(i, slug)
    photo = picture or (
        link + "preview.png"
        if slug
        else SITE + ("preview-zh.png" if i == 0 else "preview.png")
    )
    return f"""<!doctype html>
<html lang="{("zh-Hans", "en")[i]}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc, quote=True)}">
<meta name="theme-color" content="#f8f7ef">
<meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light">
<link rel="canonical" href="{link}">
<link rel="alternate" hreflang="zh-Hans" href="{SITE + path(0, slug)}">
<link rel="alternate" hreflang="en" href="{SITE + path(1, slug)}">
<link rel="alternate" hreflang="x-default" href="{SITE + path(1, slug)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E%3Cpath fill='%23133e39' d='M0 4h16v32H0z'/%3E%3Cpath fill='%23e66240' d='M21 4a16 16 0 0 1 0 32z'/%3E%3C/svg%3E">
<meta property="og:type" content="website">
<meta property="og:locale" content="{("zh_CN", "en_US")[i]}">
<meta property="og:site_name" content="{TITLE[i]}">
<meta property="og:url" content="{link}">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(desc, quote=True)}">
<meta property="og:image" content="{photo}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{escape(title, quote=True)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{photo}">
<meta name="twitter:image:alt" content="{escape(title, quote=True)}">
<style>{css.strip()}</style>
</head>
"""


def credit(c, i):
    links = []
    k = c["id"]
    if k in SOURCE_FILES:
        keys = [SOURCE_FILES[k]]
        if k == "payout":
            keys.append("same-total/example-b.csv")
        links += [(url_for(key), key.split("/")[-1]) for key in keys]
    if k == "rank":
        links.append(
            (CODE + "/blob/main/study/proof.py", ("置换验算", "Permutation proof")[i])
        )
    if k == "clock":
        links += [
            ("https://doi.org/10.71775/kth.vx0cq-w7h93", "MoRoOp"),
            ("https://creativecommons.org/licenses/by/4.0/", "CC BY 4.0"),
        ]
    if k == "calls":
        links.append(
            (
                "https://github.com/sierra-research/tau2-bench/tree/d92229001ad574251e4696545abcae1e74c3edaf",
                "Sierra",
            )
        )
    if k in ("rank", "mix"):
        links.append(("https://arxiv.org/abs/2611.03168", "ArmnetBench"))
    links.append((CODE + "/blob/main/NOTICE", ("署名与改动", "Credits & changes")[i]))
    return (
        '<div class="refs">'
        + "".join(
            f'<a target="_blank" rel="noopener noreferrer" href="{url}">{escape(s)}</a>'
            for url, s in links
        )
        + "</div>"
    )


def project(c, i):
    p = c["project"]
    if not p:
        return ""
    slug = suffix(i)
    return OWNER + p + "/#" + slug


def card(c, i, number):
    short = MENUS[c["id"]][i]
    return dict(
        id=c["id"],
        number=f"{number:02}",
        stat=c["stat"],
        tag=NAMES[c["id"]][i],
        theme=c["section"],
        topic=KINDS[c["section"]][i],
        art=art(c["id"]),
        title=c["title"][i],
        head=c["head"][i],
        rule=c["rule"][i],
        caption=CAPTIONS[c["id"]][i],
        choices=short,
        q=[v[i] for v in c["checks"]],
        answers=[[s[i] for s in q] for q in c["findings"]],
        math=[s[i] for s in c["math"]],
        results=[v[i] for v in c["results"]],
        label=c["label"][i],
        why=c["why"][i],
        tip=c["takeaway"][i],
        credit=c["credit"][i],
        refs=credit(c, i),
        charts=[chart(c["id"], i, v) for v in (0, 1)],
        source=project(c, i),
        real=c["real"],
    )


def deck(i):
    return [card(c, i, j + 1) for j, c in enumerate(RAW)]


def intro(c, z):
    return f"""<div class="tagrow"><span class="eyebrow topic {c["theme"]}">{c["topic"]}</span><span>{c["tag"]}</span></div>
<h1 class="case-title" tabindex="-1">{escape(c["title"])}</h1>
<div class="plate"><div><div class="mass">{c["stat"]}</div><div class="unit">{c["caption"]}</div></div>{c["art"]}</div>
<p class="setup">{escape(c["head"])}</p>
<p class="rule"><b>{z["context"]}</b><span>{escape(c["rule"])}</span></p>"""


def static_steps(c, z):
    order = (1, 2, 0)
    questions = "".join(f"<li>{escape(c['q'][p])}</li>" for p in order)
    return f"""<div class="askbox"><p class="stepname">{z["one"]}</p>
<h2>{z["pick"]}</h2><ol class="simple-questions">{questions}</ol><p class="muted">{z["without"]}</p></div>"""


def origin(c, z):
    target = (
        f'<a class="go small" href="{c["source"]}" target="_blank" rel="noopener noreferrer">{z["open"]} ↗</a>'
        if c["source"]
        else ""
    )
    return f"""<aside class="origin"><b>{z["credit"]}</b><p>{escape(c["credit"])}</p>
{c["refs"]}{target}</aside>"""


def solution(c, z):
    boxes = ""
    for v in (0, 1):
        badge = z["noted"] if c["real"] == v else z["invent"]
        boxes += f"""<section class="world w{v}">
<span class="kind">{z[("yes", "no")[v]]} · {badge}</span>
<h3>{c["results"][v]}</h3><p class="muted">{c["label"]}</p>
<p>{escape(c["answers"][0][v])}</p>{c["charts"][v]}<p>{escape(c["math"][v])}</p></section>"""
    return f"""<h2>{escape(c["q"][0])}</h2><div class="worlds">{boxes}</div>
<p>{escape(c["why"])}</p><p><strong>{escape(c["tip"])}</strong></p>{origin(c, z)}"""


def bottom(i, up, mode="game"):
    z = strings(i)
    return f"""<footer class="bound foot">
<div class="footlinks"><a href="{CODE}">{z["source"]} ↗</a>
<a class="file-link" href="{up + path(i)}index.html" download="one-more-{suffix(i)}.html">{z["download"]} ↓</a>
<a href="{CODE}/blob/main/CONTRIBUTING.md">{z["feedback"]} ↗</a></div>
<p>{z["network"]}</p><p>{z["privacy"]}</p><p>{z["disclaimer"]}</p><p>{z["independent"]} · 2026</p>
</footer>"""


def catalog(cases, i, up):
    z = strings(i)
    cards = ""
    for j, c in enumerate(cases):
        href = up + path(i, c["id"]) + "index.html"
        cards += f"""<a href="{href}" class="casepick {c["theme"]}" data-case="{j}">
<span class="smallno">{c["number"]}</span>
<span class="cname"><small>{c["tag"]}</small><b>{escape(c["title"])}</b></span>
<span class="scorebadge" aria-hidden="true">↗</span></a>"""
    return f"""<section id="catalog" class="catalog"><div class="sec">
<span class="eyebrow">12 / 12</span>
<h2>{z["indexHeading"]}</h2><p>{z["indexText"]}</p></div><div class="shelf">{cards}</div></section>"""


def promo(i, up):
    z = strings(i)
    return f"""<section class="promos"><div><span class="eyebrow">{z["guide"]}</span><h2>{z["team"]}</h2>
<p>{z["teachText"]}</p><a class="go file-link" href="{up + path(i, "class")}index.html">{z["teacher"]} ↗</a></div>
<div><span class="eyebrow">{z["lab"]}</span><h2>{z["experiment"]}</h2>
<p>{z["studyText"]}</p><a class="go file-link" href="{up + path(i, "lab")}index.html">{z["evidence"]} ↗</a></div></section>"""
