"""Render 24 challenge cards and 30 link previews, or verify QR destinations offline."""

from __future__ import annotations
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.cards import cover, poster  # noqa: E402
from src.layout import SITE, path, deck  # noqa: E402
from src.teach import paired  # noqa: E402


def paths():
    for i, lang in enumerate(["zh", "en"]):
        cases = deck(i)
        for j, c in enumerate(cases):
            route = path(i, c["id"])
            urls = {SITE + route + "?round=" + str(seed) for seed in paired(j)[2]}
            yield route + "pair.png", poster(i, c, j), urls
            yield route + "preview.png", cover(i, c), set()
        yield (
            ("preview-zh.png" if i == 0 else "preview.png"),
            cover(i, cases[0], "home"),
            set(),
        )
        for v, k in [("lab", 11), ("class", 7)]:
            yield path(i, v) + "preview.png", cover(i, cases[k], v), set()


def draw(dst, channel):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=channel)
        pg = b.new_page(offline=True)
        for rel, html, urls in paths():
            size = (1080, 1440) if urls else (1200, 630)
            pg.set_viewport_size(dict(width=size[0], height=size[1]))
            pg.set_content(html)
            pg.evaluate("""async()=>{await document.fonts.ready;
            const scale=(e,bound,step=1)=>{
                const size=parseFloat(getComputedStyle(e).fontSize);
                e.style.fontSize=(size-step)+"px";
                return size>bound;
            };
            if(document.body.classList.contains("tall")){
                const targets=[...document.querySelectorAll("ol span")];
                for(const el of targets)while(el.offsetHeight>95 && scale(el,21)){}
                let n=0;
                while(document.body.scrollHeight>innerHeight && n++<20){
                  if(n<6) scale(document.querySelector("h1"),50,2);
                  else if(!scale(document.querySelector(".facts"),27)) break;
                }
            }else{
                const h=document.querySelector("h1");
                while(h.parentElement.offsetHeight>338 && scale(h,42,2)){}
                const a=document.querySelector(".plate b");
                while(a.parentElement.offsetHeight>133 && scale(a,65,2)){}
            }}""")
            sizes = pg.evaluate("""()=>({w:document.body.scrollWidth,h:document.body.scrollHeight,
             footer:document.querySelector('footer').getBoundingClientRect().bottom,
             body:document.querySelector('.facts')?.style.fontSize,
             overflow:[...document.querySelectorAll("header,section,li,.plate,.code,footer,main,article")].filter(e=>e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2).map(e=>e.tagName+" "+e.className)})""")
            if sizes["body"] or sizes["overflow"] or sizes["h"] > size[1]:
                print(rel, sizes)
            assert (
                sizes["w"] <= size[0]
                and sizes["h"] <= size[1]
                and sizes["footer"] <= size[1] - 26
                and not sizes["overflow"]
            ), rel
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=target)
        b.close()


def verify(dst, small):
    import zxingcpp
    from PIL import Image

    total = count = 0
    for rel, _, urls in paths():
        total += 1
        im = Image.open(dst / rel)
        assert im.size == ((1080, 1440) if urls else (1200, 630)) and not im.getexif()
        if urls:
            for x in [im, im.resize((720, 960))] if small else [im]:
                hits = zxingcpp.read_barcodes(x)
                assert len(hits) == 2 and {c.text for c in hits} == urls, (
                    rel,
                    x.size,
                    len(hits),
                )
                count += 2
    print(total, "original PNGs,", count, "QR targets verified")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--render", action="store_true")
    cli.add_argument("--small", action="store_true")
    cli.add_argument("--out", type=Path, default=ROOT)
    cli.add_argument("--channel")
    a = cli.parse_args()
    if a.render:
        draw(a.out, a.channel)
    verify(a.out, a.small)
