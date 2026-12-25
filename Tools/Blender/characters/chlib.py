"""Shared numpy helpers for the BLIND SPOT characters (no Unreal, no bslib dependency).

Space: metres, Z up, character faces -Y, left side = +X (so UE sees +Y forward, like the Epic mannequin).
"""
import os, json
os.environ.setdefault("OMP_NUM_THREADS", "2"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import numpy as np
import bpy  # noqa: provides mathutils

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CACHE = os.environ.get("BS_CHAR_CACHE", "/tmp/bs_char_cache")
MESH_OUT = os.path.join(REPO, "SourceArt", "Meshes", "Characters")
TEX_OUT = os.path.join(REPO, "SourceArt", "Textures")
MAN_OUT = os.path.join(REPO, "SourceArt", "Manifests")
PRE_OUT = os.path.join(REPO, "SourceArt", "Previews")
for _d in (CACHE, MESH_OUT, TEX_OUT, MAN_OUT, PRE_OUT): os.makedirs(_d, exist_ok=True)


def cache(name): return os.path.join(CACHE, name)
def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def norm(v, axis=-1): return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12)


def load_base():
    d = dict(np.load(os.path.join(HERE, "data", "mh_base.npz")))
    W = np.zeros((len(d["ply"]), len(d["bones"])), np.float32); W[d["w_v"], d["w_b"]] = d["w_w"]
    d["W"] = W
    for k in ("bones", "jnames", "gnames"): d[k] = [str(b) for b in d[k]]
    d["rig"] = json.loads(str(d["rig"]))
    return d


# ------------------------------------------------------------------ rotations
def rot_between(a, b):
    a, b = norm(np.asarray(a, float)), norm(np.asarray(b, float))
    v = np.cross(a, b); c = float(a @ b)
    if c < -0.99999: return -np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)

def axis_rot(axis, deg):
    a = norm(np.asarray(axis, float)); t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K

def euler(x, y, z):
    """world-axis rotation, degrees: x then y then z"""
    return axis_rot([0, 0, 1], z) @ axis_rot([0, 1, 0], y) @ axis_rot([1, 0, 0], x)

def affine(o, n, th, R0=np.eye(3)):
    """segment o=(head,tail) -> n with minimal swing after R0, stretch along the bone, thickness th"""
    do, dn = o[1] - o[0], n[1] - n[0]; lo, ln = np.linalg.norm(do), np.linalg.norm(dn); do = do / lo
    R = rot_between(R0 @ do, dn) @ R0
    S = th * np.eye(3) + (ln / lo - th) * np.outer(do, do)
    M = np.eye(4); M[:3, :3] = R @ S; M[:3, 3] = n[0] - R @ S @ o[0]; return M, R


# ------------------------------------------------------------------ mesh
def edges_of(F): return np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2)

def catmull_clark(V, F, UV=None, attrs=()):
    """One CC step on an all-quad mesh (open boundaries allowed). UV: (nF,4,2) linear. attrs: per-vertex linear.
    New vertex order: old verts, edge verts, face verts, so vertex i keeps its identity across levels."""
    n = len(V); nF = len(F)
    Es = np.sort(edges_of(F), 1)
    key = Es[:, 0].astype(np.int64) * n + Es[:, 1]
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    U = np.stack([uk // n, uk % n], 1); m = len(U)
    fp = V[F].mean(1)
    fsum = np.zeros((m, 3)); np.add.at(fsum, inv, np.repeat(fp, 4, 0))
    mid = V[U].mean(1); inner = cnt == 2
    ep = np.where(inner[:, None], (V[U].sum(1) + fsum) / 4, mid)
    val = np.zeros(n); np.add.at(val, U.ravel(), 1)
    Q = np.zeros((n, 3)); fc = np.zeros(n); np.add.at(Q, F.ravel(), np.repeat(fp, 4, 0)); np.add.at(fc, F.ravel(), 1)
    R = np.zeros((n, 3)); np.add.at(R, U[:, 0], mid); np.add.at(R, U[:, 1], mid)
    v = np.maximum(val, 1)[:, None]
    new = (Q / np.maximum(fc, 1)[:, None] + 2 * R / v + (v - 3) * V) / v
    B = U[~inner]
    if len(B):
        bs = np.zeros((n, 3)); bc = np.zeros(n)
        np.add.at(bs, B[:, 0], V[B[:, 1]]); np.add.at(bs, B[:, 1], V[B[:, 0]]); np.add.at(bc, B.ravel(), 1)
        b = bc > 0
        new[b] = np.where((bc[b] == 2)[:, None], (6 * V[b] + bs[b]) / 8, V[b])
    V2 = np.concatenate([new, ep, fp])
    ei = inv.reshape(nF, 4) + n; fi = np.arange(nF) + n + m
    F2 = np.stack([np.stack([F[:, k], ei[:, k], fi, ei[:, k - 1]], 1) for k in range(4)], 1).reshape(-1, 4)
    UV2 = None
    if UV is not None:
        me = (UV + np.roll(UV, -1, 1)) / 2; c = UV.mean(1)
        UV2 = np.stack([np.stack([UV[:, k], me[:, k], c, me[:, k - 1]], 1) for k in range(4)], 1).reshape(-1, 4, 2)
    A2 = [np.concatenate([a, a[U].mean(1), a[F].mean(1)]) for a in attrs]
    return V2, F2, UV2, A2, ei

def tri_of_quads(F, UV=None):
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    if UV is None: return T
    return T, np.concatenate([UV[:, [0, 1, 2]], UV[:, [0, 2, 3]]])

def vnormals(V, F):
    if F.shape[1] == 4: n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    else: n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(F.shape[1]): np.add.at(N, F[:, k], n)
    return norm(N)

def laplace(X, F, it=1, lam=.5, mask=None):
    n = len(X); E = np.unique(np.sort(edges_of(F), 1), axis=0); E = E[E[:, 0] != E[:, 1]]
    c = np.zeros(n); np.add.at(c, E.ravel(), 1); ex = (1,) * (X.ndim - 1); c = np.maximum(c, 1).reshape(-1, *ex)
    X = X.astype(float).copy(); w = lam if mask is None else lam * mask.reshape(-1, *ex)
    for _ in range(it):
        S = np.zeros_like(X); np.add.at(S, E[:, 0], X[E[:, 1]]); np.add.at(S, E[:, 1], X[E[:, 0]])
        X += w * (S / c - X)
    return X

def compact(V, F, *attrs):
    u, inv = np.unique(F, return_inverse=True)
    return (V[u], inv.reshape(F.shape), u) + tuple(a[u] for a in attrs)

def limit_weights(W, k=4):
    W = W.copy()
    if W.shape[1] > k:
        o = np.argsort(-W, 1)[:, :k]; M = np.zeros_like(W, bool); M[np.arange(len(W))[:, None], o] = True; W[~M] = 0
    W[W < .01] = 0
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)

def boundary_loops(F):
    E = edges_of(F); key = np.sort(E, 1)
    u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    be = E[cnt[inv] == 1]; nxt = {int(a): int(b) for a, b in be}; loops = []
    while nxt:
        s0 = next(iter(nxt)); lp = [s0]; c = nxt.pop(s0)
        while c != s0 and c in nxt: lp.append(c); c = nxt.pop(c)
        loops.append(lp)
    return loops, be


# ------------------------------------------------------------------ noise
_nv = {}
def _vol(seed, n=64):
    if seed not in _nv: _nv[seed] = np.random.RandomState(seed).randn(n, n, n).astype(np.float32) * .6
    return _nv[seed]
def vnoise(P, freq, seed=0):
    """smooth tileable value noise, about -1..1. P (N,3) metres, freq in cycles per metre."""
    A = _vol(seed); n = A.shape[0]
    X = np.asarray(P, np.float64) * freq + 1000.0
    I = np.floor(X).astype(np.int32); f = (X - I).astype(np.float32); f = f * f * (3 - 2 * f); I %= n; J = (I + 1) % n
    x0, y0, z0 = I.T; x1, y1, z1 = J.T; fx, fy, fz = f.T
    a = A[x0, y0, z0] * (1 - fz) + A[x0, y0, z1] * fz; b = A[x0, y1, z0] * (1 - fz) + A[x0, y1, z1] * fz
    c = A[x1, y0, z0] * (1 - fz) + A[x1, y0, z1] * fz; d = A[x1, y1, z0] * (1 - fz) + A[x1, y1, z1] * fz
    return (a * (1 - fy) + b * fy) * (1 - fx) + (c * (1 - fy) + d * fy) * fx
def fbm(P, freq, oct=4, seed=0, gain=.5):
    s = 0; a = 1; t = 0
    for o in range(oct): s = s + a * vnoise(P, freq * 2.03 ** o, seed + o); t += a; a *= gain
    return s / t ** .75
def worley(P, freq, seed=0):
    """F1, F2-F1 cell noise"""
    X = np.asarray(P, np.float64) * freq + 500.; I = np.floor(X).astype(np.int32); f = (X - I).astype(np.float32)
    n = 32; G = np.random.RandomState(seed + 77).rand(n, n, n, 3).astype(np.float32)
    f1 = np.full(len(X), 9., np.float32); f2 = f1.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                o = np.array([dx, dy, dz], np.int32); c = (I + o) % n
                d = np.linalg.norm(G[c[:, 0], c[:, 1], c[:, 2]] + o - f, axis=1).astype(np.float32)
                f2 = np.where(d < f1, f1, np.minimum(f2, d)); f1 = np.minimum(f1, d)
    return f1, f2 - f1


# ------------------------------------------------------------------ texture raster
def raster(UVt, res):
    """UVt (nT,3,2) in 0..1 -> (tri index map, bary map); v up, image row 0 = top."""
    P = UVt * res; P = np.stack([P[..., 0], res - P[..., 1]], -1) - .5
    tid = np.full(res * res, -1, np.int32); bar = np.zeros((res * res, 3), np.float32)
    lo = np.maximum(np.ceil(P.min(1) - 1e-6), 0).astype(int); hi = np.minimum(np.floor(P.max(1) + 1e-6), res - 1).astype(int)
    a, b, c = P[:, 0], P[:, 1], P[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = (np.abs(det) > 1e-9) & (hi >= lo).all(1)
    size = np.where(ok, (hi - lo + 1).max(1), 0)
    for s0, s1 in ((1, 4), (4, 8), (8, 16), (16, 40), (40, 120), (120, 5000)):
        T = np.nonzero((size >= s0) & (size < s1))[0]
        if not len(T): continue
        chunk = max(1, int(6e6 // size[T].max() ** 2))
        for i in range(0, len(T), chunk):
            t = T[i:i + chunk]; m = size[t].max()
            gx, gy = np.meshgrid(np.arange(m), np.arange(m))
            X = lo[t, 0][:, None] + gx.ravel()[None]; Y = lo[t, 1][:, None] + gy.ravel()[None]
            dx = X - a[t, 0][:, None]; dy = Y - a[t, 1][:, None]
            u = (dx * (c[t, 1] - a[t, 1])[:, None] - dy * (c[t, 0] - a[t, 0])[:, None]) / det[t][:, None]
            v = (dy * (b[t, 0] - a[t, 0])[:, None] - dx * (b[t, 1] - a[t, 1])[:, None]) / det[t][:, None]
            e = -1e-4
            M = (u >= e) & (v >= e) & (u + v <= 1 - e) & (X <= hi[t, 0][:, None]) & (Y <= hi[t, 1][:, None])
            r, k = np.nonzero(M); px = Y[r, k] * res + X[r, k]
            tid[px] = t[r]; bar[px] = np.stack([1 - u[r, k] - v[r, k], u[r, k], v[r, k]], 1)
    return tid, bar

def interp(A, T, tid, bar):
    """per-vertex attribute A over triangles T sampled at texels (only valid texels)"""
    q = T[tid]; return (A[q[:, 0]].T * bar[:, 0] + A[q[:, 1]].T * bar[:, 1] + A[q[:, 2]].T * bar[:, 2]).T

def corner_tangents(V, T, UVt, N):
    """per-corner averaged tangents (welded where position+uv agree) and handedness, Mikk-like."""
    e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
    d1, d2 = UVt[:, 1] - UVt[:, 0], UVt[:, 2] - UVt[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; s = np.where(r < 0, -1., 1.)
    t = norm((e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * s[:, None])
    key = np.concatenate([T.reshape(-1, 1), np.round(UVt.reshape(-1, 2) * 65536).astype(np.int64), np.repeat(s, 3)[:, None].astype(np.int64)], 1)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    cn = N[T.ravel()]; ct = np.repeat(t, 3, 0); ct = norm(ct - cn * (ct * cn).sum(1, keepdims=True))
    P = V[T]; ang = []
    for k in range(3):
        a = norm(P[:, (k + 1) % 3] - P[:, k]); b = norm(P[:, (k + 2) % 3] - P[:, k]); ang.append(np.arccos(np.clip((a * b).sum(1), -1, 1)))
    ang = np.stack(ang, 1).ravel()
    S = np.zeros((inv.max() + 1, 3)); np.add.at(S, inv, ct * ang[:, None])
    return norm(S)[inv].reshape(-1, 3, 3), s

def dilate(img, mask, it=12):
    """grow island colours into the gutter"""
    img = img.copy(); mask = mask.copy()
    for _ in range(it):
        acc = np.zeros_like(img); cnt = np.zeros(mask.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            m = np.roll(mask, (dy, dx), (0, 1)); acc += np.roll(img, (dy, dx), (0, 1)) * m[..., None]; cnt += m
        new = ~mask & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; mask |= new
    return img

def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def save_png(path, a):
    from PIL import Image
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path)


def bvh(V, F):
    from mathutils.bvhtree import BVHTree
    T = tri_of_quads(F) if F.shape[1] == 4 else F
    return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(int(i) for i in t) for t in T])
def bvh_nearest(tree, P):
    from mathutils import Vector
    out = [tree.find_nearest(Vector(p)) for p in P]
    return (np.array([o[0][:] for o in out]), np.array([o[1][:] for o in out]), np.array([o[2] for o in out]), np.array([o[3] for o in out]))
