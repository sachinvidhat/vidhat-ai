"""Runs a program without a window and ends everything it started."""

import os
import subprocess
import tempfile

import websearch
from job_runner.settings import EXTRA, HERE


class Pen:
    """Everything a job starts, also in the background, belongs to one Windows job object. Closing it ends what was left running."""

    def __init__(s):
        s.h = None
        if os.name == "nt":
            import ctypes

            s.k = ctypes.WinDLL("kernel32", use_last_error=True)
            s.k.CreateJobObjectW.restype = ctypes.c_void_p
            s.k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            s.k.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint]
            s.k.CloseHandle.argtypes = [ctypes.c_void_p]
            s.h = s.k.CreateJobObjectW(None, None)

    def add(s, p):
        if s.h:
            s.k.AssignProcessToJobObject(s.h, int(p._handle))

    def close(s):
        if s.h:
            s.k.TerminateJobObject(s.h, 0)
            s.k.CloseHandle(s.h)
            s.h = None


def sh(args, folder, stdin=None, wait=600, pen=None):
    env = {
        **os.environ,
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
        "PYTHONPATH": os.pathsep.join((EXTRA, HERE + os.sep + "job packages")),
        "MPLBACKEND": "Agg",
    }
    if websearch.off() or websearch.tor():
        env.update(
            dict.fromkeys(
                ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"),
                "http://127.0.0.1:9",
            ),
            PYTHONPATH=os.path.join(HERE, "program", "blocked internet") + os.pathsep + env["PYTHONPATH"],
        )
    with tempfile.TemporaryFile() as fo, tempfile.TemporaryFile() as fe:  # files, not pipes: a program left in the background would hold a pipe open and block the job
        p = subprocess.Popen(
            args,
            cwd=folder,
            env=env,
            stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
            stdout=fo,
            stderr=fe,
            creationflags=0x08008000 if os.name == "nt" else 0,
        )  # no window; Windows runs hidden programs of low priority on the slow cores only, ten times slower
        if pen:
            pen.add(p)
        try:
            p.communicate(stdin.encode() if stdin is not None else None, timeout=wait)
        except subprocess.TimeoutExpired:
            p.kill()
            return None, "", f"Stopped after {wait // 60} minutes. Work on less at once or use a faster way."
        text = lambda f: (f.seek(0), f.read().decode("utf-8", "replace").replace("\r\n", "\n"))[1]
        return p.returncode, text(fo), text(fe)
