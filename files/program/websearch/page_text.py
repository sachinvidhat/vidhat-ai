"""Turns a web page into plain text."""

from html.parser import HTMLParser
import html
import re
import urllib.parse


class Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "aside", "iframe"}

    def __init__(self):
        super().__init__()
        self.out, self.skip, self.title, self.in_title = [], 0, "", False

    def handle_starttag(self, t, a):
        if t in self.SKIP:
            self.skip += 1
        elif t == "title":
            self.in_title = True
        elif t in ("p", "br", "li", "tr", "div", "section", "h1", "h2", "h3", "h4"):
            self.out.append("\n")

    def handle_endtag(self, t):
        if t in self.SKIP and self.skip:
            self.skip -= 1
        elif t == "title":
            self.in_title = False

    def handle_data(self, d):
        if self.in_title:
            self.title += d
        elif not self.skip:
            self.out.append(d)


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def results(page):
    out = []
    for m in re.finditer(
        r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a[^>]*class="result__a"|\Z)', page, re.S
    ):
        link = html.unescape(m[1])
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
        link = q["uddg"][0] if "uddg" in q else link
        if "duckduckgo.com/y.js" in link or not link.startswith("http"):
            continue
        s = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', m[3], re.S)
        out.append((clean(m[2]), link, clean(s[1]) if s else ""))
        if len(out) == 6:
            break
    return out
