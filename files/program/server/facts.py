"""Answers a question of fact: look up, write, check."""

import re
import time
import urllib.parse

import websearch
from server.long_chats import size
from server.messages import loose, words_of
from server.patterns_question import DEEP, HARD, LATEST, NAMED, OPENQ, PAST
from server.proof import names, prove
from server.runner import RUN
from server.texts import MARK, MEND, PASS, PLAN, WRITE
from server.thinking import think


def exact(n, base, found, q):
    """Tax, law, money and health: no sentence of the model's own. It only points at passages, and code checks they are really there."""
    blocks = [
        (t, u, b)
        for t, u, b in re.findall(r"^\[([^\]\n]{3,120})\] (https?://\S+)\n(.*?)(?=\n\n\[|\Z)", found, re.M | re.S)
        if websearch.OFFICIAL.search(u)
    ]
    if not blocks:
        return "**I found no official page for this, so I am not giving an answer.** Questions about tax, law, money and health need one.\n\nPlease check an official website or ask a professional. You can also paste the official text here and ask about it."
    out = []
    for t, u, b in blocks[:3]:
        tip = re.search(r"^NOTE, checked.*$", b, re.M)
        L = [l.strip() for l in b.split("\n") if l.strip() and not l.startswith("NOTE, checked")]
        c = think(
            n,
            [
                {"role": "system", "content": "You point at passages. You never write anything of your own."},
                {
                    "role": "user",
                    "content": "QUESTION: "
                    + q
                    + "\n\nLINES FROM AN OFFICIAL PAGE:\n"
                    + "\n".join(f"{i}: {l}" for i, l in enumerate(L))
                    + "\n\nReply only with the numbers of the 1 to 4 lines that answer the question, most important first, separated by commas. Include a heading line if it says which case a line is about. If no line answers it, reply NONE.",
                },
            ],
            60,
            False,
            0.0,
        )
        pick = [int(x) for x in re.findall(r"\d+", c) if int(x) < len(L)][:6] if "NONE" not in c else []
        P = websearch.exact_names(q)
        pick = [i for i, l in enumerate(L) if len(l) > 45 and any(p.search(l) for p in P)][
            :3
        ] + pick  # lines that name the very form or section asked about always count
        for i in list(pick):  # and the heading above says which case it is
            k = next(
                (
                    k
                    for k in range(i - 1, max(-1, i - 12), -1)
                    if len(L[k]) < 130 and not re.search(r"\d{3}|[.;]\s*$", L[k])
                ),
                None,
            )
            if k is not None:
                pick.append(k)
        pick = sorted(set(pick))[:10]
        if pick:
            out.append(
                f"**{t.replace('Official: ', '')}** ([open the page]({u})):\n\n"
                + "\n>\n".join("> " + L[i] for i in pick)
                + (f"\n\n*Note: {tip[0][len('NOTE, checked '):]}*" if tip else "")
            )
    if not out:
        return (
            "**The official page I opened does not clearly answer this, so I am not giving an answer.**\n\nPlease read it yourself: "
            + ", ".join(f"[{t.replace('Official: ', '')[:70]}]({u})" for t, u, b in blocks[:3])
        )
    return (
        "These are the exact words of the official source. I have not added any conclusion of my own, so please open the page and check that it fits your case.\n\n"
        + "\n\n".join(out)
    )


def newest(plan):
    """(year of the newest one by the calendar, year the model wrote) for things that come back every few years."""
    m = re.search(r"REPEATS:[^|\n]+\|\D*(\d{1,2})\D*\|\D*((?:19|20)\d\d)", plan)
    if not m or not int(m[1]):
        return 0, 0
    every, known, now = int(m[1]), int(m[2]), time.localtime().tm_year
    return (known + (now - known) // every * every, known) if known <= now else (0, 0)


def careful(n, body, q, step, aim=None):
    """Sources first, then an answer written from them, then a check of that answer. Only the checked text is returned."""
    ms = body["messages"]
    base = ms[0]["content"]
    slow = RUN.cpu
    body_q = q
    room = (
        6000 if slow else 27000
    )  # on the processor every page read costs a minute, so read less and skip the thinking pass. The proof of each sentence always stays
    if slow:
        step("A video render is using the graphics card, so this runs on the processor and is slower")
    step("Finding out what is meant")
    talk = [m for m in ms[1:] if m.get("role") in ("user", "assistant") and m.get("content")][-6:]
    talk = [{**m, "content": words_of(m)[:1200]} for m in talk]
    p = think(
        n,
        [{"role": "system", "content": PLAN.replace("{now}", time.strftime("%d %B %Y"))}]
        + talk[:-1]
        + [{"role": "user", "content": "Last message: " + q + "\n\nReply with the seven lines."}],
        380,
        temp=0,
    )
    where = re.search(r"WHERE:\W*(HERE|NONE|WEB)\b", p)
    where = where[1] if where else "NONE" if re.match(r"\W*NONE\b", p) else "WEB"
    asks = re.search(r"ASKS:\s*(.+)", p)
    asks = asks[1].strip(' *<>"')[:900] if asks else ""
    if aim is not None:
        aim.update(where=where, asks=asks)
    if where != "WEB":  # the web does not know the user's files or this chat
        return PASS
    year, old = newest(p)
    if len(asks) > 5 and (len(talk) > 1 or year):  # from here on the question stands on its own
        q = asks
    if year:  # the model only knows the ones up to its training: the calendar knows better
        p, q = (re.sub(rf"\b{old}\b", str(year), t) for t in (p, q))
        p = re.sub(r"(?m)^(WEB: .+)$", lambda m: m[1] if str(year) in m[1] else f"{m[1]} {year}", p)
        q += f" (By the calendar the newest one is that of {year}. Answer about {year} if the sources show it was held, otherwise about the one before.)"
    second = ""
    if websearch.strict(q) and not PAST.search(q):  # nothing about the user's own case leaves this PC
        step("Reading the official page")
        t = exact(n, base, websearch.facts(q, official_only=True)[: 9000 if slow else 19000], q)
        if not re.match(r"\*\*(I found no|The official page I opened does not)", t):
            return t
        second = "**No official page I could open answers this.** The text below comes from other sites, so check the date and an official page before you act on it.\n\n"
    step("Choosing what to look up")
    if LATEST.search(q):  # news: real headlines with their time and link, nothing written by the model
        step("Reading the news feeds")
        R = websearch.headlines(q, 10)
        if R:
            return (
                "Newest matching stories, straight from the news feeds:\n\n"
                + "\n".join(
                    f"- **{d:%d %b, %H:%M}** [{t.replace('[', '(').replace(']', ')')}]({u})"
                    + (f"  \n  {b[:220]}" if b and b[:40] != t[:40] else "")
                    for d, t, u, b in R
                )
                + MARK
                + "*Headlines as published. I have not checked whether they are true. Paste a link here to ask about a story.*"
            )
    a = re.search(r"WIKI:\s*(.+)", p)
    b = re.search(r"WEB:\s*(.+)", p)
    a, b = a[1].strip(' *<>"')[:100] if a else "", b[1].strip(' *<>"')[:150] if b else ""
    c = re.search(r"PLACES:\s*(.+)", p)
    c = c[1].strip(' *<>"-—') if c else ""
    c = "" if re.match(r"(none|dash|n/a|no)\b", c, re.I) else c[:120]
    step("Looking it up")
    found = (
        websearch.facts(q, a, b, c, loose=bool(second))
        or time.sleep(3)
        or websearch.facts(q, a, b, c, loose=bool(second))
    )
    deep = bool(HARD.search(q)) or bool(DEEP.search(q))
    long = bool(DEEP.search(q))
    deep = deep and not slow
    if not found:
        return None
    rest, left = [], (RUN.ctx(n) - 11000) * (0.3 if slow else 0.8)  # as much of the chat as fits next to the sources
    for m in reversed([m for m in ms[1:] if m.get("role") in ("user", "assistant") and m.get("content")]):
        left -= size(m)
        if rest and (left < 0 or len(rest) >= 40):
            break
        rest.insert(0, m)
    if rest and q != body_q:  # the short follow-up, said in full
        rest[-1] = {**rest[-1], "content": f"{body_q}\n\n(Meant is: {q})"}
    claim = re.search(r"ASSUMES:\s*(.+)", p)
    claim = claim[1].strip(' *<>"-—') if claim else ""
    doubt = ""
    if (
        not OPENQ.match(q)
        and 3 < len(claim.split()) < 17
        and names(claim)
        and all(k.lower() in body_q.lower() for k in names(claim))
        and not re.match(r"(none|n/a|no claim|dash|there (is|are|was|were)\b)", claim, re.I)
        and len(re.findall(r"^\[[^\]\n]+\] https?://(?!en\.wikipedia)", found, re.M))
        >= 3  # with few sources, silence proves nothing
    ):
        step("Testing what the question assumes")
        if prove(n, base, [], found[:room], claim.rstrip(".") + ".", None, True)[1] > 0:
            doubt = (
                '\n- WARNING: the question assumes this: "'
                + claim
                + '" The sources do not show it. Say in your first sentence that you found nothing to support it, or that it is wrong if the sources contradict it. Do not explain, describe or answer anything as if it were true.'
            )

    def write(final=False):
        t = think(
            n,
            [
                {
                    "role": "system",
                    "content": base
                    + "\n\n"
                    + WRITE.format(found=found[:room])
                    + doubt
                    + (
                        "\n- You have already searched twice. Do not reply SEARCH again: say what you could not confirm."
                        if final
                        else ""
                    ),
                }
            ]
            + rest,
            700 if slow else 4500 if long else 2600,
            deep,
            show=True,
        )
        return t

    step("Writing from the sources")
    a = write()
    m = re.search(r"SEARCH:\s*(.+)", a)
    if m and (len(a) < 400 or a.strip().startswith("SEARCH")):
        step("Looking further")
        more = websearch.facts(q, m[1].strip()[:100], m[1].strip()[:150], loose=bool(second))
        found = more[: room // 2] + "\n\n" + found[: room * 2 // 5]
        a = write(True)
    a = re.sub(r"^SEARCH:.*$", "", a, flags=re.M).strip()
    if not a:
        return (
            "I could not confirm an answer to this from the sources I found, so I would rather not guess."
            + MARK
            + "*Try asking it another way, or name the site you trust.*"
        )
    step("Proving each sentence")
    lost = []
    a, weak = prove(n, base, rest, found[:room], a, None, not slow, lost)
    odd = loose(a, found + q)
    if (weak or odd) and not slow:  # say it properly instead of only cutting holes in the text
        step("Correcting what I could not prove")
        c = think(
            n,
            [{"role": "system", "content": base + "\n\n" + WRITE.format(found=found[:room]) + doubt}]
            + rest
            + [
                {"role": "assistant", "content": a},
                {
                    "role": "user",
                    "content": MEND.format(
                        lost="\n".join("- " + x[:300] for x in lost) or "- (none)",
                        odd=(
                            "\n\nThese numbers are not in the sources. Correct or remove each one unless it is a plain calculation: "
                            + ", ".join(odd[:20])
                            if odd
                            else ""
                        ),
                    ),
                },
            ],
            4500 if long else 2600,
            deep,
            budget=1200 if long else 700,
        )
        c = re.sub(r"^SEARCH:.*$", "", c, flags=re.M).strip()
        if len(c) > 15:
            a = c
        step("Proving the corrected answer")
        a, weak = prove(n, base, rest, found[:room], a)
    odd = loose(a, found + q)
    if doubt:
        a = (
            f"**I found nothing to show that this is true: \"{claim.rstrip('.')}\".** So I am not answering as if it were."
            + ("\n\n" + a if len(re.findall(r"\w+", a)) > 5 else "")
        )
    empty = len(re.findall(r"\w+", re.sub(r"\|.*", "", a))) < 4
    silent = len(a.split()) < 45 and re.search(
        r"(do(es)?|did) not (state|mention|say|give|contain|specify|provide|include)|could not (confirm|find)", a, re.I
    )
    years = [int(y) for y in re.findall(r"\b20\d\d\b", q)]
    recent = bool(year) or max(years, default=0) >= time.localtime().tm_year - 1  # newer than what the model learned
    thin = not empty and not silent and weak >= 0.4 and len(a.split()) < 60  # the proof left only a scrap of the answer
    if (
        (empty or silent or thin) and not doubt and not NAMED.search(q) and not recent
    ):  # say what the AI knows itself, and say plainly that it is not proven
        step("Not in the sources, asking the AI's own memory")
        k = think(
            n,
            [
                {
                    "role": "system",
                    "content": base
                    + "\n\nAnswer from your own knowledge in at most 90 words. If you are not sure, or if you do not clearly know the exact thing asked about, reply only: UNKNOWN",
                }
            ]
            + [{"role": "user", "content": q}],
            400,
            False,
            0.1,
        )
        if re.search(
            r"(do|does) not have (access|real|live)|real.?time|cannot confirm|please (specify|clarify)|would you like|as an ai|let me know",
            k,
            re.I,
        ):
            k = ""  # talk about itself is no answer
        if k and "UNKNOWN" not in k and thin:
            a += "\n\n**Not proven, from the AI's own memory, so check it:** " + k
        elif k and "UNKNOWN" not in k:
            return (
                "**Not proven: my sources did not show this.** From the AI's own memory, so check it before you rely on it:\n\n"
                + k
                + MARK
                + "*No source checked.*"
            )
    if empty:
        return (
            "I could not prove an answer to this from my sources, so I am not giving one."
            + MARK
            + "*Try asking it another way, or paste a page or document you trust and ask about that.*"
        )
    if weak:
        odd = [x for x in odd if x in a]
    links = list(dict.fromkeys(re.findall(r"^\[([^\]\n]{3,90})\] (https?://\S+)", found, re.M)))
    W = {x.lower() for x in re.findall(r"[^\W_]{5,}|\d[\d,.]+\d", a)}
    block = {}  # name the sources that share most with the answer
    for u, t in re.findall(r"^\[[^\]\n]{3,90}\] (https?://\S+)\n(.*?)(?=\n\n\[|\Z)", found, re.M | re.S):
        block[u] = max(block.get(u, 0), sum(x in t.lower() for x in W))
    top = max(block.values(), default=0)
    used = [x for x in sorted(links, key=lambda x: -block.get(x[1], 0)) if x[1] in a or block.get(x[1], 0) > top * 0.3][
        :8
    ]
    note = (
        "*Checked against: "
        + ", ".join(
            f"[{t.replace('Wikipedia: ', '')} ({urllib.parse.urlsplit(u).netloc.removeprefix('www.')})]({u})"
            for t, u in used[:8]
        )
        + (
            "*"
            if used
            else "the Open-Meteo weather model*" if "[Open-Meteo" in found else "the sources found for this question*"
        )
    )
    if links and all("wikipedia.org" in u for _, u in links):
        note += "\n\n*Only Wikipedia was read. The web search did not answer this time, so other websites are missing. Ask again in 15 minutes for a wider search.*"
    if weak:
        note += "\n\n*I removed sentences I could not prove. Part of the story may be missing, even one whole side of a dispute.*"
    if odd:
        note += "\n\n*Please confirm these figures, I did not find them in the sources: " + ", ".join(odd[:8]) + "*"
    return second + a + MARK + note
