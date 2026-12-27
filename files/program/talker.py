"""Turns text into speech on this PC (Supertonic 3, Hindi and English). Started by the server; talks only to it."""

import http.server, io, json, os, sys, threading, wave

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "engines", "voice"))
port, key = int(sys.argv[1]), sys.argv[2]
os.environ.update(HF_HUB_OFFLINE="1", SUPERTONIC_CACHE_DIR=os.path.join(HERE, "models", "voice"))  # never online
import numpy as np
from supertonic import TTS

T = TTS(auto_download=False, intra_op_num_threads=2)
V = {}
L = threading.Lock()


class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a):
        pass

    def do_GET(s):
        s.send_response(200)
        s.send_header("Content-Length", "2")
        s.end_headers()
        s.wfile.write(b"ok")

    def do_POST(s):
        d = json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if s.headers.get("X-Key") != key:
            s.send_response(403)
            s.end_headers()
            return
        try:
            with L:
                n = d.get("voice") or "F1"
                V[n] = V.get(n) or T.get_voice_style(voice_name=n)
                w, _ = T.synthesize(
                    text=d["text"],
                    voice_style=V[n],
                    lang=d.get("lang") or "en",
                    total_steps=int(d.get("steps") or 5),
                    speed=float(d.get("speed") or 1.08),
                )
            b = io.BytesIO()
            f = wave.open(b, "wb")
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(T.sample_rate)
            f.writeframes((np.clip(np.asarray(w).reshape(-1), -1, 1) * 32767).astype("<i2").tobytes())
            f.close()
            r = b.getvalue()
            s.send_response(200)
        except Exception as e:
            r = str(e).encode()
            s.send_response(500)
        s.send_header("Content-Length", str(len(r)))
        s.end_headers()
        s.wfile.write(r)


http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
