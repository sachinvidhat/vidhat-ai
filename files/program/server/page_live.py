"""Live: one turn of a spoken conversation."""

import json
import threading
import time

import abilities
import config
import websearch
from server.messages import lookup, words_of
from server.model_list import PAGE, SMART
from server.page_base import PageBase
from server.runner import RUN
from server.texts import SCREEN, VOICE


class PageLive(PageBase):
    def live(s, body):
        """One turn of a spoken conversation: short, quick, with the shared screen if there is one."""
        if body.get("warm"):  # Live was opened: have the model ready before the first word
            RUN.take(SMART, True)
            RUN.release()
            return s.js({"ok": True})
        ms = [m for m in body.get("messages") or [] if m.get("role") in ("user", "assistant") and m.get("content")][
            -14:
        ]
        q = words_of(ms[-1])
        share = bool(body.get("screen"))
        n = (
            (PAGE.get("Fast") or SMART) if share else SMART
        )  # the small one sees the screen quickly, the large one knows more
        for m in ms[:-1]:
            if isinstance(m["content"], list):
                m["content"] = words_of(m)
        RUN.take(n, True)
        found = ""
        try:
            if not share and lookup(q) and websearch.NOW.search(q) and not websearch.off():
                got = []
                T = threading.Thread(
                    target=lambda: got.append(websearch.facts(q, "", q[:150], loose=True) or ""), daemon=True
                )
                T.start()
                T.join(7)
                found = got[0] if got else ""
            place = f" The user lives in {config.get('country')}." if config.get("country") else ""
            sysm = (
                VOICE.format(now=time.strftime("%A %d %B %Y, %H:%M"), place=place)
                + ("" if s.headers.get("X-Incognito") else abilities.memory_note()[:1500])
                + ("\n\n" + SCREEN if share else "")
            )
            if found:
                sysm += "\n\nJust looked up on the web. Take facts and numbers only from here:\n" + found[:3500]
            s.forward(
                "POST",
                "/v1/chat/completions",
                json.dumps(
                    {
                        "model": n,
                        "messages": [{"role": "system", "content": sysm}] + ms,
                        "stream": True,
                        "max_tokens": 220,
                        "temperature": 0.4,
                        "cache_prompt": True,
                        "chat_template_kwargs": {"enable_thinking": False},
                    }
                ).encode(),
            )
        finally:
            RUN.last = time.time()
            RUN.release()
