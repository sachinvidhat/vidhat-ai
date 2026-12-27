"""Folders and protected places."""

import os
import re

import config

HERE = config.HERE
OUT = os.path.join(os.path.dirname(HERE), "AI files")
BACK = os.path.join(OUT, "Backups")
# Nothing is blocked. These only ask first, because they can hold passwords, keys or signed-in sessions.
SECRET = re.compile(
    r"(\\|/)(\.ssh|\.aws|\.gnupg|\.azure|\.kube|\.claude|\.telegram|\.config|user data|firefox|credentials|protect|vault)((\\|/)|$)|(\\|/)(\.env[^\\/]*|id_[a-z0-9]+|\.npmrc|\.netrc|\.git-credentials|login data|cookies|web data|key4\.db|logins\.json|[^\\/]*(password|passwd|secret|token|api.?key|credential|search key)[^\\/]*)$|\.(pem|key|pfx|p12|kdbx|ppk)$",
    re.I,
)
SYSTEM = re.compile(
    r"\b(winreg|reg(\.exe)? (add|delete|import)|set-itemproperty|remove-itemproperty|new-service|set-service|stop-service|sc(\.exe)? (config|delete)|schtasks|register-scheduledtask|netsh|bcdedit|diskpart|format-volume|shutdown|restart-computer|stop-computer|set-executionpolicy|net (user|localgroup)|uninstall|winget (install|uninstall)|msiexec|takeown|icacls|setx|cipher)\b|\bformat\s+[a-z]:",
    re.I,
)
OUTSIDE = re.compile(r"[a-z]:[\\/]|expanduser|path\.home|userprofile|onedrive|~[\\/]|\$home|\$env:", re.I)
NAMES = {
    "desktop": "Desktop",
    "documents": "Personal",
    "downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
    "pictures": "My Pictures",
    "music": "My Music",
    "videos": "My Video",
}
