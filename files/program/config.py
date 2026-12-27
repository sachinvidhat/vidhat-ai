"""Settings of this installation: settings.json in the folder 'files'. Anything missing there uses the value below."""

import json, os, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULTS = {
    "country": "",  # makes answers fit where you live, for example "India"
    "ask": "always",  # the Yes/No box: "always" (every job, change and installation), "important" (only what is hard to undo), "never"
    "no_answer_means": "no",  # what counts when nobody answers the box: "no" or "yes"
    "seconds_to_answer": 120,
    "voice": "F1",  # the voice of Live: F1 to F5 or M1 to M5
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


class Text(str):
    """A text with places like {now} to fill in. Other braces are left alone, so the files can be edited freely."""

    def format(s, **k):
        t = str(s)
        for a, b in k.items():
            t = t.replace("{" + a + "}", str(b))
        return t


def instructions(name):
    """What the models are told. One text file each in the folder 'instructions'; a change counts after a restart."""
    with open(os.path.join(HERE, "instructions", name + ".txt"), encoding="utf-8-sig") as f:
        return Text(f.read().strip())


def get(name):
    return _values.get(name, DEFAULTS.get(name))


if os.name == "nt":  # the server has no window of its own, so nothing it starts may open one
    _start = subprocess.Popen.__init__

    def _quiet(self, *a, creationflags=0, **k):
        _start(self, *a, creationflags=creationflags | 0x08000000, **k)

    subprocess.Popen.__init__ = _quiet
os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
os.environ["PATH"] = (
    os.path.join(HERE, "engines", "ffmpeg") + os.pathsep + os.environ.get("PATH", "")
)  # if setup.py put it there
if sys.stdout is None:
    sys.stdout = sys.stderr = open(
        os.path.join(HERE, "logs", "server.log"), "w", encoding="utf-8", buffering=1
    )  # started without a window
