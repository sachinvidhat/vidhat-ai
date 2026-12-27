"""Fetches public web pages safely."""

import ipaddress
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

from websearch.settings import UA
from websearch.state import REST
from websearch.switches import gate, tor
from websearch.tor_network import TOR_WAY


def check(url):
    """Only public web pages. Never this PC, the home network or other schemes."""
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise ValueError("Only normal web addresses are allowed.")
    if u.port not in (None, 80, 443):
        raise ValueError("Only standard web ports are allowed.")
    if tor():  # the name is looked up inside Tor, never by this PC
        if re.fullmatch(r"[\d.:]+|localhost|[^.]+|.*\.(local|lan|home|internal)", u.hostname):
            raise ValueError("Addresses on this PC or home network are blocked.")
        return
    for a in socket.getaddrinfo(u.hostname, u.port or 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(a[4][0].split("%")[0]).is_global:
            raise ValueError("Addresses on this PC or home network are blocked.")


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def get(url, data=None, ua=UA):
    gate()
    check(url)
    r = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": ua,
            "Accept": "text/html,text/plain,application/json,application/xml",
            "Accept-Language": "en",
        },
    )
    op = urllib.request.build_opener(
        Redirects, *(TOR_WAY() if tor() else [urllib.request.HTTPSHandler(context=ssl.create_default_context())])
    )
    with op.open(r, timeout=30 if tor() else 6 if "duckduckgo" in url else 20) as f:
        kind = f.headers.get_content_type()
        if not (
            kind.startswith("text/")
            or kind in ("application/json", "application/xhtml+xml", "application/xml", "application/rss+xml")
        ):
            raise ValueError(f"That address is a {kind} file, not a page that can be read.")
        return f.read(3_000_000).decode(f.headers.get_content_charset() or "utf-8", "replace"), f.geturl()


def api(base, **q):
    import time

    for t in (0, 2, 5):  # a busy service asks us to wait a moment
        time.sleep(t)
        try:
            return api1(base, **q)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or t == 5:
                REST["why " + base.split("/")[2]] = f"{e.code}"
                raise


def api1(base, **q):
    return json.loads(
        get(
            base + "?" + urllib.parse.urlencode(q),
            ua="LocalPersonalAssistant/1.0 (single user, on-demand lookups; Python-urllib)",
        )[0]
    )
