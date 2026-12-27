"""Turns off only this folder's AI: its server and every program the server started."""

import json, os, subprocess, sys, time, urllib.request

if "--wait" in sys.argv:  # an update waits until the answer being written is finished (at most 10 minutes)
    for _ in range(200):
        try:
            if not json.load(urllib.request.urlopen("http://127.0.0.1:8090/busy", timeout=3)).get("busy"):
                break
        except Exception:
            break
        time.sleep(3)
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).lower()


def ask(command):
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + command],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return r.stdout.strip()


ps = json.loads(ask("Get-CimInstance Win32_Process | Select ProcessId,Name,CommandLine | ConvertTo-Json -Compress"))
server = ask("(Get-NetTCPConnection -LocalPort 8090 -State Listen -ErrorAction SilentlyContinue).OwningProcess").split()
line = lambda p: (p["CommandLine"] or "").lower()
mine = [
    p["ProcessId"]
    for p in ps
    if str(p["ProcessId"]) in server
    and line(p).rstrip(' "').endswith("start.py")
    or p["Name"].lower() in ("llama-server.exe", "sd-cli.exe", "audiocpp_cli.exe", "tor.exe")
    and here in line(p)
    or "talker.py" in line(p)
    and here in line(p)
]
for r in mine:
    subprocess.run(["taskkill", "/f", "/t", "/pid", str(r)], capture_output=True)
print("closed", len(mine))
