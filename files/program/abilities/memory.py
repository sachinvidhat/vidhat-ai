"""What the user asked to remember."""

import re

import pc_tools
from abilities.files import on, read, write
from abilities.settings import MEMORY


# ---- Memory ----
def remembered():
    return [l[2:].strip() for l in read(MEMORY).splitlines() if l.startswith("- ")] if on("memory") else []


def memory_note():
    """Goes into the rules of every chat and job."""
    M = remembered()
    return (
        (
            "\n\nWhat the user asked you to remember. Use it only where it helps, and never put it into a web search unless the question is about it:\n"
            + "\n".join("- " + m for m in M)
        )[:5000]
        if M
        else ""
    )


def remember(a):
    text = " ".join(str(a["text"]).split())[:500]
    M = remembered()
    if pc_tools.SECRET.search(text) or re.search(
        r"pass(word|code)|\bpin\b|\bcvv\b|\botp\b|api.?key|\b\d{12,19}\b", text, re.I
    ):
        return "Not saved: passwords, keys and card numbers do not belong in a plain text file."
    if text.lower() not in (m.lower() for m in M):
        write(MEMORY, "# What I remember\n\n" + "\n".join("- " + m for m in M + [text]) + "\n")
    return "Remembered: " + text


def forget(a):
    want = str(a["text"]).lower()
    M = remembered()
    gone = [m for m in M if want in m.lower() or m.lower() in want]
    if not gone:
        return "Nothing like that is remembered. Remembered now:\n" + "\n".join(M)
    write(MEMORY, "# What I remember\n\n" + "\n".join("- " + m for m in M if m not in gone) + "\n")
    return "Forgotten:\n" + "\n".join(gone)
