"""Offline link check for the complete Pages tree, including print and card links."""

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urldefrag, urlsplit
from xml.etree import ElementTree
from collections import Counter
import hashlib
import base64
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.layout import deck, SITE, CODE, path  # noqa: E402
from src.teach import paired  # noqa: E402


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.attrs = []
        self.feed(text)
        self.close()
        ids = [a["id"] for t, a in self.attrs if a.get("id")]
        assert len(ids) == len(set(ids))
        self.ids = set(ids)
        (program,) = re.findall(r"<script>(.*?)</script>", text, re.S)
        digest = base64.b64encode(hashlib.sha256(program.encode()).digest()).decode()
        (policy,) = [
            a["content"]
            for t, a in self.attrs
            if a.get("http-equiv") == "Content-Security-Policy"
        ]
        assert "script-src 'sha256-" + digest + "'" in policy
        assert "connect-src 'none'" in policy
        assert not [a for t, a in self.attrs if "src" in a]

    def handle_starttag(self, tag, attrs):
        self.attrs.append((tag, dict(attrs)))


def check():
    xml = ElementTree.parse(ROOT / "sitemap.xml")
    urls = [v.text for v in xml.findall(".//{*}loc")]
    expected = {
        SITE + path(i, k)
        for i in range(2)
        for k in ["", "lab", "class"] + [c["id"] for c in deck(i)]
    }
    assert set(urls) == expected and len(urls) == 30
    pages = {
        u: Page((ROOT / u.removeprefix(SITE) / "index.html").read_text(encoding="utf8"))
        for u in urls
    }
    images = set()
    count = 0
    scans = Counter()
    for url, obj in pages.items():
        (canonical,) = [a["href"] for t, a in obj.attrs if a.get("rel") == "canonical"]
        assert canonical == url
        social = [
            a["content"]
            for t, a in obj.attrs
            if a.get("property") == "og:image" or a.get("name") == "twitter:image"
        ]
        assert len(social) == 2 and social[0] == social[1]
        assert social[0] == (
            SITE + "preview-zh.png" if url == SITE + "zh/" else url + "preview.png"
        )
        images.add(social[0])
        for t, a in obj.attrs:
            if not a.get("href") or a["href"].startswith("data:"):
                continue
            target, anchor = urldefrag(urljoin(url, a["href"]))
            if target.startswith(CODE + "/blob/main/"):
                assert (ROOT / target.split("/blob/main/", 1)[1]).is_file(), target
            if not target.startswith(SITE):
                assert target.startswith("https://"), target
                continue
            count += 1
            src, sep, query = target.partition("?")
            if src.endswith(".png"):
                images.add(src)
            else:
                page = pages[src.removesuffix("index.html")]
                assert not anchor or anchor in page.ids, (url, target, anchor)
                if "scan" in a.get("class", "").split():
                    assert sep and query.startswith("round=")
                    scans[target] += 1
    assert scans == Counter(
        SITE + path(i, c["id"]) + "?round=" + str(seed)
        for i in (0, 1)
        for j, c in enumerate(deck(i))
        for seed in paired(j)[2]
    )
    assert len(images) == 54
    for pic in images:
        f = ROOT / urlsplit(pic.removeprefix(SITE)).path
        dims = (1080, 1440) if pic.endswith("pair.png") else (1200, 630)
        raw = f.read_bytes()[:24]
        assert raw.startswith(b"\x89PNG\r\n\x1a\n")
        assert tuple(int.from_bytes(raw[i : i + 4], "big") for i in (16, 20)) == dims
    print(
        len(pages),
        "pages,",
        count,
        "internal links,",
        len(images),
        "PNG files,",
        len(scans),
        "classroom destinations checked.",
    )


if __name__ == "__main__":
    check()
