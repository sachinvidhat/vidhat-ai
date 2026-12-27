"""Finds and opens skills."""

import os
import re

from abilities.files import on, read, slug
from abilities.settings import SKILLS


# ---- Skills ----
def head(text):
    """Name and description from the top of a SKILL.md."""
    m = re.match(r"\s*---\s*\n(.*?)\n---", text, re.S)
    out = {}
    for k in ("name", "description"):
        x = re.search(rf"^{k}:[ \t]*([>|][-+]?)?[ \t]*(.*(?:\n[ \t]+.*)*)", m[1], re.M) if m else None
        out[k] = " ".join(x[2].split()).strip("\"' ") if x else ""
    return out


def skills():
    """{name: (description, folder)}"""
    if not on("skills") or not os.path.isdir(SKILLS):
        return {}
    out = {}
    for d in sorted(os.listdir(SKILLS)):
        t = read(os.path.join(SKILLS, d, "SKILL.md"))
        if t:
            h = head(t)
            out[d] = (h["description"] or " ".join(re.sub(r"[#*]", "", t).split())[:200], os.path.join(SKILLS, d))
    return out


def open_skill(name, file=""):
    """The instructions of a skill, or one of its other files."""
    S = skills()
    k = slug(name)
    k = k if k in S else next((s for s in S if k and k in s), None)
    if not k:
        raise ValueError("No such skill. There are: " + (", ".join(S) or "none"))
    folder = S[k][1]
    p = os.path.realpath(os.path.join(folder, file or "SKILL.md"))
    if not p.startswith(os.path.realpath(folder) + os.sep) or not os.path.isfile(p):
        raise ValueError("No such file in this skill.")
    rest = [os.path.relpath(os.path.join(b, f), folder) for b, _, F in os.walk(folder) for f in F if f != "SKILL.md"]
    return read(p)[:16000] + (
        f"\n\n(The skill's folder is {folder}"
        + (", with these other files: " + ", ".join(rest[:40]) if rest else "")
        + ")"
        if not file
        else ""
    )


COMMON = set(
    "this that with from when what your user users uses used using make makes want wants need needs should would could about into them they their have also more like such skill skills file files work help please create guide task tasks asks whenever trigger".split()
)


def tokens(t):
    return {w.rstrip("s")[:7] for w in re.findall(r"[a-z]{4,}", t.lower())} - {w.rstrip("s")[:7] for w in COMMON}


def skill_for(question):
    """The skill that fits a written answer, or "". Jobs choose their skills themselves."""
    q = tokens(question)
    best = (0, "")
    for k, (d, _) in skills().items():
        named = re.search(r"\b" + re.escape(k).replace(r"\-", "[ -]") + r"\b", question, re.I)
        best = max(best, (9 if named else len(q & tokens(k)) * 1.5 + len(q & tokens(d)), k))
    return best[1] if best[0] >= 3 else ""
