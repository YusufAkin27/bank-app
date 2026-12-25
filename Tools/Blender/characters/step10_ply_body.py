"""ARAS step 1: MPFB2 (CC0) male donor -> 1.80 m, arms lowered to a relaxed A-pose, UE bones and weights. -> cache ply_body.npz
All player meshes (body, arms, head) are cut from this one file, so they share one skeleton and one origin between the feet."""
from chlib import *
d = load_base(); V = d["ply"].astype(float); bn = d["bones"]; W = d["W"].astype(float); J = {n: p.astype(float) for n, p in zip(d["jnames"], d["jply"])}
g = d["gnames"]; body = d["G"] == g.index("body"); F = d["F"][body]; FT = d["FT"][body]; UV = d["VT"][FT].astype(float)
used = np.unique(F); lo, hi = V[used, 2].min(), V[used, 2].max(); H = 1.80; sc = H / (hi - lo); T = lambda p: (np.asarray(p) - [0, 0, lo]) * sc
V = T(V); J = {k: T(p) for k, p in J.items()}; print("scale", round(sc, 4), {k: J["joint-" + k].round(3).tolist() for k in ("pelvis", "spine-4", "spine-3", "spine-2", "spine-1", "neck", "head", "head-2", "l-shoulder", "l-elbow", "l-hand", "l-clavicle", "l-upper-leg", "l-knee", "l-ankle", "l-foot-1", "l-foot-2")})
chain = ["pelvis", "spine-4", "spine-3", "spine-2", "spine-1", "neck", "head"]; zs = [J["joint-" + c][2] for c in chain]; ys = [J["joint-" + c][1] for c in chain]; at = lambda z: np.array([0, np.interp(z, zs, ys), z])
zp, zn, zh = zs[0], J["joint-neck"][2], J["joint-head"][2]; sn = ["pelvis"] + ["spine_0%d" % i for i in range(1, 6)] + ["neck_01", "neck_02", "head"]
z_ = [zp] + list(zp + (zn - zp) * np.array([.12, .30, .48, .66, .84])) + [zn, (zn + zh) / 2, zh]; SP = {b: at(z) for b, z in zip(sn, z_)}
O, N, A = {}, {}, {}
for a, b in zip(sn[:-1], sn[1:]): O[a] = N[a] = (SP[a], SP[b])
O["head"] = N["head"] = (SP["head"], J["joint-head-2"])
for s in (1, -1):
    c = "l" if s > 0 else "r"; j = lambda n: J["joint-%s-%s" % (c, n)]; sh, el, wr = j("shoulder"), j("elbow"), j("hand"); shn = sh + [-.004 * s, 0, -.012]
    O["clavicle_" + c] = (j("clavicle"), sh); N["clavicle_" + c] = (j("clavicle"), shn)
    eln = shn + norm(np.array([.30 * s, .06, -1.])) * np.linalg.norm(el - sh); fd = norm(np.array([.16 * s, -.20, -1.])); wrn = eln + fd * np.linalg.norm(wr - el)
    O["upperarm_" + c] = (sh, el); N["upperarm_" + c] = (shn, eln); O["lowerarm_" + c] = (el, wr); N["lowerarm_" + c] = (eln, wrn)
    # hand: in line with the forearm, palm to the thigh
    mid = j("finger-3-1"); f0 = norm(mid - wr); l0 = j("finger-2-1") - j("finger-5-1"); l0 = norm(l0 - f0 * (l0 @ f0)); f1 = norm(np.array([.06 * s, -.16, -1.])); l1 = np.array([.22 * s, -1., 0]); l1 = norm(l1 - f1 * (l1 @ f1))
    B0 = np.stack([f0, l0, np.cross(f0, l0)], 1); B1 = np.stack([f1, l1, np.cross(f1, l1)], 1); R = B1 @ B0.T; M = np.eye(4); M[:3, :3] = R * 1.04; M[:3, 3] = wrn - M[:3, :3] @ wr; tf = lambda p: M[:3, :3] @ p + M[:3, 3]
    A["hand_" + c] = M; O["hand_" + c] = (wr, mid); N["hand_" + c] = (wrn, tf(mid))
    for f, i in dict(thumb=1, index=2, middle=3, ring=4, pinky=5).items():
        for k in (1, 2, 3): n = "%s_0%d_%s" % (f, k, c); a, b = j("finger-%d-%d" % (i, k)), j("finger-%d-%d" % (i, k + 1)); O[n] = (a, b); N[n] = (tf(a), tf(b)); A[n] = M
    # legs straight down, feet a little apart, flat
    hp, kn, an, fb, ft = j("upper-leg"), j("knee"), j("ankle"), j("foot-1"), j("foot-2")
    dk, da = np.array([-.030 * s, 0, 0]), np.array([-.062 * s, 0, 0])
    for b, o, n in (("thigh_", (hp, kn), (hp, kn + dk)), ("calf_", (kn, an), (kn + dk, an + da)), ("foot_", (an, fb), (an + da, fb + da)), ("ball_", (fb, ft), (fb + da, ft + da))): O[b + c] = o; N[b + c] = n
    # forearm roll: twist follows the hand gradually (no twist bones), half of it is given to the lower forearm
    A["upperarm_" + c], RU = affine(O["upperarm_" + c], N["upperarm_" + c], 1.0); ML, RL = affine(O["lowerarm_" + c], N["lowerarm_" + c], 1.0, RU); A["lowerarm_" + c] = ML
    q = R @ RL.T; tw = np.degrees(2 * np.arctan2(np.array([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) @ fd / 2, 1 + np.trace(q) - 1)); O["_tw_" + c] = (np.array([tw]), None); print("forearm twist", c, tw.round(1))
bones = sn + [b for b in O if b[-2:] in ("_l", "_r") and b[0] != "_"]; bi = {b: i for i, b in enumerate(bones)}
for b in bones:
    if b not in A: A[b], _ = affine(O[b], N[b], 1.0)
WN = np.zeros((len(V), len(bones))); ax = W[:, [bn.index(b) for b in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head")]].sum(1); cz = [(O[a][0][2] + O[a][1][2]) / 2 for a in sn[:-1]] + [zh + .02]; z = V[:, 2]
cz[7] = zh - .012; cz[8] = zh + .03
for i in range(9):
    w = np.ones(len(V))
    if i > 0: w = np.minimum(w, smooth(cz[i - 1], cz[i], z))
    if i < 8: w = np.minimum(w, 1 - smooth(cz[i], cz[i + 1], z))
    WN[:, i] = w * ax
for b in bn:
    if b in bi and b[-2:] in ("_l", "_r"): WN[:, bi[b]] = W[:, bn.index(b)]
WN /= np.maximum(WN.sum(1, keepdims=True), 1e-9); Hh = np.concatenate([V, np.ones((len(V), 1))], 1); V2 = np.zeros_like(V)
for b in bones:
    P = (Hh @ A[b].T)[:, :3]
    if b.startswith("lowerarm_"): a, e = N[b]; ax_ = norm(e - a); t = np.clip((P - a) @ ax_ / np.linalg.norm(e - a), 0, 1); tw = float(O["_tw_" + b[-1]][0][0]) * smooth(.15, 1, t); D = P - a; r = np.radians(tw)[:, None]; P = a + D * np.cos(r) + np.cross(ax_, D) * np.sin(r) + ax_ * (D @ ax_)[:, None] * (1 - np.cos(r))
    V2 += WN[:, [bi[b]]] * P
V2[:, 2] -= V2[used, 2].min()
Vc, Fc, us = compact(V2, F); print("body", len(Vc), "quads", len(Fc), "size", (Vc.max(0) - Vc.min(0)).round(3), "z", Vc[:, 2].min().round(4))
np.savez(cache("ply_body.npz"), V=Vc, F=Fc, UV=UV, W=WN[us], bones=np.array(bones), jh=np.array([N[b][0] for b in bones]), jt=np.array([N[b][1] for b in bones]), eye=J["joint-l-eye"])
