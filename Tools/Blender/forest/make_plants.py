"""Trees, undergrowth, rocks, roots, fallen spruce. Usage: python3 make_plants.py [filter ...] (substring of the asset name)."""
import math
import sys
import zlib
import numpy as np
from geo import *

A = {}


def asset(name, collision="none", **kw):
    def d(f):
        A[name] = (f, collision, kw)
        return f
    return d


def rot(axis, a):
    k = unit(axis); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


QUAD = {0: (0, .5), 1: (.5, .5), 2: (0, 0), 3: (.5, 0)}


def card(g, base, d, up, w, l, mat, quad, nu=2, nv=3, droop=0., cup=0., crop=(0., 1., .02, .98), center=None, flip=False, rng=None, nrm_mix=.6):
    """Card growing from `base` along d, facing `up`. crop = (u0,u1,v0,v1) inside the quadrant."""
    F = frame(d, up); s = np.linspace(-.5, .5, nu + 1); t = np.linspace(0, 1, nv + 1)
    S, T = np.meshgrid(s, t, indexing="ij")
    z = -droop * l * T ** 2 - cup * w * np.abs(S) * 2
    P = np.asarray(base) + (T * l)[..., None] * F[:, 0] + (S * w)[..., None] * F[:, 1] + z[..., None] * F[:, 2]
    qx, qy = QUAD[quad]; u = S + .5
    if flip:
        u = 1 - u
    uv = np.stack([qx + .5 * (crop[0] + (crop[1] - crop[0]) * u), qy + .5 * (crop[2] + (crop[3] - crop[2]) * T)], -1)
    N = np.broadcast_to(F[:, 2], P.shape)
    if center is not None:
        N = unit(N * (1 - nrm_mix) * np.sign(F[2, 2] + 1e-6) + unit(P - np.asarray(center) + [0, 0, .6]) * nrm_mix)
    g.grid(P, uv, mat, normals=N, flip=False)


def flare(rng, r0, h=.9, n=6, amt=.75):
    ph = rng.uniform(0, 6.28, 3)

    def f(th, s):
        k = math.exp(-s / h * 2.2)
        lobe = (.5 + .5 * np.cos(n * th + ph[0] + .6 * np.sin(2 * th + ph[1]))) ** 1.6
        return 1 + k * (.22 + amt * lobe) + .035 * np.sin(3 * th + s * 1.3 + ph[2]) + .02 * np.sin(5 * th - s * 2.1)
    return f


def spruce_branch(g, rng, a, az, L, elev, center, twig=.022, dead=False, dens=1.0):
    d0 = np.array([math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)])
    n = 6; t = np.linspace(0, 1, n); sag = L * rng.uniform(.10, .22)
    P = a + d0[None] * (t * L)[:, None]; P[:, 2] += -sag * np.sin(t * np.pi * .75) + .10 * L * t ** 3
    P[1:-1] += rng.normal(0, .02 * L, (n - 2, 3))
    g.tube(P, np.linspace(twig * (.35 + L * .22), .006, n), "MI_For_BarkSpruce", seg=4, uvs=(.5, 1))
    at = lambda u: np.array([np.interp(u, t, P[:, k]) for k in range(3)])
    if dead:
        for u in rng.uniform(.3, .95, 2):
            card(g, at(u), d0 + rng.normal(0, .5, 3), rng.normal(0, 1, 3), .7, .9, "MI_For_Spruce", 3, 1, 1)
        return P
    side = np.cross([0, 0, 1], d0); w = min(2.0, .55 * L + .35)
    up = lambda j: [rng.normal(0, j), rng.normal(0, j), 1]
    q = lambda: int(rng.random() < .35)
    card(g, at(.42), at(1) - at(.42) + d0 * .15, up(.22), w * .95, L * .66 + .12, "MI_For_Spruce", q(), 2, 3, .10, .10, (.12, .88, .03, .98), center, rng.random() < .5)
    for u in ((.18, .45, .70) if L > 1.6 else (.3,)):
        if rng.random() > dens:
            continue
        for sg in (-1, 1):
            l = L * (.52 * (1 - u) + .20) * rng.uniform(.85, 1.2) + .15
            card(g, at(u), d0 * rng.uniform(.6, 1) + side * sg, up(.25), l * .85, l, "MI_For_Spruce", q(), 2, 2, .20, .08, (.12, .88, .03, .98), center, rng.random() < .5)
    k = 2 if L > 1.5 else 1                          # weeping curtains
    for i in range(k):
        u0 = .12 + i * .42; e = at(min(1, u0 + .55)) - at(u0); l = np.linalg.norm(e); h = min(1.15, .30 * L + .25) * rng.uniform(.8, 1.2)
        F = frame(e, side + rng.normal(0, .3, 3)); sw = side * rng.normal(0, .18) * h
        S, T = np.meshgrid(np.linspace(0, 1, 4), np.linspace(0, 1, 3), indexing="ij")
        Q = at(u0) + S[..., None] * e + T[..., None] * (np.array([0, 0, -h]) + sw) + np.array([0, 0, .04])
        uv = np.stack([.5 * (.04 + .92 * S), .5 * (.97 - .94 * T)], -1)
        g.grid(Q, uv, "MI_For_Spruce", normals=unit(np.broadcast_to(unit(Q - center + [0, 0, .5]), Q.shape)))
    return P


def spruce(rng, H, r0, Lmax, z0, whorl=.46, per=5, bare=1.2, dens=1.0, lean=.0, gnarl=.06, seg=16):
    g = Geo(); n = max(12, int(H / .9)); t = np.linspace(0, 1, n) ** 1.25
    ax = np.stack([np.cumsum(rng.normal(0, gnarl * .3, n)), np.cumsum(rng.normal(0, gnarl * .3, n)), t * H - .35], 1); ax[:, :2] -= ax[0, :2]; ax[:, 0] += lean * (t * H) ** 1.3 * .1
    R = r0 * (1 - t) ** .85 + .012
    g.tube(ax, R, "MI_For_BarkSpruce", seg=seg, uvs=(.5, 1), rnd=flare(rng, r0, 1.0))
    at = lambda z: np.array([np.interp(z, ax[:, 2], ax[:, k]) for k in range(3)])
    z = bare
    while z < H - .3:                                # dead lower branches, then the green crown
        f = (z - z0) / (H - z0); k = per if z >= z0 else 2; o = rng.uniform(0, 6.28)
        for j in range(k):
            zz = z + rng.uniform(-.18, .18) * whorl * 2; az = o + j * 2 * np.pi / k + rng.normal(0, .22)
            a = at(min(zz, H - .25))
            if f < 0:
                spruce_branch(g, rng, a, az, Lmax * rng.uniform(.15, .55), rng.uniform(-.25, .15), a, dead=True)
            else:
                L = Lmax * (min(1, .55 + f * 3.0) * (1 - f) ** .82 + .06) * rng.uniform(.62, 1.22)
                if rng.random() < .08:
                    continue
                spruce_branch(g, rng, a, az, L, -.20 + .75 * f ** 1.5 + rng.normal(0, .08), at(max(0, zz - .8)), dens=dens)
        z += whorl * (1 - .35 * max(f, 0)) * rng.uniform(.8, 1.2)
    top = at(H - .5)
    for a in np.linspace(0, np.pi, 3)[:-1]:
        card(g, top, [0, 0, 1], [math.cos(a), math.sin(a), .01], .7, .95, "MI_For_Spruce", 0, 1, 1, center=top - [0, 0, 1])
    return g


for i, (nm, a) in enumerate({"Spruce_A": (25, .30, 3.5, 3.6), "Spruce_B": (21, .25, 3.1, 2.6), "Spruce_C": (28, .36, 3.9, 7.0)}.items()):
    asset(f"SM_For_{nm}", "box")(lambda a=a, i=i: spruce(np.random.default_rng(10 + i), *a, whorl=.50 if i != 1 else .46, per=5))
asset("SM_For_SpruceYoung_A")(lambda: spruce(np.random.default_rng(21), 6.4, .085, 1.75, .35, .26, 5, .25, .6, seg=8))
asset("SM_For_SpruceYoung_B")(lambda: spruce(np.random.default_rng(22), 3.4, .05, 1.15, .15, .20, 5, .12, .6, seg=8))


def beech(rng, H, r0, leafy, mat="MI_For_BarkBeech", budget=1200, crown=.28, lean=0.):
    g = Geo(); cnt = [0]; tips = []

    def limb(a, d, L, r, lv, r_end):
        n = max(4, int(L / (.55 if lv < 2 else .45))); P = [np.asarray(a, float)]; d = unit(d)
        for i in range(n):
            d = unit(d + rng.normal(0, .10 + .05 * lv, 3) * (1 if lv else .55) + np.array([0, 0, .055 if lv else .10])); P.append(P[-1] + d * L / n)
        P = np.array(P); t = np.linspace(0, 1, n + 1)
        g.tube(P, r + (r_end - r) * t ** .9, mat, seg=(16, 8, 5, 4)[lv], uvs=((1., .5, .5, .5)[lv], 1), rnd=flare(rng, r, 1.0, 7, .8) if lv == 0 else None)
        kids = {0: int(10 + H * .25), 1: 6, 2: 4}.get(lv, 0); u0 = crown if lv == 0 else .22; o = rng.uniform(0, 6.28)
        for k in range(kids):
            u = u0 + (1 - u0) * (k + rng.uniform(.2, .8)) / kids; i = min(int(u * n), n - 1); T = unit(P[i + 1] - P[i]); az = o + k * 2.4
            F = frame(T, (0, 0, 1)); s = F[:, 1] * math.cos(az) + F[:, 2] * math.sin(az); an = rng.uniform(.75, 1.15) if lv == 0 else rng.uniform(.5, .95)
            rr = r + (r_end - r) * u ** .9; l = {0: H * .34 * (1.15 - u) + 1.0, 1: L * .50 * (1.2 - u), 2: L * .5}[lv]
            limb(P[i] * (1 - (u * n - i)) + P[i + 1] * (u * n - i), T * math.cos(an) + s * math.sin(an), l, rr * (.55 if lv == 0 else .6), lv + 1, .006)
        if lv >= 1:
            for u in ((1.0, .7, .45) if lv >= 2 else (1.,)):
                tips.append((P[int(u * n)], unit(P[-1] - P[-2] + rng.normal(0, .35, 3)), lv))
    limb([0, 0, -.35], [lean, 0, 1], H * .86, r0, 0, .03); c = np.array([lean * H * .5, 0, H * .55])
    rng.shuffle(tips)
    for p, d, lv in tips[:budget]:
        if rng.random() < leafy:
            s = rng.uniform(1.0, 1.5); q = 0 if rng.random() < .7 else 1
            card(g, p, d, rng.normal(0, 1, 3) + [0, 0, .8], s * .8, s, "MI_For_Beech", q, 1, 2, .12, center=c, crop=(.1, .9, .02, .98))
        s = rng.uniform(1.2, 2.1); card(g, p, d + rng.normal(0, .2, 3), rng.normal(0, 1, 3), s * .7, s, "MI_For_Beech", int(rng.integers(2, 4)), 1, 2, .05, center=c, crop=(.12, .88, .01, .99))
    return g


asset("SM_For_Beech_A", "box")(lambda: beech(np.random.default_rng(31), 21, .33, .75))
asset("SM_For_Beech_B", "box")(lambda: beech(np.random.default_rng(32), 18, .25, .45, lean=.12))
asset("SM_For_Beech_C", "box")(lambda: beech(np.random.default_rng(33), 12, .13, .9, crown=.2, budget=700))
asset("SM_For_DeadTree_A", "box")(lambda: beech(np.random.default_rng(34), 16, .29, 0, "MI_For_DeadWood", 260, lean=.10))


def splinters(g, rng, c, d, r, n=26, l=.55):
    """Torn wood fibres around a break: tapered 4-sided shards."""
    F = frame(d)
    for i in range(n):
        a = rng.uniform(0, 6.28); q = r * math.sqrt(rng.random()) * .92; b = c + F[:, 1] * math.cos(a) * q + F[:, 2] * math.sin(a) * q - F[:, 0] * .10
        L = l * rng.uniform(.25, 1) * (1.2 - q / r * .6); e = b + F[:, 0] * L + (F[:, 1] * rng.normal() + F[:, 2] * rng.normal()) * .05 * L
        g.tube(np.stack([b, (b + e) / 2 + rng.normal(0, .006, 3), e]), [r * .17, r * .11, .002], "MI_For_WoodCut", seg=4, uvs=(.25, .3))


@asset("SM_For_DeadTree_B", "box")
def snag():
    rng = np.random.default_rng(35); g = Geo(); n = 14; z = np.linspace(-.35, 9.5, n); P = np.stack([np.cumsum(rng.normal(0, .03, n)), np.cumsum(rng.normal(0, .03, n)), z], 1); P[:, :2] -= P[0, :2]
    g.tube(P, np.linspace(.27, .15, n), "MI_For_DeadWood", seg=14, uvs=(.5, 1), rnd=flare(rng, .27)); splinters(g, rng, P[-1], [0.1, 0, 1], .14, 26, .9)
    for i in range(20):
        zz = rng.uniform(1.8, 9.2); a = np.array([np.interp(zz, z, P[:, k]) for k in range(3)]); az = rng.uniform(0, 6.28); L = rng.uniform(.25, 1.7)
        q = np.stack([a, a + np.array([math.cos(az), math.sin(az), .05]) * L * .5, a + np.array([math.cos(az + .15), math.sin(az + .15), -.12]) * L]); g.tube(q, [.035, .024, .006], "MI_For_DeadWood", seg=5, uvs=(.25, 1))
        if L > 1:
            card(g, q[1], q[2] - q[1], rng.normal(0, 1, 3), .7, 1.0, "MI_For_Spruce", 3, 1, 1)
    return g


@asset("SM_For_Stump_Broken", "box")
def stump():
    rng = np.random.default_rng(36); g = Geo(); P = np.array([[0, 0, -.3], [0, 0, .0], [.01, 0, .3], [.03, .01, .62], [.05, .02, .85]])
    g.tube(P, [.30, .28, .265, .255, .24], "MI_For_BarkSpruce", seg=18, uvs=(.5, 1), rnd=flare(rng, .28, .7), cap="MI_For_WoodCut"); splinters(g, rng, P[-1], [-.15, .1, 1], .23, 46, .75)
    return g


@asset("SM_For_FallenSpruce", "complex")
def fallen():
    """Local +X = from the butt towards the crown, Z = 0 is the road surface. Butt at x -4.6, crown tip at x ~ 14."""
    rng = np.random.default_rng(41); H = 18.5; t = spruce(rng, H, .27, 3.7, 6.6, .42, 5, 2.8, 1.0, 0, .035, 18)
    g = Geo(); r2 = np.random.default_rng(42)
    for v, q, uv, m, nr, c in zip(t.v, t.q, t.uv, t.m, t.nr, t.col):
        mat = t.mats[m[0]]; h = v[:, 2]; ax = 1.02 + .30 * np.sin(np.clip(h, 0, 16) / 16 * np.pi * .8)       # trunk axis height above the road
        w = np.stack([h - 4.6, v[:, 1], v[:, 0] * 1.0], 1); dz = -w[:, 2]; w[:, 0] += np.clip(dz - .3, 0, 9) * .55; w[:, 2] = ax + np.where(dz > .3, .3 + (dz - .3) * .50, dz)
        n = np.stack([nr[:, 2], nr[:, 1], -nr[:, 0]], 1)
        low = w[:, 2] < .10                                                            # branches crushed under the crown splay out over the asphalt
        if low.any():
            k = np.clip(.10 - w[:, 2], 0, 3); w[:, 1] += np.sign(w[:, 1] + 1e-3) * k * .45; w[:, 0] += k * .25; w[low, 2] = .03 + .10 * np.abs(np.sin(w[low, 0] * 9 + w[low, 1] * 7)) * np.exp(-k[low])
            n[low] = unit(n[low] + [0, 0, 1.2])
        b0 = Geo._base(t, q, v)
        g.add(w, (q - b0)[:, ::-1] if False else q - b0, uv, mat, n, c)
    c = np.array([-4.95, 0, 1.02]); splinters(g, rng, c + [.25, 0, 0], [-1, .05, -.05], .27, 60, .8)
    for i in range(7):                                                                  # long bare limbs that arch over the trunk (REF2)
        x = r2.uniform(-.5, 8); L = r2.uniform(1.6, 3.4); sg = r2.choice([-1, 1]); tt = np.linspace(0, 1, 9); zz = 1.15 + L * .62 * np.sin(tt * np.pi * .72)
        P = np.stack([x + tt * L * .75, sg * tt * L * .55 + r2.normal(0, .03, 9), zz + r2.normal(0, .02, 9)], 1); g.tube(P, np.linspace(.038, .007, 9), "MI_For_BarkSpruce", seg=6, uvs=(.25, 1))
        for u in (4, 6, 8):
            card(g, P[u], unit(P[min(u + 1, 8)] - P[u - 1]) + r2.normal(0, .3, 3) - [0, 0, .5], r2.normal(0, 1, 3), .6, .95, "MI_For_Spruce", int(r2.choice([1, 1, 3])), 1, 2, .2, crop=(.12, .88, .03, .98))
    return g


# ---- undergrowth -----------------------------------------------------------
def fern(rng, n, s):
    g = Geo()
    for i in range(n):
        az = i * 2.4 + rng.normal(0, .25); L = s * rng.uniform(.75, 1.15); w = L * .62; el = rng.uniform(.75, 1.2); m = 7; t = np.linspace(0, 1, m)
        d = np.array([math.cos(az), math.sin(az)]); an = el - t * (el + rng.uniform(.25, .7)); x = np.r_[0, np.cumsum(np.cos(an[:-1])) * L / (m - 1)]; z = np.r_[0, np.cumsum(np.sin(an[:-1])) * L / (m - 1)]
        S = np.array([-d[1], d[0], 0]); C = np.stack([d[0] * x, d[1] * x, z - .02], 1); up = np.stack([-d[0] * np.sin(an), -d[1] * np.sin(an), np.cos(an)], 1)
        P = np.stack([C + S * k * w / 2 + up * (-abs(k) * .06 * L) for k in (-1, 0, 1)]); u = np.array([0, .5, 1.])
        uv = np.stack([np.broadcast_to(.5 * (.23 + .60 * u)[:, None], (3, m)), np.broadcast_to(.5 + .5 * (.02 + .95 * t)[None], (3, m))], -1)
        g.grid(P, uv, "MI_For_Plants", normals=unit(np.broadcast_to(up * .7 + [0, 0, .5], P.shape)))
    return g


asset("SM_For_Fern_A")(lambda: fern(np.random.default_rng(51), 13, .85))
asset("SM_For_Fern_B")(lambda: fern(np.random.default_rng(52), 9, .58))


def grass(rng, n, s, spread, dry=0):
    g = Geo()
    for i in range(n):
        a = rng.uniform(0, np.pi); q = rng.normal(0, spread, 2); h = s * rng.uniform(.7, 1.15); d = [rng.normal(0, .16), rng.normal(0, .16), 1]
        card(g, [*q, -.03], d, [math.cos(a), math.sin(a), 0], h * rng.uniform(.9, 1.2), h, "MI_For_Plants", 1, 2, 3, rng.uniform(-.2, .25), 0, (.04, .96, .05, .97), flip=rng.random() < .5)
    g.nr = [unit(np.broadcast_to([0, 0, 1.], v.shape) + v * [1, 1, 0] * .8) for v in g.nr]
    return g


asset("SM_For_Grass_A")(lambda: grass(np.random.default_rng(55), 9, .72, .16))
asset("SM_For_Grass_B")(lambda: grass(np.random.default_rng(56), 7, .42, .14))
asset("SM_For_Grass_Patch")(lambda: grass(np.random.default_rng(57), 34, .62, .62))


def shrub(rng, R, n, stems):
    g = Geo(); c = np.array([0, 0, R * .3])
    for i in range(stems):
        az = i * 2.4; e = rng.uniform(.6, 1.3); L = R * rng.uniform(.55, .85); t = np.linspace(0, 1, 6)[:, None]; d = np.array([math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e)])
        g.tube(d * t * L + np.array([0, 0, .15 * L]) * t ** 2 + rng.normal(0, .03, (6, 3)) * t - [0, 0, .06], np.linspace(.028, .007, 6), "MI_For_DeadWood", seg=5, uvs=(.25, 1))
    for i in range(n):
        az = rng.uniform(0, 6.28); e = math.asin(rng.uniform(.02, 1)); r = R * rng.uniform(.35, .82); d = np.array([math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e)]); s = rng.uniform(.55, .85) * min(1, R * .75 + .2)
        card(g, d * r * [1, 1, .9], d + rng.normal(0, .35, 3) + [0, 0, .25], rng.normal(0, .6, 3) + d + [0, 0, .5], s, s, "MI_For_Plants", 3, 2, 2, .12, .06, (.02, .98, .03, .93), c, rng.random() < .5, nrm_mix=.5)
    return g


asset("SM_For_Laurel_A")(lambda: shrub(np.random.default_rng(61), 1.35, 95, 9))
asset("SM_For_Laurel_B")(lambda: shrub(np.random.default_rng(62), .85, 46, 6))
asset("SM_For_Herb_A")(lambda: shrub(np.random.default_rng(63), .30, 9, 3))


def ivy(rng, W, H, n, thick=.10):
    """Climbing ivy on a wall: wall plane y = 0, room side -Y, pivot bottom centre."""
    g = Geo()
    for i in range(n):
        x = rng.uniform(-W / 2, W / 2); top = H * (.55 + .45 * math.sin((x / W + .5) * 2.6 + .4)) * rng.uniform(.5, 1.05); s = rng.uniform(.55, 1.0)
        card(g, [x, -rng.uniform(.015, thick), max(s * .85, top)], [rng.normal(0, .3), rng.normal(0, .05), -1], [rng.normal(0, .35), -1, rng.normal(0, .3)], s * .8, s, "MI_For_Plants", 2, 2, 3, rng.uniform(-.04, .02), .0, (.1, .9, .98, .02))
    for i in range(5):
        z = np.linspace(-.05, H * rng.uniform(.6, .95), 12); g.tube(np.stack([rng.uniform(-W * .35, W * .35) + np.cumsum(rng.normal(0, .035, 12)), np.full(12, -.015), z], 1), np.linspace(.016, .005, 12), "MI_For_DeadWood", seg=5, uvs=(.25, 1))
    return g


asset("SM_For_Ivy_Wall")(lambda: ivy(np.random.default_rng(65), 2.6, 3.0, 80))
asset("SM_For_Ivy_Pillar")(lambda: ivy(np.random.default_rng(66), .95, 3.3, 46, .14))


@asset("SM_For_IvyHang")
def ivyhang():
    """Drooping sprays for pillar tops and canopies; pivot at the top."""
    rng = np.random.default_rng(67); g = Geo()
    for i in range(22):
        a = rng.uniform(0, 6.28); L = rng.uniform(.6, 1.2); d = np.array([math.cos(a), math.sin(a), 0]); card(g, d * rng.uniform(0, .25), d * .35 + [0, 0, -1], d + rng.normal(0, .3, 3), L * .8, L, "MI_For_Plants", 2, 2, 3, .15, 0, (.1, .9, .98, .02))
    return g


@asset("SM_For_BranchLitter_A")
def litter():
    rng = np.random.default_rng(68); g = Geo()
    for i in range(9):
        q = rng.normal(0, .7, 2); a = rng.uniform(0, 6.28); s = rng.uniform(.5, 1.2); card(g, [*q, .015 + i * .004], [math.cos(a), math.sin(a), .03], [0, 0, 1], s * .7, s, "MI_For_Spruce", int(rng.choice([0, 1, 1, 3, 3])), 2, 3, .04, 0, (.12, .88, .02, .98))
    for i in range(5):
        a = rng.uniform(0, 6.28); L = rng.uniform(.5, 1.5); q = rng.normal(0, .6, 2); t = np.linspace(-.5, .5, 7); g.tube(np.stack([q[0] + math.cos(a) * t * L, q[1] + math.sin(a) * t * L + .05 * np.sin(t * 7), .02 + .02 * np.abs(np.sin(t * 5))], 1), np.linspace(.018, .006, 7), "MI_For_DeadWood", seg=5, uvs=(.25, 1))
    return g


@asset("SM_For_Log_A", "box")
def log():
    rng = np.random.default_rng(69); g = Geo(); t = np.linspace(-1.9, 1.9, 12); P = np.stack([t, .06 * np.sin(t), .17 + .02 * np.cos(t * 2)], 1); g.tube(P, np.linspace(.21, .16, 12), "MI_For_DeadWood", seg=14, uvs=(.5, 1), rnd=lambda th, s: 1 + .06 * np.sin(3 * th + s) + .04 * np.sin(7 * th), cap="MI_For_WoodCut")
    for i in range(6):
        x = rng.uniform(-1.6, 1.6); a = rng.uniform(.4, 2.7); d = np.array([.4, math.cos(a), math.sin(a)]); g.tube(np.stack([[x, 0, .17], np.array([x, 0, .17]) + d * rng.uniform(.25, .7)]), [.03, .012], "MI_For_DeadWood", seg=6, uvs=(.25, 1), cap="MI_For_WoodCut")
    return g


@asset("SM_For_Roots_A")
def roots():
    """Exposed roots crossing the path (Y extent ~2.6 m), rise at most 6 cm: walkable."""
    rng = np.random.default_rng(70); g = Geo()
    for i in range(7):
        n = 16; t = np.linspace(0, 1, n); x0 = rng.normal(0, .45); y = 1.4 - 2.8 * t; x = x0 + np.cumsum(rng.normal(0, .05, n)); z = .028 * np.sin(t * np.pi * rng.uniform(1.5, 3) + rng.uniform(0, 2)) - .012 - .10 * (np.abs(t - .5) * 2) ** 4
        r = rng.uniform(.022, .048); g.tube(np.stack([x, y, z], 1), r * (1 - .6 * t), "MI_For_BarkSpruce", seg=7, uvs=(.25, 1))
    return g


# ---- rocks -----------------------------------------------------------------
def rock(seed, dims, planes=16, res=40, round_=16., rough=.05, slab=0.):
    """Convex cut stone with soft edges, strata and pits; quad-sphere, buried base, metre UVs by box projection."""
    from mathutils import noise as mn, Vector
    rng = np.random.default_rng(seed); s = np.tan(np.linspace(-np.pi / 4, np.pi / 4, res + 1)); a, b = np.meshgrid(s, s, indexing="ij"); one = np.ones_like(a)
    nn = unit(rng.normal(size=(planes, 3))); hh = rng.uniform(.62, 1.0, planes); g = Geo(); o = rng.random(3) * 50; D = np.array(dims) / 2; st = unit(np.array([.25, .15, 1.]))
    for F in ((one, a, b), (-one, b, a), (b, one, a), (a, -one, b), (a, b, one), (b, a, -one)):
        d = unit(np.stack(F, -1)); k = np.clip((d @ nn.T) / hh, 1e-3, None); r = 1 / ((k ** round_).sum(-1) + .82 ** round_) ** (1 / round_); p = d * r[..., None]
        fl = p.reshape(-1, 3); disp = np.array([mn.fractal(Vector(q * 2.2 + o), 1.0, 2.1, 5) for q in fl]).reshape(r.shape)
        rid = np.array([mn.ridged_multi_fractal(Vector(q * 1.6 + o + 9), 1.0, 2.0, 4, 1., 2.) for q in fl]).reshape(r.shape)
        lay = p @ st; strata = .5 * np.abs(((lay * 5 + disp * .5) % 1) - .5)
        p = p * (1 + rough * disp - rough * .55 * np.clip(rid - 1.0, -.5, 1) - rough * .5 * strata)[..., None] * D; p[..., 2] += D[2] * .62
        n0 = d; ax = np.argmax(np.abs(np.mean(d.reshape(-1, 3), 0))); u, v = [(1, 2), (0, 2), (0, 1)][ax]
        g.grid(p, np.stack([p[..., u], p[..., v]], -1) + rng.random(2) * 3, "MI_For_Rock")
    return g


for n_, sd, dm, kw in (("Rock_Large_A", 1, (3.6, 2.5, 2.7), {}), ("Rock_Large_B", 2, (4.6, 2.2, 2.2), {"planes": 13}), ("Rock_Large_C", 3, (2.9, 2.6, 3.4), {"planes": 14}), ("Rock_Slab_A", 4, (4.4, 3.0, 1.3), {"planes": 12}),
                       ("Rock_Medium_A", 5, (1.5, 1.1, .95), {"res": 26}), ("Rock_Medium_B", 6, (1.2, 1.2, .8), {"res": 26}), ("Rock_Small_A", 7, (.55, .42, .34), {"res": 14}), ("Rock_Small_B", 8, (.34, .30, .20), {"res": 12})):
    asset("SM_For_" + n_, "complex" if "Small" not in n_ else "none")(lambda sd=sd, dm=dm, kw=kw: rock(sd, dm, **kw))


if __name__ == "__main__":
    f = sys.argv[1:]
    for nm, (fn, coll, kw) in A.items():
        if f and not any(x in nm for x in f):
            continue
        bs.reset(); g = fn(); rk = "Rock" in nm
        o = g.finish(nm, None, custom=not rk)
        if rk:
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.0015); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bs.box_uv(bm, bm.loops.layers.uv.active); bm.to_mesh(o.data); bm.free(); bs.shade(o, 38, False)
        fol = any(m in ("MI_For_Spruce", "MI_For_Beech", "MI_For_Plants") for m in g.mats)
        export(o, "Forest", coll, nanite=True, note="masked cards: enable Nanite Preserve Area" if fol else None, **kw)
