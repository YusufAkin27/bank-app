"""ARAS step 3: cut the simulated shells, add collar, bands, zip, boots, hands, bag; atlas UVs, weights, game meshes. -> ply_parts.npz
part arrays: V, T, U (0..1 in the atlas of its material), mat, W(<=4). Materials: 0 Jacket 1 Lower 2 Gear 3 Skin"""
import pickle
from scipy.spatial import cKDTree
from chlib import *
from step11_ply_cloth import grid_faces, tube, wrap_radius, ringsmooth, frames, V as BVx, F as BF, W as BW, V1, F1, W1, bones, bi, JH, JT, sub, LR, SPN
C = pickle.load(open(cache("ply_cloth.pkl"), "rb")); NB = len(bones); PARTS = []; rng = np.random.RandomState(3); BT = cKDTree(V1)
MATS = ["MI_Ply_Jacket", "MI_Ply_Lower", "MI_Ply_Gear", "MI_Ply_Skin"]
def weights(P, allow, it=10, F=None):
    dd, i = BT.query(P, k=8); w = 1 / (dd + .012) ** 2; w /= w.sum(1, keepdims=True); W = (W1[i] * w[..., None]).sum(1); m = np.array([b in allow for b in bones]); W[:, ~m] = 0; z = W.sum(1) < 1e-4
    if z.any(): W[z, bi[allow[0]]] = 1
    W /= W.sum(1, keepdims=True); return laplace(W, F, it, .5) if F is not None else W
def add(name, V, F, UVc, mat, W, ratio=1.0, rect=None):
    """quads or tris with per corner UV in metres; decimated with borders kept. rect = (x0,y0,x1,y1) slot in the atlas"""
    T, U = (tri_of_quads(F, UVc) if F.shape[1] == 4 else (F, UVc)); lo, hi = U.reshape(-1, 2).min(0), U.reshape(-1, 2).max(0); x0, y0, x1, y1 = rect; U = np.array([x0, y0]) + (U - lo) / (hi - lo) * np.array([x1 - x0, y1 - y0]); hiV, hiT, hiU = V, T, U
    if ratio < 1:
        me = bpy.data.meshes.new("c"); me.from_pydata(V.tolist(), [], T.tolist()); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", U.ravel()); ob = bpy.data.objects.new("c", me); bpy.context.collection.objects.link(ob); md = ob.modifiers.new("d", "DECIMATE"); md.ratio = ratio; md.use_collapse_triangulate = True
        m2 = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v = np.zeros(len(m2.vertices) * 3); m2.vertices.foreach_get("co", v); v = v.reshape(-1, 3); t = np.array([list(p.vertices) for p in m2.polygons]); u = np.zeros(len(m2.loops) * 2); m2.uv_layers[0].data.foreach_get("uv", u); u = u.reshape(-1, 3, 2)
        dd, i = cKDTree(V).query(v, k=3); w = 1 / (dd + 1e-5); w /= w.sum(1, keepdims=True); W = (W[i] * w[..., None]).sum(1); V, T, U = v, t, u; bpy.data.objects.remove(ob)
    PARTS.append(dict(name=name, V=V, T=T, U=U, mat=mat, W=limit_weights(W, 4), hV=hiV, hT=hiT, hU=hiU)); print("%-12s tris %6d of %6d" % (name, len(T), len(hiT)))
def grid_uv(P, nr, nc, F, wrap=True):
    """arc length UVs of a grid sheet"""
    G = P.reshape(nr, nc, 3); du = np.linalg.norm(np.roll(G, -1, 1) - G, axis=2).mean(0); dv = np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1); u = np.r_[0, np.cumsum(du)]; v = np.r_[0, np.cumsum(dv)]; r, c = F // nc, F % nc; w = (c.max(1) - c.min(1)) > nc / 2; c = np.where(w[:, None] & (c < nc / 2) & wrap, c + nc, c); return np.stack([u[np.minimum(c, nc)], v[r]], -1)
def creases(P, N, w, s, a, a0, lam, amp, seed):
    """compression folds: s = metres along the limb, a = angle, a0 = the side where they meet; they run diagonally and die out behind"""
    d = np.angle(np.exp(1j * (a - a0))); x = (s + .016 * np.abs(d) ** 1.3) / lam + .8 * fbm(np.stack([np.cos(a) * .10, np.sin(a) * .10, s], 1), 7, 2, seed); f = x - np.floor(x); f = np.sin(np.pi * f) ** 1.5 * 1.4 - .6; g = .35 + .65 * smooth(-.4, .5, vnoise(np.stack([np.cos(a) * .09, np.sin(a) * .09, s], 1), 16, seed + 1)); return P + N * (f * amp * w * g * (.45 + .55 * np.cos(d / 2) ** 2))[:, None]
def outw(P, F, ctr): N = vnormals(P, F); return F if ((N * (P - ctr)).sum(1) > 0).mean() > .5 else F[:, ::-1]
def strip(L_, R_, th=.0): """quad strip between two polylines"""; n = len(L_); V = np.concatenate([L_, R_]); i = np.arange(n - 1); return V, np.stack([i, i + 1, i + 1 + n, i + n], 1)
def lathe(P, F, name, mat, allow, rect, ratio=1.): add(name, P, F, np.zeros((len(F), 4, 2)), mat, weights(P, allow), ratio, rect)

# ------------------------------------------------------------------------------------------------ jacket torso
X = C["torso"]; nr, nc = X["nr"], X["nc"]; P = laplace(X["V"], grid_faces(nr, nc), 14, .5); a = np.tile(np.linspace(0, 2 * np.pi, nc, endpoint=False), nr); F = grid_faces(nr, nc); row = np.arange(len(P)) // nc; P = laplace(P, F, 160, .6, smooth(.125, .165, np.abs(P[:, 0])) * smooth(1.20, 1.29, P[:, 2]) * (row < nr - 6)); ctr = np.stack([0 * P[:, 0], P[:, 1] * 0 + .01, P[:, 2]], 1); F = outw(P, F, ctr); N = vnormals(P, F); z = P[:, 2]
band = smooth(1.012, 1.008, z); P += N * (.0035 * band - .0030 * np.exp(-((z - 1.0125) / .0035) ** 2))[:, None]; yoke = 1.372 - .02 * np.cos(a) ** 2; back = np.sin(a) > -.2; P -= N * (.0022 * np.exp(-((z - yoke) / .0035) ** 2))[:, None]
HULL = (P.copy(), F.copy()); top = P.reshape(nr, nc, 3)[-1]; half = np.interp(z, [.96, 1.05, 1.25, 1.45, 1.52], [.052, .050, .056, .066, .058]); fr = (P[:, 1] < .0) & (np.abs(P[:, 0] - .004) < half) & (row < nr - 0); keep = fr[F].sum(1) < 3; Fk = F[keep]
# straighten the two front edges
be = boundary_loops(Fk)[1]; bv = np.unique(be); ed = bv[(P[bv, 1] < 0) & (np.abs(P[bv, 0]) < .10) & (row[bv] < nr - 1) & (z[bv] > .967)]; P[ed, 0] = .004 + np.sign(P[ed, 0] - .004) * half[ed]
al = ["pelvis"] + SPN + LR("clavicle", "upperarm"); Wt = weights(P, al, 14, F); add("torso", P, Fk, grid_uv(P, nr, nc, Fk), 0, Wt, .30, (.005, .505, .995, .995))
for s in (1, -1):          # zip tape + teeth ridge + folded edge
    e = ed[np.sign(P[ed, 0] - .004) == s]; e = e[np.argsort(z[e])]; q = P[e]; q = np.stack([np.interp(np.linspace(.968, q[:, 2].max(), 60), q[:, 2], q[:, k]) for k in range(3)], 1)
    for _ in range(4): q[1:-1] = .5 * q[1:-1] + .25 * (q[:-2] + q[2:])
    inn = np.array([-s * 1., .10, 0]); f = np.array([0, -1., 0]); prof = [(0, .0000), (.0015, .0030), (.0045, .0030), (.0060, .0005), (.0100, .0002), (.0104, .0032), (.0150, .0034), (.0154, -.0010), (.0040, -.0060), (-.020, -.0070)]
    G = np.stack([q + inn * a_ + f * b_ for a_, b_ in prof], 1); n_ = G.shape[1]; Fz = grid_faces(60, n_, False); Pz = G.reshape(-1, 3); Fz = Fz if (np.cross(G[1, 3] - G[0, 3], G[0, 4] - G[0, 3]) @ f > 0) == (np.cross(Pz[Fz[3, 1]] - Pz[Fz[3, 0]], Pz[Fz[3, 2]] - Pz[Fz[3, 0]]) @ f > 0) else Fz[:, ::-1]
    nz = np.cross(Pz[Fz[4, 1]] - Pz[Fz[4, 0]], Pz[Fz[4, 2]] - Pz[Fz[4, 0]]); Fz = Fz if nz @ f > 0 else Fz[:, ::-1]; r_, c_ = Fz // n_, Fz % n_; add("zip" + "lr"[s < 0], Pz, Fz, np.stack([c_ * .004, r_ * .009], -1), 0, weights(Pz, al), 1, (.66 + (.02 if s < 0 else 0), .005, .678 + (.02 if s < 0 else 0), .49))
# hem return
hr = P.reshape(nr, nc, 3)[0]; ok = ~fr.reshape(nr, nc)[0]; i0 = np.nonzero(~ok)[0]; order = (np.arange(nc) + (i0.max() + 1 if len(i0) else 0)) % nc; order = order[ok[order]]; h0 = hr[order]; cn = np.array([0, .015, 0]); inw = -norm((h0 - cn) * [1, 1, 0]); V_, F_ = strip(h0, h0 + inw * .010 + [0, 0, .030]); Fq = F_ if np.cross(V_[F_[0, 1]] - V_[F_[0, 0]], V_[F_[0, 2]] - V_[F_[0, 0]]) @ inw[0] > 0 else F_[:, ::-1]; n = len(h0); add("hem", V_, Fq, np.stack([(Fq % n) * .008, Fq // n * .03], -1), 0, weights(V_, al), 1, (.70, .005, .72, .49))
# collar: stands up from the neckline, folds over, long points in front
th = np.radians(np.linspace(-90 + 24, 270 - 24, 61)); zc = 1.492; nk = np.array([0, .002, 0]); Pf = [(0, 0), (.001, .014), (.002, .025), (.008, .030), (.018, .025), (.031, .006), (.043, -.017), (.043, -.021), (.031, -.008)]
u_ = np.abs(np.linspace(-1, 1, 61)); ra = np.unwrap(np.arctan2(top[:, 1] - nk[1], top[:, 0])); o_ = np.argsort(ra % (2 * np.pi)); base = np.stack([np.interp(th, (ra % (2 * np.pi))[o_], top[o_, k], period=2 * np.pi) for k in range(3)], 1) - [0, 0, .004]
base = np.array(base); out = norm((base - nk) * [1, 1, 0]); pt = smooth(.55, 1.0, u_); G = np.stack([base + out * (a_ * (1 + .12 * pt))[:, None] + np.array([0, 0, 1.]) * (b_ * (1 + .1 * pt) - (.020 * pt if a_ > .025 else .006 * pt))[:, None] + np.array([0, -1., 0]) * ((.012 * pt) if a_ > .025 else 0 * pt)[:, None] for a_, b_ in Pf], 1)
Pc = G.reshape(-1, 3); Fc = grid_faces(61, len(Pf), False); mid = Fc[30 * (len(Pf) - 1) + 5]; Fc = Fc if np.cross(Pc[mid[1]] - Pc[mid[0]], Pc[mid[2]] - Pc[mid[0]]) @ out[30] > 0 else Fc[:, ::-1]; Vc_, Fc_, Uc_, _, _ = catmull_clark(Pc, Fc, np.stack([Fc // len(Pf) * .009, Fc % len(Pf) * .014], -1).astype(float)); add("collar", Vc_, Fc_, Uc_, 0, weights(Vc_, SPN[3:] + ["neck_01"] + LR("clavicle")), .75, (.73, .005, .995, .24))
# ------------------------------------------------------------------------------------------------ sleeves
for i, c in enumerate("lr"):
    X = C["sleeve_" + c]; nr, nc = X["nr"], X["nc"]; P = X["V"].copy(); ctr = np.repeat(X["C"], nc, 0); F = outw(P, grid_faces(nr, nc), ctr); N = vnormals(P, F); u = np.repeat(X["s"] / X["s"][-1], nc); cb = smooth(.905, .912, u); P = laplace(P, F, 26, .5); P = laplace(P, F, 80, .6, np.maximum(1 - smooth(.14, .27, u), .8 * smooth(.86, .93, u))); N = vnormals(P, F); an_ = np.tile(np.linspace(0, 2 * np.pi, nc, endpoint=False), nr); sm = u * X["s"][-1]; q_ = P - ctr; fr_ = np.array([0, -1., 0]); up_ = np.array([(q_[an_ == t] @ fr_).mean() for t in np.unique(an_)]); a0 = np.unique(an_)[up_.argmax()]
    P = creases(P, N, np.exp(-((u - .50) / .10) ** 2), sm, an_, a0, .050, .0066, 311 + i); P = creases(P, N, np.exp(-((u - .83) / .055) ** 2), sm, an_, a0 + 1.5, .040, .0042, 321 + i); P = creases(P, N, np.exp(-((u - .28) / .07) ** 2), sm, an_, a0 + .6, .070, .0034, 331 + i); N = vnormals(P, F); P += N * (.0030 * cb - .0030 * np.exp(-((u - .905) / .005) ** 2))[:, None]
    ring = P.reshape(nr, nc, 3)[-1]; cc = ring.mean(0); ax_ = norm(X["C"][-1] - X["C"][-4]); R1, R2 = cc + (ring - cc) * .90, cc + (ring - cc) * .84 - ax_ * .035; P = np.concatenate([P, R1 + ax_ * .001, R2]); F = np.concatenate([F, *( [q] for q in ())]) if False else outw(P[:nr * nc], grid_faces(nr, nc), ctr); add_r = grid_faces(3, nc) + (nr - 1) * nc; flip = (F[0] != grid_faces(nr, nc)[0]).any(); add_r = add_r[:, ::-1] if flip else add_r; F = np.concatenate([F, add_r])
    al = LR("clavicle", "upperarm", "lowerarm")[i::2] + ["spine_05", "spine_04"]; W_ = weights(P, al, 12, F); add("sleeve_" + c, P, F, grid_uv(P, nr + 2, nc, F), 0, W_, .42, (.005 + .325 * i, .005, .320 + .325 * i, .495))
# ------------------------------------------------------------------------------------------------ jeans
for i, c in enumerate("lr"):
    X = C["jeans_" + c]; nr, nc = X["nr"], X["nc"]; P = X["V"].copy(); a = np.tile(np.linspace(0, 2 * np.pi, nc, endpoint=False), nr); z = P[:, 2]; ctr = np.repeat(P.reshape(nr, nc, 3).mean(1), nc, 0); F = outw(P, grid_faces(nr, nc), ctr); N = vnormals(P, F); out_a = 0 if c == "l" else np.pi
    kz = JH["calf_" + c][2]; P = creases(P, N, np.exp(-((z - .185) / .055) ** 2), z, a, -np.pi / 2, .036, .0085, 341 + i); P = creases(P, N, np.exp(-((z - kz + .02) / .075) ** 2), z, a, np.pi / 2, .040, .0062, 351 + i); P = creases(P, N, np.exp(-((z - .885) / .040) ** 2), z, a, -np.pi / 2 + (.5 if c == "l" else -.5), .034, .0042, 361 + i); N = vnormals(P, F)
    P += N * (.0024 * np.exp(-(np.angle(np.exp(1j * (a - out_a))) / .06) ** 2) * (z < 1.0) + .0025 * smooth(1.006, 1.010, z) + .0018 * smooth(.103, .100, z))[:, None]
    ring = P.reshape(nr, nc, 3)[-1]; cc = ring.mean(0); P = np.concatenate([P, cc + (ring - cc) * .93 + [0, 0, .002], cc + (ring - cc) * .88 + [0, 0, .035]]); ar = grid_faces(3, nc) + (nr - 1) * nc; F = np.concatenate([F, ar if (F[0] == grid_faces(nr, nc)[0]).all() else ar[:, ::-1]])
    add("jeans_" + c, P, F, grid_uv(P, nr + 2, nc, F), 1, weights(P, ["pelvis", "thigh_" + c, "calf_" + c, "spine_01"], 14, F), .40, (.005 + .30 * i, .005, .300 + .30 * i, .995))
# ------------------------------------------------------------------------------------------------ boots: smoothed foot shell + welted lug sole + tongue + laces
for i, (sd, c) in enumerate(((1, "l"), (-1, "r"))):
    an, bl, tp = JH["foot_" + c], JH["ball_" + c], JT["ball_" + c]; ax_ = norm((bl - an) * [1, 1, 0]); sx = np.array([-ax_[1], ax_[0], 0]); NC = 48; L0, L1 = -.078, np.linalg.norm((tp - an)[:2]) + .040
    def outline(s): w = np.interp(s, [L0, L0 + .012, -.02, .06, .13, .19, L1 - .03, L1 - .008, L1], [.008, .034, .041, .044, .054, .054, .044, .027, .006]); off = np.interp(s, [L0, .05, .15, L1], [.0, -.002 * sd, .004 * sd, -.002 * sd]); return w, off
    t = np.linspace(0, 2 * np.pi, NC, endpoint=False); s_ = L0 + (L1 - L0) * (.5 - .5 * np.cos(t)); w_, o_ = outline(s_); sg = np.where(np.sin(t) >= 0, 1, -1.); foot2 = lambda k, up: an * [1, 1, 0] + ax_ * ((s_ - .05) * k + .05)[:, None] + sx * (o_ + sg * w_ * k)[:, None] + np.array([0, 0, 1.]) * np.asarray(up).reshape(-1, 1)
    hl = np.where(s_ < .035, 1., 0); lug = .003 * (np.sin(s_ * 2 * np.pi / .016) > .1); toe = .010 * smooth(L1 - .07, L1, s_)
    R = [foot2(.60, .010 + 0 * s_), foot2(.94, .002 + toe * .8), foot2(1.05, .001 + toe), foot2(1.075, .006 + toe), foot2(1.07, .031 - .005 * (1 - hl) + toe * .7), foot2(1.05, .036 - .005 * (1 - hl) + toe * .6), foot2(.985, .036 - .005 * (1 - hl) + toe * .5)]
    R[2] = R[2] - np.array([0, 0, 1.]) * 0; R = [r + (sx * (sg * -lug)[:, None] if 2 <= k <= 3 else 0) for k, r in enumerate(R)]
    top = lambda s: np.interp(s, [L0, .0, .045, .085, .13, .17, L1 - .02, L1], [.150, .150, .138, .116, .098, .088, .078, .066])
    for h, k in ((.25, 1.0), (.55, .99), (.78, .93), (.91, .76), (.98, .45), (1.0, .10)): b0 = .037; tz = b0 + (np.minimum(top(s_), .112) - b0) * h; R.append(foot2(k, tz))
    Pb = np.concatenate(R); Fb = grid_faces(len(R), NC); Pb0 = Pb.copy(); Fb = outw(Pb, Fb, an * [1, 1, 0] + ax_ * .06 + [0, 0, .045]); W_ = np.zeros((len(Pb), NB)); q = smooth(-.012, .012, (Pb - bl) @ ax_); W_[:, bi["ball_" + c]] = q; W_[:, bi["foot_" + c]] = 1 - q; Vb, Fbb, Ub, (Wb,), _ = catmull_clark(Pb, Fb, grid_uv(Pb, len(R), NC, Fb), (W_,)); Vb += vnormals(Vb, Fbb) * (.0016 * fbm(Vb, 40, 3, 44) * smooth(.034, .05, Vb[:, 2]))[:, None]; Vb[:, 2] = np.maximum(Vb[:, 2], 0)
    add("boot_" + c, Vb, Fbb, Ub, 1, Wb, .60, (.61, .505 * i + .005, .995, .505 * i + .30))
    # shaft up into the trouser leg
    zs = np.linspace(.062, .188, 12); Cn = np.stack([an[0] + 0 * zs, an[1] + np.interp(zs, [.06, .1, .188], [.000, .004, .010]), zs], 1); rx = np.interp(zs, [.06, .1, .165, .188], [.044, .045, .049, .052]); ry = np.interp(zs, [.06, .1, .165, .188], [.070, .060, .058, .062]); Xf, Yf = np.tile(sx, (12, 1)), np.tile(ax_, (12, 1)); Ps = tube(Cn, Xf, Yf, rx, ry, 40).reshape(-1, 3); Fs = outw(Ps, grid_faces(12, 40), np.repeat(Cn, 40, 0)); Ps += vnormals(Ps, Fs) * (.0025 * fbm(Ps * [1, 1, 3], 25, 2, 46))[:, None]
    W_ = np.zeros((len(Ps), NB)); q = smooth(.075, .13, Ps[:, 2]); W_[:, bi["calf_" + c]] = q; W_[:, bi["foot_" + c]] = 1 - q; add("shaft_" + c, Ps, Fs, grid_uv(Ps, 12, 40, Fs), 1, W_, 1, (.61, .505 * i + .31, .995, .505 * i + .42))
    # laces: crossing cords over the instep
    lb = bvh(np.concatenate([Vb, Ps]), np.concatenate([Fbb, Fs + len(Vb)])); cords = []
    tng = []
    st = [np.array([0, 0, 0.]) + an * [1, 1, 0] + ax_ * s for s in np.linspace(.140, .072, 6)]
    def on(p, dr): q, n, *_ = lb.ray_cast((p + dr * .2).tolist(), (-dr).tolist(), .3); return (np.array(q) + np.array(n) * .0022) if q is not None else None
    for k in range(5):
        for s2 in (1, -1):
            pl = []
            for t_ in np.linspace(0, 1, 7): p0 = st[k] + (st[k + 1] - st[k]) * t_ + sx * s2 * (.021 - .042 * t_); g = on(p0 + [0, 0, .05], norm(np.array([0, 0, 1.]) + ax_ * .55)); pl.append(g if g is not None else pl[-1])
            cords.append(np.array(pl) + np.array([0, 0, .0010 * (s2 > 0)]))
    LV, LF = [], []
    for q in cords: tt, xx, yy = frames(q); g = tube(q, xx, yy, .0021, .0021, 5).reshape(-1, 3); f_ = outw(g, grid_faces(len(q), 5), np.repeat(q, 5, 0)); LF.append(f_ + sum(map(len, LV))); LV.append(g)
    LV, LF = np.concatenate(LV), np.concatenate(LF); W_ = np.zeros((len(LV), NB)); W_[:, bi["foot_" + c]] = 1; add("laces_" + c, LV, LF, np.stack([LF % 5 * .003, LF // 5 % 7 * .008], -1).astype(float), 1, W_, 1, (.61, .505 * i + .43, .72, .505 * i + .49))
# ------------------------------------------------------------------------------------------------ sweater, bag, strap
X = C["sweater"]; nr, nc = X["nr"], X["nc"]; P = X["V"].copy(); a = np.tile(np.linspace(0, 2 * np.pi, nc, endpoint=False), nr); z = P[:, 2]; ctr = np.stack([0 * z, 0 * z + .01, z], 1); F = outw(P, grid_faces(nr, nc), ctr); P += vnormals(P, F) * (.0022 * np.cos(a * nc / 2) * 0 + .003 * fbm(P, 11, 2, 77) + .0045 * smooth(1.53, 1.545, z))[:, None]
fc = P[F].mean(1); P -= vnormals(P, F) * (.009 * smooth(1.05, .97, P[:, 2]))[:, None]; vis = (fc[:, 2] > 1.44) | ((fc[:, 1] < 0) & (np.abs(fc[:, 0]) < .115) & (fc[:, 2] > .952)); add("sweater", P, F[vis], grid_uv(P, nr, nc, F)[vis], 2, weights(P, ["pelvis"] + SPN + ["neck_01", "neck_02"], 8, F), .75, (.005, .505, .60, .995))
jk = bvh(*HULL)
# strap: right shoulder (-X) to left hip (+X), laid on the jacket front and back
def lay(p, dr):
    q, n, *_ = jk.ray_cast((p + dr * .4).tolist(), (-dr).tolist(), .8); return np.array(q) + np.array(n) * .0045 if q is not None else None
ha, hb = np.array([-.090, 0, 1.475]), np.array([.200, 0, 1.03]); pts = []
for sgn in (-1, 1):
    seg = []
    for t_ in np.linspace(.03, 1, 26): p0 = ha + (hb - ha) * t_ + [.018 * np.sin(np.pi * t_), .01, 0]; g = lay(p0, np.array([.25 * smooth(.6, 1, t_), sgn, .25 * smooth(.3, 0, t_)])); seg.append(g if g is not None else p0 + [0, sgn * .13, 0])
    pts.append(np.array(seg))
top_ = np.array([(pts[0][0] + pts[1][0]) / 2 + [0, 0, .030]]); L_ = np.concatenate([pts[0][::-1], top_, pts[1]])
for _ in range(5): L_[1:-1] = .5 * L_[1:-1] + .25 * (L_[:-2] + L_[2:])
s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L_, axis=0), axis=1))]; q_ = np.linspace(0, s_[-1], 70); L_ = np.stack([np.interp(q_, s_, L_[:, k]) for k in range(3)], 1); tg = norm(np.gradient(L_, axis=0)); nn = np.array([jk.find_nearest(p.tolist())[1][:] for p in L_]); nn = laplace(nn, np.stack([np.arange(69), np.arange(1, 70), np.arange(1, 70)], 1), 6, .5); nn = norm(nn - tg * (nn * tg).sum(1)[:, None]); bb = np.cross(tg, nn); hw = .019
G = np.stack([L_ + bb * u_ * hw + nn * h_ for u_, h_ in ((-1, -.001), (-1, .0022), (-.86, .0030), (.86, .0030), (1, .0022), (1, -.001))], 1); Ps = G.reshape(-1, 3); Fs = grid_faces(70, 6, False); fN = np.cross(Ps[Fs[2, 1]] - Ps[Fs[2, 0]], Ps[Fs[2, 2]] - Ps[Fs[2, 0]]); Fs = Fs if fN @ nn[0] > 0 else Fs[:, ::-1]; al = ["pelvis"] + SPN + LR("clavicle"); add("strap", Ps, Fs, np.stack([Fs % 6 * .0076, Fs // 6 * .014], -1).astype(float), 2, weights(Ps, al, 6, Fs), 1, (.935, .005, .995, .995))
def rbox(c, X_, Y_, Z_, sx_, sy_, sz_, r=.016, bulge=.0):
    """rounded, slightly sagging box"""
    n = 9; g = np.linspace(-1, 1, n); V, F, U, o = [], [], [], 0
    for ax in range(3):
        for sg in (1, -1):
            u, v = np.meshgrid(g, g, indexing="ij"); p = np.zeros((n, n, 3)); p[..., ax] = sg; p[..., (ax + 1) % 3] = u; p[..., (ax + 2) % 3] = v; f = grid_faces(n, n, False); f = f if sg > 0 else f[:, ::-1]; V.append(p.reshape(-1, 3)); F.append(f + o); i_ = 2 * ax + (sg < 0); U.append(np.stack([(f // n) / (n - 1) * .9 + i_ % 3, (f % n) / (n - 1) * .9 + i_ // 3], -1)); o += n * n
    V, F, U = np.concatenate(V), np.concatenate(F), np.concatenate(U); S = np.array([sx_, sy_, sz_]); Q = V * S; inner = np.clip(Q, -(S - r), S - r); Q = inner + norm(Q - inner + 1e-9) * r * (np.abs(Q - inner).max(1) > 1e-6)[:, None]; k = np.prod(1 - np.minimum(np.abs(V), 1) ** 2 + (np.abs(V) > .999), axis=1); Q += norm(V * (np.abs(V) > .999)) * (bulge * np.minimum(k, 1))[:, None]; return c + Q @ np.stack([X_, Y_, Z_]), F, U
hip = np.array([.178, .098, .955]); Yb = norm(np.array([.62, .78, -.04])); Zb = np.array([0, 0, 1.]); Xb = norm(np.cross(Yb, Zb)); Zb = np.cross(Xb, Yb); rigid = np.zeros(NB); rigid[bi["pelvis"]] = 1
def gear(nm, *k, rect=None, **kw): V, F, U = rbox(*k, **kw); V += vnormals(V, F) * (.0016 * fbm(V, 28, 2, 91))[:, None]; add(nm, V, F, U, 2, np.tile(rigid, (len(V), 1)), 1, rect)
gear("bag", hip + Yb * .030, Xb, Yb, Zb, .110, .034, .080, r=.018, bulge=.008, rect=(.005, .25, .45, .50)); gear("flap", hip + Yb * .068 + Zb * .022, Xb, Yb, Zb, .113, .0045, .064, r=.004, bulge=.003, rect=(.46, .25, .93, .50)); gear("pocket", hip + Yb * .067 - Zb * .040, Xb, Yb, Zb, .080, .010, .034, r=.008, bulge=.003, rect=(.005, .005, .35, .24))
for k, x_ in enumerate((-.045, .045)): gear("tab%d" % k, hip + Yb * .076 + Zb * -.006 + Xb * x_, Xb, Yb, Zb, .011, .0028, .052, r=.002, rect=(.36 + .1 * k, .005, .45 + .1 * k, .24)); gear("buckle%d" % k, hip + Yb * .080 - Zb * .036 + Xb * x_, Xb, Yb, Zb, .015, .0025, .010, r=.002, rect=(.56 + .1 * k, .005, .65 + .1 * k, .10))
# ------------------------------------------------------------------------------------------------ hands
from uvpack import pack
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def repack(U):
    """split the donor layout into its islands and pack them again with one texel density"""
    k = np.round(U.reshape(-1, 2) * 1e5).astype(np.int64); _, inv = np.unique(k, axis=0, return_inverse=True); f = inv.reshape(-1, 4); a, b = f.ravel(), np.roll(f, -1, 1).ravel(); lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (inv.max() + 1,) * 2), directed=False)[1][f[:, 0]]; print("hand islands", np.bincount(lab)); return pack(U, lab, lab.max() + 1)
B = np.load(cache("ply_body.npz")); hm = np.array([b[:-2] == "hand" or ("_0" in b and b[-2:] in ("_l", "_r")) for b in bones]); d1 = catmull_clark(BVx, BF, B["UV"], (BW,)); V_, F_, U_, W_ = d1[0], d1[1], d1[2], d1[3][0]
for i, (sd, c) in enumerate(((1, "l"), (-1, "r"))):
    wr, el = JH["hand_" + c], JH["lowerarm_" + c]; ax_ = norm(wr - el); fc = V_[F_].mean(1); sel = ((fc - wr) @ ax_ > -.055) & (np.linalg.norm(fc - wr, axis=1) < .26) & (fc[:, 0] * sd > .18); j = [JH["%s_01_%s" % (f, c)] for f in ("index", "middle", "ring", "pinky")]; P = V_.copy(); lat = norm(j[0] - j[3]); mid = norm(j[1] - wr); dor = np.cross(mid, lat); dor *= np.sign(dor[0]) * sd; N = vnormals(P, F_); h = np.zeros(len(P)); up = smooth(.1, .6, N @ dor)
    for f in ("index", "middle", "ring", "pinky"):
        for k, A_, r_ in ((1, .0026, .0095), (2, .0013, .0070), (3, .0008, .0055)): h += A_ * np.exp(-(np.linalg.norm(P - (JH["%s_0%d_%s" % (f, k, c)] + dor * .010), axis=1) / r_) ** 2) * up
        a_, b_ = wr + mid * .015, JH[f + "_01_" + c]; t_ = np.clip((P - a_) @ (b_ - a_) / ((b_ - a_) @ (b_ - a_)), 0, 1); d_ = np.linalg.norm(np.cross(P - a_, norm(b_ - a_)), axis=1); h += .0014 * np.exp(-(np.abs((P - a_) @ np.cross(norm(b_ - a_), dor)) / .0032) ** 2) * up * smooth(0, .2, t_) * (1 - smooth(.85, 1, t_)) * (np.abs(d_) < .03)
    P = P + N * h[:, None]; q = compact(P, F_[sel]); rc = (.005 + .5 * i, .005, .495 + .5 * i, .995); Wh = limit_weights(W_[q[2]], 4); Uk = repack(U_[sel])
    add("hand_" + c, q[0], q[1], Uk, 3, Wh, 1, rc); add("handlo_" + c, q[0], q[1], Uk, 3, Wh, .26, rc)
np.savez(cache("ply_parts.npz"), parts=np.array(PARTS, dtype=object), bones=np.array(bones), jh=B["jh"], jt=B["jt"], mats=np.array(MATS)); print("total", sum(len(p["T"]) for p in PARTS))
