"""Keeps an answer while it is written, so a page that lost its connection can go on."""

import threading
import time


class Stopped(BaseException):
    """The user pressed Stop on the page."""


class Tape:
    """Keeps what an answer has sent, so a page that lost its connection (sleep, reload, busy PC) can pick it up again. In memory only, gone when the AI closes."""

    all = {}

    def __init__(s, key):
        s.key, s.buf, s.done, s.stop, s.began, s.cv = key, bytearray(), False, False, time.time(), threading.Condition()
        for k in [k for k, t in list(Tape.all.items()) if t.done and time.time() - t.began > 7200] + list(Tape.all)[
            :-20
        ]:
            Tape.all.pop(k, None)
        if key:
            Tape.all[key] = s

    def add(s, b):
        with s.cv:
            s.buf += b
            s.cv.notify_all()

    def end(s):
        with s.cv:
            s.done = True
            s.cv.notify_all()
