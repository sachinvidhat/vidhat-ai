"""Text to speech."""

import http.client
import importlib.util
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time

import config
from server.paths import HERE


class Mouth:
    """Speech on this PC. One small program that stays ready while Live is used."""

    lock, proc, port, key, used = threading.Lock(), None, 0, secrets.token_hex(12), 0

    @classmethod
    def ready(c):
        program = os.path.isdir(os.path.join(HERE, "engines", "voice")) or importlib.util.find_spec("supertonic")
        return bool(program) and os.path.isdir(os.path.join(HERE, "models", "voice", "onnx"))

    @classmethod
    def stop(c):
        if c.proc and c.proc.poll() is None:
            c.proc.kill()
        c.proc = None

    @classmethod
    def say(c, text, voice="", lang=""):
        if not c.ready():
            raise RuntimeError("The voice is not installed.")
        with c.lock:
            if not c.proc or c.proc.poll() is not None:
                with socket.socket() as f:
                    f.bind(("127.0.0.1", 0))
                    c.port = f.getsockname()[1]
                c.proc = subprocess.Popen(
                    [
                        config.get("job_python") or sys.executable,
                        "-X",
                        "utf8",
                        os.path.join(HERE, "program", "talker.py"),
                        str(c.port),
                        c.key,
                    ],
                    cwd=HERE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                    creationflags=(
                        0x8000 if os.name == "nt" else 0
                    ),  # a little above normal: speech must not wait for other programs
                )
                end = time.time() + 90
                while time.time() < end and c.proc.poll() is None:
                    try:
                        h = http.client.HTTPConnection("127.0.0.1", c.port, timeout=2)
                        h.request("GET", "/")
                        h.getresponse()
                        break
                    except OSError:
                        time.sleep(0.2)
        c.used = time.time()
        lang = lang or ("hi" if re.search(r"[\u0900-\u097F]", text) else "en")
        h = http.client.HTTPConnection("127.0.0.1", c.port, timeout=120)
        h.request(
            "POST",
            "/",
            json.dumps({"text": text[:1500], "lang": lang, "voice": voice or config.get("voice")}).encode(),
            {"X-Key": c.key},
        )
        a = h.getresponse()
        b = a.read()
        h.close()
        if a.status != 200:
            raise RuntimeError(b.decode("utf-8", "replace")[:200])
        return b
