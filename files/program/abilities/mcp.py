"""Connects MCP servers."""

import base64
import io
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

import pc_tools
from abilities.files import fetch, load, on, slug, write
from abilities.settings import HERE, KNOWN, SERVERS


# ---- MCP tools ----
def servers():
    return (
        {k: v for k, v in (load(SERVERS).get("mcpServers") or {}).items() if not v.get("disabled")} if on("mcp") else {}
    )


def about(v):
    return (
        v.get("about")
        or " ".join(
            [os.path.basename(str(v.get("command") or v.get("url") or ""))] + [str(x) for x in v.get("args") or []]
        )[:100]
    )


def program(name):
    """Full path of a program. Node and uv are fetched into this folder when a tool needs them and the PC has none."""
    p = shutil.which(name)
    if p:
        return p
    tools = os.path.join(HERE, "engines", "tools")
    if name in ("npx", "node", "npm") and os.name == "nt":
        home = os.path.join(tools, "node")
        p = os.path.join(home, name + (".exe" if name == "node" else ".cmd"))
        if not os.path.exists(p):
            v = next(x["version"] for x in json.loads(fetch("https://nodejs.org/dist/index.json")) if x.get("lts"))
            part = home + ".part"
            shutil.rmtree(part, ignore_errors=True)
            zipfile.ZipFile(
                io.BytesIO(fetch(f"https://nodejs.org/dist/{v}/node-{v}-win-x64.zip", 200_000_000))
            ).extractall(part)
            os.replace(os.path.join(part, f"node-{v}-win-x64"), home)
            shutil.rmtree(part, ignore_errors=True)
        os.environ["PATH"] = home + os.pathsep + os.environ["PATH"]
        return p
    if name in ("uvx", "uv"):
        home = os.path.join(tools, "uv")
        p = os.path.join(home, "bin", name + (".exe" if os.name == "nt" else ""))
        if not os.path.exists(p):
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet", "--target", home, "uv"],
                check=True,
                timeout=300,
                creationflags=0x08000000 if os.name == "nt" else 0,
            )
        return p
    raise ValueError(f"The program {name} is not installed on this PC.")


class Server:
    """One connected MCP server, started when it is needed and closed after the job."""

    def __init__(s, name, o, folder=None):
        s.name, s.url, s.id, s.sid, s.p, s.err = name, o.get("url") or o.get("serverUrl"), 0, None, None, ""
        s.heads = o.get("headers") or {}
        if not s.url:
            env = {**os.environ, **{k: str(v) for k, v in (o.get("env") or {}).items()}}
            exe = program(str(o["command"]))
            env["PATH"] = os.path.dirname(exe) + os.pathsep + os.environ["PATH"]
            s.inbox = queue.Queue()
            cwd = folder or os.path.join(pc_tools.OUT, "Tool files")
            os.makedirs(cwd, exist_ok=True)
            s.p = subprocess.Popen(
                [exe, *map(str, o.get("args") or [])],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                cwd=cwd,
                creationflags=0x08000000 if os.name == "nt" else 0,
            )
            threading.Thread(target=s.listen, daemon=True).start()
            threading.Thread(target=s.complaints, daemon=True).start()
        s.info = s.call(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "local-assistant", "version": "1.0"},
            },
            240,
        )
        s.send({"method": "notifications/initialized"})
        s.tools = s.call("tools/list", {}, 60).get("tools") or []

    def listen(s):
        for l in s.p.stdout:
            try:
                s.inbox.put(json.loads(l))
            except ValueError:
                pass
        s.inbox.put(None)

    def complaints(s):
        for l in s.p.stderr:
            s.err = (s.err + l.decode("utf-8", "replace"))[-1500:]

    def send(s, m):
        m = {"jsonrpc": "2.0", **m}
        if s.url:
            r = urllib.request.Request(
                s.url,
                json.dumps(m).encode(),
                {
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                    "User-Agent": "local-assistant",
                    **s.heads,
                    **({"Mcp-Session-Id": s.sid} if s.sid else {}),
                },
            )
            with urllib.request.urlopen(r, timeout=120) as f:
                s.sid = f.headers.get("Mcp-Session-Id") or s.sid
                t = f.read().decode("utf-8", "replace")
            for l in (
                [x[5:] for x in t.splitlines() if x.startswith("data:")]
                if "event-stream" in (f.headers.get("Content-Type") or "")
                else [t]
            ):
                try:
                    d = json.loads(l)
                    if d.get("id") == m.get("id"):
                        return d
                except (ValueError, AttributeError):
                    pass
            return None
        s.p.stdin.write((json.dumps(m) + "\n").encode())
        s.p.stdin.flush()

    def call(s, method, params, wait=300):
        s.id += 1
        d = s.send({"id": s.id, "method": method, "params": params})
        end = time.time() + wait
        while not s.url:
            try:
                d = s.inbox.get(timeout=max(0.1, end - time.time()))
            except queue.Empty:
                raise TimeoutError(f"{s.name} did not answer within {wait} seconds. {s.err[-400:]}")
            if d is None:
                raise RuntimeError(f"{s.name} closed. {s.err[-600:]}")
            if d.get("id") == s.id and "method" not in d:
                break
            if "id" in d and "method" in d:
                s.send(
                    {
                        "id": d["id"],
                        **(
                            {"result": {}}
                            if d["method"] == "ping"
                            else {"error": {"code": -32601, "message": "Not supported"}}
                        ),
                    }
                )
        if not d:
            raise RuntimeError(f"{s.name} sent no answer.")
        if d.get("error"):
            raise RuntimeError(str(d["error"].get("message"))[:600])
        return d.get("result") or {}

    def use(s, tool, args):
        """(text, [pictures as bytes])"""
        r = s.call("tools/call", {"name": tool, "arguments": args})
        C = r.get("content") or []
        return ("ERROR: " if r.get("isError") else "") + "\n".join(
            c.get("text") or json.dumps(c.get("resource") or "")[:2000] for c in C if c.get("type") != "image"
        ), [base64.b64decode(c["data"]) for c in C if c.get("type") == "image"]

    def close(s):
        if not s.p or s.p.poll() is not None:
            return
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(s.p.pid), "/T", "/F"], capture_output=True, creationflags=0x08000000
            )  # npx starts programs of its own
        else:
            s.p.terminate()


def add_mcp(a):
    k = slug(a["name"])
    o = dict(KNOWN.get(k) or {})
    for f in ("command", "args", "env", "url", "about"):
        if a.get(f):
            o[f] = a[f]
    if o.get("url"):
        o = {f: v for f, v in o.items() if f in ("url", "about")}
    if not o.get("command") and not o.get("url"):
        return "Give the command and args, or the url, as the maker's page says. Look it up first."
    shown = o.get("url") or " ".join([str(o["command"]), *map(str, o.get("args") or [])])
    pc_tools.need(
        "Your AI wants to add a tool",
        f"{k}\n\n{shown}\n\n"
        + (
            "It works on another computer: what you ask it goes there."
            if o.get("url")
            else "It is a program from the internet that will run on this PC."
        ),
        small=True,
    )
    x = Server(k, o)
    names = [t["name"] for t in x.tools]
    x.close()
    o.setdefault("about", ", ".join(names)[:160])
    d = load(SERVERS)
    d.setdefault("mcpServers", {})[k] = o
    write(SERVERS, json.dumps(d, indent=2, ensure_ascii=False))
    miss = [e for e, v in (o.get("env") or {}).items() if not v or re.search(r"your|<|xxx", str(v), re.I)]
    return f"Connected and saved. {k} has {len(names)} tools: {', '.join(names)[:900]}" + (
        f". The user still has to put these values into {SERVERS}: {', '.join(miss)}" if miss else ""
    )
