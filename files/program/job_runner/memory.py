"""Keeps a long job inside the model's memory."""

import glob
import json
import os
import re

from job_runner.files import cut
from job_runner.settings import RECIPES


def lighten(ms, keep=2):
    """Old pictures leave the conversation; the words about them stay."""
    at = [
        i
        for i, m in enumerate(ms)
        if isinstance(m.get("content"), list) and any(x["type"] == "image_url" for x in m["content"])
    ]
    for i in at[1:-keep] if len(at) > keep + 4 else []:
        ms[i] = {
            **ms[i],
            "content": "\n".join(x["text"] for x in ms[i]["content"] if x["type"] == "text")
            + "\n(pictures no longer shown; look again if needed)",
        }


def shrink(ms):
    """Long jobs: old outputs and old programs become short, so the memory never overflows."""
    if (
        sum(
            len(str(m.get("content") if isinstance(m.get("content"), str) else ""))
            + len(str(m.get("tool_calls") or ""))
            for m in ms
        )
        < 45000
    ):
        return
    for m in ms[2:-6]:
        if m.get("role") == "tool" and len(m["content"]) > 600:
            m["content"] = cut(m["content"], 500)
        for c in m.get("tool_calls") or []:
            f = c["function"]
            if len(f["arguments"]) > 900:
                try:
                    f["arguments"] = json.dumps(
                        {k: cut(v, 600) if isinstance(v, str) else v for k, v in json.loads(f["arguments"]).items()}
                    )
                except ValueError:
                    pass


def words(t):
    return {w[:6] for w in re.findall(r"[a-z]{4,}", t.lower())} - {
        "please",
        "should",
        "could",
        "would",
        "these",
        "those",
        "image",
        "images",
        "that",
        "this",
        "with",
        "from",
        "them",
        "make",
        "want",
        "just",
    }


def recipe(task):
    """The program of an earlier, similar job that ended well."""
    best = max(
        (
            (len(words(task) & words(t.split("\n", 1)[0])) / max(3, len(words(task) | words(t.split("\n", 1)[0]))), t)
            for t in (open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(RECIPES, "*.txt")))
        ),
        default=(0, ""),
    )
    return best[1][:6000] if best[0] >= 0.34 else ""
