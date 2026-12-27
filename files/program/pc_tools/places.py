"""Finds the place of a file the user names."""

import os
import re
import shutil
import time

from pc_tools.settings import BACK, NAMES, OUT, SECRET
from pc_tools.yes_no import need


def known(p):
    """Desktop, Documents and so on, wherever Windows really keeps them (OneDrive often moves them)."""
    m = re.match(
        r"(?:(?:[a-z]:[\\/]users[\\/][^\\/]+|~|%userprofile%)[\\/])?(desktop|documents|downloads|pictures|music|videos)(?=[\\/]|$)",
        p,
        re.I,
    )
    if not m or os.name != "nt" and not os.environ.get("PCTOOLS_SHELL"):
        return p
    try:
        if os.environ.get("PCTOOLS_SHELL"):
            real = os.path.join(os.environ["PCTOOLS_SHELL"], m[1].capitalize())
        else:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            ) as k:
                real = os.path.expandvars(winreg.QueryValueEx(k, NAMES[m[1].lower()])[0])
    except OSError:
        real = ""
    return real + p[m.end() :] if real and os.path.isdir(real) else p


def place(p, new=False):
    p = str(p or "").strip().strip('"')
    if not p:
        raise ValueError("Give a path.")
    p = os.path.expandvars(os.path.expanduser(known(p)))
    if p.startswith(("\\\\", "//")):
        need("Your AI wants to reach another computer", p)
    p = os.path.realpath(p if os.path.isabs(p) else os.path.join(OUT, p))
    if SECRET.search(p):
        need(
            "Your AI wants to open something private",
            f"{p}\n\nThis can hold passwords, keys or signed-in sessions, or is on another computer.",
        )
    if new:
        os.makedirs(OUT, exist_ok=True)
    return p


def backup(p):
    if os.path.exists(p):
        os.makedirs(BACK, exist_ok=True)
        shutil.copy2(p, os.path.join(BACK, time.strftime("%Y%m%d-%H%M%S ") + os.path.basename(p)))


def free(p):
    b, e = os.path.splitext(p)
    i = 2
    while os.path.exists(p):
        p = f"{b} {i}{e}"
        i += 1
    return p


def named(a, ext, default):
    """A new file gets its own result folder, so it can be downloaded in the chat and goes when the chat is deleted."""
    n = (
        re.sub(r"[^\w .()-]", "", os.path.splitext(os.path.basename(str(a.get("name") or default)))[0]).strip(" .")[:80]
        or default
    )
    d = a.get("folder") or free(os.path.join(OUT, "Jobs", time.strftime("%d %b %H.%M ") + n[:40].strip()))
    os.makedirs(d, exist_ok=True)
    return free(os.path.join(d, n + ext))
