"""TANIK step 2: anatomy sculpt. Landmark curves are ray-cast onto the smooth surface, then displace it. -> wit_sculpt.npz"""
from chlib import *
from mathutils import Vector
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

d = np.load(cache("wit_cage.npz")); bones = [str(b) for b in d["bones"]]; bi = {b: i for i, b in enumerate(bones)}
JH = {b: d["jh"][i] for b, i in bi.items()}; JT = {b: d["jt"][i] for b, i in bi.items()}
V, F, UV, W = d["V"], d["F"], d["UV"], d["W"]
for lv in range(3):
    V, F, UV, (W,), _ = catmull_clark(V, F, UV, (W,))
    if lv == 1: n2 = len(V); F2 = F.copy(); V2 = V.copy()
N = vnormals(V, F); print("hi verts", len(V))
TREE = bvh(V2, F2)
def ray(o, dr):
    """outermost hit from an inner point"""
    dr = norm(np.asarray(dr, float)); h = TREE.ray_cast(Vector(o), Vector(dr), .4)
    return np.array(h[0][:]) if h[0] is not None else None
def near(p): return np.array(TREE.find_nearest(Vector(p))[0][:])
def resample(P, step=.0025):
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / step)); q = np.linspace(0, s[-1], n); return np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1), q / max(s[-1], 1e-9)
def spline(P, n=60):
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(s, P)(np.linspace(0, s[-1], n))

KN = cKDTree(V[:n2]); NN2 = N[:n2]
def NQ(Q): return NN2[KN.query(Q)[1]]
CURVES = []           # (points, amp per point, width per point)
def ridge(P, A, w, taper=(.12, .12), on=True, spl=True):
    P = spline(P) if spl and len(P) > 2 else np.asarray(P)
    if on: P = np.array([near(p) for p in resample(P, .006)[0]])
    P, t = resample(P); e = smooth(0, taper[0], t) * (1 - smooth(1 - taper[1], 1, t)) if taper else np.ones(len(t))
    k = 1 + .45 * fbm(P, 16, 2, 91) + .25 * fbm(P, 45, 2, 92)      # uneven pressure under the skin
    CURVES.append((P, A * e * np.clip(k, .25, 1.7), w * np.clip(1 + .3 * fbm(P, 20, 2, 93), .7, 1.5)))
def knob(p, A, w):
    if p is not None: CURVES.append((np.asarray(p)[None], np.array([A]), np.array([w])))

# --- torso frames along the spine ---------------------------------------------------------
sp = [b for b in bones[:9]]; SPc = np.array([JH[b] for b in sp]); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(SPc, axis=0), axis=1))]
from scipy.interpolate import CubicSpline
cs = CubicSpline(s_, SPc); Lsp = dict(zip(sp, s_))
def sframe(s): t = norm(cs(s, 1)); x = norm(np.array([1., 0, 0]) - t * t[0]); return cs(s), t, x, np.cross(t, x)   # y = back
c, t, x, y = sframe(Lsp["spine_04"]); print("back dir", y)
def torso_pt(s, a, depth=.055):
    """a: 0 = back midline, 180 = front midline, positive = left"""
    c, t, x, y = sframe(s); o = c - y * depth; r = np.radians(a); return ray(o, np.cos(r) * y + np.sin(r) * x)

# vertebrae (uneven spacing, shift with the scoliosis)
rng = np.random.RandomState(4); s = Lsp["spine_01"]
while s < Lsp["neck_02"] + .05:
    p = torso_pt(s, rng.uniform(-3, 3), .03 if s < Lsp["neck_01"] else .0)
    if p is not None: k = np.interp(s, [Lsp["spine_01"], Lsp["spine_03"], Lsp["neck_01"], Lsp["neck_02"]], [.7, 1, 1.25, .5]); knob(p, .0080 * k * rng.uniform(.55, 1.1), .0135 * rng.uniform(.9, 1.2)); knob(p + [rng.uniform(-.012, .012), 0, -.006], .0035 * k, .013)
    s += rng.uniform(.031, .037)
# ribs: from the spine round and down to the sternum
top = Lsp["neck_01"] - .012
for sd in (1, -1):
    for i in range(11):
        s0 = top - .012 - i * .0305 + (.004 if sd < 0 else 0); P = []; amax = np.interp(i, [0, 6, 10], [168, 166, 118])
        for a in np.linspace(14, amax, 26):
            drop = .085 * smooth(10, 120, a) - .030 * smooth(125, 175, a) * (i > 4); q = torso_pt(s0 - drop, a * sd)
            if q is not None and abs(q[0]) < .165: P.append(q)
        if len(P) > 6: ridge(P, .0062 * np.interp(i, [0, 2, 8, 10], [.55, 1, 1, .7]), .0078, (.10, .10), spl=False)
# sternum groove and costal arch
ridge([torso_pt(top - .06 - .02 * k, 180) for k in range(9)], -.004, .012)
for sd in (1, -1): ridge([torso_pt(top - .265 - .012 * k * k * .35, sd * (176 - 11 * k)) for k in range(7)], .006, .010)
# clavicles, notch, hollows
for sd, c in ((1, "l"), (-1, "r")):
    b = JH["upperarm_" + c]; q1 = b + [-.004 * sd, -.004, .036]
    cl = lambda t_, dz=0, fwd=.30: ray([(.017 + .150 * t_) * sd, -.045 - .012 * t_ + .012 * np.sin(np.pi * t_), 1.842 + .046 * t_ ** .8 + (b[2] - 1.888) * t_ + dz], [0, -1, fwd])
    CP = [p for p in (cl(t_) for t_ in np.linspace(0, .92, 9)) if p is not None] + [near(q1)]
    ridge(CP, .0180, .0098, (.04, .28)); knob(CP[0], .009, .012); knob(near(q1), .006, .015)
    ridge([p for p in (cl(t_, .030, .75) for t_ in np.linspace(.10, .80, 7)) if p is not None], -.0200, .0150, (.25, .25))       # supraclavicular pit
    ridge([p for p in (cl(t_, -.030, .1) for t_ in np.linspace(.15, .95, 7)) if p is not None], -.0100, .0125, (.25, .15))       # below the clavicle
    # shoulder head, acromion, coracoid shadow
    sh = b; knob(near(sh + [.05 * sd, -.02, -.01]), .012, .046); knob(near(sh + [.03 * sd, .03, .04]), .011, .012); knob(near(sh + [.05 * sd, .0, .035]), -.0050, .010); ridge([near(sh + [.055 * sd, -.02, -.03]), near(sh + [.050 * sd, -.005, -.08]), near(sh + [.045 * sd, .015, -.130])], .0060, .012); knob(near(sh + [-.035 * sd, -.06, -.045]), -.009, .020)
    # trapezius edge: neck to acromion
    nb = JH["neck_02"]; ridge([near(nb + [.045 * sd, .055, .02]), near(JH["neck_01"] + [.070 * sd, .035, .035]), near(JH["neck_01"] + [.115 * sd, .040, .012]), near(q1 + [-.02 * sd, .03, .01])], .018, .034, (.42, .30))
    ridge([near(nb + [.040 * sd, .0, -.010]), near(JH["neck_01"] + [.075 * sd, -.005, -.010]), near(JH["neck_01"] + [.120 * sd, .005, -.030])], .007, .022, (.40, .35))
    knob(near(JH["neck_01"] + [.095 * sd, .025, .020]), .017, .050)       # the muscle slopes from the neck into the shoulder
    # scapula
    s5, sp4, sp3 = JH["spine_05"], JH["spine_04"], JH["spine_03"]
    bk = lambda s, x_: near(cs(s) + np.array([x_ * sd, .12, .02]))
    m = [bk(Lsp["spine_05"] - .005, .070), bk(Lsp["spine_04"] + .055, .066), bk(Lsp["spine_04"] - .015, .078), bk(Lsp["spine_04"] - .070, .098)]
    ridge(m, .011, .011, (.1, .05)); knob(m[-1], .010, .016); ridge([m[1], bk(Lsp["spine_05"] + .010, .110), near(sh + [.0, .06, .04])], .010, .010, (.15, .1))
    ridge([p + [.035 * sd, 0, -.005] for p in m], -.007, .018, (.2, .2)); ridge([p - [.024 * sd, 0, 0] for p in m], -.006, .013, (.2, .2))
knob(ray(JH["neck_01"] + [0, .0, -.03], [0, -1., -.35]), -.016, .017)      # suprasternal notch
# neck tendons: strands leave the skull base close together, taper and fan out to the collarbones and shoulders
def neckpt(s, a, d_=.0):
    c, t, x, y = sframe(min(s, s_[-1])); r = np.radians(a); return ray(c + t * d_, np.cos(r) * y + np.sin(r) * x)
S0, S1 = Lsp["neck_01"], Lsp["head"]
def strand(P, A_, w0, w1):
    P = np.array([near(p) for p in resample(spline(P), .006)[0]]); P = laplace_line(P, 6); P, t = resample(P)
    k = 1 + .22 * fbm(P, 8, 2, int(1000 * A_)); w = w0 + (w1 - w0) * t ** 1.3; e = smooth(0, .10, t) * (1 - smooth(.72, 1, t) * .30) * np.clip(k, .5, 1.5)
    CURVES.append((P, A_ * e, w)); sidew = np.cross(norm(np.gradient(P, axis=0)), NQ(P)); CURVES.append((P + sidew * (w * 2.4)[:, None], -.42 * A_ * e, w * 1.7)); CURVES.append((P - sidew * (w * 2.4)[:, None], -.42 * A_ * e, w * 1.7))      # soft hollows on both sides, along the strand
def laplace_line(P, n):
    P = P.copy()
    for _ in range(n): P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
    return P
for sd, c in ((1, "l"), (-1, "r")):
    b = JH["upperarm_" + c]; CLP = lambda t_: near(ray([(.017 + .150 * t_) * sd, -.045 - .012 * t_, 1.842 + .046 * t_ ** .8 + (b[2] - 1.888) * t_ + .012], [0, -1, .45]))
    base = [(CLP(.03), 156, .0105, .0050, .0092), (CLP(.24), 132, .0078, .0042, .0080), (CLP(.56), 106, .0066, .0042, .0085), (near(JH["neck_01"] + [.112 * sd, .010, -.040]), 76, .0050, .0075, .0150)]      # sternomastoid, scalene, front edge of the trapezius
    for e_, a1, A_, w0, w1 in base:
        a1 += rng.uniform(-5, 5); q = neckpt(S1 + .010, sd * a1); m1 = neckpt(S0 + (S1 - S0) * .62, sd * (a1 + 2)); m2 = neckpt(S0 + (S1 - S0) * .26, sd * (a1 + 5)) if a1 > 60 else neckpt(S0 + (S1 - S0) * .26, sd * a1)
        if q is None or m1 is None or m2 is None: continue
        strand([q, m1, m2, m2 * .45 + e_ * .55, e_], A_, w0, w1)
ridge([neckpt(S0 + .01 + .02 * k, 180) for k in range(6)], .0035, .010, (.2, .3), spl=False)     # windpipe
# arms: stringy muscles, elbow, ulna, wrist, hand
for sd, c in ((1, "l"), (-1, "r")):
    sh, el, wr = JH["upperarm_" + c], JH["lowerarm_" + c], JH["hand_" + c]
    ua, fa = norm(el - sh), norm(wr - el); back = norm(np.array([0, 1., 0]) - ua * ua[1]); out = np.cross(ua, back) ; out *= np.sign(out[0] * sd)
    pt = lambda o, e, t_, a: ray(o + (e - o) * t_, np.cos(np.radians(a)) * back + np.sin(np.radians(a)) * out)
    for a0, a1, A_, w_ in ((150, 172, .0068, .0085), (100, 60, .0055, .008), (20, 5, .0070, .009), (200, 214, .0048, .007), (62, 78, -.0050, .007), (128, 128, -.0050, .007), (182, 190, -.0045, .007)):
        ridge([p for p in (pt(sh, el, t_, a0 + (a1 - a0) * t_) for t_ in np.linspace(.16, .97, 9)) if p is not None], A_, w_, (.2, .15), spl=False)
    knob(pt(sh, el, 1.0, 0), .0080, .0170); knob(pt(sh, el, .97, 85), .0062, .0130); knob(pt(sh, el, .97, 268), .0062, .0130); knob(pt(el, wr, .035, 30), .0060, .011); knob(pt(sh, el, .90, 60), -.0060, .012); knob(pt(sh, el, .90, 300), -.0060, .012); knob(pt(sh, el, .955, 178), -.0045, .010)
    for a0, a1, A_, w_ in ((10, 30, .0080, .0065), (120, 95, .0072, .0060), (170, 164, .0066, .0038), (188, 178, .0070, .0036), (206, 194, .0060, .0038), (60, 62, -.0058, .0068), (148, 138, -.0056, .006), (235, 240, -.0054, .006)):
        ridge([p for p in (pt(el, wr, t_, a0 + (a1 - a0) * t_) for t_ in np.linspace(.06, .97, 10)) if p is not None], A_, w_, (.12, .10), spl=False)
    # dorsal side of the hand = away from the curl of the fingers
    v1 = norm(JT["middle_01_" + c] - JH["middle_01_" + c]); v3 = norm(JT["middle_03_" + c] - JH["middle_03_" + c]); dor = -norm((v3 - v1) - v1 * ((v3 - v1) @ v1))
    mid_h = JH["middle_01_" + c]; lat = norm(JH["pinky_01_" + c] - JH["index_01_" + c]); knob(ray(wr, dor + .9 * lat), .0100, .0088); knob(ray(wr, dor - 1.2 * lat), .0060, .0085); knob(ray(wr + norm(mid_h - wr) * .018, dor), -.0032, .010)
    for f in ("index", "middle", "ring", "pinky"):
        j = [JH["%s_0%d_%s" % (f, k, c)] for k in (1, 2, 3)] + [JT["%s_03_%s" % (f, c)]]
        knob(ray(j[0], dor), .0086, .0100); w0 = wr + (j[0] - wr) * .12 + lat * .004
        ridge([p for p in (ray(w0 + (j[0] - w0) * t_, dor) for t_ in np.linspace(.05, .95, 8)) if p is not None], .0052, .0036, (.25, .10), spl=False)
        for k, A_ in ((1, .0041), (2, .0031)):
            for dr in (dor, lat, -lat): knob(ray(j[k], dr), A_ * (1. if dr is dor else .42), .0084)
        for a, b in ((0, 1), (1, 2)):
            for dr in (dor, -dor, lat, -lat): knob(ray((j[a] + j[b]) / 2, dr), -.0013, .012)
    for f in ("index", "middle", "ring"):
        g = {"index": "middle", "middle": "ring", "ring": "pinky"}[f]; m_ = (JH[f + "_01_" + c] + JH[g + "_01_" + c]) / 2
        ridge([p for p in (ray(wr + (m_ - wr) * t_, dor) for t_ in np.linspace(.3, .9, 6)) if p is not None], -.0052, .0062, (.2, .2), spl=False)
    for k in (2, 3): knob(ray(JH["thumb_0%d_%s" % (k, c)], dor), .0022, .006)
    # foot: malleoli, Achilles, arch, instep tendons, toe knuckles
    an, bl, tp = JH["foot_" + c], JH["ball_" + c], JT["ball_" + c]; ax_f = norm((bl - an) * [1, 1, 0]); med = np.array([-sd * abs(ax_f[1]), 0, 0.]) + 0
    knob(near(an + [.055 * sd, .006, .004]), .0125, .0125); knob(near(an + [-.055 * sd, -.004, .014]), .0120, .0130); knob(near(an + [.05 * sd, .030, -.012]), -.0060, .011); knob(near(an + [-.05 * sd, .030, .0]), -.0060, .011)
    ridge([near(an + [0, .08, z_]) for z_ in (.13, .09, .05, .01)], .0065, .0075, (.2, .2)); ridge([near(an + [x_ * sd, .055, z_]) for x_, z_ in ((.03, .11), (.032, .06), (.036, .02))], -.0055, .010); ridge([near(an + [-x_ * sd, .055, z_]) for x_, z_ in ((.03, .11), (.032, .06), (.036, .02))], -.0055, .010)
    md_ = an * .45 + bl * .55; knob(near(np.array([md_[0] - .06 * sd, md_[1] + .015, .022])), -.0120, .030); knob(near(np.array([md_[0] - .05 * sd, md_[1] - .02, .030])), -.0070, .022)      # medial arch
    for o in (-.030, -.013, .004, .020, .035): ridge([near(an + (bl - an) * t_ + np.array([o * (.35 + .75 * t_), 0, .05 * (1 - t_) + .02])) for t_ in np.linspace(.15, 1.1, 7)], .0052, .0036, (.2, .1))
    for o in (-.021, -.004, .012, .028): ridge([near(an + (bl - an) * t_ + np.array([o * (.35 + .75 * t_), 0, .05 * (1 - t_) + .02])) for t_ in np.linspace(.45, 1.1, 5)], -.0042, .0050, (.2, .1))
    knob(near(bl + [-.045 * sd, .004, .010]), .0070, .012); knob(near(bl + [.045 * sd, .02, .0]), .0045, .011)       # big and little toe joints

# --- evaluate -------------------------------------------------------------------------------
def macro(P, Nn):
    """sum of the strongest positive and negative influence per curve group, so crossing ridges do not stack up"""
    pos = np.zeros(len(P)); neg = np.zeros(len(P))
    for Q, A_, w_ in CURVES:
        lo, hi = Q.min(0) - 3 * w_.max(), Q.max(0) + 3 * w_.max(); m = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
        if not len(m): continue
        dd, i = cKDTree(Q).query(P[m]); h = A_[i] * np.exp(-(dd / w_[i]) ** 2)
        # keep it on the side of the limb the curve lies on
        h *= smooth(-.2, .4, (Nn[m] * NQ(Q)[i]).sum(1)); 
        if h.max() > -h.min(): pos[m] = np.maximum(pos[m], h) + .25 * np.minimum(pos[m], np.maximum(h, 0))
        else: neg[m] = np.minimum(neg[m], h) + .25 * np.maximum(neg[m], np.minimum(h, 0))
    return pos + neg
def region_hand(b): return b.startswith('hand') or b[-5:-3] == '_0' or b[-4:-3] == '0' or b.startswith(('foot', 'ball'))
h = macro(V, N)
hd = W[:, bi["head"]]; tor = W[:, :6].sum(1)
# emaciation: hollow belly and flank, sagging skin noise; nothing on the egg (REF5: perfectly smooth volume)
sk = (1 - smooth(.55, .95, hd)); h *= sk
handw = sum(W[:, i] for b, i in bi.items() if region_hand(b)); h = laplace(h, F, 3, .5, 1 - .75 * np.clip(handw, 0, 1))
h += sk * (.0016 * fbm(V, 14, 3, 11) + .0008 * fbm(V * [1, 1, .45], 38, 3, 12))
h += hd * .0009 * fbm(V, 9, 2, 13)
# stretched skin folds that run from the shoulder down the chest side
q = V @ norm(np.array([.55, .2, .8])); q2 = V @ norm(np.array([-.55, .2, .8])); arm = np.clip(W[:, bi["clavicle_l"]] + W[:, bi["clavicle_r"]], 0, 1)
h += arm * .0004 * np.sin(np.where(V[:, 0] > 0, q2, q) * 2 * np.pi / .017 + 3 * fbm(V, 20, 2, 5)) * smooth(-.3, .8, fbm(V, 12, 2, 6))
VS = V + N * h[:, None]
bad = laplace(h, F, 1); VS = laplace(VS, F, 1, .3)
NS = vnormals(VS, F)

# --- veins: shortest-path trees with random edge costs, flow decides the width --------------
E = np.unique(np.sort(edges_of(F2), 1), axis=0); L = np.linalg.norm(V2[E[:, 0]] - V2[E[:, 1]], axis=1)
Dg = np.concatenate([F2[:, [0, 2]], F2[:, [1, 3]]]); E = np.concatenate([E, Dg]); L = np.linalg.norm(V2[E[:, 0]] - V2[E[:, 1]], axis=1)
mid_ = V2[E].mean(1); cost = L * np.exp(1.5 * fbm(mid_, 26, 3, 40)) * (1 + 1.2 * rng.rand(len(L))); n = n2
Gm = coo_matrix((np.r_[cost, cost], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr()
W2 = W[:n2]; EC, ex, ey, ez = d["egg"]; hv = np.nonzero(W2[:, bi["head"]] > .8)[0]; rel = V2 - EC
VEIN_P, VEIN_W = [], []
def tree_from(root_p, idx, nt, wmax, seed):
    r = KN.query(root_p)[1]; dist, pred = dijkstra(Gm, indices=r, return_predecessors=True, limit=4.0)
    rs = np.random.RandomState(seed); ends = rs.choice(idx, nt); flow = {}; paths = []
    for e in ends:
        p = [e]
        while pred[p[-1]] >= 0 and len(p) < 900: p.append(pred[p[-1]])
        if p[-1] != r: continue
        paths.append(p)
        for a in p: flow[a] = flow.get(a, 0) + 1
    for p in paths:
        Q = VS[p].copy(); fl = np.array([flow[a] for a in p], float)
        for _ in range(3): Q[1:-1] = .5 * Q[1:-1] + .25 * (Q[:-2] + Q[2:])
        q_, t_ = resample(Q, .0005); s0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; f_ = np.interp(t_ * s0[-1], s0, fl)
        VEIN_P.append(q_); VEIN_W.append(wmax * (f_ / nt) ** .38 * (.25 + .75 * smooth(0, .12, t_)))
sideL, sideR = hv[(rel[hv] @ ex) > .03], hv[(rel[hv] @ ex) < -.03]
tree_from(EC + ex * .12 + ey * .05 - ez * .05, sideL, 26, .0030, 1); tree_from(EC - ex * .12 + ey * .05 - ez * .05, sideR, 30, .0032, 2)
tree_from(EC + ey * .11 + ez * .03, hv[(rel[hv] @ ey) > -.02], 16, .0024, 3); tree_from(EC - ex * .07 - ey * .10 + ez * .0, hv[(rel[hv] @ ey) < 0], 9, .0020, 4)
fv_ = hv[(rel[hv] @ ey) < .02]; tree_from(EC + ez * .13 - ey * .05 - ex * .03, fv_, 20, .0030, 5); tree_from(EC + ez * .11 + ex * .07 - ey * .02, fv_[(rel[fv_] @ ex) > 0], 12, .0024, 6)     # long veins down the face side
for sd, c in ((1, "l"), (-1, "r")):
    ar = np.nonzero(W2[:, bi["upperarm_" + c]] + W2[:, bi["lowerarm_" + c]] + W2[:, bi["hand_" + c]] > .6)[0]
    tree_from(JH["upperarm_" + c] + [-.02 * sd, -.05, 0], ar, 34, .0036, 7 + sd); tree_from(JH["lowerarm_" + c] + [0, -.03, 0], ar, 26, .0030, 10 + sd)
    hn = np.nonzero(W2[:, bi["hand_" + c]] > .5)[0]; tree_from(JH["hand_" + c] + dor * .02, hn, 14, .0028, 14 + sd)
    tr = np.nonzero((W2[:, bi["clavicle_" + c]] + W2[:, bi["spine_05"]] + W2[:, bi["neck_01"]] > .5) & (V2[:, 0] * sd > 0))[0]; tree_from(JH["neck_01"] + [.04 * sd, -.01, 0], tr, 22, .0030, 18 + sd)
VP = np.concatenate(VEIN_P); VW = np.concatenate(VEIN_W); print("vein pts", len(VP))
np.savez(cache("wit_sculpt.npz"), V0=V, N0=N, VS=VS, NS=NS, h=h, F=F, UV=UV, W=W, bones=np.array(bones), jh=d["jh"], jt=d["jt"], egg=d["egg"], VP=VP, VW=VW, n2=n2)
