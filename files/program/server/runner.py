"""Keeps one chat model running and swaps it when another is needed."""

import http.client
import json
import os
import socket
import subprocess
import threading
import time

from server.gpu import busy_pc, rendering
from server.model_list import BACK, BIG, DEFAULT, MODELS, PAGE
from server.paths import ENGINE, HERE, KEY


class Runner:
    def __init__(s):
        s.cv, s.name, s.proc, s.engine, s.cpu, s.used, s.port, s.secs, s.busy, s.state, s.feeds, s.big = (
            threading.Condition(),
            None,
            None,
            "",
            False,
            0,
            0,
            0,
            0,
            {n: "unloaded" for n in MODELS},
            set(),
            False,
        )

    def tell(s, n, st):
        s.state[n] = st
        if n in BACK:
            for q in list(s.feeds):
                q.put({"model": BACK[n], "event": "status_change", "data": {"status": st}})

    def alive(s):
        return s.proc is not None and s.proc.poll() is None

    def stop(s):
        if s.alive():
            s.proc.terminate()
            try:
                s.proc.wait(10)
            except subprocess.TimeoutExpired:
                s.proc.kill()
                s.proc.wait()
        if s.name:
            s.tell(s.name, "unloaded")
        s.name = s.proc = None

    def start(s, n, exe, env, tight=False):
        with socket.socket() as f:
            f.bind(("127.0.0.1", 0))
            s.port = f.getsockname()[1]  # a free private port, so an old engine is never mistaken for the new one
        args = [
            exe,
            "--host",
            "127.0.0.1",
            "--port",
            str(s.port),
            "--api-key",
            KEY,
            "--alias",
            "Auto" if n == PAGE.get("Smart") else BACK.get(n, n),
            "--no-webui",
            "--log-verbosity",
            "2",
        ] + (["--device", "none", "--no-mmproj-offload", "-t", "6" if s.person else "4"] if s.cpu else [])
        opts = dict(MODELS[n])
        big = json.loads(opts.pop("big-options", "{}"))
        if s.big:
            opts = {k: v for k, v in {**opts, **big}.items() if v is not None}
        if tight:  # other programs use the graphics card as well: take much less of it
            if "moe-cache-mib" in opts:
                opts["moe-cache-mib"] = str(int(opts["moe-cache-mib"]) // 2)
            else:
                opts = {**{k: v for k, v in opts.items() if k not in ("n-gpu-layers", "fit")}, "fit-target": "1500"}
        for k, v in opts.items():
            if k in ("load-on-startup", "about", "role", "name") or v == "false" or s.cpu and k == "n-gpu-layers":
                continue
            args += ["--" + k] if v == "true" else ["--" + k, v]
        with open(os.path.join(HERE, "logs", "engine.log"), "a") as log:
            s.proc = subprocess.Popen(
                args,
                cwd=HERE,
                stdout=subprocess.DEVNULL,
                stderr=log,
                env=env,
                creationflags=(0 if s.cpu else 0x8000) if os.name == "nt" else 0,
            )  # on the card: a little above normal, or a busy PC starves it while it loads. On the processor: normal
        t0 = time.time()
        end = t0 + 420
        while s.alive() and time.time() < end:
            try:
                c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=2)
                c.request("GET", "/health")
                if c.getresponse().status == 200:
                    s.secs = round(time.time() - t0, 1)
                    return True
            except OSError:
                pass
            time.sleep(0.3)
        if s.alive():
            s.proc.kill()
            s.proc.wait()
        return False

    waiting, last, person, off = 0, 0, False, False  # chat page requests waiting now, and when the last one finished

    def ctx(s, n):
        o = MODELS[n]
        return int(
            (json.loads(o.get("big-options", "{}")) if s.big and s.name == n else {}).get("ctx-size")
            or o.get("ctx-size", 8192)
        )

    def take(s, n, person=False, big=False, tidy=False):
        """Make sure model n is running, and hold it until release(). The chat page goes first; other programs may not swap its model out for 3 minutes."""
        with s.cv:

            def good():  # right model, and on the right device: the processor while a render has the card, the card otherwise
                if s.name != n or not s.alive() or big and not s.big:
                    return False
                held = rendering()
                return not (s.cpu and not held or held and not s.cpu and time.time() - s.used > 290)

            t0 = time.time()
            s.waiting += person and not tidy
            try:
                while (
                    s.busy
                    and not good()
                    or not person
                    and time.time() - t0 < 600
                    and (busy_pc() or s.waiting or not good() and time.time() - s.last < 180)
                ):
                    s.cv.wait(3)
            finally:
                s.waiting -= person and not tidy
            if not person and rendering() and not good():
                raise RuntimeError("GPU busy: a render holds the graphics card. Try again when it is done.")
            if person and not tidy:
                s.last = time.time()  # tidy: the everyday model goes back by itself, no person is waiting
            s.off = False
            if not good():
                s.stop()
                s.person = person
                s.big = big
                s.cpu = rendering()
                print(
                    "Loading",
                    n,
                    "on the processor, because a render has the graphics card" if s.cpu else "...",
                    flush=True,
                )
                s.tell(n, "loading")
                s.name = n
                open(os.path.join(HERE, "logs", "engine.log"), "w").close()
                s.engine = "llama.cpp"
                ok = s.start(n, ENGINE, None) if os.path.exists(ENGINE) else False
                if (
                    not ok
                    and "out of memory"
                    in open(os.path.join(HERE, "logs", "engine.log"), encoding="utf-8", errors="replace").read()[-6000:]
                ):
                    print("The graphics card is partly in use. Trying again with less.", flush=True)
                    time.sleep(3)
                    ok = s.start(n, ENGINE, None, True)
                if not ok:
                    s.stop()
                    s.tell(n, "failed")
                    raise RuntimeError(f"{n} could not start. See engine.log.")
                s.used = time.time()
                s.tell(n, "loaded")
                print("Ready:", n, f"({s.engine})", flush=True)
            s.busy += 1

    def keep_ready(s):
        """Loading takes a minute or more on a busy PC, so the everyday model goes back on the card whenever nothing else needs it."""
        while True:
            time.sleep(15)
            try:
                if (
                    s.name in BIG and not s.busy and (rendering() or time.time() - s.used > 1200)
                ):  # the big model takes much memory: not kept while a render runs or when nobody has chatted for 20 minutes
                    with s.cv:
                        if not s.busy:
                            s.stop()
                            s.off = True
                if (
                    s.big and not s.busy and time.time() - s.used > 1800
                ):  # a very long chat is over: back to the quick size
                    with s.cv:
                        if not s.busy:
                            s.stop()
                            s.big = False
                if (
                    not s.off
                    and not busy_pc()
                    and not s.busy
                    and not s.waiting
                    and time.time() - s.used > (600 if s.alive() and s.name != DEFAULT else 90)
                    and not rendering()
                    and (s.name != DEFAULT or not s.alive() or s.cpu)
                ):
                    s.take(DEFAULT, True, tidy=True)
                    s.release()
            except Exception as e:
                print(e, flush=True)
                time.sleep(120)

    def release(s):
        with s.cv:
            s.busy -= 1
            s.used = time.time()
            s.cv.notify_all()


RUN = Runner()
