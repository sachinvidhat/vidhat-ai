"""Runs the picture program and reports its progress."""

import os
import re
import subprocess
import time

from studio.files import HERE, SD


def run(args, step, what, wait=3600, stop=lambda: None):
    """Runs the picture program and reports its progress. Closing the page's answer stops it."""
    p = subprocess.Popen(
        [SD, *map(str, args)],
        cwd=os.path.dirname(SD),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
    )
    t0 = time.time()
    buf = b""
    tail = []
    shown = 0
    try:
        while True:
            b = p.stdout.read1(4096)
            if not b:
                break
            buf += b
            *lines, buf = re.split(rb"[\r\n]+", buf)
            for l in lines:
                l = l.decode("utf-8", "replace").strip()
                if l:
                    tail = (tail + [l])[-60:]
                m = re.search(r"\|\s*(\d+)/(\d+)\s*-\s*([\d.]+)\s*(s/it|it/s)", l)
                if m and int(m[2]) <= 60:
                    if time.time() - shown > 3 or m[1] == m[2]:
                        step(f"{what}: step {m[1]} of {m[2]}, {time.time() - t0:.0f} seconds so far")
                        shown = time.time()
                elif time.time() - shown > 12:
                    step(f"{what}: {time.time() - t0:.0f} seconds so far")
                    shown = time.time()
            if time.time() - t0 > wait:
                raise TimeoutError
        if p.wait():
            raise RuntimeError(
                "The picture program stopped: "
                + (
                    next((x for x in reversed(tail) if re.search("error|fail|memory", x, re.I)), "")
                    or (tail or ["no message"])[-1]
                )[:300]
            )
        return time.time() - t0
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
        note = os.path.join(HERE, "logs", "pictures.log")
        try:
            if p.returncode:  # kept only after a failure, without the wish and the file names
                text = re.sub(r"(?i)(prompt\W+).*", r"\1(not kept)", "\n".join(tail))
                open(note, "w", encoding="utf-8").write(re.sub(r"(?i)[a-z]:[\\/].*|.*\bjobs\b.*", "(file)", text))
            elif os.path.exists(note):
                os.remove(note)
        except OSError:
            pass
