"""Tiling / unique surface textures. Usage: tex_surfaces.py [names...] (default: all missing).  --force rebuilds."""
import sys
from texcore import *

REG = {}


def tex(f):
    REG[f.__name__] = f
    return f


def base(S, c):
    return np.broadcast_to(srgb(c), (*S, 3)).astype("f4").copy()


# ---------------------------------------------------------------- stone, concrete
def scan(sid, kind, n=2048):
    """Greyscale or RGB map of a downloaded Poly Haven texture (CC0, see SourceArt/ThirdParty/licenses.json)."""
    import glob
    f = sorted(glob.glob(f"{TEX}/../ThirdParty/polyhaven/{sid}/*_{kind}_*k.jpg"))[-1]
    return np.asarray(Image.open(f).convert("RGB" if kind == "diff" else "L").resize((n, n), Image.LANCZOS), "f4") / 255


@tex
def Hos_Terrazzo():
    """2 x 2 m cast terrazzo, 1 m slabs: warm-grey binder with black, brown, grey and bone chips 3-25 mm, ground flat.
    Micro relief and roughness detail from the Poly Haven scan terrazzo_tiles (CC0). Mean albedo about 0.17."""
    S, px, N = (2048, 2048), 1024, "Hos_Terrazzo"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=7), n("m", lo=6, hi=90, beta=1.5), n("f", lo=90, beta=.7)
    d = scan("terrazzo_tiles", "diff").mean(2)
    det = np.clip(d / (blur(d, 30) + .01), .5, 1.6)
    col = lerp(srgb("#6f6a60"), srgb("#87806f"), np.clip(mid * .6 + fine * .5 - .1, 0, 1)) * det[..., None]
    H = fine * .06
    pal = [srgb(c) for c in ("#2a2826", "#8d8676", "#5f584d", "#b3aa94", "#3f3b35", "#7d6748", "#393b3f", "#b9b09a", "#57534e", "#5a4833", "#1c1b1b")]
    wts = np.array([.19, .09, .14, .06, .15, .08, .10, .04, .07, .05, .10])
    chipm = np.zeros(S, "f4")
    wx, wy = (n("wx", lo=30, hi=260, beta=1) - .5) * 9, (n("wy", lo=30, hi=260, beta=1) - .5) * 9
    for k, (cells, gap, keep, scale) in enumerate(((120000, 1.5, .40, 1), (34000, 2.6, .40, 1), (13000, 4.6, .22, 1))):
        e, c, _ = voronoi(S, cells, N + f"v{k}", scale)
        e, c = warp(e, wx, wy), warp(c, wx, wy)
        m = ss(e, gap - .8, gap + .8) * (np.modf(c * 977)[0] < keep)
        idx = np.searchsorted(np.cumsum(wts) / wts.sum(), np.modf(c * 131.7)[0]).clip(0, len(pal) - 1)
        cc = np.stack(pal)[idx] * (.80 + .40 * np.modf(c * 53.3)[0])[..., None] * (.82 + .36 * fine)[..., None]
        col = lerp(col, cc, m * .80)
        chipm = np.maximum(chipm * (1 - m), m)
    H = H + chipm * .035
    y, x = np.mgrid[0:2048, 0:2048]
    j = np.minimum(np.abs((x + 512) % 1024 - 512), np.abs((y + 512) % 1024 - 512)) + (mid - .5) * 1.6
    joint = 1 - ss(j, 1.4, 3.0)
    slab = ((x // 1024) + 2 * (y // 1024)) % 4
    col = col * np.array([1.0, .88, .93, 1.06])[slab][..., None]
    col = lerp(col, srgb("#25221e"), joint * .85)
    halo = (1 - ss(j, 2, 60)) * (.2 + .8 * mid)
    e, _, _ = voronoi(S, 22, N + "crk", 2)
    e = e + (mid - .5) * 46 + (n("cw", lo=20, hi=200) - .5) * 14
    crack = (1 - ss(np.abs(e), .4, 1.6)) * ss(n("cm", lo=1, hi=4), .58, .72)
    pits = ss(n("pit", lo=70, hi=420, beta=.6), .90, .95)
    dirt = np.clip(halo * .55 + ss(lowf * .6 + mid * .5, .5, .95) * .5, 0, 1)
    col = lerp(col, srgb("#3a332a"), dirt * .45)
    col = lerp(col, srgb("#1a1815"), np.clip(crack * .9 + pits * .6, 0, .9))
    H = H - joint * .55 - crack * .5 - pits * .3 + (lowf - .5) * 1.6 + (n("und", lo=3, hi=18, beta=1.6) - .5) * 1.1        # hand-ground, so never quite flat
    smear = n("sm", lo=4, hi=300, ax=.25, beta=1.2)
    sr = scan("terrazzo_tiles", "rough")
    rough = .30 + (sr - sr.mean()) * .5 + dirt * .16 + (smear - .5) * .14 + (fine - .5) * .05 + crack * .3 + pits * .3 + joint * .25 - chipm * .05
    print("  albedo", float((col @ np.array([.2126, .7152, .0722], "f4")).mean()))
    save_bc("T_" + N, col)
    save_n("T_" + N, H, px, .9)
    save_orm("T_" + N, ao_from(H, px, 4, .5), np.clip(rough, .14, .9))


def puddle(N, thr, stretch):
    """Standing water on terrazzo as a decal: dark film, mirror-smooth, slow ripples (3-15 cm, under 0.2 mm high) that pull reflections into streaks."""
    S = (1024, 1024)
    n = lambda s, **k: fbm(S, N + s, **k)
    y, x = np.mgrid[0:1024, 0:1024] / 511.5 - 1
    r = np.sqrt(x * x + y * y)
    f = (1 - r) * 1.15 + (n("a", lo=1, hi=5, beta=1.8, ax=stretch) - .5) * 1.5 + (n("b", lo=4, hi=13, beta=1.8) - .5) * .34 - thr
    f = f - ss(r, .80, .98) * 2
    a = ss(f, 0, .16)                                       # thin damp rim, then a closed film
    rim = np.exp(-((f - .05) / .05) ** 2)
    col = lerp(srgb("#26231f"), srgb("#3a342b"), n("c", lo=2, hi=40))
    H = (n("r1", lo=5, hi=22, beta=1.2) - .5) * .30 + (n("r2", lo=18, hi=60, beta=1.0) - .5) * .07 + rim * .10
    silt = ss(n("s", lo=30, hi=400, beta=.8), .72, .95) * .10
    save_bc("T_" + N, col, a * (.50 + .10 * n("d", lo=2, hi=12)) + rim * .08)
    save_n("T_" + N, H, 640, 1.0, wrap=False)
    save_orm("T_" + N, np.ones(S, "f4"), np.clip(.035 + silt + rim * .12 + (1 - a) * .25, .02, .5))


@tex
def Decal_PuddleA():
    puddle("Decal_PuddleA", .62, 1.0)


@tex
def Decal_PuddleB():
    puddle("Decal_PuddleB", .56, 1.7)


@tex
def Hos_Ceiling():
    """4 x 4 m: distempered plaster ceiling, water stains with tide rings, rotted patches where it has come down to the concrete.
    Detail from the Poly Haven scans worn_plaster_wall, rough_plaster_broken and dirty_concrete (CC0)."""
    S, px, N = (2048, 2048), 512, "Hos_Ceiling"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine, grain = n("l", lo=1, hi=6), n("m", lo=6, hi=90, beta=1.6), n("f", lo=60, hi=900, beta=1), n("g", lo=300, beta=.2)
    flat = lambda a, k: np.clip(a / (blur(a, k) + .01), .4, 1.9)
    rep = lambda a, k: np.roll(np.tile(a[::k, ::k], (k, k)), (311, 177), (0, 1))                       # 2 m scans at real scale
    pl, br, cc = [rep(flat(scan(i, "diff").mean(2), 40), 2) for i in ("worn_plaster_wall", "rough_plaster_broken", "dirty_concrete")]
    drift = n("dr", lo=1, hi=12, ax=1.8, beta=1.8)
    t = lowf * .30 + drift * .40 + mid * .26 + fine * .04
    d = t + (br - 1) * .10 + (n("sh", lo=10, hi=160, beta=1.2) - .5) * .12 - .625
    paint = 1 - ss(d, -.006, .006)
    deep = ss(d, .06, .09)
    base = lerp(srgb("#b3a88e"), srgb("#978a72"), np.clip(lowf * .6 + mid * .5, 0, 1)) * (.55 + .45 * pl)[..., None] * (1 + (fine - .5) * .08)[..., None]
    scratch = lerp(srgb("#8f8571"), srgb("#6f6658"), mid) * br[..., None]
    conc = lerp(srgb("#67615a"), srgb("#47423c"), np.clip(mid * .7 + (grain - .5) * .7, 0, 1)) * cc[..., None]
    rust = ss(n("ru", lo=3, hi=60, beta=1.5), .55, .85)
    col = lerp(scratch, conc, deep)
    col = lerp(col, srgb("#5e3b22"), rust * .60)
    col = lerp(col, base, paint)
    stain = ss(t, .46, .66)
    col = lerp(col, col * srgb("#8f6d45") * 1.45, stain * .85)
    for a, w_, s_ in ((.47, .008, .55), (.525, .006, .35), (.575, .010, .5)):
        col = lerp(col, srgb("#4d3820"), np.exp(-((t + (fine - .5) * .02 - a) / w_) ** 2) * s_ * ss(n("rg", lo=2, hi=18), .3, .6))
    col = lerp(col, srgb("#231d16"), ss(n("mo", lo=20, hi=400, beta=1) + stain * .25, .84, 1.02) * .7)
    e, _, _ = voronoi(S, 60, N + "ck", 2)
    e = warp(e, (mid - .5) * 60, (n("c2", lo=8, hi=90) - .5) * 40)
    crack = (1 - ss(e, .3, 1.5)) * ss(n("cm", lo=1, hi=6), .5, .7) * paint
    col = lerp(col, srgb("#2a241c"), crack * .7)
    g_ = lambda a, k: ndi.gaussian_filter(a, k, mode="wrap")
    edge = np.clip(g_(1 - paint, 2.4) - g_(1 - paint, .5), 0, 1) * paint
    col = lerp(col, srgb("#c4baa2"), edge * .55)
    H = lerp((br - 1) * 1.6 + (grain - .5) * .5 - deep * 3.0, 2.2 + (lowf - .5) * 3 + (mid - .5) * .9 + (pl - 1) * .5, paint) + edge * 1.8 - crack * .8
    print("  albedo", float((col @ np.array([.2126, .7152, .0722], "f4")).mean()))
    save_bc("T_" + N, col)
    save_n("T_" + N, blur(H, .6), px, 1.1)
    save_orm("T_" + N, ao_from(H, px, 12, .25), np.clip(.86 + (fine - .5) * .15 - stain * .14, 0, 1))


@tex
def Hos_Concrete():
    """2 x 2 m damp cast concrete: board marks, bug holes, efflorescence."""
    S, px, N = (2048, 2048), 1024, "Hos_Concrete"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine, grain = n("l", lo=1, hi=6), n("m", lo=6, hi=90, beta=1.6), n("f", lo=60, hi=900, beta=1), n("g", lo=300, beta=.2)
    col = lerp(srgb("#77726a"), srgb("#544f48"), np.clip(lowf * .5 + mid * .5 + (grain - .5) * .4, 0, 1))
    y = np.arange(2048)[:, None]
    b = np.abs((y + (mid - .5) * 5 + 128) % 256 - 128)
    board = 1 - ss(b, 1, 4)
    holes = ss(n("h", lo=40, hi=240, beta=.8), .86, .90)
    damp = ss(lowf * .7 + mid * .3, .55, .75)
    col = col * (1 - .50 * damp)[..., None]
    eff = np.exp(-((lowf * .7 + mid * .3 - .55) / .022) ** 2) * ss(fine, .3, .7)
    col = lerp(col, srgb("#a9a494"), eff * .5)
    col = lerp(col, srgb("#27231e"), np.clip(holes * .7 + board * .35, 0, .8))
    H = (fine - .5) * .5 + (grain - .5) * .3 + (mid - .5) * .8 - holes * 2.2 + board * .7
    save_bc("T_" + N, col)
    save_n("T_" + N, blur(H, .6), px, 1)
    save_orm("T_" + N, ao_from(H, px, 6, .35), np.clip(.86 - damp * .45 + (fine - .5) * .2, .15, 1))


@tex
def Hos_Tile():
    """1.5 x 1.5 m, 15 cm glazed white wall tiles, crazed, chipped, brown grout and runs."""
    S, px, N = (2048, 2048), 1365.3, "Hos_Tile"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=6), n("m", lo=6, hi=90, beta=1.5), n("f", lo=90, beta=.8)
    T = 204.8
    y, x = np.mgrid[0:2048, 0:2048].astype("f4")
    ix, iy = np.floor(x / T).astype(int) % 10, np.floor(y / T).astype(int) % 10
    r = rng(N)
    v, tx, ty, miss = r.random((10, 10)), r.normal(0, 1, (10, 10)), r.normal(0, 1, (10, 10)), r.random((10, 10))
    fx, fy = x % T - T / 2, y % T - T / 2
    e = T / 2 - np.maximum(np.abs(fx), np.abs(fy))
    grout = 1 - ss(e, 2.0, 3.6)
    lip = ss(e, 2.5, 9)
    vv = v[iy, ix]
    lost = (miss[iy, ix] < .035)
    chip = ss(-e + n("ch", lo=8, hi=120) * 30, 8, 9.5) * (r.random((10, 10))[iy, ix] < .25)
    bad = np.clip(lost + chip, 0, 1)
    glaze = lerp(srgb("#c3bda9"), srgb("#a9a48d"), np.clip(vv * .8 + lowf * .3, 0, 1))
    eg, _, _ = voronoi(S, 1500, N + "cz", 1)
    craze = (1 - ss(eg, .3, 1.2)) * ss(vv, .5, .7)
    glaze = lerp(glaze, srgb("#5f4f36"), craze * .45)
    bis = lerp(srgb("#9a8a72"), srgb("#75685a"), mid)
    col = lerp(glaze, bis, bad)
    col = lerp(col, lerp(srgb("#51473a"), srgb("#2f2922"), mid), grout)
    soil = np.clip((1 - ss(e, 2, 34)) * (.25 + .75 * mid), 0, 1) * .6 + ss(lowf * .6 + mid * .4, .55, .8) * .5
    col = lerp(col, srgb("#4f4029"), np.clip(soil, 0, 1) * .55)
    run = drips(((e < 3) & (n("r", lo=30, hi=500) > .80)).astype("f4"), 130, 1.2, (mid - .5) * 14, True) * 7
    col = lerp(col, srgb("#56391f"), np.clip(run, 0, .55))
    H = lip * .9 + (tx[iy, ix] * fx + ty[iy, ix] * fy) / T * .7 - bad * 1.6 + bad * (fine - .5) * 1.0 + (lowf - .5) * .4
    H = H * (1 - grout) + grout * (-.4 + (fine - .5) * .4)
    save_bc("T_" + N, col)
    save_n("T_" + N, blur(H, .7), px, .9)
    save_orm("T_" + N, ao_from(H, px, 4, .4), np.clip(.14 + soil * .3 + bad * .6 + grout * .65 + (fine - .5) * .06, .05, 1))


@tex
def Hos_FloorTile():
    """1.6 x 1.6 m, 20 cm unglazed ceramic floor tiles, ochre/grey chequer, worn and grimy (rooms)."""
    S, px, N = (2048, 2048), 1280, "Hos_FloorTile"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=6), n("m", lo=6, hi=90, beta=1.5), n("f", lo=90, beta=.8)
    T = 256
    y, x = np.mgrid[0:2048, 0:2048].astype("f4")
    ix, iy = (x // T).astype(int), (y // T).astype(int)
    r = rng(N)
    v, t1, t2 = r.random((8, 8))[iy, ix], r.normal(0, 1, (8, 8))[iy, ix], r.normal(0, 1, (8, 8))[iy, ix]
    fx, fy = x % T - T / 2, y % T - T / 2
    e = T / 2 - np.maximum(np.abs(fx), np.abs(fy)) + (mid - .5) * 2
    grout = 1 - ss(e, 1.8, 3.8)
    col = np.where(((ix + iy) % 2 == 0)[..., None], srgb("#7d7058"), srgb("#5b574c")) * (.85 + .3 * v)[..., None]
    col = col * (.86 + .28 * fine)[..., None]
    worn = ss(n("w", lo=3, hi=120, beta=1.4), .55, .8)
    col = lerp(col, srgb("#8d836d"), worn * .3)
    dirt = np.clip((1 - ss(e, 2, 40)) * mid + ss(lowf * .5 + mid * .5, .5, .8) * .7, 0, 1)
    col = lerp(col, srgb("#2d271e"), dirt * .6)
    col = lerp(col, srgb("#201c17"), grout * .9)
    H = ss(e, 2, 7) * .6 + (t1 * fx + t2 * fy) / T * .5 + (fine - .5) * .06
    save_bc("T_" + N, col)
    save_n("T_" + N, blur(H, .6), px, 1)
    save_orm("T_" + N, ao_from(H, px, 4, .4), np.clip(.42 + dirt * .25 - worn * .12 + grout * .4, .1, 1))


@tex
def Hos_StoneDark():
    """1 x 1 m near-black polished stone skirting / sill, chipped arrises, scuffed."""
    S, px, N = (1024, 1024), 1024, "Hos_StoneDark"
    n = lambda s, **k: fbm(S, N + s, **k)
    mid, fine = n("m", lo=3, hi=60), n("f", lo=60, beta=.6)
    e, c, _ = voronoi(S, 24000, N, 1)
    col = lerp(srgb("#2b2a2a"), srgb("#4a4743"), np.modf(c * 77)[0] * .8) * (.8 + .4 * mid)[..., None]
    sc = scratches(S, 260, N, 20, 300, 0, .15, 1)
    dust = ss(mid, .5, .85)
    col = lerp(col, srgb("#7d7565"), np.clip(sc * .35 + dust * .22, 0, .6))
    save_bc("T_" + N, col)
    save_n("T_" + N, (mid - .5) * .5 + fine * .08 - sc * .08, px, 1)
    save_orm("T_" + N, np.ones(S, "f4"), np.clip(.24 + dust * .3 + sc * .3 + (fine - .5) * .1, .1, 1))


# ---------------------------------------------------------------- painted / bare metal
def painted_metal(N, paint, paint2, S=(1024, 1024), px=1024, rust=.30, under="#7b7a70", rough=.42, cells=5200, dirt=.4, chipscale=1.0, field=None, scr=160, tag="T_"):
    """Enamel over primer over steel: chips with pale primer lips, rust blooming and bleeding from them."""
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine, grain = n("l", lo=1, hi=6), n("m", lo=5, hi=80, beta=1.5), n("f", lo=50, beta=1), n("g", lo=200, beta=.2)
    e, c, _ = voronoi(S, cells, N + "v", 1)
    e, c = [warp(a, (mid - .5) * 14, (fine - .5) * 12) for a in (e, c)]
    f = lowf * .42 + mid * .46 + fine * .12 + (c - .5) * .13 * chipscale + (0 if field is None else field)
    d = f - (1 - rust)
    p = 1 - ss(d, -.005, .005)
    prim = ss(d + (mid - .5) * .2, .035, .045)
    rc = lerp(srgb("#6d3f20"), srgb("#2f1d13"), np.clip(mid * .5 + fine * .6 - .05, 0, 1))
    rc = lerp(rc, srgb("#93582b"), ss(grain * .6 + fine * .5, .68, .9) * .6)
    col = lerp(srgb(paint), srgb(paint2), np.clip(lowf * .7 + mid * .3, 0, 1)) * (.94 + .12 * fine)[..., None]
    bare = lerp(np.broadcast_to(srgb(under), (*S, 3)), rc, prim)
    col = lerp(bare, col, p)
    edge = np.clip(ndi.gaussian_filter(1 - p, 2.2, mode="wrap") - ndi.gaussian_filter(1 - p, .5, mode="wrap"), 0, 1) * p
    halo = np.clip(ndi.gaussian_filter(prim, 9, mode="wrap") * 1.5, 0, 1) * p
    bleed = np.clip(drips(prim * (n("b", lo=20, hi=300) > .55), 70, 1, (mid - .5) * 10, True) * 1.5, 0, 1) * p
    col = lerp(col, srgb("#6b4022"), np.clip(halo * .45 + bleed * .55, 0, .75))
    gr = ss(lowf * .4 + mid * .6, .42, .85)
    col = lerp(col, srgb("#2c261c"), gr * dirt)
    s1 = scratches(S, scr, N + "s", 15, 260, 0, .9, 1) * p
    col = lerp(col, srgb("#a7a493"), s1 * .35)
    H = p * .16 + edge * .35 + (1 - p) * prim * ((fine - .5) * .55 + (grain - .5) * .3) + (n("dent", lo=2, hi=12) - .5) * 1.0 + (n("op", lo=120, hi=420, beta=.5) - .5) * .05 * p - s1 * .05
    ro = lerp(.80 + (fine - .5) * .2, rough + (fine - .5) * .16 + gr * .16, p) + s1 * .1 + halo * .1
    save_bc(tag + N, col)
    save_n(tag + N, blur(H, .5), px, 1.1)
    save_orm(tag + N, ao_from(H, px, 3, .6), np.clip(ro, .1, 1), np.clip((1 - p) * (1 - prim) * .3 + s1 * .2, 0, 1))
    return col


@tex
def Hos_SteelFrame():
    painted_metal("Hos_SteelFrame", "#34393a", "#23282a", rust=.36, under="#6a6a62", rough=.40, dirt=.35)


@tex
def Hos_MetalCream():
    painted_metal("Hos_MetalCream", "#a39a83", "#85795f", rust=.30, under="#777567", rough=.36, dirt=.5)


@tex
def Hos_MetalGreen():
    painted_metal("Hos_MetalGreen", "#5c6d62", "#46564c", rust=.27, under="#8f8d7e", rough=.38, dirt=.42)


@tex
def Hos_MetalGrey():
    painted_metal("Hos_MetalGrey", "#6b6f6d", "#53575a", rust=.24, under="#8c8a80", rough=.44, dirt=.35)


@tex
def Hos_MetalBlack():
    painted_metal("Hos_MetalBlack", "#23221f", "#191816", rust=.24, under="#54504a", rough=.40, dirt=.15)


@tex
def Hos_MetalRed():
    painted_metal("Hos_MetalRed", "#7b2a20", "#5b1f18", rust=.28, under="#8b7f70", rough=.42, dirt=.35)


@tex
def Hos_Rust():
    painted_metal("Hos_Rust", "#6d5f4b", "#584a39", rust=.62, under="#5b5147", rough=.55, dirt=.3)


@tex
def Hos_Door():
    """Unique 0..1 sheet for a 105 x 210 cm door leaf (V up): rust creeps in from the edges and the lock, boot marks."""
    S = (2048, 1024)
    y, x = np.mgrid[0:2048, 0:1024].astype("f4")
    ex, ey = np.minimum(x, 1023 - x) / 975, np.minimum(y, 2047 - y) / 975       # metres from the edge
    ed = np.minimum(ex, ey)
    lock = np.exp(-(((x / 1024 - .92) * 1.05) ** 2 + ((1 - y / 2048 - .476) * 2.1) ** 2) / .012)
    foot = np.exp(-((2047 - y) / 975 / .16) ** 2)
    f = .42 * np.exp(-ed / .012) + .16 * np.exp(-ed / .05) + lock * .14 + foot * .10 - .06
    painted_metal("Hos_Door", "#637367", "#4c5d53", S=S, px=975, rust=.255, under="#96937f", rough=.36, dirt=.45, field=f, cells=9000, scr=320)


@tex
def Prop_Chrome():
    """1 m, worn chrome plate: hazed, pitted, peppered with rust, still mirror-like in places."""
    S, px, N = (1024, 1024), 1024, "Prop_Chrome"
    n = lambda s, **k: fbm(S, N + s, **k)
    mid, fine = n("m", lo=3, hi=60, beta=1.5), n("f", lo=40, beta=.9)
    pit = ss(fine * .55 + mid * .55, .74, .80)
    sc = scratches(S, 500, N, 10, 200, 0, 1.2, 1)
    col = lerp(srgb("#b7b5ae"), srgb("#85807a"), mid)
    col = lerp(col, lerp(srgb("#5c351b"), srgb("#2f1c11"), fine), pit * .92)
    haze = ss(mid, .3, .8)
    save_bc("T_" + N, col)
    save_n("T_" + N, pit * (fine - .3) * .5 - sc * .03, px, 1)
    save_orm("T_" + N, np.ones(S, "f4"), np.clip(.13 + haze * .20 + sc * .15 + pit * .6, .05, 1), 1 - pit * .92)


@tex
def Prop_Alu():
    """1 m, brushed grey aluminium / zinc plate, oxidised."""
    S, px, N = (1024, 1024), 1024, "Prop_Alu"
    n = lambda s, **k: fbm(S, N + s, **k)
    mid, br = n("m", lo=3, hi=60, beta=1.5), n("b", lo=4, hi=500, ax=8, beta=.5)
    sc = scratches(S, 300, N, 10, 300, 0, .9, 1)
    col = lerp(srgb("#98968f"), srgb("#66635c"), np.clip(mid * .8 + (br - .5) * .3, 0, 1))
    save_bc("T_" + N, col)
    save_n("T_" + N, (br - .5) * .05 - sc * .04 + (mid - .5) * .4, px, 1)
    save_orm("T_" + N, np.ones(S, "f4"), np.clip(.36 + mid * .25 + (br - .5) * .2 + sc * .1, .05, 1), np.clip(1 - ss(mid, .7, 1) * .5, 0, 1))


# ---------------------------------------------------------------- organic
@tex
def Hos_WoodDark():
    """1 x 1 m, V along the grain: dark varnish, worn pale at knocks, open pores."""
    S, px, N = (1024, 1024), 1024, "Hos_WoodDark"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid = n("l", lo=1, hi=5, ay=.3), n("m", lo=4, hi=60)
    x = np.arange(1024)[None] / 1024
    ph = x * 14 + (n("r", lo=1, hi=9, ay=5, beta=2.4) - .5) * 9
    ring = .5 + .5 * np.sin(2 * np.pi * ph)
    pore = ss(n("p", lo=30, hi=480, ay=9, beta=.5), .66, .84)
    fib = n("fi", lo=20, hi=500, ay=14, beta=.7)
    col = lerp(srgb("#4b2f1d"), srgb("#2b1a10"), np.clip(ring * .5 + fib * .4 + lowf * .25, 0, 1))
    col = lerp(col, srgb("#160d08"), pore * .6)
    wear = ss(n("w", lo=2, hi=200, beta=1.3) + (fib - .5) * .25, .70, .80)
    col = lerp(col, lerp(srgb("#7c5a3b"), srgb("#5d4029"), fib), wear * .8)
    s1 = scratches(S, 220, N, 15, 400, 1.57, .5, 1)
    col = lerp(col, srgb("#8d6d4c"), s1 * .4)
    col = lerp(col, srgb("#17120d"), ss(mid, .6, .9) * .4)
    save_bc("T_" + N, col)
    save_n("T_" + N, -pore * .12 - s1 * .1 - wear * .06 + (fib - .5) * .05 + (mid - .5) * .2, px, 1.2)
    save_orm("T_" + N, 1 - pore * .25, np.clip(.30 + wear * .38 + s1 * .2 + pore * .15 + (mid - .5) * .15, .1, 1))


@tex
def Prop_Leather():
    """0.5 m, brown leatherette: grain, stress cracks showing pale backing cloth, seat shine."""
    S, px, N = (1024, 1024), 2048, "Prop_Leather"
    n = lambda s, **k: fbm(S, N + s, **k)
    mid, fine = n("m", lo=2, hi=40, beta=1.6), n("f", lo=60, beta=.8)
    e, c, _ = voronoi(S, 22000, N, 1)
    e2, _, _ = voronoi(S, 420, N + "c", 1)
    e2 = warp(e2, (fine - .5) * 30, (mid - .5) * 40)
    crack = (1 - ss(e2, .6, 3.0 + mid * 4)) * ss(mid, .45, .62)
    tear = ss(n("t", lo=3, hi=70, beta=1.5) + crack * .1, .80, .82)
    col = lerp(srgb("#4a3122"), srgb("#2c1d15"), np.clip(mid * .7 + c * .3, 0, 1))
    col = lerp(col, srgb("#8a7254"), crack * .65)
    col = lerp(col, lerp(srgb("#8f8266"), srgb("#5f543f"), fine), tear)
    save_bc("T_" + N, col)
    save_n("T_" + N, ss(e, 0, 5) * .10 - crack * .35 - tear * .8 + tear * fine * .5 + (mid - .5) * 1.2, px, .9)
    save_orm("T_" + N, 1 - crack * .3, np.clip(.36 + mid * .18 + crack * .3 + tear * .45, .1, 1))


def cloth(N, a, b, stain="#5b4326", S=(1024, 1024), px=1024, amt=.5, T=8):
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=5), n("m", lo=4, hi=60, beta=1.6), n("f", lo=80, beta=.5)
    y, x = np.mgrid[0:S[0], 0:S[1]]
    wx, wy = np.sin(2 * np.pi * x / T), np.sin(2 * np.pi * y / T)
    weave = np.where(((x // (T // 2)) + (y // (T // 2))) % 2 == 0, np.abs(wy), np.abs(wx)).astype("f4")
    col = lerp(srgb(a), srgb(b), np.clip(mid * .7 + (fine - .5) * .4, 0, 1)) * (.86 + .2 * weave)[..., None]
    t = lowf * .6 + mid * .4
    col = lerp(col, srgb(stain), ss(t, .52, .72) * amt)
    col = lerp(col, srgb(stain) * .6, np.exp(-((t - .53) / .012) ** 2) * amt * .8)
    save_bc("T_" + N, col)
    save_n("T_" + N, weave * .12 + (n("w", lo=1, hi=9, beta=2.2) - .5) * 9 + (mid - .5) * 2.0, px, .9)
    save_orm("T_" + N, .75 + .25 * weave, np.clip(.86 + (fine - .5) * .1, 0, 1))


@tex
def Prop_Linen():
    cloth("Prop_Linen", "#aaa491", "#8a836f")


@tex
def Prop_Curtain():
    cloth("Prop_Curtain", "#94866a", "#75694f", amt=.35)


@tex
def Prop_Paper():
    """0.5 m of aged paper: foxing, soft folds."""
    S, px, N = (1024, 1024), 2048, "Prop_Paper"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=5), n("m", lo=4, hi=80, beta=1.5), n("f", lo=80, beta=.4)
    col = lerp(srgb("#b9ab87"), srgb("#96845e"), np.clip(lowf * .6 + mid * .5, 0, 1)) * (.94 + .12 * fine)[..., None]
    col = lerp(col, srgb("#6b4d2a"), ss(n("x", lo=20, hi=200, beta=.8), .84, .95) * .5)
    save_bc("T_" + N, col)
    save_n("T_" + N, (mid - .5) * .5 + (lowf - .5) * 2 + fine * .03, px, .8)
    save_orm("T_" + N, np.ones(S, "f4"), .85 + (fine - .5) * .1)


@tex
def Prop_Cork():
    S, px, N = (512, 512), 1024, "Prop_Cork"
    n = lambda s, **k: fbm(S, N + s, **k)
    e, c, _ = voronoi(S, 9000, N, 1)
    m = n("m", lo=2, hi=40)
    col = lerp(srgb("#7d5a38"), srgb("#4b341f"), np.modf(c * 37)[0]) * (.75 + .4 * m)[..., None]
    save_bc("T_" + N, col)
    save_n("T_" + N, ss(e, 0, 4) * .3 + np.modf(c * 91)[0] * .2, px, 1)
    save_orm("T_" + N, np.ones(S, "f4"), np.full(S, .9, "f4"))


def plastic(N, a, b, rough=.45, S=(512, 512), px=1024, dirt=.4, texm=.03):
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=6), n("m", lo=4, hi=60, beta=1.5), n("f", lo=100, beta=.2)
    sc = scratches(S, 120, N, 6, 120, 0, 1.2, 1)
    col = lerp(srgb(a), srgb(b), np.clip(lowf * .6 + mid * .4, 0, 1))
    g = ss(mid * .7 + lowf * .3, .45, .9)
    col = lerp(col, srgb("#2a231a"), g * dirt)
    col = lerp(col, srgb("#b9b09a"), sc * .16)
    save_bc("T_" + N, col)
    save_n("T_" + N, fine * texm - sc * .04 + (mid - .5) * .1, px, 1)
    save_orm("T_" + N, np.ones(S, "f4"), np.clip(rough + g * .2 + (fine - .5) * .12 + sc * .15, .08, 1))


@tex
def Prop_PlasticBeige():
    plastic("Prop_PlasticBeige", "#9b8a6b", "#7b6b50", .42, S=(1024, 1024), dirt=.5, texm=.05)


@tex
def Prop_PlasticBlack():
    plastic("Prop_PlasticBlack", "#1f1e1c", "#2b2926", .38, dirt=.2)


@tex
def Prop_Rubber():
    plastic("Prop_Rubber", "#22211f", "#34312d", .72, dirt=.35)


@tex
def Prop_Enamel():
    """Off-white vitreous enamel, chipped to black iron with rust halos (bed, mug, basins)."""
    painted_metal("Prop_Enamel", "#b9b4a2", "#9d9680", rust=.20, under="#2b2824", rough=.20, dirt=.36, cells=2600)


@tex
def Prop_Brass():
    S, px, N = (512, 512), 1024, "Prop_Brass"
    n = lambda s, **k: fbm(S, N + s, **k)
    m, f = n("m", lo=2, hi=50), n("f", lo=60, beta=.5)
    col = lerp(srgb("#a08144"), srgb("#4b3a20"), ss(m, .3, .8))
    save_bc("T_" + N, col)
    save_n("T_" + N, (m - .5) * .2 + f * .03, px, 1)
    save_orm("T_" + N, np.ones(S, "f4"), .28 + m * .4, 1 - ss(m, .6, .9) * .5)


@tex
def Hos_Rubble():
    """0.5 m broken plaster / dust, for debris meshes."""
    S, px, N = (1024, 1024), 2048, "Hos_Rubble"
    n = lambda s, **k: fbm(S, N + s, **k)
    m, f = n("m", lo=3, hi=80, beta=1.3), n("f", lo=60, beta=.5)
    save_bc("T_" + N, lerp(srgb("#a49b86"), srgb("#6d6454"), np.clip(m * .8 + (f - .5) * .5, 0, 1)))
    save_n("T_" + N, (m - .5) * 1.6 + (f - .5) * .5, px, .8)
    save_orm("T_" + N, np.ones(S, "f4"), np.full(S, .93, "f4"))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    for k, f in REG.items():
        if a and k not in a:
            continue
        if not a and "--force" not in sys.argv and os.path.exists(os.path.join(TEX, f"T_{k}_ORM.png")):
            continue
        print(k)
        f()
