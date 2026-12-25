"""T_Hos_Wall (window side) and T_Hos_WallB (door side): 4.0 m x 3.1 m, cream over faded petrol green,
dado line at 1.25 m. Coherent over the full height, tiles horizontally only.
Usage: tex_wall.py A|B [preview.png]"""
import sys
from texcore import *

HM, WM, DADO = 3.10, 4.0, 1.25


def make(tag, seed, damp, peel_amt, w=4096, h=2048):
    S = (h, w)
    px, py = w / WM, h / HM                                          # pixels per metre
    asp = px / py
    z = ((h - .5 - np.arange(h)) / h * HM).astype("f4")[:, None]     # height above floor, metres
    n = lambda s, **k: fbm(S, seed + s, **dict(dict(ay=WM / HM), **k))
    lowf, mid, fine = n("low", lo=1, hi=8, beta=2), n("mid", lo=6, hi=90, beta=1.6), n("fine", lo=60, hi=900, beta=1.1)
    grain = n("grain", lo=300, beta=.2)

    # ---- damage field: rising damp, ceiling leaks, collision band, with structure at several scales
    hx = fbm((8, w), seed + 'hx', lo=1, hi=7, beta=1.5)[4][None]          # damp climbs unevenly along the wall
    rise = ss(-z, -.25 - .85 * hx, .05) * (.10 + .26 * hx)
    leak = ss(z, 2.35, 3.05) * .22
    band = np.exp(-((z - .93) / .13) ** 2) * .05
    field = lowf * .50 + mid * .42 + fine * .08 + rise + leak + band
    # flakes follow paint cells, so outlines are angular shards rather than blobs
    wx, wy = (n("wx", lo=8, hi=60) - .5) * 26, (n("wy", lo=8, hi=60) - .5) * 26 / asp
    e1, c1, _ = voronoi(S, 15000, seed + "v1", 2, 1 / asp)
    e2, c2, _ = voronoi(S, 2600, seed + "v2", 2, 1 / asp)
    e1, c1, e2, c2 = [warp(a, wx, wy) for a in (e1, c1, e2, c2)]
    big = ss(n("big", lo=2, hi=26, beta=1.5), .56, .86)                     # hand-sized to tray-sized losses
    field = field + big * (.05 + .13 * (z < DADO + .1))
    shard = field + (c1 - .5) * .13 + (c2 - .5) * .12 + (fine - .5) * .05
    thr = 1.0 - peel_amt
    d = shard - thr
    top = 1 - ss(d, -.004, .004)                          # 1 where the top coat survives
    under = 1 - ss(d + (mid - .5) * .25, .045, .056)      # an older coat survives slightly further in
    skim = ss(d + (lowf - .5) * .2, .17, .19)             # deepest loss: skim coat gone, coarse render visible
    g = lambda a, s: ndi.gaussian_filter(a, s, mode="wrap")
    edge = np.clip(g(1 - top, 3.0) - g(1 - top, .6), 0, 1) * top
    near = np.clip(g(1 - top, 14) * 2.4, 0, 1) * top
    crack = (1 - ss(e1, .4, 1.9)) * ss(shard, thr - .13, thr - .03) * top      # alligatoring before it lets go
    hair = (1 - ss(e2, .3, 1.4)) * ss(lowf, .52, .8) * top * .7

    # ---- colours (linear, plausible paint albedo)
    one = np.ones((*S, 3), "f4")
    cream, cream2 = srgb("#b9ad8f"), srgb("#a2947a")
    green, green2 = srgb("#5f7065"), srgb("#4a5b52")
    old = lerp(srgb("#93a08d") * one, srgb("#a39a7c"), mid)
    plaster = lerp(srgb("#b8b09a") * one, srgb("#8b8471"), np.clip(mid * .8 + (grain - .5) * .5, 0, 1))
    render = lerp(srgb("#827c6e") * one, srgb("#5d584e"), np.clip(fine + (grain - .5), 0, 1))
    line = z + (n("ln", lo=2, hi=40) - .5) * .006
    isg = 1 - ss(line, DADO - .0015, DADO + .0015)
    c_top = lerp(lerp(cream * one, cream2, lowf * .8), lerp(green * one, green2, np.clip(lowf * .7 + mid * .4, 0, 1)), isg)
    c_top = c_top * (1 + (fine - .5) * .10 + (grain - .5) * .05)[..., None]
    # the green coat has rubbed thin at trolley height
    rub = ss(n("rub", lo=3, hi=220, ax=.35, beta=1.4) + np.exp(-((z - .93) / .2) ** 2) * .16, .70, .86) * isg
    c_top = lerp(c_top, srgb("#828b7b"), rub * .38)
    col = lerp(plaster, render, skim)
    col = lerp(col, old * (1 + (fine - .5) * .15)[..., None], under)
    col = lerp(col, c_top, top)
    col = lerp(col, srgb("#c9bfa8"), edge * .75)                # the fractured edge is clean and pale

    # ---- history: water runs, rust, soot, hand grease, scuffs
    r = rng(seed + "src")
    # each leak is a soft run of its own width, length and strength; most are faint, a few are old and dark
    run = np.zeros(S, "f4")
    xs = np.arange(w)
    for i in range(int(210 * damp)):
        x0, wd = r.random() * w, 1.2 + r.exponential(5.0) if r.random() < .8 else 9 + r.exponential(22)
        L, amp, y0 = 40 + r.exponential(380), .10 + .75 * r.random() ** 3, 0 if r.random() < .75 else r.random() * .45 * h
        dx = np.abs((xs - x0 + w / 2) % w - w / 2)
        cols = np.where(dx < wd * 4)[0]
        t = (np.arange(h) - y0)[:, None]
        prof = np.exp(-(dx[cols] / wd) ** 2) * .8 + np.exp(-((dx[cols] - wd) / (wd * .35 + .6)) ** 2) * .35     # darker drying edges
        run[:, cols] += 1.9 * (np.where(t >= 0, np.exp(-t / L), 0) * prof[None] * amp).astype("f4")
    chips = ndi.binary_erosion(top < .5, iterations=2) & (np.roll(top, -3, 0) > .5) & (n("chip", lo=20, hi=300) > .60)
    wander = (n("wan", lo=2, hi=30, ax=2) - .5) * 34
    run = ndi.map_coordinates(run, [np.broadcast_to(np.arange(h, dtype="f4")[:, None], S), xs[None] + wander * .8], order=1, mode="grid-wrap")
    run = np.clip(run, 0, 1) * (.25 + .75 * ss(n("rb", lo=8, hi=300, ay=.35), .25, .75))
    weep = np.clip(drips(chips.astype("f4"), 95, .9, wander * .5) * 6, 0, 1)
    sill = np.zeros(S, "f4")
    k = int((HM - DADO) * py)
    sill[k:k + 2] = ss(n("sl", lo=30, hi=600)[k:k + 2], .62, .8)      # dust washed off the dado lip
    weep2 = np.clip(drips(sill, 60, .8, wander * .3) * 45, 0, 1)
    brown, rust, soot = srgb("#4a3a26"), srgb("#6b3f1c"), srgb("#26221c")
    cloud = np.clip(n("cl1", lo=2, hi=14, beta=1.6) * .55 + n("cl2", lo=10, hi=200, beta=1.3) * .55 + ss(z, 1.9, 3.1) * .22 - .28, 0, 1)
    col = col * lerp(np.ones(3, "f4"), srgb("#a68f6c") * 1.05, np.clip(cloud * 1.15, 0, 1) * (1 - isg * .45))       # decades of nicotine and soot
    speck = ss(n("spk", lo=120, hi=900, beta=.5), .80, .93) * ss(n("spm", lo=3, hi=40), .35, .75)
    col = lerp(col, brown, speck * .35)
    col = lerp(col, col * srgb("#9c8462") * 1.35, np.clip(run * 1.1, 0, .9))
    col = lerp(col, brown, ss(run, .35, 1.0) * .40)
    col = lerp(col, rust, np.clip(weep * .55, 0, .6))
    col = lerp(col, soot, np.clip(weep2 * .38, 0, .5))
    tide = lowf * .5 + mid * .3 + rise * 1.6 + leak * 1.4
    ring = np.exp(-((tide - .66) / .012) ** 2) * ss(n("rg", lo=2, hi=20), .4, .6)
    wet = ss(tide, .62, .80)
    col = lerp(col, col * srgb("#b0997a") * 1.5, np.clip(wet * .8, 0, .85))
    col = lerp(col, brown, ring * .30)
    mould = ss(n("mo", lo=25, hi=500, beta=1.0) + rise * .8 + leak * .8 + wet * .10, .92, 1.06)
    col = lerp(col, soot, mould * .72)
    foot = ss(-z, -.30, -.02) * (.45 + .55 * mid)
    ceil = ss(z, 2.75, 3.08) * (.35 + .65 * lowf)
    col = lerp(col, soot, np.clip(foot * .55 + ceil * .42, 0, .75))
    hand = np.exp(-((z - 1.12) / .20) ** 2) * ss(lowf, .45, .8) * .30
    col = lerp(col, brown, hand * (.5 + .5 * fine))
    sc = scratches(S, 300, seed + "s1", 60, 900, 0, .05, 2) * np.exp(-((z - .55) / .36) ** 2)
    sc2 = scratches(S, 240, seed + "s2", 20, 260, .2, .8, 1) * ss(-z, -1.9, -1.0)
    col = lerp(col, srgb("#20201c"), np.clip(sc * .55, 0, .6) * top)
    col = lerp(col, srgb("#b4ad98"), np.clip(sc2 * .45, 0, .5) * top)
    col = lerp(col, soot, np.clip(crack * .55 + hair * .5, 0, .7))
    col = lerp(col, col * .55, near * .5)

    # ---- relief in millimetres
    roller = (n("roll", lo=250, hi=1400, beta=.6) - .5) * .10
    H = (fine - .5) * .35 + (grain - .5) * .22 - skim * (1.1 + (grain - .5) * 1.6 + (fine - .5) * 1.4)
    H = H + under * .28
    H = lerp(H, (lowf - .5) * 1.2 + (mid - .5) * .35 + roller + .62, top)
    H = H + edge * 1.15 * ss(n("curl", lo=8, hi=80), .3, .7) + near * .35 * ss(mid, .4, .7)      # curled lips, blisters
    H = blur(H - crack * .30 - hair * .35 - sc * .05 + isg * .06 * top, .7)

    rough = lerp(.62 + (fine - .5) * .16, .40 + (fine - .5) * .16 + rub * .16, isg)
    rough = lerp(.93, rough, np.maximum(top, under * .6))
    rough = rough - run * .10 - wet * .10 * top + foot * .14 + mould * .15 + hand * .06 + sc * .15
    save_bc("T_Hos_" + tag, np.clip(col, .012, .85))
    save_n("T_Hos_" + tag, H, px, 1.15, px_per_m_y=py)
    save_orm("T_Hos_" + tag, ao_from(H, px, 6, .28) * (1 - crack * .4), np.clip(rough, .2, .97), 0)
    return col


if __name__ == "__main__":
    c = make("Wall", "wallA", 1.0, .245) if sys.argv[1] == "A" else make("WallB", "wallB", .9, .275)
    if len(sys.argv) > 2:
        Image.fromarray((enc(np.clip(c, 0, 1)) * 255).astype("u1")).resize((1600, 1240)).save(sys.argv[2])
