"""Sets everything up on this PC: looks at the hardware, picks the models that fit, downloads and checks them.

    python setup.py             show the plan, ask, install
    python setup.py --plan      only show the plan
    python setup.py --yes       install without asking
    python setup.py --small     only chat and voice: no job model, pictures, videos, sounds
    python setup.py --check     only test that every download still exists
Run it again at any time: finished downloads are kept, broken ones continue where they stopped."""

import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile

PROGRAM = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(PROGRAM)
MODELS = os.path.join(HERE, "models")
ENGINES = os.path.join(HERE, "engines")
ENGINE_VERSION = "b13718"
RELEASE = f"https://github.com/ggml-org/llama.cpp/releases/download/{ENGINE_VERSION}/"
FFMPEG = "https://api.github.com/repos/BtbN/FFmpeg-Builds/releases?per_page=12"
GB = 1e9
PICTURES = "https://api.github.com/repos/leejet/stable-diffusion.cpp/releases/tags/master-1307-0a45f1e"
SOUND = "https://api.github.com/repos/0xShug0/audio.cpp/releases/tags/v0.9.9"
TOR_VERSION = "16.0.4"
TOR = f"https://archive.torproject.org/tor-package-archive/torbrowser/{TOR_VERSION}/"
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
    for part in () if small else ("pictures", "video", "sound"):  # each needs the one before it
        m = catalog["parts"][part]
        if not fits(m):
            break
        chosen[part] = m
        room -= m["gb"]
    if fits(catalog["parts"]["speech"]):
        chosen["speech"] = catalog["parts"]["speech"]
    if "main" not in chosen and "fast" in chosen:  # a small PC: one model does everything
        chosen["main"] = chosen.pop("fast")
    return chosen


def show(hw, chosen):
    print(f"\nThis PC:   {hw['gpu']}, {hw['vram']} GB graphics memory | {hw['ram']} GB memory | {hw['disk']} GB free")
    print(f"Engine:    llama.cpp {ENGINE_VERSION} for {hw['engine'].upper()}\n")
    what = {
        "main": "Answers",
        "fast": "Fast",
        "jobs": "Photo, video and data jobs",
        "voice": "Voice typing",
        "pictures": "Create pictures",
        "video": "Create videos",
        "sound": "Sounds and music for videos",
        "speech": "Speaking aloud",
    }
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
    folder = os.path.dirname(path)
    with ask_web(f"https://huggingface.co/api/models/{repo}/tree/main" + (f"/{folder}" if folder else "")) as r:
        entry = next((f for f in json.load(r) if f["path"] == path), None)
    if not entry:
        raise SystemExit(f"{path} is not in {repo} any more. Please report this.")
    download(f"https://huggingface.co/{repo}/resolve/main/{path}", target, (entry.get("lfs") or {}).get("oid"), path)


def model_folder(repo, folder, target):
    with ask_web(f"https://huggingface.co/api/models/{repo}/tree/main/{folder}") as r:
        files = [f["path"] for f in json.load(r) if f["type"] == "file"]
    os.makedirs(os.path.join(target, folder), exist_ok=True)
    for path in files:
        model_file(repo, path, os.path.join(target, *path.split("/")))


def release_file(release, *words):
    """(address, sha256) of the file of a GitHub release whose name holds all these patterns. Of a list, the newest that has it."""
    token = os.environ.get("GITHUB_TOKEN")
    with ask_web(release, {"Authorization": f"Bearer {token}"} if token else None) as r:
        found = json.load(r)
    files = [f for one in (found if isinstance(found, list) else [found]) for f in one["assets"]]
    fit = [f for f in files if all(re.search(w, f["name"], re.I) for w in words)]
    if not fit:
        raise SystemExit(f"Nothing fits {words} in {release}. There is: " + ", ".join(f["name"] for f in files))
    best = fit[0] if isinstance(found, list) else min(fit, key=lambda f: len(f["name"]))
    return best["browser_download_url"], (best.get("digest") or "").removeprefix("sha256:") or None


def unpack(archive, folder, only=None):
    os.makedirs(folder, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            base = os.path.basename(name)
            if base and (only is None or base in only):
                with z.open(name) as src, open(os.path.join(folder, base), "wb") as dst:
                    shutil.copyfileobj(src, dst)
    os.remove(archive)


def get(url, sha256, folder, label, only=None):
    f = os.path.join(HERE, os.path.basename(url))
    download(url, f, sha256, label)
    unpack(f, folder, only)


def get_engine(kind):
    folder = os.path.join(ENGINES, "chat")
    if os.path.exists(os.path.join(folder, "llama-server.exe")):
        return print("  have it    llama.cpp")
    name = {"cuda": "bin-win-cuda-12.4-x64", "vulkan": "bin-win-vulkan-x64", "cpu": "bin-win-cpu-x64"}[kind]
    if kind == "cuda":
        get(f"{RELEASE}cudart-llama-bin-win-cuda-12.4-x64.zip", None, folder, "NVIDIA files for llama.cpp")
    get(f"{RELEASE}llama-{ENGINE_VERSION}-{name}.zip", None, folder, "llama.cpp")


def picture_files(kind):
    way = {"cuda": "cuda", "vulkan": "vulkan", "cpu": "avx2|cpu"}[kind]
    files = [release_file(PICTURES, r"^sd-", "win", way, r"x64.*\.zip$")]
    if kind == "cuda":
        files.insert(0, release_file(PICTURES, "^cudart", r"\.zip$"))
    return files


def sound_files():
    return [release_file(SOUND, "windows", "vulkan", r"\.zip$")]


def get_pictures(kind):
    folder = os.path.join(ENGINES, "pictures")
    if os.path.exists(os.path.join(folder, "sd-cli.exe")):
        return print("  have it    stable-diffusion.cpp")
    for url, sha in picture_files(kind):
        get(url, sha, folder, "stable-diffusion.cpp")


def get_sound():
    folder = os.path.join(ENGINES, "sound")
    if os.path.exists(os.path.join(folder, "audiocpp_cli.exe")):
        return print("  have it    audio.cpp")
    for url, sha in sound_files():
        get(url, sha, folder, "audio.cpp (sounds and music)")


def tor_file():
    name = f"tor-expert-bundle-windows-x86_64-{TOR_VERSION}.tar.gz"
    with ask_web(TOR + "sha256sums-signed-build.txt") as r:
        sums = dict(reversed(x.split()) for x in r.read().decode().splitlines() if len(x.split()) == 2)
    return TOR + name, sums.get(name)


def get_tor():
    folder = os.path.join(ENGINES, "tor")
    if os.path.exists(os.path.join(folder, "tor", "tor.exe")):
        return print("  have it    Tor")
    url, sha = tor_file()
    f = os.path.join(HERE, "tor.tar.gz")
    download(url, f, sha, "Tor (private search)")
    with tarfile.open(f) as t:
        t.extractall(folder, filter="data")
    os.remove(f)


def ffmpeg_file():
    return release_file(FFMPEG, r"win64-lgpl(-[\d.]+)?\.zip$")


def get_ffmpeg():
    folder = os.path.join(ENGINES, "ffmpeg")
    if shutil.which("ffmpeg") and shutil.which("ffprobe") or os.path.exists(os.path.join(folder, "ffmpeg.exe")):
        return print("  have it    ffmpeg")
    url, sha = ffmpeg_file()
    get(url, sha, folder, "ffmpeg (sound and video)", {"ffmpeg.exe", "ffprobe.exe"})


def get_models(m):
    target = os.path.join(MODELS, *m["folder"].split("/")) if m.get("folder") else MODELS
    os.makedirs(target, exist_ok=True)
    if m.get("file"):
        for path in [m["file"], *m.get("more", [])]:
            model_file(m["repo"], path, os.path.join(target, path))
    if m.get("vision"):
        model_file(m["vision"]["repo"], m["vision"]["file"], os.path.join(target, m["vision"]["file"]))
    for f in m.get("files", []):
        model_file(f["repo"], f["file"], os.path.join(target, os.path.basename(f["file"])))
    for f in m.get("folders", []):
        model_folder(m["repo"], f, target)


def check(catalog):
    """Does every download still exist?"""
    bad = []

    def test(label, what):
        try:
            print("  ok        ", label, what() or "")
        except (Exception, SystemExit) as e:
            bad.append(label)
            print("  MISSING   ", label, e)

    def there(url):
        r = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "vidhat-ai"})
        urllib.request.urlopen(r, timeout=60).close()

    for kind, name in (("cuda", "cuda-12.4"), ("vulkan", "vulkan"), ("cpu", "cpu")):
        test(f"llama.cpp {kind}", lambda: there(f"{RELEASE}llama-{ENGINE_VERSION}-bin-win-{name}-x64.zip"))
        test(f"pictures {kind}", lambda: [os.path.basename(u) for u, _ in picture_files(kind)])
    test("sound", lambda: [os.path.basename(u) for u, _ in sound_files()])
    test("ffmpeg", lambda: os.path.basename(ffmpeg_file()[0]))
    test("tor", lambda: "with checksum" if tor_file()[1] else 1 / 0)
    for m in [m for role in ("main", "fast", "jobs", "voice") for m in catalog[role]] + list(catalog["parts"].values()):
        files = [(m["repo"], f) for f in [m.get("file"), *m.get("more", [])] if f]
        files += [(m["vision"]["repo"], m["vision"]["file"])] if m.get("vision") else []
        files += [(f["repo"], f["file"]) for f in m.get("files", [])]
        files += [(m["repo"], f + "/") for f in m.get("folders", [])]
        for repo, path in files:
            if path.endswith("/"):
                test(
                    f"{repo}/{path}",
                    lambda: ask_web(f"https://huggingface.co/api/models/{repo}/tree/main/{path[:-1]}").close(),
                )
            else:
                test(f"{repo}/{path}", lambda: there(f"https://huggingface.co/{repo}/resolve/main/{path}"))
    if bad:
        raise SystemExit(f"{len(bad)} missing: " + ", ".join(bad))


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
    with open(os.path.join(PROGRAM, "models.json"), encoding="utf-8") as f:
        catalog = json.load(f)
    if "--check" in sys.argv:
        return check(catalog)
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
    get_tor()
    if "pictures" in chosen:
        get_pictures(hw["engine"])
    if "sound" in chosen:
        get_sound()
    for m in chosen.values():
        get_models(m)
    write_ini(chosen)
    if not os.path.exists(os.path.join(HERE, "settings.json")):
        shutil.copy(os.path.join(HERE, "settings.example.json"), os.path.join(HERE, "settings.json"))
    print("\nReady. Start it with start.bat.")


if __name__ == "__main__":
    main()
