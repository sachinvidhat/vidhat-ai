"""Saved workflows."""

import os
import re

from abilities.files import on, read, slug, write
from abilities.settings import FLOWS


# ---- Workflows ----
def flows():
    return (
        {f[:-3]: read(os.path.join(FLOWS, f)) for f in sorted(os.listdir(FLOWS)) if f.endswith(".md")}
        if on("workflows") and os.path.isdir(FLOWS)
        else {}
    )


def flow_steps(text):
    return [
        re.sub(r"^\s*(\d+[.)]|[-*])\s+(\[.\]\s*)?", "", l).strip()
        for l in text.splitlines()
        if re.match(r"\s*(\d+[.)]|[-*])\s+\S", l)
    ][:12]


def save_workflow(a):
    S = [" ".join(str(x).split()) for x in a["steps"] if str(x).strip()][:12]
    k = slug(a["name"])
    if not S or not k:
        return "Not saved: give a name and the steps."
    write(
        os.path.join(FLOWS, k + ".md"),
        f"# {a['name']}\n\n" + "\n".join(f"{i}. {re.sub(r'^\d+[.)]\s*', '', s)}" for i, s in enumerate(S, 1)) + "\n",
    )
    return f"Saved the workflow {k} with {len(S)} steps. The user starts it with: run the workflow {k}."
