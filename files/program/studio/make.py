"""Makes a picture, films it, joins clips."""

import os
import random

import pc_tools
from studio.files import first
from studio.program import run


def picture(prompt, out, size=(1024, 1024), seed=None, step=print, what="Drawing"):
    seed = seed if seed is not None else random.randrange(1, 2**31)
    secs = run(
        [
            "--diffusion-model",
            first("z-image"),
            "--llm",
            first("qwen3-4b"),
            "--vae",
            first("ae.safetensors"),
            "-p",
            prompt,
            "--cfg-scale",
            "1",
            "--steps",
            "8",
            "-W",
            size[0],
            "-H",
            size[1],
            "-s",
            seed,
            "--offload-to-cpu",
            "--diffusion-fa",
            "--disable-image-metadata",
            "-o",
            out,
        ],
        step,
        what,
    )
    if not os.path.exists(out):
        raise RuntimeError("The picture program wrote no picture.")
    return seed, secs


def clip(prompt, still, out, size=(832, 480), frames=81, seed=None, step=print, what="Filming"):
    """A still picture comes to life: Wan 2.2 5B Turbo, four steps, 24 pictures a second."""
    raw = out + ".avi"
    quick = first("taew2_2")  # a small decoder: seconds instead of minutes, a little softer
    secs = run(
        [
            "-M",
            "vid_gen",
            "--diffusion-model",
            first("ti2v-5b"),
            "--t5xxl",
            first("umt5"),
            *(
                ["--tae", quick]
                if quick
                else ["--vae", first("wan2.2_vae"), "--vae-tiling", "--vae-tile-size", "256x256"]
            ),
            "-i",
            still,
            "-p",
            prompt,
            "--cfg-scale",
            "1",
            "--steps",
            "4",
            "--sampling-method",
            "euler",
            "--flow-shift",
            "5",
            "-W",
            size[0],
            "-H",
            size[1],
            "--video-frames",
            frames,
            "--fps",
            "24",
            "-s",
            seed or random.randrange(1, 2**31),
            "--offload-to-cpu",
            "--diffusion-fa",
            "-o",
            raw,
        ],
        step,
        what,
        7200,
    )
    if not os.path.exists(raw):
        raise RuntimeError("The video program wrote no video.")
    pc_tools.ff("-i", raw, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out)
    os.remove(raw)
    return secs


def join(parts, out):
    """Clips one after the other."""
    lst = out + ".txt"
    with open(lst, "w", encoding="utf-8") as f:
        f.write("".join(f"file '{p.replace(chr(92), '/')}'\n" for p in parts))
    try:
        pc_tools.ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out)
    finally:
        os.remove(lst)
