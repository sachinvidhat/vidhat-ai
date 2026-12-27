"""Reads and writes small files."""

import json
import os
import re
import urllib.request

import websearch
from abilities.settings import SWITCHES


def read(path, default=""):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return f.read()
    except OSError:
        return default


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".new", path)


def load(path):
    try:
        return json.loads(read(path) or "{}")
    except ValueError:
        raise ValueError(f"{os.path.basename(path)} is not valid JSON. Please correct it.")


def on(kind):
    return load(SWITCHES).get(kind, True) is not False


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")[:60]


def fetch(url, limit=80_000_000):
    websearch.gate()
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "local-assistant", "Accept": "*/*"}), timeout=60
    ) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("That download is too large for a skill.")
    return data
