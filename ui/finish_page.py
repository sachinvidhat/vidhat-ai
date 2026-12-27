"""Puts the built page into files/app: strict privacy rules for the browser, our extra buttons, no offline cache."""
import re, shutil, sys
src, dst, keep = sys.argv[1:4]
shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst, ignore=shutil.ignore_patterns("apple-splash-*"))
p = dst + "/index.html"; t = open(p, encoding="utf-8").read()
t = re.sub(r'\s*<link rel="apple-touch-startup-image"[^>]*>', "", t)
csp = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' http://127.0.0.1:8091 data: blob:; worker-src 'self' blob:; frame-src 'self' data: blob:; object-src 'none'; base-uri 'self'; form-action 'self'"
t = re.sub(r"(<meta charset=[^>]+>)", rf'\1\n<meta http-equiv="Content-Security-Policy" content="{csp}">\n<meta name="referrer" content="no-referrer">\n<script src="/private.js"></script><script src="/ask.js"></script>', t, count=1)
t = t.replace("</body>", '<script src="/extras.js" defer></script></body>', 1); assert "extras.js" in t
open(p, "w", encoding="utf-8").write(t)
for f in ("extras.js", "private.js", "sw.js", "service-worker.js"): shutil.copy(f"{keep}/{f}", dst)
