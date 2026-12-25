#!/usr/bin/env python3
"""Author the small shared textures used by the master materials (development tool; the PNGs are committed).
python3 Tools/Editor/make_default_textures.py   -> Tools/Editor/DefaultTextures/T_BS_*.png   (needs numpy, scipy, Pillow)"""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parent / "DefaultTextures"
rng = np.random.default_rng(207)


def save(name, a):
    OUT.mkdir(exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8")).save(OUT / f"{name}.png", optimize=True)


def fbm(n, beta, lo=2, hi=1e9):
    """Tileable spectral noise in 0..1."""
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * n
    s = np.where((f >= lo) & (f <= hi), np.maximum(f, 1) ** -beta, 0)
    x = np.fft.irfft2((rng.standard_normal(s.shape) + 1j * rng.standard_normal(s.shape)) * s, (n, n))
    a, b = np.percentile(x, [1, 99])
    return np.clip((x - a) / (b - a), 0, 1)


def normal(h, strength):
    """DirectX tangent-space normal from height (green points down the image)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    v = np.stack([-dx, -dy, np.ones_like(h)], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5


def worley(n, count):
    p = rng.random((count, 2))
    tiled = np.concatenate([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    g = (np.stack(np.mgrid[0:n, 0:n], -1) + .5) / n
    d, i = cKDTree(tiled).query(g.reshape(-1, 2), k=2)
    return d.reshape(n, n, 2), i[:, 0].reshape(n, n) % count


def drops_map(n, count, rmin, rmax):
    """Static drops: spherical caps. RG normal, B coverage, A random phase per drop."""
    h, ph = np.zeros((n, n)), np.zeros((n, n))
    y, x = np.mgrid[0:n, 0:n]
    for _ in range(count):
        cx, cy = rng.random(2) * n
        r = (rmin + (rmax - rmin) * rng.random() ** 4)
        dx = (x - cx + n / 2) % n - n / 2
        dy = ((y - cy + n / 2) % n - n / 2) * rng.uniform(.75, .95)
        d2 = (dx * dx + dy * dy) / (r * r)
        m = d2 < 1
        cap = np.sqrt(np.maximum(1 - d2, 0)) * r
        m &= cap > h
        h[m], ph[m] = cap[m], rng.random()
    nr = normal(gaussian_filter(h, .8, mode="wrap"), .55)
    return np.dstack([nr[..., 0], nr[..., 1], np.clip(h / 3, 0, 1), ph])


def streak_map(n, count):
    """Trails of running drops along +V: wobbling thin ridges with beads."""
    h, ph = np.zeros((n, n)), np.zeros((n, n))
    x = np.arange(n)
    for _ in range(count):
        c, w, p = rng.random() * n, rng.uniform(2.0, 5.5), rng.random()
        path = c + 9 * (fbm(n, 1.6, 1, 24)[0] - .5) * 2
        thick = w * (.45 + .9 * fbm(n, 1.0, 3, 60)[0] ** 2)
        for v in range(n):
            d = np.abs((x - path[v] + n / 2) % n - n / 2) / thick[v]
            m = d < 1
            c2 = np.sqrt(1 - d[m] ** 2) * thick[v]
            better = c2 > h[v, m]
            i = x[m][better]
            h[v, i], ph[v, i] = c2[better], p
    nr = normal(gaussian_filter(h, 1.0, mode="wrap"), .5)
    return np.dstack([nr[..., 0], nr[..., 1], np.clip(h / 3, 0, 1), ph])


def main():
    one = np.ones((8, 8, 3))
    save("T_BS_White", one)
    save("T_BS_Black", one * 0)
    save("T_BS_FlatN", one * [.5, .5, 1])
    save("T_BS_DefaultORM", one * [1, .7, 0])
    d, _ = worley(512, 220)
    save("T_BS_Noise", np.dstack([fbm(512, 1.5, 1), fbm(512, 1.0, 6), np.clip((d[..., 1] - d[..., 0]) * 18, 0, 1)]))
    save("T_BS_DetailN", normal(gaussian_filter(rng.random((512, 512)), .8, mode="wrap") * .7 + fbm(512, .8, 8) * .6, 2.0))
    d, _ = worley(1024, 9000)
    cells = np.clip(d[..., 1] - d[..., 0], 0, .006) / .006                 # polygonal skin fields between fine furrows
    d2, _ = worley(1024, 2600)
    pores = 1 - np.exp(-(d2[..., 0] / .0022) ** 2)
    save("T_BS_PoreN", normal(gaussian_filter(cells * .55 + pores * .8 + fbm(1024, 1.0, 20) * .3, 1.0, mode="wrap"), 2.2))
    save("T_BS_Drops", drops_map(1024, 1500, 1.6, 17))
    save("T_BS_Streaks", streak_map(1024, 26))


if __name__ == "__main__":
    main()
