"""Talks to the running model."""

import http.client
import json
import re
import threading
import time

from server.paths import KEY
from server.runner import RUN

STOPPED = "The chat model stopped while it was working. Please send your message again."
LIVE = (
    threading.local()
)  # the page that is waiting for this answer: it gets the words and the speed while they are made


def think(n, ms, tokens, deep=False, temp=0.2, budget=0, show=False, schema=None):
    b = json.dumps(
        {
            **({"thinking_budget_tokens": budget} if budget else {}),
            **(
                {
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {"name": "form", "strict": True, "schema": schema},
                    }
                }
                if schema
                else {}
            ),
            "model": n,
            "messages": ms,
            "max_tokens": tokens,
            "temperature": temp,
            "cache_prompt": True,
            "stream": True,
            "timings_per_token": True,
            "return_progress": True,
            "chat_template_kwargs": {"enable_thinking": deep},
        }
    ).encode()
    out = getattr(LIVE, "out", None)
    total = getattr(LIVE, "total", None)
    text = ""
    last = {}
    at = 0
    held = ""
    c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=900)
    try:  # closing the line also stops the engine, so Stop on the page really stops the work
        c.request(
            "POST", "/v1/chat/completions", b, {"Content-Type": "application/json", "Authorization": "Bearer " + KEY}
        )
        r = c.getresponse()
        if r.status != 200:
            raise RuntimeError(r.read(300).decode("utf-8", "replace"))
        for line in r:
            if not line.startswith(b"data: {"):
                continue
            d = json.loads(line[6:])
            if d.get("error"):
                raise RuntimeError(str(d["error"])[:300])
            piece = (((d.get("choices") or [{}])[0].get("delta")) or {}).get("content") or ""
            text += piece
            held += piece if show else ""
            last = d.get("timings") or last
            if out and (time.time() - at > 0.25):
                more = {k: d[k] for k in ("timings", "prompt_progress") if d.get(k)}
                if more or held:
                    out({"reasoning_content": held} if held else {}, None, more)
                    held = ""
                    at = time.time()
        if out and held:
            out({"reasoning_content": held})
        if out and show:
            out({"reasoning_content": "\n\n"})
    except ConnectionError as e:
        raise RuntimeError(STOPPED) from e
    finally:
        c.close()
    if total is not None:
        for k in ("prompt_n", "prompt_ms", "predicted_n", "predicted_ms", "cache_n"):
            total[k] = total.get(k, 0) + (last.get(k) or 0)
    return re.sub(r"<think>.*?</think>|<tool_call>.*?(</tool_call>|\Z)", "", text, flags=re.S).strip()


def chatter(n):
    """The model's next message, with tools. Used for whole jobs. The page sees the speed and the word count while it writes."""

    def chat(ms, tools, tokens):
        b = json.dumps(
            {
                "model": n,
                "messages": ms,
                "max_tokens": tokens,
                "temperature": 0.3,
                "cache_prompt": True,
                "stream": True,
                "timings_per_token": True,
                "return_progress": True,
                "thinking_budget_tokens": 400,
                "chat_template_kwargs": {"enable_thinking": bool(tools)},
                **({"tools": tools} if tools else {}),
            }
        ).encode()
        c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=1200)
        out = getattr(LIVE, "out", None)
        total = getattr(LIVE, "total", None)
        text, calls, last, at = "", {}, {}, 0
        try:
            c.request(
                "POST",
                "/v1/chat/completions",
                b,
                {"Content-Type": "application/json", "Authorization": "Bearer " + KEY},
            )
            r = c.getresponse()
            if r.status != 200:
                raise RuntimeError(r.read(300).decode("utf-8", "replace"))
            for line in r:
                if not line.startswith(b"data: {"):
                    continue
                d = json.loads(line[6:])
                if d.get("error"):
                    raise RuntimeError(str(d["error"])[:300])
                x = ((d.get("choices") or [{}])[0].get("delta")) or {}
                text += x.get("content") or ""
                last = d.get("timings") or last
                for k in x.get("tool_calls") or []:
                    e = calls.setdefault(
                        k.get("index", 0), {"id": "", "type": "function", "function": {"name": "", "arguments": ""}}
                    )
                    f = k.get("function") or {}
                    e["id"] = k.get("id") or e["id"]
                    e["function"]["name"] += f.get("name") or ""
                    e["function"]["arguments"] += f.get("arguments") or ""
                more = {k: d[k] for k in ("timings", "prompt_progress") if d.get(k)}
                if out and more and time.time() - at > 0.25:
                    out({}, None, more)
                    at = time.time()
        except ConnectionError as e:
            raise RuntimeError(STOPPED) from e
        finally:
            c.close()
        if total is not None:
            for k in ("prompt_n", "prompt_ms", "predicted_n", "predicted_ms", "cache_n"):
                total[k] = total.get(k, 0) + (last.get(k) or 0)
        return {
            "role": "assistant",
            "content": re.sub(r"<think>.*?</think>", "", text, flags=re.S),
            **({"tool_calls": [calls[k] for k in sorted(calls)]} if calls else {}),
        }

    return chat


def form(n, ms, props, tokens=900, temp=0.3):
    """An answer in fixed fields. The page sees its tokens and speed like those of any answer."""
    fields = {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
    for warmer in (0, 0.3, 0.6):  # now and then a model repeats itself until it is cut off: ask again
        try:
            return json.loads(think(n, ms, tokens, temp=temp + warmer, schema=fields))
        except ValueError:
            print("a form came back unfinished", flush=True)
    raise RuntimeError("The model did not finish its plan. Please send the message again.")


def text(longest):
    """A text field that cannot run on without end."""
    return {"type": "string", "maxLength": longest}


def used_tokens():
    """How many tokens this answer has taken so far."""
    total = getattr(LIVE, "total", None) or {}
    return total.get("prompt_n", 0) + total.get("predicted_n", 0)
