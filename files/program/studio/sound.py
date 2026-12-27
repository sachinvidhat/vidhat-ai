"""Sounds and music for videos, made on this PC (Stable Audio 3 small through audio.cpp)."""

import os
import re
import subprocess

import config
import pc_tools

FOLDER = os.path.join(config.HERE, "models", "sound")
PROGRAM = os.environ.get("AI_SOUND") or os.path.join(
    config.HERE, "engines", "sound", "audiocpp_cli.exe" if os.name == "nt" else "audiocpp_cli"
)
LOUDNESS = {"voice": -15, "sound": -19, "music": -25}  # LUFS


def model(kind):
    name = {"sound": "small-sfx", "music": "small-music"}[kind]
    files = os.listdir(FOLDER) if os.path.isdir(FOLDER) else []
    return next((os.path.join(FOLDER, f) for f in files if name in f and f.endswith(".gguf")), "")


def ready(kind="sound"):
    return os.path.exists(PROGRAM) and bool(model(kind))


def make(kind, text, seconds, out):
    """kind: "sound" for what is heard in the scene, "music" for music."""
    for way in ("vulkan", "cpu"):  # the graphics card first, the processor if it is full
        r = subprocess.run(
            [PROGRAM, "--task", "gen", "--family", "stable_audio", "--model", model(kind), "--backend", way]
            + ["--text", text[:600], "--duration-seconds", str(round(seconds, 1)), "--out", out],
            cwd=os.path.dirname(PROGRAM),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=900,
        )
        if r.returncode == 0 and os.path.exists(out):
            return out
    raise RuntimeError("The sound could not be made: " + r.stderr.decode("utf-8", "replace").strip()[-300:])


def length(path):
    r = subprocess.run(["ffmpeg", "-i", path], capture_output=True, stdin=subprocess.DEVNULL).stderr.decode(
        "utf-8", "replace"
    )
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0


def add(video, tracks, out):
    """Puts the tracks {"voice" | "sound" | "music": file} under the video. A longer voice holds the last picture."""
    names = list(tracks)
    seconds = max(length(video), length(tracks["voice"]) + 0.4 if "voice" in tracks else 0)
    inputs = ["-i", video]
    parts = [f"[0:v]tpad=stop_mode=clone:stop_duration={seconds:.2f}[v]"]
    for i, k in enumerate(names, 1):
        inputs += ["-i", tracks[k]]
        level = LOUDNESS[k] - (5 if "voice" in tracks and k != "voice" else 0)
        parts.append(
            f"[{i}:a]loudnorm=I={level}:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo,apad[a{i}]"
        )
    mix = "".join(f"[a{i}]" for i in range(1, len(names) + 1))
    parts.append(f"{mix}amix=inputs={len(names)}:normalize=0,alimiter=limit=0.95[a]")
    pc_tools.ff(
        *inputs,
        *["-filter_complex", ";".join(parts), "-map", "[v]", "-map", "[a]", "-t", f"{seconds:.2f}"],
        *["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"],
        *["-movflags", "+faststart", out],
    )
