"""Animation toolkit for the Witness: clips are dictionaries of control curves (a rig UI in numpy), poses are solved from them.

Controls, one row per frame, units metres / radians unless noted. Space: heading frame of the clip, character faces -Y, left = +X.
  root_y (n,1) distance travelled (positive = forward), root_yaw (n,1): root motion, removed for the in-place export
  pel_p, pel_r         pelvis offset from rest and rotation vector
  sp, sp2              spine: total rotation vector over five joints (even) / concentrated in the upper back
  neck, head           neck offset, head orientation (world, so the head can stay still over a moving body)
  clav_c (up, fwd)     arm_c upper arm orientation, fore_c forearm relative to it, hand_c hand relative to the forearm; fing_c five curls (deg), spr_c (deg)
  ik_c weight, hp_c hand target, hr_c hand orientation, pole_c elbow direction
  ft_c (x, y of the flat ball), fz_c clearance, fr_c (pitch, yaw, roll; pitch > 0 lifts the heel round the ball, pitch < 0 lifts the toes round the heel), toe_c 0..1 toes stay flat, kn_c knee out
  breath, contact_c (0/1, for measuring)
"""
from wrig import *
import bvhio
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.interpolate import PchipInterpolator, CubicSpline
D2R = np.pi / 180; SW = np.array([.10, .18, .24, .26, .22]); SW2 = np.array([0, .05, .20, .35, .40])
DIM = {"root_y": 1, "root_yaw": 1, "pel_p": 3, "pel_r": 3, "sp": 3, "sp2": 3, "neck": 3, "head": 3, "breath": 1}
for _c in "lr": DIM.update({k + "_" + _c: d for k, d in dict(clav=2, arm=3, fore=3, hand=3, fing=5, spr=1, ik=1, hp=3, hr=3, pole=3, ft=2, fz=1, fr=3, toe=1, kn=1, sf=1, contact=1).items()})
G = make_rig(); H = G.h
SIDE = {"l": 1., "r": -1.}
def _hand_axes(c):
    k = "_" + c; f1 = norm(G.t["middle_01" + k] - H["middle_01" + k]); f3 = norm(G.t["middle_03" + k] - H["middle_03" + k]); al = norm(H["middle_01" + k] - H["hand" + k]); pm = norm((f3 - f1) - f1 * ((f3 - f1) @ f1)); pm = norm(pm - al * (pm @ al)); return al, pm, np.cross(al, pm)
HAX = {c: _hand_axes(c) for c in "lr"}                         # along the hand, palm normal (out of the palm), curl axis
UPD = {c: norm(H["lowerarm_" + c] - H["upperarm_" + c]) for c in "lr"}; LOD = {c: norm(H["hand_" + c] - H["lowerarm_" + c]) for c in "lr"}
HINGE = {c: norm(np.cross(UPD[c], LOD[c])) for c in "lr"}      # positive turn closes the elbow
LEN = {c: (np.linalg.norm(H["calf_" + c] - H["thigh_" + c]), np.linalg.norm(H["foot_" + c] - H["calf_" + c])) for c in "lr"}; LEG = sum(LEN["l"])
FOOT = {}
def foot_geometry(V=None, W=None):
    """sole points in the rest pose: heel strike point, ball, toe tip. From the mesh when it is given, else stored values"""
    p = HERE + "/data/foot_points.json"
    if V is not None:
        d = {}
        for c in "lr":
            m = W[:, G.bones.index("foot_" + c)] > .5; q = V[m & (V[:, 2] < .02)]; b = V[(W[:, G.bones.index("ball_" + c)] > .5) & (V[:, 2] < .02)]
            d[c] = dict(heel=[float(H["foot_" + c][0]), float(np.percentile(q[:, 1], 97)), 0.], toe=[float(np.median(b[:, 0])), float(b[:, 1].min()), 0.])
        json.dump(d, open(p, "w"), indent=1)
    d = json.load(open(p))
    for c in "lr": FOOT[c] = dict(heel=np.array(d[c]["heel"]), toe=np.array(d[c]["toe"]), ball=H["ball_" + c] * [1, 1, 0], ank=H["foot_" + c])
if os.path.exists(HERE + "/data/foot_points.json"): foot_geometry()

# ------------------------------------------------------------------------------------------- clips
class Clip:
    def __init__(self, n, loop=False, **k):
        self.n, self.loop = n, loop; self.c = {q: np.zeros((n, d)) for q, d in DIM.items()}; self.note = []
        for c in "lr": self.c["ft_" + c] += FOOT[c]["ball"][:2]; self.c["toe_" + c] += 1; self.c["sf_" + c] += .022; self.c["contact_" + c] += 1; self.c["pole_" + c] += [SIDE[c] * .5, .6, -.5]
    def __getitem__(self, k): return self.c[k]
    def __setitem__(self, k, v): self.c[k] = np.broadcast_to(np.asarray(v, float).reshape(len(v), -1) if np.ndim(v) and len(v) == self.n else np.asarray(v, float), (self.n, DIM[k])).copy()
    def copy(self): o = Clip.__new__(Clip); o.n, o.loop, o.c, o.note = self.n, self.loop, {k: v.copy() for k, v in self.c.items()}, list(self.note); return o
    def take(self, idx): o = self.copy(); o.c = {k: v[idx].copy() for k, v in self.c.items()}; o.n = len(idx); return o
    def at(self, t):
        """resample at fractional frames"""
        t = np.asarray(t, float); o = self.copy(); o.n = len(t); x = np.arange(self.n); o.c = {k: (CubicSpline(x, v, axis=0)(np.clip(t, 0, self.n - 1)) if k[:-2] != "contact" else v[np.clip(np.round(t).astype(int), 0, self.n - 1)]) for k, v in self.c.items()}; return o
    def add(self, k, v): self.c[k] = self.c[k] + (np.asarray(v, float)[:, None] if np.ndim(v) == 1 and len(v) == self.n and DIM[k] != self.n else np.asarray(v, float)); return self

def mix(a, b, w):
    """w (n,) 0 = a, 1 = b. Rotation vectors stay small enough here to be mixed linearly"""
    o = a.copy(); w = np.broadcast_to(np.asarray(w, float), (a.n,))[:, None]; o.c = {k: a.c[k] * (1 - w) + b.c[k] * w for k in a.c}; return o

# ------------------------------------------------------------------------------------------- curves
def T_(n, loop): return np.arange(n) / (n - 1)
def spring(x, freq, damp, loop=False, sub=8, drive=None):
    """second order follower: lag and overshoot. loop: x[0] == x[-1], run until periodic. drive: extra acceleration"""
    x = np.asarray(x, float); one = x.ndim == 1; x = x[:, None] if one else x; m = len(x) - 1; w = 2 * np.pi * freq; h = 1 / FPS / sub; y = x[0].copy(); v = np.zeros_like(y); O = np.zeros_like(x); O[0] = y
    for r in range(4 if loop else 1):
        O[0] = y
        for i in range(m):
            for s in range(sub): t = x[i] + (x[i + 1] - x[i]) * (s + 1) / sub; a = w * w * (t - y) - 2 * damp * w * v + (0 if drive is None else drive[i]); v = v + a * h; y = y + v * h
            O[i + 1] = y
    if loop: O[0] = O[-1]
    return O[:, 0] if one else O
def low(x, s, loop=False):
    """gaussian, s in frames"""
    x = np.asarray(x, float)
    if not loop: return gaussian_filter1d(x, s, axis=0, mode="nearest")
    y = gaussian_filter1d(x[:-1], s, axis=0, mode="wrap"); return np.concatenate([y, y[:1]])
def wob(n, amp, lo, hi, seed, loop=False):
    """smooth noise, frequencies in Hz; closes exactly when loop"""
    r = np.random.RandomState(seed); T = (n - 1) / FPS; t = np.arange(n) / FPS; o = np.zeros(n); fs = np.arange(max(1, np.ceil(lo * T)), max(2, np.floor(hi * T) + 1)) / T if loop else r.uniform(lo, hi, 7)
    for f in fs: o += r.randn() * np.sin(2 * np.pi * (f * t + r.rand())) / (f / lo) ** .7
    return amp * o / max(np.abs(o).max(), 1e-9)
def keys(n, pts, kind="pchip"):
    """pts [(second, value or vector)] -> (n,k). pchip = no overshoot, natural slow-in/out; snap = quintic ease per segment"""
    t = np.arange(n) / FPS; tk = np.array([p[0] for p in pts], float); v = np.array([np.atleast_1d(p[1]) for p in pts], float)
    if kind == "pchip": return PchipInterpolator(tk, v, axis=0)(np.clip(t, tk[0], tk[-1]))
    i = np.clip(np.searchsorted(tk, t, "right") - 1, 0, len(tk) - 2); u = np.clip((t - tk[i]) / (tk[i + 1] - tk[i]), 0, 1); e = u ** 3 * (u * (6 * u - 15) + 10); return v[i] + (v[i + 1] - v[i]) * e[:, None]
def pulse(n, t0, rise, fall, amp=1., ring=0.):
    """a twitch: fast attack, damped recoil"""
    t = np.arange(n) / FPS - t0; return amp * np.where(t < 0, 0, (1 - np.exp(-np.maximum(t, 0) / rise)) * np.exp(-np.maximum(t, 0) / fall) * (np.cos(2 * np.pi * ring * t) if ring else 1.)) * (1 + rise / fall) ** (1 + fall / rise) ** .0
def breathing(n, period, seed, loop=False, hold=.25, amp=1.):
    """irregular breath 0..1..: quick shallow intake, long uneven release, some breaths are held or skipped"""
    r = np.random.RandomState(seed); T = (n - 1) / FPS; k = max(1, int(round(T / period))); d = r.uniform(.72, 1.35, k); d = d / d.sum() * T; a = r.uniform(.45, 1., k); t = 0; P = [(0, 0)]
    for di, ai in zip(d, a): P += [(t + di * .30, ai), (t + di * (.30 + hold * r.uniform(.3, 1.)), ai * .93), (t + di, 0)]; t += di
    P = [P[0]] + [p for p, q in zip(P[1:], P[:-1]) if p[0] > q[0] + 1e-3]; return amp * keys(n, P)[:, 0]

# ------------------------------------------------------------------------------------------- pose solver
def E(v): return Rn.from_rotvec(v).as_matrix()
def solve(C, f):
    """controls of frame f -> rig.Pose (without skirt)"""
    c = {k: v[f] for k, v in C.c.items()}; P = Pose(G); R, Xp = P.R, P.X; off = lambda b, p: Xp[p] + R[p] @ (H[b] - H[p])
    R["pelvis"] = E(c["pel_r"]); Xp["pelvis"] = H["pelvis"] + c["pel_p"]; a, a2 = 0., 0.
    for i, b in enumerate(SPINE): a += SW[i]; a2 += SW2[i]; R[b] = R["pelvis"] @ E(c["sp"] * a) @ E(c["sp2"] * a2); Xp[b] = off(b, G.p[b])
    Ch, Hd = R["spine_05"], E(c["head"]); nk = E(c["neck"]); d = Rn.from_matrix(Ch.T @ Hd).as_rotvec()
    for b, k, q in (("neck_01", .46, .6), ("neck_02", .84, 1.)): R[b] = Ch @ E(d * k) @ E(c["neck"] * q); Xp[b] = off(b, G.p[b])
    Xp["head"] = off("head", "neck_02"); R["head"] = Hd; R["jaw"] = Hd; Xp["jaw"] = off("jaw", "head")
    for s in "lr":
        k = "_" + s; sg = SIDE[s]; up, fw = c["clav" + k]; b = "clavicle" + k; R[b] = Ch @ axis_rot(Y, -sg * np.degrees(up)) @ axis_rot(Z, -sg * np.degrees(fw)); Xp[b] = off(b, "spine_05"); Xp["upperarm" + k] = off("upperarm" + k, b)
        U = E(c["arm" + k]); L = U @ E(c["fore" + k]); Hn = L @ E(c["hand" + k]); w = float(np.clip(c["ik" + k][0], 0, 1)); S = Xp["upperarm" + k]; vu, vl = H["lowerarm" + k] - H["upperarm" + k], H["hand" + k] - H["lowerarm" + k]
        if w > 1e-4:
            J = S + U @ vu; cur = J + L @ vl; U2, L2 = two_bone(S, cur + (c["hp" + k] - cur) * w, vu, vl, c["pole" + k], s, U, L); Rt = E(c["hr" + k]); U, L = U2, L2; Hn = half(L @ E(c["hand" + k]), Rt, w)
        R["upperarm" + k], R["lowerarm" + k], R["hand" + k] = U, L, Hn; Xp["lowerarm" + k] = S + U @ vu; Xp["hand" + k] = Xp["lowerarm" + k] + L @ vl
        al, pm, ax = HAX[s]; lat = 1 if np.cross(al, norm(H["index_01" + k] - H["pinky_01" + k])) @ pm > 0 else -1
        for j, fg in enumerate(FING):
            cu, sp = c["fing" + k][j] * D2R, c["spr" + k][0] * D2R; par = "hand" + k
            for i, wt in ((1, .80), (2, 1.10), (3, .75)):
                b = "%s_0%d%s" % (fg, i, k); M = E(ax * cu * wt * (.45 if j == 0 else 1.)) @ (E(pm * lat * sp * ((1.6, 1.0, .25, -.45, -1.2)[j])) if i == 1 else np.eye(3)); R[b] = R[par] @ M; Xp[b] = off(b, par); par = b
        leg(P, c, s, k)
    for q in TUN:
        for i in "12": b = "tunic_%s_0%s" % (q, i); R[b] = R["pelvis"]; Xp[b] = off(b, G.p[b])
    return drive(P, float(c["breath"][0]))

def two_bone(S, goal, vu, vl, pole, s, U0, L0):
    """analytic arm IK that keeps the elbow hinge: returns upper and lower rotations"""
    lu, ll = np.linalg.norm(vu), np.linalg.norm(vl); d = goal - S; D = np.clip(np.linalg.norm(d), abs(lu - ll) + .02, (lu + ll) * .9985); d = norm(d); p = norm(pole - d * (pole @ d)); al = (lu * lu - ll * ll + D * D) / (2 * D); h = np.sqrt(max(lu * lu - al * al, 0)); J = d * al + p * h; e = d * D - J
    n = np.cross(J, e); n = norm(n) if np.linalg.norm(n) > 1e-6 else norm(U0 @ HINGE[s]); a, hi = norm(vu), HINGE[s]; B0 = np.stack([a, hi, np.cross(a, hi)], 1); a1 = norm(J); B1 = np.stack([a1, n, np.cross(a1, n)], 1); U = B1 @ B0.T
    b = norm(vl); B2 = np.stack([b, hi, np.cross(b, hi)], 1); b1 = norm(e); B3 = np.stack([b1, n, np.cross(b1, n)], 1); return U, B3 @ B2.T

def foot_frame(c, s):
    """reverse foot: -> ankle position, foot rotation, toe rotation"""
    F = FOOT[s]; k = "_" + s; pit, yaw, rol = c["fr" + k]; sg = SIDE[s]; Rz = E(np.array([0, 0, yaw * sg])); base = np.array([c["ft" + k][0], c["ft" + k][1], c["fz" + k][0]]); Rf = Rz @ E(np.array([pit, 0, 0])) @ E(np.array([0, rol * sg, 0]))
    if pit >= 0: j = H["ball" + k]; an = base + Rz @ (j - F["ball"]) + Rf @ (F["ank"] - j); Rt = Rz @ E(np.array([pit * (1 - c["toe" + k][0]), 0, 0]))
    else: heel = base + Rz @ (F["heel"] - F["ball"]); an = heel + Rf @ (F["ank"] - F["heel"]); Rt = Rf
    return an, Rf, Rt
def soft(D, L, k=.022):
    a = L * (1 - k); return D if D < a else L - L * k * np.exp(-(D - a) / (L * k))
def leg(P, c, s, k):
    an, Rf, Rt = foot_frame(c, s); R, Xp = P.R, P.X; Pl = R["pelvis"]; Xp["thigh" + k] = Xp["pelvis"] + Pl @ (H["thigh" + k] - H["pelvis"]); A = Xp["thigh" + k]; vt, vc = H["calf" + k] - H["thigh" + k], H["foot" + k] - H["calf" + k]; lt, lc = np.linalg.norm(vt), np.linalg.norm(vc)
    d = an - A; Dn = np.linalg.norm(d); P.over = max(getattr(P, "over", 0), Dn / (lt + lc)); D = max(soft(Dn, lt + lc, max(float(c["sf" + k][0]), .01)), .12); d = norm(d); yw = c["fr" + k][1] * SIDE[s]; lat = norm(E(np.array([0, 0, yw * .7])) @ X * .6 + Pl @ X * .4)     # bending plane from the lateral axis: stays defined when the ankle is behind or above the hip
    kn = norm(np.cross(d, lat)) + lat * SIDE[s] * (.06 + c["kn" + k][0])
    p = norm(kn - d * (kn @ d)); al = (lt * lt - lc * lc + D * D) / (2 * D); h = np.sqrt(max(lt * lt - al * al, 0)); J = A + d * al + p * h; ANK = A + d * D
    for b, v, w in (("thigh", vt, J - A), ("calf", vc, ANK - J)):
        # keep the front of the shin on the bending plane
        a0, x0 = norm(v), norm(np.cross(norm(v), Y)); B0 = np.stack([a0, x0, np.cross(a0, x0)], 1); a1 = norm(w); x1 = norm(np.cross(d, -p)); x1 = norm(x1 - a1 * (x1 @ a1)); B1 = np.stack([a1, x1, np.cross(a1, x1)], 1); R[b + k] = B1 @ B0.T
    Xp["calf" + k] = J; Xp["foot" + k] = ANK; R["foot" + k] = Rf; Xp["ball" + k] = ANK + Rf @ (H["ball" + k] - H["foot" + k]); R["ball" + k] = Rt
def poses(C): return [solve(C, f) for f in range(C.n)]

# ------------------------------------------------------------------------------------------- retargeting
def retarget(name, a=0, e=None, travel=True, yaw=None, vt=.38, zt=.035):
    """CMU take -> Clip. Lengths scale with the leg; pelvis, spine, head, arms by rotation relative to the T pose; feet as contact targets"""
    B = bvhio.Bvh(name); e = B.n if e is None else min(e, B.n); sl = slice(a, e); n = e - a; C = Clip(n); I = B.ix; rest = B.rest; q = lambda j: B.pos[sl, I[j]]; Rr = lambda j: B.rot[sl, I[j]]
    leg_ = np.linalg.norm(rest[I["LeftLeg"]] - rest[I["LeftUpLeg"]]) + np.linalg.norm(rest[I["LeftFoot"]] - rest[I["LeftLeg"]]); k = LEG / leg_
    hip = q("Hips"); d = hip[-1, :2] - hip[0, :2]
    if yaw is None: f = d if travel else (Rr("Hips") @ np.array([0, -1., 0]))[:, :2].mean(0); yaw = np.arctan2(f[0], -f[1])         # turn the direction to -Y
    M = E(np.array([0, 0, -yaw])); flo = {S: np.percentile(B.pos[max(0, a - 60):e + 60, I[S + "ToeBase"], 2], 6) for S in ("Left", "Right")}; fl = min(flo.values()); o = np.array([*hip[0, :2], 0]); P3 = lambda x: (x - o) @ M.T
    W = lambda j: M @ Rr(j)
    h = P3(hip); hz0 = rest[I["Hips"], 2] - min(rest[I["LeftToeBase"], 2], rest[I["RightToeBase"], 2]); C["pel_p"] = np.stack([h[:, 0] * k, h[:, 1] * k, ((h[:, 2] - fl) - hz0) * k], 1); C["root_y"] = np.zeros(n)
    rvv = lambda A: unwrap(Rn.from_matrix(A).as_rotvec()); RP, RC = W("Hips"), W("Spine1"); C["pel_r"] = rvv(RP); C["sp"] = rvv(RP.transpose(0, 2, 1) @ RC); C["head"] = rvv(W("Head"))
    for s, S in (("l", "Left"), ("r", "Right")):
        A = rot_between(UPD[s], rest[I[S + "ForeArm"]] - rest[I[S + "Arm"]]); A2 = rot_between(LOD[s], rest[I[S + "Hand"]] - rest[I[S + "ForeArm"]]); U = W(S + "Arm") @ A; L = W(S + "ForeArm") @ A2; al = HAX[s][0]; Hn = W(S + "Hand") @ rot_between(LOD[s], rest[I[S + "Hand"]] - rest[I[S + "ForeArm"]])
        C["arm_" + s] = rvv(U); C["fore_" + s] = rvv(U.transpose(0, 2, 1) @ L); C["hand_" + s] = rvv(L.transpose(0, 2, 1) @ Hn)
        cl = RC.transpose(0, 2, 1) @ W(S + "Shoulder"); cv = Rn.from_matrix(cl).as_rotvec(); C["clav_" + s] = np.stack([-SIDE[s] * cv[:, 1], -SIDE[s] * cv[:, 2]], 1)
        # foot: rotation -> yaw/pitch, flat ball position, clearance
        F = W(S + "Foot"); la = F @ X; yw = np.arctan2(la[:, 1], la[:, 0]); rz = Rn.from_rotvec(np.outer(yw, Z)).as_matrix(); fw = np.einsum("fba,fb->fa", rz, F @ np.array([0, -1., 0])); pt = np.arctan2(-fw[:, 2], -fw[:, 1]); ro = -np.arcsin(np.clip(la[:, 2], -1, 1))      # yaw from the lateral axis: no gimbal lock when the heel is high
        ball = P3(q(S + "ToeBase")) - [0, 0, flo[S]]; C["fr_" + s] = np.stack([np.unwrap(pt), SIDE[s] * np.unwrap(yw), SIDE[s] * ro], 1); FG = FOOT[s]; hl = np.linalg.norm(FG["heel"][:2] - FG["ball"][:2]) / k
        heelz = ball[:, 2] + hl * np.sin(pt); lo = np.minimum(ball[:, 2], heelz); flat = ball.copy(); neg = pt < 0; back = rz @ np.array([0, 1., 0]); flat[neg] = (ball + back * (hl * (np.cos(pt) - 1))[:, None])[neg]      # reverse of foot_frame for toes-up phases
        C["ft_" + s] = flat[:, :2] * k; C["fz_" + s] = np.maximum(lo, 0) * k
        vb = np.linalg.norm(np.gradient(ball, axis=0) * FPS, axis=1); hp = ball + back * (hl * np.cos(pt))[:, None]; hp[:, 2] = heelz; vh = np.linalg.norm(np.gradient(hp, axis=0) * FPS, axis=1); C["contact_" + s] = clean(((ball[:, 2] < zt) & (vb < vt)) | ((heelz < zt) & (vh < vt)))
    C.scale = k; C.note.append("CMU %s frames %d-%d @30" % (name, a, e)); return C
def unwrap(v):
    """keep rotation vectors continuous past 180 degrees"""
    v = v.copy()
    for i in range(1, len(v)):
        a = np.linalg.norm(v[i]); 
        if a < 1e-6: continue
        alt = v[i] * (1 - 2 * np.pi / a)
        if np.linalg.norm(alt - v[i - 1]) < np.linalg.norm(v[i] - v[i - 1]): v[i] = alt
    return v
def clean(m, gap=2, mn=3):
    """boolean track without holes and blips"""
    m = np.asarray(m, bool).copy()
    for val, L in ((False, gap), (True, mn)):
        i = 0
        while i < len(m):
            j = i
            while j < len(m) and m[j] == m[i]: j += 1
            if m[i] == val and j - i <= L and i > 0 and j < len(m): m[i:j] = not val
            i = j
    return m.astype(float)
def runs(m):
    m = np.asarray(m) > .5; o = []; i = 0
    while i < len(m):
        j = i
        while j < len(m) and m[j] == m[i]: j += 1
        if m[i]: o.append((i, j))
        i = j
    return o

def lock_feet(C, blend=None):
    """foot skate removal: in every contact run the flat foot gets one position and yaw; the correction fades across the swing. World space (before in-place)"""
    for s in "lr":
        for k in ("ft_" + s, "fr_" + s):
            x = C[k]; cor = np.zeros_like(x); known = np.zeros(C.n, bool); cols = [0, 1] if k[:2] == "ft" else [1, 2]
            for a, b in runs(C["contact_" + s]): m = np.median(x[a:b][:, cols], 0) if k[:2] == "ft" else np.array([np.median(x[a:b, 1]), 0.]); cor[a:b][:, cols] = 0; cor[np.ix_(range(a, b), cols)] = m - x[a:b][:, cols]; known[a:b] = True
            if not known.any(): continue
            i = np.nonzero(known)[0]
            for q in cols: cor[:, q] = PchipInterpolator(i, cor[i, q])(np.arange(C.n)) if len(i) > 1 else cor[i[0], q]; cor[:i[0], q] = cor[i[0], q]; cor[i[-1]:, q] = cor[i[-1], q]
            C[k] = x + cor
        on = low(C["contact_" + s][:, 0], .8); C["fz_" + s] = C["fz_" + s][:, 0] * np.clip(1 - C["contact_" + s][:, 0], 0, 1)
    return C

# ------------------------------------------------------------------------------------------- loops
def pose_vec(C):
    """features for loop search"""
    F = [C[k] * w for k, w in (("pel_r", 1), ("sp", 1), ("arm_l", .5), ("arm_r", .5), ("fore_l", .3), ("fore_r", .3), ("fr_l", 1), ("fr_r", 1), ("fz_l", 6), ("fz_r", 6))]; p = C["pel_p"]
    F += [(C["ft_l"] - p[:, :2]) * 4, (C["ft_r"] - p[:, :2]) * 4, p[:, 2:] * 5]; X_ = np.concatenate(F, 1); return np.concatenate([X_, np.gradient(X_, axis=0) * 4], 1)
def find_loop(C, lo, hi, a=0, e=None):
    """best (i, j) with lo <= j-i <= hi frames"""
    F = pose_vec(C); e = e or C.n; best = (9e9, 0, 0)
    for i in range(a, e - lo):
        J = np.arange(i + lo, min(i + hi + 1, e)); 
        if len(J): d = np.linalg.norm(F[J] - F[i], axis=1); m = d.argmin(); best = min(best, (d[m], i, int(J[m])))
    return best
def make_loop(C, i, j, k=8):
    """cut i..j, cross-fade the last k frames into the frames before i, remove drift. Travel along -Y is kept linear: position curves are closed relative to it"""
    k = min(k, i); n = j - i; adv = (C["pel_p"][j, 1] - C["pel_p"][i, 1]); T = C.take(np.arange(i, j + 1)); t = np.arange(n + 1) / n; w = np.zeros(n + 1); w[n - k:] = smooth(0, 1, np.arange(k + 1) / k) if k else 0
    for q, v in T.c.items():
        src = C.c[q][i - k:i + 1].copy(); vv = v.copy()
        if q in ("pel_p", "ft_l", "ft_r"): sft = np.zeros(v.shape[1]); sft[1] = adv; src = src + sft; lat = np.zeros_like(src)
        if q[:7] == "contact": T.c[q][-1] = v[0]; continue
        if k: vv[n - k:] = v[n - k:] * (1 - w[n - k:, None]) + src * w[n - k:, None]
        T.c[q] = vv
    T.loop = True; T.adv = adv; return T
def treadmill(T, speed, secs):
    """retime to secs, stretch the stride so that distance = speed * secs, move into place. Returns in-place loop with root_y filled"""
    n = int(round(secs * FPS)) + 1; o = T.at(np.linspace(0, T.n - 1, n)); o.loop = True; k = speed * secs / -T.adv; o.stretch = k; y0 = o["pel_p"][0, 1]
    for q in ("pel_p", "ft_l", "ft_r"): o.c[q][:, 1] = (o.c[q][:, 1] - y0) * k
    lock_loop(o, speed * secs); d = speed * np.arange(n) / FPS; o["root_y"] = d
    for q in ("pel_p", "ft_l", "ft_r"): o.c[q][:, 1] += d
    o.c["pel_p"][:, 1] -= o.c["pel_p"][:, 1].mean(); m = 0.
    return o
def lock_loop(o, dist):
    """lock_feet on three periods, keep the middle one"""
    n = o.n - 1; tri = o.take(np.concatenate([np.arange(n), np.arange(n), np.arange(n + 1)]))
    for q in ("pel_p", "ft_l", "ft_r"): tri.c[q][:, 1] -= np.repeat([-1, 0, 1], [n, n, n + 1]) * dist
    lock_feet(tri)
    for q in ("ft_l", "ft_r", "fr_l", "fr_r", "fz_l", "fz_r"): o.c[q] = tri.c[q][n:2 * n + 1].copy()

def reach(C, limit=.975, s=2.2):
    """lower the pelvis where a planted leg would be over-stretched, smoothly. Feet in the air are caught by the soft IK"""
    for it in range(4):
        need = np.zeros(C.n)
        for f in range(C.n):
            c = {k: v[f] for k, v in C.c.items()}; Pl = E(c["pel_r"]); x = H["pelvis"] + c["pel_p"]
            for q in "lr":
                if C["contact_" + q][max(0, f - 1):f + 2].max() < .5: continue
                an = foot_frame(c, q)[0]; A = x + Pl @ (H["thigh_" + q] - H["pelvis"]); L = LEG * limit; dxy = np.linalg.norm((an - A)[:2]); mz = np.sqrt(max(L * L - dxy * dxy, .01)); need[f] = max(need[f], A[2] - an[2] - mz)
        if need.max() < 1e-4: break
        m = maximum_filter1d(need[:-1] if C.loop else need, 7, mode="wrap" if C.loop else "nearest"); m = np.concatenate([m, m[:1]]) if C.loop else m; C.c["pel_p"][:, 2] -= low(m, s, C.loop)
    return C

def swing_soft(C, k=.11):
    """a leg in the air never snaps straight: the soft limit of the IK opens after toe-off and closes before landing"""
    for s in "lr": C["sf_" + s] = .022 + k * np.minimum(low(1 - C["contact_" + s][:, 0], 1.6, C.loop), 1 - C["contact_" + s][:, 0]) ** 1.5
    return C

# ------------------------------------------------------------------------------------------- overlap layers
def overlap(C, arm=(1.25, .50), fore=(1.7, .45), hand=(2.4, .45), keep=0., inertia=1.0, head=(1.1, .8), fing=(2.6, .45)):
    """arms, hands and fingers follow the body late. The upper arm also reacts to the acceleration of the shoulder like a pendulum"""
    lp = C.loop; acc = np.zeros((C.n, 3))
    if inertia:
        P = [solve(C, f) for f in range(C.n)]
        for s in "lr":
            S = np.array([p.X["upperarm_" + s] for p in P]); a = np.gradient(np.gradient(low(S, 1.2, lp), axis=0), axis=0) * FPS * FPS
            if lp: x = low(S, 1.2, True)[:-1]; a = (np.roll(x, -1, 0) - 2 * x + np.roll(x, 1, 0)) * FPS * FPS; a = np.concatenate([a, a[:1]])
            d = np.stack([a[:, 1], -a[:, 0], 0 * a[:, 0]], 1) * inertia * .55; C["arm_" + s] = spring(C["arm_" + s], arm[0], arm[1], lp, drive=-d * 1.0)
    else:
        for s in "lr": C["arm_" + s] = spring(C["arm_" + s], *arm, lp)
    for s in "lr":
        C["fore_" + s] = spring(C["fore_" + s], *fore, lp); up = C["arm_" + s]; v = np.gradient(low(up, 1., lp), axis=0) * FPS
        if lp: q = low(up, 1., True)[:-1]; v = (np.roll(q, -1, 0) - np.roll(q, 1, 0)) * FPS / 2; v = np.concatenate([v, v[:1]])
        C["hand_" + s] = spring(C["hand_" + s] - v * .055, *hand, lp); w = np.linalg.norm(v, axis=1) * np.sign(v[:, 0]); C["fing_" + s] = spring(C["fing_" + s] + np.stack([w * a for a in (1.0, 2.2, 2.8, 3.4, 4.2)], 1) * 1.6, *fing, lp)
    C["head"] = spring(C["head"], *head, lp); return C

# ------------------------------------------------------------------------------------------- clearance of the long arms
def seg_seg(p1, q1, p2, q2):
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2; a, e, f = d1 @ d1, d2 @ d2, d2 @ r; c = d1 @ r; b = d1 @ d2; den = a * e - b * b; s = np.clip((b * f - c * e) / den, 0, 1) if den > 1e-9 else 0.; t = (b * s + f) / max(e, 1e-9)
    if t < 0: t = 0.; s = np.clip(-c / max(a, 1e-9), 0, 1)
    elif t > 1: t = 1.; s = np.clip((b - c) / max(a, 1e-9), 0, 1)
    return p1 + d1 * s, p2 + d2 * t
def body_caps(P):
    X_ = P.X; o = [(X_["pelvis"] + P.R["pelvis"] @ np.array([.055 * a, 0, -.02]), X_["spine_02"] + P.R["spine_02"] @ np.array([.045 * a, 0, 0]), .118, "torso") for a in (-1, 1)] + [(X_["spine_02"], X_["spine_04"] + P.R["spine_04"] @ np.array([0, -.02, .02]), .125, "chest"), (X_["head"] + P.R["head"] @ np.array([0, -.075, -.03]), X_["head"] + P.R["head"] @ np.array([0, -.075, .10]), .118, "head"), (X_["neck_01"], X_["head"], .055, "neck")]
    for s in "lr": o += [(X_["thigh_" + s], X_["calf_" + s], .092, "thigh_" + s), (X_["calf_" + s], X_["foot_" + s], .066, "calf_" + s)]
    return o
def arm_caps(P, s):
    X_, k = P.X, "_" + s; tip = P.tip("middle_03" + k); kn = X_["middle_01" + k]; return [(X_["upperarm" + k] * .45 + X_["lowerarm" + k] * .55, X_["lowerarm" + k], .036), (X_["lowerarm" + k], X_["hand" + k], .030), (X_["hand" + k], kn, .042), (kn, tip, .034)]
def penetration(P, margin=0.):
    """deepest overlap per arm: [(depth, push direction, point)]"""
    out = {}; B = body_caps(P); arms = {s: arm_caps(P, s) for s in "lr"}
    for s in "lr":
        L = []
        for i, (a, b, r) in enumerate(arms[s]):
            for (p, q, rr, nm) in B + [(u, v, w, "arm") for u, v, w in arms["r" if s == "l" else "l"][1:]]:
                if i == 0 and nm in ("chest", "neck"): continue
                x, y = seg_seg(a, b, p, q); d = x - y; l = np.linalg.norm(d); dep = r + rr + margin - l
                if dep > 0: L.append((dep, d / l if l > 1e-4 else np.array([SIDE[s], 0, 0]), x, nm, i))
            z = min(a[2], b[2]) - r * .6
            if z < margin: L.append((margin - z, Z, a if a[2] < b[2] else b, "floor", i))
        out[s] = L
    return out
def clear_arms(C, margin=.008, it=3, s_=2.0, floor=True):
    """rotate the upper arm away from the body where a long arm or hand would pass through; corrections are widened and smoothed in time"""
    for r in range(it):
        Dl = {s: np.zeros((C.n, 3)) for s in "lr"}; worst = 0
        for f in range(C.n):
            C1 = C.take(np.array([f])); 
            for q in range(4):
                P = solve(C1, 0); pen = penetration(P, margin); mv = False
                for s in "lr":
                    if C["ik_" + s][f, 0] > .5: continue
                    for dep, d, x, nm, i in sorted(pen[s], key=lambda a: -a[0])[:1]:
                        if q == 0: worst = max(worst, dep)
                        A = P.X["upperarm_" + s]; l = x - A
                        if nm != "floor": d = norm(d + np.array([SIDE[s] * .8, 0, 0])) if nm != "head" else d
                        ax = np.cross(l, d); m = np.linalg.norm(ax)
                        if m < 1e-4: continue
                        dl = ax / m * min(dep / max(m, .05) * .9, .35); v = Rn.from_rotvec(dl) * Rn.from_rotvec(C1.c["arm_" + s][0]); nv = v.as_rotvec(); nv = unwrap(np.stack([C1.c["arm_" + s][0], nv]))[1]; Dl[s][f] += nv - C1.c["arm_" + s][0]; C1.c["arm_" + s][0] = nv; mv = True
                if not mv: break
        if worst < .002: break
        for s in "lr":
            d = Dl[s]
            if np.abs(d).max() < 1e-5: continue
            w = 5; md = "wrap" if C.loop else "nearest"; body = d[:-1] if C.loop else d; pk = np.where(maximum_filter1d(body, w, axis=0, mode=md) > -(-maximum_filter1d(-body, w, axis=0, mode=md)) * 1, maximum_filter1d(body, w, axis=0, mode=md), body); mg = maximum_filter1d(body, w, axis=0, mode=md); mn = -maximum_filter1d(-body, w, axis=0, mode=md); e = np.where(np.abs(mg) > np.abs(mn), mg, mn); e = gaussian_filter1d(e, s_, axis=0, mode=md); C["arm_" + s] = C["arm_" + s] + (np.concatenate([e, e[:1]]) if C.loop else e)
    C.worst = worst; return C
