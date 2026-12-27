"""Turns written text (Markdown) or an HTML page into a clean PDF, picture or Word file in seconds, without a model.
Uses the Edge or Chrome that is already on the PC, so every language prints correctly."""

import html, os, re, shutil, subprocess, tempfile, time

STYLE = """@page{size:A4;margin:0}*{box-sizing:border-box}html{-webkit-print-color-adjust:exact}body{margin:0;font:10.5pt/1.45 'Segoe UI','Nirmala UI',Arial,sans-serif;color:#1c2430}
main{padding:14mm 15mm}h1{font-size:21pt;line-height:1.15;margin:0 0 3mm;color:#1e3a5f;border-bottom:2.5px solid #d08a1e;padding-bottom:2.5mm}h2{font-size:13pt;margin:5mm 0 1.5mm;color:#1e3a5f}h3,h4{font-size:11pt;margin:3.5mm 0 1mm;color:#1e3a5f}
p{margin:0 0 2mm}ul,ol{margin:0 0 2.5mm;padding-left:6mm}li{margin:0 0 .8mm}table{border-collapse:collapse;width:100%;margin:2mm 0 3.5mm;font-size:9.5pt}th{background:#1e3a5f;color:#fff;text-align:left}th,td{padding:1.5mm 2.2mm;border:1px solid #cfd6df;vertical-align:top}tr:nth-child(even) td{background:#f5f7fa}
tr,li,blockquote{break-inside:avoid}h1,h2,h3{break-after:avoid}blockquote{margin:0 0 3mm;padding:1.5mm 4mm;border-left:3px solid #d08a1e;background:#fdf7ec}code{font-family:Consolas,monospace;font-size:.92em}pre{background:#f5f7fa;padding:3mm;white-space:pre-wrap}hr{border:0;border-top:1px solid #cfd6df;margin:4mm 0}a{color:#1e5a9c;text-decoration:none}"""
FIT = """<script>addEventListener('load',()=>{const m=document.querySelector('main'),full=document.createElement('div');full.style.height='296mm';document.body.append(full);const H=full.offsetHeight;full.remove();let z=1;m.style.width='210mm';while(m.getBoundingClientRect().height>H&&z>.55){z-=.02;m.style.zoom=z;m.style.width=(210/z)+'mm'}document.title=z.toFixed(2)})</script>"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<i>\1</i>", t)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)


def to_html(text):
    L, out, i, lists = text.replace("\r", "").split("\n"), [], 0, []

    def close(depth=0):
        while len(lists) > depth:
            out.append(f"</{lists.pop()[0]}>")

    while i < len(L):
        raw = L[i]
        s = raw.strip()
        m = re.match(r"(#{1,4})\s+(.*)", s)
        b = re.match(r"([-*•+]|\d+[.)])\s+(.*)", s)
        if s.startswith("```"):
            close()
            i += 1
            code = []
            while i < len(L) and not L[i].strip().startswith("```"):
                code.append(L[i])
                i += 1
            out.append("<pre>" + html.escape("\n".join(code)) + "</pre>")
        elif s.startswith("|") and i + 1 < len(L) and re.fullmatch(r"\|?[\s:|-]+\|?", L[i + 1].strip()):
            close()
            row = (
                lambda r, t: "<tr>"
                + "".join(f"<{t}>{inline(c.strip())}</{t}>" for c in r.strip().strip("|").split("|"))
                + "</tr>"
            )
            out.append("<table>" + row(s, "th"))
            i += 2
            while i < len(L) and L[i].strip().startswith("|"):
                out.append(row(L[i], "td"))
                i += 1
            out.append("</table>")
            continue
        elif m:
            close()
            k = len(m[1])
            out.append(f"<h{k}>{inline(m[2])}</h{k}>")
        elif b:
            deep = len(raw) - len(raw.lstrip())
            kind = "ol" if b[1][0].isdigit() else "ul"
            while lists and (deep < lists[-1][1] or deep == lists[-1][1] and kind != lists[-1][0]):
                out.append(f"</{lists.pop()[0]}>")
            if not lists or deep > lists[-1][1]:
                lists.append((kind, deep))
                out.append(f"<{kind}>")
            out.append(
                (f'<li value="{re.match(r"[0-9]+", b[1])[0]}">' if kind == "ol" else "<li>") + inline(b[2]) + "</li>"
            )
        elif re.fullmatch(r"-{3,}|\*{3,}", s):
            close()
            out.append("<hr>")
        elif s.startswith(">"):
            close()
            out.append(f"<blockquote>{inline(s.lstrip('> '))}</blockquote>")
        elif s:
            close()
            out.append(f"<p>{inline(s)}</p>")
        i += 1
    close()
    return "\n".join(out)


def browser():
    P = [
        os.path.join(os.environ.get(v, ""), *p.split("/"))
        for p in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe")
        for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")
    ]
    b = (
        next((p for p in P if os.path.isabs(p) and os.path.exists(p)), None)
        or shutil.which("google-chrome")
        or shutil.which("chromium")
        or shutil.which("microsoft-edge")
    )
    if not b:
        raise RuntimeError("No Edge or Chrome was found to make the page with.")
    return b


def render(page, target, width=794, height=1123, scale=2):
    """page: a full HTML text or the path of an .html file. target: .pdf, or .png for a picture of the given size."""
    tmp = tempfile.mkdtemp(prefix="page")
    f = page
    target = os.path.abspath(target)  # a short name would land in the browser's own folder
    try:
        if "<" in page:
            f = os.path.join(tmp, "page.html")
            open(f, "w", encoding="utf-8").write(page)
        how = (
            [f"--print-to-pdf={target}", "--no-pdf-header-footer"]
            if target.lower().endswith(".pdf")
            else [
                f"--screenshot={target}",
                f"--window-size={width},{height}",
                f"--force-device-scale-factor={scale}",
                "--hide-scrollbars",
            ]
        )
        subprocess.run(
            [
                browser(),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--disable-extensions",
                "--user-data-dir=" + os.path.join(tmp, "profile"),
                "--virtual-time-budget=4000",
                *(["--no-sandbox"] if os.name != "nt" else []),
                *how,
                "file:///" + os.path.abspath(f).replace("\\", "/"),
            ],
            capture_output=True,
            timeout=90,
            creationflags=0x08000000 if os.name == "nt" else 0,
        )
        for _ in range(20):
            if os.path.exists(target) and os.path.getsize(target):
                return target
            time.sleep(0.25)
        raise RuntimeError("The browser made no file.")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def document(text, target, one_page=False):
    """Markdown text to a laid-out A4 PDF. one_page makes the letters smaller until it fits (never below about 6 pt)."""
    page = f"<!doctype html><html><head><meta charset='utf-8'><style>{STYLE}</style></head><body><main>{to_html(text)}</main>{FIT if one_page else ''}</body></html>"
    if not one_page:
        page = page.replace("@page{size:A4;margin:0}", "@page{size:A4;margin:14mm 0}").replace(
            "main{padding:14mm 15mm}", "main{padding:0 15mm}"
        )
    render(page, target)
    return page
