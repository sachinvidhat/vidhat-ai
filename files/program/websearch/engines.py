"""Search services."""

import json
import os
import re
import urllib.parse
import urllib.request

import config
from websearch.download import get
from websearch.page_text import clean, results
from websearch.patterns import STOP
from websearch.state import REST
from websearch.switches import gate, tor
from websearch.tor_network import TOR_WAY


def find(q, week=False):
    """Asks one engine at a time, privacy-friendly ones first, until one answers. Returns [(title, link, text)]."""
    import time, xml.etree.ElementTree as ET

    def ddg():
        return results(
            get(
                (
                    "https://duckduckgogg42xjoc72x3sjasowoarfbgcmvfimaftt6twagswzczad.onion/html/"
                    if tor()
                    else "https://html.duckduckgo.com/html/"
                ),
                urllib.parse.urlencode({"q": q, **({"df": "w"} if week else {})}).encode(),
            )[0]
        )

    R = keyed(q, week)
    if R:
        return R[:7]
    R = open_search(q + (" this week" if week else ""))
    if R:
        return R
    kept = []
    for name, f in (
        ("DuckDuckGo", ddg),
    ):  # Bing sends programs junk on purpose, Mojeek wants a CAPTCHA, Brave refuses: none of them are used
        if time.time() - REST.get(name, 0) < 1200:
            continue
        try:
            R = [x for x in f() if x[1].startswith("http")]
        except Exception as e:
            R = []
            REST["why " + name] = str(e)[:80]
        if not R:
            REST[name] = time.time()
            continue
        K = {
            x[:5] for x in re.findall(r"\w+", q.lower()) if x not in STOP and len(x) > 2
        }  # drop results that only match a stray word
        R = [x for x in R if sum(k in (x[0] + " " + x[2] + " " + x[1]).lower() for k in K) >= min(2, len(K))]
        if len(R) >= 2:
            REST["last"] = name
            return R[:6]
        kept = kept or R
    return kept


def keyed(q, fresh=False):
    """A real web index, used only if the user put a key in 'search key.txt' (one line: tavily KEY or brave KEY)."""
    p = os.path.join(config.HERE, "search key.txt")
    try:
        name, key = next(
            l.split(None, 1)
            for l in open(p, encoding="utf-8-sig")
            if l.strip() and not l.startswith("#") and len(l.split()) == 2
        )
    except (OSError, StopIteration):
        return []
    name, key = name.lower().strip(":"), key.strip()
    if name == "tavily":
        rq = urllib.request.Request(
            "https://api.tavily.com/search",
            json.dumps(
                {"query": q, "max_results": 7, "search_depth": "basic", **({"topic": "news"} if fresh else {})}
            ).encode(),
            {"Content-Type": "application/json", "Authorization": "Bearer " + key},
        )
    elif name == "brave":
        rq = urllib.request.Request(
            "https://api.search.brave.com/res/v1/web/search?"
            + urllib.parse.urlencode({"q": q, "count": 8, **({"freshness": "pw"} if fresh else {})}),
            headers={"X-Subscription-Token": key, "Accept": "application/json"},
        )
    else:
        return []
    try:
        with urllib.request.urlopen(rq, timeout=15) as f:
            d = json.load(f)
    except Exception as e:
        REST["why " + name] = f"{type(e).__name__} {getattr(e, 'code', '')}"
        return []
    R = d.get("results") or (d.get("web") or {}).get("results") or []
    REST["last"] = name
    return [
        (clean(x.get("title") or ""), x.get("url") or "", clean(x.get("content") or x.get("description") or "")[:900])
        for x in R
        if str(x.get("url", "")).startswith("http")
    ]


# Search services that officially allow programs without an account or key, within a daily limit. They get the search words and nothing else.
OPEN = {
    "Parallel": ("https://search.parallel.ai/mcp", "web_search", lambda q: {"objective": q, "search_queries": [q]}),
    "Exa": ("https://mcp.exa.ai/mcp", "web_search_exa", lambda q: {"query": q, "numResults": 8}),
    "You.com": ("https://api.you.com/mcp/free", "you-search", lambda q: {"query": q}),
}


SEEN = {}


TURN = [0]


def rpc(url, m, sid=None):
    gate()
    h = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "local-chat/1.0",
        "MCP-Protocol-Version": "2025-06-18",
        **({"Mcp-Session-Id": sid} if sid else {}),
    }
    with (urllib.request.build_opener(*TOR_WAY()).open if tor() else urllib.request.urlopen)(
        urllib.request.Request(url, json.dumps(m).encode(), h), timeout=25 if tor() else 9
    ) as f:
        t = f.read(3_000_000).decode("utf-8", "replace")
        sid = f.headers.get("Mcp-Session-Id") or sid
    if t.lstrip().startswith("{"):
        return json.loads(t), sid
    D = [json.loads(l[5:]) for l in t.splitlines() if l.startswith("data:") and l[5:].strip().startswith("{")]
    return next((d for d in D if "result" in d or "error" in d), {}), sid


def hits(text):
    """[(title, link, text)] from the answer of any of these services."""
    try:
        d = json.loads(text)
    except ValueError:
        d = None
    if d is not None:
        R = d.get("results") or []
        R = (R.get("web") or []) + (R.get("news") or []) if isinstance(R, dict) else R
        return [
            (
                clean(x.get("title") or ""),
                x.get("url") or "",
                "\n".join(map(str, x.get("excerpts") or x.get("snippets") or [x.get("description") or ""])),
            )
            for x in R
        ]
    out = []
    for b in re.split(r"\n+---\n+(?=Title:)", text):
        t, u = re.search(r"^Title: *(.*)$", b, re.M), re.search(r"^URL: *(\S+)", b, re.M)
        if u:
            out.append(
                (
                    clean(t[1]) if t else "",
                    u[1],
                    re.split(r"^(?:Highlights|Text|Content):", b, maxsplit=1, flags=re.M)[-1],
                )
            )
    return out


def open_search(q):
    """Two services at the same time, the third if one fails. The first place moves on each time, so no daily limit is used up alone."""
    import threading, time

    names = [n for n in OPEN if time.time() - REST.get(n, 0) > 900]
    TURN[0] += 1
    k = TURN[0] % max(1, len(names))
    names = names[k:] + names[:k]
    got = {}

    def one(n):
        url, tool, args = OPEN[n]
        for fresh in (False, True):
            try:
                sid, at = SEEN.get(n, (None, 0))
                if fresh or time.time() - at > 600:
                    _, sid = rpc(
                        url,
                        {
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "initialize",
                            "params": {
                                "protocolVersion": "2025-06-18",
                                "capabilities": {},
                                "clientInfo": {"name": "local-chat", "version": "1.0"},
                            },
                        },
                    )
                    try:
                        rpc(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
                    except Exception:
                        pass
                    SEEN[n] = (sid, time.time())
                d, _ = rpc(
                    url,
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": args(q)}},
                    sid,
                )
                x = d.get("result") or {}
                R = (
                    []
                    if x.get("isError")
                    else hits("\n".join(c.get("text") or "" for c in x.get("content") or [] if c.get("type") == "text"))
                )
                if R:
                    got[n] = R
                    return
            except Exception as e:
                REST["why " + n] = f"{type(e).__name__} {getattr(e, 'code', '')}"
        REST[n] = time.time()

    def both(N):
        P = [threading.Thread(target=one, args=(n,), daemon=True) for n in N]
        [t.start() for t in P]
        [t.join(40 if tor() else 13) for t in P]

    both(names[:2])
    if len(got) < 2 and len(names) > 2:
        both(names[2:])
    L = list(got.values())
    out = {}
    for i in range(12):
        for R in L:
            if i < len(R) and R[i][1].startswith("http"):
                out.setdefault(re.sub(r"[?#].*$", "", R[i][1]).rstrip("/") if "PRID" not in R[i][1] else R[i][1], R[i])
    if out:
        REST["last"] = " + ".join(got)
    return list(out.values())[:16]
