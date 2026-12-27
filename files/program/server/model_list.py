"""Which models there are and what each is used for."""

import os

import config
from server.paths import HERE


def presets():
    common, out, now = {}, {}, None
    for line in open(os.path.join(HERE, "models.ini"), encoding="utf-8"):
        line = line.strip()
        if line.startswith("["):
            name = line.strip("[]")
            now = common if name == "*" else out.setdefault(name, {})
        elif "=" in line and now is not None:
            k, v = line.split("=", 1)
            now[k.strip()] = v.strip()
    return {n: {**common, **o} for n, o in out.items()}


MODELS = presets()


DEFAULT = next((n for n, o in MODELS.items() if o.get("load-on-startup") == "true"), next(iter(MODELS)))


# The chat page shows a short list: Auto (the main model), Fast and the others. Each model has a role in models.ini: main, fast or jobs.
role = lambda r: next((n for n, o in MODELS.items() if r in o.get("role", "").split()), None)


SMART = role("main") or DEFAULT


JOBBER = role("jobs")


BIG = {
    n for n, o in MODELS.items() if os.path.exists(o.get("model", "")) and os.path.getsize(o["model"]) > 8e9
}  # not kept in memory when nobody chats


PAGE = {
    **({"Fast": role("fast")} if role("fast") not in (None, SMART) else {}),
    "Smart": SMART,
    **{o.get("name", n): n for n, o in MODELS.items() if n not in (SMART, role("fast"))},
}


BACK = {v: k for k, v in PAGE.items()}


ALIAS = {
    k: {"main": SMART, "fast": role("fast") or SMART, "jobs": JOBBER or SMART}.get(v, v)
    for k, v in config.get("aliases").items()
}


def choose(body):
    """Which model Auto uses. One place to change it."""
    return SMART
