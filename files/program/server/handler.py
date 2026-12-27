"""Puts the parts of the page server together."""

import http.server
import os
import sys

from server.page_get import PageGet
from server.page_live import PageLive
from server.page_post import PagePost


class H(PageGet, PagePost, PageLive):
    """The page server."""


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"
    daemon_threads = True

    def handle_error(
        s, request, client
    ):  # a page that was closed or reloaded is not an error; everything else is still shown
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client)
