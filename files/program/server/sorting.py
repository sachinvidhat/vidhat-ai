"""Finds out what a message asks for and which part answers it."""

import http.client
import json
import os
import re

import abilities
from server import chat_files
from server.messages import attached, typed, words_of
from server.paths import KEY
from server.patterns_request import ABLE, CHANGE, DRAW, FILM, MADE, MANY, NOTNEW, PAPER, SETUP, WIDE
from server.runner import RUN
from server.texts import SORT


def studio_ask(ms):
    """A plain request for a new picture or video is recognised without asking the model."""
    q = typed(ms[-1])
    past = next((m for m in reversed(ms[:-1]) if m.get("role") == "assistant"), {})
    made = MADE.search(words_of(past))
    W = len(q.split())
    if ms[-1].get("role") != "user" or attached(ms[-1]) or W > 400:
        return ""
    if W > 12 and re.search(
        r"\b(then|also|after that|and (then |also )?(write|tell|explain|send|save|research|find|look|compare))\b",
        q,
        re.I,
    ):
        return ""  # several asks: the model splits them
    if not NOTNEW.search(q):
        if FILM.search(q):
            return "video"
        if DRAW.search(q):
            return "image"
        if made and W < 40 and CHANGE.search(q) and not q.strip().endswith("?"):
            return "video" if made[1] == "Video" else "image"
    return ""


def sort_asks(n, ms):
    """[{ask, way, after}], or [] when the message is plainly one simple thing and the ordinary route is right."""
    q = typed(ms[-1])
    W = len(q.split())
    linked = [k for k in abilities.servers()]
    named_ = any(k.replace("-", " ") in q.lower().replace("-", " ") for k in linked)
    k = studio_ask(ms)
    if k:
        return [{"ask": q, "way": k, "after": []}]
    if (
        ms[-1].get("role") == "user"
        and W < 60
        and re.search(
            r"\b(go on|continue|carry on|resume|go ahead) (with )?.{0,30}\b(tasks?|project|plan|spec)\b|\b(start|do) the (rest of the )?tasks\b|\b(run|start|use) (the |my )?(\S+ ){0,4}work ?flow\b|\bwork ?flow (called|named)\b.{0,40}\brun\b",
            q,
            re.I,
        )
    ):
        return [{"ask": q, "way": "workflow", "after": []}]
    if (
        ms[-1].get("role") != "user"
        or W < 2
        or len(q) > 12000
        or not (
            W > 9
            and MANY.search(q)
            or W > 4
            and WIDE.search(q)
            or ABLE.search(q)
            or PAPER.search(q)
            or DRAW.search(q)
            or FILM.search(q)
            or named_
        )
    ):
        return []
    talk = "\n".join(f"{m['role']}: {words_of(m)[:500]}" for m in ms[-5:-1] if m.get("role") in ("user", "assistant"))
    brought = [os.path.basename(p) for p in chat_files.newest(ms)] if "Saved on this PC: " in words_of(ms[-1]) else []
    pics = (
        sum(p.get("type") == "image_url" for p in ms[-1]["content"]) if isinstance(ms[-1].get("content"), list) else 0
    )
    sysm = SORT.replace(
        "{tools}",
        (
            ", or one of the connected tools is needed: "
            + "; ".join(f"{k} ({abilities.about(v)[:90]})" for k, v in abilities.servers().items())
            if linked
            else ""
        ),
    ).replace("{flows}", " (" + ", ".join(abilities.flows()) + ")" if abilities.flows() else "")
    sch = {
        "type": "object",
        "properties": {
            "parts": {
                "type": "array",
                "minItems": 1,
                "maxItems": 6,
                "items": {
                    "type": "object",
                    "properties": {
                        "ask": {"type": "string"},
                        "way": {
                            "enum": [
                                "chat",
                                "facts",
                                "research",
                                "document",
                                "image",
                                "video",
                                "job",
                                "setup",
                                "workflow",
                            ]
                        },
                        "after": {"type": "array", "items": {"type": "integer"}, "maxItems": 5},
                    },
                    "required": ["ask", "way", "after"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["parts"],
        "additionalProperties": False,
    }
    b = json.dumps(
        {
            "model": n,
            "messages": [
                {"role": "system", "content": sysm},
                {
                    "role": "user",
                    "content": (f"Earlier in the chat:\n{talk}\n\n" if talk else "")
                    + (f"({pics} picture(s) attached)\n" if pics else "")
                    + (f"(attached: {', '.join(brought)})\n" if brought else "")
                    + "THE MESSAGE:\n"
                    + q,
                },
            ],
            "max_tokens": 1500,
            "temperature": 0,
            "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "parts", "strict": True, "schema": sch}},
        }
    ).encode()
    try:
        c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=300)
        c.request(
            "POST", "/v1/chat/completions", b, {"Content-Type": "application/json", "Authorization": "Bearer " + KEY}
        )
        P = json.loads(json.load(c.getresponse())["choices"][0]["message"]["content"])["parts"]
        c.close()
    except Exception as e:
        print("sorting failed:", e, flush=True)
        return []
    for p in P:
        if SETUP.search(p["ask"]) and not re.search(
            r"^\W*(how|why|explain|what (is|are) (an? )?(the )?(mcps?|skills?|playwright|work ?flows?)\b)|\b(communication|soft|leadership|social|technical|professional|resume|cv|interview|job|career|learn|muscle|computer) ?\w* ?(skills?|memory)|for (a|my) (resume|cv|interview)|\b(run|start|use) (the|my) \S* ?work ?flow",
            p["ask"],
            re.I,
        ):
            p["way"] = "setup"
    shown = any(f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")) for f in chat_files.newest(ms))
    drawn = MADE.search(words_of(next((m for m in reversed(ms[:-1]) if m.get("role") == "assistant"), {})))
    if shown and not drawn:
        for p in P:
            if p["way"] == "image" and CHANGE.search(p["ask"]) and not DRAW.search(q):
                p["way"] = "job"  # a change to the user's own picture, not a new one
    if all(p["way"] == "chat" for p in P):
        return [{"ask": q, "way": "chat", "after": []}]  # one written answer covers them all better
    if brought and len(P) > 1 and {p["way"] for p in P} <= {"job", "chat", "document"}:
        return [{"ask": q, "way": "job", "after": []}]  # everything about the same attached file is one job
    if len(P) > 1 and all(p["way"] == "job" for p in P) and (pics or brought or any(p["after"] for p in P)):
        return [{"ask": q, "way": "job", "after": []}]  # several changes to the same thing are one job
    return [{**p, "after": [k for k in p["after"] if 0 < k <= i]} for i, p in enumerate(P)]
