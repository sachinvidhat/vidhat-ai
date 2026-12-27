"""HTML to PDF with the browser of this PC."""

import os
import shutil
import subprocess
import tempfile
import time

from documents.markdown import to_html
from documents.style import FIT, STYLE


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
