"""Raster based island packer (bpy's pack operator misbehaves in background mode)."""
from chlib import *

def pack(UV, isl, ni, G=256, pad=1, rots=8):
    """UV (nF,k,2) per corner, isl per face. Keeps relative island scale; returns UV in 0..1"""
    from PIL import Image, ImageDraw
    from scipy.signal import fftconvolve
    P = [UV[isl == k] for k in range(ni)]
    area = lambda q: np.abs(sum(q[:, i, 0] * q[:, (i + 1) % q.shape[1], 1] - q[:, (i + 1) % q.shape[1], 0] * q[:, i, 1] for i in range(q.shape[1]))).sum() / 2
    tot = sum(area(q) for q in P); order = np.argsort([-np.prod(np.ptp(q.reshape(-1, 2), 0)) for q in P])
    def rot(q, a): c, s = np.cos(a), np.sin(a); return q @ np.array([[c, s], [-s, c]])
    def mask(q, sc):
        g = q * sc * G; lo = g.reshape(-1, 2).min(0); w = np.ceil(np.ptp(g.reshape(-1, 2), 0)).astype(int) + 2 * pad + 1
        im = Image.new("L", (int(w[0]), int(w[1]))); D = ImageDraw.Draw(im)
        for f in g - lo + pad: D.polygon([tuple(p) for p in f], fill=1, outline=1)
        m = np.array(im) > 0
        for _ in range(pad): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
        return m, lo
    def attempt(sc):
        occ = np.zeros((G, G)); out = [None] * ni
        for k in order:
            best = None
            for r in range(rots):
                q = rot(P[k], r * 2 * np.pi / rots); m, lo = mask(q, sc)
                if m.shape[0] > G or m.shape[1] > G: continue
                C = fftconvolve(occ, m[::-1, ::-1].astype(float), "valid"); ys, xs = np.nonzero(C < .5)
                if not len(ys): continue
                cost = np.maximum(ys + m.shape[0], xs + m.shape[1]) + .01 * (ys + xs); i = cost.argmin()
                if best is None or cost[i] < best[0]: best = (cost[i], ys[i], xs[i], q, m, lo)
            if best is None: return None
            _, y, x, q, m, lo = best; occ[y:y + m.shape[0], x:x + m.shape[1]] += m
            out[k] = (q * sc * G - lo + pad + [x, y]) / G
        return out
    sc = np.sqrt(.80 / tot); res = None
    while res is None: res = attempt(sc); sc *= .965
    print("pack efficiency", round(tot * (sc / .965) ** 2, 3))
    R = np.zeros_like(UV)
    for k in range(ni): R[isl == k] = res[k]
    return R
