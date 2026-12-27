"""HTML to PDF with the browser of this PC."""

import os
import shutil
import signal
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


def run_until(command, target, longest=60):
    """Runs the hidden browser until the file is written, then ends it with everything it started. It often stays on by itself."""
    from job_runner.process import Pen  # here, because the jobs use this module too

    pen = Pen()
    p = subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        **({"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}),
    )
    try:
        pen.add(p)
        end, before = time.time() + longest, -1
        while time.time() < end:
            size = os.path.getsize(target) if os.path.exists(target) else 0
            if size and size == before:
                return
            if p.poll() is not None and not size:
                time.sleep(0.5)
                if not os.path.exists(target):
                    return
            before = size
            time.sleep(0.4)
    finally:
        pen.close()
        if p.poll() is None:
            if os.name != "nt":
                os.killpg(p.pid, signal.SIGKILL)
            p.kill()
        p.wait(10)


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
        if os.path.exists(target):
            os.remove(target)
        run_until(
            [
                browser(),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-component-update",
                "--disable-sync",
                "--disable-domain-reliability",
                "--no-pings",
                "--host-resolver-rules=MAP *.gvt1.com ~NOTFOUND, MAP *.google.com ~NOTFOUND, MAP *.microsoft.com ~NOTFOUND",
                "--user-data-dir=" + os.path.join(tmp, "profile"),
                "--virtual-time-budget=4000",
                *(["--no-sandbox"] if os.name != "nt" else []),
                *how,
                "file:///" + os.path.abspath(f).replace("\\", "/"),
            ],
            target,
        )
        if os.path.exists(target) and os.path.getsize(target):
            return target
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
