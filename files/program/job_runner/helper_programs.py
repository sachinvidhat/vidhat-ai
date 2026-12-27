"""Ready-made picture tools that job programs can import."""

import os

from job_runner.settings import EXTRA, RECIPES

HELPERS = '''"""Small helpers for jobs. The models are fetched once and then run on this PC."""
import cv2, numpy as np, os, sys, urllib.request
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program"))
from documents import document, render as page
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); URL = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/inpainting_lama/inpainting_lama_2025jan.onnx"
def read(p):
    im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
    if im is None: raise ValueError("Cannot open the picture " + p)
    return im
def save(p, im, quality=95):
    e = os.path.splitext(p)[1] or ".jpg"; ok, b = cv2.imencode(e, im, [cv2.IMWRITE_JPEG_QUALITY, quality] if e.lower() in (".jpg", ".jpeg") else []); b.tofile(p); print("saved", p, im.shape[1], "x", im.shape[0])
def develop(im, light=0.0, contrast=0.0, warmth=0.0, tint=0.0, colour=0.0, sharpen=0.0, shadows=0.0, highlights=0.0):
    """Photo sliders, each from -1 to 1, 0 changes nothing. light: brighter; warmth: yellow (+) or blue (-); tint: pink (+) or green (-); shadows: open dark parts; highlights: minus calms bright parts. Smooth and free of halos."""
    x = (im.astype(np.float32) / 255) ** 2.2; g = np.array([2 ** (-warmth * .9 - tint * .1), 2 ** (-tint * .5), 2 ** (warmth * .5 + tint * .15)], np.float32); g /= (g * np.array([.07, .72, .21])).sum(); x = np.clip(x * g, 0, 4) ** (1 / 2.2)
    y = (x * np.array([.114, .587, .299], np.float32)).sum(2); t = np.clip(y, 1e-4, 1) ** (2 ** (-light * 1.3)); base = cv2.GaussianBlur(t, (0, 0), max(im.shape[:2]) / 60)
    t = t + shadows * .45 * np.clip(1 - base * 2, 0, 1) * (t + .03) * (1 - t) + highlights * .5 * np.clip(base * 2 - 1, 0, 1) * (1 - t + .15) * t; t = np.clip(t, 0, 1); t = t + contrast * .9 * (t - .45) * t * (1 - t) * 2; k = np.clip(t / np.maximum(y, .02), 0, 6)[:, :, None]; o = x * k
    m = (o * np.array([.114, .587, .299], np.float32)).sum(2, keepdims=True); o = m + (o - m) * (1 + colour * .7) * np.where(k > 1.6, .92, 1.0); over = np.maximum(o.max(2, keepdims=True) - 1, 0); o = o - over * .8 * (o - m) / np.maximum(o.max(2, keepdims=True) - m, 1e-3) * (over > 0)
    o = np.clip(o * 255, 0, 255)
    if sharpen > 0: l = cv2.GaussianBlur(o, (0, 0), max(1.0, max(im.shape[:2]) / 1600)); o = np.clip(o + (o - l) * sharpen * 1.2, 0, 255)
    return o.astype(np.uint8)
def suggest(im):
    """A careful starting point for develop(), measured from the parts that should be neutral. Returns the slider values."""
    s = cv2.resize(im, (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; l = s.mean(2); best = {}
    y = lambda q: (q * np.array([.114, .587, .299])).sum(2)
    def cost(w, t):
        q = develop((s * 255).astype(np.uint8), warmth=w, tint=t).astype(np.float32) / 255; b = y(q); sat = (q.max(2) - q.min(2)) / np.maximum(q.max(2), .05); use = (b > np.percentile(b, 60)) & (b < .97); v = np.sort(sat[use]); return v[:max(20, len(v) // 4)].mean() + .04 * (abs(w) + abs(t))
    w, t = min(((a, c) for a in np.arange(-1, 1.01, .1) for c in np.arange(-.4, .41, .1)), key=lambda p: cost(*p)); v = dict(warmth=round(float(w) * .65, 2), tint=round(float(t) * .6, 2)); mid = float(np.median(y(develop(im[::4, ::4], **v).astype(np.float32) / 255))); m = float(y(develop(im[::4, ::4], **v).astype(np.float32) / 255).mean())
    v["light"] = round(float(np.clip(np.log2(np.log(max(m, .02)) / np.log(.45)) / 1.5, -.4, .7)), 2); v["contrast"] = .15; v["shadows"] = .15; v["sharpen"] = .2; return v
def crop_to(im, w, h, x=0.5, y=0.5):
    """Cuts to the shape w:h around the point x, y (0 to 1), then sizes it to w x h."""
    H, W = im.shape[:2]; k = min(W / w, H / h); cw, ch = int(w * k), int(h * k); a = int(np.clip(x * W - cw / 2, 0, W - cw)); b = int(np.clip(y * H - ch / 2, 0, H - ch)); return cv2.resize(im[b:b + ch, a:a + cw], (w, h), interpolation=cv2.INTER_AREA if k > 1 else cv2.INTER_CUBIC)
def straighten(im, degrees):
    """Turns the picture (plus is anticlockwise) and cuts off the empty corners."""
    H, W = im.shape[:2]; a = abs(np.radians(degrees)); M = cv2.getRotationMatrix2D((W / 2, H / 2), degrees, 1); o = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC); k = min(W / (W * np.cos(a) + H * np.sin(a)), H / (W * np.sin(a) + H * np.cos(a))); w, h = int(W * k), int(H * k); return o[(H - h) // 2:(H + h) // 2, (W - w) // 2:(W + w) // 2]
def tilt(im):
    """Degrees to pass to straighten(), from the long straight lines. 0 if unsure."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); s = 900 / max(g.shape); g = cv2.resize(g, None, fx=s, fy=s); L = cv2.HoughLinesP(cv2.Canny(g, 60, 160), 1, np.pi / 720, 90, minLineLength=150, maxLineGap=8); A = []
    for l in (L.reshape(-1, 4) if L is not None else []): d = np.degrees(np.arctan2(l[3] - l[1], l[2] - l[0])); d = (d + 45) % 90 - 45; A += [d] * int(np.hypot(l[2] - l[0], l[3] - l[1]) // 50)
    A = [d for d in A if abs(d) < 12]; return round(float(np.median(A)), 1) if len(A) > 8 and np.std(A) < 2 else 0.0
def sheet(path, *pictures):
    """Versions side by side in one picture, numbered, so that the best can be chosen by eye."""
    P = [cv2.resize(p, (int(p.shape[1] * 620 / p.shape[0]), 620), interpolation=cv2.INTER_AREA) for p in pictures]; [cv2.putText(p, str(i), (12, 50), 0, 1.6, (0, 255, 255), 4) for i, p in enumerate(P, 1)]; save(path, np.hstack(P))
_S = {}
def _mask(im, name):
    from rembg import new_session, remove
    from PIL import Image
    if name not in _S: _S[name] = new_session(name, providers=["CPUExecutionProvider"])
    return np.array(remove(Image.fromarray(im[:, :, ::-1]), session=_S[name], only_mask=True))
def cutout(im): return _mask(im, "isnet-general-use")
def person_mask(im, box):
    """The person inside the box. The rest of the picture stays out of it."""
    x0, y0, x1, y1 = [int(v) for v in box]; H, W = im.shape[:2]; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1); m = np.zeros((H, W), np.uint8); m[y0:y1, x0:x1] = _mask(im[y0:y1, x0:x1], "u2net_human_seg"); return (m > 100).astype(np.uint8) * 255
def object_mask(im, box):
    """The thing inside the box [x0,y0,x1,y1] (real pixels, drawn tightly around it), as a 0-255 mask."""
    x0, y0, x1, y1 = [int(v) for v in box]; H, W = im.shape[:2]; s = min(1, 500 / max(H, W)); q = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); h, w = q.shape[:2]; m = np.full((h, w), cv2.GC_BGD, np.uint8); a, b, c, d = [int(v * s) for v in (x0, y0, x1, y1)]; m[b:d, a:c] = cv2.GC_PR_BGD
    e = np.zeros((h, w), np.uint8); cv2.ellipse(e, ((a + c) // 2, (b + d) // 2), ((c - a) // 2, (d - b) // 2), 0, 0, 360, 1, -1); m[(e > 0) & (m != cv2.GC_BGD)] = cv2.GC_PR_FGD; cv2.grabCut(q, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    r = ((m == 1) | (m == 3)).astype(np.uint8) * 255; r = cv2.morphologyEx(r, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); n, L, S, _ = cv2.connectedComponentsWithStats(r); r = (L == 1 + np.argmax(S[1:, 4])).astype(np.uint8) * 255 if n > 1 else r; return (cv2.resize(r, (W, H), interpolation=cv2.INTER_LINEAR) > 127).astype(np.uint8) * 255
def remove_area(im, mask, grow=0.012):
    """Fills the marked area. Everything outside it keeps its exact pixels."""
    H, W = im.shape[:2]; k = max(3, int(max(H, W) * grow)) | 1; m = cv2.dilate((mask > (100 if mask.max() > 1 else 0)).astype(np.uint8) * 255, np.ones((k, k), np.uint8)); ys, xs = np.where(m > 0)
    if not len(xs): print("the mask is empty, nothing removed"); return im
    f = os.path.join(HERE, "models", "lama.onnx")
    if not os.path.exists(f): urllib.request.urlretrieve(URL, f + ".part"); os.replace(f + ".part", f)
    if "lama" not in _S:
        import onnxruntime as ort; o = ort.SessionOptions(); o.log_severity_level = 3; o.intra_op_num_threads = 4; o.add_session_config_entry("session.intra_op.allow_spinning", "0"); _S["lama"] = ort.InferenceSession(f, o, providers=["CPUExecutionProvider"])
    bw, bh = xs.max() - xs.min(), ys.max() - ys.min(); s = int(min(max(bw, bh) * 1.7 + 64, max(H, W))); cx, cy = (xs.max() + xs.min()) // 2, (ys.max() + ys.min()) // 2; w, h = min(s, W), min(s, H); x = int(np.clip(cx - w // 2, 0, W - w)); y = int(np.clip(cy - h // 2, 0, H - h)); a, b = im[y:y + h, x:x + w], m[y:y + h, x:x + w]
    pic = cv2.dnn.blobFromImage(cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA), 1 / 255.0, (512, 512), swapRB=False); hole = cv2.dnn.blobFromImage((cv2.resize(b, (512, 512), interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8), 1.0, (512, 512)); r = _S["lama"].run(None, {"image": pic, "mask": hole})[0][0].transpose(1, 2, 0); r = r * 255 if r.max() <= 2 else r
    r = cv2.resize(np.clip(r, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_CUBIC); soft = (cv2.GaussianBlur(b, (0, 0), max(1, k / 4)).astype(np.float32) / 255)[:, :, None]; soft = np.maximum(soft, (b[:, :, None] > 0) * 1.0); o = im.copy(); o[y:y + h, x:x + w] = np.clip(r * soft + a * (1 - soft), 0, 255).astype(np.uint8); return o
'''


VIEW = """import sys, json, base64, os, cv2, numpy as np
out = []
for p in json.loads(sys.stdin.read()):
    try:
        if p.lower().endswith(".pdf"):
            import pypdfium2; d = pypdfium2.PdfDocument(p); T = [np.array(d[i].render(scale=1.5).to_pil().convert("RGB"))[:, :, ::-1] for i in range(min(3, len(d)))]; h = min(t.shape[0] for t in T); im = np.hstack([t[:h] for t in T]); note = f"PDF, {len(d)} page(s)"
        elif os.path.splitext(p)[1].lower() in (".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".gif"):
            v = cv2.VideoCapture(p); n = int(v.get(7)); fps = v.get(5) or 25; T = []
            for k in range(6):
                v.set(1, int(n * (k + .5) / 6)); ok, f = v.read()
                if ok: f = cv2.resize(f, (int(f.shape[1] * 420 / f.shape[0]), 420), interpolation=cv2.INTER_AREA); T.append(f)
            W = int(v.get(3)); H = int(v.get(4)); im = np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T) - len(T) % 3 or len(T), 3)]); note = f"video {W} x {H}, {n / fps:.1f} s, {fps:.0f} fps; 6 frames in order"
        else:
            im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR); H, W = im.shape[:2]; g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); b = im.reshape(-1, 3).mean(0); note = f"real size {W} x {H}; brightness {g.mean():.0f} of 255, darkest 2% below {np.percentile(g, 2):.0f}, brightest 2% above {np.percentile(g, 98):.0f}, blown out {100 * (g > 252).mean():.1f}%; average red {b[2]:.0f} green {b[1]:.0f} blue {b[0]:.0f}; sharpness {cv2.Laplacian(g, cv2.CV_64F).var():.0f}"
        s = min(1, 768 / max(im.shape[:2])); v = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im; note += f"; shown at {v.shape[1]} x {v.shape[0]}"
        out.append([p, note, base64.b64encode(cv2.imencode(".jpg", v, [1, 88])[1]).decode()])
    except Exception as e: out.append([p, "cannot be shown: " + str(e), ""])
print(json.dumps(out))
"""


def setup():
    os.makedirs(EXTRA, exist_ok=True)
    os.makedirs(RECIPES, exist_ok=True)
    for n, t in (("helpers.py", HELPERS), ("_view.py", VIEW)):
        p = os.path.join(EXTRA, n)
        if not os.path.exists(p) or open(p, encoding="utf-8").read() != t:
            open(p, "w", encoding="utf-8").write(t)
