"""Real 3D firs outside the corridor windows, reduced from Poly Haven fir_tree_01 (CC0, photogrammetry based). Usage: python3 window_firs.py [near far]
SM_Ext_Fir_A..C      about 200k triangles, every needle is a diamond (fewer, larger needles than the source, same leaf area); 10 - 60 m from the windows
SM_Ext_FirGroup_A..C 9 - 12 trees with a few thousand triangles each, misty emissive silhouette, 55 - 160 m
Pivot = trunk foot. The normals lean away from the moon, which stands behind the trees."""
import json
import sys
from geo import *

YW = .0145      # needle width of the young firs before thinning, metres
AWAY = -unit([.40, .74, .53])


def load(asset="fir_tree_01"):
    """Needles as (base, tip, uv) and wood triangles per tree, Z up, metres."""
    SRC = os.path.join(bs.ART, "ThirdParty/polyhaven", asset); CACHE = os.path.join(SP, f"_{asset}.npz")
    if os.path.exists(CACHE):
        return np.load(CACHE)
    g = json.load(open(f"{SRC}/{asset}_1k.gltf")); ac, bv = g["accessors"], g["bufferViews"]; b = np.memmap(f"{SRC}/{asset}.bin", "u1", "r")

    def A(i):
        a = ac[i]; v = bv[a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); t = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]; n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        return np.frombuffer(b[o:o + a["count"] * n * np.dtype(t).itemsize].tobytes(), t).reshape(-1, n)
    import scipy.sparse as sp
    import scipy.sparse.csgraph as cg
    out = {}
    for k, m in enumerate(g["meshes"]):
        for p in m["primitives"]:
            nm = g["materials"][p["material"]]["name"].replace(asset + "_", "").replace("twigs", "twig"); P = A(p["attributes"]["POSITION"])[:, [0, 2, 1]] * [1, -1, 1]; I = A(p["indices"]).reshape(-1, 3).astype(int); uv = A(p["attributes"][next(x for x in p["attributes"] if x.startswith("TEXCOORD"))]) if any(x.startswith("TEXCOORD") for x in p["attributes"]) else P[:, [0, 2]]
            if nm != "twig":
                key = "trunk" if nm.startswith("trunk") else nm; out[f"{k}_{key}_P"], out[f"{k}_{key}_I"], out[f"{k}_{key}_U"] = P.astype("f4"), I, uv; continue
            w = np.unique(np.round(P * 5000).astype(np.int64) @ np.array([1, 1 << 20, 1 << 40]), return_inverse=True)[1].ravel(); J = w[I]; l = cg.connected_components(sp.coo_matrix((np.ones(len(J) * 2, "f4"), (np.r_[J[:, 0], J[:, 1]], np.r_[J[:, 1], J[:, 2]])), shape=(w.max() + 1,) * 2), False)[1][J[:, 0]]
            c = np.bincount(l); o = np.argsort(l, kind="stable"); nt = np.bincount(c).argmax(); four = c[l[o]] == nt; T = I[o][four].reshape(-1, 3 * nt); print('triangles per needle', nt, end=' '); Q = P[T]; ce = Q.mean(1, keepdims=True); a = np.take_along_axis(Q, np.linalg.norm(Q - ce, axis=2).argmax(1)[:, None, None], 1); d = np.take_along_axis(Q, np.linalg.norm(Q - a, axis=2).argmax(1)[:, None, None], 1)
            out[f"{k}_a"], out[f"{k}_b"], out[f"{k}_uv"] = a[:, 0].astype("f4"), d[:, 0].astype("f4"), uv[T].mean(1); rest = I[o][~four]; u, inv = np.unique(rest, return_inverse=True); out[f"{k}_twig_P"], out[f"{k}_twig_I"], out[f"{k}_twig_U"] = P[u].astype("f4"), inv.reshape(-1, 3), uv[u]
            L = np.linalg.norm(a - d, axis=2); ar = np.linalg.norm(np.cross(Q[:, 1::3] - Q[:, 0::3], Q[:, 2::3] - Q[:, 0::3]), axis=2).sum(1) / 2; print("area cm2", np.median(ar) * 1e4, "total m2", ar.sum(), "tree", k, len(T), "needles, length", np.percentile(L, [5, 50, 95]).round(4), "height", P[:, 2].max().round(1), "other twig tris", len(rest), flush=True)
    np.savez(CACHE, **out); return np.load(CACHE)


def needles(D, k, n, r, le, wi):
    """n diamonds that keep the leaf area of all needles; le = length factor, wi = width in metres."""
    a, b, uv = D[f"{k}_a"], D[f"{k}_b"], D[f"{k}_uv"]; i = r.choice(len(a), min(n, len(a)), False); a, b, uv = a[i], b[i], uv[i]; d = b - a; L = np.linalg.norm(d, axis=1, keepdims=True); d = d / (L + 1e-9); c = (a + b) / 2; s = unit(np.cross(d, r.normal(size=d.shape))); h = L * le / 2; w = wi / 2 * r.uniform(.7, 1.3, (len(a), 1)); return np.stack([c - d * h, c + s * w - d * h * .2, c + d * h, c - s * w - d * h * .2], 1), uv


def nrm(P, z0=0.):
    rad = P * [1, 1, 0]; rad = rad / (np.linalg.norm(rad, axis=-1, keepdims=True) + .3); return unit(rad * .8 + AWAY * 1.1 + [0, 0, .1])


def wood(g, D, k, key, mat, keep=1., sc=1.):
    P, I, U = D[f"{k}_{key}_P"], D[f"{k}_{key}_I"], D[f"{k}_{key}_U"]
    if keep < 1:
        me = bpy.data.meshes.new("t"); me.from_pydata(P.tolist(), [], I.tolist()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; w = o.modifiers.new("w", "WELD"); w.merge_threshold = 1e-4; m = o.modifiers.new("d", "DECIMATE"); m.ratio = keep; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); P = np.array([v.co[:] for v in e.vertices]); I = np.array([t.vertices[:] for t in e.loop_triangles]); bpy.data.objects.remove(o); th = np.arctan2(P[:, 1], P[:, 0]); U = np.stack([th / 6.283, P[:, 2] * .5], -1)
    g.add(P * sc, np.c_[I, I[:, 2]], U, mat, normals=nrm(P))


def near():
    D = load()
    for k, (n, le, wi) in enumerate(((120000, 1.8, .0145), (95000, 1.8, .0137), (80000, 1.4, .0085))):
        bs.reset(); r = np.random.default_rng(40 + k); g = Geo(); Q, uv = needles(D, k, n, r, le, wi); m = len(Q); g.add(Q.reshape(-1, 3), np.arange(4 * m).reshape(-1, 4), np.repeat(uv, 4, 0), "MI_Ext_FirNight", normals=np.repeat(nrm(Q.mean(1)), 4, 0))
        wood(g, D, k, "trunk", "MI_Ext_FirBark", .10); wood(g, D, k, "bark", "MI_Ext_FirBark"); wood(g, D, k, "dead_branches", "MI_Ext_FirBark"); export(g.finish("SM_Ext_Fir_" + "ABC"[k], custom=True), "Exterior", "none", nanite=True)


def young():
    """Young firs with branches down to the ground (Poly Haven fir_sapling_medium), 6 - 9 m."""
    D = load("fir_sapling_medium")
    for k, n in enumerate((110000, 90000, 85000)):
        bs.reset(); r = np.random.default_rng(140 + k); g = Geo(); c = len(D[f"{k}_a"]); f = max(1., (c / n) ** .5); Q, uv = needles(D, k, n, r, min(1.6, f), YW * f); m = len(Q); print("needles", c, "kept", m, f)
        g.add(Q.reshape(-1, 3), np.arange(4 * m).reshape(-1, 4), np.repeat(uv, 4, 0), "MI_Ext_FirNight", normals=np.repeat(nrm(Q.mean(1)), 4, 0)); [wood(g, D, k, w, "MI_Ext_FirBark") for w in ("branches", "branches_dead")]; export(g.finish("SM_Ext_FirYoung_" + "ABC"[k], custom=True), "Exterior", "none", nanite=True)


def lowtree(g, D, k, r, base, s, yaw, col, foot, zmax, n=5200):
    """Distant fir: a trunk strip and large needle clumps. UV = mist column and height, as on the ridges."""
    Q, _ = needles(D, k, n, r, 4.4, .055); c, sn = np.cos(yaw), np.sin(yaw); R = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]); H = D[f"{k}_trunk_P"][:, 2].max(); h = np.linspace(0, H * .97, 7); w = .17 * (1 - h / H) + .02
    P = (Q @ R.T) * s + base; vv = lambda z: np.clip((z - foot) / (zmax - foot) + .0, .002, .998); u = (col + .04 + .92 * r.random()) / 4; m = len(P); z = P[..., 2] + (Q[..., 2] - H * .6) * .8; g.add(P.reshape(-1, 3), np.arange(4 * m).reshape(-1, 4), np.stack([np.full(4 * m, u), vv(z).ravel()], -1), "MI_Ext_RidgeMist", normals=np.broadcast_to(AWAY, (4 * m, 3)))
    for a in (0, np.pi / 2):
        d = np.array([np.cos(a), np.sin(a), 0]); T = np.stack([[d * x * wi + [0, 0, hh] for x in (-1, 1)] for hh, wi in zip(h, w)]) * s + base; g.grid(T, np.stack([np.full(T.shape[:2], u), vv(T[..., 2] - 3)], -1), "MI_Ext_RidgeMist", normals=np.broadcast_to(AWAY, T.shape))


def far():
    D = load()
    for j in range(3):
        bs.reset(); r = np.random.default_rng(70 + j); g = Geo(); pts = []
        while len(pts) < (12, 10, 9)[j]:
            p = r.uniform([-15, -8], [15, 8])
            if all(np.hypot(*(p - q)) > 3.6 for q in pts):
                pts.append(p)
        for p in pts:
            lowtree(g, D, r.integers(3), r, np.array([p[0], p[1], -r.uniform(2.5, 5.5)]), r.uniform(.75, 1.2), r.random() * 6.28, 3, -1., 17.)
        export(g.finish("SM_Ext_FirGroup_" + "ABC"[j], custom=True), "Exterior", "none", nanite=True)


def outlines(n=24):
    """Real half outlines (left and right radius at 26 heights, tree height 1) for the ridge trees."""
    D = load(); r = np.random.default_rng(5); O = []
    for i in range(n):
        k = i % 3; P = np.r_[D[f"{k}_a"][::7], D[f"{k}_b"][::7]]; H = P[:, 2].max(); a = r.random() * 6.28; x = P[:, 0] * np.cos(a) + P[:, 1] * np.sin(a); zz = np.linspace(P[:, 2].min(), H, 27); L = []
        for z0, z1 in zip(zz, zz[1:]):
            q = x[(P[:, 2] >= z0) & (P[:, 2] < z1)]; L.append([-np.percentile(q, 1.5) if len(q) else .02, np.percentile(q, 98.5) if len(q) else .02])
        O.append(np.c_[np.clip(L, .02, None) / H, (zz[:-1] + zz[1:]) / 2 / H])
    return O


if __name__ == "__main__":
    for k in sys.argv[1:] or ("near", "far"):
        dict(near=near, young=young, far=far, load=load)[k]()
