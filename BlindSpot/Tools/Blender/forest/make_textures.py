"""Surface textures for L_Forest. Usage: python3 make_textures.py [name ...] [--force]. Pure numpy, cached per texture."""
import os
import sys
import time
import numpy as np
from tex_core import *

REG = {}


def tex(f):
    REG[f.__name__] = f
    return f


# ---- sprites ---------------------------------------------------------------
def leaf_sprite(cols):
    cols = np.array(cols, np.float32) / 255

    def f(u, v, rng):
        c = cols[rng.integers(len(cols))] * rng.uniform(.75, 1.15)
        wid = rng.uniform(.38, .55)
        v = v + rng.uniform(-.25, .25) * u * u
        edge = wid * np.sqrt(np.clip(1 - u * u, 0, 1)) * (1 - .35 * u)
        d = edge - np.abs(v)
        al = ss(0, .05, d) * (np.abs(u) < .98)
        vein = np.exp(-(v / .03) ** 2) * .7
        side = (.5 + .5 * np.sin((u - np.abs(v) * .9) * 26)) ** 6 * .35
        h = .10 + .10 * np.abs(v) / wid * rng.uniform(.3, 1.5) + .02 * side - .03 * vein
        spots = .5 + .5 * np.sin(u * rng.uniform(5, 14) + v * 9 + rng.random() * 9)
        rgb = c * (1 - .22 * side[..., None]) * (.9 + .12 * spots[..., None]) + vein[..., None] * .05
        return al.astype(np.float32), h, rgb * (1 - .35 * (1 - ss(0, .12, d)))[..., None]
    return f


def needle_sprite(cols):
    cols = np.array(cols, np.float32) / 255

    def f(u, v, rng):
        c = cols[rng.integers(len(cols))] * rng.uniform(.7, 1.2)
        v = v + rng.uniform(-.2, .2) * u * u
        w = .055
        al = ss(w * 1.3, w * .6, np.abs(v)) * (np.abs(u) < .97)
        h = .05 * np.sqrt(np.clip(1 - (v / w / 1.3) ** 2, 0, 1)) + .02
        return al.astype(np.float32), h, np.broadcast_to(c, u.shape + (3,))
    return f


def twig_sprite(cols, w0=.035):
    cols = np.array(cols, np.float32) / 255

    def f(u, v, rng):
        c = cols[rng.integers(len(cols))] * rng.uniform(.8, 1.2)
        v = v + .06 * np.sin(u * rng.uniform(2, 6) + rng.random() * 6)
        w = w0 * (1.1 - .6 * u) / 1.1
        q = np.clip(1 - (v / w) ** 2, 0, 1)
        return (ss(0, .3, q) * (np.abs(u) < .97)).astype(np.float32), .22 * np.sqrt(q), c * (.6 + .5 * np.sqrt(q))[..., None]
    return f


def stone_sprite(cols, hgt=.5):
    cols = np.array(cols, np.float32) / 255

    def f(u, v, rng):
        c = cols[rng.integers(len(cols))] * rng.uniform(.75, 1.2)
        a = np.arctan2(v, u)
        k = rng.random(6) * 6
        rad = .72 + .10 * np.sin(2 * a + k[0]) + .07 * np.sin(3 * a + k[1]) + .05 * np.sin(5 * a + k[2])
        r = np.hypot(u, v * rng.uniform(1, 1.5)) / rad
        top = np.clip(1 - r ** 2.6, 0, 1) ** .55
        h = hgt * top * (1 + (u * np.cos(k[3]) + v * np.sin(k[3])) * .25)
        g = .9 + .12 * np.sin(u * 13 + k[4]) * np.sin(v * 17 + k[5])
        return ss(1.0, .93, r).astype(np.float32), h, (c * g[..., None]) * (.55 + .45 * top[..., None])
    return f


BEECH = [(122, 74, 38), (104, 60, 32), (138, 92, 48), (88, 56, 34), (74, 50, 34), (128, 82, 36), (62, 44, 32), (96, 78, 44)]
NEEDLE = [(96, 66, 40), (78, 54, 34), (112, 80, 48), (60, 44, 30), (84, 70, 40)]


# ---- ground ----------------------------------------------------------------
@tex
def T_For_Ground():
    """Forest floor: humus, needles, wet beech leaves, twigs, moss. 2.5 m per tile."""
    S = 2048
    big = fbm(S, 1, 2.4, 2); fine = fbm(S, 2, 1.2, 16)
    H = big + fine * .35
    col = ramp(big * .5 + fine * .5, [(.2, (.13, .10, .075)), (.5, (.205, .155, .115)), (.8, (.29, .225, .165))])
    M = np.zeros((S, S), np.float32)
    cv = (col, H, M)
    splat(S, 9000, 11, needle_sprite(NEEDLE), (10, 24), cv)
    splat(S, 380, 12, leaf_sprite(BEECH), (22, 46), cv)
    splat(S, 120, 13, twig_sprite([(70, 56, 44), (92, 78, 62), (54, 42, 34)]), (50, 190), cv)
    splat(S, 7000, 14, needle_sprite(NEEDLE), (10, 26), cv)
    splat(S, 620, 15, leaf_sprite(BEECH), (22, 48), cv)
    splat(S, 60, 16, twig_sprite([(82, 68, 54), (60, 48, 38)]), (40, 130), cv)
    splat(S, 3500, 17, needle_sprite(NEEDLE), (10, 26), cv)
    mm = ss(.52, .66, fbm(S, 20, 2.6, 3)) * ss(.35, .6, fbm(S, 21, 1.4, 20)); fz = fbm(S, 22, .6, 60)
    col = mixc(col, ramp(fz, [(.2, (.12, .15, .06)), (.5, (.195, .225, .10)), (.85, (.31, .335, .16))]), mm)
    H = H + mm * (.12 + fz * .22)
    a = ao(H, 34)
    wet = ss(.45, .3, blur(H, 14) - big * .15)
    r = np.clip(.80 - .30 * wet - .22 * M + .1 * fine + .12 * mm, .22, 1)
    save("T_For_Ground", col * (.45 + .55 * a[..., None]), normal(blur(H, .7), 20), (a, r, 0))


@tex
def T_For_Mud():
    """Trampled wet path mud with stones, embedded leaves and standing-water film. 2.5 m per tile."""
    S = 2048
    b = fbm(S, 31, 2.6, 2); m = fbm(S, 32, 2.2, 7); f = fbm(S, 33, 1.5, 40)
    H = b * .9 + m * .75 + f * .16
    rng = np.random.default_rng(5)
    for _ in range(26):                       # boot scuffs: soft dents with a raised rim
        s = rng.uniform(75, 100); r = 150
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        a = rng.normal(np.pi / 2, .45)
        u = (xx * np.cos(a) + yy * np.sin(a)) / s
        v = (-xx * np.sin(a) + yy * np.cos(a)) / (s * .40 * (1 - .12 * np.cos(u * 3)))
        q = np.maximum(np.abs(u) ** 2.6 + np.abs(v) ** 2.6, 1e-6) ** (1 / 2.6)
        dent = -ss(1.02, .84, q) + .45 * np.exp(-((q - 1.12) / .13) ** 2)
        tread = ss(.9, .8, q) * (np.sin(u * 32) > .1) * .16
        ii = np.ix_((np.arange(-r, r + 1) + rng.integers(S)) % S, (np.arange(-r, r + 1) + rng.integers(S)) % S)
        H[ii] += (dent + tread) * .17 * rng.uniform(.35, 1)
    col = ramp(b * .3 + m * .5 + f * .2, [(.25, (.15, .115, .085)), (.5, (.235, .185, .14)), (.8, (.325, .262, .20))])
    M = np.zeros((S, S), np.float32)
    cv = (col, H, M)
    st = [(92, 88, 82), (110, 102, 92), (74, 70, 66), (124, 112, 98), (84, 74, 64)]
    splat(S, 2600, 41, stone_sprite(st, .10), (5, 13), cv)
    splat(S, 210, 42, stone_sprite(st, .24), (14, 38), cv)
    splat(S, 1500, 43, needle_sprite(NEEDLE), (10, 24), cv)
    splat(S, 150, 44, leaf_sprite(BEECH), (22, 44), cv)
    lvl = np.quantile(blur(H, 5), .24)
    water = ss(lvl + .02, lvl - .035, blur(H, 3))
    H2 = lerp(H, np.minimum(H, lvl), water)
    a = ao(H2, 30)
    col = col * (.5 + .5 * a[..., None]); col = mixc(col, col * .62, water)
    r = np.clip(.60 - .22 * ss(.55, .3, m) + .12 * f + .08 * M, .2, 1)
    save("T_For_Mud", col, normal(blur(H2, .8), 34), (a, lerp(r, .05, water), 0), size=1024)


def asphalt(name, seed, S, craze, leaves, bigc):
    na = 26000 if S == 2048 else 9000
    d, i = worley(S, na, seed, 2)
    rng = np.random.default_rng(seed + 1)
    st = ss(.5, 4.5, (d[1] - d[0]) * S)
    hid = rng.random(na)[i[0]]; tone = rng.random(na)[i[0]]
    big = fbm(S, seed + 2, 2.4, 2); fine = fbm(S, seed + 3, 1.0, 60)
    expo = ss(.38, .62, fbm(S, seed + 4, 2.0, 4))          # where the binder has worn off
    H = st * (.35 + .65 * hid) * (.35 + .65 * expo) * .16 + big * .5
    binder = np.array([.135, .135, .138], np.float32)
    stone = ramp(tone, [(0, (.21, .205, .20)), (.5, (.30, .29, .275)), (.85, (.38, .365, .34)), (1, (.47, .45, .42))])
    col = binder + (stone - binder) * (st * (.22 + .78 * expo) * (.4 + .6 * hid))[..., None]
    col = col * (.82 + .36 * big)[..., None]
    c1 = cracks(S, seed + 6, bigc, .0032, .16) * ss(.36, .48, fbm(S, seed + 7, 2, 2))
    c2 = cracks(S, seed + 8, 190, .0022, .05) * ss(craze, craze + .07, fbm(S, seed + 9, 2.2, 2))
    ck = np.clip(c1 + c2, 0, 1)
    H = H - ck * .30
    col = mixc(col, (.055, .05, .045), ck * .9)
    ms = blur(ck, 5) * 2.2 * ss(.5, .62, fbm(S, seed + 10, 2, 4)); col = mixc(col, (.17, .19, .08), np.clip(ms, 0, .75))
    patch = ss(.66, .675, fbm(S, seed + 11, 3.2, 2))
    col = mixc(col, col * .62, patch); H = H + patch * .035
    M = np.zeros((S, S), np.float32)
    cv = (col, H, M)
    splat(S, 700, seed + 12, needle_sprite(NEEDLE), (8 * S / 2048, 18 * S / 2048), cv)
    splat(S, leaves, seed + 13, leaf_sprite(BEECH), (17 * S / 2048, 32 * S / 2048), cv)
    lvl = np.quantile(blur(H, 7), .20)
    water = ss(lvl + .012, lvl - .03, blur(H, 5))
    H2 = lerp(H, np.minimum(H, lvl + H * .08), water)
    a = ao(H2, 34, (1.5, 4, 12))
    col = col * (.55 + .45 * a[..., None]); col = mixc(col, col * .5, water)
    r = np.clip(.46 - .16 * big + .16 * st * expo + .1 * fine - .05 * patch, .2, .9)
    save(name, col, normal(H2, 26 * S / 2048), (a, lerp(r, .045, water), 0))


@tex
def T_For_Asphalt():
    """Old wet chip-seal mountain road. 3 m per tile."""
    asphalt("T_For_Asphalt", 5100, 2048, .57, 34, 16)


@tex
def T_Ext_YardAsphalt():
    """Broken hospital yard paving: wide moss-filled cracks. 4 m per tile."""
    asphalt("T_Ext_YardAsphalt", 5200, 2048, .50, 26, 26)


@tex
def T_For_Gravel():
    S = 1024
    H = fbm(S, 71, 2.2, 3) * .5
    col = ramp(fbm(S, 72, 1.6, 8), [(.2, (.16, .13, .10)), (.8, (.28, .235, .19))])
    M = np.zeros((S, S), np.float32)
    cv = (col, H, M)
    st = [(112, 108, 100), (92, 88, 82), (132, 124, 112), (78, 72, 66), (120, 106, 92), (100, 100, 100)]
    splat(S, 5200, 73, stone_sprite(st, .13), (5, 11), cv)
    splat(S, 1500, 74, stone_sprite(st, .22), (9, 22), cv)
    splat(S, 60, 75, leaf_sprite(BEECH), (12, 24), cv)
    a = ao(H, 30, (2, 5, 12))
    save("T_For_Gravel", col * (.4 + .6 * a[..., None]), normal(blur(H, .6), 26), (a, np.clip(.55 + .2 * fbm(S, 76, 1, 20) - .1 * M, .2, 1), 0))


# ---- wood, bark, rock ------------------------------------------------------
@tex
def T_For_BarkSpruce():
    """Scaly red-grey spruce bark with lichen. V runs up the trunk, 1 m x 1 m."""
    S = 1024
    d, i = worley(S, 420, 81, 2, ax=1.0, ay=.62, warp_amt=.09, warp_seed=82)
    e = d[1] - d[0]
    rng = np.random.default_rng(83)
    lv = rng.random(420)[i[0]]; tn = rng.random(420)[i[0]]
    pl = ss(.0, .014, e)
    f = fbm(S, 84, 1.7, 10, ax=1.3, ay=.7); g = fbm(S, 85, 2.2, 3)
    H = pl * (.35 + .5 * lv) + ss(.0, .035, e) * .18 + f * .32 + g * .2
    d2, _ = worley(S, 2600, 86, 2, ay=.6, warp_amt=.04, warp_seed=87)
    H = H + ss(0, .006, d2[1] - d2[0]) * .14
    col = ramp(.45 * tn + .35 * f + .2 * lv, [(.15, (.215, .155, .12)), (.45, (.34, .265, .215)), (.8, (.47, .39, .325))])
    col = mixc(col, (.085, .062, .05), (1 - pl) * .85)
    lich = ss(.60, .70, fbm(S, 88, 1.8, 6)) * ss(.4, .6, f) * pl; col = mixc(col, (.40, .43, .36), lich * .6)
    ms = ss(.60, .75, fbm(S, 89, 2.4, 2)) * (1 - pl * .4); col = mixc(col, (.17, .20, .09), ms * .5)
    a = ao(H, 40, (2, 6, 16))
    save("T_For_BarkSpruce", col * (.4 + .6 * a[..., None]), normal(blur(H, .7), 22), (a, np.clip(.68 + .2 * f - .2 * g, .3, 1), 0))


@tex
def T_For_BarkBeech():
    """Smooth silver-grey beech bark: horizontal wrinkles, lenticels, lichen, water streaks."""
    S = 1024
    g = fbm(S, 91, 2.6, 2); f = fbm(S, 92, 1.3, 14); wr = fbm(S, 93, 1.6, 6, ax=.30, ay=1.6)
    H = g * .35 + f * .10 + wr * .5
    col = ramp(g * .5 + f * .3 + wr * .2, [(.25, (.27, .265, .245)), (.5, (.40, .395, .365)), (.8, (.54, .53, .49))])
    M = np.zeros((S, S), np.float32)
    rng = np.random.default_rng(94)
    for _ in range(420):
        r = 26; yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        l, w = rng.uniform(5, 20), rng.uniform(1.2, 2.6)
        q = np.exp(-((xx / l) ** 2 + (yy / w) ** 2) * 1.5)
        ii = np.ix_((np.arange(-r, r + 1) + rng.integers(S)) % S, (np.arange(-r, r + 1) + rng.integers(S)) % S)
        H[ii] += q * .12; M[ii] = np.maximum(M[ii], q)
    col = mixc(col, (.16, .14, .12), M * .5)
    spots = ss(.62, .67, fbm(S, 95, 1.5, 9)); col = mixc(col, (.56, .57, .50), spots * .55); H = H + spots * .05
    dk = ss(.58, .75, fbm(S, 96, 2.2, 2, ax=2.4, ay=.35)); col = mixc(col, (.15, .145, .125), dk * .65)
    gr = ss(.60, .78, fbm(S, 97, 2.4, 2)); col = mixc(col, (.22, .26, .13), gr * .5)
    a = ao(H, 24, (2, 6, 16))
    save("T_For_BarkBeech", col * (.55 + .45 * a[..., None]), normal(blur(H, .8), 15), (a, np.clip(.62 + .2 * f - .28 * dk, .25, 1), 0))


@tex
def T_For_DeadWood():
    """Bark-less weathered trunk: long grain checks, grey surface, rot stains."""
    S = 1024
    gr = fbm(S, 101, 1.7, 5, ax=1.0, ay=.05); g2 = fbm(S, 102, 1.2, 40, ax=1.0, ay=.04); b = fbm(S, 103, 2.4, 2)
    ck = ss(.63, .72, fbm(S, 104, 2.0, 10, ax=1.0, ay=.035))
    H = gr * .7 + g2 * .25 - ck * .8 + b * .2
    col = ramp(gr * .55 + g2 * .45, [(.2, (.22, .19, .165)), (.5, (.38, .345, .305)), (.8, (.54, .50, .45))])
    col = mixc(col, (.24, .165, .115), ss(.5, .75, b) * .65); col = mixc(col, (.05, .042, .036), ck * .9)
    gm = ss(.62, .75, fbm(S, 105, 2.2, 3)); col = mixc(col, (.17, .20, .09), gm * .5)
    a = ao(H, 26, (2, 5, 14))
    save("T_For_DeadWood", col * (.5 + .5 * a[..., None]), normal(blur(H, .6), 16), (a, np.clip(.66 + .2 * g2 - .1 * b, .3, 1), 0))


@tex
def T_For_WoodCut():
    """Split / broken pale wood and end grain (centre = rings)."""
    S = 512
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S - .5
    r = np.hypot(x, y) + (fbm(S, 111, 2.4, 1) - .5) * .06
    ring = .5 + .5 * np.sin(r * 2 * np.pi * 34); ang = np.arctan2(y, x); ray = fbm(S, 112, 1.2, 20)
    ck = np.zeros((S, S), np.float32)
    for a0 in (.3, 1.7, 2.9, 4.4, 5.3):
        da = np.abs((ang - a0 + np.pi) % (2 * np.pi) - np.pi)
        ck = np.maximum(ck, np.exp(-(da * r / .004) ** 2) * ss(.02, .1, r) * ss(.5, .3, r))
    H = ring * .3 + ray * .4 - ck
    col = ramp(ring * .55 + ray * .45, [(.1, (.36, .25, .155)), (.6, (.56, .43, .29)), (1, (.67, .54, .38))])
    col = mixc(col, (.10, .07, .05), ck * .9); col = mixc(col, (.25, .18, .125), ss(.3, .48, r) * .6)
    a = ao(H, 14, (2, 5))
    save("T_For_WoodCut", col * (.5 + .5 * a[..., None]), normal(H, 8), (a, np.clip(.6 + .2 * ray, 0, 1), 0))


@tex
def T_For_Rock():
    """Wet dark limestone/andesite with moss cushions. 2 m per tile."""
    S = 2048
    ph = fbm(S, 121, 2.3, 2)
    d, i = worley(S, 60, 122, 2, warp_amt=.22, warp_seed=123)
    fac = np.random.default_rng(124).random(60)[i[0]]
    d2, _ = worley(S, 700, 125, 2, warp_amt=.10, warp_seed=126); f = fbm(S, 127, 1.5, 12)
    H = ph * .9 + fac * .25 + d2[0] * 3.0 + f * .35 - np.exp(-((d[1] - d[0]) / .006) ** 2) * .35
    col = ramp(f * .5 + ph * .3 + fac * .2, [(.2, (.20, .195, .185)), (.5, (.32, .315, .30)), (.8, (.45, .44, .415))])
    li = ss(.60, .66, fbm(S, 128, 1.5, 8)); col = mixc(col, (.46, .48, .40), li * .6)
    mo = ss(.54, .68, fbm(S, 129, 2.2, 3)) * ss(.3, .55, fbm(S, 130, 1, 24)); fz = fbm(S, 131, .7, 90)
    col = mixc(col, ramp(fz, [(.2, (.11, .14, .055)), (.8, (.30, .34, .14))]), mo * .92); H = H + mo * (.08 + .2 * fz)
    a = ao(H, 60, (3, 9, 26))
    save("T_For_Rock", col * (.45 + .55 * a[..., None]), normal(blur(H, 1.0), 44), (a, np.clip(.46 + .2 * f + .35 * mo - .15 * ph, .2, 1), 0))


# ---- buildings -------------------------------------------------------------
def rust_layers(S, seed):
    a = fbm(S, seed, 1.7, 4); b = fbm(S, seed + 1, 1.1, 24); c = fbm(S, seed + 2, 2.4, 2)
    return ramp(a * .5 + b * .3 + c * .2, [(.2, (.16, .085, .055)), (.4, (.30, .155, .085)), (.6, (.43, .225, .11)), (.85, (.55, .33, .18))]), a * .35 + b * .5, b


def plaster(name, seed, lo, hi, peel, size=None):
    """Painted render: flaking paint over bare plaster, rain streaks, algae, cracks, spalls down to brick. 3 m tile."""
    S = 2048
    b = fbm(S, seed + 1, 2.4, 2); m = fbm(S, seed + 2, 1.8, 8); g = fbm(S, seed + 3, .7, 90)
    H = b * .35 + m * .12 + g * .10
    col = ramp(b * .6 + m * .4, [(.2, lo), (.8, hi)])
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    bh = S / 40; bw = S / 12
    row = np.floor(yy / bh); xo = xx + (row % 2) * bw / 2
    u = (xo % bw) / bw; v = (yy % bh) / bh
    br = ss(3, 7, np.minimum(np.minimum(u, 1 - u) * bw, np.minimum(v, 1 - v) * bh) + (m - .5) * 8)
    tn = np.random.default_rng(seed + 4).random(480)[((row * 12 + np.floor(xo / bw) % 12).astype(int)) % 480]
    bcol = ramp(tn * .6 + m * .4, [(.1, (.30, .15, .11)), (.6, (.44, .235, .17)), (1, (.52, .32, .24))])
    bcol = mixc(bcol, (.44, .42, .38), 1 - br)
    fl = fbm(S, seed + 5, 1.7, 4) + (fbm(S, seed + 6, 1.1, 40) - .5) * .20        # paint flakes
    bare = ss(peel, peel + .008, fl); curl = np.exp(-((fl - peel) / .010) ** 2)
    pcol = ramp(m * .5 + g * .5, [(.2, (.36, .345, .31)), (.8, (.52, .50, .455))])
    col = mixc(col, col * 1.10, curl * (1 - bare)); col = mixc(col, pcol, bare); H = H - bare * .13 + curl * .07 * (1 - bare)
    sp = fbm(S, seed + 7, 2.0, 3) + (fbm(S, seed + 8, 1.2, 30) - .5) * .18
    spall = ss(.835, .845, sp); under = ss(.79, .805, sp)
    col = mixc(col, (.40, .37, .32), under * (1 - spall)); H = H - under * .30 - spall * .55 + spall * br * .28; col = mixc(col, bcol, spall)
    c = cracks(S, seed + 9, 9, .0016, .2) + cracks(S, seed + 10, 60, .0013, .09) * ss(.52, .6, fbm(S, seed + 11, 2.2, 2))
    c = np.clip(c, 0, 1) * (1 - spall); H = H - c * .28; col = mixc(col, (.14, .125, .11), c * .8)
    st = fbm(S, seed + 12, 1.9, 3, ax=1, ay=.10); st2 = fbm(S, seed + 13, 1.5, 20, ax=1, ay=.05)
    streak = ss(.48, .8, st * .7 + st2 * .3); col = mixc(col, (.17, .165, .14), streak * .75)
    al = ss(.56, .75, fbm(S, seed + 14, 2.0, 3)) * (.4 + .6 * st); col = mixc(col, (.22, .25, .16), al * .45)
    a = ao(H, 26, (2, 6, 18))
    r = np.clip(.74 - .24 * streak + .08 * g - .1 * al + .1 * bare, .25, 1)
    save(name, col * (.5 + .5 * a[..., None]), normal(blur(H, .8), 17), (a, r, 0), size=size)


@tex
def T_Ext_PlasterCream():
    plaster("T_Ext_PlasterCream", 2000, (.47, .445, .375), (.655, .625, .54), .69)


@tex
def T_Ext_PlasterGreen():
    plaster("T_Ext_PlasterGreen", 2100, (.235, .315, .285), (.36, .445, .40), .67, 1024)


@tex
def T_Ext_Concrete():
    S = 1024
    b = fbm(S, 221, 2.4, 2); m = fbm(S, 222, 1.6, 8); g = fbm(S, 223, .6, 80)
    d, _ = worley(S, 900, 224, 1); pit = ss(.0045, .002, d[0]) * ss(.45, .6, m)
    H = b * .4 + m * .15 + g * .08 - pit * .3
    col = ramp(b * .5 + m * .35 + g * .15, [(.2, (.30, .295, .275)), (.5, (.41, .40, .375)), (.8, (.52, .51, .48))])
    c = cracks(S, 225, 7, .0025, .2) * ss(.45, .55, fbm(S, 226, 2, 2)); H = H - c * .3
    col = mixc(col, (.09, .08, .07), np.clip(c * .85 + pit * .6, 0, 1))
    st = ss(.5, .8, fbm(S, 227, 1.9, 3, ax=1, ay=.15)); col = mixc(col, (.18, .175, .15), st * .6)
    al = ss(.56, .74, fbm(S, 228, 2, 3)); col = mixc(col, (.20, .24, .12), al * .6)
    a = ao(H, 22, (2, 5, 14))
    save("T_Ext_Concrete", col * (.55 + .45 * a[..., None]), normal(blur(H, .6), 14), (a, np.clip(.70 - .22 * st + .1 * g, .25, 1), 0))


@tex
def T_Ext_Rust():
    """Heavily corroded iron with scraps of dark paint (gate, bars, fence, lamp posts)."""
    S = 1024
    col, H, b = rust_layers(S, 231)
    p = fbm(S, 235, 1.8, 4) + (b - .5) * .16
    paint = ss(.555, .575, p); rim = ss(.52, .56, p) * (1 - paint)
    pc = ramp(fbm(S, 236, 1.8, 3), [(.2, (.095, .115, .10)), (.8, (.17, .20, .175))])
    col = mixc(col, pc, paint); col = mixc(col, (.20, .10, .06), rim * .5)
    H = H * (1 - paint * .85) + paint * .62
    st = ss(.5, .75, fbm(S, 237, 1.6, 6, ax=1, ay=.1)); col = mixc(col, (.24, .12, .07), st * .5 * paint)
    a = ao(H, 20, (2, 5, 12))
    save("T_Ext_Rust", col * (.5 + .5 * a[..., None]), normal(blur(H, .6), 11), (a, np.clip(lerp(.66 + .14 * b, .32 + .2 * b, paint), 0, 1), (1 - paint) * .12))


@tex
def T_Ext_PaintMetal():
    """Off-white enamelled sheet steel, chipped and rust-streaked (doors, window frames). Tint per instance."""
    S = 1024
    rc, rh, b = rust_layers(S, 241)
    p = fbm(S, 245, 1.9, 4) + (b - .5) * .14; chip = ss(.655, .672, p); m = fbm(S, 246, 2.2, 2)
    col = ramp(m, [(.2, (.47, .475, .43)), (.8, (.61, .61, .555))])
    halo = ss(.58, .67, p); col = mixc(col, (.42, .30, .19), halo * .5)
    dn = np.zeros((S, S), np.float32)
    for s in (12, 24, 48, 90):
        dn = np.maximum(dn, np.roll(blur(chip, 1), s, 0) * (1 - s / 120))
    dn = blur(dn, 2.5) * ss(.3, .6, fbm(S, 247, 1.4, 20, ax=1, ay=.06)); col = mixc(col, (.36, .20, .11), dn * .75)
    gr = ss(.45, .8, fbm(S, 248, 1.8, 3, ax=1, ay=.2)); col = mixc(col, (.24, .23, .19), gr * .55); col = mixc(col, rc, chip)
    H = rh * chip * .5 + (1 - chip) * .55 + fbm(S, 249, 1.2, 40) * .05
    a = ao(H, 14, (2, 5))
    save("T_Ext_PaintMetal", col * (.6 + .4 * a[..., None]), normal(blur(H, .6), 8), (a, np.clip(lerp(.36 + .3 * gr, .85, np.maximum(chip, dn * .5)), 0, 1), chip * .1))


@tex
def T_Ext_Wood():
    """Weathered boards, 5 planks per tile, grain along V."""
    S = 1024
    xx = np.mgrid[0:S, 0:S][1].astype(np.float32); n = 5; pw = S / n
    pid = np.minimum(xx // pw, n - 1).astype(int); u = xx % pw
    gap = ss(1.5, 5, np.minimum(u, pw - u))
    gr = np.zeros((S, S), np.float32)
    for k in range(n):
        gr = np.where(pid == k, fbm(S, 251 + k, 1.6, 4, ax=1.2, ay=.05), gr)
    g2 = fbm(S, 257, 1.0, 40, ax=1, ay=.04); m = fbm(S, 258, 2.2, 2); tn = np.array([.45, .6, .38, .55, .5], np.float32)[pid]
    ck = ss(.67, .74, fbm(S, 259, 1.8, 12, ax=1, ay=.03))
    H = gap * .6 + gr * .4 + g2 * .14 - ck * .35
    col = ramp(gr * .55 + g2 * .25 + tn * .2, [(.2, (.19, .145, .11)), (.5, (.33, .265, .205)), (.8, (.46, .395, .325))])
    col = mixc(col, (.05, .04, .035), np.clip(1 - gap + ck * .8, 0, 1)); col = mixc(col, (.17, .15, .12), ss(.5, .8, m) * .5)
    a = ao(H, 24, (2, 5, 14))
    save("T_Ext_Wood", col * (.5 + .5 * a[..., None]), normal(blur(H, .6), 14), (a, np.clip(.62 + .18 * g2, 0, 1), 0))


@tex
def T_Ext_GlassDirty():
    """Window film: BC = dirt colour, alpha = dirt opacity, ORM.G = smear roughness."""
    S = 1024
    b = fbm(S, 271, 2.2, 2); f = fbm(S, 272, 1.2, 20); run = fbm(S, 273, 1.6, 8, ax=1, ay=.06)
    d, _ = worley(S, 1500, 274, 1); drops = ss(.007, .004, d[0])
    al = np.clip(.12 + .55 * ss(.45, .8, b) + .3 * ss(.5, .8, run) + .15 * (f - .5), .03, .9)
    save("T_Ext_GlassDirty", ramp(f, [(.2, (.22, .21, .18)), (.8, (.38, .37, .32))]), normal(blur(drops * .5 + b * .1, 1), 6),
         (np.ones((S, S), np.float32), np.clip(.08 + .55 * al, 0, 1), 0), alpha=al, size=512)


@tex
def T_Ext_Curtain():
    """Yellowed curtain cloth, stained hem, for M_Cloth. Folds are geometry."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    we = .5 + .25 * np.sin(xx * 2 * np.pi / 4) + .25 * np.sin(yy * 2 * np.pi / 4)
    b = fbm(S, 281, 2.2, 2); s = ss(.5, .8, fbm(S, 282, 1.8, 3, ax=1, ay=.3))
    col = ramp(b, [(.2, (.50, .46, .37)), (.8, (.66, .62, .52))]); col = mixc(col, (.30, .24, .16), s * .6)
    save("T_Ext_Curtain", col * (.9 + .1 * we[..., None]), normal(we, .8), (np.ones((S, S), np.float32), .88, 0))


# ---- vehicle ---------------------------------------------------------------
@tex
def T_Veh_Paint():
    """Aged dark petrol-blue paint: dust film, chips, rain beads."""
    S = 1024
    b = fbm(S, 301, 2.2, 2); f = fbm(S, 302, 1.0, 40)
    d, i = worley(S, 5200, 303, 1)
    rad = np.random.default_rng(304).uniform(.0015, .0055, 5200)[i[0]].astype(np.float32)
    bead = np.sqrt(np.clip(1 - (d[0] / rad) ** 2, 0, 1)) * (rad / .0055)
    col = ramp(b * .7 + f * .3, [(.2, (.085, .125, .155)), (.8, (.115, .165, .20))])
    dust = ss(.45, .8, b) * .5 + .12 * f; col = mixc(col, (.30, .27, .22), dust * .20)
    chip = ss(.735, .745, fbm(S, 305, 1.2, 22)); col = mixc(col, (.30, .17, .10), chip * .8)
    save("T_Veh_Paint", col, normal(bead + f * .015, 5.5), (np.ones((S, S), np.float32), np.clip(lerp(.24 + .25 * dust + .3 * chip, .06, ss(0, .2, bead)), 0, 1), 0))


@tex
def T_Veh_Plastic():
    """Grained charcoal dashboard vinyl with dust. 30 cm tile."""
    S = 1024
    d, i = worley(S, 11000, 311, 2)
    e = (d[1] - d[0]) * S; tn = np.random.default_rng(312).random(11000)[i[0]].astype(np.float32)
    H = ss(0, 4, e) * (.6 + .4 * tn); b = fbm(S, 313, 2.2, 2); sc = ss(.7, .74, fbm(S, 314, 1.2, 10, ax=.3, ay=1))
    col = ramp(b * .6 + tn * .2 + .1, [(.2, (.115, .112, .11)), (.8, (.165, .16, .152))])
    col = mixc(col, (.32, .30, .265), ss(.5, .85, b) * .22); col = mixc(col, (.27, .26, .245), sc * .25)
    a = .75 + .25 * ss(0, 3, e)
    save("T_Veh_Plastic", col * a[..., None], normal(H, 1.6), (a, np.clip(.46 + .16 * b - .08 * tn, 0, 1), 0))


@tex
def T_Veh_Fabric():
    """Seat cloth: tight weave with a faded pinstripe; 40 cm tile."""
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); k = np.pi / 8
    we = np.where(((xx // 8 + yy // 8) % 2) > 0, np.abs(np.sin(xx * k)), np.abs(np.sin(yy * k))).astype(np.float32)
    b = fbm(S, 321, 2.2, 2); f = fbm(S, 322, .6, 100)
    col = ramp(we * .5 + f * .5, [(.1, (.15, .155, .165)), (.9, (.30, .30, .305))])
    col = mixc(col, (.34, .24, .20), (xx % 128 < 10) * .5 * (.4 + .6 * we)); col = mixc(col, (.40, .39, .36), ((xx + 64) % 128 < 5) * .4)
    col = mixc(col, (.13, .11, .09), ss(.5, .8, b) * .45)
    save("T_Veh_Fabric", col, normal(we * .7 + f * .3, 2.6), (.75 + .25 * we, np.clip(.86 + .1 * f, 0, 1), 0), size=512)


@tex
def T_Veh_Tyre():
    """U = around (tiles), V = across the tyre: sidewall / tread / sidewall."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    tr = (yy > .3) & (yy < .7); v = (yy - .3) / .4
    gv = np.zeros((S, S), np.float32)
    for c in (.2, .4, .6, .8):
        gv = np.maximum(gv, ss(.025, .012, np.abs(v - c)))
    diag = ss(.12, .06, np.abs(((xx * 16 + np.abs(v - .5) * 3) % 1) - .5)) * (np.abs(v - .5) > .12)
    H = np.where(tr, 1 - np.maximum(gv, diag), .6 + .15 * np.sin(yy * 2 * np.pi * 14) * (yy < .28) + .1 * (np.abs(yy - .12) < .03)).astype(np.float32)
    f = fbm(S, 331, 1.4, 8)
    col = ramp(f, [(.2, (.10, .097, .093)), (.8, (.17, .162, .15))]); col = mixc(col, (.26, .215, .165), np.where(tr, 1 - H, .25 * f) * .6)
    save("T_Veh_Tyre", col, normal(blur(H, .8), 7), (np.clip(.4 + .6 * H, 0, 1), np.clip(.74 + .15 * f, 0, 1), 0))


@tex
def T_Veh_AmbPaint():
    """Ambulance: yellowed white paint, rust blooms, vertical streaks."""
    S = 1024
    rc, rh, b = rust_layers(S, 341)
    p = fbm(S, 345, 1.7, 3) + (b - .5) * .12; chip = ss(.68, .69, p); halo = ss(.58, .69, p)
    m = fbm(S, 346, 2.2, 2); st = ss(.45, .8, fbm(S, 347, 1.7, 5, ax=1, ay=.08))
    col = ramp(m, [(.2, (.55, .53, .455)), (.8, (.69, .67, .585))]); col = mixc(col, (.40, .25, .14), halo * .6)
    col = mixc(col, (.27, .235, .17), st * .6); col = mixc(col, (.27, .30, .17), ss(.58, .8, fbm(S, 348, 2, 3)) * .45); col = mixc(col, rc, chip)
    H = rh * chip * .5 + (1 - chip) * .5
    save("T_Veh_AmbPaint", col, normal(blur(H, .6), 6), (1 - .3 * chip, np.clip(lerp(.34 + .35 * st, .85, chip), 0, 1), chip * .1))


if __name__ == "__main__":
    force = "--force" in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or list(REG)
    for n in names:
        if not force and os.path.exists(os.path.join(TEX, n + "_ORM.png")):
            continue
        t = time.time(); REG[n](); print(f"{n} {time.time()-t:.1f}s", flush=True)
