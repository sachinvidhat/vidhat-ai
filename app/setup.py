"""Sets everything up on this PC: looks at the hardware, picks the models that fit, downloads and checks them.

    python setup.py             show the plan, ask, install
    python setup.py --plan      only show the plan
    python setup.py --yes       install without asking
    python setup.py --small     leave out the large model for photo, video and data jobs
Run it again at any time: finished downloads are kept, broken ones continue where they stopped."""

import ctypes
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models")
ENGINE = os.path.join(HERE, "engine")
TOOLS = os.path.join(HERE, "tools")
ENGINE_VERSION = "b13718"
RELEASE = f"https://github.com/ggml-org/llama.cpp/releases/download/{ENGINE_VERSION}/"
FFMPEG = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-lgpl.zip"
GB = 1e9
KEEP_FREE = 10  # GB that stay free on the disk whatever happens


# ---- The PC ----------------------------------------------------------------
def nvidia_gpu():
    """(name, memory in GB) of the largest NVIDIA card, or None."""
    exe = shutil.which("nvidia-smi") or r"C:\Windows\System32\nvidia-smi.exe"
    try:
        out = subprocess.run(
            [exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout
        cards = [line.rsplit(",", 1) for line in out.strip().splitlines() if "," in line]
        return max(((n.strip(), round(int(m) / 1024, 1)) for n, m in cards), key=lambda c: c[1], default=None)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def other_gpu():
    """(name, memory in GB) of the largest AMD or Intel card, from the Windows registry."""
    if os.name != "nt":
        return None
    import winreg

    best = None
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    for i in range(16):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{base}\\{i:04d}") as key:
                name = winreg.QueryValueEx(key, "DriverDesc")[0]
                size = winreg.QueryValueEx(key, "HardwareInformation.qwMemorySize")[0]
        except (OSError, FileNotFoundError):
            continue
        if isinstance(size, int) and (not best or size / 2**30 > best[1]):
            best = (name, round(size / 2**30, 1))
    return best


def memory_gb():
    if os.name != "nt":
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)

    class Status(ctypes.Structure):
        _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong)
            for n in ("total", "free", "page", "free_page", "virtual", "free_virtual", "extended")
        ]

    status = Status(size=ctypes.sizeof(Status))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return round(status.total / 2**30, 1)


def hardware():
    card = nvidia_gpu()
    engine = "cuda"
    if not card or card[1] < 3:
        card, engine = other_gpu(), "vulkan"
    if not card or card[1] < 3:  # built-in graphics: the processor is as fast
        card, engine = (card[0] if card else "none", 0), "cpu"
    return {
        "gpu": card[0],
        "vram": card[1],
        "engine": engine,
        "ram": memory_gb(),
        "disk": round(shutil.disk_usage(HERE).free / GB, 1),
        "cores": os.cpu_count() or 4,
    }


# ---- The choice ------------------------------------------------------------
def plan(hw, catalog, small=False):
    """{role: model}: for every role the best model that fits this PC."""
    chosen, room = {}, hw["disk"] - KEEP_FREE

    def fits(m):
        need = m["needs"]
        return (
            hw["vram"] + 0.3 >= need["vram"]
            and hw["ram"] + 1 >= need["ram"]
            and m["gb"] + need.get("free_after", 0) <= room
        )

    for role in ("main", "fast", "voice", "jobs"):
        if role == "jobs" and (small or chosen.get("main", {}).get("name") != "gemma-26b"):
            continue
        model = next((m for m in catalog[role] if fits(m)), None)
        if model:
            chosen[role] = model
            room -= model["gb"]
    if "main" not in chosen and "fast" in chosen:  # a small PC: one model does everything
        chosen["main"] = chosen.pop("fast")
    return chosen


def show(hw, chosen):
    print(f"\nThis PC:   {hw['gpu']}, {hw['vram']} GB graphics memory | {hw['ram']} GB memory | {hw['disk']} GB free")
    print(f"Engine:    llama.cpp {ENGINE_VERSION} for {hw['engine'].upper()}\n")
    what = {"main": "Answers", "fast": "Fast", "jobs": "Photo, video and data jobs", "voice": "Voice typing"}
    for role, m in chosen.items():
        print(f"  {what[role]:<27}{m['title']:<24}{m['gb']:>5.1f} GB")
    print(f"\nTo download: about {sum(m['gb'] for m in chosen.values()):.0f} GB\n")


# ---- Downloads -------------------------------------------------------------
def ask_web(url, headers=None):
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "vidhat-ai", **(headers or {})}), timeout=60
    )


def download(url, target, sha256=None, label=""):
    """Downloads to target. Continues a broken download and checks the finished file."""
    if os.path.exists(target):
        return print(f"  have it    {label or os.path.basename(target)}")
    part = target + ".part"
    for attempt in range(8):
        done = os.path.getsize(part) if os.path.exists(part) else 0
        try:
            with ask_web(url, {"Range": f"bytes={done}-"} if done else None) as r:
                if done and r.status != 206:
                    done = 0
                total = done + int(r.headers.get("Content-Length") or 0)
                shown = 0
                with open(part, "ab" if done else "wb") as f:
                    while block := r.read(1 << 20):
                        f.write(block)
                        done += len(block)
                        if time.time() - shown > 1:
                            shown = time.time()
                            print(
                                f"\r  {done / GB:6.2f} of {total / GB:.2f} GB   {label or os.path.basename(target)}   ",
                                end="",
                                flush=True,
                            )
            if done >= total:
                break
        except urllib.error.HTTPError as e:
            if e.code == 416:  # the part is already complete
                break
            if e.code in (401, 403, 404):
                raise SystemExit(f"\nNot available any more: {url} ({e.code}). Please report this.")
        except OSError as e:
            print(f"\n  connection lost ({e}), trying again")
        time.sleep(3 * (attempt + 1))
    else:
        raise SystemExit("\nThe download did not finish. Run the setup again to continue it.")
    if sha256:
        print(f"\r  checking   {label or os.path.basename(target)}" + " " * 30, end="", flush=True)
        h = hashlib.sha256()
        with open(part, "rb") as f:
            while block := f.read(1 << 22):
                h.update(block)
        if h.hexdigest() != sha256:
            os.remove(part)
            raise SystemExit(f"\n{os.path.basename(target)} arrived damaged and was removed. Run the setup again.")
    os.replace(part, target)
    print(f"\r  done       {label or os.path.basename(target)}" + " " * 30)


def model_file(repo, path, target):
    with ask_web(f"https://huggingface.co/api/models/{repo}/tree/main") as r:
        entry = next((f for f in json.load(r) if f["path"] == path), None)
    if not entry:
        raise SystemExit(f"{path} is not in {repo} any more. Please report this.")
    download(f"https://huggingface.co/{repo}/resolve/main/{path}", target, (entry.get("lfs") or {}).get("oid"), path)


def unpack(archive, folder, only=None):
    os.makedirs(folder, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            base = os.path.basename(name)
            if base and (only is None or base in only):
                with z.open(name) as src, open(os.path.join(folder, base), "wb") as dst:
                    shutil.copyfileobj(src, dst)
    os.remove(archive)


def get_engine(kind):
    if os.path.exists(os.path.join(ENGINE, "llama-server.exe")):
        return print("  have it    llama.cpp")
    names = {"cuda": ["bin-win-cuda-12.4-x64"], "vulkan": ["bin-win-vulkan-x64"], "cpu": ["bin-win-cpu-x64"]}[kind]
    for name in names:
        f = os.path.join(HERE, name + ".zip")
        download(f"{RELEASE}llama-{ENGINE_VERSION}-{name}.zip", f, label="llama.cpp")
        unpack(f, ENGINE)
    if kind == "cuda":
        f = os.path.join(HERE, "cudart.zip")
        download(f"{RELEASE}cudart-llama-bin-win-cuda-12.4-x64.zip", f, label="NVIDIA files for llama.cpp")
        unpack(f, ENGINE)


def get_ffmpeg():
    if shutil.which("ffmpeg") and shutil.which("ffprobe") or os.path.exists(os.path.join(TOOLS, "ffmpeg.exe")):
        return print("  have it    ffmpeg")
    f = os.path.join(HERE, "ffmpeg.zip")
    download(FFMPEG, f, label="ffmpeg (sound and video)")
    unpack(f, TOOLS, {"ffmpeg.exe", "ffprobe.exe"})


# ---- The model list --------------------------------------------------------
def write_ini(chosen):
    lines = ["; Written by setup.py. role: main = Auto, fast = Fast, jobs = photo, video and data jobs", "[*]"]
    lines += [
        "parallel = 1",
        "flash-attn = on",
        "cache-type-k = q8_0",
        "cache-type-v = q8_0",
        "jinja = true",
        "offline = true",
        "cache-ram = 2048",
        "ctx-checkpoints = 4",
    ]
    for role in ("main", "fast", "jobs"):
        m = chosen.get(role)
        if not m:
            continue
        lines += [
            "",
            f"[{m['name']}]",
            f"role = {role}",
            f"name = {m['title']}",
            f"about = {m['about']}",
            f"model = {os.path.join(MODELS, m['file'])}",
        ]
        if m.get("vision"):
            lines.append(f"mmproj = {os.path.join(MODELS, m['vision']['file'])}")
        lines += [f"{k} = {v}" for k, v in m["options"].items()] + (
            ["load-on-startup = true"] if role == "main" else []
        )
    target = os.path.join(HERE, "models.ini")
    if os.path.exists(target):
        shutil.copy(target, target + ".before")
    with open(target, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    with open(os.path.join(HERE, "models.json"), encoding="utf-8") as f:
        catalog = json.load(f)
    hw = hardware()
    chosen = plan(hw, catalog, "--small" in sys.argv)
    if not chosen.get("main"):
        raise SystemExit("This PC has too little memory or free disk space. Needed: 8 GB memory and 15 GB free.")
    show(hw, chosen)
    if "--plan" in sys.argv:
        return
    if "--yes" not in sys.argv and input("Install this? Enter = yes, n = no: ").strip().lower().startswith("n"):
        raise SystemExit("Nothing was installed.")
    os.makedirs(MODELS, exist_ok=True)
    print("Downloading. You can close this window and continue later.\n")
    get_engine(hw["engine"])
    get_ffmpeg()
    for m in chosen.values():
        for path in [m["file"], *m.get("more", [])]:
            model_file(m["repo"], path, os.path.join(MODELS, path))
        if m.get("vision"):
            model_file(m["vision"]["repo"], m["vision"]["file"], os.path.join(MODELS, m["vision"]["file"]))
    write_ini(chosen)
    if not os.path.exists(os.path.join(HERE, "settings.json")):
        shutil.copy(os.path.join(HERE, "settings.example.json"), os.path.join(HERE, "settings.json"))
    print("\nReady. Start it with start.bat.")


if __name__ == "__main__":
    main()
