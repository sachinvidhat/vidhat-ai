"""Checks every sentence of an answer against its sources."""

import re

from server.messages import nums
from server.patterns_proof import ADVICE, CITE, FILL, HEDGE, NEG, PLANLINE, POINTS
from server.texts import DECIDE, PROOF, WRITE
from server.thinking import think


def flat(t):
    return re.sub(r"[^\w%.]+", " ", t.lower().replace(",", "")).strip()


def names(t):
    """The names and numbers a sentence stands on. The first word of a sentence does not count as a name by itself."""
    t = re.sub(r"[*_`]", "", t)
    return {x.lower() for x in re.findall(r"(?<!^)(?<![.!?:] )\b[A-Z][a-z]{3,}", t.strip(" -"))} | {
        x.replace(",", "") for x in re.findall(r"\d[\d,.]*\d", t)
    }


def decided(claim, text):
    """Words that decide the meaning must be in the source passage as well: 'India lost' is not shown by a passage that says India won."""
    c, t = set(re.findall(r"[a-z]+", claim.lower())), set(re.findall(r"[a-z]+", text.lower()))
    return all(t & set(g) for g in DECIDE if c & set(g)) and (not NEG.search(claim) or bool(NEG.search(text)))


def self_evident(claim, sents):
    """The source says nearly the same words: every name and number, and all of the other telling words, in one or two neighbouring sentences."""
    N = {flat(k) for k in names(claim)}
    W = {x[:5] for x in re.findall(r"[a-z]{4,}", claim.lower()) if x not in FILL}
    if len(W) < 3:
        return None
    for i in range(len(sents)):
        two = " ".join(sents[i : i + 2])
        f = flat(two)
        if (
            all(k in f for k in N)
            and all(x in f for x in W)
            and decided(claim, two)
            and bool(NEG.search(claim)) == bool(NEG.search(two))
        ):
            return two.strip()[:300]
    return None


MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"


def in_one_source(claim, blocks):
    """A long sentence joins facts that no single run of words in the source holds. It stands if ONE source has every name and number of it,
    and one passage there has its verdict, its other telling words, most of its names and every number that is not part of the date.
    """
    N = {flat(k) for k in names(claim)} - {""}
    low = claim.lower().replace(",", "")
    dates = set(re.findall(r"\b(?:19|20)\d\d\b", low)) | {
        d for a, b in re.findall(rf"\b(\d{{1,2}}) {MONTH}|{MONTH} (\d{{1,2}})\b", low) for d in (a, b) if d
    }
    month = {m[:3] for m in re.findall(rf"\b{MONTH}\b", low)}
    who = {k for k in N if not k[0].isdigit() and k[:3] not in month}
    exact = {k for k in N if k[0].isdigit()} - dates
    W = {x[:5] for x in re.findall(r"[a-z]{4,}", low) if x not in FILL} - {k[:5] for k in N}
    first = re.match(r"[\s*_\-•\"']*([A-Z][a-z]{2,})", claim)  # the subject often is the first word
    if first and not re.match(
        r"(The|This|That|These|Those|His|Her|Its|Their|They|She|After|Although|Before|During|When|While|With|From|According|However|Both|Since|Then|Also|Under|Over|About|Around|One|Two|Three|For|And|But|Its)$",
        first[1],
    ):
        who.add(first[1].lower())
        N.add(first[1].lower())
    if len(who) < 2:
        return False
    for f in blocks:
        if not all(k in f for k in N):
            continue
        for k in who:
            for hit in list(re.finditer(re.escape(k), f))[:40]:
                near = f[max(0, hit.start() - 300) : hit.start() + 420]
                if (
                    sum(x in near for x in who) >= len(who) * 0.6
                    and all(x in near for x in exact)
                    and sum(x in near for x in W) >= len(W) * 0.6
                    and decided(claim, near)
                    and bool(NEG.search(claim)) <= bool(NEG.search(near))
                ):
                    return True
    return False


def prune(a, bad):
    """Takes unproven sentences out, then tidies up empty bullets and headings with nothing under them."""
    cut = []
    gone = {m.start() for m in bad}
    for m in bad:
        s, e = m.start(), m.end()
        line = a.rfind("\n", 0, s + len(m[0]) - len(m[0].lstrip())) + 1
        head = re.match(r"\s*(?:(?:[-*•]|\d+[.)])\s+)?(?:\*\*[^*\n]+(?::\*\*|\*\*:?)\s*)?", a[line:e])
        first = s <= line + head.end()
        if first:
            s = (
                max(s, line + head.end()) if head.end() and line + head.end() < e else s
            )  # the bullet and its label stay for the sentences after it
        if (
            first and e < len(a) and a[e] != "\n"
        ):  # the paragraph lost its opening: a next sentence that points back at it would hang in the air
            while (
                (
                    n := re.match(
                        r"[^\n.!?]*(?:(?:[.!?](?=[\w,\d])|(?:(?<=\b[A-Z])|(?<=\bDr)|(?<=\bMr)|(?<=\bMrs)|(?<=\bSt)|(?<=\bvs)|(?<=\bNo))\.(?=\s))[^\n.!?]*)*[.!?]?[*_)\"']*",
                        a[e:],
                    )
                )
                and n.end()
                and POINTS.match(n[0])
            ):
                e += n.end()
        cut.append((s, e))
    for s, e in sorted(cut, reverse=True):
        a = a[:s] + (a[e:].lstrip(" ") if s == 0 or a[s - 1] in " \n" else a[e:])
    L = [l.rstrip() for l in a.split("\n")]
    L = [l for l in L if not re.fullmatch(r"\s*([-*•]|\d+[.)])?\s*[*_:.\-–—\s]*", l) or not l.strip()]
    out = []
    for i, l in enumerate(L):
        head = re.match(r"\s*(#{1,4} |\*\*[^*]+\*\*:?\s*$)|.*:\s*\**$", l)
        nxt = next((x for x in L[i + 1 :] if x.strip()), "")
        if re.fullmatch(r"\s*([-*•]|\d+[.)])\s+\*\*[^*]+\*\*:?\s*", l) and len(nxt) - len(nxt.lstrip()) <= len(l) - len(
            l.lstrip()
        ):
            continue  # a bullet with only its label left
        if head and l.strip() and (not nxt or re.match(r"\s*(#{1,4} |\*\*[^*]+\*\*:?\s*$)", nxt)):
            continue
        out.append(l)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def prove(n, base, rest, found, a, quotes=None, keep=False, lost=None, advice=False):
    """Marks every sentence whose proof is not really in the sources. The model finds the words; this code checks that they exist and are about the same things."""
    parts = [
        m
        for m in re.finditer(
            r"[^\n.!?]*(?:(?:[.!?](?=[\w,\d])|(?:(?<=\b[A-Z])|(?<=\bDr)|(?<=\bMr)|(?<=\bMrs)|(?<=\bSt)|(?<=\bvs)|(?<=\bNo))\.(?=\s))[^\n.!?]*)*[.!?:]?[*_)\"']*",
            a,
        )
        if len(re.findall(r"\w+", m[0])) > 5
        and not m[0].strip().startswith(("|", "#", "http"))
        and not HEDGE.search(m[0])
        and not (advice and (ADVICE.search(m[0]) or PLANLINE.search(m[0])))
        and not m[0].rstrip("*_ ").endswith(":")
    ][:16]
    if not parts:
        return a, 0
    sents = re.split(r"(?<=[.!?])\s+|\n", found)
    easy = {i: x for i, m in enumerate(parts, 1) if (x := self_evident(CITE.sub("", re.sub(r"[*_]", "", m[0])), sents))}
    ask_for = [(i, m) for i, m in enumerate(parts, 1) if i not in easy]
    t = (
        think(
            n,
            [{"role": "system", "content": base + "\n\n" + WRITE.format(found=found)}]
            + rest
            + [
                {
                    "role": "user",
                    "content": PROOF + "\n".join(f"{i}. {re.sub(r'[*_]', '', m[0]).strip()}" for i, m in ask_for),
                }
            ],
            1300,
            False,
            0.0,
        )
        if ask_for
        else ""
    )
    src = flat(found)
    known = nums(found)
    blocks = [flat(x) for x in re.split(r"\n\n(?=\[)", found)]
    got = {int(x): y.strip(" \"'“”.") for x, y in re.findall(r"^\W*(\d+)\W*\|\s*(.+)$", t, re.M)}
    bad = []
    for i, m in enumerate(parts, 1):
        if i in easy:
            continue
        y = got.get(i, "NONE")
        w = flat(y).split()
        said = CITE.sub("", m[0])
        N = names(said)
        if y.upper().startswith("SCHOOL"):
            ok = not N or all(k in src for k in map(flat, N))
        elif len(w) < 3:
            ok = False
        else:
            at = src.find(" ".join(w))
            if at < 0:  # allow a small slip in copying: some run of 5 words must be there
                at = (
                    next((p for k in range(max(1, len(w) - 4)) if (p := src.find(" ".join(w[k : k + 5]))) >= 0), -1)
                    if len(w) >= 5
                    else -1
                )
            near = src[max(0, at - 700) : at + 900] if at >= 0 else ""
            close = src[max(0, at - 220) : at + len(" ".join(w)) + 220] if at >= 0 else ""
            ok = (
                at >= 0
                and decided(said, close)
                and all(flat(k) in close for k in N if k[0].isdigit())
                and (not N or sum(flat(k) in near for k in N) >= len(N) * 0.6)
            )
        if (
            not ok
            and advice
            and len(N) + len(nums(said))
            and nums(said) <= known
            and sum(flat(k) in src for k in N) >= len(N) * 0.8
        ):
            ok = True  # research: every figure and nearly every name is in what was read, only the wording is the writer's own
        if not ok and not in_one_source(said, blocks):
            bad.append(m)
        elif len(w) >= 3 and quotes is not None:
            quotes.append(y)
    if lost is not None:
        lost += [re.sub(r"[*_]", "", m[0]).strip(" -•") for m in bad]
    return (a if keep else prune(a, bad)), len(bad) / len(parts)
