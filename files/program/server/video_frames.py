"""Turns an attached video into pictures the model can see."""

import base64
import os
import shutil
import subprocess
import tempfile


def frames(data, count):
    ff, fp = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ff:
        raise ValueError("Videos need ffmpeg, which was not found.")
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "v")
        open(src, "wb").write(base64.b64decode(data.split(",", 1)[-1]))
        try:
            secs = float(
                subprocess.run(
                    [fp, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                    capture_output=True,
                    text=True,
                    timeout=60,
                ).stdout.strip()
            )
        except Exception:
            secs = 10.0
        subprocess.run(
            [
                ff,
                "-v",
                "error",
                "-i",
                src,
                "-vf",
                f"fps={count / max(secs, .5)},scale='min(640,iw)':-2",
                "-frames:v",
                str(count),
                "-q:v",
                "4",
                os.path.join(d, "f%03d.jpg"),
            ],
            timeout=300,
            stdin=subprocess.DEVNULL,
        )
        pics = [
            base64.b64encode(open(os.path.join(d, f), "rb").read()).decode()
            for f in sorted(os.listdir(d))
            if f.endswith(".jpg")
        ]
    if not pics:
        raise ValueError("That video could not be read.")
    return [
        {
            "type": "text",
            "text": f"A {secs:.0f}-second video, shown as {len(pics)} pictures in order, about {secs / len(pics):.1f} seconds apart. There is no sound.",
        }
    ] + [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + p}} for p in pics]
