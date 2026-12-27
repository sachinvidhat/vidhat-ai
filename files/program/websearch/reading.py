"""Finds the lines of a page that answer the question."""

import re

from websearch.download import get
from websearch.page_text import Text, clean
from websearch.patterns import HEALTH, MEDICAL, MINE, STAKES, STOP

FOUND = {}


def exact_names(q):
    """Patterns for things like ITR-3, 80C or section 10, however the page spaces them."""
    P = [
        re.compile(rf"(?<![a-z0-9]){re.escape(a)}[\s\u2010-\u2015-]*{re.escape(b)}(?![a-z0-9])", re.I)
        for a, b in re.findall(r"\b([A-Za-z]{2,})[\s-]?(\d{1,4}[A-Za-z]?)\b", q)
        if a.lower() not in STOP
        and not re.fullmatch(
            r"(?i)section|act|january|february|march|april|may|june|july|august|september|october|november|december|age|under|over|top",
            a,
        )
    ]
    P += [re.compile(rf"(?<![a-z0-9]){a}(?![a-z0-9])", re.I) for a in re.findall(r"\b\d{1,3}[A-Za-z]{1,3}\b", q)]
    return P + [re.compile(rf"(?<![\d-]){a}\.\s?[A-Z]") for a in re.findall(r"(?i)section\s+(\d+[a-z]{0,2})\b", q)]


def best(lines, q, room):
    """The parts that share the most telling words with the question, kept in page order. Long blocks are split into sentences first."""
    W = {x[:6] for x in re.findall(r"[^\W\d]+", q.lower()) if x not in STOP and len(x) > 2} | {
        x for x in re.findall(r"\d+", q)
    }
    many = bool(
        re.search(
            r"how (many|much|far|high|long|old)|when|date|number|toll|price|rate|limit|age|range|year|temperature",
            q,
            re.I,
        )
    )
    L = []
    for l in lines:
        l = clean(l)
        if len(l) <= 700:
            L.append(l)
            continue
        cur = ""
        for part in re.split(r"(?<=[.;:!?])\s+(?=[A-Z0-9(\"])", l):
            if len(cur) + len(part) > 420 and cur:
                L.append(cur)
                cur = ""
            cur = (cur + " " + part).strip()
        L.append(cur)
    L = [x for x in L if len(x) > 40 or len(x) > 9 and re.search(r"\d", x)]
    has = lambda k, x: bool(re.search(rf"(?<!\d){k}(?!\d)", x)) if k.isdigit() else k in x.lower()
    secs = {
        x.upper() for x in re.findall(r"section\s+(\d+[a-z]{0,2})\b", q, re.I)
    }  # "section 10" means the place where "10. Title" stands
    pair = exact_names(q)
    rare = {k: 1 / (1 + sum(has(k, x) for x in L)) ** 0.5 for k in W}
    rank = sorted(
        range(len(L)),
        key=lambda i: -sum(rare[k] for k in W if has(k, L[i]))
        - (0.25 if many and re.search(r"\d", L[i]) else 0)
        - (0.3 if i < 2 else 0)
        - (3 if any(re.search(rf"(?<![\d-]){s}\.\s?[A-Z]", L[i]) for s in secs) else 0)
        - 2 * any(p.search(L[i]) for p in pair),
    )
    keep, n = set(), 0
    for i in rank:
        if n >= room:
            break
        for k in (
            (i, i + 1) if len(L[i]) < 200 and i + 1 < len(L) else (i,)
        ):  # a short heading brings its next line along
            if k not in keep:
                keep.add(k)
                n += len(L[k][:1100])
        for k in range(i - 1, max(-1, i - 25), -1):  # the heading above it says which case it is about
            if len(L[k]) < 130 and not re.search(r"\d{2}|[.;]\s*$", L[k]) and len(L[k].split()) > 2:
                keep.add(k)
                n += len(L[k])
                break
    return "\n".join(L[i][:1100] for i in sorted(keep))


def joined(lines):
    """Tables come apart into tiny lines ("Policy Repo Rate" / ": 6.00%"). Put short neighbours back together."""
    out, cur = [], ""
    for l in (clean(l) for l in lines):
        if not l:
            continue
        if len(l) < 60 and len(cur) + len(l) < 150:
            cur = (cur + " " + l).strip()
        elif len(l) < 60:
            out.append(cur)
            cur = l
        else:
            if cur:
                out.append(cur)
                cur = ""
            out.append(l)
    return out + ([cur] if cur else [])


def excerpt(url, q, room=2600):
    page, u = get(url)
    p = Text()
    p.feed(page)
    if len("".join(p.out).strip()) < 1500:
        p = Text()
        p.SKIP = {"script", "style", "noscript", "svg"}
        p.feed(page)  # some official sites wrap the whole page in a form
    return clean(p.title)[:80], u, best(joined("".join(p.out).split("\n")), q, room)


RULES_ = re.compile(STAKES.pattern[len(HEALTH.pattern) + 1 :], re.I)


def strict(q):
    """Only official pages may answer: rules and rates, and medical questions about what a person should do. General health knowledge is read up like any other subject."""
    return bool(RULES_.search(q)) or bool(MEDICAL.search(q) and MINE.search(q))
