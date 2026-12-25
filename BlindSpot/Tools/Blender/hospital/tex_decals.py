"""T_Decal_*: what thirty years and one flood left on the corridor: worn lane, mop swirls, water rings, tracks, prints, posters, leaks.
Every decal is painted as layers (colour, coverage, roughness, height) from bottom to top. tex_decals.py [names] [--force]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from texcore import *

REG = {}


def tex(f):
    REG[f.__name__] = f
    return f


class Layers:
    """Premultiplied 'over' stack."""

    def __init__(s, S):
        s.S = S
        s.C, s.A, s.R, s.H = np.zeros((*S, 3), "f4"), np.zeros(S, "f4"), np.zeros(S, "f4"), np.zeros(S, "f4")

    def add(s, col, a, rough, h=0.0):
        a = np.clip(a, 0, 1).astype("f4")
        c = srgb(col) if isinstance(col, str) else col
        s.C = s.C * (1 - a[..., None]) + np.broadcast_to(c, (*s.S, 3)) * a[..., None]
        s.R = s.R * (1 - a) + rough * a
        s.A = s.A + a * (1 - s.A)
        s.H = s.H + a * h

    def mix(s, o, m):
        """Keep self where m = 1, other where 0 (common edge band, so segments join in any order)."""
        s.C = s.C * m[..., None] + o.C * (1 - m[..., None])
        for k in "ARH":
            setattr(s, k, getattr(s, k) * m + getattr(o, k) * (1 - m))

    def save(s, name, px, wrap=False, nscale=1, py=None):
        k = np.maximum(s.A, 1e-3)
        col = s.C / k[..., None]
        bad = s.A < .02
        if bad.any() and not bad.all():
            col = np.where(bad[..., None], (s.C.reshape(-1, 3).sum(0) / s.A.sum())[None, None], col)
        save_bc("T_" + name, col, s.A)
        H, q = s.H, 1
        if nscale > 1:
            q = nscale
            H = H.reshape(H.shape[0] // q, q, H.shape[1] // q, q).mean((1, 3))
        save_n("T_" + name, H, px / q, 1.0, wrap=wrap, px_per_m_y=(py or px) / q)
        r = np.where(bad, float((s.R).sum() / s.A.sum()), s.R / k)
        save_orm("T_" + name, np.ones(s.S, "f4"), np.clip(r, .03, .97))


# ---------------------------------------------------------------------------------------------------------------- floor
def floor_wear(seed, S=(2048, 2048)):
    """4.0 m along the corridor (columns) x 3.6 m across (rows; row 0 = window wall)."""
    px, py = S[1] / 4.0, S[0] / 3.6
    n = lambda s, **k: fbm(S, seed + s, **k)
    y = ((np.arange(S[0]) + .5) / py)[:, None]
    x = ((np.arange(S[1]) + .5) / px)[None]
    L = Layers(S)
    low, mid, fine = n("l", lo=1, hi=6), n("m", lo=5, hi=70, beta=1.5), n("f", lo=90, hi=900, beta=.8)
    # 1 settled dust film: everywhere, thin, thicker away from the lane
    wob = (fbm((8, S[1]), seed + "w", lo=1, hi=3)[4][None] - .5) * .5
    d = np.abs(y - 1.95 - wob)
    lane = 1 - ss(d + (mid - .5) * .30, .42, .92)
    L.add("#6d675b", (1 - lane) * (.05 + .15 * ss(mid * .6 + low * .5, .35, .8)), .62 + .1 * fine)
    # 2 worn walking lane: polish gone, fine lengthwise scuffs, chips slightly blurred by traffic film
    sc = scratches(S, 2600, seed + "s1", 20, 420, 0, .16, 1, .25) + .7 * scratches(S, 900, seed + "s2", 10, 160, .2, .9, 1, .5)
    L.add("#7a7468", lane * (.06 + .12 * low), .44 + .12 * mid)
    L.add("#9a9486", np.clip(sc, 0, 1) * (.03 + .09 * lane), .55, -.02)
    # 3 mop swirls: overlapping arcs of a figure-of-eight stroke, dried detergent film
    r = rng(seed + "mop")
    sw, X, Y = np.zeros((S[0] // 2, S[1] // 2), "f4"), None, None
    Y, X = np.mgrid[0:S[0] // 2, 0:S[1] // 2].astype("f4")
    Y, X = Y * 2 / py, X * 2 / px
    streak = fbm((4, 1024), seed + "br", lo=6, hi=400, beta=.9)[2]
    for k in range(34):
        cx, cy, R, a0 = r.random() * 4, r.random() * 3.6, r.uniform(.38, .85), r.uniform(0, 6.28)
        for ox in (-4, 0, 4):
            dx, dy = X - cx - ox, Y - cy
            rr = np.sqrt(dx * dx + dy * dy)
            w = np.exp(-((rr - R) / .085) ** 4)
            if w.max() < .01:
                continue
            ang = (np.arctan2(dy, dx) - a0 + np.pi) % (2 * np.pi) - np.pi
            br = streak[np.clip(((rr - R + .15) / .30 * 1023), 0, 1023).astype(int)]
            sw = np.maximum(sw, w * ss(1.5 - np.abs(ang), 0, .9) * ss(br, .35, .8) * r.uniform(.4, 1))
    sw = ndi.zoom(sw, 2, order=1)[:S[0], :S[1]]
    L.add("#8b867a", sw * .15 * (.4 + .6 * mid), .30 + .10 * (1 - sw))
    # 4 dried water rings: lime rim, slightly darker inside, several tide lines
    f = n("w1", lo=2, hi=9, beta=2) + (n("w2", lo=8, hi=40, beta=1.8) - .5) * .07
    for k, (t, s_) in enumerate(((.66, 1.0), (.70, .55), (.745, .7))):
        L.add("#a39b88", np.exp(-((f - t) / .0055) ** 2) * .20 * s_ * ss(mid, .3, .75), .74, .03)
    L.add("#4a4339", ss(f, .66, .70) * .16, .48)
    # 5 dirt that brooms push to the walls: greasy black at the skirting, brown dust in front of it
    for e, q in ((y, 0), (3.6 - y, 1)):
        nn = np.roll(mid, 300 * q, 1) * .7 + np.roll(low, 300 * q, 1) * .5
        reach = .05 + .20 * nn ** 2
        L.add("#51483a", (1 - ss(e - (fine - .5) * .03, reach * .6, reach * 1.9 + .03)) * (.35 + .4 * fine), .86, .12)
        L.add("#231d16", (1 - ss(e - (fine - .5) * .02, .008, .035 + .05 * nn)) * .82, .80, .25)
    # 6 hairline cracks across the slabs
    cx_, cy_ = (n("cx", lo=3, hi=50, beta=1.5) - .5) * 70, (n("cy", lo=3, hi=50, beta=1.5) - .5) * 70
    e, _, _ = voronoi(S, 9, seed + "cr", 2)
    e = warp(e, cx_, cy_)
    cr = (1 - ss(e, .5, 2.4)) * ss(n("cm", lo=1, hi=5), .52, .68)
    L.add("#17130f", cr * .85, .85, -.5)
    L.add("#8d8574", np.clip(blur(cr, 2.2) * 2.2 - cr, 0, 1) * .22, .7)
    # 7 grit: plaster crumbs, paint chips, rust flecks; mostly where the broom stopped
    p = 1 - ss(np.minimum(y, 3.6 - y), .02, .55)
    e, c, f1 = voronoi(S, 26000, seed + "gr", 1)
    keep = c < .012 + .16 * p * ss(mid, .35, .75)
    rad = 1.0 + 3.0 * np.modf(c * 7919)[0] ** 3
    g = keep * (1 - ss(f1, rad - .6, rad + .5))
    pal = np.stack([srgb(q) for q in ("#b8ae98", "#9c927c", "#5d6f64", "#6b4326", "#3a342c", "#c2baa6")])
    L.add(pal[(np.modf(c * 3571)[0] * 6).astype(int).clip(0, 5)], g * .95, .85, 1.3)
    return L


def edge_band(S, seed, m=4.0):
    x = (np.arange(S[1]) + .5) / S[1] * m
    d = np.minimum(x, m - x)[None]
    return ss(d + (fbm(S, seed, lo=3, hi=60, beta=1.4) - .5) * .30 * ss(d, .02, .12), .12, .30)


@tex
def Decal_FloorWearA():
    a, c = floor_wear("fwA"), floor_wear("fwC")
    a.mix(c, edge_band(a.S, "fwe"))
    a.save("Decal_FloorWearA", 512, nscale=2, py=2048 / 3.6)


@tex
def Decal_FloorWearB():
    a, c = floor_wear("fwB"), floor_wear("fwC")
    a.mix(c, edge_band(a.S, "fwe"))
    a.save("Decal_FloorWearB", 512, nscale=2, py=2048 / 3.6)


def sole(S, cx, cy, px, side, turn):
    """Boot sole mask with lugs: length along +x, about 31 x 11 cm."""
    y, x = np.mgrid[0:S[0], 0:S[1]].astype("f4")
    x, y = (x - cx) / px, (y - cy) / px * side
    ca, sa = np.cos(turn * side), np.sin(turn * side)
    x, y = x * ca + y * sa, -x * sa + y * ca
    half = np.interp(x, [-.155, -.14, -.10, -.05, 0, .05, .10, .135, .158], [0, .030, .036, .033, .034, .046, .050, .038, 0])
    mid = np.interp(x, [-.15, 0, .16], [0, .004, -.010])
    q = half - np.abs(y - mid)
    body = ss(q, 0, .004) * (1 - ss(np.exp(-((x + .035) / .016) ** 2), .3, .8) * .85)            # arch hardly touches
    lug = ss(np.abs(((x + .35 * np.abs(y - mid)) * 62) % 1 - .5), .13, .20) * ss(np.abs(((y - mid) * 38) % 1 - .5), .08, .14)
    return body * np.maximum(lug, ss(.007 - q, 0, .002))


@tex
def Decal_Footprints():
    """Four muddy prints on 2.4 x 0.6 m, each paler than the one before; the third slips."""
    S, px, N = (512, 2048), 2048 / 2.4, "Decal_Footprints"
    n = lambda s, **k: fbm(S, N + s, **k)
    m, f, L = n("m", lo=6, hi=90, beta=1.3), n("f", lo=60, beta=.7), Layers(S)
    for k in range(4):
        side = 1 if k % 2 else -1
        a = sole(S, (.24 + k * .62) * px, (.30 + side * .085) * px, px, side, .14)
        if k == 2:
            a = np.maximum(a, ndi.uniform_filter1d(a, 60, axis=1, origin=-28) * .8)
        a = a * ss(m * .7 + f * .45, .22 + k * .07, .48 + k * .09)
        L.add(lerp(srgb("#3b2f21"), srgb("#5a4a35"), f), np.clip(a, 0, 1) * (.86 - .16 * k), .78 - .1 * f, .6)
        L.add("#4b3f2f", np.clip(blur(a, 9) - a * .4, 0, 1) * .30, .6)
    L.save(N, px)


@tex
def Decal_WheelTracks():
    """Two tyre lines of the chair (57 cm apart) and its wobbling castors on 3.2 x 0.8 m, damp dirt that breaks off as it dries."""
    S, px, N = (512, 2048), 640, "Decal_WheelTracks"
    n = lambda s, **k: fbm(S, N + s, **k)
    y = ((np.arange(512) + .5) / px)[:, None]
    x = ((np.arange(2048) + .5) / px)[None]
    m, f, L = n("m", lo=5, hi=90, beta=1.3), n("f", lo=60, beta=.7), Layers(S)
    bend = .035 * np.sin(x * 1.7) + .012 * np.sin(x * 5.1 + 1)
    for k, (c, w, wv) in enumerate(((.115, .011, 0), (.685, .011, 0), (.20, .013, .018), (.60, .013, .015))):
        d = np.abs(y - c - bend - wv * np.sin(x * 9 + k))
        a = 1 - ss(d, w * .75, w)
        tread = ss(np.abs((x * 48 + np.sign(y - c - bend) * .25) % 1 - .5), .10, .20) if k < 2 else 1
        a = a * (.45 + .55 * tread) * ss(m * .8 + f * .4 - x * .06, .24, .52)
        L.add(lerp(srgb("#352b1f"), srgb("#544632"), f), a * (.72 if k < 2 else .5), .74, .3)
    end = ss(x, 0, .25) * (1 - ss(x, 2.7, 3.2))
    for q in ("C", "A", "R", "H"):
        v = getattr(L, q)
        setattr(L, q, v * (end[..., None] if v.ndim == 3 else end))
    L.save(N, px)


# ---------------------------------------------------------------------------------------------------------------- walls
@tex
def Decal_LeakA():
    """Water from the ceiling joint, 1.6 x 1.6 m: brown tide lines, runs that follow gravity, lime at the edges."""
    S, px, N = (1024, 1024), 640, "Decal_LeakA"
    n = lambda s, **k: fbm(S, N + s, **k)
    y, x = (np.mgrid[0:1024, 0:1024] + .5) / px
    m, f, L = n("m", lo=4, hi=60, beta=1.5), n("f", lo=50, beta=.8), Layers(S)
    side = 1 - ss(np.abs(x - .8) + (m - .5) * .5, .30, .74)
    depth = (.25 + .85 * fbm((8, 1024), N + "d", lo=2, hi=14, beta=1.4)[4][None]) * side
    q = depth - y + (m - .5) * .12
    wet = ss(q, -.02, .30) * side
    L.add("#6a5638", wet * .42 * (.5 + .5 * m), .70)
    for t, a in ((0, .55), (.07, .30), (.15, .38)):
        L.add("#4c3719", np.exp(-((q - t) / .010) ** 2) * a * side * (.4 + .6 * f), .66)
    src = (rng(N).random((1024, 1024)) < .0009) * (y < .5) * side * 60
    wander = (n("wa", lo=1, hi=12, ax=1, ay=2.5) - .5) * 26
    run = np.clip(drips(src, 230, .9, wander) * 1.8, 0, 1) + .8 * np.clip(drips(src * (n("k") > .55), 420, 1.6, wander) * 1.6, 0, 1)
    fade = 1 - ss(y, 1.1, 1.58)
    L.add("#3c2c17", run * .62 * fade * side, .52, .05)
    L.add("#b7ac93", np.clip(blur(run, 2.5) - run * .8, 0, 1) * .35 * fade * side, .8, .15)
    L.add("#1f2119", ss(n("mo", lo=20, hi=200, beta=.9) * side * ss(.45 - y, 0, .4), .52, .68) * .75, .9, .12)      # mould under the ceiling
    L.save(N, px)


@tex
def Decal_PosterRemains():
    """0.8 x 1.0 m: a health poster torn off by hand. Paper stuck along two edges, glue strokes, tape corners, paler paint where it hung."""
    S, px, N = (1024, 820 // 4 * 4), 1024, "Decal_PosterRemains"
    n = lambda s, **k: fbm(S, N + s, **k)
    y, x = (np.mgrid[0:S[0], 0:S[1]] + .5) / px
    m, f, g, L = n("m", lo=4, hi=60, beta=1.5), n("f", lo=60, beta=.8), n("g", lo=2, hi=10, beta=1.6), Layers(S)
    inside = ss(np.minimum(np.minimum(x - .07, .73 - x), np.minimum(y - .06, .94 - y)), 0, .003)
    L.add("#b7b8a2", inside * .20, .55)                                                       # clean rectangle
    brush = fbm(S, N + "b", lo=4, hi=300, ax=.12, ay=1, beta=1.0)
    L.add("#a58c5c", inside * ss(g * .6 + brush * .5, .58, .78) * .55, .36, .12)              # yellowed paste
    edge = np.minimum(np.minimum(x - .07, .73 - x), np.minimum(y - .06, (.94 - y) * 2.2))
    p = inside * ss(.11 - edge + (g - .5) * .34 + (m - .5) * .22 + (f - .5) * .025, .0, .006)
    im = Image.new("L", (S[1], S[0]), 0)
    d = ImageDraw.Draw(im)
    d.rectangle((80, 74, 740, 200), fill=255)
    d.text((104, 92), "VEREM", font=font(FONT, 96), fill=0)
    for k, t in enumerate(("Erken teşhis hayat kurtarır.", "Öksürük 3 haftayı geçtiyse", "göğüs filmi çektiriniz.", "", "Poliklinik: Zemin kat", "Hafta içi 08.30 - 12.00")):
        d.text((104, 640 + k * 46), t, font=font(FONT_R, 34), fill=200)
    ink = np.asarray(im, "f4") / 255
    paper = lerp(srgb("#cfc4a2"), srgb("#a8966b"), np.clip(m * .7 + g * .5 - .1, 0, 1))
    paper = lerp(paper, np.where((y < .21)[..., None], srgb("#7c2f26"), srgb("#2c2a27")), ink * .85 * (.6 + .4 * f))
    fuzz = p * (1 - np.clip(blur(p, 5) * 1.5 - .5, 0, 1))
    L.add(paper, p, .82, .25)
    L.add("#d9d2bb", fuzz * .75, .9)                                                          # torn, fibrous edge without print
    L.add("#40382a", np.clip(blur(p, 6) - p, 0, 1) * .35, .8)
    for cx, cy in ((.08, .07), (.72, .07), (.72, .93)):
        t = ss(.045 - np.maximum(np.abs(x - cx), np.abs(y - cy) * 2.2), 0, .002)
        L.add("#a8884f", t * .75, .28, .1)
    L.save(N, px)


@tex
def Decal_ScrewHoles():
    """0.4 x 0.4 m: where a bracket hung: plugs, one broken-out hole, rust tears, pencil marks."""
    S, px, N = (512, 512), 1280, "Decal_ScrewHoles"
    n = lambda s, **k: fbm(S, N + s, **k)
    y, x = (np.mgrid[0:512, 0:512] + .5) / px
    m, f, L = n("m", lo=4, hi=60, beta=1.5), n("f", lo=50, beta=.8), Layers(S)
    pts = ((.12, .12, .004, .006), (.28, .115, .0045, .022), (.12, .27, .004, .009), (.275, .275, .004, .004))
    src = np.zeros(S, "f4")
    for cx, cy, r, brk in pts:
        d = np.hypot(x - cx, y - cy)
        L.add("#bdb39c", 1 - ss(d + (m - .5) * .016, brk * .9, brk + .002), .9, -1.2)
        L.add("#0d0b09", 1 - ss(d, r * .8, r), .9, -3)
        L.add("#9d9a90", np.exp(-((d - r * 1.05) / .0009) ** 2) * .5, .5)
        src += (d < r) * 1.0
    run = np.clip(drips(src, 70, 1.4, (n("w", lo=2, hi=14) - .5) * 8) * 3.2, 0, 1) * (1 - ss(y, .30, .395))
    L.add("#5b3015", run * .62, .7)
    L.add("#4c4a46", ss(.0011 - np.abs(y - .118 - (x - .2) * .01), 0, .0006) * ss(x, .10, .105) * (1 - ss(x, .30, .31)) * f * .5, .6)
    L.save(N, px)


@tex
def Decal_Scuffs():
    """2.0 x 0.5 m at bumper height: trolley corners and beds rubbed black rubber and bare plaster into the wall."""
    S, px, N = (512, 2048), 1024, "Decal_Scuffs"
    n = lambda s, **k: fbm(S, N + s, **k)
    y = ((np.arange(512) + .5) / px)[:, None]
    m, f, L = n("m", lo=3, hi=50, ax=.5, beta=1.4), n("f", lo=60, beta=.8), Layers(S)
    env = np.exp(-((y - .27) / .10) ** 2) * ss(n("e", lo=1, hi=6), .3, .7)
    a = sum(np.clip(scratches(S, k, N + str(i), lo, hi, 0, dv, w, .12), 0, 1) * q for i, (k, lo, hi, dv, w, q) in enumerate(((170, 60, 900, .05, 2, .8), (60, 40, 420, .07, 5, .7), (500, 10, 200, .12, 1, .7))))
    L.add("#24211d", np.clip(a, 0, 1) * env * (.4 + .6 * f) * .75, .5)
    g = np.clip(scratches(S, 26, N + "g", 60, 500, 0, .05, 4, .08), 0, 1) * env * ss(m, .4, .6)
    L.add("#b9ae97", g * .9, .9, -.7)
    x = ((np.arange(2048) + .5) / px)[None]
    s_ = ss(x, 0, .15) * (1 - ss(x, 1.85, 2.0))
    L.C, L.A, L.R, L.H = L.C * s_[..., None], L.A * s_, L.R * s_, L.H * s_
    L.save(N, px)


@tex
def Decal_HandGrime():
    """0.6 x 0.6 m around switches and handles: greasy halo, smeared finger strokes."""
    S, px, N = (512, 512), 853, "Decal_HandGrime"
    n = lambda s, **k: fbm(S, N + s, **k)
    y, x = (np.mgrid[0:512, 0:512] + .5) / px
    m, f, L = n("m", lo=3, hi=40, beta=1.5), n("f", lo=50, beta=.8), Layers(S)
    d = np.hypot((x - .3) * 1.15, y - .32) + (m - .5) * .12
    L.add("#2e261b", (1 - ss(d, .06, .27)) * (.10 + .22 * m), .42)
    r = rng(N)
    for k in range(22):
        cx, cy, an, ln = r.normal(.3, .07), r.normal(.31, .08), r.normal(1.4, .5), r.uniform(.015, .10)
        u, v = (x - cx) * np.cos(an) + (y - cy) * np.sin(an), -(x - cx) * np.sin(an) + (y - cy) * np.cos(an)
        L.add("#241c12", ss(.0085 - np.abs(v), 0, .0085) * ss(u, 0, .02) * (1 - ss(u, ln * .4, ln)) * r.uniform(.05, .16) * (.5 + .5 * f), .38)
    L.save(N, px)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    for k, f in REG.items():
        if a and k not in a:
            continue
        if not a and "--force" not in sys.argv and os.path.exists(os.path.join(TEX, f"T_{k}_ORM.png")):
            continue
        print(k)
        f()
