"""Lets the local AI work on this PC: files, commands, Word, audio and video. No folder is blocked.
Every command, every change, and opening saved passwords or keys asks with a Windows Yes/No box first. Changed files are backed up.
"""

import ctypes, html, os, re, shutil, subprocess, sys, time, zipfile
import config

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "AI files")
BACK = os.path.join(OUT, "Backups")
# Nothing is blocked. These only ask first, because they can hold passwords, keys or signed-in sessions.
SECRET = re.compile(
    r"(\\|/)(\.ssh|\.aws|\.gnupg|\.azure|\.kube|\.claude|\.telegram|\.config|user data|firefox|credentials|protect|vault)((\\|/)|$)|(\\|/)(\.env[^\\/]*|id_[a-z0-9]+|\.npmrc|\.netrc|\.git-credentials|login data|cookies|web data|key4\.db|logins\.json|[^\\/]*(password|passwd|secret|token|api.?key|credential|search key)[^\\/]*)$|\.(pem|key|pfx|p12|kdbx|ppk)$",
    re.I,
)

WAIT_MEANS_YES = config.get("no_answer_means") == "yes"


def ask(title, text):
    """A Yes/No box, always on top. settings.json decides whether it is shown and what no answer means."""
    if os.name != "nt":
        return os.environ.get("PCTOOLS_TEST") == "yes"
    wait = int(config.get("seconds_to_answer"))
    r = ctypes.windll.user32.MessageBoxTimeoutW(
        None,
        text[:3000]
        + ("\n[...cut, it is longer than shown]" if len(text) > 3000 else "")
        + f"\n\nNo answer in {wait} seconds counts as {'Yes' if WAIT_MEANS_YES else 'No'}.",
        title,
        0x4 | 0x30 | 0x40000 | 0x10000 | (0 if WAIT_MEANS_YES else 0x100),
        0,
        wait * 1000,
    )
    return r == 6 or WAIT_MEANS_YES and r == 32000


RISK = re.compile(
    r"\b(os\.(remove|unlink|rmdir|removedirs|rename|renames|replace)|shutil\.(move|rmtree)|send2trash|\.unlink|\.rmdir|\.rename|\.replace\(\s*(dst|target|new|Path|os)|remove-item|move-item|rename-item|clear-recyclebin|del|erase|rd|rmdir|rm|move|ren|robocopy)\b",
    re.I,
)
SYSTEM = re.compile(
    r"\b(winreg|reg(\.exe)? (add|delete|import)|set-itemproperty|remove-itemproperty|new-service|set-service|stop-service|sc(\.exe)? (config|delete)|schtasks|register-scheduledtask|netsh|bcdedit|diskpart|format-volume|shutdown|restart-computer|stop-computer|set-executionpolicy|net (user|localgroup)|uninstall|winget (install|uninstall)|msiexec|takeown|icacls|setx|cipher)\b|\bformat\s+[a-z]:",
    re.I,
)
OUTSIDE = re.compile(r"[a-z]:[\\/]|expanduser|path\.home|userprofile|onedrive|~[\\/]|\$home|\$env:", re.I)


def risky(code):
    """Hard to undo: deletes, moves or renames things outside the job's own folder, or changes Windows itself."""
    return bool(SYSTEM.search(code) or RISK.search(code) and OUTSIDE.search(code))


def need(title, text, small=False):
    """Asks the user. small: easy to undo or asked for in so many words, so only the setting "always" shows the box."""
    if config.get("ask") == "never" or small and config.get("ask") != "always":
        return
    if not ask(title, text):
        raise PermissionError(
            "NOT DONE. The user said No, so nothing was saved, changed or run. Do not try it another way. Begin your reply with the words: Not done. Then say why, and ask what they want instead."
        )


NAMES = {
    "desktop": "Desktop",
    "documents": "Personal",
    "downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
    "pictures": "My Pictures",
    "music": "My Music",
    "videos": "My Video",
}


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


def docx_text(p):
    x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8", "replace")
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>|<w:br/>", "\n", x)))


def pdf_text(p):
    sys.path.insert(0, os.path.join(HERE, "lib"))
    import pypdf

    r = pypdf.PdfReader(p)
    out, n = [], 0
    if r.is_encrypted and not r.decrypt(""):
        raise ValueError("That PDF needs a password.")
    for i, g in enumerate(r.pages, 1):
        x = (g.extract_text() or "").strip()
        out.append(f"[page {i} of {len(r.pages)}]\n{x}")
        n += len(x)
        if n > 24000:
            break
    if n < 20:
        raise ValueError(
            "That PDF is only pictures of pages, with no text inside. Add screenshots of the pages to the chat instead."
        )
    return "\n".join(out)


def xlsx_text(p):
    z = zipfile.ZipFile(p)
    X = lambda n: z.read(n).decode("utf-8", "replace")
    tx = lambda s: html.unescape("".join(re.findall(r"<t(?: [^>]*)?>(.*?)</t>", s, re.S)))
    S = (
        [tx(x) for x in re.findall(r"<si>(.*?)</si>", X("xl/sharedStrings.xml"), re.S)]
        if "xl/sharedStrings.xml" in z.namelist()
        else []
    )
    rel = {
        m[1]: m[2]
        for t in re.findall(r"<Relationship [^>]*>", X("xl/_rels/workbook.xml.rels"))
        if (m := (None, *(re.search(k + r'="([^"]+)"', t)[1] for k in ("Id", "Target"))))
    }
    out = []
    for t in re.findall(r"<sheet [^>]*>", X("xl/workbook.xml")):
        f = rel[re.search(r'r:id="([^"]+)"', t)[1]].lstrip("/")
        f = f if f.startswith("xl/") else "xl/" + f
        out.append("[sheet: " + html.unescape(re.search(r'name="([^"]*)"', t)[1]) + "]")
        for row in re.findall(r"<row[^>]*>(.*?)</row>", X(f), re.S)[:400]:
            cells = []
            for at, body in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", row, re.S):
                v = re.search(r"<v>(.*?)</v>", body, re.S)
                ref = re.search(r'r="([A-Z]+\d+)"', at)
                k = re.search(r't="(\w+)"', at)
                val = (
                    S[int(v[1])]
                    if v and k and k[1] == "s"
                    else tx(body) if k and k[1] == "inlineStr" else html.unescape(v[1]) if v else ""
                )
                fo = re.search(r"<f[^>]*>(.*?)</f>", body, re.S)
                if val or fo:
                    cells.append(f"{ref[1] if ref else ''}: {val}" + (f" (={html.unescape(fo[1])})" if fo else ""))
            if cells:
                out.append(" | ".join(cells))
    return "\n".join(out)


def pptx_text(p):
    z = zipfile.ZipFile(p)
    N = sorted(
        (n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
        key=lambda n: int(re.search(r"\d+", n)[0]),
    )
    return "\n".join(
        f"[slide {i}]\n"
        + "\n".join(
            html.unescape("".join(re.findall(r"<a:t>(.*?)</a:t>", g, re.S)))
            for g in re.findall(r"<a:p>.*?</a:p>", z.read(n).decode("utf-8", "replace"), re.S)
        )
        for i, n in enumerate(N, 1)
    )


def calculate(a):
    """Exact arithmetic. Only numbers, operators and the listed functions are allowed, nothing else can run."""
    import ast, math, operator as o, datetime
    from fractions import Fraction

    s = str(a.get("sum", "")).replace("×", "*").replace("÷", "/").replace("^", "**").replace("₹", "")
    s = (
        re.sub(r"(?<=\d),(?=\d)", "", s)
        if "(" not in s or not re.search(r"\b(min|max|round|date|days|log|comb|perm)\(", s)
        else s
    )
    s = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*of\s*", r"\1/100*", s, flags=re.I)
    s = re.sub(r"(\d+(?:\.\d+)?)%(?!\s*[\d(])", r"(\1/100)", s)
    ops = {
        ast.Add: o.add,
        ast.Sub: o.sub,
        ast.Mult: o.mul,
        ast.Div: o.truediv,
        ast.FloorDiv: o.floordiv,
        ast.Mod: o.mod,
        ast.Pow: o.pow,
        ast.USub: o.neg,
        ast.UAdd: o.pos,
    }
    day = lambda y, m, d: datetime.date(int(y), int(m), int(d))
    fn = {
        "sqrt": math.sqrt,
        "round": lambda x, n=0: round(float(x), int(n)),
        "min": min,
        "max": max,
        "abs": abs,
        "log": lambda x, b=math.e: math.log(x, b),
        "log10": math.log10,
        "exp": math.exp,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "comb": lambda n, k: math.comb(int(n), int(k)),
        "perm": lambda n, k: math.perm(int(n), int(k)),
        "factorial": lambda n: math.factorial(int(n)) if n < 500 else 1 / 0,
        "date": day,
        "days": lambda p, q: abs((q - p).days),
    }

    def go(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return Fraction(str(n.value))
        if isinstance(n, ast.Name) and n.id in ("pi", "e"):
            return getattr(math, n.id)
        if isinstance(n, ast.UnaryOp):
            return ops[type(n.op)](go(n.operand))
        if isinstance(n, ast.BinOp):
            x, y = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and (abs(y) > 1000 or abs(x) > 1e9):
                raise ValueError("That power is too big.")
            if isinstance(n.op, ast.Pow) and isinstance(x, Fraction) and isinstance(y, Fraction) and y.denominator > 1:
                x, y = float(x), float(y)
            return ops[type(n.op)](x, y)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in fn and not n.keywords:
            return fn[n.func.id](*map(go, n.args))
        raise ValueError("Only sums are allowed here, for example 100000*(1+8/100)**3")

    v = go(ast.parse(s.strip(), mode="eval").body)
    if isinstance(v, datetime.date):
        return v.strftime("%A %d %B %Y")
    if isinstance(v, Fraction):
        return f"{s} = " + (
            str(v.numerator)
            if v.denominator == 1
            else f"{float(v):.10g}" + (f" (exactly {v.numerator}/{v.denominator})" if v.denominator < 10000 else "")
        )
    return f"{s} = {v:.10g}"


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


def make_sheet(a):
    """Rows, one per line with | between cells, to a real .xlsx. Cells that start with = are formulas."""
    R = [
        [c.strip() for c in l.strip().strip("|").split("|")]
        for l in str(a.get("rows", "")).split("\n")
        if l.strip() and not re.fullmatch(r"[|\s:-]+", l.strip())
    ]
    if not R:
        raise ValueError("No rows given.")
    esc = lambda t: html.escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t), quote=False)

    def col(i):
        return (col(i // 26 - 1) if i > 25 else "") + chr(65 + i % 26)

    def cell(r, c, v):
        k = f'r="{col(c)}{r}"' + (' s="1"' if r == 1 else "")
        n = re.sub(r"[₹,\s]", "", v)
        if v.startswith("="):
            return f"<c {k}><f>{esc(v[1:])}</f></c>"
        if re.fullmatch(r"-?(0|[1-9]\d{0,14})(\.\d+)?", n):
            return f"<c {k}><v>{n}</v></c>"
        return f'<c {k} t="inlineStr"><is><t xml:space="preserve">{esc(v)}</t></is></c>'

    P = "http://schemas.openxmlformats.org/"
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    M = f'xmlns="{P}spreadsheetml/2006/main"'
    T = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    w = max(map(len, R))
    wide = [min(60, max(9, *(len(r[i]) + 2 for r in R if i < len(r)))) for i in range(w)]
    f = {
        "[Content_Types].xml": f'{X}<Types xmlns="{P}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="{T}sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="{T}worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="{T}styles+xml"/></Types>',
        "_rels/.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'{X}<workbook {M} xmlns:r="{P}officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>',
        "xl/_rels/workbook.xml.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{P}officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": f'{X}<styleSheet {M}><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf xfId="0"/><xf xfId="0" fontId="1" applyFont="1"/></cellXfs></styleSheet>',
        "xl/worksheets/sheet1.xml": f'{X}<worksheet {M}><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>'
        + "".join(f'<col min="{i}" max="{i}" width="{x}" customWidth="1"/>' for i, x in enumerate(wide, 1))
        + "</cols><sheetData>"
        + "".join(
            f'<row r="{r}">' + "".join(cell(r, c, v) for c, v in enumerate(row) if v) + "</row>"
            for r, row in enumerate(R, 1)
        )
        + "</sheetData></worksheet>",
    }
    p = named(a, ".xlsx", "Sheet")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in f.items():
            z.writestr(k, v)
    return f"Made {p} with {len(R)} rows. Excel works out the formulas when it opens."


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
    p = place(a.get("path"), True)
    c = str(a.get("content", ""))
    there = os.path.exists(p)
    if there or os.path.dirname(p).lower() != os.path.realpath(OUT).lower():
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


def make_word(a):
    """Markdown to a real .docx, with nothing to install."""
    esc = lambda t: html.escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t), quote=False)

    def runs(t):
        o = ""
        for part in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*\*|`[^`]+`)", t):
            if not part:
                continue
            k, s = (
                ("<w:b/><w:bCs/>", part[2:-2])
                if part.startswith("**") and len(part) > 4
                else (
                    ("<w:i/>", part[1:-1])
                    if part.startswith("*") and len(part) > 2
                    else (
                        ('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>', part[1:-1])
                        if part.startswith("`") and len(part) > 2
                        else ("", part)
                    )
                )
            )
            o += f'<w:r>{"<w:rPr>" + k + "</w:rPr>" if k else ""}<w:t xml:space="preserve">{esc(s)}</w:t></w:r>'
        return o

    para = (
        lambda t, st="", num="": f'<w:p><w:pPr>{f"<w:pStyle w:val={chr(34)}{st}{chr(34)}/>" if st else ""}{num}</w:pPr>{runs(t)}</w:p>'
    )
    body, L, i, nl = [], str(a.get("markdown", "")).replace("\r", "").split("\n"), 0, 1
    while i < len(L):
        s = L[i].strip()
        m = re.match(r"(#{1,4})\s+(.*)", s)
        b = re.match(r"[-*•]\s+(.*)", s)
        n = re.match(r"\d+[.)]\s+(.*)", s)
        if (
            s.startswith("|")
            and i + 1 < len(L)
            and re.fullmatch(r"\|?[\s:|-]+\|?", L[i + 1].strip())
            and "-" in L[i + 1]
        ):
            rows = [s]
            i += 2
            while i < len(L) and L[i].strip().startswith("|"):
                rows.append(L[i].strip())
                i += 1
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            w = max(map(len, rows))
            bd = "".join(
                f'<w:{e} w:val="single" w:sz="4" w:color="999999"/>'
                for e in ("top", "left", "bottom", "right", "insideH", "insideV")
            )
            body.append(
                f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{bd}</w:tblBorders></w:tblPr><w:tblGrid>{"<w:gridCol w:w=%s/>" % (chr(34) + str(9026 // w) + chr(34)) * w}</w:tblGrid>'
                + "".join(
                    "<w:tr>"
                    + "".join(
                        f"<w:tc><w:tcPr><w:tcW w:w=\"{9026 // w}\" w:type=\"dxa\"/></w:tcPr>{para(('**' + c.strip('*') + '**') if k == 0 and c else c)}</w:tc>"
                        for c in r + [""] * (w - len(r))
                    )
                    + "</w:tr>"
                    for k, r in enumerate(rows)
                )
                + "</w:tbl><w:p/>"
            )
            continue
        if m:
            body.append(para(m[2], f"Heading{min(len(m[1]), 3)}"))
        elif b:
            body.append(para(b[1], "", '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'))
        elif n:
            if not (i and re.match(r"\d+[.)]\s", L[i - 1].strip())):
                nl += 1
            body.append(para(n[1], "", f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{nl}"/></w:numPr>'))
        elif s and not re.fullmatch(r"-{3,}|```\w*", s):
            body.append(para(s))
        i += 1
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    P = "http://schemas.openxmlformats.org/"
    T = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    head = (
        lambda k, z: f'<w:style w:type="paragraph" w:styleId="Heading{k}"><w:name w:val="heading {k}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="100"/><w:outlineLvl w:val="{k - 1}"/></w:pPr><w:rPr><w:b/><w:bCs/><w:sz w:val="{z}"/><w:szCs w:val="{z}"/></w:rPr></w:style>'
    )
    lvl = (
        lambda i, f, t: f'<w:abstractNum w:abstractNumId="{i}"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{f}"/><w:lvlText w:val="{t}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
    )
    f = {
        "[Content_Types].xml": f'{X}<Types xmlns="{P}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{T}document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{T}styles+xml"/><Override PartName="/word/numbering.xml" ContentType="{T}numbering+xml"/></Types>',
        "_rels/.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{P}officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>',
        "word/styles.xml": f'{X}<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Nirmala UI"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>{head(1, 34)}{head(2, 28)}{head(3, 24)}</w:styles>',
        "word/numbering.xml": f'{X}<w:numbering {W}>{lvl(0, "bullet", "•")}{lvl(1, "decimal", "%1.")}<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
        + "".join(
            f'<w:num w:numId="{k}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
            for k in range(2, nl + 1)
        )
        + "</w:numbering>",
        "word/document.xml": f'{X}<w:document {W}><w:body>{"".join(body)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>',
    }
    p = named(a, ".docx", "Document")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in f.items():
            z.writestr(k, v)
    return f"Made {p}"


def named(a, ext, default):
    os.makedirs(OUT, exist_ok=True)
    n = (
        re.sub(r"[^\w .()-]", "", os.path.splitext(os.path.basename(str(a.get("name") or default)))[0]).strip(" .")[:80]
        or default
    )
    return free(os.path.join(OUT, n + ext))


def voice(text, wav):
    t = wav + ".txt"
    open(t, "w", encoding="utf-8").write(text)
    q = lambda s: s.replace("'", "''")
    c = f"Add-Type -AssemblyName System.Speech; $t=[IO.File]::ReadAllText('{q(t)}'); $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $l=if($t -match '[\u0900-\u097f]'){{'hi*'}}else{{'en-IN'}}; $v=$s.GetInstalledVoices()|?{{$_.VoiceInfo.Culture.Name -like $l}}|select -First 1; if(-not $v -and $l -eq 'hi*'){{exit 3}}; if($v){{$s.SelectVoice($v.VoiceInfo.Name)}}; $s.SetOutputToWaveFile('{q(wav)}'); $s.Speak($t); $s.Dispose()"
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command", c], capture_output=True, text=True, creationflags=0x08000000
    )
    os.remove(t)
    if r.returncode == 3:
        raise ValueError(
            "No Hindi voice is installed in Windows. The user can add one in Settings, Time & language, Speech."
        )
    if r.returncode or not os.path.exists(wav):
        raise RuntimeError("Windows could not make the audio: " + r.stderr[-200:])


def ff(*x):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *x],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=900,
        creationflags=0x08000000 if os.name == "nt" else 0,
    )
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])


def make_audio(a):
    p = named(a, ".mp3", "Audio")
    w = p + ".wav"
    try:
        voice(str(a.get("text", ""))[:20000], w)
        ff("-i", w, "-b:a", "160k", p)
    finally:
        os.path.exists(w) and os.remove(w)
    return f"Made {p}"


def make_video(a):
    """Narrated slides: one slide per line, 'title | words to speak | optional picture path'."""
    import tempfile

    S = [[c.strip() for c in l.split("|")] + ["", ""] for l in str(a.get("slides", "")).split("\n") if l.strip()][:40]
    p = named(a, ".mp4", "Video")
    if not S:
        raise ValueError("No slides given.")
    font = next(
        (
            f
            for f in (
                r"C:\Windows\Fonts\Nirmala.ttc",
                r"C:\Windows\Fonts\segoeui.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            )
            if os.path.exists(f)
        ),
        None,
    )
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(font, os.path.join(d, "f.ttf"))
        here = os.getcwd()
        parts = []
        for i, s in enumerate(S):
            words = s[0].split()
            lines, cur = [], ""
            for x in words:
                if len(cur) + len(x) > 34:
                    lines.append(cur)
                    cur = ""
                cur = (cur + " " + x).strip()
            open(os.path.join(d, f"{i}.txt"), "w", encoding="utf-8").write("\n".join(lines + [cur]))
            w = os.path.join(d, f"{i}.wav")
            if s[1]:
                voice(s[1], w)
            else:
                ff("-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", "4", w)
            pic = place(s[2]) if s[2] else None
            o = os.path.join(d, f"{i}.mp4")
            draw = (
                f"drawtext=fontfile=f.ttf:textfile={i}.txt:fontcolor=white:fontsize=64:line_spacing=18:x=(w-text_w)/2:y="
                + ("h-text_h-80:box=1:boxcolor=black@0.55:boxborderw=24" if pic else "(h-text_h)/2")
            )
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                *(["-loop", "1", "-i", pic] if pic else ["-f", "lavfi", "-i", "color=0x16324f:s=1920x1080:r=25"]),
                "-i",
                w,
                "-vf",
                "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080," + draw,
                "-r",
                "25",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-ar",
                "44100",
                "-af",
                "apad=pad_dur=0.6",
                "-shortest",
                o,
            ]
            if not s[1]:
                cmd[cmd.index("-af") : cmd.index("-af") + 2] = []
            r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
            if r.returncode:
                raise RuntimeError(r.stderr[-300:])
            parts.append(f"file '{i}.mp4'")
        open(os.path.join(d, "l.txt"), "w").write("\n".join(parts))
        ff("-f", "concat", "-safe", "0", "-i", os.path.join(d, "l.txt"), "-c", "copy", p)
    return f"Made {p}"


st = lambda d: {"type": "string", "description": d}
TOOLS = {
    "list_folder": (
        list_folder,
        "List a folder on the user's PC.",
        {"path": st("Full folder path, for example C:\\Users\\name\\Documents")},
    ),
    "open_file": (
        open_file,
        "Read a file on the user's PC: text, code, Word, PDF, Excel or PowerPoint.",
        {"path": st("Full file path")},
    ),
    "edit_file": (
        edit_file,
        "Change part of a text or code file. Read it with open_file first. The user is asked to approve.",
        {
            "path": st("Full file path"),
            "old_text": st("Exact text to replace, found once in the file"),
            "new_text": st("New text"),
        },
    ),
    "write_file": (
        write_file,
        "Create a text, code or web page file. A plain name goes in the 'AI files' folder. For the desktop write Desktop\\\\name.txt; Documents, Downloads and Pictures work the same way.",
        {"path": st("File name or full path"), "content": st("Full content")},
    ),
    "run_command": (
        run_command,
        "Use this for anything about the PC itself: running programs, memory, disk space, settings, opening apps. Runs one PowerShell command on the user's PC, for example to open apps, convert files with ffmpeg or run a script. The user is asked to approve each one.",
        {"command": st("PowerShell command"), "folder": st("Folder to run in; empty for the 'AI files' folder")},
    ),
    "make_word": (
        make_word,
        "Make a Word document (.docx) from Markdown.",
        {"name": st("File name"), "markdown": st("Content in Markdown: # headings, lists, **bold**, tables")},
    ),
    "make_sheet": (
        make_sheet,
        "Make an Excel file (.xlsx).",
        {
            "name": st("File name"),
            "rows": st(
                "One row per line, cells separated by |, headings first. Formulas start with =, for example =SUM(B2:B9)"
            ),
        },
    ),
    "find_files": (
        find_files,
        "Find files on the user's PC by part of their name, newest first. Use it when you do not know where a file is.",
        {
            "words": st("Words from the file name, or an ending like .pdf"),
            "folder": st("Folder to look in; empty for the user's whole home folder"),
        },
    ),
    "find_duplicates": (
        find_duplicates,
        "Find identical files in a folder or a whole drive by comparing their content. Read only. Can take up to 9 minutes for a large drive.",
        {
            "folder": st("Folder or drive, for example Downloads or F:\\"),
            "min_mb": st("Smallest file size in MB to look at, normally 1"),
        },
    ),
    "disk_space": (
        disk_space,
        "Show free space and what takes the most room in a folder or drive, biggest first. Read only.",
        {"folder": st("Folder or drive, for example C:\\")},
    ),
    "calculate": (
        calculate,
        "Exact arithmetic. Use it for every sum, percentage, compound interest or number of days.",
        {"sum": st("For example 100000*(1+8/100)**3 or 17% of 2450 or days(date(2026,12,26),date(2027,2,16))")},
    ),
    "remind_me": (
        remind_me,
        "Show a reminder on the user's screen after some minutes.",
        {"minutes": st("Minutes from now, up to 1440"), "text": st("What to remind about")},
    ),
    "make_audio": (
        make_audio,
        "Turn text into a spoken MP3 with a Windows voice.",
        {"name": st("File name"), "text": st("Words to speak")},
    ),
    "make_video": (
        make_video,
        "Make a narrated slide video (MP4).",
        {
            "name": st("File name"),
            "slides": st("One slide per line: title on screen | words to speak | picture path or empty"),
        },
    ),
}
