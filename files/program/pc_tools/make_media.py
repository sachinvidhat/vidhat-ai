"""Makes sound files and narrated videos."""

import os
import shutil
import subprocess

from pc_tools.places import named, place


def voice(text, wav):
    t = wav + ".txt"
    open(t, "w", encoding="utf-8").write(text)
    q = lambda s: s.replace("'", "''")
    c = f"Add-Type -AssemblyName System.Speech; $t=[IO.File]::ReadAllText('{q(t)}'); $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $l=if($t -match '[\u0900-\u097f]'){{'hi*'}}else{{'en-IN'}}; $v=$s.GetInstalledVoices()|?{{$_.VoiceInfo.Culture.Name -like $l}}|select -First 1; if(-not $v -and $l -eq 'hi*'){{exit 3}}; if($v){{$s.SelectVoice($v.VoiceInfo.Name)}}; $s.SetOutputToWaveFile('{q(wav)}'); $s.Speak($t); $s.Dispose()"
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command", c], capture_output=True, text=True, creationflags=0x08000000
    )
    os.remove(t)
    if r.returncode == 3:
        raise ValueError(
            "No Hindi voice is installed in Windows. The user can add one in Settings, Time & language, Speech."
        )
    if r.returncode or not os.path.exists(wav):
        raise RuntimeError("Windows could not make the audio: " + r.stderr[-200:])


def ff(*x):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", *x],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=900,
        creationflags=0x08000000 if os.name == "nt" else 0,
    )
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])


def make_audio(a):
    p = named(a, ".mp3", "Audio")
    w = p + ".wav"
    try:
        voice(str(a.get("text", ""))[:20000], w)
        ff("-i", w, "-b:a", "160k", p)
    finally:
        os.path.exists(w) and os.remove(w)
    return f"Made {p}"


def make_video(a):
    """Narrated slides: one slide per line, 'title | words to speak | optional picture path'."""
    import tempfile

    S = [[c.strip() for c in l.split("|")] + ["", ""] for l in str(a.get("slides", "")).split("\n") if l.strip()][:40]
    p = named(a, ".mp4", "Video")
    if not S:
        raise ValueError("No slides given.")
    font = next(
        (
            f
            for f in (
                r"C:\Windows\Fonts\Nirmala.ttc",
                r"C:\Windows\Fonts\segoeui.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            )
            if os.path.exists(f)
        ),
        None,
    )
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(font, os.path.join(d, "f.ttf"))
        here = os.getcwd()
        parts = []
        for i, s in enumerate(S):
            words = s[0].split()
            lines, cur = [], ""
            for x in words:
                if len(cur) + len(x) > 34:
                    lines.append(cur)
                    cur = ""
                cur = (cur + " " + x).strip()
            open(os.path.join(d, f"{i}.txt"), "w", encoding="utf-8").write("\n".join(lines + [cur]))
            w = os.path.join(d, f"{i}.wav")
            if s[1]:
                voice(s[1], w)
            else:
                ff("-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", "4", w)
            pic = place(s[2]) if s[2] else None
            o = os.path.join(d, f"{i}.mp4")
            draw = (
                f"drawtext=fontfile=f.ttf:textfile={i}.txt:fontcolor=white:fontsize=64:line_spacing=18:x=(w-text_w)/2:y="
                + ("h-text_h-80:box=1:boxcolor=black@0.55:boxborderw=24" if pic else "(h-text_h)/2")
            )
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                *(["-loop", "1", "-i", pic] if pic else ["-f", "lavfi", "-i", "color=0x16324f:s=1920x1080:r=25"]),
                "-i",
                w,
                "-vf",
                "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080," + draw,
                "-r",
                "25",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-ar",
                "44100",
                "-af",
                "apad=pad_dur=0.6",
                "-shortest",
                o,
            ]
            if not s[1]:
                cmd[cmd.index("-af") : cmd.index("-af") + 2] = []
            r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
            if r.returncode:
                raise RuntimeError(r.stderr[-300:])
            parts.append(f"file '{i}.mp4'")
        open(os.path.join(d, "l.txt"), "w").write("\n".join(parts))
        ff("-f", "concat", "-safe", "0", "-i", os.path.join(d, "l.txt"), "-c", "copy", p)
    return f"Made {p}"
