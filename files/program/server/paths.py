"""Where things are, and the address of the page."""

import os
import secrets

import config

HERE = config.HERE
APP = os.path.join(HERE, "program", "app")
PORT = 8090
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ENGINE = os.environ.get("AI_ENGINE") or os.path.join(
    HERE, "engines", "chat", "llama-server.exe" if os.name == "nt" else "llama-server"
)
LOCK = os.environ.get("AI_GPU_LOCK") or config.get("gpu_lock")
KEY = secrets.token_hex(16)  # KEY: only this program can talk to the engine
