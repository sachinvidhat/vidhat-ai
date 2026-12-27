"""Starts Vidhat AI. The chat page is then at http://127.0.0.1:8090. Runs only on this PC."""

import sys
import threading

import config  # first: it also makes sure that nothing opens a window
import websearch
from server.deleting import sweep
from server.gpu import busy_pc
from server.handler import H, Server
from server.hearing import Ears
from server.model_list import DEFAULT
from server.paths import PORT
from server.runner import RUN
from server.speech import Mouth


def tool_server():
    """The tools of the chat page, 127.0.0.1:8091."""
    try:
        Server((websearch.HOST, websearch.PORT), websearch.H).serve_forever()
    except OSError:
        pass


def first_model():
    """Loads the everyday model at once, unless the graphics card is busy. Then keep_ready does it later."""
    try:
        if not busy_pc():
            RUN.take(DEFAULT)
            RUN.release()
    except Exception as e:
        print(e, flush=True)


def private_search():
    if websearch.tor():
        websearch.tor_start()


def main():
    try:
        page = Server(("127.0.0.1", PORT), H)
    except OSError:
        print("Your AI is already running.")
        sys.exit(0)
    sweep()  # leftovers of incognito chats
    for work in (tool_server, first_model, private_search, Ears.idle, Ears.warm, RUN.keep_ready):
        threading.Thread(target=work, daemon=True).start()
    print("The AI is on: http://127.0.0.1:8090", flush=True)
    try:
        page.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        for part in (RUN, Ears, Mouth):
            part.stop()
        websearch.tor_stop()


if __name__ == "__main__":
    main()
