"""The files of a chat: what the user attached and what was made. They are known in every later message, also in very long chats."""

import os
import re
import time
import urllib.parse
import zipfile

import job_runner
import pc_tools
from server.links import inside
from server.messages import typed, words_of
from server.texts import OWNER, SECRET

LONGEST = 40000  # characters of a file that go into the chat; the rest is read from the file itself
SAVED = re.compile(r"--- Saved on this PC: (.+)")
LINK = re.compile(r"\]\(/jobs/([^)\s?]+)\?download=1\)")
MADE = re.compile(r"(?:Made|Saved|Wrote|Changed) (.+?\.\w{1,5})(?= with |\s*$)", re.M)
CHANGED = re.compile(r"^- `([A-Za-z]:[\\/][^`]+)`", re.M)
SPARE = re.compile(r"(backup|_bak|\bbak|_old|_orig(inal)?)\b|\.bak$", re.I)
PLACE = re.compile(r"(?<![\w/])[A-Za-z]:[\\/][^\n\"'<>|*?]+")


def named(t):
    """Files and folders of this PC that a text names, also with spaces in the name."""
    found = []
    for p in PLACE.findall(t):
        p = p.rstrip(" .,;:)")
        while len(p) > 3 and not os.path.exists(p):
            shorter = re.sub(r"[\s.,;:)]+[^\s.,;:)]*$", "", p)
            if shorter == p:
                break
            p = shorter
        if len(p) > 3 and os.path.exists(p):
            found.append(p)
    return found


def text_of(path):
    """The text of a file the browser cannot read itself."""
    kind = os.path.splitext(path)[1].lower()
    read = {
        ".xlsx": pc_tools.xlsx_text,
        ".xlsm": pc_tools.xlsx_text,
        ".docx": pc_tools.docx_text,
        ".pptx": pc_tools.pptx_text,
    }.get(kind)
    if read:
        t = read(path)
    elif kind == ".zip":
        with zipfile.ZipFile(path) as z:
            t = "Files in it:\n" + "\n".join(f"{i.filename} ({i.file_size} bytes)" for i in z.infolist()[:400])
    else:
        return ""
    more = f"\n[Cut here. The whole file has {len(t)} characters: open it for the rest.]" if len(t) > LONGEST else ""
    return t[:LONGEST] + more


def read(path):
    """The text of a file of any kind that has text, or nothing."""
    try:
        if path.lower().endswith(".pdf"):
            return pc_tools.pdf_text(path)
        if path.lower().endswith((".txt", ".md", ".csv", ".tsv", ".json", ".html", ".log")):
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                return f.read(LONGEST)
        return text_of(path)
    except Exception as e:
        print("not readable:", path, e, flush=True)
        return ""


def material(ms, longest=20000):
    """What the files say that the last message is about."""
    T = [(p, read(p)) for p in newest(ms)]
    return "\n\n".join(f"FILE {os.path.basename(p)}:\n{t}" for p, t in T if t.strip())[:longest]


def keep(name, data, secret=False):
    """Saves an attached file in a folder of its own and returns where it is and what it says."""
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", os.path.basename(name)).strip(" .")[-120:] or "file"
    folder = pc_tools.free(
        os.path.join(job_runner.JOBS, time.strftime("%d %b %H.%M ") + "attached " + name[:30].strip(" ."))
    )
    os.makedirs(folder)
    path = os.path.join(folder, name)
    with open(path, "wb") as f:
        f.write(data)
    if secret:
        open(os.path.join(folder, SECRET), "w").close()
    try:
        return {"path": path, "text": text_of(path)}
    except Exception as e:
        return {"path": path, "text": f"(Its text could not be read: {e})"}


def files_of(ms):
    """[(path, who)] in the order they came into the chat. Files that are gone are left out."""
    found = {}
    n = 0
    for m in ms:
        t = words_of(m)
        n += m.get("role") == "user"
        if m.get("role") == "user":
            new = [(p.strip(), f"attached by the user in message {n}") for p in SAVED.findall(t)]
        elif m.get("role") == "assistant":
            new = [
                (os.path.join(job_runner.JOBS, *urllib.parse.unquote(p).split("/")), f"made in answer {n}")
                for p in LINK.findall(t)
            ] + [(p, f"changed in answer {n}") for p in CHANGED.findall(t)]
        elif m.get("role") == "tool":
            new = [(p.strip(), f"made in answer {n}") for p in MADE.findall(t)]
        else:
            new = []
        for p, who in new:
            p = os.path.normpath(p)
            if p not in found and os.path.isfile(p):
                found[p] = who
    F = list(found.items())
    spare = [x for x in F if SPARE.search(os.path.basename(x[0]))]  # a backup is never the newest version
    return spare + [x for x in F if x not in spare]


def places_of(ms):
    """Files and folders the user named by their place on the PC, such as a project."""
    return list(dict.fromkeys(p for m in ms if m.get("role") == "user" for p in named(typed(m))))[-5:]


def note(ms, most=14):
    """The list for the model. The newest version of a file is the last one."""
    F, P = files_of(ms), places_of(ms)
    places = "\n".join(f"- {p}" for p in P)
    places = "PLACES THE USER NAMED in this chat, newest last:\n" + places if P else ""
    if not F:
        return places
    old = f"({len(F) - most} older ones left out)\n" if len(F) > most else ""
    return (
        "FILES OF THIS CHAT, oldest first. If the user says it, that or the file, the newest fitting one is meant. "
        "Earlier versions stay as they are, so no backup is needed.\n"
        + old
        + "\n".join(f"- {p} ({who})" for p, who in F[-most:])
        + ("\n" + places if places else "")
    )


def newest(ms):
    """The files the last message is most likely about: those it brings, otherwise the ones that came last."""
    F = files_of(ms)
    if not F:
        return []
    here = [p for p in map(str.strip, SAVED.findall(words_of(ms[-1]))) if os.path.isfile(p)]
    return here or [p for p, who in F if who == F[-1][1]][-4:]


def claim(ms, chat):
    """Attached files belong to the chat they were sent in, so they are deleted with it."""
    for m in ms:
        for p in SAVED.findall(words_of(m)) if m.get("role") == "user" else ():
            folder = os.path.dirname(os.path.normpath(p.strip()))
            mark = os.path.join(folder, OWNER)
            if chat and inside(p.strip()) and os.path.isdir(folder) and not os.path.exists(mark):
                if not os.path.exists(os.path.join(folder, SECRET)):
                    with open(mark, "w") as f:
                        f.write(chat)
