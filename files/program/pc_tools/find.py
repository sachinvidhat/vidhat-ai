"""Finds files, duplicates and what fills the disk."""

import os
import re
import shutil
import time

from pc_tools.places import free, place
from pc_tools.settings import OUT


def find_files(a):
    w = [x for x in str(a.get("words", "")).lower().split() if x]
    root = place(a.get("folder") or os.path.expanduser("~"))
    hits, t = [], time.time()
    if not w:
        raise ValueError("Give part of the file name.")
    for d, ds, fs in os.walk(root):
        ds[:] = [
            x
            for x in ds
            if x.lower()
            not in ("appdata", "node_modules", ".git", "windows", "$recycle.bin", "__pycache__", "site-packages")
        ]
        for f in fs:
            if all(x in (os.path.basename(d) + " " + f).lower() for x in w) and any(x in f.lower() for x in w):
                try:
                    q = os.stat(os.path.join(d, f))
                    hits.append((q.st_mtime, q.st_size, os.path.join(d, f)))
                except OSError:
                    pass
        if time.time() - t > 25:
            break
    hits.sort(reverse=True)
    late = time.time() - t > 25
    return (
        f"{len(hits)} found in {root}, newest first\n"
        + "\n".join(f"{time.strftime('%d %b %Y', time.localtime(m))}  {z // 1024} KB  {p}" for m, z, p in hits[:40])
        if hits
        else f"Nothing found in {root}."
    ) + ("\nStopped after 25 seconds, so there may be more. Name a smaller folder." if late else "")


def find_duplicates(a):
    """Same content, whatever the name. Reads only; deletes nothing."""
    import csv, hashlib

    root = place(a.get("folder"))
    least = max(0.0, float(a.get("min_mb") or 1)) * 1e6
    t0 = time.time()
    size, n, late = {}, 0, False
    if re.fullmatch(r"[A-Za-z]:", root):
        root += "\\"
    if not os.path.isdir(root):
        raise ValueError("That folder or drive does not exist.")
    skip = (
        "windows",
        "$recycle.bin",
        "system volume information",
        "node_modules",
        ".git",
        "__pycache__",
        "site-packages",
        "program files",
        "program files (x86)",
        "programdata",
        "appdata",
    )
    for d, ds, fs in os.walk(root):
        ds[:] = [
            x
            for x in ds
            if x.lower() not in skip
            and not os.path.islink(os.path.join(d, x))
            and not (hasattr(os.path, "isjunction") and os.path.isjunction(os.path.join(d, x)))
        ]
        for f in fs:
            p = os.path.join(d, f)
            try:
                z = os.stat(p)
                n += 1
            except OSError:
                continue
            if z.st_size >= least:
                size.setdefault(z.st_size, []).append((p, z.st_mtime, (z.st_dev, z.st_ino)))
        if time.time() - t0 > 240:
            late = True
            break

    def digest(p, whole):
        h = hashlib.blake2b(digest_size=16)
        with open(p, "rb") as f:
            h.update(f.read(1 << 18))
            if whole:
                while b := f.read(1 << 22):
                    h.update(b)
        return h.digest()

    same = []
    for z, L in sorted(size.items(), reverse=True):
        L = list({x[2]: x for x in L}.values())  # two names of one and the same file waste no space
        for whole in (False, True):
            G = {}
            for x in L:
                try:
                    G.setdefault(digest(x[0], whole), []).append(x)
                except OSError:
                    pass
            L = [x for g in G.values() if len(g) > 1 for x in g]
            groups = [g for g in G.values() if len(g) > 1]
            if not L or z <= 1 << 18:
                break
        same += [(z, sorted(g, key=lambda x: x[1])) for g in groups]
        if time.time() - t0 > 540:
            late = True
            break
    if not same:
        return f"No duplicates of {least / 1e6:g} MB or more in {root}. {n} files looked at." + (
            " Stopped early, so there may be some." if late else ""
        )
    same.sort(key=lambda x: -x[0] * (len(x[1]) - 1))
    waste = sum(z * (len(g) - 1) for z, g in same)
    os.makedirs(OUT, exist_ok=True)
    out = free(os.path.join(OUT, "Duplicate files.csv"))
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Group", "Size MB", "Changed", "File"])
        [
            w.writerow([i, round(z / 1e6, 1), time.strftime("%Y-%m-%d %H:%M", time.localtime(m)), p])
            for i, (z, g) in enumerate(same, 1)
            for p, m, _ in g
        ]
    return (
        f"{len(same)} groups of identical files in {root}, {waste / 1e9:.2f} GB could be freed by keeping one of each. {n} files looked at. Full list: {out}\nBiggest first:\n"
        + "\n".join(f"- {z / 1e6:.0f} MB x {len(g)}: " + " | ".join(p for p, _, _ in g[:4]) for z, g in same[:15])
        + ("\nStopped early because it took too long, so there may be more." if late else "")
        + "\nNothing was deleted. Ask the user which ones to remove."
    )


def disk_space(a):
    """What fills a drive or folder, biggest first. Reads only."""
    root = place(a.get("folder"))
    root += "\\" if re.fullmatch(r"[A-Za-z]:", root) else ""
    t0 = time.time()
    R, late = [], False

    def total(p):
        s = 0
        for d, ds, fs in os.walk(p):
            ds[:] = [x for x in ds if not os.path.islink(os.path.join(d, x))]
            for f in fs:
                try:
                    s += os.lstat(os.path.join(d, f)).st_size
                except OSError:
                    pass
            if time.time() - t0 > 200:
                break
        return s

    for e in os.scandir(root):
        try:
            R.append(
                (total(e.path) if e.is_dir(follow_symlinks=False) else e.stat(follow_symlinks=False).st_size, e.path)
            )
        except OSError:
            pass
        if time.time() - t0 > 200:
            late = True
            break
    u = shutil.disk_usage(root)
    R.sort(reverse=True)
    return (
        f"{root}: {u.free / 1e9:.1f} GB free of {u.total / 1e9:.0f} GB.\n"
        + "\n".join(f"{z / 1e9:.2f} GB  {p}" for z, p in R[:20])
        + ("\nStopped after 200 seconds, so sizes may be too low." if late else "")
    )
