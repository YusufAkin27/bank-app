"""Procedural texture toolkit: tileable numpy fields, layered paint, DirectX normals, ORM writing. No bpy."""
import numpy as np, os, zlib
from scipy import ndimage as ndi, fft as sfft
from scipy.signal import lfilter
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont

TEX = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "SourceArt", "Textures"))
W = dict(workers=2)


def rng(seed):
    return np.random.default_rng(zlib.crc32(str(seed).encode()))


def norm(a):
    lo, hi = np.percentile(a, .2), np.percentile(a, 99.8)
    return np.clip((a - lo) / (hi - lo + 1e-9), 0, 1).astype("f4")


def fbm(shape, seed, lo=2, hi=None, beta=2.0, ax=1.0, ay=1.0):
    """Tileable spectral noise in 0..1. lo/hi = cycles per tile kept, beta = falloff; ax>1 stretches along x."""
    h, w = shape
    r = rng(seed)
    F = sfft.rfft2(r.standard_normal((h, w)).astype("f4"), **W)
    fy = (np.fft.fftfreq(h) * h)[:, None] * ay
    fx = (np.arange(w // 2 + 1))[None] * ax
    f = np.sqrt(fx * fx + fy * fy).astype("f4")
    amp = np.where(f > 0, np.maximum(f, 1e-3) ** (-beta / 2 - .5), 0)
    amp *= 1 / (1 + np.minimum(lo / np.maximum(f, 1e-3), 100) ** 8)
    if hi:
        amp *= 1 / (1 + (f / hi) ** 8)
    return norm(sfft.irfft2(F * amp.astype("f4"), s=(h, w), **W))


def blur(a, s):
    return ndi.gaussian_filter(a.astype("f4"), s, mode="wrap")


def ss(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return (t * t * (3 - 2 * t)).astype("f4")


def lerp(a, b, t):
    if np.ndim(a) == 3 or np.ndim(b) == 3 or np.size(a) == 3 or np.size(b) == 3:
        t = np.asarray(t)[..., None]
    return np.asarray(a, "f4") * (1 - t) + np.asarray(b, "f4") * t


def warp(a, dx, dy):
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype("f4")
    return ndi.map_coordinates(a, [y + dy, x + dx], order=1, mode="grid-wrap").astype("f4")


def voronoi(shape, n, seed, scale=2, aspect=1.0):
    """(edge distance 0.., per-cell random 0..1, F1) with n cells, tileable. Computed at 1/scale resolution."""
    h, w = shape[0] // scale, shape[1] // scale
    r = rng(seed)
    p = r.random((n, 2)) * [h, w]
    P = np.concatenate([p + [i * h, j * w] for i in (-1, 0, 1) for j in (-1, 0, 1)]) * [1 / aspect, 1]
    y, x = np.mgrid[0:h, 0:w]
    d, i = cKDTree(P).query(np.stack([y.ravel() / aspect, x.ravel()], 1), k=2, workers=2)
    val = r.random(n)[i[:, 0] % n].reshape(h, w)
    e = (d[:, 1] - d[:, 0]).reshape(h, w)
    up = lambda a, o: ndi.zoom(np.pad(a, 1, mode="wrap"), scale, order=o)[scale:-scale, scale:-scale][:shape[0], :shape[1]]
    return up(e, 1).astype("f4") * scale, up(val, 0).astype("f4"), up(d[:, 0].reshape(h, w), 1).astype("f4") * scale


def drips(src, length, spread=.6, wander=None, wrap_v=False):
    """Run stains downwards (increasing row) from a source mask with exponential decay of `length` pixels."""
    a = float(np.exp(-1 / length))
    x = src.astype("f4")
    if wrap_v:
        x = np.concatenate([x, x])
    y = lfilter([1 - a], [1, -a], x, axis=0).astype("f4")
    if wrap_v:
        y = y[src.shape[0]:]
    y = ndi.gaussian_filter1d(y, spread, axis=1, mode="wrap")
    if wander is not None:
        h, w = y.shape
        yy, xx = np.mgrid[0:h, 0:w].astype("f4")
        y = ndi.map_coordinates(y, [yy, xx + wander], order=1, mode="grid-wrap")
    return y


def scratches(shape, n, seed, lmin, lmax, angle=0, dev=.3, width=1, curve=.0):
    h, w = shape
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    r = rng(seed)
    for _ in range(n):
        x, y, L = r.random() * w, r.random() * h, lmin + r.random() ** 3 * (lmax - lmin)
        a = angle + r.normal() * dev
        c = r.normal() * curve
        pts = [(x, y)]
        for k in range(8):
            a += c / 8
            x += np.cos(a) * L / 8
            y += np.sin(a) * L / 8
            pts.append((x, y))
        v = int(60 + r.random() * 195)
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                d.line([(p[0] + ox, p[1] + oy) for p in pts], fill=v, width=width)
    return ndi.gaussian_filter(np.asarray(im, "f4") / 255, .5, mode="wrap")


def srgb(c):
    """'#rrggbb' or 0-255 tuple -> linear float triple."""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    c = np.array(c, "f4") / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype("f4")


def enc(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def save_bc(name, lin, alpha=None):
    a = (enc(lin) * 255 + .5).astype("u1")
    if alpha is not None:
        a = np.dstack([a, (np.clip(alpha, 0, 1) * 255 + .5).astype("u1")])
    _save(name + "_BC", a)


def save_e(name, lin):
    _save(name + "_E", (enc(lin) * 255 + .5).astype("u1"))


def save_n(name, height_mm, px_per_m, strength=1.0, wrap=True, px_per_m_y=None):
    """height in millimetres -> tangent normal, DirectX (green down)."""
    m = "wrap" if wrap else "nearest"
    kx = px_per_m / 1000.0 * strength
    ky = (px_per_m_y or px_per_m) / 1000.0 * strength
    gx = ndi.convolve1d(height_mm.astype("f4"), [.5, 0, -.5], axis=1, mode=m) * kx
    gy = ndi.convolve1d(height_mm.astype("f4"), [.5, 0, -.5], axis=0, mode=m) * ky   # rows go down = DirectX +Y
    l = 1 / np.sqrt(gx * gx + gy * gy + 1)
    n = np.dstack([-gx * l, -gy * l, l])
    _save(name + "_N", ((n * .5 + .5) * 255 + .5).astype("u1"))


def ao_from(height_mm, px_per_m, radius_mm=12, amt=.5):
    d = blur(height_mm, radius_mm * px_per_m / 1000) - height_mm
    return np.clip(1 - np.clip(d, 0, None) * amt, .25, 1)


def save_orm(name, ao, rough, metal=0.0):
    sh = np.shape(rough)
    f = lambda a: (np.clip(np.broadcast_to(a, sh), 0, 1) * 255 + .5).astype("u1")
    _save(name + "_ORM", np.dstack([f(ao), f(rough), f(metal)]))


def _save(name, a):
    os.makedirs(TEX, exist_ok=True)
    p = os.path.join(TEX, name + ".png")
    Image.fromarray(a).save(p + ".part", "PNG", compress_level=9 if a.size < 9e6 else 7)      # never leave a half-written file for other jobs
    os.replace(p + ".part", p)
    print(f"  {name}.png {a.shape[1]}x{a.shape[0]} {os.path.getsize(p) / 1e6:.1f} MB")


FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_M = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
FONT_S = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
FONT_H = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"


def font(p, s):
    return ImageFont.truetype(p, int(s))
