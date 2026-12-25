"""TANIK step 4: final low mesh (skin + cloth), weights, skirt bones. -> wit_low.npz, wit_hi_cloth.npz"""
from chlib import *
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

S = np.load(cache("wit_sculpt.npz")); C = np.load(cache("wit_cage.npz")); K = np.load(cache("wit_cloth.npz"))
bones = [str(b) for b in S["bones"]]; bi = {b: i for i, b in enumerate(bones)}
JH = {b: S["jh"][i] for b, i in bi.items()}; NB = len(bones); rng = np.random.RandomState(21)
is_hand = lambda b: b.startswith("hand") or ("_0" in b and b[-2:] in ("_l", "_r"))

# ---------------------------------------------------------------- skin: mixed level 0 / level 1
F0, UV0, W0 = C["F"], C["UV"], C["W"]; n0 = len(C["V"])
V1c, F1, UV1, _, ei = catmull_clark(C["V"], F0, UV0); V1 = S["VS"][:len(V1c)]; W1 = S["W"][:len(V1c)]
mw = W0[F0].mean(1); g = lambda f: sum(mw[:, bi[b]] for b in bones if f(b)); ctr = V1[F0].mean(1)
hand = g(is_hand); leg = g(lambda b: b[:-2] in ("thigh", "calf")); foot = g(lambda b: b[:-2] in ("foot", "ball"))
arm = g(lambda b: b[:-2] in ("upperarm", "lowerarm")) + hand
drop = ((leg + foot > .4) & (ctr[:, 2] > .30)) | ((arm < .4) & (ctr[:, 2] < 1.44) & (ctr[:, 2] > .30))   # never visible under the cloth
fine = ~drop & (hand < .55) & (leg + foot < .5)
sub = F1.reshape(-1, 4, 4); subuv = UV1.reshape(-1, 4, 4, 2)
T, U = tri_of_quads(sub[fine].reshape(-1, 4), subuv[fine].reshape(-1, 4, 2))
split = set(ei[fine].ravel().tolist()); ct, cu = [], []
for f in np.nonzero(~drop & ~fine)[0]:
    P, Q = [], []
    for k in range(4):
        P.append(int(F0[f, k])); Q.append(UV0[f, k])
        if int(ei[f, k]) in split: P.append(int(ei[f, k])); Q.append((UV0[f, k] + UV0[f, (k + 1) % 4]) / 2)
    s0 = next((i for i in range(len(P)) if P[i] >= n0), 0)          # fan from a split edge, if there is one
    for k in range(1, len(P) - 1):
        ix = (s0, (s0 + k) % len(P), (s0 + k + 1) % len(P)); ct.append([P[i] for i in ix]); cu.append([Q[i] for i in ix])
T = np.concatenate([T, np.array(ct)]); U = np.concatenate([U, np.array(cu)])
Vs, Ts, used = compact(V1, T); Ws = W1[used]; print("skin tris", len(Ts))

# ---------------------------------------------------------------- cloth helpers
BT = cKDTree(V1)
def prof(x):
    """fold profile 0..1: soft rise, sharper fall"""
    x = x - np.floor(x); return np.where(x < .62, .5 - .5 * np.cos(np.pi * x / .62), .5 + .5 * np.cos(np.pi * (x - .62) / .38))
def body_w(P, F, it):
    dd, i = BT.query(P, k=6); w = 1 / (dd + .01) ** 2; w /= w.sum(1, keepdims=True); W = (W1[i] * w[..., None]).sum(1)
    for b, j in bi.items():
        if is_hand(b) or b.startswith("lowerarm") or b in ("head", "neck_02"): W[:, j] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9); return laplace(W, F, it, .5)
def ragged(a, seed, lo, hi):
    t = np.stack([np.cos(a), np.sin(a), 0 * a], 1); n_ = .5 + .5 * np.clip(1.4 * fbm(t, 2.2, 2, seed), -1, 1)
    return lo + (hi - lo) * n_ + .075 * np.abs(vnoise(t, 9, seed + 3)) + .045 * np.abs(vnoise(t, 23, seed + 5))
def biggest(F, n):
    E = edges_of(F); l = connected_components(coo_matrix((np.ones(len(E)), E.T), (n, n)), directed=False)[1]; c = np.bincount(l[F[:, 0]]); return F[l[F[:, 0]] == c.argmax()]
def corner_uv(F, R, Cc, nr, nc, x0, x1):
    uv = np.stack([x0 + (x1 - x0) * Cc / nc, .006 + .988 * R / (nr - 1)], -1)[F]
    c = Cc[F]; wrap = (c.max(1) - c.min(1)) > nc / 2; uv[..., 0] += np.where(wrap[:, None] & (c < nc / 2), x1 - x0, 0); return uv
def edge_round(P, F, it=2):
    be = boundary_loops(F)[1]; bv = np.unique(be); nb = {}; P = P.copy()
    for a, b in be: nb.setdefault(int(a), []).append(int(b)); nb.setdefault(int(b), []).append(int(a))
    for _ in range(it): Q = P.copy(); P[bv] = [Q[v] * .5 + .5 * np.mean(Q[nb[int(v)]], 0) for v in bv]
    return P
def outward(P, F, axis_pts):
    N = vnormals(P, F); s = np.sign((N * (P - axis_pts)).sum(1).mean()); return N * s, (F if s > 0 else F[:, ::-1])
SK6 = np.radians([55, 125, 0, 180, -55, -125])          # front-left, front-right, side-left, side-right, back-left, back-right
cloth = []
BN = vnormals(V1, F1); BVHB = bvh(V1, F1)
def push_out(P, F, gap, it=3, tree=BVHB, rad=.07):
    """keep the sheet outside the skin: move penetrating or too close points along the surface normal, then smooth the push"""
    for _ in range(it):
        D = np.zeros_like(P)
        for i, p in enumerate(P):
            q, n, _, dist = tree.find_nearest(p.tolist(), rad)
            if q is None: continue
            n = np.array(n); sd = (p - np.array(q)) @ n
            if sd < gap: D[i] = n * (gap - sd)
        if np.abs(D).max() < 5e-4: break
        P = P + np.maximum(np.abs(D), np.abs(laplace(D, F, 3, .5))) * np.sign(np.where(D != 0, D, laplace(D, F, 3, .5)))
    return P

# ---------------------------------------------------------------- tunic
F, R, Cc = K["tF"], K["tR"].astype(int), K["tC"].astype(int); nr, nc = int(K["tNR"]), int(K["tNC"]); fr = K["tFr"]
P = laplace(K["tV"], F, 2, .4); N, F = outward(P, F, np.stack([0 * P[:, 2], 0 * P[:, 2], P[:, 2]], 1)); zz = P[:, 2]
# cowl folds: nested hanging arcs between the straps
xx = P[:, 0] - .015; ds = 1.95 - zz + 5.6 * xx ** 2 * smooth(1.05, 1.45, zz)
fw = smooth(.25, .8, fr); ph = ds / (.036 + .040 * smooth(.05, .6, ds)) + 1.0 * fbm(P, 5, 2, 8) + xx * 2.2
hcow = .018 * np.clip(fw * smooth(1.18, 1.62, zz) * prof(ph) * (.75 + .5 * vnoise(P, 6, 9)), 0, 1.3)
az = Cc / nc * 2 * np.pi; ver = az * 5.2 / np.pi + .8 * fbm(P * [1, 1, .25], 6, 2, 15)
hver = .014 * prof(ver) * (1 - smooth(1.05, 1.50, zz)) * (.5 + .6 * smooth(-.5, .8, vnoise(P * [1, 1, .2], 7, 16)))
pull = .0032 * prof((np.abs(P[:, 0]) * .9 + zz * .8) / .040 + .5 * fbm(P, 8, 2, 18)) * np.exp(-((zz - 1.50) / .10) ** 2) * (1 - fw * .6)
P = P + N * (hcow + hver + pull + .0030 * fbm(P, 22, 3, 19) + .0014 * fbm(P, 55, 2, 20) + .004)[:, None]; P = laplace(P, F, 1, .35)
azd = np.degrees(az)
hem = ragged(az, 31, .752, .835) - .055 * np.exp(-((azd - 262) / 24) ** 2) + .06 * np.exp(-((((azd + 180) % 360) - 172) / 9) ** 2) + .05 * np.exp(-((azd - 188) / 8) ** 2)
f1, _ = worley(np.stack([az * .19, zz, 0 * zz], 1), 24, 5); nh = 1 - smooth(.03, .17, zz - hem)
kill = (zz < hem) | ((f1 < .46 * nh) & (vnoise(P, 11, 33) > -.35)) | ((f1 < .22) & (vnoise(P, 5, 36) > .62) & (zz < 1.55))
F = biggest(F[kill[F].sum(1) < 2], len(P)); P = push_out(edge_round(P, F), F, .0065)
W = np.concatenate([body_w(P, F, 25), np.zeros((len(P), 12))], 1); z = P[:, 2]; top = 1 - smooth(.98, 1.16, z); low = 1 - smooth(.84, .98, z); a_ = np.arctan2(-P[:, 1] + .01, P[:, 0])
s = np.stack([np.maximum(0, np.cos(np.clip(np.angle(np.exp(1j * (a_ - x))) * 1.5, -np.pi / 2, np.pi / 2))) ** 1.5 for x in SK6], 1); s /= s.sum(1, keepdims=True)
for c in "lr":            # the hip joint must not drag the cloth, the skirt chains do
    for b in ("thigh_", "calf_"): W[:, bi["pelvis"]] += W[:, bi[b + c]]; W[:, bi[b + c]] = 0
W[:, :NB] *= (1 - top)[:, None]; W[:, NB:NB + 6] = s * (top * (1 - low))[:, None]; W[:, NB + 6:] = s * (top * low)[:, None]
cloth.append((P, F, corner_uv(F, R, Cc, nr, nc, .004, .546), W))

# ---------------------------------------------------------------- trousers
NCl, NRl = int(K["lNC"]), int(K["lNR"])
for i, (c, x0) in enumerate((("l", .554), ("r", .778))):
    P, F = K[c + "V"], K[c + "F"]; P = laplace(P, F, 1, .4); R = np.arange(len(P)) // NCl; Cc = np.arange(len(P)) % NCl; z = P[:, 2]; az = Cc / NCl * 2 * np.pi
    N, F = outward(P, F, np.stack([np.interp(-z, [-1.1, -.615, -.17], [JH[b + c][0] for b in ("thigh_", "calf_", "foot_")]), 0 * z, z], 1))
    hk = .0095 * (.35 + .9 * smooth(-.5, .6, vnoise(P, 8, 67 + i))) * prof(z / .052 + .9 * fbm(P * [1, 1, .6], 7, 2, 50 + i) + .5 * np.sin(az + 1.7 * i)) * (np.exp(-((z - .60) / .085) ** 2) * (.4 + .6 * smooth(-.6, .6, np.sin(az))) + .9 * np.exp(-((z - .27) / .085) ** 2))
    hv = .0045 * (.3 + .7 * smooth(-.4, .6, vnoise(P, 5, 66 + i))) * prof(az * 2.6 / np.pi + fbm(P * [1, 1, .2], 7, 2, 60 + i)); P = P + N * (hk + hv + .0028 * fbm(P, 24, 3, 62 + i))[:, None]; P = laplace(P, F, 1, .3)
    hem = ragged(az, 71 + 9 * i, .172 + .012 * i, .222); f1, _ = worley(np.stack([az * .08, z, 0 * z + i], 1), 26, 8 + i)
    kill = (z < hem) | (z > 1.035) | ((f1 < .36) & (z < hem + .09) & (vnoise(P, 12, 80 + i) > 0)); F = biggest(F[kill[F].sum(1) < 2], len(P)); P = push_out(edge_round(P, F), F, .005)
    W = body_w(P, F, 14); o = "r" if c == "l" else "l"; W[:, bi["calf_" + c]] += W[:, bi["foot_" + c]] + W[:, bi["ball_" + c]] + W[:, bi["calf_" + o]]; W[:, bi["thigh_" + c]] += W[:, bi["thigh_" + o]]
    for b in bones:
        if b not in ("pelvis", "thigh_" + c, "calf_" + c): W[:, bi[b]] = 0
    W[:, bi["pelvis"]] *= smooth(.86, 1.0, z); W /= W.sum(1, keepdims=True)
    cloth.append((P, F, corner_uv(F, R, Cc, NRl, NCl, x0, x0 + .216), np.concatenate([W, np.zeros((len(P), 12))], 1)))
A, off = [[], [], [], []], 0
for P, F, U_, W in cloth: Pc, Fc, us = compact(P, F); [l.append(x) for l, x in zip(A, (Pc, Fc + off, U_, W[us]))]; off += len(Pc)
hV, hF, hU, hW = map(np.concatenate, A)

# ---------------------------------------------------------------- game resolution cloth: decimate, protect torn borders
me = bpy.data.meshes.new("c"); me.from_pydata(hV.tolist(), [], hF.tolist()); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", hU.ravel())
ob = bpy.data.objects.new("c", me); bpy.context.collection.objects.link(ob)
md = ob.modifiers.new("d", "DECIMATE"); md.ratio = .40; md.use_collapse_triangulate = True
m2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); lV = np.zeros(len(m2.vertices) * 3); m2.vertices.foreach_get("co", lV); lV = lV.reshape(-1, 3)
lT = np.array([list(p.vertices) for p in m2.polygons]); lU = np.zeros(len(m2.loops) * 2); m2.uv_layers[0].data.foreach_get("uv", lU); lU = lU.reshape(-1, 3, 2)
dd, i = cKDTree(hV).query(lV, k=3); w = 1 / (dd + 1e-4); w /= w.sum(1, keepdims=True); lW = (hW[i] * w[..., None]).sum(1); print("cloth tris", len(lT), "from", 2 * len(hF))
# frayed threads: thin bent strips hanging from the torn edges
be = boundary_loops(lT)[1]; hN = vnormals(lV, lT); tV, tT, tU, tW = [], [], [], []; o = len(lV); uvof = {int(a): b for t, u in zip(lT, lU) for a, b in zip(t, u)}
for a, b in be[rng.rand(len(be)) < .36]:
    r_ = rng.rand(); p = lV[a] * r_ + lV[b] * (1 - r_); ed = norm(lV[b] - lV[a]); L = rng.gamma(2.2, .0065) + .004
    dn = norm(np.array([0, 0, -1.]) + rng.normal(0, .45, 3) + .35 * hN[a]); wd = ed * rng.uniform(.0006, .0014); q1 = p + dn * L * .55; q2 = q1 + norm(dn + rng.normal(0, .35, 3) + [0, 0, -.4]) * L * .45
    tV += [p - wd - dn * .002, p + wd - dn * .002, q1 - wd * .8, q1 + wd * .8, q2]; tT += [[o, o + 1, o + 3], [o, o + 3, o + 2], [o + 2, o + 3, o + 4]]; tU += [[uvof[int(a)]] * 3] * 3; tW += [lW[a]] * 5; o += 5
tU = np.array(tU, float) + np.array([[0, 0], [2e-4, 0], [0, 2e-4]]); print("thread tris", len(tT))
cV = np.concatenate([lV, np.array(tV)]); cT = np.concatenate([lT, np.array(tT)]); cU = np.concatenate([lU, tU]); cW = np.concatenate([lW, np.array(tW)])

# ---------------------------------------------------------------- merge + tunic bones
sk = ["tunic_fl", "tunic_fr", "tunic_sl", "tunic_sr", "tunic_bl", "tunic_br"]; sb = [b + "_01" for b in sk] + [b + "_02" for b in sk]
ring = lambda z, rx, ry: np.stack([rx * np.cos(SK6), .008 - ry * np.sin(SK6), 0 * SK6 + z], 1); r1, r2, r3 = ring(1.10, .155, .120), ring(.93, .185, .145), ring(.755, .205, .160)
Vf = np.concatenate([Vs, cV]); Tf = np.concatenate([Ts, cT + len(Vs)]); Uf = np.concatenate([U, cU]); mat = np.r_[np.zeros(len(Ts), int), np.ones(len(cT), int)]
Wf = limit_weights(np.concatenate([np.concatenate([Ws, np.zeros((len(Ws), 12))], 1), cW]), 4)
print("total tris", len(Tf), "verts", len(Vf), "z", Vf[:, 2].min().round(4), Vf[:, 2].max().round(4))
np.savez(cache("wit_low.npz"), V=Vf, T=Tf, U=Uf, mat=mat, W=Wf, bones=np.array(bones + sb), jh=np.concatenate([S["jh"], r1, r2]), jt=np.concatenate([S["jt"], r2, r3]))
np.savez(cache("wit_hi_cloth.npz"), V=hV, F=hF, U=hU)
