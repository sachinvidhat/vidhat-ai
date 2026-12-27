"""What every request needs: who may ask, sending answers."""

import http.client
import http.server
import json
import os
import threading
import time
import urllib.parse

import job_runner
from server.long_chats import size, toks
from server.paths import APP, HOSTS, KEY
from server.runner import RUN
from server.tape import Stopped, Tape
from server.texts import OWNER, PASS, SECRET, UNSURE
from server.thinking import LIVE


class PageBase(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(s, *a, **k):
        super().__init__(*a, directory=APP, **k)

    def log_message(s, *a):
        pass

    def end_headers(s):
        if s.command == "GET" and urllib.parse.urlsplit(s.path).path in ("/", "/index.html"):
            s.send_header(
                "Content-Security-Policy",
                "connect-src 'self' http://127.0.0.1:8091 blob: data:; img-src 'self' blob: data:; media-src 'self' blob: data: mediastream:; font-src 'self' data:; object-src 'none'",
            )  # the page itself can reach only this PC
        if s.command == "GET":
            s.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def fair(s):
        """Refuse other websites: only this PC's own page and apps may use the AI."""
        o = s.headers.get("Origin")
        ok = s.headers.get("Host") in HOSTS and (not o or o.split("//")[-1] in HOSTS)
        if not ok:
            s.js({"error": {"code": 403, "message": "Not allowed from here."}}, 403)
        return ok

    def js(s, o, code=200):
        b = json.dumps(o).encode()
        s.send_response(code)
        s.send_header("Content-Type", "application/json")
        s.send_header("Content-Length", str(len(b)))
        s.end_headers()
        s.wfile.write(b)

    def say(s, body, n, make):
        """Runs make(step) and sends its text as a normal answer, showing each step while it works."""
        if not body.get("stream"):
            t = make(lambda x: None)
            if t is None or t is PASS:
                return False
            s.js(
                {
                    "id": "local",
                    "object": "chat.completion",
                    "model": n,
                    "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": t}}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": len(t) // 4, "total_tokens": len(t) // 4},
                }
            )
            return True
        if not getattr(s, "begun", False):  # an earlier step may have opened the answer already
            s.send_response(200)
            s.send_header("Content-Type", "text/event-stream")
            s.send_header("Connection", "close")
            s.end_headers()
        s.close_connection = True
        s.begun = True
        gate = threading.Lock()
        done = threading.Event()
        tape = Tape(None if s.headers.get("X-Incognito") else s.headers.get("X-Conversation-Id"))
        live = [True]

        def send(b):
            """To the page if it still listens, and always onto the tape: the work goes on when the connection is lost."""
            if tape.stop:
                raise Stopped
            with gate:
                tape.add(b)
                if live[0]:
                    try:
                        s.wfile.write(b)
                        s.wfile.flush()
                    except OSError:
                        if not tape.key:
                            raise
                        live[0] = False

        def out(d, end=None, more={}):
            send(
                b"data: "
                + json.dumps(
                    {
                        "id": "local",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": n,
                        "choices": [{"index": 0, "delta": d, "finish_reason": end}],
                        **more,
                    }
                ).encode()
                + b"\n\n"
            )

        def beat():
            while not done.wait(5):
                try:
                    send(b": working\n\n")
                except (OSError, Stopped):
                    return

        threading.Thread(target=beat, daemon=True).start()
        out({"role": "assistant"})
        LIVE.out = out
        LIVE.total = total = {}
        before = set(os.listdir(job_runner.JOBS)) if os.path.isdir(job_runner.JOBS) else set()
        try:
            t = make(lambda x: out({"reasoning_content": x + "...\n"}))
        except Stopped:
            tape.end()
            Tape.all.pop(tape.key, None)
            return True
        except OSError:
            tape.end()
            raise
        except Exception as e:
            t = f"Something went wrong while checking this, so I am not giving an answer: {e}"
        finally:
            done.set()
            LIVE.out = LIVE.total = None
            secret = bool(s.headers.get("X-Incognito"))
            chat = (s.headers.get("X-Conversation-Id") or "").split("::")[0]
            for f in set(os.listdir(job_runner.JOBS)) - before if os.path.isdir(job_runner.JOBS) else ():
                if " attached " in f:  # files attached meanwhile belong to the chat they are sent in
                    continue
                try:  # remember whose results these are, so they go with the chat, also after Stop
                    with open(os.path.join(job_runner.JOBS, f, SECRET if secret else OWNER), "w") as h:
                        h.write("" if secret else chat)
                except OSError:
                    pass
        if t is PASS:  # nothing to look up: answer in the ordinary way, in the same stream
            Tape.all.pop(tape.key, None)
            return False
        s.answered = t or ""
        for i in range(0, len(t or ""), 60):
            out({"content": t[i : i + 60]})
        if total.get(
            "predicted_n"
        ):  # the page adds these three up as "chat memory used". The checking passes are not kept, so take them off again and leave the real size of the chat
            real = sum(map(size, body["messages"])) + toks(json.dumps(body.get("tools") or "")) + toks(t or "")
            real = int(
                real * 0.68
            )  # size() is careful and counts too many: this is what the engine measures for ordinary text
            total["cache_n"] = max(real, total["predicted_n"]) - total["prompt_n"] - total["predicted_n"]
        out(
            {},
            "stop",
            (
                {
                    "timings": {
                        **total,
                        "predicted_per_second": total["predicted_n"] / max(total["predicted_ms"], 1) * 1000,
                        "prompt_per_second": total["prompt_n"] / max(total["prompt_ms"], 1) * 1000,
                    }
                }
                if total.get("predicted_n")
                else {}
            ),
        )
        send(b"data: [DONE]\n\n")
        tape.end()
        return True

    def forward(s, method, path, body=None, note=""):
        c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=1800)
        c.request(method, path, body, {"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
        r = c.getresponse()
        if not getattr(s, "begun", False):
            s.send_response(r.status)
            s.send_header("Content-Type", r.headers.get("Content-Type", "application/json"))
            s.send_header("Connection", "close")
            s.end_headers()
        s.close_connection = True
        try:
            if note and "event-stream" in (
                r.headers.get("Content-Type") or ""
            ):  # say so under the answer when nothing was checked; not when it is about to use a tool
                size, tool = 0, False
                top = note == UNSURE
                for line in r:
                    if line.startswith(b"data: {"):
                        try:
                            ch = (json.loads(line[6:]).get("choices") or [{}])[0]
                        except ValueError:
                            ch = {}
                        size += len((ch.get("delta") or {}).get("content") or "")
                        tool = tool or bool((ch.get("delta") or {}).get("tool_calls"))
                        if top and size and not tool:
                            top = False
                            s.wfile.write(
                                b"data: "
                                + json.dumps(
                                    {
                                        "id": "note",
                                        "object": "chat.completion.chunk",
                                        "choices": [{"index": 0, "delta": {"content": note}, "finish_reason": None}],
                                    }
                                ).encode()
                                + b"\n\n"
                            )
                        if note != UNSURE and ch.get("finish_reason") == "stop" and size > 160 and not tool:
                            s.wfile.write(
                                b"data: "
                                + json.dumps(
                                    {
                                        "id": "note",
                                        "object": "chat.completion.chunk",
                                        "choices": [{"index": 0, "delta": {"content": note}, "finish_reason": None}],
                                    }
                                ).encode()
                                + b"\n\n"
                            )
                    s.wfile.write(line)
                    if line == b"\n":
                        s.wfile.flush()
            else:
                while chunk := r.read1(65536):
                    s.wfile.write(chunk)
                    s.wfile.flush()
        finally:
            c.close()

    def page(s):
        return s.headers.get("Sec-Fetch-Site") == "same-origin" and not s.headers.get("X-Full-List")
