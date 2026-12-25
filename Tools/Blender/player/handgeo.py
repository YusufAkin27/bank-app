"""Anatomy of Aras' right hand in canonical hand space (see plib): joints, finger coordinates, palm and vein lines, relief functions.

Every relief function takes surface points, so the same definition shapes the sculpt mesh, the 4K height map and the colour masks.
Joint positions follow adult male bone lengths (Buryanov & Kotiuk 2010) on a 195 mm hand; the donor's own finger roots sit 9-13 mm too far forward.
"""
from plib import *

SCALE = .95          # donor hand (207 mm) -> 197 mm
_d = None
def donor():
    """right hand of the CC0 donor in H space: V, quads, bone weights per finger"""
    global _d
    if _d: return _d
    d = load_base(); V = d["ply"].astype(float); J = {n: p.astype(float) for n, p in zip(d["jnames"], d["jply"])}
    F = d["F"][d["G"] == d["gnames"].index("body")]; j = lambda n: J["joint-r-" + n]; wr = j("hand"); ax = norm(wr - j("elbow"))
    fc = V[F].mean(1); F = F[(np.linalg.norm(fc - wr, axis=1) < .24) & ((fc - wr) @ ax > -.085)]
    Y = norm(j("finger-3-1") - wr); X = j("finger-5-1") - j("finger-2-1"); X = norm(X - Y * (X @ Y)); R = np.stack([X, Y, np.cross(X, Y)])
    V2, F2, u = compact((V - wr) @ R.T * SCALE, F); jm = lambda k, i: (j("finger-%d-%d" % (k, i)) - wr) @ R.T * SCALE
    bn = d["bones"]; W = d["W"][u]; m = np.stack([W[:, [bn.index("%s_0%d_r" % (f, i)) for i in (1, 2, 3)]].sum(1) for f in FINGERS], 1)
    _d = dict(V=V2, F=F2, m=m.astype(float), J=[[jm(k, i) for i in (1, 2, 3, 4)] for k in range(1, 6)], el=(j("elbow") - wr) @ R.T * SCALE); return _d


def section(V, F, o, n, r=.019):
    d = (V - o) @ n; pts = []
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        p, q = F[:, a], F[:, b]; m = d[p] * d[q] < 0; t = d[p][m] / (d[p][m] - d[q][m]); pts.append(V[p[m]] + (V[q[m]] - V[p[m]]) * t[:, None])
    s = np.concatenate(pts); return s[np.linalg.norm(s - o, axis=1) < r]


class Hand:
    def __init__(s):
        D = donor(); V, F = D["V"], D["F"]; J = D["J"]; s.J = {}; s.dor = {}
        for k, f in enumerate(FINGERS):
            j1, j2, j3, j4 = J[k]; fl = norm(np.cross(j2 - j1, j4 - j3) if k else np.cross(j3 - j2, j4 - j3)); P = []
            for a, n in ((j2, norm(norm(j2 - j1) + norm(j3 - j2))), (j3, norm(norm(j3 - j2) + norm(j4 - j3)))):       # interphalangeal: centre of the section, 1 mm towards the back
                up = norm(np.cross(fl, n)); up *= np.sign(up[2]) if k else np.sign(up @ (-(j4 - j3) + n * ((j4 - j3) @ n)) or 1); q = section(V, F, a + up * -.004, n); la = np.cross(n, up); h = lambda v: (q @ v).max() / 2 + (q @ v).min() / 2
                P.append(a + up * (h(up) - a @ up + .001) + la * np.clip(h(la) - a @ la, -.0015, .0015))
            s.J[f] = [None, P[0], P[1], j4]; s.dor[f] = up
        for f, sh, dz in (("index", .0125, .0115), ("middle", .0090, .0115), ("ring", .0098, .0110), ("pinky", .0105, .0100)):   # finger roots moved back to the metacarpal heads
            k = FINGERS.index(f); a = J[k][0]; c = np.array([a[0] * .35, .012, 0]); p = a - norm(a - c) * sh; q = V[(np.hypot(V[:, 0] - p[0], V[:, 1] - p[1]) < .008) & (V[:, 2] > -.012)]
            p[2] = q[:, 2].max() - dz; s.J[f][0] = p
        j1, j2, j3, j4 = J[0]; mcp = s.J["thumb"][1] + norm(j3 - j2) * .004; s.J["thumb"] = [np.array([-.0215, .0205, -.0085]), mcp, s.J["thumb"][2], j4]
        s.len = {}; s.fr = {}
        for f in FINGERS:
            P = s.J[f]; s.len[f] = [np.linalg.norm(b - a) for a, b in zip(P[:-1], P[1:])]; ax = [norm(b - a) for a, b in zip(P[:-1], P[1:])]; up = s.dor[f]
            s.fr[f] = [(a, norm(up - a * (up @ a))) for a in ax]
        s.wrist = np.zeros(3); s.fore = norm(D["el"])

    # ------------------------------------------------------------- finger coordinates
    def coord(s, f, P):
        """t = signed metres along the finger from the PIP joint (thumb: MCP), a = towards +X side, b = towards the back; both from the bone axis"""
        J = s.J[f]; T0 = -s.len[f][0]; best = None; T = np.zeros(len(P)); A = np.zeros(len(P)); B = np.zeros(len(P)); D = np.full(len(P), 9.)
        for i in range(3):
            ax, up = s.fr[f][i]; la = np.cross(ax, up); r = P - J[i]; t = r @ ax; lo = -9 if i == 0 else 0; hi = 9 if i == 2 else s.len[f][i]; tc = np.clip(t, lo, hi); d = np.linalg.norm(r - ax * tc[:, None], axis=1); m = d < D
            D[m] = d[m]; T[m] = (T0 + tc)[m]; A[m] = (r @ la)[m]; B[m] = (r @ up)[m]; T0 += s.len[f][i]
        return T, A, B, D


# measured targets, millimetres: (t station, width, depth). Stations: fraction 0..1 middle phalanx, 1..2 distal phalanx, negative = proximal phalanx
SEC = dict(index=[(-.45, 21.0, 21.5), (0, 21.0, 19.8), (.5, 18.8, 17.4), (1, 18.8, 16.4), (1.35, 18.2, 15.2), (1.6, 17.4, 13.4), (1.8, 15.2, 11.4)],
           middle=[(-.45, 21.0, 21.8), (0, 21.2, 20.0), (.5, 19.0, 17.8), (1, 18.9, 16.6), (1.35, 18.4, 15.4), (1.6, 17.6, 13.6), (1.8, 15.4, 11.5)],
           ring=[(-.45, 19.8, 20.4), (0, 20.0, 18.8), (.5, 17.9, 16.6), (1, 17.8, 15.4), (1.35, 17.3, 14.4), (1.6, 16.6, 12.8), (1.8, 14.6, 10.8)],
           pinky=[(-.45, 17.4, 17.6), (0, 17.6, 16.4), (.5, 15.6, 14.4), (1, 15.6, 13.4), (1.35, 15.0, 12.6), (1.6, 14.4, 11.2), (1.8, 12.6, 9.4)],
           thumb=[(0, 24, 23), (.45, 20.6, 20.0), (1, 23.0, 19.6), (1.35, 22.6, 17.6), (1.6, 21.6, 15.0), (1.8, 18.6, 12.4)])

def reshape(H, V, F, m):
    """cross sections of the fingers, wrist and palm brought to adult male measurements"""
    X = V.copy(); N = vnormals(V, F)
    for f in FINGERS:
        k = FINGERS.index(f); L1, L2 = H.len[f][1], H.len[f][2]; t, a, b, d = H.coord(f, V); st = np.array([(q[0] * L1 if q[0] >= 0 else q[0] * H.len[f][0]) if q[0] <= 1 else L1 + (q[0] - 1) * L2 for q in SEC[f]])
        on = (m[:, k] > .5) & (d < .02); ts = np.linspace(st[0], st[-1], 60); cw, cd, ca, cb = [], [], [], []
        for q in ts:
            z = on & (np.abs(t - q) < .0014); cw.append(np.ptp(a[z])); cd.append(np.ptp(b[z])); ca.append((a[z].max() + a[z].min()) / 2); cb.append((b[z].max() + b[z].min()) / 2)
        sm = lambda y: np.convolve(np.pad(y, 3, "edge"), np.ones(7) / 7, "valid"); cw, cd, ca, cb = map(sm, (cw, cd, ca, cb)); tg = lambda j: np.interp(ts, st, [q[j] * 1e-3 for q in SEC[f]])
        kw, kd = np.interp(t, ts, tg(1) / cw), np.interp(t, ts, tg(2) / cd); c0, c1 = np.interp(t, ts, ca), np.interp(t, ts, cb); w = smooth(.35, .95, m[:, k]) * smooth(st[0] - .006, st[0] + .006, t)
        seg = np.where(t < 0, 0, np.where(t < L1, 1, 2)); la = np.stack([np.cross(*H.fr[f][i]) for i in range(3)])[seg]; up = np.stack([H.fr[f][i][1] for i in range(3)])[seg]
        X += la * (w * (a - c0) * (kw - 1))[:, None] + up * (w * (b - c1) * (kd - 1))[:, None]
    # wrist 50x36 -> 59x42 mm, fading out into the palm; forearm grows with it
    y = V[:, 1]; w = 1 - smooth(.000, .050, y); c = np.array([0, 0, -.001]); X[:, 0] += (V[:, 0] - c[0]) * .155 * w; X[:, 2] += (V[:, 2] - c[2]) * .16 * w
    return X


# ------------------------------------------------------------------ large anatomical forms (sculpt level)
def seg_dist(P, a, b):
    ab = b - a; t = np.clip((P - a) @ ab / (ab @ ab), 0, 1); return np.linalg.norm(P - a - ab * t[:, None], axis=1), t
def poly_dist(P, Q, dims=3):
    """distance to a polyline and arc parameter 0..1"""
    P, Q = P[:, :dims], np.asarray(Q, float)[:, :dims]; L = np.linalg.norm(np.diff(Q, axis=0), axis=1); S = np.r_[0, np.cumsum(L)]; D = np.full(len(P), 9.); T = np.zeros(len(P))
    for i in range(len(L)): d, t = seg_dist(P, Q[i], Q[i + 1]); m = d < D; D[m] = d[m]; T[m] = (S[i] + t[m] * L[i]) / S[-1]
    return D, T
def spline(Q, n=24):
    from scipy.interpolate import CubicSpline
    Q = np.asarray(Q, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; return CubicSpline(s, Q)(np.linspace(0, s[-1], n))
g = lambda x, w: np.exp(-(x / w) ** 2)

# veins of the back of the hand, H space x,y in mm (z ignored): a loose arch with branches, no two alike
VEINS = [([(-14, -60), (-17, -30), (-15, 0), (-9, 22), (-9, 45), (-15, 66), (-17, 84)], 1.7, .85), ([(-9, 45), (-1, 60), (7, 76), (10, 90)], 1.35, .7), ([(21, -40), (18, -8), (16, 18), (20, 40), (24, 58), (30, 78)], 1.5, .75),
         ([(16, 18), (8, 34), (-1, 60)], 1.2, .55), ([(-15, 0), (-24, 18), (-30, 34), (-32, 52)], 1.3, .6), ([(24, 58), (17, 72), (12, 88)], 1.1, .55), ([(-15, 66), (-24, 80), (-27, 92)], 1.05, .5), ([(30, 78), (34, 90)], 1., .45)]
PALM = dict(  # flexion lines of the palm, H x,y in mm, (points, width, depth)
    thenar=([(-33, 87), (-22, 80), (-11, 68), (-3, 52), (0, 36), (-1, 20), (-4, 8)], .85, 1.0), head=([(-33, 86), (-18, 82), (-2, 75), (14, 65), (27, 53)], .75, .85), heart=([(44, 73), (33, 78), (18, 84), (4, 92), (-8, 101)], .8, .95),
    heart2=([(4, 92), (-4, 97), (-16, 103)], .6, .5), fate=([(6, 24), (7, 44), (9, 62), (8, 80)], .6, .35), s1=([(20, 40), (26, 52), (28, 66)], .5, .3), s2=([(-20, 44), (-12, 50), (-3, 52)], .5, .3), s3=([(-26, 60), (-16, 62), (-8, 60)], .5, .3),
    s4=([(30, 84), (36, 80), (43, 80)], .5, .35), s5=([(16, 96), (22, 90), (30, 90)], .5, .3), w1=([(-27, 1), (-10, 4), (8, 4), (27, 0)], .8, .75), w2=([(-26, -7), (-8, -5), (10, -5), (27, -8)], .7, .5))

def forms(H, P, N, m):
    """displacement along the normal, metres"""
    x, y, z = (P * 1e3).T; up = smooth(.05, .55, N[:, 2]); dn = smooth(.05, .55, -N[:, 2]); h = np.zeros(len(P)); J = H.J; body = 1 - smooth(.3, .9, m.sum(1))
    for f, a, r in (("index", 2.4, 8.5), ("middle", 2.9, 9.), ("ring", 2.0, 8.), ("pinky", 1.9, 7.2)):             # metacarpal heads, saddles between them, extensor tendons
        c = J[f][0] + [0, .001, .0105]; d = (P - c) * [1, .82, 1]; h += a * g(np.linalg.norm(d, axis=1) * 1e3, r) * up
        q = np.array([J[f][0][0] * .30 + .001, .010, .015]); dd, t = seg_dist(P * [1, 1, 0], q * [1, 1, 0], J[f][0] * [1, 1, 0]); h += dict(index=.95, middle=1.05, ring=.9, pinky=.6)[f] * g(dd * 1e3, 2.6 + 1.0 * (1 - t)) * smooth(0, .35, t) * (1 - .55 * smooth(.8, 1, t)) * up
    ks = [J[f][0] for f in FINGERS[1:]]
    for a, b in zip(ks[:-1], ks[1:]): c = (a + b) / 2 + [0, .005, .009]; h -= 1.5 * g(np.linalg.norm((P - c) * [1, .55, 1], axis=1) * 1e3, 6.) * up; c = (a + b) / 2 + [0, -.026, .009]; h -= .8 * g(np.linalg.norm((P - c) * [1, .30, 1], axis=1) * 1e3, 5.5) * up
    # first dorsal interosseous, thenar and hypothenar cushions, palm hollow, metacarpal pads
    d1, _ = seg_dist(P, np.array([-.032, .040, -.002]), np.array([-.036, .078, -.004])); h += 2.6 * g(d1 * 1e3, 11) * smooth(-.35, .3, N[:, 2]) * body
    d2, _ = seg_dist(P, np.array([-.020, .024, -.022]), np.array([-.036, .050, -.030])); h += 3.2 * g(d2 * 1e3, 15) * smooth(.2, .8, -N[:, 2]) * body; d3, _ = seg_dist(P, np.array([.022, .016, -.018]), np.array([.036, .058, -.018])); h += 2.6 * g(d3 * 1e3, 13) * dn * body
    h -= 2.2 * g(np.hypot(x - 4, (y - 58) * .7), 13) * dn * body
    for f in FINGERS[1:]: c = J[f][0] + [0, .004, -.016]; h += 1.5 * g(np.linalg.norm((P - c) * [1, .8, .6], axis=1) * 1e3, 8) * dn
    # wrist: ulnar styloid, radial edge, flexor tendons
    h += 3.0 * g(np.linalg.norm(P - [.021, -.020, .012], axis=1) * 1e3, 8.5) * smooth(-.1, .5, N[:, 2]); h += 1.2 * g(np.linalg.norm(P - [-.028, -.006, -.004], axis=1) * 1e3, 9)
    for x0, a in ((-2.5, 1.0), (-8.5, .8)): h += a * g(x - x0 - .05 * y, 2.4) * dn * smooth(6, -8, y)
    # fingers: joint capsules, extensor hood, pads, crease valleys on the palm side
    for f in FINGERS:
        k = FINGERS.index(f); t, a, b, d = H.coord(f, P); t, a, b = t * 1e3, a * 1e3, b * 1e3; w = smooth(.4, .95, m[:, k]); L0, L1, L2 = [q * 1e3 for q in H.len[f]]; r = np.hypot(a, b) + 1e-6; c_ = b / r; top, bot, side = smooth(.35, .85, c_), smooth(.2, .8, -c_), 1 - np.abs(c_)
        r1 = L1 if f == "thumb" else 0                                                       # the joint with the big dorsal folds
        if f != "thumb": h += w * (1.05 * g(t, 5.2) * top + .55 * g(t, 5.5) * side - .5 * g(t - 11, 5) * top); h += w * (.40 * g(t - L1, 4) * top + .35 * g(t - L1, 4.2) * side)
        else: h += w * (.9 * g(t - L1, 5.) * top + .5 * g(t - L1, 5.) * side + 1.5 * g(t, 7) * top)
        tip = t - L1; h += w * (.9 * g(tip - .50 * L2, .30 * L2) * bot + .35 * g(tip - .45 * L2, .3 * L2) * side); h += w * .55 * g(t - .5 * L1, .28 * L1) * bot
        for q, a_, s_ in ((0, .85, 1.7), (L1, .75, 1.5), (-.56 * L0, .8, 1.8)):
            if f == "thumb" and q < 0: continue
            h -= w * a_ * g(t - q, s_) * smooth(-.1, .6, -c_)
    for Q, wd, a in VEINS: dd, t = poly_dist(P * 1e3, spline(Q), 2); h += a * g(dd, wd) * smooth(0, .12, t) * (1 - .8 * smooth(.8, 1, t)) * up * (.75 + .35 * vnoise(P, 70, 5))
    for Q, wd, a in PALM.values(): dd, t = poly_dist(P * 1e3, spline(Q), 2); h -= .55 * a * g(dd, 2.2) * smooth(0, .15, t) * smooth(1, .85, t) * dn
    h += .30 * fbm(P, 45, 2, 61) * body
    return h * 1e-3
