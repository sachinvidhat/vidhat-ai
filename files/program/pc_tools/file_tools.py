"""Lists, opens, writes and changes files, reminders and commands."""

import ctypes
import os
import re
import subprocess
import time

from pc_tools.places import backup, named, place
from pc_tools.read_files import docx_text, pdf_text, pptx_text, xlsx_text
from pc_tools.settings import OUT
from pc_tools.yes_no import need, risky


def remind_me(a):
    import threading

    m = float(re.search(r"\d+(\.\d+)?", str(a.get("minutes", "")))[0])
    t = str(a.get("text", "Reminder"))[:500]
    if not 0 < m <= 1440:
        raise ValueError("Between 1 minute and 24 hours.")

    def show():
        if os.name == "nt":
            ctypes.windll.user32.MessageBoxW(None, t, "Reminder from your AI", 0x40 | 0x40000 | 0x10000)

    x = threading.Timer(m * 60, show)
    x.daemon = True
    x.start()
    return f"Reminder set for {time.strftime('%H:%M', time.localtime(time.time() + m * 60))}. It only appears if the AI window is still running then."


def list_folder(a):
    p = place(a.get("path"))
    r = []
    for e in sorted(os.scandir(p), key=lambda e: (e.is_file(), e.name.lower()))[:200]:
        r.append(e.name + ("" if e.is_file() else "\\") + (f"  {e.stat().st_size // 1024} KB" if e.is_file() else ""))
    return f"{p}\n" + "\n".join(r)


def open_file(a):
    p = place(a.get("path"))
    if os.path.getsize(p) > 20_000_000:
        raise ValueError("That file is too big to read.")
    e = os.path.splitext(p)[1].lower()
    if e in (".xls", ".doc", ".ppt"):
        raise ValueError("Old Office format. Save it as " + e + "x first.")
    try:
        t = (
            {".docx": docx_text, ".pdf": pdf_text, ".xlsx": xlsx_text, ".xlsm": xlsx_text, ".pptx": pptx_text}[e](p)
            if e in (".docx", ".pdf", ".xlsx", ".xlsm", ".pptx")
            else open(p, encoding="utf-8", errors="strict").read()
        )
    except UnicodeDecodeError:
        raise ValueError("That is not a text file, so it cannot be read this way.")
    return t[:24000] + ("\n[cut short]" if len(t) > 24000 else "")


def edit_file(a):
    p = place(a.get("path"))
    old, new = str(a.get("old_text", "")), str(a.get("new_text", ""))
    raw = open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    t = raw.replace("\r\n", "\n")
    old, new = old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
    if not old or t.count(old) != 1:
        raise ValueError(f"old_text must appear exactly once; it appears {t.count(old) if old else 0} times.")
    need("Your AI wants to change a file", f"{p}\n\nREMOVE:\n{old[:1200]}\n\nPUT IN:\n{new[:1200]}", small=True)
    backup(p)
    t = t.replace(old, new)
    open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
    return f"Changed {p}. The old version is in AI files\\Backups."


def write_file(a):
    name = str(a.get("path") or "").strip().strip('"')
    p = place(name, True)
    if not os.path.exists(p) and not re.search(r"[\\/]", name):  # only a name: a new result of this chat
        p = named({"name": name}, os.path.splitext(name)[1] or ".txt", "Text")
    c = str(a.get("content", ""))
    there = os.path.exists(p)
    if there or not os.path.realpath(p).lower().startswith(os.path.realpath(OUT).lower()):
        need(
            "Your AI wants to " + ("REPLACE" if there else "create") + " a file", f"{p}\n\n{c[:1500]}", small=not there
        )
    if not os.path.isdir(os.path.dirname(p)):
        raise ValueError("That folder does not exist.")
    backup(p)
    open(p, "w", encoding="utf-8").write(c)
    return f"Saved {p}"


def run_command(a):
    c = str(a.get("command", "")).strip()
    d = place(a.get("folder") or OUT, True)
    if not c:
        raise ValueError("Empty command.")
    if len(c) > 2500:
        raise ValueError("Too long to show in full. Save it as a script file, or use shorter commands.")
    need(
        "Your AI wants to run a command",
        f"In folder: {d}\n\n{c}\n\nOnly press Yes if you understand and want this.",
        small=not risky(c),
    )
    t = time.time()
    x = (
        [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + c,
        ]
        if os.name == "nt"
        else ["sh", "-c", c]
    )
    try:
        r = subprocess.run(
            x,
            cwd=d,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=600,
            creationflags=0x08000000 if os.name == "nt" else 0,
        )
    except subprocess.TimeoutExpired:
        return "Stopped after 10 minutes."
    s = (r.stdout + b"\n" + r.stderr).decode("utf-8", "replace").strip()
    return f"Finished in {time.time() - t:.0f}s, exit code {r.returncode}.\n" + (
        s if len(s) < 9000 else s[:4000] + "\n[...]\n" + s[-4000:]
    )
