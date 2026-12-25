"""Fast software view for judging motion: shaded mesh or stick figure, ground grid, planar shadow. ~20-60 ms per frame, no GPU.
Not a beauty renderer; Cycles videos come from render_clips.py."""
import os, subprocess, ctypes
os.environ.setdefault("OMP_NUM_THREADS", "2"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); SO = os.path.join(os.environ.get("BS_ANIM_TMP", "/tmp/bs_anim"), "fastview.so"); os.makedirs(os.path.dirname(SO), exist_ok=True)
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(HERE + "/fastview.c"): subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", SO + ".n", HERE + "/fastview.c", "-lm"]); os.replace(SO + ".n", SO)
_l = ctypes.CDLL(SO); _p = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

class Cam:
    def __init__(self, eye, at, fov=30, W=360, H=400, ss=2):
        self.eye = np.array(eye, float); f = nz(np.array(at, float) - self.eye); r = nz(np.cross(f, [0, 0, 1.])); u = np.cross(r, f); self.M = np.stack([r, -u, f]); self.W, self.H, self.ss = W, H, ss; self.k = H * ss / 2 / np.tan(np.radians(fov / 2))
    def proj(self, P): q = (P - self.eye) @ self.M.T; z = np.maximum(q[:, 2], 1e-3); return np.stack([q[:, 0] / z * self.k + self.W * self.ss / 2, q[:, 1] / z * self.k + self.H * self.ss / 2, q[:, 2]], 1)

def _draw(cam, V, C, T, img, zb, shadow=0, dark=.55):
    P = np.ascontiguousarray(cam.proj(V), np.float32); C = np.ascontiguousarray(C, np.float32); T = np.ascontiguousarray(T, np.int32)
    _l.tris(_p(P, ctypes.c_float), _p(C, ctypes.c_float), _p(T, ctypes.c_int), len(T), _p(img, ctypes.c_float), _p(zb, ctypes.c_float), img.shape[1], img.shape[0], shadow, ctypes.c_float(dark))

def floor(cam, shift=0., n=6):
    """checker floor of 0.5 m tiles; shift moves it along +Y (treadmill), so slipping feet are visible"""
    s = .5; ix, iy = np.meshgrid(np.arange(-n, n), np.arange(-n - 2, n + 2)); o = shift % (2 * s); x, y = ix.ravel() * s, iy.ravel() * s + o; N = len(x)
    V = np.stack([np.stack([x + a * s, y + b * s, 0 * x], 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1).reshape(-1, 3); q = np.arange(N) * 4; T = np.concatenate([np.stack([q, q + 1, q + 2], 1), np.stack([q, q + 2, q + 3], 1)])
    c = np.where((ix + iy).ravel() % 2, .30, .24); return V, np.repeat(c, 4)[:, None] * np.array([1, 1.02, 1.05]), T

def frame(cam, V, T, col, shift=0., boxes=(), light=(-.5, -.35, 1.0)):
    H, W = cam.H * cam.ss, cam.W * cam.ss; img = np.full((H, W, 3), .13, np.float32); zb = np.zeros((H, W), np.float32)
    fV, fC, fT = floor(cam, shift); _draw(cam, fV, fC, fT, img, zb); L = np.array(light); S = V - L * (V[:, 2:3] / L[2]); S[:, 2] = .001; z2 = zb.copy(); _draw(cam, S, np.zeros_like(S), T, img, z2, 1)
    for bV, bT, bc in boxes: _shade(cam, bV, bT, np.broadcast_to(bc, bV.shape), img, zb)
    _shade(cam, V, T, col, img, zb); a = (np.clip(img, 0, 1) ** (1 / 1.6) * 255).astype(np.uint8); return Image.fromarray(a).resize((cam.W, cam.H), Image.BOX)

def _shade(cam, V, T, col, img, zb):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.stack([np.bincount(T.ravel(), np.repeat(n[:, k], 3), len(V)) for k in range(3)], 1); N = nz(N); e = nz(cam.eye - V); N = N * np.sign((N * e).sum(1, keepdims=True) + 1e-9)
    k = np.clip(N @ nz(np.array([-.6, -.5, .9])), 0, 1) * .75 + np.clip(N @ nz(np.array([.9, .3, .25])), 0, 1) * .22 + .16 + .05 * N[:, 2]; _draw(cam, V, np.asarray(col) * k[:, None], T, img, zb)

def box(lo, hi, c):
    lo, hi = np.array(lo, float), np.array(hi, float); V = []; T = []
    for ax in range(3):
        for s in (0, 1):
            a, b = [i for i in range(3) if i != ax]; q = len(V)
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)): p = np.zeros(3); p[ax] = (lo, hi)[s][ax]; p[a] = (lo, hi)[i][a]; p[b] = (lo, hi)[j][b]; V.append(p)
            T += [[q, q + 1, q + 2], [q, q + 2, q + 3]]
    return np.array(V), np.array(T), np.array(c, float)

def sticks(J, par, r=.022):
    """octahedral bones as one mesh"""
    V, T = [], []
    for i, p in enumerate(par):
        if p < 0 or np.linalg.norm(J[i] - J[p]) < 1e-4: continue
        a, b = J[p], J[i]; d = nz(b - a); x = nz(np.cross(d, [.3, .5, .81])); y = np.cross(d, x); m = a + (b - a) * .2; q = len(V); V += [a, m + x * r, m + y * r, m - x * r, m - y * r, b]
        for k in range(4): n = (k + 1) % 4; T += [[q, q + 1 + n, q + 1 + k], [q + 5, q + 1 + k, q + 1 + n]]
    return np.array(V), np.array(T)

def strip(ims, cols, path, labels=None):
    w, h = ims[0].size; R = -(-len(ims) // cols); S = Image.new("RGB", (w * cols, h * R)); D = ImageDraw.Draw(S)
    for i, m in enumerate(ims):
        x, y = i % cols * w, i // cols * h; S.paste(m, (x, y))
        if labels: D.text((x + 4, y + 3), labels[i], fill=(235, 220, 150))
    S.save(path); return path

def video(ims, path, fps=30, crf=20):
    w, h = ims[0].size; p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", path], stdin=subprocess.PIPE)
    for m in ims: p.stdin.write(m.tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg failed " + path)
