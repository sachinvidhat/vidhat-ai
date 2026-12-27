"""Settings of this installation: settings.json next to this file. Anything missing there uses the value below."""

import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULTS = {
    "country": "",  # makes answers fit where you live, for example "India"
    "ask": "always",  # the Yes/No box: "always" (every job, change and installation), "important" (only what is hard to undo), "never"
    "no_answer_means": "no",  # what counts when nobody answers the box: "no" or "yes"
    "seconds_to_answer": 120,
    "voice_names": "",  # names and places that voice typing should spell correctly
    "aliases": {},  # other names for a model, for programs that ask for them: {"old name": "main"}
    "gpu_lock": "",  # a file {"pid": 123} that another program writes while it needs the graphics card
    "job_python": "",  # Python that runs the job programs, if not the one of this folder
}
_values = dict(DEFAULTS)
try:
    with open(os.path.join(HERE, "settings.json"), encoding="utf-8-sig") as f:
        _values.update(json.load(f))
except FileNotFoundError:
    pass
except ValueError as e:
    print("settings.json is not valid and was ignored:", e, flush=True)


def get(name):
    return _values.get(name, DEFAULTS.get(name))


if os.name == "nt":  # the server has no window of its own, so nothing it starts may open one
    _start = subprocess.Popen.__init__

    def _quiet(self, *a, creationflags=0, **k):
        _start(self, *a, creationflags=creationflags | 0x08000000, **k)

    subprocess.Popen.__init__ = _quiet
if sys.stdout is None:
    sys.stdout = sys.stderr = open(
        os.path.join(HERE, "server.log"), "w", encoding="utf-8", buffering=1
    )  # started without a window
