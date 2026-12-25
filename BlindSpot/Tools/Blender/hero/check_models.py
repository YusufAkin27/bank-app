"""Model checks of V05 section 16 on the exported FBX files (what Unreal gets), not on the source scenes.
    python3 check_models.py [name filter ...]      table on stdout, details in KorNokta/Blender/Props/checks_props.json
Columns: tris; deg = degenerate faces; dup = doubled faces; nm = edges with more than two faces; open = share of boundary edges (sheets such as glass or
cut pipe ends are meant to be open); inv = closed shells with inward normals; zf = faces lying within 0.12 mm on a parallel foreign face;
str = share of the area with UV stretch above 2:1; px/cm = texel density median (5..95 %); uv = corners outside 0..1 on unique atlases."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from herogeo import *
from mathutils.bvhtree import BVHTree
from PIL import Image

MESH, MAT = [json.load(open(os.path.join(bs.MAN, f"{m}_hero.json"))) for m in ("meshes", "materials")]
ALLMAT = {}
for f in sorted(os.listdir(bs.MAN)):
    if f.startswith("materials_"):
        ALLMAT.update(json.load(open(os.path.join(bs.MAN, f))))
RES = {}


def res(tex):
    if tex not in RES:
        p = os.path.join(bs.TEX, tex + ".png")
        try:
            with Image.open(p) as im:
                im.verify()
            RES[tex] = Image.open(p).size[0]
        except Exception as e:
            RES[tex] = None
    return RES[tex]


def shells(n, ed):
    par = np.arange(n)
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for a, b in ed:
        a, b = find(a), find(b)
        if a != b:
            par[a] = b
    return np.array([find(i) for i in range(n)])


def check(name, e):
    bs.reset()
    bpy.ops.import_scene.fbx(filepath=os.path.join(bs.ART, e["file"]))
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith("UCX")]
    o = obs[0]
    bad = []
    if len(obs) > 1:
        bad.append("more than one mesh in the file")
    if any(abs(o.matrix_world.to_scale()[i] * (100 if o.data and max(o.dimensions) > 20 else 1) - 1) > .02 and abs(o.matrix_world.to_scale()[i] - .01) > .001 for i in range(3)):
        bad.append("scale %s" % list(o.matrix_world.to_scale()))
    me = o.data
    me.transform(o.matrix_world)
    me.calc_loop_triangles()
    nv, nt = len(me.vertices), len(me.loop_triangles)
    P = np.empty(nv * 3, "f4"); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype("f8")
    I = np.empty(nt * 3, "i4"); me.loop_triangles.foreach_get("vertices", I); I = I.reshape(-1, 3)
    L = np.empty(nt * 3, "i4"); me.loop_triangles.foreach_get("loops", L); L = L.reshape(-1, 3)
    M = np.empty(nt, "i4"); me.loop_triangles.foreach_get("material_index", M)
    U = np.empty(len(me.loops) * 2, "f4"); me.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2).astype("f8")
    # weld by position: the FBX splits nothing, but shared seams must count as closed
    key = np.round(P / 2e-6).astype("i8")
    _, w = np.unique(key, axis=0, return_inverse=True)
    w = w.ravel()
    W = w[I]
    T_ = P[I]
    fn = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0])
    ar = np.linalg.norm(fn, axis=1) / 2
    deg = (ar < 1e-12) | (W[:, 0] == W[:, 1]) | (W[:, 1] == W[:, 2]) | (W[:, 0] == W[:, 2])
    ok = ~deg
    s = np.sort(W[ok], axis=1)
    dup = len(s) - len(np.unique(s, axis=0))
    E_ = np.concatenate([W[ok][:, [0, 1]], W[ok][:, [1, 2]], W[ok][:, [2, 0]]])
    ue, inv_, cnt = np.unique(np.sort(E_, axis=1), axis=0, return_inverse=True, return_counts=True)
    inv_ = inv_.ravel()
    nm, opn = int((cnt > 2).sum()), int((cnt == 1).sum())
    sh = shells(w.max() + 1, ue)
    fs = sh[W[:, 0]]
    fopen = np.zeros(w.max() + 1, bool)
    b = ue[cnt == 1]
    fopen[sh[b[:, 0]]] = True
    c0 = P.mean(0)
    vol = np.einsum('ij,ij->i', T_[:, 0] - c0, np.cross(T_[:, 1] - c0, T_[:, 2] - c0)) / 6
    inward = 0
    ids, r = np.unique(fs, return_inverse=True)
    V_ = np.bincount(r.ravel(), vol)
    for i, v in zip(ids, V_):
        if not fopen[i] and v < -1e-11:
            inward += 1
    # z-fighting: nearest foreign shell with a parallel face
    zf = 0
    tree = BVHTree.FromPolygons(P.tolist(), I.tolist(), epsilon=0)
    C, n_ = T_.mean(1), fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20)
    pick = np.nonzero(ok & (ar > 1e-7))[0]
    if len(pick) > 60000:
        pick = np.random.default_rng(1).choice(pick, 60000, replace=False)
    zlist = []
    for i in pick:
        for sg in (1, -1):
            p, d = C[i] + n_[i] * sg * 2e-6, n_[i] * sg
            h = tree.ray_cast(Vector(p), Vector(d), 1.2e-4)
            if h[0] is not None and fs[h[2]] != fs[i] and float(np.dot(n_[h[2]], n_[i])) > .995:       # both face the same way: they flicker
                bk = 0                                                                                    # buried inside another solid: never seen
                for ax in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                    g = tree.ray_cast(Vector(C[i] + n_[i] * 2.5e-4), Vector(ax))
                    bk += g[0] is not None and float(np.dot(n_[g[2]], ax)) > 0
                if bk >= 4:
                    break
                zf += 1
                zlist.append([round(float(x) * 100, 1) for x in C[i]])
                break
    # UV
    q = U[L]
    e1, e2 = T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]
    l1 = np.linalg.norm(e1, axis=1)
    x = e1 / np.maximum(l1, 1e-12)[:, None]
    ex, ey = np.einsum('ij,ij->i', e2, x), np.linalg.norm(e2 - x * np.einsum('ij,ij->i', e2, x)[:, None], axis=1)
    a, b2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    good = ok & (l1 > 1e-7) & (ey > 1e-7)
    J1 = np.zeros((nt, 2)); J2 = J1.copy()
    J1[good] = a[good] / l1[good][:, None]
    J2[good] = (b2[good] - J1[good] * ex[good][:, None]) / ey[good][:, None]
    A_, B_, D_ = (J1 ** 2).sum(1), (J1 * J2).sum(1), (J2 ** 2).sum(1)
    m_ = (A_ + D_) / 2
    k_ = np.sqrt(np.maximum((A_ - D_) ** 2 / 4 + B_ ** 2, 0))
    s1, s2 = np.sqrt(m_ + k_), np.sqrt(np.maximum(m_ - k_, 1e-20))
    out = {"tris": nt, "materials": len(me.materials), "degenerate": int(deg.sum()), "duplicate": int(dup), "nonmanifold": nm, "open_edges": opn, "open_share": round(opn / max(1, len(ue)), 4),
           "inward_shells": inward, "zfight": zf, "zfight_at_cm": zlist[::max(1, len(zlist) // 12)], "collision": e.get("collision"), "nanite": e.get("nanite"), "uv": {}}
    st = tot = 0
    for i, m in enumerate(me.materials):
        g = good & (M == i)
        mn = m.name.split(".")[0]
        d = ALLMAT.get(mn)
        if d is None:
            bad.append("material %s missing" % mn)
            continue
        tx = d.get("textures", {})
        for t in tx.values():
            if res(t) is None:
                bad.append("texture %s missing or broken" % t)
        if not g.any() or "BC" not in tx:
            continue
        til = d.get("scalars", {}).get("Tiling", 1)
        px = (res(tx["BC"]) or 0) * til
        dens = np.sqrt(s1[g] * s2[g]) * px / 100
        od = np.argsort(dens)
        cw = np.cumsum(ar[g][od]) / ar[g].sum()
        pc = [float(dens[od][min(len(od) - 1, np.searchsorted(cw, t))]) for t in (.05, .5, .95)]
        sr = s1[g] / np.maximum(s2[g], 1e-12)
        bad_a = 0.0 if d.get("master") == "M_Emissive" else float(ar[g][sr > 2].sum())            # glow gradients are stretched on purpose
        st += bad_a
        tot += float(ar[g].sum())
        over = 0
        if til == 1 and "Hero" in tx["BC"]:
            over = int(((q[g] < -1e-4) | (q[g] > 1 + 1e-4)).any(axis=(1, 2)).sum())
        out["uv"][mn] = {"px_per_cm": [round(p, 1) for p in pc], "stretch_area": round(bad_a / float(ar[g].sum()), 4), "outside": over}
    out["stretch_area"] = round(st / max(tot, 1e-9), 4)
    lo, hi = P.min(0) * 100, P.max(0) * 100
    want = [e["min_cm"], e["max_cm"]]
    got = [[lo[0], -hi[1], lo[2]], [hi[0], -lo[1], hi[2]]]
    if max(abs(a - b) for p, q_ in zip(want, got) for a, b in zip(p, q_)) > .2:
        bad.append("bounds differ from the manifest: %s" % [[round(float(x), 1) for x in p] for p in got])
    if deg.any(): bad.append("degenerate faces")
    if dup: bad.append("doubled faces")
    if nm: bad.append("%d edges with >2 faces" % nm)
    if inward: bad.append("inward normals")
    if zf: bad.append("z-fighting")
    if out["stretch_area"] > .02: bad.append("UV stretch")
    if any(u["outside"] for u in out["uv"].values()): bad.append("UV outside the atlas")
    if e.get("physics") and e.get("collision") == "complex": bad.append("physics needs simple collision")
    out["problems"] = bad
    return out


if __name__ == "__main__":
    flt = sys.argv[1:]
    OUT = os.path.join(bs.ART, "..", "KorNokta", "Blender", "Props", "checks_props.json")
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    lines = []
    for n in sorted(MESH):
        if flt and not any(f in n for f in flt):
            continue
        r = check(n, MESH[n])
        old[n] = r
        d = " ".join("%.0f(%.0f..%.0f)" % (u["px_per_cm"][1], u["px_per_cm"][0], u["px_per_cm"][2]) for u in r["uv"].values())
        lines.append(f"## {n:36s} tris {r['tris']:6d} deg {r['degenerate']} dup {r['duplicate']} nm {r['nonmanifold']} open {r['open_share']:.3f} inv {r['inward_shells']} zf {r['zfight']} str {r['stretch_area']:.3f} px/cm {d} | {'; '.join(r['problems']) or 'ok'}")
        print(lines[-1])
        sys.stdout.flush()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(old, open(OUT, "w"), indent=1)
