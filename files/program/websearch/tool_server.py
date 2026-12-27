"""The tool server of the chat page (127.0.0.1:8091)."""

import http.server
import json

from websearch.settings import PAGES, PORT
from websearch.tools import SAFE, TOOLS

# Ready-made ways of working, offered under the plus button and by typing /
PROMPTS = {
    "deep-research": (
        "Deep research on a topic, with sources",
        "topic",
        "Research this in depth: {x}\n\nWork in rounds. First list the 3 to 5 questions that must be answered. Then use web_search and read_page on several independent sources for each, and look for sources that disagree. Finish with: a short answer, the findings with the source link after each, what is uncertain or disputed, and what you could not check.",
    ),
    "code-carefully": (
        "Coding rules inspired by Andrej Karpathy's notes on AI mistakes",
        "task",
        "Do this coding task: {x}\n\nThink first: say your assumptions, and ask if something important is unclear. Keep it simple: the least code that solves it, nothing speculative. Be surgical: change only what the task needs and match the existing style. Work to a goal: say how success will be checked, check it, and fix what fails before you call it done.",
    ),
    "web-page": (
        "Build an interactive web page",
        "page",
        "Build this as one interactive HTML page: {x}\n\nPlan the layout and the controls in two or three lines. If it needs real data, get it with the tools first. Then give one complete file with all CSS and JavaScript inside and no outside libraries, in a single html code block. It must work on phone and desktop.",
    ),
    "fact-check": (
        "Check whether something is true",
        "claim",
        "Check this claim: {x}\n\nSplit it into parts that can be checked. Look for the best evidence for and against each part with the tools. Give each part a verdict (true, partly true, false, not proven) with the source link.",
    ),
    "exam-coach": (
        "Teach me a topic for an exam",
        "topic",
        "Help me learn this for an exam: {x}\n\nExplain it simply with one real Indian example, then the key terms in a table, then the mistakes students make. Then ask me 5 questions one at a time, wait for each answer, and correct me honestly.",
    ),
    "write-better": (
        "Rewrite text clearly",
        "text",
        "Rewrite this so it is clear, natural and short. Keep my meaning, facts and tone, and invent nothing. Then list what you changed in one or two lines.\n\n{x}",
    ),
    "second-opinion": (
        "An honest challenge to a plan or idea",
        "plan",
        "Challenge this plan: {x}\n\nGive the strongest reasons it could fail, what I am assuming without evidence, a cheaper or safer option, and what to test first. Do not flatter me.",
    ),
}


def prompt(p):
    d, arg, t = PROMPTS[p["name"]]
    return {
        "description": d,
        "messages": [
            {
                "role": "user",
                "content": {"type": "text", "text": t.replace("{x}", str((p.get("arguments") or {}).get(arg, "")))},
            }
        ],
    }


def answer(m):
    i, how, p = m.get("id"), m.get("method"), m.get("params") or {}
    ok = lambda r: {"jsonrpc": "2.0", "id": i, "result": r}
    if how == "initialize":
        return ok(
            {
                "protocolVersion": p.get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}, "prompts": {}},
                "serverInfo": {"name": "Private tools", "version": "1.0"},
            }
        )
    if how == "ping":
        return ok({})
    if how == "prompts/list":
        return ok(
            {
                "prompts": [
                    {
                        "name": n,
                        "description": d,
                        "arguments": [{"name": a, "description": "Your " + a, "required": True}],
                    }
                    for n, (d, a, _) in PROMPTS.items()
                ]
            }
        )
    if how == "prompts/get" and p.get("name") in PROMPTS:
        return ok(prompt(p))
    if how == "tools/list":
        return ok(
            {
                "tools": [
                    {
                        "name": n,
                        "description": d,
                        "inputSchema": {"type": "object", "properties": s, "required": list(s)},
                        "annotations": {
                            "readOnlyHint": n in SAFE,
                            "destructiveHint": n in ("run_command", "edit_file", "write_file"),
                            "openWorldHint": n in ("web_search", "read_page", "weather", "news_search", "wikipedia"),
                        },
                    }
                    for n, (_, d, s) in TOOLS.items()
                ]
            }
        )
    if how == "tools/call":
        try:
            text, bad = TOOLS[p["name"]][0](p.get("arguments") or {}), False
        except KeyError:
            text, bad = "Unknown tool.", True
        except Exception as e:
            text, bad = f"Could not do that: {e}", True
        return ok({"content": [{"type": "text", "text": text}], "isError": bad})
    if i is None:
        return None
    return {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "Not supported"}}


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass  # keep no record of searches

    def allowed(self):
        return self.headers.get("Origin") in PAGES and self.headers.get("Host") in (
            f"127.0.0.1:{PORT}",
            f"localhost:{PORT}",
        )

    def reply(self, code, body=b""):
        self.send_response(code)
        if self.headers.get("Origin") in PAGES:
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST, GET, DELETE, OPTIONS")
            self.send_header(
                "Access-Control-Allow-Headers", self.headers.get("Access-Control-Request-Headers", "content-type")
            )
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.reply(204 if self.allowed() else 403)

    def do_GET(self):
        self.reply(405)

    def do_DELETE(self):
        self.reply(405)

    def do_POST(self):
        body = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 2_000_000))
        if not self.allowed():
            return self.reply(403)
        try:
            m = json.loads(body)
        except ValueError:
            return self.reply(400)
        r = answer(m) if isinstance(m, dict) else None
        self.reply(200, json.dumps(r).encode()) if r else self.reply(202)
