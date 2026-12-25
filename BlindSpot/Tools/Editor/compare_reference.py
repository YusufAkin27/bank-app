#!/usr/bin/env python3
"""Compares screenshots with SourceArt/References/REF<n>_* (plain Python, needs numpy and Pillow).

  python3 Tools/Editor/compare_reference.py [--shots Saved/BlindSpot/Screenshots] [--out <shots>/Compare] [--only REF1,REF11]

Every <Map>_Cam_REF<n>.png is paired with the main eye-level image REF<n>_*; plans, clay and top-light sheets are not camera targets.
For each pair: <out>/REF<n>_<shot>.png (reference | screenshot, luminance histograms, colour balance) and one entry in compare.json.
The numbers describe exposure, contrast and palette. They do not judge composition or quality: look at the pictures."""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
NOT_A_TARGET = re.compile(r"_plan_|_clay|_top_low|_mask", re.I)
H, PLOT = 540, 220
LUMA = np.array([.2126, .7152, .0722])


def references(folder):
    """REF number -> main image. Shortest name wins (REF6_basement before REF6_basement_clear); PNG and JPG are equal."""
    out = {}
    for p in sorted(folder.glob("REF*"), key=lambda p: (len(p.stem), p.name)):
        m = re.match(r"REF(\d+)_", p.name)
        if m and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and not NOT_A_TARGET.search(p.name):
            out.setdefault(int(m[1]), p)
    return out


def fit(im, aspect=16 / 9):
    """Centre crop to the aspect ratio, height H."""
    w, h = im.size
    if w / h > aspect:
        n = round(h * aspect)
        im = im.crop(((w - n) // 2, 0, (w - n) // 2 + n, h))
    else:
        n = round(w / aspect)
        im = im.crop((0, (h - n) // 2, w, (h - n) // 2 + n))
    return im.resize((round(H * aspect), H), Image.LANCZOS)


def stats(im):
    a = np.asarray(im, float) / 255
    y = a @ LUMA
    mx, mn = a.max(-1), a.min(-1)
    hist = np.histogram(y, 64, (0, 1))[0] / y.size
    tone = {n: a[m].mean(0) if m.any() else np.zeros(3) for n, m in
            (("shadows", y <= np.quantile(y, .4)), ("highlights", y >= np.quantile(y, .95)))}
    grid = y[:H // 9 * 9, :y.shape[1] // 16 * 16].reshape(9, H // 9, 16, -1).mean((1, 3))
    return {"mean": y.mean(), "p05": np.quantile(y, .05), "median": np.median(y), "p95": np.quantile(y, .95), "black": (y < .02).mean(), "clipped": (mx > .985).mean(),
            "saturation": float(np.mean((mx - mn) / np.maximum(mx, .02))), "tone": tone, "hist": hist, "grid": grid}


def advice(r, s):
    t = []
    if abs(s["mean"] - r["mean"]) > .03:
        t.append(f"overall {'brighter' if s['mean'] > r['mean'] else 'darker'} than the reference ({s['mean']:.2f} / {r['mean']:.2f}): exposure or fill light")
    if s["black"] > r["black"] + .1:
        t.append(f"{s['black']:.0%} of the picture is black, reference {r['black']:.0%}: too little bounce or fog")
    if s["p05"] > r["p05"] + .03:
        t.append("shadows are lifted: fog density or ambient too high")
    if s["clipped"] > r["clipped"] + .01:
        t.append(f"{s['clipped']:.1%} clipped, reference {r['clipped']:.1%}: light sources too strong or bloom")
    if s["p95"] < r["p95"] - .08:
        t.append("highlights are weak: key light or wet reflections missing")
    if abs(s["saturation"] - r["saturation"]) > .08:
        t.append(f"{'more' if s['saturation'] > r['saturation'] else 'less'} saturated ({s['saturation']:.2f} / {r['saturation']:.2f})")
    for k in ("shadows", "highlights"):
        a, b = (v["tone"][k] / max(v["tone"][k].sum(), 1e-3) for v in (r, s))
        d = (b[0] - b[2]) - (a[0] - a[2])
        if abs(d) > .04:
            t.append(f"{k} are {'warmer' if d > 0 else 'colder'} than the reference")
    return t


def plot(r, s, w):
    im = Image.new("RGB", (w, PLOT), (18, 18, 20))
    d = ImageDraw.Draw(im)
    top = max(r["hist"][1:].max(), s["hist"][1:].max(), 1e-6)
    for v, c in ((r["hist"], (230, 190, 110)), (s["hist"], (110, 180, 240))):
        d.line([(20 + i * (w // 2 - 40) / 63, PLOT - 16 - min(x / top, 1) * (PLOT - 50)) for i, x in enumerate(v)], fill=c, width=2)
    d.text((20, 6), "luminance: reference", fill=(230, 190, 110))
    d.text((170, 6), "screenshot", fill=(110, 180, 240))
    for j, (k, x) in enumerate((k, x) for k in ("shadows", "highlights") for x in (r, s)):
        c = x["tone"][k]
        c = tuple(int(255 * min(v / max(c.max(), 1e-3) * .8, 1)) for v in c)
        x0 = w // 2 + 20 + j * 72 + (j // 2) * 16
        d.rectangle((x0, 34, x0 + 64, 98), fill=c)
        d.text((x0, 102), ("ref " if x is r else "shot ") + k[:6], fill=(170, 170, 170))
    return im


def compare(ref, shot, out):
    a, b = (fit(Image.open(p).convert("RGB")) for p in (ref, shot))
    r, s = stats(a), stats(b)
    w = a.width * 2 + 8
    sheet = Image.new("RGB", (w, H + PLOT), (0, 0, 0))
    sheet.paste(a, (0, 0))
    sheet.paste(b, (a.width + 8, 0))
    sheet.paste(plot(r, s, w), (0, H))
    tips = advice(r, s)
    d = ImageDraw.Draw(sheet)
    d.text((8, 8), ref.name, fill=(255, 255, 255))
    d.text((a.width + 16, 8), shot.name, fill=(255, 255, 255))
    for i, t in enumerate(tips):
        d.text((w // 2 + 20, H + 126 + i * 13), t, fill=(210, 210, 210))
    sheet.save(out)
    cdf = float(np.abs(np.cumsum(r["hist"]) - np.cumsum(s["hist"])).mean())  # earth mover distance, 0 = same histogram
    keys = ("mean", "p05", "median", "p95", "black", "clipped", "saturation")
    return {"reference": ref.name, "screenshot": shot.name, "sheet": out.name, "luminance_distance": round(cdf, 4),
            "layout_correlation": round(float(np.corrcoef(r["grid"].ravel(), s["grid"].ravel())[0, 1]), 3) if s["grid"].std() > 1e-4 and r["grid"].std() > 1e-4 else None,
            "ref": {k: round(float(r[k]), 4) for k in keys}, "shot": {k: round(float(s[k]), 4) for k in keys}, "notes": tips}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", type=Path, default=ROOT / "Saved/BlindSpot/Screenshots")
    ap.add_argument("--refs", type=Path, default=ROOT / "SourceArt/References")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    out = a.out or a.shots / "Compare"
    refs, only = references(a.refs), {int(x) for x in re.findall(r"\d+", a.only)}
    res = []
    for shot in sorted(a.shots.glob("*.png")) if a.shots.is_dir() else []:
        m = re.search(r"REF(\d+)(?!\d)", shot.stem)
        if not m or (only and int(m[1]) not in only):
            continue
        if int(m[1]) not in refs:
            print(f"{shot.name}: no reference REF{m[1]}")
            continue
        out.mkdir(parents=True, exist_ok=True)
        e = compare(refs[int(m[1])], shot, out / f"REF{m[1]}_{shot.stem}.png")
        res.append(e)
        print(f"{e['reference']} <-> {shot.name}: distance {e['luminance_distance']}, layout {e['layout_correlation']}")
        for t in e["notes"]:
            print("   -", t)
    if not res:
        print(f"no screenshots named *REF<n>*.png in {a.shots}")
        return 1
    (out / "compare.json").write_text(json.dumps(res, indent=1), "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
