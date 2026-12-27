"""Lists and shows files of a job."""

import json
import os

from job_runner.process import sh
from job_runner.settings import EXTRA, PY


def brief(x):
    """A tool's form with short explanations: long ones cost reading time at every step."""
    if isinstance(x, dict):
        return {
            k: v[:90] if k == "description" and isinstance(v, str) else brief(v)
            for k, v in x.items()
            if k not in ("$schema", "title", "examples")
        }
    return [brief(v) for v in x] if isinstance(x, list) else x


def cut(t, n=5000):
    return t if len(t) < n else t[: n // 3] + "\n[...]\n" + t[-n * 2 // 3 :]


def listing(d):
    r = []
    for b, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(b, f)
            if not f.startswith("step") and f != "what it did.txt":
                r.append((os.path.relpath(p, d), os.path.getsize(p), os.path.getmtime(p)))
    return sorted(r)


def packages(folder):
    _, o, _ = sh(
        [
            PY,
            "-c",
            "import importlib.util as u;print(', '.join(n for n in 'numpy cv2 PIL skimage scipy rembg onnxruntime pandas matplotlib openpyxl docx pptx pypdf reportlab bs4 requests moviepy librosa sklearn pysubs2 faster_whisper'.split() if u.find_spec(n)))",
        ],
        folder,
        wait=60,
    )
    return o.strip() or "only the standard library"


def show(files, folder):
    P = [f if os.path.isabs(f) else os.path.join(folder, f) for f in files][:4]
    c, o, e = sh([PY, os.path.join(EXTRA, "_view.py")], folder, json.dumps(P), 120)
    try:
        return json.loads(o.strip().splitlines()[-1])
    except Exception:
        return [[P[0] if P else "", "cannot be shown: " + cut(e, 400), ""]]


def pictures(V):
    out = []
    for p, note, b in V:
        out.append({"type": "text", "text": f"{os.path.basename(p)}: {note}"})
        if b:
            out.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}})
    return out
