"""Looks up names and trends the model does not know."""

import re
import time

import websearch
from server.thinking import form


def look_up(n, q, step):
    """What the web says about the names in a request that the model does not surely know: new trends, characters, people, products."""
    if websearch.off():
        return "", ""
    try:
        a = form(
            n,
            [
                {
                    "role": "user",
                    "content": f"Today is {time.strftime('%d %B %Y')}. A user wrote:\n{q[:1500]}\n\nname = the one proper name in it that matters: a certain person, character, meme, trend, song, film, brand, product, event or new term, exactly as the user wrote it. Ordinary words, animals, things, places everybody knows, moods and scenes are not names: then leave name empty.\nknown = true only if you are completely sure who or what this name is and what it looks like. A nickname, a meme, a trend or anything newer than your training is not known.",
                }
            ],
            {"name": {"type": "string"}, "known": {"type": "boolean"}},
            80,
            0,
        )
        w = "" if a["known"] else a["name"].strip()
    except Exception as e:
        print("look_up:", e, flush=True)
        return "", ""
    if len(w) < 3 or re.match(r"(none|empty|n/?a)\b", w, re.I):
        return "", ""
    step(f"I am not sure I know this, so I look it up: {w[:80]}")
    try:
        return w, websearch.facts(w, "", w[:120] + (" meaning trend" if len(w.split()) < 4 else ""), loose=True) or ""
    except Exception as e:
        print("look_up:", e, flush=True)
        return w, ""
