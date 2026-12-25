"""TANIK rig, V05. Skeleton = the 69 stable bones + 19 driven helper bones (twist, half-angle, scapula, breath). See README in the module text below.

Helpers are ordinary children in the exported skeleton and carry baked keys; nothing in Unreal has to drive them. They exist because plain linear blending
collapses elbows, knees and shoulders and wrings the forearm like a candy wrapper:
  upperarm_twist_01 (no roll) / _02 (half roll), lowerarm_twist_01 (half of the hand's roll) / _02 (almost all of it)
  shoulder, elbow, hip, knee: sit on the joint and take half of the angle, so the bend is spread over two blends
  scapula: slides over the ribs with the arm;  breath: pushes the front of the rib cage, spine stays still
bind() is repeatable: base weights come with the mesh (wit_low.npz) or are transferred from data/wit_weight_source.npz, helper weights are derived."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "characters")]
import rig as R0
from rig import Rig, Pose
from chlib import *
from scipy.spatial.transform import Rotation as Rn
HERE = os.path.dirname(os.path.abspath(__file__))          # chlib exports its own HERE
FPS = 30; X, Y, Z = np.eye(3); FING = ("thumb", "index", "middle", "ring", "pinky"); SPINE = ["spine_0%d" % i for i in range(1, 6)]; TUN = ["fl", "fr", "sl", "sr", "bl", "br"]
HELP = ["breath"] + [h + s for s in ("_l", "_r") for h in ("scapula", "shoulder", "upperarm_twist_01", "upperarm_twist_02", "elbow", "lowerarm_twist_01", "lowerarm_twist_02", "hip", "knee")]
HPAR = {"scapula": "clavicle", "shoulder": "clavicle", "upperarm_twist_01": "upperarm", "upperarm_twist_02": "upperarm", "elbow": "upperarm", "lowerarm_twist_01": "lowerarm", "lowerarm_twist_02": "lowerarm", "hip": "pelvis", "knee": "thigh"}
for _h in HELP: R0.EXTRA_PARENT[_h] = "spine_04" if _h == "breath" else "pelvis" if _h[:-2] == "hip" else HPAR[_h[:-2]] + _h[-2:]

def skeleton():
    """head/tail of all bones, metres"""
    S = {b: (np.array(h), np.array(t)) for b, (h, t) in json.load(open(HERE + "/data/witness_skeleton.json")).items()}
    J = {"root": (np.zeros(3), np.array([0, 0, .12]))}; J.update(S); h, t = S["head"]; J["jaw"] = (h + [0, -.060, 0], t + [0, -.120, -.075])
    J["breath"] = (np.array([0, -.03, 1.72]), np.array([0, -.13, 1.72]))
    for c, s in (("_l", 1), ("_r", -1)):
        U, L, H, T, K = (S[b + c][0] for b in ("upperarm", "lowerarm", "hand", "thigh", "calf")); e = lambda a, b, f, l=.06: (a + (b - a) * f, a + (b - a) * f + norm(b - a) * l)
        J["scapula" + c] = (np.array([.105 * s, .045, U[2] - .055]), np.array([.105 * s, .075, U[2] - .155])); J["shoulder" + c] = e(U, L, 0); J["upperarm_twist_01" + c] = e(U, L, 0); J["upperarm_twist_02" + c] = e(U, L, .5)
        J["elbow" + c] = e(L, H, 0); J["lowerarm_twist_01" + c] = e(L, H, .5); J["lowerarm_twist_02" + c] = e(L, H, .93); J["hip" + c] = e(T, K, 0); J["knee" + c] = e(K, S["foot" + c][0], 0)
    return J

def make_rig():
    J = skeleton(); return Rig(list(J), [v[0] for v in J.values()], [v[1] for v in J.values()])

# ------------------------------------------------------------------------------------------- helper drivers
def twist_of(M, a):
    """angle of the rotation M about its own axis a (swing-twist), radians"""
    w = np.trace(M) + 1; v = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]); return 2 * np.arctan2(v @ a, w) if w > 1e-6 else 0.
def rv(a): return Rn.from_rotvec(a).as_matrix()
def half(A, B, k=.5): return A @ Rn.from_rotvec(Rn.from_matrix(A.T @ B).as_rotvec() * k).as_matrix()

def drive(P, breath=0.):
    """fill the helper bones from the main ones. Call last."""
    g = P.g
    def put(b, M, x=None): P.R[b] = M; p = g.p[b]; P.X[b] = P.X[p] + P.R[p] @ (g.h[b] - g.h[p]) if x is None else x
    S4 = P.R["spine_04"]; put("breath", S4 @ axis_rot(X, -2.2 * breath)); P.X["breath"] = P.X["breath"] + S4 @ np.array([0, -.011, .007]) * breath
    for c, s in (("_l", 1), ("_r", -1)):
        a = norm(g.h["lowerarm" + c] - g.h["upperarm" + c]); f = norm(g.h["hand" + c] - g.h["lowerarm" + c]); C, U, L, H = (P.R[b + c] for b in ("clavicle", "upperarm", "lowerarm", "hand"))
        th = twist_of(C.T @ U, a); U0 = U @ rv(-a * th); put("shoulder" + c, half(C, U0), P.X["upperarm" + c]); put("upperarm_twist_01" + c, U0, P.X["upperarm" + c]); put("upperarm_twist_02" + c, U @ rv(-a * th * .5))
        put("elbow" + c, half(U, L), P.X["lowerarm" + c]); M = L.T @ H; ph = twist_of(M, f); put("lowerarm_twist_01" + c, L @ rv(f * ph * .5)); put("lowerarm_twist_02" + c, L @ rv(f * ph * .93))
        put("hip" + c, half(P.R["pelvis"], P.R["thigh" + c]), P.X["thigh" + c]); put("knee" + c, half(P.R["thigh" + c], P.R["calf" + c]), P.X["calf" + c])
        # scapula: glides out and turns up with the arm, on top of the clavicle
        S5 = P.R["spine_05"]; d = norm(S5.T @ (P.X["lowerarm" + c] - P.X["upperarm" + c])) - a; fwd = np.clip(-d[1], -1, 1.2); up = np.clip(d[2], 0, 1.9)
        put("scapula" + c, half(S5, C, .6) @ axis_rot(Y, -s * 17 * up) @ axis_rot(Z, s * 10 * fwd)); P.X["scapula" + c] = P.X["scapula" + c] + S5 @ np.array([s * .012 * up + s * .010 * max(fwd, 0), -.010 * max(-fwd, 0), .010 * up])
    return P

# ------------------------------------------------------------------------------------------- binding
SRC = HERE + "/data/wit_weight_source.npz"
def transfer(V, T, mat):
    """base weights for a mesh that comes without any: closest point on the stored source surface of the same material"""
    S = np.load(SRC); bones = [str(b) for b in S["bones"]]; W = np.zeros((len(V), len(bones)))
    for m in (0, 1):
        ix = np.unique(T[mat == m])
        if not len(ix): continue
        k = S["mat"] == m; Ts = S["T"][k]; q, n, f, d = bvh_nearest(bvh(S["V"].astype(float), Ts), V[ix]); f = f.astype(int); A = S["V"][Ts[f]]; e1, e2, p = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0], q - A[:, 0]
        d11, d12, d22, p1, p2 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1), (p * e1).sum(1), (p * e2).sum(1); D = np.maximum(d11 * d22 - d12 * d12, 1e-14); u = np.clip((d22 * p1 - d12 * p2) / D, 0, 1); v = np.clip((d11 * p2 - d12 * p1) / D, 0, 1); b = np.stack([np.clip(1 - u - v, 0, 1), u, v], 1)
        SW = S["W"].astype(float); W[ix] = laplace((SW[Ts[f]] * b[..., None]).sum(1), np.searchsorted(ix, T[mat == m]), 2, .4)
    return W, bones

def bind(V, T, mat, W=None, wb=None, rig=None):
    """-> weights over rig.bones, at most 4 influences, rows sum to 1"""
    rig = rig or make_rig(); B = rig.bones; ix = {b: i for i, b in enumerate(B)}
    if W is None: W, wb = transfer(V, T, mat)
    O = np.zeros((len(V), len(B))); O[:, [ix[b] for b in wb]] = W; O /= np.maximum(O.sum(1, keepdims=True), 1e-9); skin = np.zeros(len(V), bool); skin[np.unique(T[mat == 0])] = True
    w = lambda *n: O[:, [ix[b] for b in n]].sum(1)
    def smooth_pair(a, b, it, mask):
        """widen the blend across a joint: smooth only the split between two bones"""
        s = w(a) + w(b); r = np.where(s > 1e-6, w(a) / np.maximum(s, 1e-9), 0); D = laplace(np.stack([r * s, s], 1), T, it, .5, mask); r2 = np.where(D[:, 1] > 1e-6, D[:, 0] / np.maximum(D[:, 1], 1e-9), r); O[:, ix[a]] = s * r2; O[:, ix[b]] = s * (1 - r2)
    def mid(A, Bn, h, k):
        """move the shared part of two weights to the half-angle bone"""
        a, b = w(*A), w(Bn); m = np.minimum(a, b) * k; O[:, [ix[x] for x in A]] *= (1 - m / np.maximum(a, 1e-9))[:, None]; O[:, ix[Bn]] -= m; O[:, ix[h]] += 2 * m
    for c in ("_l", "_r"):
        h = rig.h; near = lambda j, r: 1 - smooth(r * .6, r, np.linalg.norm(V - h[j + c], axis=1))
        smooth_pair("upperarm" + c, "lowerarm" + c, 6, near("lowerarm", .11)); smooth_pair("lowerarm" + c, "hand" + c, 5, near("hand", .08)); smooth_pair("thigh" + c, "calf" + c, 5, near("calf", .13))
        mid(["upperarm" + c], "lowerarm" + c, "elbow" + c, .80); mid(["thigh" + c], "calf" + c, "knee" + c, .80); mid(["pelvis"], "thigh" + c, "hip" + c, .75); par = ["clavicle" + c, "spine_05", "spine_04", "spine_03"]; mid(par, "upperarm" + c, "shoulder" + c, .75)
        # shoulder blade: skin and cloth over it
        q = V - (rig.h["scapula" + c] + [0, .02, -.02]); m = np.exp(-((q[:, 0] / .055) ** 2 + (q[:, 2] / .085) ** 2) ** 1.0) * smooth(-.02, .03, V[:, 1] - np.interp(V[:, 2], [1.5, 1.7, 1.86, 1.98], [.03, .02, -.02, -.10])) * .55
        for b in par: x = O[:, ix[b]] * m; O[:, ix[b]] -= x; O[:, ix["scapula" + c]] += x
        # twist chains
        for up, end, a1, a2, u0 in (("upperarm", "lowerarm", "upperarm_twist_01", "upperarm_twist_02", True), ("lowerarm", "hand", "lowerarm_twist_01", "lowerarm_twist_02", False)):
            a, b = h[up + c], h[end + c]; t = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); x = O[:, ix[up + c]].copy(); f = np.clip(t * 2, 0, 2) if u0 else np.clip(t / .93 * 2, 0, 2)
            w0, w1, w2 = np.clip(1 - f, 0, 1), 1 - np.abs(1 - f), np.clip(f - 1, 0, 1); names = (a1 + c, a2 + c, up + c) if u0 else (up + c, a1 + c, a2 + c); O[:, ix[up + c]] = 0
            for n_, k in zip(names, (w0, w1, w2)): O[:, ix[n_]] += x * k
    # breath: front of the rib cage
    r = V - np.array([0, -.10, 1.70]); m = np.exp(-((r[:, 0] / .115) ** 2 + (r[:, 2] / .150) ** 2)) * (1 - smooth(-.06, .02, V[:, 1])) * .8
    for b in ("spine_02", "spine_03", "spine_04", "spine_05"): x = O[:, ix[b]] * m; O[:, ix[b]] -= x; O[:, ix["breath"]] += x
    O = limit_weights(np.maximum(O, 0), 4); O2 = laplace(O, T, 1, .35); return limit_weights(O2, 4)

def mesh():
    """current mesh of the character agent, bound to the V05 rig -> rig, W (over rig.bones), L"""
    L = dict(np.load(cache("wit_low.npz"))); L = {k: L[k] for k in L}; rig = make_rig(); wb = [str(b) for b in L["bones"]]
    for b, h in zip(wb, L["jh"]):
        if np.abs(rig.h[b] - h).max() > .002: raise RuntimeError("rest joint of %s moved by the mesh build; clips and skeleton json need a rebuild" % b)
    return rig, bind(L["V"], L["T"], L["mat"], L["W"], wb, rig), L

def save_source():
    L = np.load(cache("wit_low.npz")); np.savez_compressed(SRC, V=L["V"].astype(np.float32), T=L["T"].astype(np.int32), mat=L["mat"].astype(np.int8), W=L["W"].astype(np.float16), bones=L["bones"]); print("weight source", os.path.getsize(SRC) // 1024, "kB")

if __name__ == "__main__":
    if sys.argv[1:] == ["source"]: save_source()
    rig, W, L = mesh(); print("bones", len(rig.order), "verts", len(W), "influences", (W > 0).sum(1).max(), "sum err", abs(W.sum(1) - 1).max(), {b: round(float(W[:, rig.bones.index(b)].sum()), 1) for b in HELP[:10]})
    W2 = bind(L["V"], L["T"], L["mat"], rig=rig); print("transfer against native weights, mean abs row difference", abs(W2 - W).sum(1).mean().round(4))
