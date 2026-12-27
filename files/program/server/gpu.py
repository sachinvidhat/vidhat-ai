"""Sharing the graphics card with other programs, through one lock file."""

import ctypes
import json
import os
import time

from server.paths import HERE, LOCK


def rendering():
    """True while a render holds the graphics card: the lock file exists and its process is alive."""
    try:
        pid = int(json.load(open(LOCK, encoding="utf-8"))["pid"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if pid == os.getpid():
        return False
    if os.name != "nt":
        return os.path.exists(f"/proc/{pid}")
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return k.GetLastError() == 5
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return code.value == 259


def who():
    """The program that holds the card, as it calls itself."""
    try:
        return str(json.load(open(LOCK, encoding="utf-8"))["owner"])[:40]
    except (OSError, ValueError, KeyError, TypeError):
        return "another program"


def hold_card():
    """Takes the shared lock, so other programs wait while a picture or video is made. False if another program was faster."""
    if not LOCK or not os.path.isdir(os.path.dirname(LOCK)):
        return True
    if rendering():
        return False
    try:
        if os.path.exists(LOCK):  # left behind by a program that is gone
            os.remove(LOCK)
        with open(LOCK, "x", encoding="utf-8") as f:
            json.dump(
                {"owner": "chatbot", "pid": os.getpid(), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "priority": 0},
                f,
            )
    except OSError:
        return not rendering()
    return True


def give_card():
    try:
        if json.load(open(LOCK, encoding="utf-8"))["pid"] == os.getpid():
            os.remove(LOCK)
    except (OSError, ValueError, KeyError, TypeError):
        pass


def busy_pc():
    """True while a render has the card, or until the time written in 'pause until.txt' (HH:MM today)."""
    if rendering():
        return True
    try:
        return time.strftime("%Y-%m-%d %H:%M") < open(os.path.join(HERE, "pause until.txt")).read().strip()
    except OSError:
        return False
