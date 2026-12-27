"""Speech to text."""

import http.client
import json
import os
import re
import secrets
import socket
import subprocess
import threading
import time

import config
from server.paths import ENGINE, HERE, KEY
from server.speech import Mouth


class Ears:
    lock, proc, port, used = threading.Lock(), None, 0, 0
    exe, model = os.path.join(HERE, "whisper", "whisper-server.exe"), os.path.join(HERE, "models", "whisper-turbo.bin")
    asr = sorted(
        f
        for f in (os.listdir(os.path.join(HERE, "models")) if os.path.isdir(os.path.join(HERE, "models")) else [])
        if "ASR" in f and f.endswith(".gguf")
    )

    @classmethod
    def ready(c):
        return len(c.asr) >= 2 and os.path.exists(ENGINE) or os.path.exists(c.exe) and os.path.exists(c.model)

    @classmethod
    def stop(c):
        if c.proc and c.proc.poll() is None:
            c.proc.kill()
            c.proc.wait()
        c.proc = None

    @classmethod
    def warm(c):
        """Load the speech model at the start with a silent second, so the first real sentence is quick."""
        import io, wave

        b = io.BytesIO()
        w = wave.open(b, "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(32000))
        w.close()
        try:
            c.text(b.getvalue(), "") if c.ready() else None
        except Exception:
            pass

    @classmethod
    def idle(c):
        while True:
            time.sleep(30)
            with c.lock:
                if c.proc and time.time() - c.used > 14400:
                    c.stop()
                if Mouth.proc and time.time() - Mouth.used > 1800:
                    Mouth.stop()

    @classmethod
    def text(c, audio, lang):
        wav = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", "pipe:0", "-ar", "16000", "-ac", "1", "-f", "wav", "pipe:1"],
            input=audio,
            capture_output=True,
            timeout=120,
        ).stdout
        if len(wav) < 5000:
            return ""
        with c.lock:
            if not c.proc or c.proc.poll() is not None:
                with socket.socket() as f:
                    f.bind(("127.0.0.1", 0))
                    c.port = f.getsockname()[1]
                if (
                    len(c.asr) >= 2
                ):  # Qwen3-ASR in the same llama.cpp engine, on the processor so the graphics card stays free
                    m, pj = (
                        os.path.join(HERE, "models", next(f for f in c.asr if ("mmproj" in f) == k))
                        for k in (False, True)
                    )
                    args = [
                        ENGINE,
                        "-m",
                        m,
                        "--mmproj",
                        pj,
                        "--device",
                        "none",
                        "--no-mmproj-offload",
                        "-t",
                        "6",
                        "-c",
                        "4096",
                        "--parallel",
                        "1",
                        "--no-webui",
                        "--jinja",
                        "--log-verbosity",
                        "1",
                        "--offline",
                        "--api-key",
                        KEY,
                    ]
                    cwd = HERE
                else:
                    args = [c.exe, "-m", c.model, "-l", "auto", "-t", "4", "-nt"]
                    cwd = os.path.dirname(c.exe)
                c.proc = subprocess.Popen(
                    args + ["--host", "127.0.0.1", "--port", str(c.port)],
                    cwd=cwd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=0x8000 if os.name == "nt" else 0,
                )  # a little above normal: it works for about a second at a time
                end = time.time() + 240
                while time.time() < end and c.proc.poll() is None:
                    try:
                        h = http.client.HTTPConnection("127.0.0.1", c.port, timeout=2)
                        h.request("GET", "/health")
                        if h.getresponse().status != 503:
                            break
                    except OSError:
                        pass
                    time.sleep(0.2)
            c.used = time.time()
            mark = secrets.token_hex(12)
            part = lambda n, v: f'--{mark}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
            body = (
                part("response_format", "json")
                + part("prompt", "Names that may come up: " + (config.get("voice_names") or "none"))
                + (part("language", lang[:2] or "auto") if lang or len(c.asr) < 2 else b"")
                + part("temperature", "0")
                + f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
                + wav
                + f"\r\n--{mark}--\r\n".encode()
            )
            h = http.client.HTTPConnection("127.0.0.1", c.port, timeout=180)
            h.request(
                "POST",
                "/v1/audio/transcriptions" if len(c.asr) >= 2 else "/inference",
                body,
                {"Content-Type": "multipart/form-data; boundary=" + mark, "Authorization": "Bearer " + KEY},
            )
            d = json.load(h.getresponse())
            h.close()
            if "text" not in d:
                raise RuntimeError(str(d)[:150])
            t = " ".join(
                re.sub(r"^\s*(?:language\s+[^<\n]{0,40})?<asr_text>|</?asr_text>", "", d["text"], flags=re.I).split()
            )
            return "" if t.strip("[]() .").lower() in ("blank_audio", "music", "you", "") else t
