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
hdw = g(lambda b: b == "head"); hidden = (arm < .25) & (ctr[:, 2] < 1.62) & (np.abs(ctr[:, 0]) < .10); drop |= hidden; fine = ~drop & (hand < .55) & (hdw < .97) & (leg < .5) & ~((ctr[:, 2] < 1.74) & (np.abs(ctr[:, 0]) < .14) & (arm < .3) & (ctr[:, 2] > .5) & (ctr[:, 1] > -.06))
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
def ragged(a, seed, lo, hi, k=1.):
    t = np.stack([np.cos(a), np.sin(a), 0 * a], 1); n_ = .5 + .5 * np.clip(1.4 * fbm(t, 2.2, 2, seed), -1, 1)
    return lo + (hi - lo) * n_ + k * (.060 * np.abs(vnoise(t, 9, seed + 3)) + .050 * np.abs(vnoise(t, 26, seed + 5)))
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
P = laplace(K["tV"], F, 1, .4); q_ = K["tV"]; side_ = smooth(.075, .115, np.abs(q_[:, 0])) * smooth(1.24, 1.32, q_[:, 2]) * (1 - smooth(1.62, 1.70, q_[:, 2])) * (fr > -.2); P = laplace(P, F, 70, .6, side_)      # flat flanks: folds live in the middle, the chest stays a narrow box
N, F = outward(P, F, np.stack([0 * P[:, 2], 0 * P[:, 2], P[:, 2]], 1)); zz = P[:, 2]
az = Cc / nc * 2 * np.pi
azd = np.degrees(az); fq = np.stack([az * .19, zz * .10, 0 * zz], 1); u_ = az * .19 / .046 + .9 * fbm(fq, 9, 2, 91) + .10 * np.sin(zz * 5); fp = u_ - np.floor(u_); fold = np.where(fp < .62, np.maximum(np.sin(np.pi * fp / .62), 0) ** 1.4, -.55 * np.sin(np.pi * (fp - .62) / .38))
fold *= smooth(-.35, .35, fr) * (1 - smooth(1.36, 1.56, zz)) * (.55 + .45 * smooth(-.5, .5, vnoise(fq, 14, 92))) * (.0085 + .0060 * (1 - smooth(.80, 1.20, zz)))      # long hanging folds that end under the cowl
fold *= .45; tens = np.zeros(len(P))          # pulled folds: they radiate from the points that carry the cloth
for (x_, z_), k_, A_, d0, d1, sd_ in (((.088, 1.885), 5.2, .0062, .05, .40, 1), ((-.094, 1.870), 4.8, .0070, .05, .46, 2), ((.150, 1.130), 4.4, .0060, .05, .30, 3), ((-.155, 1.150), 4.6, .0070, .05, .34, 4), ((.125, 1.52), 5.0, .0040, .03, .20, 5), ((-.130, 1.50), 5.0, .0044, .03, .22, 6)):
    dx, dz = P[:, 0] - x_, zz - z_; d_ = np.hypot(dx, dz); th_ = np.arctan2(dz, dx); q3 = np.stack([th_ * .15, d_ * .25, 0 * d_ + sd_], 1); u3 = th_ * k_ + .55 * fbm(q3, 9, 2, 120 + sd_); f3_ = u3 - np.floor(u3); w3 = np.where(f3_ < .42, np.sin(np.pi * f3_ / .42) ** 1.6, -.35 * np.sin(np.pi * (f3_ - .42) / .58))
    tens += A_ * w3 * smooth(d0, d0 + .07, d_) * (1 - smooth(d1 * .55, d1, d_)) * smooth(-.6, .5, vnoise(q3, 7, 130 + sd_)) * np.where(sd_ < 3, smooth(-.1, .5, fr), smooth(-.75, -.2, fr))
gz_ = zz + .30 * P[:, 0] + .020 * fbm(P, 6, 2, 140); g_ = gz_ / .052 + .5 * fbm(P * [1, 1, .4], 7, 2, 141); g_ = g_ - np.floor(g_)           # cloth gathered above the hips
gath = .0062 * np.where(g_ < .5, np.sin(np.pi * g_ / .5) ** 1.4, -.3 * np.sin(np.pi * (g_ - .5) / .5)) * np.exp(-((zz - 1.235) / .080) ** 2) * smooth(-.15, .55, vnoise(P, 6, 142) + .25 * np.abs(P[:, 0]) / .15)
P = P + N * (.0018 * fbm(P, 22, 3, 19) + .0008 * fbm(P, 55, 2, 20) + .003 + fold + tens + gath)[:, None]
hem = ragged(az, 31, .752, .835) - .055 * np.exp(-((azd - 262) / 24) ** 2) + .06 * np.exp(-((((azd + 180) % 360) - 172) / 9) ** 2) + .05 * np.exp(-((azd - 188) / 8) ** 2)
wq = np.stack([az * .19, zz, 0 * zz], 1); wq = wq + .006 * np.stack([fbm(wq, 40, 2, 5), fbm(wq, 40, 2, 6), 0 * zz], 1); f1, _ = worley(wq, 30, 5); f3, _ = worley(wq, 62, 6); nh = 1 - smooth(.03, .17, zz - hem)
kill = (zz < hem) | ((f1 < .46 * nh) & (vnoise(P, 11, 33) > -.35)) | ((f3 < .36 * (1 - smooth(.02, .10, zz - hem)))) | ((f1 < .20) & (vnoise(P, 5, 36) > .75) & (zz < 1.45))
F = biggest(F[kill[F].sum(1) < 2], len(P)); P = push_out(edge_round(P, F), F, .0065)
bl_ = np.unique(boundary_loops(F)[1]); up_ = bl_[P[bl_, 2] > 1.42]; dn_, jn_ = cKDTree(P[up_]).query(P); lay = np.exp(-(dn_ / .030) ** 2) * (1 - smooth(.45, .80, fr) * smooth(1.93, 1.86, P[:, 2]))      # the front of the cowl keeps hanging free
Dl = np.zeros_like(P)
for i in np.nonzero(lay > .02)[0]:
    q, n, _, dist = BVHB.find_nearest(P[i].tolist(), .12)
    if q is not None and (P[i] - np.array(q)) @ np.array(n) > .0065: Dl[i] = (np.array(q) + np.array(n) * .0065 - P[i]) * lay[i]
P = push_out(P + laplace(Dl, F, 4, .5), F, .0055); TOPCUT = up_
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
    seam = .0032 * np.exp(-(np.angle(np.exp(1j * (az - (0 if c == 'l' else np.pi)))) / .050) ** 2)
    P = P + N * (.0020 * fbm(P, 22, 3, 62 + i) + .001 * fbm(P, 60, 2, 63 + i) + seam)[:, None]
    hem = ragged(az, 71 + 9 * i, .172 + .010 * i, .196, .4); f1, _ = worley(np.stack([az * .08, z, 0 * z + i], 1), 52, 8 + i)
    kill = (z < hem) | (z > 1.035) | ((f1 < .30) & (z < hem + .055) & (vnoise(P, 12, 80 + i) > .1)); F = biggest(F[kill[F].sum(1) < 2], len(P)); P = push_out(edge_round(P, F), F, .005)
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
md = ob.modifiers.new("d", "DECIMATE"); md.ratio = 12400 / (2 * len(hF)); md.use_collapse_triangulate = True
m2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); lV = np.zeros(len(m2.vertices) * 3); m2.vertices.foreach_get("co", lV); lV = lV.reshape(-1, 3)
lT = np.array([list(p.vertices) for p in m2.polygons]); lU = np.zeros(len(m2.loops) * 2); m2.uv_layers[0].data.foreach_get("uv", lU); lU = lU.reshape(-1, 3, 2)
dd, i = cKDTree(hV).query(lV, k=3); w = 1 / (dd + 1e-4); w /= w.sum(1, keepdims=True); lW = (hW[i] * w[..., None]).sum(1); print("cloth tris", len(lT), "from", 2 * len(hF))
# frayed threads: thin bent strips hanging from the torn edges
be = boundary_loops(lT)[1]; hN = vnormals(lV, lT); tV, tT, tU, tW = [], [], [], []; o = len(lV); uvof = {int(a): b for t, u in zip(lT, lU) for a, b in zip(t, u)}
tb_ = lV[be].mean(1)[:, 2] > 1.42
for a, b in np.concatenate([be[(rng.rand(len(be)) < .38) & ~tb_], be[tb_]]):
    r_ = rng.rand(); p = lV[a] * r_ + lV[b] * (1 - r_); ed = norm(lV[b] - lV[a]); up_t = lV[a, 2] > 1.42; L = rng.gamma(1.8, .0042) + .005 if up_t else rng.gamma(1.4, .0095) + .003
    dn = norm(np.array([0, 0, -1.]) * (.25 if up_t else 1) + rng.normal(0, .60 if up_t else .45, 3) + (.8 if up_t else .35) * hN[a]); wd = ed * (rng.uniform(.00030, .00065) if up_t else rng.uniform(.00018, .00045)); q1 = p + dn * L * .55; q2 = q1 + norm(dn + rng.normal(0, .35, 3) + [0, 0, -.4]) * L * .45
    tV += [p - wd - dn * .002, p + wd - dn * .002, q1 - wd * .8, q1 + wd * .8, q2]; tT += [[o, o + 1, o + 3], [o, o + 3, o + 2], [o + 2, o + 3, o + 4]]; tU += [[uvof[int(a)]] * 3] * 3; tW += [lW[a]] * 5; o += 5
# real thickness: an inner lining strip behind every free edge, joined to it by a rim
bE = boundary_loops(lT)[1]; bV = np.unique(bE); db_ = cKDTree(lV[bV]).query(lV)[0]; st_ = lT[(db_[lT] < .016).any(1)]; iu, inv = np.unique(st_, return_inverse=True); inv = inv.reshape(-1, 3); mp = {int(v): o + k for k, v in enumerate(iu)}
tV += list(lV[iu] - hN[iu] * (.0026 * smooth(.030, .004, db_[iu]) + .0004)[:, None]); tW += list(lW[iu]); o += len(iu); uf = {(int(t[k]), int(t[(k + 1) % 3])): (u[k], u[(k + 1) % 3]) for t, u in zip(lT, lU) for k in range(3)}
sel_ = (db_[lT] < .016).any(1)
for t, u in zip(lT[sel_], lU[sel_]): tT.append([mp[int(t[0])], mp[int(t[2])], mp[int(t[1])]]); tU.append([u[0], u[2], u[1]])
for a, b in bE: ua_, ub_ = uf[(int(a), int(b))]; a_, b_ = int(a), int(b); tT += [[a_, mp[int(a)], mp[int(b)]], [a_, mp[int(b)], b_]]; tU += [[ua_, ua_, ub_], [ua_, ub_, ub_]]
print("lining tris", int(sel_.sum()) + 2 * len(bE)); nthr = len(tT); lE = boundary_loops(lT)[1]; adj = {}
for a, b in lE: adj.setdefault(int(a), []).append(int(b)); adj.setdefault(int(b), []).append(int(a))
seen = set()
for v0 in adj:
    if v0 in seen: continue
    ring_ = [v0]; seen.add(v0)
    while True:
        nx = [k_ for k_ in adj[ring_[-1]] if k_ not in seen]
        if not nx: break
        ring_.append(nx[0]); seen.add(nx[0])
    Pp = lV[ring_]; ln = np.linalg.norm(np.roll(Pp, -1, 0) - Pp, axis=1).sum()
    if Pp[:, 2].min() < 1.40 or ln < .35: continue
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.roll(Pp, -1, 0) - Pp, axis=1))]; n_ = int(ln / .021); q_ = np.linspace(0, ln, n_, endpoint=False); C_ = np.stack([np.interp(q_, s_, np.r_[Pp[:, k_], Pp[:1, k_]]) for k_ in range(3)], 1)
    for _ in range(3): C_ = .5 * C_ + .25 * (np.roll(C_, 1, 0) + np.roll(C_, -1, 0))
    iv = np.array([ring_[k_] for k_ in cKDTree(Pp).query(C_)[1]]); tg = norm(np.roll(C_, -1, 0) - np.roll(C_, 1, 0)); nn = norm(hN[iv] - tg * (hN[iv] * tg).sum(1)[:, None]); bb = np.cross(tg, nn); rr = .0026 * (1 + .18 * np.sin(np.arange(n_) * 1.9) + .12 * rng.rand(n_))
    for k_ in range(5): an_ = 2 * np.pi * k_ / 5; tV += list(C_ + nn * (np.cos(an_) * rr * .40 + .0006)[:, None] + bb * (np.sin(an_) * rr * 2.6)[:, None]); tW += list(lW[iv])
    fl = np.linalg.det(np.stack([tg[0], nn[0], bb[0]])) > 0
    for i_ in range(n_):
        for k_ in range(5):
            a, b = i_, (i_ + 1) % n_; c_, d_ = k_, (k_ + 1) % 5; q4 = [o + c_ * n_ + a, o + c_ * n_ + b, o + d_ * n_ + b, o + d_ * n_ + a]; q4 = q4 if not fl else q4[::-1]; u4 = [np.array(uvof[int(iv[i_])]) + np.array([.0016 * (m_ % 2), .0016 * (m_ // 2)]) for m_ in (0, 1, 3, 2)]
            tT += [[q4[0], q4[1], q4[2]], [q4[0], q4[2], q4[3]]]; tU += [[u4[0], u4[1], u4[2]], [u4[0], u4[2], u4[3]]]
    o += 5 * n_
print("binding tris", len(tT) - nthr)
tU = np.array(tU, float) + np.array([[0, 0], [2e-4, 0], [0, 2e-4]]); print("thread tris", len(tT))
cV = np.concatenate([lV, np.array(tV)]); cT = np.concatenate([lT, np.array(tT)]); cU = np.concatenate([lU, tU]); cW = np.concatenate([lW, np.array(tW)])

# ---------------------------------------------------------------- nails: curved plates over the finger and toe tips
JT = {b: S["jt"][i] for b, i in bi.items()}; nV, nT, nU, nW = [], [], [], []; o = 0
def plate(base, tip, dor, width, over, b, uvc):
    global o
    ax_ = norm(tip - base); lt_ = np.cross(ax_, dor); lt_ = norm(lt_); dor = norm(np.cross(lt_, ax_)); L = np.linalg.norm(tip - base) + over; nu, nv_ = 5, 5; g0 = o
    for i in range(nv_):
        t_ = i / (nv_ - 1); w_ = width * (1 - .22 * t_ ** 2)
        for j in range(nu):
            u_ = j / (nu - 1) * 2 - 1; p0 = base + ax_ * L * t_ + lt_ * w_ * u_ + dor * .012
            q, n, _, dd_ = BVHB.ray_cast(p0.tolist(), (-dor).tolist(), .02); s_ = (p0 - np.array(q)) @ dor if q is not None else .012 + .003 * u_ ** 2
            nV.append(p0 - dor * s_ + dor * (.0017 - .0012 * u_ ** 2 - .0018 * (i == 0))); w0 = np.zeros(NB + 12); w0[bi[b]] = 1; nW.append(w0)
    # smooth the plate so it reads as one rigid nail
    G = np.array(nV[g0:]).reshape(nv_, nu, 3); fit = np.stack([np.ones(nv_), np.arange(nv_), np.arange(nv_) ** 2.0], 1); 
    for j in range(nu): c_, *_ = np.linalg.lstsq(fit[:4], G[:4, j], rcond=None); G[:, j] = fit @ c_
    G[-1] -= dor * .0012; nV[g0:] = list(G.reshape(-1, 3))
    for i in range(nv_ - 1):
        for j in range(nu - 1):
            a, b_ = g0 + i * nu + j, g0 + i * nu + j + 1; f4 = [a, b_, b_ + nu, a + nu]; uv4 = [uvc + np.array([(k_ - g0) % nu, (k_ - g0) // nu]) * .0022 for k_ in f4]
            nT.extend([[f4[0], f4[1], f4[2]], [f4[0], f4[2], f4[3]]]); nU.extend([[uv4[0], uv4[1], uv4[2]], [uv4[0], uv4[2], uv4[3]]])
    o += nu * nv_
def uv_near(p):
    i = int(cKDTree(Vs).query(p)[1]); r_ = np.nonzero((Ts == i).any(1))[0][0]; return U[r_][list(Ts[r_]).index(i)]
for c in "lr":
    v1 = norm(JT["middle_01_" + c] - JH["middle_01_" + c]); v3 = norm(JT["middle_03_" + c] - JH["middle_03_" + c]); dor = -norm((v3 - v1) - v1 * ((v3 - v1) @ v1)); th = JT["thumb_03_" + c] - JH["thumb_03_" + c]
    for f, w_ in (("thumb", .0096), ("index", .0083), ("middle", .0085), ("ring", .0080), ("pinky", .0068)):
        a, b_ = JH["%s_03_%s" % (f, c)], JT["%s_03_%s" % (f, c)]; ax_ = norm(b_ - a); dn = norm(dor - ax_ * (dor @ ax_))
        if f == "thumb": side_ = np.cross(ax_, dor); dn = norm(dn * .55 + norm(side_) * (.8 if side_[1] < 0 else -.8)); dn = norm(dn - ax_ * (dn @ ax_))
        plate(b_ - ax_ * .017, b_ - ax_ * .001, dn, w_ * 1.08, .0115, "%s_03_%s" % (f, c), uv_near(b_))
print("nail tris", len(nT)); Vs = np.concatenate([Vs, np.array(nV)]); Ts = np.concatenate([Ts, np.array(nT) + len(Ws)]); U = np.concatenate([U, np.array(nU)]); Ws = np.concatenate([Ws, np.array(nW)[:, :NB]])

# ---------------------------------------------------------------- merge + tunic bones
sk = ["tunic_fl", "tunic_fr", "tunic_sl", "tunic_sr", "tunic_bl", "tunic_br"]; sb = [b + "_01" for b in sk] + [b + "_02" for b in sk]
ring = lambda z, rx, ry: np.stack([rx * np.cos(SK6), .008 - ry * np.sin(SK6), 0 * SK6 + z], 1); r1, r2, r3 = ring(1.10, .155, .120), ring(.93, .185, .145), ring(.755, .205, .160)
Vf = np.concatenate([Vs, cV]); Tf = np.concatenate([Ts, cT + len(Vs)]); Uf = np.concatenate([U, cU]); mat = np.r_[np.zeros(len(Ts), int), np.ones(len(cT), int)]
Wf = limit_weights(np.concatenate([np.concatenate([Ws, np.zeros((len(Ws), 12))], 1), cW]), 4)
print("total tris", len(Tf), "verts", len(Vf), "z", Vf[:, 2].min().round(4), Vf[:, 2].max().round(4))
np.savez(cache("wit_low.npz"), V=Vf, T=Tf, U=Uf, mat=mat, W=Wf, bones=np.array(bones + sb), jh=np.concatenate([S["jh"], r1, r2]), jt=np.concatenate([S["jt"], r2, r3]))
np.savez(cache("wit_hi_cloth.npz"), V=hV, F=hF, U=hU)
