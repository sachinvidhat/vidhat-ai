"""Loaded by every job program while "No internet" or "Private search" is on: only this PC itself can be reached."""

import socket

_connect, _connect_ex, _look = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo


def _home(h):
    h = str(h or "127.0.0.1").strip("[]")
    return h in ("localhost", "::1", "0.0.0.0") or h.startswith("127.")


def _check(a):
    if isinstance(a, tuple) and not _home(a[0]):
        raise PermissionError("The internet is switched off in the chat page.")


def connect(s, a):
    _check(a)
    return _connect(s, a)


def connect_ex(s, a):
    _check(a)
    return _connect_ex(s, a)


def getaddrinfo(h, *a, **k):
    _check((h,))
    return _look(h, *a, **k)


socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = connect, connect_ex, getaddrinfo
