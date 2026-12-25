"""Comparison sheets of the corridor (V05_BRIEF section 19, numbers 48-50). Plain Python with numpy and Pillow.
python3 KorNokta/Scripts/compare_v05.py [--v05 picture.png] [--unreal screenshot.png] [--width 1280]
  48 reference and V05; 49 reference and V01-V05 on one sheet; 50 V05 and Unreal, only with a real Unreal screenshot.
Every panel is an unaltered render scaled to the same size (reference: same crop to 16:9). A version without a render stays an empty panel."""
import argparse, json, os, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

KN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(os.path.dirname(KN), "SourceArt")
OUT = os.path.join(KN, "Renders", "Comparisons")
REF = os.path.join(ART, "References", "REF1_corridor_207.png")
GAP, BAR = 12, 44


def first(*paths):
    return next((p for p in paths if p and os.path.isfile(p)), None)


def fit(im, w):
    h = round(w * 9 / 16)
    im = im.convert("RGB")
    a = im.width / im.height
    if a > 16 / 9:
        n = round(im.height * 16 / 9)
        im = im.crop(((im.width - n) // 2, 0, (im.width - n) // 2 + n, im.height))
    else:
        n = round(im.width * 9 / 16)
        im = im.crop((0, (im.height - n) // 2, im.width, (im.height - n) // 2 + n))
    return im.resize((w, h), Image.LANCZOS)


def version(n, v05=None):
    """Render of corridor version n and its file, or (None, None)."""
    prev = os.path.join(ART, "Previews")
    if n == 5:
        p = first(v05, *(os.path.join(KN, "Renders", *d, "V05_01_RefCamera.png") for d in (("4K", "V05_Corridor"), ("V05_Corridor",))))
        return (Image.open(p), p) if p else (None, None)
    p = first(os.path.join(prev, f"hospital_corridor_v0{n}.png"))
    if p:
        return Image.open(p), p
    p = first(os.path.join(prev, f"hospital_compare_REF1_v0{n}.png"))
    if p:                                       # sheet of bslib.compare: reference | render, 8 pixels between
        im = Image.open(p)
        w = (im.width - 8) // 2
        return im.crop((w + 8, 0, im.width, im.height)), p
    return None, None


def font(size):
    for f in ("DejaVuSans.ttf", "arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def stats(im):
    a = np.asarray(im, "f4") / 255
    y = a @ np.array([.2126, .7152, .0722], "f4")
    q = np.quantile(y, (.05, .5, .95))
    return {"mean": float(y.mean()), "p05": float(q[0]), "median": float(q[1]), "p95": float(q[2]), "black_share": float((y < .02).mean()),
            "clipped_share": float((a.max(-1) > .985).mean()), "rgb": [float(v) for v in a.mean((0, 1))]}


def sheet(name, panels, cols, w):
    """panels: [(label, image or None, source)]"""
    h = round(w * 9 / 16)
    rows = -(-len(panels) // cols)
    o = Image.new("RGB", (cols * w + (cols + 1) * GAP, rows * (h + BAR) + (rows + 1) * GAP), (24, 24, 24))
    d, f, small = ImageDraw.Draw(o), font(26), font(18)
    info = {}
    for i, (label, im, src) in enumerate(panels):
        x, y = GAP + i % cols * (w + GAP), GAP + i // cols * (h + BAR + GAP)
        d.text((x + 4, y + BAR // 2), label, (235, 235, 235), f, anchor="lm")
        if im is None:
            d.rectangle((x, y + BAR, x + w - 1, y + BAR + h - 1), outline=(80, 80, 80))
            d.text((x + w // 2, y + BAR + h // 2), "render yok", (130, 130, 130), f, anchor="mm")
            continue
        im = fit(im, w)
        o.paste(im, (x, y + BAR))
        s = stats(im)
        info[label] = {"file": os.path.relpath(src, os.path.dirname(KN)).replace(os.sep, "/") if not os.path.relpath(src, os.path.dirname(KN)).startswith("..") else os.path.basename(src), **{k: np.round(v, 3).tolist() for k, v in s.items()}}
        d.text((x + w - 4, y + BAR // 2), f"parlaklık {s['mean']:.3f}  siyah %{100 * s['black_share']:.0f}  patlak %{100 * s['clipped_share']:.1f}", (170, 170, 170), small, anchor="rm")
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + ".png")
    o.save(p, optimize=True)
    print(p, o.size)
    return info


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--v05")
    a.add_argument("--unreal")
    a.add_argument("--width", type=int, default=1280)
    o = a.parse_args()
    for p in (o.v05, o.unreal):
        if p and not os.path.isfile(p):
            sys.exit(f"no such file: {p}")
    ref = ("REF1", Image.open(REF), REF)
    v = {n: version(n, o.v05) for n in range(1, 6)}
    info = {"V05_49_V01toV05": sheet("V05_49_V01toV05", [ref] + [(f"V0{n}", *v[n]) for n in v], 3, o.width)}
    if v[5][0]:
        info["V05_48_ReferenceV05"] = sheet("V05_48_ReferenceV05", [ref, ("V05", *v[5])], 2, o.width * 3 // 2)
        if o.unreal:
            info["V05_50_BlenderUnreal"] = sheet("V05_50_BlenderUnreal", [("V05 Blender Cycles", *v[5]), ("Unreal Engine 5", Image.open(o.unreal), o.unreal)], 2, o.width * 3 // 2)
    else:
        print("V05_01_RefCamera.png does not exist yet: sheet 49 has an empty panel, 48 was not made")
    with open(os.path.join(OUT, "comparison.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, ensure_ascii=False)
    for n, s in info["V05_49_V01toV05"].items():
        print(f"{n:5} mean {s['mean']:.3f}  p05 {s['p05']:.3f}  median {s['median']:.3f}  p95 {s['p95']:.3f}  rgb {s['rgb']}")


if __name__ == "__main__":
    main()
