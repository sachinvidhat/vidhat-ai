"""Prepares what the page sent for the model."""

import base64

from server.hearing import Ears
from server.messages import maths, words_of
from server.model_list import ALIAS, DEFAULT, MODELS, PAGE, choose
from server.patterns_question import DEEP, HARD
from server.runner import RUN
from server.texts import MARK, UNSURE
from server.video_frames import frames


def prepare(body):
    n = body.get("model") or RUN.name or DEFAULT
    auto = n == "Auto"
    n = choose(body) if auto else PAGE.get(n, ALIAS.get(n, n))
    body["model"] = n
    if auto:  # Auto answers simple things straight away, and thinks first only when it helps
        us = [m for m in body.get("messages") or [] if m.get("role") == "user"]
        body["chat_template_kwargs"] = {
            **(body.get("chat_template_kwargs") or {}),
            "enable_thinking": bool(
                us and (maths(words_of(us[-1])) or HARD.search(words_of(us[-1])) or DEEP.search(words_of(us[-1])))
            ),
        }
        if not body["chat_template_kwargs"]["enable_thinking"]:
            body["stop"] = [*(body.get("stop") or []), "</think>"]
            body.pop("thinking_budget_tokens", None)
            body.pop("reasoning_effort", None)
    if n not in MODELS:
        raise LookupError("Unknown model. Available: " + ", ".join(MODELS))
    for m in body.get("messages") or []:
        if m.get("role") == "assistant" and isinstance(m.get("content"), str):
            m["content"] = m["content"].replace(UNSURE, "").split(MARK)[0]
        if isinstance(m.get("content"), list):
            out = []
            for p in m["content"]:
                out += (
                    frames(p["input_video"]["data"], 5 if "image-min-tokens" in MODELS[n] else 20)
                    if p.get("type") == "input_video"
                    else (
                        [
                            {
                                "type": "text",
                                "text": "Transcript of the attached sound: "
                                + (Ears.text(base64.b64decode(p["input_audio"]["data"]), "") or "(no speech heard)"),
                            }
                        ]
                        if p.get("type") == "input_audio"
                        else [p]
                    )
                )
            m["content"] = out
    return n
