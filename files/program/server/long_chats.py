"""Keeps long chats inside the model's memory by summing up their oldest part."""

import hashlib
import http.client
import json

from server.model_list import MODELS
from server.paths import KEY
from server.runner import RUN

NOTES = {}  # summaries of old parts of long chats. Kept in memory only, gone when the AI is turned off.


def most(n):
    o = MODELS.get(n, {})
    return int(json.loads(o.get("big-options", "{}")).get("ctx-size") or o.get("ctx-size", 8192))


def toks(t):
    """Cautious guess of how many tokens a text takes. Numbers and Hindi take more per letter than English."""
    other = sum(c > "\x7f" for c in t)
    return int((len(t) - other) / 2.3 + other * 0.9)


def size(m):
    c = m.get("content") or ""
    n = 12 + toks(json.dumps(m.get("tool_calls") or ""))
    if isinstance(c, str):
        return n + toks(c)
    return n + sum(1100 if p.get("type") == "image_url" else toks(p.get("text") or "") for p in c)


def words(m):
    c = m.get("content") or ""
    c = c if isinstance(c, str) else " ".join(p.get("text") or "[picture]" for p in c)
    return f"{m['role'].upper()}: {c[:6000]}" + (" [used a tool]" if m.get("tool_calls") else "")


def ask(n, text):
    b = json.dumps(
        {
            "model": n,
            "messages": [{"role": "user", "content": text}],
            "max_tokens": 900,
            "temperature": 0.2,
            "chat_template_kwargs": {"enable_thinking": False},
        }
    ).encode()
    c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=900)
    c.request("POST", "/v1/chat/completions", b, {"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    r = c.getresponse()
    d = json.load(r)
    c.close()
    if r.status != 200:
        raise RuntimeError("Could not shorten this long chat: " + str(d)[:200])
    return d["choices"][0]["message"]["content"].strip()


def shorten(n, body):
    """When a chat outgrows the model's memory, replace its oldest part with a running summary instead of failing."""
    ms, ctx = body.get("messages") or [], RUN.ctx(n)
    room = ctx - min(int(body.get("max_tokens") or 0) or ctx // 6, ctx // 3) - toks(json.dumps(body.get("tools") or ""))
    head = [m for m in ms[:1] if m.get("role") == "system"]
    rest = ms[len(head) :]
    if sum(map(size, ms)) < room * 0.85:
        return
    h, keys = hashlib.sha256(n.encode()), [""]
    for m in rest:
        h.update(json.dumps(m, sort_keys=True).encode())
        keys.append(h.hexdigest())
    k = max((i for i, x in enumerate(keys) if x in NOTES), default=0)
    note = NOTES.get(keys[k], "")
    while sum(map(size, head + rest[k:])) + toks(note) > room * 0.85:
        cuts = [i for i in range(k + 1, len(rest)) if rest[i].get("role") == "user"]
        if not cuts:
            break
        j, used = cuts[0], 0
        for i in cuts:
            if sum(map(size, rest[k:i])) > ctx * 0.5 or sum(map(size, rest[i:])) < room * 0.3:
                break
            j = i
        print("Long chat: summarising older messages", flush=True)
        note = ask(
            n,
            "Update the running memory of a long chat. Keep every name, number, date, decision, preference, open question and promise. Drop small talk. Short bullet points, at most 600 words.\n\nMEMORY SO FAR:\n"
            + (note or "(empty)")
            + "\n\nNEXT PART OF THE CHAT:\n"
            + "\n\n".join(map(words, rest[k:j]))[: int(ctx * 1.2)]
            + "\n\nWrite the updated memory only.",
        )
        k = j
        NOTES[keys[k]] = note
    if note:
        text = "Memory of the earlier part of this chat:\n" + note
        body["messages"] = [
            {
                "role": "system",
                "content": (head[0]["content"] + "\n\n" if head and isinstance(head[0].get("content"), str) else "")
                + text,
            }
        ] + rest[k:]
