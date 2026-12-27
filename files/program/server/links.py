"""Links to result files in the chat."""

import os
import re
import urllib.parse

import job_runner


def inside(f):
    return os.path.abspath(f).lower().startswith(os.path.abspath(job_runner.JOBS).lower() + os.sep)


def web(f):
    return "/jobs/" + urllib.parse.quote(os.path.relpath(f, job_runner.JOBS).replace("\\", "/"))


def download(f):
    return f"[Download {os.path.basename(f)}]({web(f)}?download=1)"


def made(results):
    """Download links for the files that tools have just made."""
    F = [m.strip() for t in results for m in re.findall(r"(?:Made|Saved) (.+?\.\w{1,5})(?= with |\s*$)", t, re.M)]
    return "\n\n".join(download(f) for f in dict.fromkeys(F) if inside(f) and os.path.isfile(f))
