"""Reads the chat again in the background, right after a job, a calculation or a web answer, so that the next message is answered at once."""

import http.client
import json
import threading
import time

from server.activity import SEEN
from server.gpu import rendering
from server.long_chats import size
from server.paths import KEY
from server.runner import RUN


def warm(n, big, ms, answer, tools):
    """ms is the chat as the model got it. Stops as soon as the user sends something."""

    def go():
        began = time.time()
        time.sleep(0.7)
        if SEEN[0] > began or RUN.waiting or rendering():
            return
        RUN.take(n, True, big, tidy=True)  # a job may have loaded another model: the everyday one comes back now
        try:
            chat = ms + [{"role": "assistant", "content": answer}, {"role": "user", "content": "."}]
            if sum(map(size, chat)) > RUN.ctx(n) * 0.8:
                return
            c = http.client.HTTPConnection("127.0.0.1", RUN.port, timeout=600)
            b = {"model": n, "messages": chat, "max_tokens": 1, "cache_prompt": True, "stream": True}
            b |= {"return_progress": True, "chat_template_kwargs": {"enable_thinking": False}}
            if tools:
                b["tools"] = tools
            c.request(
                "POST",
                "/v1/chat/completions",
                json.dumps(b).encode(),
                {"Content-Type": "application/json", "Authorization": "Bearer " + KEY},
            )
            for _ in c.getresponse():
                if SEEN[0] > began:  # what was read so far is kept
                    break
            c.close()
        finally:
            RUN.release()

    def quietly():
        try:
            go()
        except Exception as e:
            print("reading ahead failed:", e, flush=True)

    threading.Thread(target=quietly, daemon=True).start()
