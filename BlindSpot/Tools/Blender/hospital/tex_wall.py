"""T_Hos_Wall, _WallB, _WallC, _WallD: 4.0 m x 3.1 m, cream over petrol green, dado line at 1.25 m, 4096 x 2048.
Layers come from Poly Haven scans (CC0) that are re-coloured and re-assembled patch by patch, so no scan ever repeats;
the history on top (losses, damp, runs, mould, hand wear) is placed by height and by large masks.
All four share the same edge band: any order of them along a wall is seamless.
Usage: tex_wall.py common | A|B|C|D [preview.png]   ('common' first; it is cached)"""
import glob, sys
from texcore import *

HM, WM, DADO = 3.10, 4.0, 1.25
W_, H_ = 4096, 2048
PX, PY = W_ / WM, H_ / HM
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
SCAN = os.path.join(TEX, "..", "ThirdParty", "polyhaven")
Image.MAX_IMAGE_PIXELS = None


def scan(sid, kind, n=2048):
    f = sorted(glob.glob(f"{SCAN}/{sid}/*_{kind}_*k.jpg"))[-1]
    im = Image.open(f)
    im = im.convert("RGB" if kind in ("diff", "nor_dx") else "L").resize((n, n), Image.LANCZOS)
    return np.asarray(im, "f4") / 255


class Patches:
    """Stochastic re-assembly: every ~55 cm patch takes the scan from another place; patches meet along sharp noisy seams."""

    def __init__(self, seed, size=2.0, cell=.62, avoid=None):
        r = rng(seed)
        S = (H_, W_)
        nx, ny = round(WM / cell), round(HM / cell)
        y, x = np.mgrid[0:H_, 0:W_].astype("f4")
        jx, jy = (fbm(S, seed + "jx", lo=4, hi=120, beta=1.5) - .5) * .20, (fbm(S, seed + "jy", lo=4, hi=120, beta=1.5) - .5) * .20
        X, Y = x / PX, y / PY
        cx = (np.arange(nx)[None] + .5 + .5 * (np.arange(ny + 2) % 2)[:, None]) * WM / nx + r.uniform(-.1, .1, (ny + 2, nx))
        cy = (np.arange(ny + 2)[:, None] - .5) * HM / ny + r.uniform(-.1, .1, (ny + 2, nx))
        pts = np.stack([cx.ravel(), cy.ravel()], 1)
        P = np.concatenate([pts + [k * WM, 0] for k in (-1, 0, 1)])
        d, i = cKDTree(P).query(np.stack([(X + jx).ravel(), (Y + jy).ravel()], 1), k=2, workers=2)
        w = np.clip((d[:, 1] - d[:, 0]) / .05, 0, 1).reshape(S)
        self.w = (.5 + .5 * w).astype("f4")                      # weight of the nearest patch
        off = r.random((len(pts), 2)) * size
        if avoid:                                               # keep patch centres away from a feature of the scan (u range)
            for k in range(len(pts)):
                while avoid[0] < (((pts[k, 0] + off[k, 0]) / size) % 1) < avoid[1]:
                    off[k, 0] = r.random() * size
        n = 2048
        self.c = []
        for k in range(2):
            o = off[i[:, k] % len(pts)]
            u = ((X.ravel() + o[:, 0]) / size * n).astype(np.int64) % n
            v = ((Y.ravel() + o[:, 1]) / size * n).astype(np.int64) % n
            self.c.append((v.reshape(S), u.reshape(S)))

    def __call__(self, a):
        (v0, u0), (v1, u1) = self.c
        w = self.w[..., None] if a.ndim == 3 else self.w
        return a[v0, u0] * w + a[v1, u1] * (1 - w)


def grad(sid, k=1.0):
    n = scan(sid, "nor_dx") * 2 - 1
    z = np.maximum(n[..., 2], .3)
    return np.dstack([n[..., 0] / z, n[..., 1] / z]) * k            # DirectX: +g = surface rises towards the bottom of the image


def flat(a, s=60):
    """Remove large-scale tone, keep detail as a ratio around 1."""
    return np.clip(a / (ndi.gaussian_filter(a, s, mode="wrap") + 1e-3), .3, 2.2)


def make(seed, damp=1.0, loss=0.0):       # loss also adds large bare areas
    S = (H_, W_)
    z = ((H_ - .5 - np.arange(H_)) / H_ * HM).astype("f4")[:, None]
    n = lambda s, **k: fbm(S, seed + s, **dict(dict(ay=WM / HM), **k))
    lowf, mid, fine = n("low", lo=1, hi=8, beta=2), n("mid", lo=6, hi=90, beta=1.6), n("fine", lo=60, hi=900, beta=1.1)
    lum = lambda a: a @ np.array([.2126, .7152, .0722], "f4")

    # ---- scan layers ------------------------------------------------------------------------------------------------
    P1 = Patches(seed + "p1", 2.0, .8)
    d = scan("peeling_painted_wall", "diff")
    red = ndi.gaussian_filter(d[..., 0] - (d[..., 1] + d[..., 2]) / 2, .8, mode="wrap")
    gone = 1 - ss(red, .05, .13)                                  # cracks and flakes of the scanned paint
    l1 = lum(d)
    paint = np.where(gone > .5, ndi.gaussian_filter(l1, 25, mode="wrap"), l1)
    p_gone, p_det = P1(gone), P1(flat(paint, 40))
    p_wide = P1(ndi.gaussian_filter(gone, 14, mode="wrap"))
    p_g = P1(grad("peeling_painted_wall"))
    del d, red, l1, paint
    P2 = Patches(seed + "p2", 2.4, .9, avoid=(.40, .90))
    d = scan("worn_plaster_wall", "diff")
    sat = ndi.gaussian_filter((d.max(2) - d.min(2)) / (d.max(2) + .02), 2, mode="wrap")
    lw = lum(d)
    hole = ss(sat, .20, .30)
    hole[:, int(.63 * 2048):int(.76 * 2048)] = 0
    sd = np.clip(ndi.gaussian_filter(hole, 10, mode="wrap") * .6 + ndi.gaussian_filter(hole, 34, mode="wrap") * .4, 0, 1)
    w_sd, w_det, w_g = P2(sd), P2(flat(lw, 50)), P2(grad("worn_plaster_wall"))
    del d, sat, lw, hole, sd, P2
    P3 = Patches(seed + "p3", 1.8, .6)
    r_det, r_g = P3(flat(lum(scan("rough_plaster_broken", "diff")), 90)), P3(grad("rough_plaster_broken", 1.1))
    del P3
    P4 = Patches(seed + "p4", 2.2, .7)
    lm = lum(scan("worn_mossy_plasterwall", "diff"))
    moss = P4(1 - ss(flat(lm, 120), .45, .95))
    del P4, lm

    # ---- where the wall suffers -------------------------------------------------------------------------------------
    hx = fbm((8, W_), seed + 'hx', lo=1, hi=7, beta=1.5)[4][None]
    rise = ss(-z, -.20 - .95 * hx, .05) * (.35 + .65 * hx)                                   # rising damp
    leak = ss(z, 2.75 - 1.1 * hx[:, ::-1] ** 2, 3.1) * ss(n("lk", lo=1, hi=5), .45, .75)     # water from the ceiling
    kick = np.exp(-((z - .28) / .17) ** 2) * .5 + np.exp(-((z - .74) / .07) ** 2) * .35      # footrests, cart bumpers
    lip = np.exp(-((z - DADO + .05) / .07) ** 2) * .45                                       # thick paint edge lets go at the dado line
    # hand-painted line: nearly straight along a snapped string, the brush slips now and then, a second pass missed the first by a centimetre here and there
    wob = (fbm((8, W_), seed + "l1", lo=1, hi=5, beta=1.6)[4][None] - .5) * .009 + (fbm((8, W_), seed + "l2", lo=30, hi=260, beta=1.0)[4][None] - .5) * .004
    slip = fbm((8, W_), seed + "l4", lo=6, hi=60, beta=1.3)[4][None]
    wob = wob + ss(slip, .70, .84) * .016 - ss(1 - slip, .74, .88) * .010
    lap = ss(fbm((8, W_), seed + "l3", lo=2, hi=16)[4][None], .60, .66) * .012
    isg = 1 - ss(z - wob - (n("ln", lo=20, hi=400, beta=1) - .5) * .004, DADO - .0018, DADO + .0018)
    second = np.clip(1 - ss(z - wob - lap, DADO - .003, DADO + .003), 0, 1) * (1 - isg) * ss(n("br", lo=4, hi=400, ax=.12, beta=1), .35, .55)      # thin, streaky overlap
    clus = ss(n("cluster", lo=1, hi=5, beta=1.6), .52, .80)                                  # where the wall is sick at all: clean stretches in between
    rr = rng(seed + "areas")
    area = np.zeros(S, "f4")                                                                 # a few 30-60 cm fields that have lost everything
    yy, xx = np.arange(H_)[:, None], np.arange(W_)[None]
    qx, qy = (n("ax", lo=3, hi=60, beta=1.6) - .5) * .34, (n("ay", lo=3, hi=60, beta=1.6) - .5) * .34
    for k in range(3 + int(loss * 30)):
        ax_, az, rx_, rz = rr.uniform(.55, 3.45), rr.choice([.22, .45, .95, 1.22, 2.7], p=[.32, .22, .14, .20, .12]), rr.uniform(.16, .34), rr.uniform(.13, .26)
        area = np.maximum(area, np.exp(-(((xx / PX - ax_ + qx) / rx_) ** 2 + ((z - az + qy) / rz) ** 2) ** 1.5).astype("f4"))
    big = np.clip(clus * .55 + area * 1.35, 0, 1.5) * (.55 + .45 * n("big", lo=3, hi=30, beta=1.5))
    field = big * .62 - .10 * (1 - clus) + rise * .34 * damp + leak * .30 + (kick + lip) * .46 * isg * ss(mid, .3, .75) * (.25 + .75 * clus) + (lowf - .5) * .20 + loss
    # losses follow the outlines of the scans: field only decides how far they have grown
    score = field + w_sd * .62 + p_wide * .55 + (p_gone - .5) * .16 + (mid - .5) * .16 + (fine - .5) * .05
    thr = .70 - .085 * isg
    dd = score - thr
    top = 1 - ss(dd, -.006, .006)
    top = np.minimum(top, 1 - ss(p_gone * ss(field, .16, .34), .35, .6))                     # single flakes and open cracks
    under = (1 - ss(dd + (mid - .5) * .22, .07, .085)) * (1 - top)                           # older coat still holding on
    deep = ss(dd + (lowf - .5) * .15 + (r_det - 1) * .10, .26, .34) * (1 - ss(z, DADO - .1, DADO + .25) * (1 - area))       # bare render only low down or in the big areas                                              # skim coat gone
    g_ = lambda a, s: ndi.gaussian_filter(a, s, mode="wrap")
    edge = np.clip(g_(1 - top, 2.6) - g_(1 - top, .6), 0, 1) * top
    near = np.clip(g_(1 - top, 12) * 2.2, 0, 1) * top
    crack = p_gone * top * ss(field, .02, .22)

    # ---- colour -----------------------------------------------------------------------------------------------------
    one = np.ones((*S, 3), "f4")
    cream = lerp(srgb("#cbc5b4") * one, srgb("#b3aa96"), np.clip(lowf * .7 + mid * .3, 0, 1))
    green = lerp(srgb("#64786f") * one, srgb("#50625a"), np.clip(lowf * .6 + mid * .5, 0, 1))
    cream = lerp(cream, green * 1.12, second * .72)
    coat = lerp(cream, green, isg) * (p_det ** .8)[..., None] * (1 + (fine - .5) * .08)[..., None]
    fade = ss(n("fd", lo=2, hi=40, ay=.5, beta=1.6), .45, .85)
    coat = lerp(coat, coat * lerp(srgb("#e9dfc6") * one, srgb("#d9e2da"), isg) * 1.25, fade * .35)
    old = lerp(srgb("#a9b39c") * one, srgb("#c3b795"), ss(mid + (lowf - .5), .35, .65)) * (w_det ** .8)[..., None]
    plaster = lerp(srgb("#c9c0aa") * one, srgb("#a39a85"), np.clip(mid * .7 + rise * .5, 0, 1)) * (w_det ** .9)[..., None]
    render = lerp(srgb("#a29a89") * one, srgb("#837b6c"), fine) * r_det[..., None]
    col = lerp(plaster, render, deep)
    col = lerp(col, old, under)
    col = lerp(col, coat, top)
    col = lerp(col, srgb("#d8cfba"), edge * .7)

    # ---- history ----------------------------------------------------------------------------------------------------
    r = rng(seed + "src")
    brown, rust, soot = srgb("#4a3a26"), srgb("#6e4220"), srgb("#26231d")
    grime = np.clip(n("cl1", lo=1, hi=14, beta=1.7) * .6 + n("cl2", lo=10, hi=200, beta=1.3) * .45 + ss(z, 1.9, 3.1) * .42 - .36, 0, 1)
    col = col * lerp(np.ones(3, "f4"), srgb("#a3967c"), np.clip(grime * 1.0, 0, .9) * (1 - isg * .4))
    run = np.zeros(S, "f4")
    xs = np.arange(W_)
    for i in range(int(230 * damp)):
        x0, wd = r.random() * W_, 1.2 + r.exponential(4.5) if r.random() < .82 else 8 + r.exponential(20)
        L, amp = 40 + r.exponential(420), .06 + .50 * r.random() ** 3
        y0 = 0 if r.random() < .6 else (H_ - DADO * PY if r.random() < .4 else r.random() * .5 * H_)
        dx = np.abs((xs - x0 + W_ / 2) % W_ - W_ / 2)
        cols = np.where(dx < wd * 4)[0]
        t = (np.arange(H_) - y0)[:, None]
        prof = np.exp(-(dx[cols] / wd) ** 2) * .8 + np.exp(-((dx[cols] - wd) / (wd * .35 + .6)) ** 2) * .35
        run[:, cols] += 1.8 * (np.where(t >= 0, np.exp(-t / L) * (1 if y0 == 0 else ss(t, 0, 10 + 9 * wd)), 0) * prof[None] * amp).astype("f4")
    wander = (n("wan", lo=2, hi=30, ax=2) - .5) * 34
    run = ndi.map_coordinates(run, [np.broadcast_to(np.arange(H_, dtype="f4")[:, None], S), xs[None] + wander * .8], order=1, mode="grid-wrap")
    run = np.clip(run, 0, 1) * (.2 + .8 * ss(n("rb", lo=2, hi=120, ay=7), .25, .75))
    lost = 1 - top
    chips = ndi.binary_erosion(lost > .5, iterations=2) & (np.roll(lost, -3, 0) < .5) & (n("chip", lo=20, hi=300) > .60)
    weep = np.clip(drips(chips.astype("f4"), 110, .9, wander * .5) * 6, 0, 1)
    col = lerp(col, col * srgb("#a48b66") * 1.3, np.clip(run * 1.0, 0, .9))
    col = lerp(col, brown, ss(run, .30, 1.0) * .30)
    col = lerp(col, rust, np.clip(weep * .5, 0, .55))
    tide = lowf * .30 + mid * .25 + rise * .55 * damp + leak * .55
    wet = ss(tide, .55, .72)
    ring = np.exp(-((tide - .57) / .010) ** 2) * ss(n("rg", lo=2, hi=20), .4, .6)
    col = lerp(col, col * srgb("#b3a081") * 1.35, wet * .75)
    col = lerp(col, brown, ring * .32)
    mould = moss * ss(leak * .8 + rise * .45 + wet * .25 + (n("mo", lo=3, hi=60) - .5) * .9, .42, .85)
    col = lerp(col, soot, mould * .78)
    foot, ceil = ss(-z, -.30, -.02) * (.45 + .55 * mid), ss(z, 2.80, 3.08) * (.35 + .65 * lowf)
    col = lerp(col, soot, np.clip(foot * .50 + ceil * .55, 0, .7))
    hand = np.exp(-((z - 1.08) / .18) ** 2) * ss(n("hd", lo=2, hi=30), .5, .85)
    col = lerp(col, brown, hand * .22 * (.5 + .5 * fine))
    sc = scratches(S, 260, seed + "s1", 60, 900, 0, .05, 2) * np.exp(-((z - .72) / .22) ** 2)
    sc2 = scratches(S, 160, seed + "s2", 8, 110, .2, .8, 1) * ss(-z, -1.6, -.8)
    col = lerp(col, srgb("#1f201d"), np.clip(sc * .5, 0, .6) * top)
    col = lerp(col, srgb("#c4bda8"), np.clip(sc2 * .35, 0, .35) * top)
    col = lerp(col, soot, np.clip(crack * .62, 0, .7))
    col = lerp(col, col * .62, near * .45)

    # ---- relief: scan normals as gradients, weighted by layer, plus the paint thickness and curled lips --------------
    G = p_g * (top * (.55 + .45 * np.clip(p_wide * 3, 0, 1)))[..., None] + w_g * ((1 - top) * (1 - deep) * .9)[..., None] + r_g * (deep * (1 - top) * .9)[..., None]
    Hm = top * .75 + under * .30 + edge * 1.3 * ss(n("curl", lo=8, hi=80), .3, .7) + near * .5 * ss(mid, .4, .7) - deep * 1.6 - crack * .35 + isg * .08 * top
    Hm = Hm + (lowf - .5) * 2.0 + (n("trowel", lo=4, hi=40, beta=1.8) - .5) * 1.0
    rough = lerp(.66, .43, isg) + (p_det - 1) * -.25 + (fine - .5) * .16
    rough = lerp(.92 + (fine - .5) * .1, rough, np.maximum(top, under * .5))
    rough = rough - run * .12 - wet * .16 + foot * .12 + mould * .2 - hand * .08 + sc * .15
    return dict(col=np.clip(col, .012, .82), G=G, H=blur(Hm, .7), R=np.clip(rough, .16, .97), top=top, crack=crack)


def edge_mask():
    """1 inside, 0 in the band shared by all textures at x = 0 / 4 m; breaks along noise, so it reads as another patch."""
    x = (np.arange(W_) + .5) / PX
    d = np.minimum(x, WM - x)[None]
    k = fbm((H_, W_), "edge", lo=4, hi=200, beta=1.4) - .5
    return ss(d + k * .22 * ss(np.broadcast_to(d, k.shape), .02, .10), .10, .16)


def save(tag, L):
    n = "T_Hos_" + tag
    save_bc(n, L["col"])
    kx, ky = PX / 1000 * 1.1, PY / 1000 * 1.1
    gx = ndi.convolve1d(L["H"], [.5, 0, -.5], axis=1, mode="wrap") * kx
    gy = ndi.convolve1d(L["H"], [.5, 0, -.5], axis=0, mode="nearest") * ky
    nx, ny = L["G"][..., 0] - gx, L["G"][..., 1] - gy
    l = 1 / np.sqrt(nx * nx + ny * ny + 1)
    from texcore import _save
    _save(n + "_N", ((np.dstack([nx * l, ny * l, l]) * .5 + .5) * 255 + .5).astype("u1"))
    save_orm(n, ao_from(L["H"], PX, 6, .28) * (1 - L["crack"] * .5), L["R"], 0)
    Image.fromarray((L["top"] * 255).astype("u1")).save(os.path.join(CACHE, f"wall_{tag}_top.png"))


SPEC = {"A": ("Wall", 1.15, .03), "B": ("WallB", .85, .03), "C": ("WallC", 1.0, .07), "D": ("WallD", .75, .0)}

if __name__ == "__main__":
    a = sys.argv[1]
    cf = os.path.join(CACHE, "wall_common.npz")
    os.makedirs(CACHE, exist_ok=True)
    if a == "common":
        L = make("wallcommon", .9, 0)
        np.savez(cf, **{k: v.astype("f2") for k, v in L.items()})
    else:
        tag, damp, loss = SPEC[a]
        L, C, m = make("wall" + a, damp, loss), np.load(cf), edge_mask()
        for k in L:
            q = m[..., None] if L[k].ndim == 3 else m
            L[k] = L[k] * q + C[k].astype("f4") * (1 - q)
        save(tag, L)
    if len(sys.argv) > 2:
        Image.fromarray((enc(np.clip(L["col"], 0, 1)) * 255).astype("u1")).resize((1600, 1240)).save(sys.argv[2])
