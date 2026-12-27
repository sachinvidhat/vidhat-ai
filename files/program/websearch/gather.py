"""Collects sources for a question from all places at once."""

import os
import re
import urllib.parse

import config
from websearch.download import api
from websearch.engines import find
from websearch.news import headlines, show, tech
from websearch.official import OFFICIAL, TRUSTED
from websearch.patterns import HEALTH, NOW, STAKES, STOP
from websearch.reading import FOUND, best, excerpt, strict
from websearch.state import REST
from websearch.tools import weather


def facts(q, title="", query="", places="", official_only=False, loose=False):
    """Looks a question up in Wikipedia and on the web at the same time, so the model answers from sources and not from memory."""
    import threading, time

    tag = (q, title, query, places, official_only, loose)
    if tag in FOUND and time.time() - FOUND[tag][0] < 900:
        return FOUND[tag][1]
    key = " ".join(x for x in re.findall(r"[\w'.-]+", q) if x.lower().strip(".") not in STOP)[:150] or q[:150]
    got = {}

    def wiki():
        W = "https://en.wikipedia.org/w/api.php"
        out = {}

        def pages(**k):
            return sorted(
                (api(W, action="query", prop="extracts", explaintext=1, format="json", **k).get("query") or {})
                .get("pages", {})
                .values(),
                key=lambda x: x.get("index", 9),
            )

        named = [x.strip() for x in title.split(";") if x.strip()][:3] or [key]
        many = len(named) > 1
        for i, n in enumerate(named):
            for x in pages(generator="search", gsrsearch=n, gsrlimit=1, exlimit=1):
                full = x.get("extract") or ""
                cut = 1300 if i == 0 else 700
                most = 7000 if not many else 5200 if i == 0 else 3800
                out[x["title"]] = (full[:cut] + "\n" + best(full[cut:].split("\n"), q + " " + query, most)).strip()
        if len(out) < 2 or not title:
            for x in pages(generator="search", gsrsearch=query or key, gsrlimit=2, exintro=1, exlimit=2):
                out.setdefault(x["title"], (x.get("extract") or "")[:800])
        got["wiki"] = [
            f"[Wikipedia: {t}] https://en.wikipedia.org/wiki/{urllib.parse.quote(t.replace(' ', '_'))}\n{b}"
            for t, b in list(out.items())[:3]
            if b
        ]

    def official():
        hit = [x for x in TRUSTED if re.search(x[0], q + " " + query, re.I)]
        T = list(dict.fromkeys(x[1] for x in hit))
        tips = {x[1]: x[2] + "\n" for x in hit if len(x) > 2}
        done = {}

        def one(u):
            try:
                t, v, b = excerpt(u, q + " " + query, 3500)
                done[u] = f"[Official: {t or u.split('/')[2]}] {u}\n{tips.get(u, '')}{b}" if len(b) > 60 else ""
            except Exception as e:
                REST["why " + u.split("/")[2]] = f"{type(e).__name__} {e}"[:120]

        P = [threading.Thread(target=one, args=(u,), daemon=True) for u in T]
        [t.start() for t in P]
        [t.join(12) for t in P]
        got["official"] = [done[u] for u in T if done.get(u)]

    def news():
        if not NOW.search(q):
            return
        h = headlines(query or key)
        more = []
        if re.search(
            r"tech|ai\b|model|software|app\b|launch|release|tool|chip|phone|github|open.?source|version", q, re.I
        ):
            try:
                more = tech(query or key)[:4]
            except Exception:
                pass
        full = []
        for d, t, u, b in h[:2]:
            try:
                x = excerpt(u, q + " " + query, 1600)[2]
                full.append(f"[News, {d:%d %b %Y %H:%M}: {t[:70]}] {u}\n{x or b}")
            except Exception:
                pass
        got["news"] = full + (
            ["[News feeds, newest matching stories] https://news.ycombinator.com/\n" + show(h[len(full) :] + more)]
            if h[len(full) :] + more
            else []
        )

    def web():
        R = find((query or key)[:200])
        if R and STAKES.search(
            q + " " + query
        ):  # tax, law, money and health: ask official sites as well, and put them first
            try:
                R = [
                    x
                    for x in find(
                        (query or key)[:160]
                        + (
                            " site:nhs.uk"
                            if HEALTH.search(q + " " + query)
                            else " site:gov.in" if not re.search(r"rbi|repo", q, re.I) else " site:rbi.org.in"
                        )
                    )
                    if OFFICIAL.search(x[1])
                ][:4] + R
            except Exception:
                pass
        R = list({x[1]: x for x in R}.values())[:14]
        got["web"] = [
            f"[{(t or u.split(chr(47))[2])[:85]}] {u}\n"
            + (best(s.split("\n"), q + " " + query, 900) if len(s) > 900 else s)
            for t, u, s in R
            if "wikipedia.org" not in u
        ]
        rich = sum(len(x[2]) > 500 for x in R) > 5
        good = sorted(
            (
                x
                for x in R
                if "wikipedia.org" not in x[1]
                and not re.search(r"\.pdf$|youtube|facebook|instagram|quora|reddit|pinterest", x[1])
            ),
            key=lambda x: not re.search(
                r"\.(gov|nic|edu|ac)(\.|/)|rbi\.org|who\.int|britannica|reuters|bbc\.|thehindu|pib\.", x[1]
            ),
        )
        pages = {}

        def one(k, x):
            try:
                t, u, b = excerpt(x[1], q + " " + query)
                pages[k] = f"[{t or x[0]}] {u}\n{b}" if len(b) > 200 else ""
            except Exception:
                pass

        P = [threading.Thread(target=one, args=(k, x), daemon=True) for k, x in enumerate(good[: 4 if rich else 7])]
        [t.start() for t in P]
        end = time.time() + 7
        for t in P:
            t.join(max(0, end - time.time()))
        got["pages"] = [pages[k] for k in sorted(pages) if pages[k]][: 3 if rich else 5]

    def sky():
        if places:
            got["sky"] = ["[Open-Meteo weather model] https://open-meteo.com/\n" + weather({"places": places})]

    def safe(f):
        try:
            f()
        except Exception as e:
            REST["why " + f.__name__] = f"{type(e).__name__} {e}"[:120]

    if official_only:
        jobs = [official, web]
    else:
        jobs = [sky, wiki, web, official, news] if places else [wiki, web, official, news]
    T = [threading.Thread(target=safe, args=(j,), daemon=True) for j in jobs]
    [t.start() for t in T]
    [t.join(16) for t in T]
    if (
        official_only or strict(q) and not loose
    ):  # rules and rates: an official page beats everything else, so nothing older may stand beside it
        own = [x for x in got.get("pages") or [] if OFFICIAL.search(re.search(r"\] (\S+)", x)[1])]
        if got.get("official") or own:
            got["pages"] = own
            got["wiki"] = []
            got["web"] = []
    text = "\n\n".join(
        (got.get("sky") or [])
        + (got.get("official") or [])
        + (got.get("news") or [])
        + (got.get("pages") or [])
        + (got.get("web") or [])[:5]
        + (got.get("wiki") or [])
        + (got.get("web") or [])[5:]
    )
    try:
        open(os.path.join(config.HERE, "logs", "search.log"), "w").write(
            f"{time.strftime('%H:%M:%S')} {', '.join(k + ' ' + str(len(v)) for k, v in got.items()) or 'nothing found'}\n"
            + "\n".join(
                f"{k}: {v if isinstance(v, str) else time.strftime('%H:%M:%S', time.localtime(v))}"
                for k, v in REST.items()
            )
        )  # which engine answered; never what was asked
    except OSError:
        pass
    if text:
        FOUND[tag] = (time.time(), text)
    while len(FOUND) > 50:
        FOUND.pop(next(iter(FOUND)))
    return text
