"""News feeds."""

import datetime
import re
import urllib.parse

from websearch.download import api, get
from websearch.page_text import clean
from websearch.patterns import STOP

FEEDS = [
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "https://www.thehindu.com/news/national/feeder/default.rss",
    "https://www.thehindu.com/business/feeder/default.rss",
    "https://www.thehindu.com/sport/feeder/default.rss",
    "https://indianexpress.com/feed/",
    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
    "https://feeds.feedburner.com/ndtvnews-latest",
    "https://www.livemint.com/rss/news",
    "https://www.livemint.com/rss/technology",
    "https://techcrunch.com/feed/",
    "https://www.theverge.com/rss/index.xml",
    "https://feeds.arstechnica.com/arstechnica/index",
    "https://www.rbi.org.in/pressreleases_rss.xml",
    "https://news.ycombinator.com/rss",
    "https://www.sciencedaily.com/rss/all.xml",
    "https://www.nasa.gov/feed/",
]


NEWS = {"at": 0, "items": [], "bad": []}


def feeds():
    """Downloads whole news feeds and keeps them for 5 minutes. The question itself is never sent to them."""
    import threading, time, xml.etree.ElementTree as ET
    from email.utils import parsedate_to_datetime

    if time.time() - NEWS["at"] < 300 and NEWS["items"]:
        return NEWS["items"]
    out, bad = [], []

    def day(t):
        try:
            d = parsedate_to_datetime(t)
        except Exception:
            try:
                d = datetime.datetime.fromisoformat(t.strip().replace("Z", "+00:00"))
            except Exception:
                return None
        return d.astimezone() if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc).astimezone()

    def one(u):
        try:
            x = ET.fromstring(get(u)[0].strip().encode())
            for e in x.iter():
                if e.tag.split("}")[-1] not in ("item", "entry"):
                    continue
                f = {}
                for c in e:
                    k = c.tag.split("}")[-1]
                    f.setdefault(k, (c.text or "") if k != "link" or c.text and c.text.strip() else c.get("href", ""))
                d = day(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date") or "")
                if f.get("title") and str(f.get("link", "")).strip().startswith("http"):
                    out.append(
                        (
                            d or datetime.datetime.now().astimezone() - datetime.timedelta(days=1),
                            clean(f["title"]),
                            f["link"].strip(),
                            clean(f.get("description") or f.get("summary") or "")[:400],
                        )
                    )
        except Exception as e:
            bad.append(f"{urllib.parse.urlsplit(u).netloc}: {type(e).__name__} {str(e)[:50]}")

    P = [threading.Thread(target=one, args=(u,), daemon=True) for u in FEEDS]
    [t.start() for t in P]
    end = time.time() + 9
    for t in P:
        t.join(max(0, end - time.time()))
    if out:
        NEWS.update(at=time.time(), items=list(out), bad=list(bad))
    return NEWS["items"]


def headlines(q, n=8):
    """Newest matching stories as (date, title, link, text), matched on this PC. With no telling words, simply the newest."""
    K = {
        x[:6]
        for x in re.findall(r"[^\W_]+", q.lower())
        if x not in STOP
        and len(x) > 2
        and not re.fullmatch(
            r"news|latest|today|headlines|current|recent|update|updates|india|indian|202\d|breaking|new|news|story|stories|time|top|week|month|january|february|march|april|june|july|august|september|october|november|december|technology|tech|release[sd]?|launch(es|ed)?|tool|tools",
            x,
        )
    }
    S = [
        (sum(bool(re.search(r"\b" + re.escape(k), (t + " " + b).lower())) for k in K), d, t, u, b)
        for d, t, u, b in feeds()
    ]
    need = 0 if not K else 1 if len(K) == 1 else 2
    if (
        not K or not any(x[0] >= need for x in S) and re.search(r"news|stories|headlines|launch|release", q, re.I)
    ):  # a general request: the newest from the right kind of source
        techy = re.search(r"tech|\bai\b|model|software|gadget|phone|launch", q, re.I)
        want = (
            r"techcrunch|theverge|arstechnica|ycombinator|livemint.com/(tech|ai)"
            if techy
            else r"thehindu|indianexpress|ndtv|indiatimes|livemint" if re.search(r"india", q, re.I) else r"."
        )
        TECHY = r"\b(ai|app|apps|software|chip|chips|phone|iphone|android|google|apple|microsoft|meta|openai|cyber|hack\w*|robot\w*|tech|internet|online|data|computer|streaming|tiktok|x's|chatbot\w*)\b"
        R = sorted(
            (x for x in S if re.search(want, x[3]) or techy and "bbc." in x[3] and re.search(TECHY, x[2], re.I)),
            key=lambda x: -x[1].timestamp(),
        )
        once = set()
        R = [x for x in R if not (x[2].lower()[:60] in once or once.add(x[2].lower()[:60]))]
        if re.search(r"\bai\b|model", q, re.I):
            R = [
                x
                for x in R
                if re.search(r"\bai\b|model|gpt|claude|gemini|llm|openai|anthropic|agent", x[2] + x[4], re.I)
            ] or R
        return [x[1:] for x in R[: n + 4]]
    S = sorted((x for x in S if x[0] >= need), key=lambda x: (-x[0], -x[1].timestamp()) if K else (-x[1].timestamp(),))
    seen, R = set(), []
    for _, d, t, u, b in S:
        if t.lower()[:60] not in seen:
            seen.add(t.lower()[:60])
            R.append((d, t, u, b))
    return R[:n]


def show(R):
    return "\n".join(f"{d:%d %b %Y %H:%M}: {t} {u}" + (f"\n   {b[:300]}" if b else "") for d, t, u, b in R)


def tech(q):
    """Hacker News search, for new tools and technology. It is open to programs."""
    d = api(
        "https://hn.algolia.com/api/v1/search",
        query=" ".join(
            [
                x
                for x in re.findall(r"[\w.-]+", q)
                if x.lower() not in STOP
                and not re.fullmatch(
                    r"(?i)new|news|latest|launch(ed)?|release[sd]?|this|week|today|current|tool|20\d\d|january|february|march|april|may|june|july|august|september|october|november|december",
                    x,
                )
            ][:3]
        )
        or "AI",
        tags="story",
        hitsPerPage=6,
    )
    return [
        (
            datetime.datetime.fromtimestamp(x["created_at_i"]).astimezone(),
            x.get("title") or "",
            x.get("url") or "https://news.ycombinator.com/item?id=" + x["objectID"],
            clean(x.get("story_text") or "")[:300],
        )
        for x in d.get("hits", [])
    ]
