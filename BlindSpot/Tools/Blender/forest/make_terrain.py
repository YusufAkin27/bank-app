"""Ground, road, path, yard, puddles, backdrop hills from world.py. Usage: python3 make_terrain.py. All pieces are authored in world
position relative to their pivot (tile centre); make_layout.py reads SourceArt-independent pivots from .cache/terrain.json."""
import json
import math
import sys
import world as W
from geo import *

PIV = {}
rng = np.random.default_rng(3)


def ground_grid(g, x0, x1, y0, y1, step, mat, piv, drop=None, keep=None, uvrot=0.0):
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step)); X, Y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1), indexing="ij")
    Z = W.height(X, Y); P = np.stack([X, Y, Z], -1)
    if drop is not None:
        P[..., 2] -= drop(X, Y)
    c, s = math.cos(uvrot), math.sin(uvrot); uv = np.stack([X * c - Y * s, X * s + Y * c], -1)
    i = np.arange((nx + 1) * (ny + 1)).reshape(nx + 1, ny + 1); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    if keep is not None:
        q = q[keep((X[:-1, :-1] + step / 2).ravel(), (Y[:-1, :-1] + step / 2).ravel())]
    if len(q) == 0:
        return False
    N = W.ground_normal(X, Y, max(.3, step * .6)); used = np.unique(q); mp = np.full(i.size, -1); mp[used] = np.arange(len(used))
    g.add(P.reshape(-1, 3)[used] - piv, mp[q], uv.reshape(-1, 2)[used], mat, N.reshape(-1, 3)[used])
    return True


def out(g, name, piv, coll="complex", **kw):
    PIV[name] = [float(v) for v in piv]; o = g.finish(name, custom=True); export(o, "Forest", coll, **kw)


def carve(X, Y):
    """Lower the soil under the road / path strips so that they win with an organic edge."""
    xy = np.stack([X.ravel(), Y.ravel()], 1); dr = W.road.dist(xy)[0].reshape(X.shape); dp, _, sp = (a.reshape(X.shape) for a in W.path.dist(xy))
    return .12 * (1 - W.ss(2.5, 3.0, dr)) + .10 * (1 - W.ss(.55, 1.05, dp)) * W.ss(1.2, 3, sp)


def yard_cut(x, y):
    a = W.YARD
    return ~((x > a[0] + .2) & (x < a[1] + 16) & (y > a[2]) & (y < a[3]))


T = 45.0
for i in range(8):
    for j in range(5):
        x0, y0 = -130 + i * T, -125 + j * T; cx, cy = x0 + T / 2, y0 + T / 2
        near = -60 < cx < 150 and -75 < cy < 50; step = .5 if near else 1.5
        bs.reset(); g = Geo(); piv = np.array([cx, cy, W.height(cx, cy)])
        if ground_grid(g, x0, x0 + T, y0, y0 + T, step, "MI_For_Ground", piv, carve, yard_cut):
            out(g, f"SM_For_Terrain_{i}{j}", piv)


def strip(name, curve, s0, s1, half, ds, nl, mat, wob, lift, sink, uvflip=False):
    s = np.arange(s0, s1 + ds * .5, ds); l = np.linspace(-1, 1, nl); p, t, n = curve.at(s); w = half * (1 + wob * (np.sin(s * .9) * .5 + np.sin(s * 2.3 + 1) * .3 + np.sin(s * .37 + 2) * .4))
    L = l[None] * w[:, None]; X = p[:, None, 0] + n[:, None, 0] * L; Y = p[:, None, 1] + n[:, None, 1] * L; e = W.ss(.80, 1.0, np.abs(l))[None]
    Z = W.height(X, Y) + lift - sink * e; piv = np.array([*p[len(s) // 2]]); P = np.stack([X, Y, Z], -1) - piv; uv = np.stack([L, np.broadcast_to(s[:, None], L.shape)], -1)
    g = Geo(); g.grid(P, uv, mat, normals=W.ground_normal(X, Y, .15)); out(g, name, piv)


for k, (a, b) in enumerate(((0, 45), (45, 90), (90, 122), (122, 150), (150, 195), (195, W.road.len))):
    bs.reset(); strip(f"SM_For_Road_{k}", W.road, a, b, 3.05, .30 if k in (2, 3) else .6, 33 if k in (2, 3) else 17, "MI_For_Asphalt", .012, .012, .05)
for k in range(5):
    bs.reset(); L = W.PATH_LEN - 1.2; strip(f"SM_For_Path_{k}", W.path, 1.0 + (L - 1.0) * k / 5, 1.0 + (L - 1.0) * (k + 1) / 5, 1.15, .15, 19, "MI_For_Mud", .16, .015, .10)
a = W.YARD
for i in range(2):
    for j in range(3):
        bs.reset(); g = Geo(); dx, dy = (a[1] + 16 - a[0]) / 2, (a[3] - a[2]) / 3; x0, y0 = a[0] + dx * i, a[2] + dy * j; piv = np.array([x0 + dx / 2, y0 + dy / 2, W.YARD_Z])
        inside = lambda x, y: ~((x > W.BUILDING[0] + .5) & (y > W.BUILDING[2] + .6) & (y < W.BUILDING[3] - .6))
        nx = round(dx / .25); step = dx / nx
        ground_grid(g, x0, x0 + dx, y0, y0 + dy, dx / nx, "MI_Ext_YardAsphalt", piv, None, inside, .06); out(g, f"SM_For_Yard_{i}{j}", piv)
bs.reset(); g = Geo(); th = np.linspace(0, 2 * np.pi, 25)[:-1]; v = np.vstack([[0, 0, 0], np.stack([np.cos(th), np.sin(th), 0 * th], 1)]); q = np.array([[0, 1 + k, 1 + (k + 1) % 24, 1 + (k + 1) % 24] for k in range(24)])
g.add(v, q, v[:, :2], "MI_For_Water", np.tile([0, 0, 1.], (25, 1))); out(g, "SM_For_Puddle", (0, 0, 0), "none")


# distant ridges with a serrated spruce skyline (geometry, no image backdrop)
def ridge(name, seed, R, a0, a1, h0, amp, trees):
    r = np.random.default_rng(seed); g = Geo(); n = 90; m = 10; th = np.radians(np.linspace(a0, a1, n)); x = np.linspace(0, 1, n); k = r.uniform(0, 6, 6)
    prof = h0 + amp * (.55 * np.sin(x * 5 + k[0]) + .3 * np.sin(x * 11 + k[1]) + .15 * np.sin(x * 23 + k[2]) + .05 * np.sin(x * 60 + k[3])); prof *= .35 + .65 * W.ss(0, .12, x) * W.ss(1, .88, x)
    t = np.linspace(0, 1, m); Z = -40 + (prof[:, None] + 40) * np.sin(t * np.pi / 2)[None] ** 1.1; Q = R + 90 * t[None] ** 1.4 + 6 * np.sin(x[:, None] * 40 + t[None] * 9); P = np.stack([np.cos(th)[:, None] * Q, np.sin(th)[:, None] * Q, Z], -1)
    g.grid(P, np.stack([th[:, None] * R + 0 * Z, Z], -1), "MI_For_Hill", flip=True)
    a = r.uniform(th.min(), th.max(), trees); tt = r.random(trees) ** .45; i = (a - th[0]) / (th[-1] - th[0]) * (n - 1); i0 = np.clip(i.astype(int), 0, n - 2); f = (i - i0)[:, None]; jj = tt * (m - 1); j0 = np.clip(jj.astype(int), 0, m - 2); fj = (jj - j0)[:, None]
    b = (P[i0, j0] * (1 - f) + P[i0 + 1, j0] * f) * (1 - fj) + (P[i0, j0 + 1] * (1 - f) + P[i0 + 1, j0 + 1] * f) * fj
    H = r.uniform(11, 22, trees); wd = H * r.uniform(.17, .24, trees); V, F, U = [], [], []; c = 0          # three stacked cones, 5 sides
    for e in range(trees):
        for lv, (z0, z1, w) in enumerate(((.05, .50, 1.), (.30, .76, .72), (.55, 1., .42))):
            o = r.uniform(0, 6); an = o + np.arange(5) * 2 * np.pi / 5; ring = np.stack([np.cos(an) * wd[e] * w * r.uniform(.8, 1.2, 5), np.sin(an) * wd[e] * w, np.full(5, z0 * H[e]) + r.normal(0, .5, 5)], 1); V.append(np.vstack([ring, [0, 0, z1 * H[e]]]) + b[e])
            F.append(np.array([[c + k, c + (k + 1) % 5, c + 5, c + 5] for k in range(5)])); U.append(V[-1][:, [0, 2]]); c += 6
    g.add(np.concatenate(V), np.concatenate(F), np.concatenate(U), "MI_For_Hill"); out(g, name, (0, 0, 0), "none", note="far backdrop, never closer than 150 m")


bs.reset(); ridge("SM_For_Ridge_A", 1, 230, -75, 75, 78, 26, 1500)
bs.reset(); ridge("SM_For_Ridge_B", 2, 420, -100, 100, 150, 48, 1500)
json.dump(PIV, open(os.path.join(W.CACHE, "terrain.json"), "w"), indent=0)
