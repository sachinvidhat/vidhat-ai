"""Questions about the figures in a table file: a small program works them out from the file itself, not the model in its head."""

import os
import re
import tempfile

import job_runner
import pc_tools
from server import chat_files
from server.messages import FIGURES, MAKES, typed, words_of
from server.thinking import think

TABLES = (".xlsx", ".xlsm", ".csv", ".tsv")
FILE = re.compile(r"\b(excel|spreadsheet|csv|pdf)( (file|sheet|table))?\b", re.I)
ORDER = re.compile(  # something is to be changed, not worked out
    r"^\W*((now|then|please|also|and|next|(can|could|would|will) you|i want( you)? to|let's) )*(add|insert|put|delete|set|sort|undo|write|fill|format|list|run|rename|summari[sz]e)\b",
    re.I,
)
PASS_ON = "NOT ABOUT THE FILES"
WRITE = """You write one short Python program that works out the answer to a question from table files on this PC. It only reads the files and prints. pandas and openpyxl are installed.
- Open the files by the full paths given. Convert text to numbers where needed.
- Keep it short: no comments, no try/except, no functions unless needed.
- Never type the data into the program. Print every figure the answer needs, with a clear label, in full and with the way it adds up (for example the total and its parts by group if there are up to 12).
- If a question has a winner, also print the second one, and check for more rows of the same name that belong together: print both the biggest single row and the biggest total by name.
If the question cannot be answered from these files, or the user wants something made or changed, write only: NOT ABOUT THE FILES
Otherwise reply with the program only, in one ```python block."""
SAY = """Answer the user's question with the results of a program that read the file. Use only these figures and copy them exactly, with thousands separators. Start with the answer. Then at most a few short lines on how it adds up. Do not mention the program, its code or its print-out. Use the user's language."""


def tables(ms):
    """The newest version of the table this is about, and one more if there are two different ones."""
    F = [p for p, _ in chat_files.files_of(ms) if p.lower().endswith(TABLES)]
    here = [p for p in chat_files.newest(ms) if p in F] if "Saved on this PC: " in words_of(ms[-1]) else []
    return (here or F[-1:])[:4]


def about(ms):
    q = typed(ms[-1])
    if (
        ms[-1].get("role") != "user"
        or len(q) > 2000
        or not FIGURES.search(q)
        or ORDER.search(q)
        or chat_files.PLACE.search(q)
    ):
        return []
    if MAKES.search(FILE.sub(" ", q)):
        return []
    return tables(ms)


def look(path):
    """The first and the last rows, and how many there are."""
    try:
        if path.lower().endswith((".xlsx", ".xlsm")):
            t = pc_tools.xlsx_text(path)
        else:
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                t = f.read(2_000_000)
    except Exception as e:
        return f"(could not be read: {e})"
    L = t.splitlines()
    return "\n".join(L[:12] + ([f"... {len(L)} lines in all ...", *L[-2:]] if len(L) > 14 else L[12:]))[:5000]


def invented(text, source):
    """Figures of three digits and more in the answer that the program did not print."""
    numbers = lambda t: {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}
    have = numbers(source)
    return sorted(x for x in numbers(text) if x >= 100 and not any(abs(x - y) < 0.51 for y in have))


def with_values(F, folder):
    """Copies in which every formula has its value: a file made by a program has none until Excel opens it."""
    new = [os.path.join(folder, f"{i}_" * (len(F) > 1) + os.path.basename(p)) for i, p in enumerate(F, 1)]
    pairs = [x for p, q in zip(F, new) if p.lower().endswith((".xlsx", ".xlsm")) for x in (p, q)]
    if pairs:
        tool = os.path.join(os.path.dirname(pc_tools.__file__), "formulas.py")
        state, _, err = job_runner.sh([job_runner.PY, tool, *pairs], folder, wait=90)
        if state != 0:
            print("formulas:", err[-300:], flush=True)
    return [q if os.path.exists(q) else p for p, q in zip(F, new)]


def work_out(n, ms, step):
    """The answer, or None when the question is about something else."""
    F = about(ms)
    if not F:
        return None
    with tempfile.TemporaryDirectory() as folder:
        step("Working it out from the file")
        return from_files(n, ms, with_values(F, folder), folder, step)


def from_files(n, ms, F, folder, step):
    q = typed(ms[-1])
    talk = "\n".join(f"{m['role']}: {typed(m)[:600]}" for m in ms[-5:-1] if m.get("role") in ("user", "assistant"))
    ask = [
        {"role": "system", "content": WRITE},
        {
            "role": "user",
            "content": (f"Earlier in the chat:\n{talk}\n\n" if talk else "")
            + "THE FILES:\n"
            + "\n\n".join(f"{p}\n{look(p)}" for p in F)
            + f"\n\nTHE QUESTION:\n{q}",
        },
    ]
    for _ in range(3):
        t = think(n, ask, 1500)
        code = re.search(r"```(?:python)?\s*\n(.*?)```", t, re.S)
        if PASS_ON in t and not code:
            return None
        f = os.path.join(folder, "figures.py")
        with open(f, "w", encoding="utf-8") as h:
            h.write(code[1] if code else t)
        state, out, err = job_runner.sh([job_runner.PY, f], folder, wait=120)
        if state == 0 and out.strip() and not re.search(r"\bnan\b", out, re.I):
            t = think(
                n,
                [
                    {"role": "system", "content": SAY},
                    {
                        "role": "user",
                        "content": f"{talk}\n\nTHE QUESTION:\n{q}\n\nRESULTS from {', '.join(map(os.path.basename, F))}:\n{out[:8000]}",
                    },
                ],
                1200,
            )
            if not invented(t, out + q):
                return t
            step("Checking the figures once more")
            return "The figures from the file:\n\n```\n" + out.strip()[:3000] + "\n```"
        step("The first try did not work, once more")
        why = (
            err[-1500:]
            if err.strip() and state
            else "It printed nothing, or a figure that is empty (nan):\n" + out[:800]
        )
        ask += [
            {"role": "assistant", "content": t},
            {"role": "user", "content": f"That failed:\n{why}\nWrite it again."},
        ]
    return None
