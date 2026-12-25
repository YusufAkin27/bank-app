"""Follow-through of the tunic hem: six two-link chains with gravity, air drag, leg and floor collision and ring constraints, solved in the travelling frame."""
from kit import *
RING = [0, 1, 3, 5, 4, 2]                                     # fl fr sr br bl sl, going round the body
A0 = np.array([H["tunic_%s_01" % c] for c in TUN]); B0 = np.array([H["tunic_%s_02" % c] for c in TUN]); T0 = np.array([G.t["tunic_%s_02" % c] for c in TUN]); L1, L2 = np.linalg.norm(B0 - A0, axis=1), np.linalg.norm(T0 - B0, axis=1)
NB = [(RING[i], RING[(i + 1) % 6]) for i in range(6)]; R1 = np.array([np.linalg.norm(B0[a] - B0[b]) for a, b in NB]); R2 = np.array([np.linalg.norm(T0[a] - T0[b]) for a, b in NB])
def _coll(q, caps, r0):
    for a, b, r in caps:
        ab = b - a; t = np.clip((q - a) @ ab / (ab @ ab), 0, 1); d = q - (a + t[:, None] * ab); l = np.linalg.norm(d, axis=1); rr = r + r0; m = l < rr
        if m.any(): q[m] += d[m] / np.maximum(l[m], 1e-5)[:, None] * (rr - l[m])[:, None]
    q[:, 2] = np.maximum(q[:, 2], .012); return q
def _caps(P): X_ = P.X; return [(X_["thigh_" + c], X_["calf_" + c], .100) for c in "lr"] + [(X_["calf_" + c], X_["foot_" + c], .074) for c in "lr"]
def bake(PP, C, sub=5, stiff=(.035, .012), wind=None):
    n = len(PP) - 1 if C.loop else len(PP); v = np.gradient(C["root_y"][:, 0]) * FPS if C.n > 1 else np.zeros(1); h = 1 / FPS / sub; out = [None] * n; M = [P.skinmat("pelvis") for P in PP]; K = [_caps(P) for P in PP]; up = lambda S, x: x @ S[:3, :3].T + S[:3, 3]
    q1, q2 = up(M[0], B0), up(M[0], T0); o1, o2 = q1.copy(), q2.copy(); warm = 25
    for it in range(3 * n if C.loop else n + warm):
        f = it % n if C.loop else max(0, it - warm); g = (f - 1) % n if C.loop else max(0, f - 1)
        for s in range(1, sub + 1):
            u = s / sub; S = M[g] + (M[f] - M[g]) * u; A, B, T = up(S, A0), up(S, B0), up(S, T0); caps = [(a0 + (a1 - a0) * u, b0 + (b1 - b0) * u, r) for (a0, b0, r), (a1, b1, _) in zip(K[g], K[f])]
            air = np.array([0, v[f] * h, 0]); v1, v2 = q1 - o1, q2 - o2; o1, o2 = q1.copy(), q2.copy(); gr = np.array([0, 0, -9.81 * h * h]); q1 = q1 + v1 + (air - v1) * .035 + gr + (B - q1) * stiff[0]; q2 = q2 + v2 + (air - v2) * .045 + gr + (T + (q1 - B) - q2) * stiff[1]
            for _ in range(3):
                q1 = A + nzr(q1 - A) * L1[:, None]; q2 = q1 + nzr(q2 - q1) * L2[:, None]
                for q, Rr in ((q1, R1), (q2, R2)):
                    for (a, b), r in zip(NB, Rr):
                        d = q[b] - q[a]; l = np.linalg.norm(d); t = np.clip(l, .55 * r, 1.12 * r)
                        if abs(t - l) > 1e-5: e = d / max(l, 1e-6) * (l - t) * .5; q[a] += e; q[b] -= e
                q1 = _coll(q1, caps, .022); q2 = _coll(q2, caps, .020)
        out[f] = (q1.copy(), q2.copy())
    for f, P in enumerate(PP):
        q1, q2 = out[f % n]
        for i, c in enumerate(TUN): a, b = "tunic_%s_01" % c, "tunic_%s_02" % c; P.turn(a, rot_between(P.X[b] - P.X[a], q1[i] - P.X[a])); P.turn(b, rot_between(P.tip(b) - P.X[b], q2[i] - P.X[b]))
    return PP
def nzr(v): return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
def full(C): PP = bake(poses(C), C); return PP
