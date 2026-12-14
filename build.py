"""Build a static game, 24 readable case pages and bilingual teaching materials."""

import json
from pathlib import Path
import argparse
from base64 import b64encode
import hashlib
import re
from html import escape
from src.layout import (
    SITE,
    BASE,
    CODE,
    deck,
    path,
    suffix,
    head,
    mast,
    strings,
    catalog,
    promo,
    static_steps,
    solution,
    bottom,
    intro,
)
from src.words import TITLE, SUB, DESC


def src(name):
    return (BASE / "src" / name).read_text(encoding="utf8")


def data(o):
    return (
        json.dumps(o, separators=(",", ":"), ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace("&", "\\u0026")
    )


def game(i, cases, slug=""):
    c = next(t for t in cases if not slug or t["id"] == slug)
    z = strings(i)
    up = "../../" if slug else ("../" if i == 0 else "./")
    title = TITLE[i] + " · " + SUB[i] if not slug else c["title"] + " · " + TITLE[i]
    desc = DESC[i] if not slug else c["head"] + " " + c["rule"]
    base = head(i, up, slug, title, desc, src("style.css"))
    doc = (
        base
        + f"""<body class="play">
    {mast(i, up, slug)}
    <main class="bound" id="main">
    <section id="play" class="playzone" aria-label="{z["play"]}">
      <div class="stripe"><div class="roundnum"><b id="num">{c["number"]}</b> / 12</div>
       <div id="dots" class="dots" aria-hidden="true"></div>
       <button class="quiet only-js balance" id="balance" type="button">{z["score"]} <b id="tally">0</b> / 24</button>
       <span class="nojs">{SUB[i]}</span></div>
      <div class="split" id="split">
        <article id="brief">{intro(c, z)}</article>
        <section id="station" aria-label="{z["one"]}">{static_steps(c, z)}</section>
      </div>
      <div id="reveal">
      <details class="plain-solution"><summary>{z["both"]}</summary>{solution(c, z)}</details>
      </div>
      <div id="after" class="only-js actions">
        <a id="perma" href="{up + path(i, c["id"])}index.html">{z["perma"]} <span aria-hidden="true">↗</span></a>
        <button id="copy" type="button">{z["share"]} <span aria-hidden="true">⧉</span></button>
        <a id="poster" href="{up + path(i, c["id"])}pair.png" download rel="noopener noreferrer">{z["poster"]} <span aria-hidden="true">↓</span></a>
        <span id="seed"></span>
      </div>
    </section>
    {catalog(cases, i, up)}
    {promo(i, up)}
    </main>
    {bottom(i, up)}
    <dialog id="help" aria-labelledby="help-title">
      <h2 id="help-title">{z["how"]}</h2>
      <p>{z["roundtext"]}</p><p>{z["point"]}</p><p>{z["memory"]}</p>
      <p class="muted">{z["sharehint"]}</p>
      <form method="dialog"><button class="go">{z["close"]}</button></form>
    </dialog>
    <dialog id="results" aria-labelledby="rtitle"></dialog>
    <div id="toast" role="status" aria-live="polite"></div>
    <script type="application/json" id="config">{data(dict(z=z, deck=cases, site=SITE, title=TITLE[i], lang=suffix(i), initial=cases.index(c), up=up, source=CODE, hero=not slug))}</script>
    <script>{src("game.js")}</script></body></html>"""
    )
    return doc


def pages(all_pages=True):
    for i in (0, 1):
        cases = deck(i)
        for slug in [""] + [c["id"] for c in cases]:
            yield path(i, slug) + "index.html", game(i, cases, slug)
        if all_pages:
            from src.teach import teacher
            from src.report import report

            yield path(i, "class") + "index.html", teacher(i, cases)
            yield path(i, "lab") + "index.html", report(i)


def seal(content):
    # One inline program. No remote scripts, frames, data requests or trackers.
    (program,) = re.findall(r"<script>(.*?)</script>", content, re.S)
    digest = b64encode(hashlib.sha256(program.encode()).digest()).decode()
    policy = (
        "default-src 'none'; script-src 'sha256-" + digest + "'; "
        "connect-src 'none'; frame-src 'none'; object-src 'none'; "
        "style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'"
    )
    assert content.count("<head>") == 1
    return content.replace(
        '<meta charset="utf-8">',
        '<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="'
        + policy
        + '">',
        1,
    )


def build(dst, all_pages=True, check=False):
    def emit(path, content):
        blob = content.encode("utf8")
        if check:
            if not path.exists() or path.read_bytes() != blob:
                raise ValueError("Rebuild " + str(path.relative_to(dst)))
            return
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(blob)

    urls = []
    for key, content in pages(all_pages):
        dest = dst / key
        emit(dest, seal(content).rstrip() + "\n")
        urls.append(SITE + key.removesuffix("index.html"))
    if all_pages:
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        xml += (
            "".join(f"  <url><loc>{escape(u)}</loc></url>\n" for u in urls)
            + "</urlset>\n"
        )
        emit(dst / "sitemap.xml", xml)
    print(len(urls), "verified" if check else "fully rendered", "pages")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=BASE)
    p.add_argument("--game-only", action="store_true")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    build(args.out, not args.game_only, args.check)
