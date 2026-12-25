#!/usr/bin/env python3
"""Checks the pixels of SourceArt/Textures before the Unreal import (plain Python, needs numpy and Pillow).

  python3 Tools/Editor/check_textures.py [name part ...]

Normal maps: is it a normal map, and does green point down (DirectX, Unreal) or up (OpenGL)? A normal field comes from a height field, so
d(red)/dv and d(green)/du must agree: positive correlation = DirectX, negative = OpenGL. Below MIN_SIGNAL the picture says nothing.
ORM: channel order plausible, not constant. All: 8 or 16 bit, power of two. Exit code 1 on errors."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
TEX = Path(__file__).resolve().parents[2] / "SourceArt" / "Textures"
MIN_SIGNAL = .15
WINDOW = 1024


def crop(a):
    h, w = a.shape[:2]
    y, x = max(0, (h - WINDOW) // 2), max(0, (w - WINDOW) // 2)
    return a[y:y + WINDOW, x:x + WINDOW]


def green_direction(n):
    """Correlation of d(red)/dv and d(green)/du at several scales, strongest value: > 0 DirectX, < 0 OpenGL."""
    best = 0.0
    p = n[..., :2].astype("f4") / 127.5 - 1
    for _ in range(4):
        a = (p[2:, 1:-1, 0] - p[:-2, 1:-1, 0]).ravel()
        b = (p[1:-1, 2:, 1] - p[1:-1, :-2, 1]).ravel()
        s = float(np.sqrt((a * a).mean() * (b * b).mean()))
        c = float((a * b).mean()) / s if s > 1e-5 else 0.0
        if abs(c) > abs(best):
            best = c
        h, w = (v // 2 * 2 for v in p.shape[:2])
        if min(h, w) < 64:
            break
        p = p[:h, :w].reshape(h // 2, 2, w // 2, 2, 2).mean((1, 3))
    return best


def main(words):
    errors, warnings, counts = [], [], {"DirectX": 0, "no clear signal": 0}
    for f in sorted(TEX.rglob("T_*.png")):
        if words and not any(w.lower() in f.stem.lower() for w in words):
            continue
        im = Image.open(f)
        kind = f.stem.rsplit("_", 1)[-1]
        if any(v & (v - 1) for v in im.size):
            warnings.append(f"{f.stem}: {im.size[0]}x{im.size[1]} is not a power of two, Unreal will not stream it")
        if kind not in ("N", "ORM"):
            continue
        if im.mode not in ("RGB", "RGBA"):
            errors.append(f"{f.stem}: mode {im.mode}, needs RGB")
            continue
        a = crop(np.asarray(im.convert("RGB")))
        m = a.reshape(-1, 3).mean(0) / 255
        if kind == "N":
            v = a.astype("f4") / 127.5 - 1
            length = float(np.sqrt((v * v).sum(-1)).mean())
            if m[2] < .75 or abs(m[0] - .5) > .12 or abs(m[1] - .5) > .12:
                errors.append(f"{f.stem}: mean colour {m.round(2).tolist()} is not that of a tangent space normal map (saved as sRGB?)")
            elif not .9 < length < 1.1:
                warnings.append(f"{f.stem}: mean vector length {length:.2f} instead of 1")
            c = green_direction(a)
            if c < -MIN_SIGNAL:
                errors.append(f"{f.stem}: green points up (OpenGL), correlation {c:.2f}")
            else:
                counts["DirectX" if c > MIN_SIGNAL else "no clear signal"] += 1
        else:
            sd = a.reshape(-1, 3).std(0) / 255
            if m[2] > .9 and m[1] > .9:
                warnings.append(f"{f.stem}: fully rough and fully metallic, channel order wrong?")
            if m[0] < .25:
                warnings.append(f"{f.stem}: mean AO {m[0]:.2f}, very dark; channel order wrong?")
            if sd[1] < .004:
                warnings.append(f"{f.stem}: roughness is constant ({m[1]:.2f})")
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"normal maps: {counts['DirectX']} DirectX, {counts['no clear signal']} without a clear signal; {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
