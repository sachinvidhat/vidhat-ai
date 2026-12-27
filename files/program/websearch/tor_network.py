"""Private search: the Tor program and connections through it."""

import http.client
import os
import socket
import ssl
import subprocess
import threading
import time
import urllib.request

import config

TOR = {"proc": None, "ready": False, "lock": threading.Lock(), "port": 9250}


def tor_ready():
    return TOR["ready"] and TOR["proc"] is not None and TOR["proc"].poll() is None


def tor_stop():
    if TOR["proc"] and TOR["proc"].poll() is None:
        TOR["proc"].kill()
    TOR.update(proc=None, ready=False)


def tor_start(wait=75):
    """Starts the Tor program of this folder and waits until it is connected."""
    with TOR["lock"]:
        if tor_ready():
            return True
        tor_stop()
        d = os.path.join(config.HERE, "engines", "tor")
        exe = os.path.join(d, "tor", "tor.exe" if os.name == "nt" else "tor")
        if not os.path.exists(exe):
            return False
        with socket.socket() as f:
            f.bind(("127.0.0.1", 0))
            TOR["port"] = f.getsockname()[1]
        g = lambda n: os.path.join(d, "data", n)
        TOR["proc"] = p = subprocess.Popen(
            [
                exe,
                "--SocksPort",
                f"127.0.0.1:{TOR['port']} IsolateDestAddr",
                "--DataDirectory",
                os.path.join(d, "state"),
                "--GeoIPFile",
                g("geoip"),
                "--GeoIPv6File",
                g("geoip6"),
                "--ClientOnly",
                "1",
                "--SafeLogging",
                "1",
                "--Log",
                "notice stdout",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        def read():
            for l in p.stdout:
                if "Bootstrapped 100%" in l:
                    TOR["ready"] = True

        threading.Thread(target=read, daemon=True).start()
        end = time.time() + wait
        while time.time() < end and p.poll() is None and not TOR["ready"]:
            time.sleep(0.3)
        return tor_ready()


def through_tor(host, port, timeout):
    """A connection made by Tor. The site's name goes to Tor as text, so not even this PC looks it up."""
    s = socket.create_connection(("127.0.0.1", TOR["port"]), timeout)
    h = host.encode("idna")

    def read(n):
        b = b""
        while len(b) < n:
            x = s.recv(n - len(b))
            if not x:
                raise ConnectionError("Tor closed the connection.")
            b += x
        return b

    s.sendall(b"\x05\x01\x00")
    read(2)
    s.sendall(b"\x05\x01\x00\x03" + bytes([len(h)]) + h + port.to_bytes(2, "big"))
    r = read(4)
    if r[1]:
        s.close()
        raise ConnectionError(f"Tor could not reach {host} ({r[1]}).")
    read({1: 4, 4: 16}.get(r[3]) or read(1)[0])
    read(2)
    return s


class TorHTTP(http.client.HTTPConnection):
    def connect(s):
        s.sock = through_tor(s.host, s.port, s.timeout)


class TorHTTPS(http.client.HTTPSConnection):
    def connect(s):
        s.sock = ssl.create_default_context().wrap_socket(
            through_tor(s.host, s.port, s.timeout), server_hostname=s.host
        )


def TOR_WAY():
    class A(urllib.request.HTTPHandler):
        def http_open(s, r):
            return s.do_open(TorHTTP, r)

    class B(urllib.request.HTTPSHandler):
        def https_open(s, r):
            return s.do_open(TorHTTPS, r)

    return [urllib.request.ProxyHandler({}), A(), B()]
