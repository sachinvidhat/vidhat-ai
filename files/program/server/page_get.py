"""What the page asks for: files, models, state."""

import http.client
import json
import os
import queue
import re
import threading
import time
import urllib.parse

import config
import job_runner
from server.activity import SEEN
from server.gpu import rendering
from server.hearing import Ears
from server.long_chats import most
from server.model_list import BACK, DEFAULT, MODELS, PAGE, choose
from server.page_base import PageBase
from server.paths import KEY
from server.runner import RUN
from server.tape import Tape
from server.texts import AUTO


class PageGet(PageBase):
    def models(s):
        def row(i, n, st):
            o = MODELS[n]
            return {
                "id": i,
                "object": "model",
                "created": 1,
                "owned_by": "local",
                "in_cache": False,
                "path": "",
                "source": "preset",
                "status": {"value": st},
                "about": o.get("about", ""),
                "context_length": most(n),
                "architecture": {
                    "input_modalities": ["text"] + (["image", "video"] if "mmproj" in o else []) + ["audio"],
                    "output_modalities": ["text"],
                },
            }

        if not s.page():
            return {"object": "list", "data": [row(n, n, RUN.state[n]) for n in MODELS]}
        return {
            "object": "list",
            "data": [{**row("Auto", PAGE.get("Smart", DEFAULT), "loaded"), "about": AUTO}]
            + [row(k, n, RUN.state[n]) for k, n in PAGE.items() if k != "Smart"],
        }

    def do_GET(s):
        if not s.fair():
            return
        u = urllib.parse.urlsplit(s.path)
        p, q = u.path, urllib.parse.parse_qs(u.query)
        if p in ("/health", "/v1/health"):
            return s.js(
                {
                    "status": "ok",
                    "model": RUN.name,
                    "engine": RUN.engine,
                    "load_seconds": RUN.secs,
                    "device": "cpu" if RUN.cpu else "gpu",
                    "render_has_gpu": rendering(),
                    "user_idle": round(time.time() - SEEN[0]),
                }
            )
        if p.startswith("/jobs/"):  # results of jobs, shown on the page
            f = os.path.realpath(os.path.join(job_runner.JOBS, urllib.parse.unquote(p[6:])))
            if not f.startswith(os.path.realpath(job_runner.JOBS) + os.sep) or not os.path.isfile(f):
                return s.js({"error": {"code": 404, "message": "Not found"}}, 404)
            all_ = os.path.getsize(f)
            k = re.fullmatch(r"bytes=(\d+)-(\d*)", s.headers.get("Range") or "")
            a_ = int(k[1]) if k else 0
            z_ = min(int(k[2]), all_ - 1) if k and k[2] else all_ - 1  # videos are read in pieces
            if k and a_ > z_:
                s.send_response(416)
                s.send_header("Content-Length", "0")
                s.end_headers()
                return
            s.send_response(206 if k else 200)
            s.send_header("Content-Type", s.guess_type(f))
            s.send_header("Accept-Ranges", "bytes")
            if q.get("download"):
                s.send_header(
                    "Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(os.path.basename(f))
                )
            s.send_header("Content-Length", str(z_ - a_ + 1))
            s.send_header("Content-Security-Policy", "sandbox allow-scripts")
            if k:
                s.send_header("Content-Range", f"bytes {a_}-{z_}/{all_}")
            s.end_headers()
            left = z_ - a_ + 1
            with open(f, "rb") as h:
                h.seek(a_)
                try:
                    while left > 0 and (b := h.read(min(left, 1 << 18))):
                        s.wfile.write(b)
                        left -= len(b)
                except OSError:
                    s.close_connection = True
            return
        if p == "/v1/stream":
            t = Tape.all.get(q.get("conv_id", [""])[0])
            at = int(q.get("from", ["0"])[0] or 0)
            if not t or at > len(t.buf):
                return s.js({"error": {"code": 404, "message": "No such stream"}}, 404)
            s.send_response(200)
            s.send_header("Content-Type", "text/event-stream")
            s.send_header("Connection", "close")
            s.end_headers()
            s.close_connection = True
            try:
                while True:
                    with t.cv:
                        if len(t.buf) <= at and not t.done:
                            t.cv.wait(10)
                        b, end = bytes(t.buf[at:]), t.done
                    if b:
                        s.wfile.write(b)
                        s.wfile.flush()
                        at += len(b)
                    elif end:
                        return
            except OSError:
                return
        if p == "/ask.js":  # settings.json decides whether the page asks before it uses a tool
            k = "LlamaUi.toolPermissionMode"
            b = b""
            if config.get("ask") == "never":
                b = f"try {{ if (['auto', null].includes(localStorage.getItem('{k}'))) localStorage.setItem('{k}', 'bypass') }} catch {{}}".encode()
            s.send_response(200)
            s.send_header("Content-Type", "text/javascript")
            s.send_header("Content-Length", str(len(b)))
            s.end_headers()
            return s.wfile.write(b)
        if p == "/busy":
            return s.js({"busy": bool(RUN.busy or RUN.waiting)})  # so an update can wait for the answer being written
        if p in ("/models", "/v1/models"):
            return s.js(s.models())
        if p in ("/tools", "/tools/tasks", "/slots"):
            return s.js([])
        if p == "/models/sse":
            f = queue.Queue()
            RUN.feeds.add(f)
            for k in [x for x in RUN.state if RUN.state[x] == "loaded" and x in BACK]:  # news it missed while away
                f.put({"model": BACK[k], "event": "status_change", "data": {"status": "loaded"}})
            f.put({"model": "Auto", "event": "status_change", "data": {"status": "loaded"}})
            s.send_response(200)
            s.send_header("Content-Type", "text/event-stream")
            s.send_header("Connection", "close")
            s.end_headers()
            s.close_connection = True
            try:
                while True:
                    try:
                        s.wfile.write(b"data: " + json.dumps(f.get(timeout=15)).encode() + b"\n\n")
                    except queue.Empty:
                        s.wfile.write(b": still here\n\n")
                    s.wfile.flush()
            except OSError:
                return
            finally:
                RUN.feeds.discard(f)
        if p == "/props":  # the page is told the largest size a chat may grow to; the switch to it is automatic
            n = q.get("model", [None])[0]
            o = {}
            n = PAGE.get("Smart", DEFAULT) if n == "Auto" else PAGE.get(n, n)
            if n and n == RUN.name and RUN.state[n] == "loaded":
                try:
                    c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=5)
                    c.request("GET", "/props", headers={"Authorization": "Bearer " + KEY})
                    o = json.load(c.getresponse())
                except Exception:
                    o = {}
            if not n:
                o = {"role": "router"}
            o.setdefault("default_generation_settings", {"params": {}, "n_ctx": most(n)})
            o["default_generation_settings"]["n_ctx"] = most(n) if n else 8192
            o.setdefault("total_slots", 1)
            o.setdefault("build_info", "local")
            o.setdefault("chat_template", "")
            o.setdefault("model_path", n or "")
            o["ui"] = True  # the engine runs without its own page; without this line the page hides the loaded model
            o["modalities"] = dict.fromkeys(("vision", "video"), not n or "mmproj" in MODELS.get(n, {})) | {
                "audio": Ears.ready()
            }
            return s.js(o)
        if (
            p in ("/", "/index.html") and s.headers.get("Sec-Fetch-Dest") == "document" and "Smart" in PAGE
        ):  # someone opened the page: get its model ready now

            def ready():
                try:
                    RUN.take(choose({}), True)
                    RUN.last = time.time()
                    RUN.release()
                except Exception as e:
                    print(e, flush=True)

            threading.Thread(target=ready, daemon=True).start()
        return super().do_GET()

    def do_DELETE(s):
        """Stop on the page."""
        if not s.fair():
            return
        t = Tape.all.pop(urllib.parse.parse_qs(urllib.parse.urlsplit(s.path).query).get("conv_id", [""])[0], None)
        if t and not t.done:
            t.stop = True
        s.js({"success": bool(t)})
