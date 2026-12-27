"""Installs and saves skills."""

import io
import os
import re
import shutil
import urllib.parse
import zipfile

import pc_tools
from abilities.files import fetch, slug, write
from abilities.settings import SKILLS
from abilities.skills import head, skills


def unpack(source, which=""):
    """Finds skills in a GitHub address, a zip, a SKILL.md address or a folder. Returns {name: {path: bytes}}."""
    source = source.strip().strip('"<>').rstrip("/")
    inside = ""
    if os.path.exists(pc_tools.known(source)):
        root = pc_tools.known(source)
        root = os.path.dirname(root) if root.endswith(".md") else root
        if root.lower().endswith(".zip") or root.lower().endswith(".skill"):
            files = unzip(open(root, "rb").read(), False)
        else:
            files = {
                os.path.relpath(os.path.join(b, f), root).replace("\\", "/"): open(os.path.join(b, f), "rb").read()
                for b, _, F in os.walk(root)
                for f in F
                if os.path.getsize(os.path.join(b, f)) < 5e6
            }
        base = os.path.basename(root)
    else:
        m = re.match(r"(?:https?://)?(?:www\.)?skills\.sh/([\w.-]+)/([\w.-]+)(?:/([\w.-]+))?$", source)
        if m:
            source, which = f"https://github.com/{m[1]}/{m[2]}", which or m[3] or ""
        m = re.match(
            r"(?:https?://)?(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/(?:tree|blob)/([^/]+)/?(.*))?$",
            source,
        ) or re.match(r"()([\w-]+)/([\w.-]+)$", source)
        if m and m[1] == "":
            owner, repo, ref = m[2], m[3], ""
        elif m:
            owner, repo, ref, inside = (
                m[1],
                m[2],
                m[3] or "",
                re.sub(r"/?SKILL\.md$", "", urllib.parse.unquote(m[4] or "")),
            )
        if m:
            files = unzip(fetch(f"https://codeload.github.com/{owner}/{repo}/zip/{ref or 'HEAD'}"), True)
            base = os.path.basename(inside) or repo
        elif not source.startswith("https://"):
            raise ValueError("Give a GitHub address, a link to a SKILL.md or zip file, or a folder on this PC.")
        else:
            data = fetch(source)
            base = (
                source.split("/")[-2] if source.lower().endswith(".md") else os.path.splitext(source.split("/")[-1])[0]
            )
            files = unzip(data, False) if data[:2] == b"PK" else {"SKILL.md": data}
    out = {}
    for p in files:
        if p.split("/")[-1].upper() != "SKILL.MD" or inside and not (p + "/").startswith(inside + "/"):
            continue
        d = p.rpartition("/")[0]
        name = slug(head(files[p].decode("utf-8", "replace"))["name"] or d.split("/")[-1] or base)
        out[name] = {
            ("SKILL.md" if q == p else q[len(d) + 1 if d else 0 :]): b
            for q, b in files.items()
            if not d or q.startswith(d + "/")
        }
    if which:
        out = {k: v for k, v in out.items() if k == slug(which)} or {k: v for k, v in out.items() if slug(which) in k}
    return out


def unzip(data, drop_first):
    z = zipfile.ZipFile(io.BytesIO(data))
    out = {}
    for i in z.infolist():
        p = i.filename.replace("\\", "/")
        p = p.partition("/")[2] if drop_first else p
        if (
            p
            and not i.is_dir()
            and i.file_size < 5_000_000
            and ".." not in p.split("/")
            and not p.startswith("/")
            and ":" not in p
        ):
            out[p] = z.read(i)
    return out


def install_skill(a):
    found = unpack(str(a["source"]), str(a.get("which") or ""))
    if not found:
        return (
            "No SKILL.md was found there"
            + (f" with the name {a['which']}" if a.get("which") else "")
            + ". It may not be a skill. Look for another address."
        )
    if len(found) > 1 and str(a.get("which") or "").lower() != "all":
        return (
            f"{len(found)} skills are in there. Call install_skill again with which = one of these names (or all, only if the user asked for all):\n"
            + "\n".join(
                f"- {k}: {head(v['SKILL.md'].decode('utf-8', 'replace'))['description'][:140]}"
                for k, v in list(found.items())[:80]
            )
        )
    code = [
        f"{k}/{p}"
        for k, v in found.items()
        for p in v
        if p.lower().endswith((".py", ".js", ".ts", ".sh", ".ps1", ".bat", ".exe", ".cmd"))
    ]
    pc_tools.need(
        "Your AI wants to add a skill",
        f"{', '.join(found)[:300]}\n\nFrom: {a['source']}\n\n"
        + (
            f"It brings {len(code)} program file(s) that jobs may run on this PC."
            if code
            else "It contains instructions only, no programs."
        ),
        small=True,
    )
    for k, v in found.items():
        shutil.rmtree(os.path.join(SKILLS, k), ignore_errors=True)
        for p, b in v.items():
            t = os.path.join(SKILLS, k, *p.split("/"))
            os.makedirs(os.path.dirname(t), exist_ok=True)
            open(t, "wb").write(b)
    return (
        "Installed: "
        + "; ".join(f"{k} ({skills().get(k, ('',))[0][:200]})" for k in found)
        + (f". It has {len(code)} program file(s)." if code else ".")
    )


def save_skill(a):
    k = slug(a["name"])
    text = f"---\nname: {k}\ndescription: {' '.join(str(a['description']).split())}\n---\n\n{str(a['instructions']).strip()}\n"
    if not k or len(text) < 120:
        return "Not saved: the instructions are too short to be useful. Write the steps, the rules and what a good result looks like."
    write(os.path.join(SKILLS, k, "SKILL.md"), text)
    return f"Saved the skill {k} in {os.path.join(SKILLS, k)}."
