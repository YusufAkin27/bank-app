"""TANIK animation: parametric poses + foot-locked gaits + baked tunic chains. Pure numpy, returns lists of rig.Pose at 30 fps.

Character faces -Y. Positive rotation about +X pitches forward (top of the body moves to -Y).
Loops: frame 0 == last frame. Root bone never moves (in place); stance feet slide back at exactly the clip's ground speed.
"""
from rig import *
from scipy.interpolate import PchipInterpolator
FPS = 30; X, Y, Z = np.eye(3)
SPINE = ["spine_01", "spine_02", "spine_03", "spine_04", "spine_05"]

def load_rig():
    L = np.load(cache("wit_low.npz")); bones = [str(b) for b in L["bones"]]; jh = list(L["jh"]); jt = list(L["jt"]); h = bones.index("head")
    # jaw: no visible mouth, it only stretches the lower egg
    allb = ["root"] + bones + ["jaw"]; jh = [np.zeros(3)] + jh + [jh[h] + [0, -.060, .000]]; jt = [np.array([0, 0, .12])] + jt + [jh[h + 1] + [0, -.120, -.075]]
    V, W = L["V"], L["W"]; E = np.load(cache("wit_cage.npz"))["egg"]; q = V - E[0]; w = np.zeros(len(V)); hm = W[:, h] > .9
    w[hm] = .75 * smooth(.02, -.12, q[hm] @ E[3]) if False else .75 * (1 - smooth(-.13, -.01, q[hm] @ E[3])) * smooth(-.02, .06, -(q[hm] @ np.array([0, 1., 0])) + .03)
    W2 = np.concatenate([np.zeros((len(V), 1)), W, w[:, None]], 1); W2[:, 1 + h] -= w * W[:, h] ; W2[:, -1] = w * W[:, h]; return Rig(allb, jh, jt), limit_weights(W2, 4), allb, L

class Wit:
    def __init__(self, rig, V=None, W=None, wb=None):
        self.g = rig; self.ft = {}
        for c in "lr":
            an, bl, tp = rig.h["foot_" + c], rig.h["ball_" + c], rig.t["ball_" + c]
            m = np.zeros(len(V), bool)
            for b in ("foot_", "ball_"): m |= W[:, wb.index(b + c)] > .5
            pts = V[m]; ballw = W[m][:, wb.index("ball_" + c)] > .5; self.ft[c] = dict(an=an, bl=bl, heel=pts[~ballw], toe=pts[ballw])
            v1 = norm(rig.t["middle_01_" + c] - rig.h["middle_01_" + c]); v3 = norm(rig.t["middle_03_" + c] - rig.h["middle_03_" + c]); self.ft[c]["palm"] = norm((v3 - v1) - v1 * ((v3 - v1) @ v1))
            self.ft[c]["along"] = norm(rig.h["middle_01_" + c] - rig.h["hand_" + c])

    def build(self, p):
        """p: dict of scalars, missing = 0. Feet: fy/fx = ball offset from rest, fz = lift, fp = heel-up pitch (+) / toe-up (-)"""
        g = lambda k, d=0.: float(p.get(k, d)); P = self.g.pose()
        P.move("pelvis", np.array([g("px"), g("py"), g("pz")])); P.turn("pelvis", euler(g("prx"), g("pry"), g("prz")))
        n = 5
        for i, b in enumerate(SPINE):
            w = (.10, .18, .24, .26, .22)[i]; P.turn(b, euler(g("bend") * w, g("side") * w, g("twist") * w))
        # neck keeps part of the bend, the head is then set in world space (it always hangs level unless told otherwise)
        for b, w in (("neck_01", .55), ("neck_02", .45)): P.turn(b, euler((g("neck") - g("bend") * g("comp", .62)) * w, g("headr") * .25 * w, (g("heady") * .55 - g("twist") * .6) * w))
        P.set_rot("head", euler(g("headp"), g("headr"), g("heady"))); P.turn("jaw", X, -g("jaw"))
        for s, c in ((1, "l"), (-1, "r")):
            k = lambda n_, d=0.: g(n_ + "_" + c, d)
            P.turn("clavicle_" + c, euler(k("clf"), 0, 0) @ axis_rot(Y, -s * k("clu")) @ axis_rot(Z, -s * k("clz")))
            # arms hang in world space: swing (+ forward), out (+ away from the body), turn about the arm
            up0 = norm(self.g.h["lowerarm_" + c] - self.g.h["upperarm_" + c]); Rt = axis_rot(X, -k("sw")) @ axis_rot(Y, -s * k("out")) @ axis_rot(up0, -s * k("tw")); P.set_rot("upperarm_" + c, Rt)
            P.set_rot("lowerarm_" + c, Rt @ axis_rot(X, -k("el")) @ axis_rot(up0, -s * k("ftw")))
            Rh = P.R["lowerarm_" + c] @ axis_rot(X, -k("hp")) @ axis_rot(Y, -s * k("hd")); P.set_rot("hand_" + c, Rh)
            if k("ik") > 0:
                goal = np.array([k("ix"), k("iy"), k("iz")]); cur = P.X["hand_" + c].copy(); P.limb("upperarm_" + c, "lowerarm_" + c, "hand_" + c, cur + (goal - cur) * k("ik"), np.array([.55 * s, .35, -1.0 + k("pole")]));
                al = P.R["hand_" + c] @ self.ft[c]["along"]; tgt = norm(np.array([k("dx") * s, k("dy", -1.), k("dz")])); pm = P.R["hand_" + c] @ self.ft[c]["palm"]
                M1 = rot_between(al, tgt); pm = M1 @ pm; want = np.array([0, k("pmy", -.6), k("pmz", -.8)]); want = norm(want - tgt * (want @ tgt)); pm = norm(pm - tgt * (pm @ tgt)); a = np.degrees(np.arctan2(np.cross(pm, want) @ tgt, pm @ want))
                e = k("ik"); full = axis_rot(tgt, a) @ M1; q = Matrix(full.tolist()).to_quaternion(); q = Quaternion().slerp(q, e); P.turn("hand_" + c, np.array(q.to_matrix()))
            al, pm = self.ft[c]["along"], self.ft[c]["palm"]; ax = np.cross(al, pm); lat = norm(self.g.h["index_01_" + c] - self.g.h["pinky_01_" + c])
            for j, f in enumerate(("index", "middle", "ring", "pinky")):
                for i, w in ((1, .8), (2, 1.15), (3, .75)):
                    cu = k("curl") * w * (1 + .12 * (j - 1.5) * g("curlv", 1.)) + k("cf%d" % j) * w; M = P.R["%s_0%d_%s" % (f, i, c)]
                    P.turn("%s_0%d_%s" % (f, i, c), M @ axis_rot(ax, cu) @ (axis_rot(pm, (1 if np.cross(al, lat) @ pm > 0 else -1) * k("spread") * (1.5 - j) / 1.5) if i == 1 else np.eye(3)) @ M.T)
            for i in (1, 2, 3): M = P.R["thumb_0%d_%s" % (i, c)]; P.turn("thumb_0%d_%s" % (i, c), M @ axis_rot(ax, k("curl") * .35 - k("spread") * .5 * (i == 1)) @ M.T)
            self.leg(P, c, s, k)
        return P

    def leg(self, P, c, s, k):
        f = self.ft[c]; pit, yaw = k("fp"), k("fyaw"); Rf = axis_rot(Z, yaw * s) @ axis_rot(X, pit); toe = max(0., pit) * k("toeflat", 1.); Rb = axis_rot(Z, yaw * s) @ axis_rot(X, pit - toe)
        ball = f["bl"] + np.array([k("fx") * s, k("fy"), 0]); an = ball + Rf @ (f["an"] - f["bl"])
        low = min((ball + (f["heel"] - f["bl"]) @ Rf.T)[:, 2].min(), (ball + (f["toe"] - f["bl"]) @ Rb.T)[:, 2].min())
        an[2] += k("fz") - low; hip = P.X["thigh_" + c]; L = np.linalg.norm(self.g.h["calf_" + c] - self.g.h["thigh_" + c]) + np.linalg.norm(self.g.h["foot_" + c] - self.g.h["calf_" + c]); P.over = max(getattr(P, "over", -9), np.linalg.norm(an - hip) / L)
        P.limb("thigh_" + c, "calf_" + c, "foot_" + c, an, np.array([.10 * s + k("knee") * s, -1., 0])); P.set_rot("foot_" + c, Rf); P.set_rot("ball_" + c, Rb)

# ------------------------------------------------------------------------------------ tunic chains
CH = ["fl", "fr", "sl", "sr", "bl", "br"]
def bake_tunic(rig, poses, loop, warm=2):
    """verlet on 6 two-link chains with leg and floor collision; loops are run until periodic"""
    n = len(poses) - 1 if loop else len(poses); Lk = {}
    for c in CH: a, b = "tunic_%s_01" % c, "tunic_%s_02" % c; Lk[c] = (np.linalg.norm(rig.h[b] - rig.h[a]), np.linalg.norm(rig.t[b] - rig.h[b]))
    dt = 1. / FPS / 4; st = {}
    def target(P, c): a, b = "tunic_%s_01" % c, "tunic_%s_02" % c; S = P.skinmat("pelvis"); up = lambda x: S[:3, :3] @ x + S[:3, 3]; return up(rig.h[a]), up(rig.h[b]), up(rig.t[b])
    def collide(q, P, r):
        for c in "lr":
            for a, b in (("thigh_", "calf_"), ("calf_", "foot_")):
                A, B = P.X[a + c], P.X[b + c]; t = np.clip((q - A) @ (B - A) / ((B - A) @ (B - A)), 0, 1); d = q - (A + t * (B - A)); l = np.linalg.norm(d); rr = r * (1 - .2 * t)
                if l < rr: q = q + d / max(l, 1e-6) * (rr - l)
        q[2] = max(q[2], .02); return q
    out = [None] * n
    for it in range(warm * n if loop else n + 20):
        f = it % n if loop else max(0, it - 20); P = poses[f]; Pp = poses[(f - 1) % n] if loop else poses[max(0, f - 1)]
        for ss in range(1, 5):
            u = ss / 4
            for c in CH:
                a0, b0, t0 = target(Pp, c); a1, b1, t1 = target(P, c); A = a0 + (a1 - a0) * u; B = b0 + (b1 - b0) * u; T = t0 + (t1 - t0) * u
                if c not in st: st[c] = [B.copy(), B.copy(), T.copy(), T.copy()]
                q1, o1, q2, o2 = st[c]
                v1, v2 = (q1 - o1) * .90, (q2 - o2) * .92; o1, o2 = q1.copy(), q2.copy(); G = np.array([0, 0, -9.8]) * dt * dt
                q1 = q1 + v1 + G + (B - q1) * .060; q2 = q2 + v2 + G + (T + (q1 - B) - q2) * .030
                for _ in range(3):
                    q1 = collide(q1, P, .118); q2 = collide(q2, P, .112); q1 = A + norm(q1 - A) * Lk[c][0]; q2 = q1 + norm(q2 - q1) * Lk[c][1]
                st[c] = [q1, o1, q2, o2]
        out[f] = {c: (st[c][0].copy(), st[c][2].copy()) for c in CH}
    for f in range(len(poses)):
        P = poses[f]
        for c in CH:
            q1, q2 = out[f % n][c] if loop else out[f][c]; a, b = "tunic_%s_01" % c, "tunic_%s_02" % c
            P.turn(a, rot_between(P.X[b] - P.X[a], q1 - P.X[a])); P.turn(b, rot_between(P.tip(b) - P.X[b], q2 - P.X[b]))
    return poses

# ------------------------------------------------------------------------------------ gaits
def footpath(c, stance, reach_f, reach_b, lift, v, T, late=.5, strike=-14., off=48.):
    """c in 0..1 from touch-down. returns y offset (+ = back), lift, pitch. Stance is linear at ground speed."""
    c = c % 1.0
    if c < stance:
        u = c / stance; y = -reach_f + v * c * T; p = strike * (1 - smooth(0, .16, u)) + off * smooth(late, 1.0, u) ** 1.3; return y, 0., p
    u = (c - stance) / (1 - stance); h = (1 - stance) * T; y0, y1 = -reach_f + v * stance * T, -reach_f; m = v * h
    y = (2 * u ** 3 - 3 * u ** 2 + 1) * y0 + (u ** 3 - 2 * u ** 2 + u) * m + (-2 * u ** 3 + 3 * u ** 2) * y1 + (u ** 3 - u ** 2) * m
    z = lift * np.sin(np.pi * u) ** 1.25 * (1 + .25 * np.sin(2 * np.pi * u)); p = off * (1 - smooth(0, .62, u)) * (1 + .15 * np.sin(np.pi * u)) + strike * smooth(.60, 1.0, u); return y, z, p

def sway(t, *a):
    """sum of (amp, harmonic, phase in turns); t in 0..1 over the loop"""
    return sum(A * np.sin(2 * np.pi * (h * t + ph)) for A, h, ph in a)

IDLE = dict(bend=4, neck=6, headp=2, headr=3, heady=-2, curl_l=14, curl_r=20, sw_l=2, sw_r=5, out_l=0, out_r=-1, el_l=4, el_r=7, pz=-.018, fyaw_l=6, fyaw_r=10, side=1.5, spread_l=3, spread_r=2)
def with_(base, **k): d = dict(base); d.update(k); return d

def breath(d, t, n=2, a=1.0):
    b = np.sin(2 * np.pi * n * t) ; b = b + .25 * np.sin(4 * np.pi * n * t + .6); d["bend"] = d.get("bend", 0) - 1.7 * a * b
    for c in "lr": d["clu_" + c] = d.get("clu_" + c, 0) + 2.2 * a * b; d["clf_" + c] = d.get("clf_" + c, 0) + 1.0 * a * b
    d["neck"] = d.get("neck", 0) + 1.1 * a * b; return d

def loop(w, secs, fn): n = int(round(secs * FPS)); return [w.build(fn(i / n % 1.0)) for i in range(n + 1)]

def idle(w):
    def f(t):
        d = dict(IDLE); d["heady"] += sway(t, (6, 1, .1), (2.2, 2, .4)); d["headr"] += sway(t, (3.5, 1, .55), (1.2, 3, .2)); d["headp"] += sway(t, (2.5, 1, .8)); d["px"] = sway(t, (.012, 1, 0)); d["side"] += sway(t, (1.2, 1, .5))
        d["sw_l"] += sway(t, (1.5, 1, .2)); d["sw_r"] += sway(t, (1.3, 2, .7)); d["curl_r"] += sway(t, (5, 1, .3), (3, 3, .1)); d["curl_l"] += sway(t, (3, 2, .6)); d["cf0_r"] = 9 * max(0, np.sin(2 * np.pi * (t * 1 + .15))) ** 8; d["cf2_l"] = 8 * max(0, np.sin(2 * np.pi * (t + .7))) ** 10; return breath(d, t, 2)
    return loop(w, 6.0, f)

def observe(w):
    def f(t):
        d = with_(IDLE, bend=2, headp=-3, headr=0, heady=0); tilt = smooth(.12, .42, t) * (1 - smooth(.70, .97, t)); d["headr"] = 2 + 21 * tilt; d["heady"] = 3 * tilt; d["neck"] += 3 * tilt; d["side"] += 2.0 * tilt
        tw = np.exp(-((t - .56) / .010) ** 2); d["headr"] += 3.0 * tw; d["cf1_r"] = 12 * np.exp(-((t - .30) / .02) ** 2); return breath(d, t, 2, .45)
    return loop(w, 8.0, f)

def search(w):
    def f(t):
        s = np.sin(2 * np.pi * t); s = np.sign(s) * abs(s) ** .6; d = with_(IDLE, bend=20, comp=.70, pz=-.075, neck=10, headp=6); d["heady"] = 48 * s; d["twist"] = 13 * s; d["headr"] = -9 * s; d["headp"] += sway(t, (5, 2, .3)); d["px"] = -.045 * np.sin(2 * np.pi * t); d["prz"] = 5 * s; d["side"] = 3 * s
        d["fy_l"] = -.10; d["fy_r"] = .10; d["fp_r"] = 6
        for c, k in (("l", 1), ("r", -1)): e = .5 + .5 * k * np.sin(2 * np.pi * (t - .06)); d["sw_" + c] = 8 + 30 * e; d["el_" + c] = 14 + 26 * e; d["out_" + c] = 2 + 10 * e; d["hp_" + c] = 12 * e; d["curl_" + c] = 26 - 18 * e; d["spread_" + c] = 9 * e
        d["cf0_l"] = 6 * np.sin(2 * np.pi * 7 * t) * (.5 + .5 * np.sin(2 * np.pi * t)); return breath(d, t, 3, 1.1)
    return loop(w, 6.0, f)

def walk(w, v=1.05, T=1.6, look=0., lean=0., hunch=0.):
    """irregular: long left step, the right leg drags and lands late, one shoulder drops, arms follow late"""
    st_l, st_r, ph = .60, .635, .535
    def f(t):
        d = with_(IDLE, comp=.72); yl, zl, pl = footpath(t, st_l, .46, 0, .085, v, T, .45, -15, 50); yr, zr, pr = footpath(t - ph + 1, st_r, .44, 0, .040, v, T, .60, -7, 56)
        d.update(fy_l=yl, fz_l=zl, fp_l=pl, fy_r=yr, fz_r=zr, fp_r=pr, fyaw_l=5, fyaw_r=13, fx_l=-.035, fx_r=-.030)
        a = 2 * np.pi * t; d["pz"] = -.092 + .016 * np.cos(2 * a + .5 + np.pi) - .010 * np.exp(-((t - .10) / .07) ** 2); d["py"] = .012 * np.sin(2 * a); d["px"] = .030 * np.sin(a - .25) + .006
        d["prz"] = -7 * np.cos(a - .15); d["pry"] = 3.2 * np.sin(a - .2); d["prx"] = 3
        d["bend"] = 17 + hunch + 2.6 * np.cos(2 * a - .9); d["twist"] = 12 * np.cos(a - .35); d["side"] = 3.5 - 4.2 * np.sin(a - .35); d["clu_r"] = -7 - 3 * np.sin(a); d["clu_l"] = 2 + 3 * np.sin(a); d["clf_r"] = 5
        lag = .9; d["sw_l"] = 5 + lean + 17 * np.cos(a - lag); d["sw_r"] = 9 + lean - 13 * np.cos(a - lag - .35); d["el_l"] = 13 + 9 * np.cos(a - lag - .7); d["el_r"] = 20 - 8 * np.cos(a - lag - 1.0); d["out_l"] = 3 + 2 * np.sin(a); d["out_r"] = 2
        d["hp_l"] = 5 * np.cos(a - lag - 1.4); d["hp_r"] = 4 - 6 * np.cos(a - lag - 1.6); d["curl_l"] = 18 + 5 * np.sin(a); d["curl_r"] = 27; d["spread_l"] = 4
        d["neck"] = 6 + 3.0 * np.cos(2 * a - 1.7); d["headp"] = 5 + 2.4 * np.cos(2 * a - 2.2); d["heady"] = look + 5 * np.sin(a - .5); d["headr"] = 4 + 4.5 * np.sin(a - .9) + look * .12; d["twist"] += look * .20; return d
    return loop(w, T, f)

def retreat(w): return walk(w, 1.05, 1.4, look=62., lean=-4., hunch=9.)

def run(w, v=3.85, T=.8):
    st, ph = .335, .515
    def f(t):
        d = with_(IDLE, comp=.88); yl, zl, pl = footpath(t, st, .50, 0, .24, v, T, .30, -8, 58); yr, zr, pr = footpath(t - ph + 1, st, .47, 0, .21, v, T, .30, -5, 62); d.update(fy_l=yl, fz_l=zl, fp_l=pl, fy_r=yr, fz_r=zr, fp_r=pr, fx_l=-.07, fx_r=-.065, fyaw_l=3, fyaw_r=8)
        a = 2 * np.pi * t; d["pz"] = -.150 - .040 * np.cos(2 * a - 1.15); d["py"] = .02; d["px"] = .020 * np.sin(a - .4); d["prz"] = -13 * np.cos(a - .1); d["pry"] = 4 * np.sin(a - .3); d["prx"] = 14
        d["bend"] = 33 + 5 * np.cos(2 * a - .4); d["twist"] = 21 * np.cos(a - .25); d["side"] = 2 - 4 * np.sin(a - .3)
        # the long arms reach ahead in turn, hands open
        d["sw_l"] = 38 + 44 * np.cos(a - .55); d["sw_r"] = 42 - 42 * np.cos(a - .75); d["el_l"] = 42 + 20 * np.cos(a - 1.5); d["el_r"] = 46 - 20 * np.cos(a - 1.7); d["out_l"] = 9 + 5 * np.cos(a - .5); d["out_r"] = 10 - 5 * np.cos(a - .7)
        d["hp_l"] = 14 * np.cos(a - 1.9); d["hp_r"] = -14 * np.cos(a - 2.1); d["curl_l"] = 24 - 14 * np.cos(a - .8); d["curl_r"] = 24 + 14 * np.cos(a - 1.0); d["spread_l"] = 11; d["spread_r"] = 12
        d["neck"] = 4 + 4 * np.cos(2 * a - 1.5); d["headp"] = -6 + 3 * np.cos(2 * a - 2.0); d["heady"] = 4 * np.sin(a); d["headr"] = 8 * np.sin(a - .6); return d
    return loop(w, T, f)

def keyed(w, secs, keys, extra=None):
    """keys: [(seconds, dict)], monotone interpolation, missing parameters fall back to IDLE"""
    n = int(round(secs * FPS)); names = sorted({k for _, d in keys for k in d} | set(IDLE)); tk = np.array([k[0] for k in keys]); A = np.array([[d.get(q, IDLE.get(q, 0.)) for q in names] for _, d in keys]); I = PchipInterpolator(tk, A, axis=0); out = []
    for i in range(n + 1):
        t = i / FPS; d = dict(zip(names, I(t)))
        if extra: extra(d, t)
        out.append(w.build(d))
    return out

def attack(w):
    """1.2 s: 0.00-0.50 rears up (readable warning), 0.60 strike contact, then a heavy recovery. Low lunge pose = REF10 from below."""
    a0 = dict(IDLE, comp=.62)
    coil = with_(a0, bend=-9, side=-9, twist=-24, prz=-8, py=.075, pz=-.050, neck=-10, headp=-14, headr=-16, heady=6, sw_r=-28, out_r=42, el_r=74, hp_r=-30, curl_r=8, spread_r=16, clu_r=16, sw_l=22, out_l=14, el_l=40, curl_l=18, spread_l=8, fy_l=0, fp_r=0, fy_r=.10, fz_l=.015, fp_l=-4)
    hang = with_(coil, bend=-12, headr=-22, headp=-17, twist=-28, py=.090, sw_r=-33, out_r=48, el_r=80, spread_r=20, fz_l=.075, fp_l=-10, fy_l=-.16)
    hit = with_(a0, bend=46, comp=.95, side=10, twist=26, prz=10, prx=10, py=-.245, pz=-.215, neck=-4, headp=-8, headr=13, heady=-6, jaw=10, sw_r=86, out_r=3, el_r=12, hp_r=12, curl_r=12, spread_r=22, clf_r=-14, clz_r=16, clu_r=3, sw_l=30, out_l=20, el_l=34, curl_l=12, spread_l=16, fy_l=-.52, fp_l=0, fy_r=.10, fp_r=42, fx_l=.03)
    rake = with_(hit, bend=54, twist=40, side=13, py=-.265, pz=-.250, sw_r=44, out_r=-10, el_r=36, curl_r=52, spread_r=6, headr=18, headp=0, jaw=4)
    rec = with_(a0, bend=26, twist=14, py=-.10, pz=-.110, sw_r=20, el_r=26, curl_r=36, sw_l=10, el_l=18, headr=9, headp=4, fy_l=-.24, fz_l=.03, fy_r=.03, fp_r=10)
    return keyed(w, 1.2, [(0, a0), (.30, coil), (.48, hang), (.60, hit), (.74, rake), (1.0, rec), (1.2, a0)])

def inspect(w):
    """3.2 s, code looks inside at 1.7 s: hand to the slats, head slides in and tilts, holds, then withdraws."""
    a0 = dict(IDLE)
    ik = dict(ix_r=-.30, iy_r=-.56, iz_r=1.62, dx_r=-.15, dy_r=-.30, dz_r=.95, pmy_r=-1., pmz_r=0., pole_r=0.)
    arr = with_(a0, bend=9, neck=2, headp=-2, headr=-6, heady=8, py=-.02, pz=-.03, ik_r=.35, el_r=40, sw_r=20, curl_r=16, spread_r=8, **ik)
    touch = with_(a0, bend=17, comp=.80, neck=0, headp=-3, headr=-4, heady=12, py=-.050, pz=-.045, ik_r=1, curl_r=9, spread_r=13, side=-4, fy_l=-.07, sw_l=10, el_l=14, **ik)
    peer = with_(touch, bend=33, comp=.86, headr=24, heady=-6, headp=5, side=9, twist=-7, px=.03, py=-.095, pz=-.085, neck=4, curl_r=14, sw_l=20, el_l=30, curl_l=30)
    peer2 = with_(peer, headr=31, heady=-13, headp=8, side=12, px=.045, bend=35, jaw=3)
    back = with_(touch, bend=12, headr=6, heady=0, ik_r=.35, el_r=30, sw_r=14, curl_r=26)
    def tap(d, t):
        for j, t0 in enumerate((.98, 1.07, 1.16, 1.25)): d["cf%d_r" % (3 - j)] = d.get("cf%d_r" % (3 - j), 0) + 20 * np.exp(-((t - t0) / .035) ** 2) - 9 * np.exp(-((t - t0 + .07) / .04) ** 2)
        d["headr"] += 2.5 * np.exp(-((t - 2.12) / .035) ** 2); d["bend"] += .7 * np.sin(2 * np.pi * t / 1.6) * smooth(0, .4, t) * (1 - smooth(2.8, 3.2, t))
    return keyed(w, 3.2, [(0, a0), (.35, arr), (.80, touch), (1.55, peer), (2.30, peer2), (2.80, back), (3.2, a0)], tap)

CLIPS = {"A_Wit_Idle": (idle, True, 0), "A_Wit_Walk": (walk, True, 105), "A_Wit_Run": (run, True, 385), "A_Wit_Search": (search, True, 0), "A_Wit_Observe": (observe, True, 0),
         "A_Wit_Attack": (attack, False, 0), "A_Wit_InspectLocker": (inspect, False, 0), "A_Wit_Retreat": (retreat, True, 105)}
def make(name, rig, w):
    fn, lp, sp = CLIPS[name]; P = fn(w); ov = max(p.over for p in P); bake_tunic(rig, P, lp)
    if lp: P[-1] = P[0]
    return P, ov
