"""Tileable procedural texture toolkit (numpy/scipy only). Colours are authored in sRGB 0..1."""
import os
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TEX = os.path.join(ROOT, "SourceArt", "Textures")
os.makedirs(TEX, exist_ok=True)


def fbm(size, seed, beta=2.0, lo=1, hi=None, ax=1.0, ay=1.0):
    """Spectral fractal noise, tileable, mean .5, roughly 0..1. ax/ay < 1 lengthen features along x/y."""
    h, w = (size, size) if np.isscalar(size) else size
    rng = np.random.default_rng(seed)
    f = np.fft.rfft2(rng.standard_normal((h, w)).astype(np.float32))
    fy = np.fft.fftfreq(h)[:, None] * h / ay
    fx = np.fft.rfftfreq(w)[None, :] * w / ax
    r = np.sqrt(fx * fx + fy * fy)
    a = np.where(r >= lo, 1.0 / np.maximum(r, 1e-3) ** (beta / 2 + .5), 0)
    if hi:
        a = a * np.exp(-(r / hi) ** 2)
    n = np.fft.irfft2(f * a, s=(h, w)).astype(np.float32)
    n -= n.mean()
    n /= n.std() + 1e-9
    return np.clip(.5 + n / 5.0, 0, 1)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a + (1e-12 if b >= a else -1e-12)), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def mixc(col, c, m):
    """Blend HxWx3 `col` towards colour (tuple or image) by mask m."""
    return col + (np.asarray(c, np.float32) - col) * m[..., None]


def ramp(t, stops):
    t = np.clip(t, 0, 1)
    p = [s[0] for s in stops]
    return np.stack([np.interp(t, p, [s[1][k] for s in stops]) for k in range(3)], -1).astype(np.float32)


def worley(size, n, seed, k=2, ax=1.0, ay=1.0, warp_amt=0, warp_seed=0):
    """Distances (k, H, W) in texture units (0..1) and nearest ids. ax/ay scale the metric."""
    rng = np.random.default_rng(seed)
    pts = rng.random((n, 2))
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    if warp_amt:
        x = x + (fbm(size, warp_seed + 1, 2.2, 2) - .5) * warp_amt
        y = y + (fbm(size, warp_seed + 2, 2.2, 2) - .5) * warp_amt
    s = np.array([ax, ay])
    t = cKDTree((pts % 1.0) * s, boxsize=s)
    q = np.stack([(x % 1.0).ravel() * ax, (y % 1.0).ravel() * ay], -1)
    q = np.minimum(q, s * (1 - 1e-6))
    ks = list(range(1, k + 1))
    d, i = t.query(q, k=ks, workers=2)
    return d.T.reshape(k, size, size).astype(np.float32), i.T.reshape(k, size, size)


def blur(a, s):
    if a.ndim == 3:
        return np.stack([ndi.gaussian_filter(a[..., k], s, mode="wrap") for k in range(a.shape[2])], -1)
    return ndi.gaussian_filter(a, s, mode="wrap")


def normal(h, strength):
    """DirectX tangent normal from a height map. `strength` = height in pixels for h=1."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5 * strength
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * .5 + .5


def ao(h, strength, scales=(2, 6, 18, 50)):
    o = np.zeros_like(h)
    for s in scales:
        o += np.clip((blur(h, s) - h) * strength / s, 0, 1)
    return np.clip(1 - o / len(scales) * 1.6, 0.15, 1)


def cracks(size, seed, n=30, width=.0025, warp_amt=.12):
    d, _ = worley(size, n, seed, 2, warp_amt=warp_amt, warp_seed=seed)
    return np.exp(-((d[1] - d[0]) / width) ** 1.2)


def splat(S, count, seed, sprite, scale, canvas):
    """Scatter sprites with wrap-around. sprite(u, v, rng) -> (alpha, height, rgb); u along, v across, both -1..1."""
    rgb, H, M = canvas
    rng = np.random.default_rng(seed)
    for _ in range(count):
        s = rng.uniform(*scale)
        cx, cy, a = rng.random() * S, rng.random() * S, rng.random() * 2 * np.pi
        r = int(s * 1.05) + 2
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        u = (xx * np.cos(a) + yy * np.sin(a)) / s
        v = (-xx * np.sin(a) + yy * np.cos(a)) / s
        al, hh, c = sprite(u, v, rng)
        ii = np.ix_((np.arange(-r, r + 1) + int(cy)) % S, (np.arange(-r, r + 1) + int(cx)) % S)
        base = H[ii]
        nh = base.mean() * .6 + base * .4 + hh
        H[ii] = base * (1 - al) + nh * al
        rgb[ii] = rgb[ii] * (1 - al[..., None]) + c * al[..., None]
        M[ii] = np.maximum(M[ii] * (1 - al), al)


def save(name, bc=None, n=None, orm=None, alpha=None, e=None, size=None):
    def w(a, suf):
        im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
        sz = size or im.size[0]
        if suf == "ORM" and sz >= 1024:      # masks at half resolution: keeps the repo under budget
            sz //= 2
        if im.size[0] != sz:
            im = im.resize((sz, int(sz * im.size[1] / im.size[0])), Image.LANCZOS)
        im.save(os.path.join(TEX, f"{name}_{suf}.png"), compress_level=9)
    if bc is not None:
        w(bc if alpha is None else np.concatenate([bc, alpha[..., None]], -1), "BC")
    if n is not None:
        w(n, "N")
    if orm is not None:
        shp = np.broadcast_shapes(*[np.shape(c) for c in orm])
        w(np.stack([np.broadcast_to(np.asarray(c, np.float32), shp) for c in orm], -1), "ORM")
    if e is not None:
        w(e, "E")
    tot = sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith(name + "_"))
    print(f"  {name}: {tot/1e6:.1f} MB")
