"""ARAS step 2: jacket, jeans, sweater, boots, bag as offset shells of the body, wrinkled by a real cloth solve. -> ply_cloth.npz
Every part is a quad sheet with its own metric UVs; step 12 cuts, unwraps to the atlas and skins it."""
import time, pickle, sys
from chlib import *
from clothsim import simulate
B = np.load(cache("ply_body.npz")); V, F, W = B["V"], B["F"], B["W"]; bones = [str(b) for b in B["bones"]]; bi = {b: i for i, b in enumerate(bones)}; JH = {b: B["jh"][i] for b, i in bi.items()}; JT = {b: B["jt"][i] for b, i in bi.items()}
V1, F1, _, (W1,), _ = catmull_clark(V, F, None, (W,)); BV, BN = bvh(V1, F1), vnormals(V1, F1)
def tube(C, X, Y, rx, ry, NC, sup=2.0):
    """rings: centres C, frame X/Y, radii per ring (scalar or per angle); sup = superellipse exponent"""
    a = np.linspace(0, 2 * np.pi, NC, endpoint=False); ca, sa = np.cos(a), np.sin(a); k = (np.abs(ca) ** sup + np.abs(sa) ** sup) ** (-1 / sup); rx, ry = (np.broadcast_to(np.asarray(q, float).reshape(-1, 1) if np.ndim(q) < 2 else q, (len(C), 1 if np.ndim(q) < 2 else NC)) for q in (rx, ry))
    P = C[:, None] + X[:, None] * (rx * ca * k)[..., None] + Y[:, None] * (ry * sa * k)[..., None]; return P
def grid_faces(nr, nc, wrap=True):
    r, c = np.meshgrid(np.arange(nr - 1), np.arange(nc if wrap else nc - 1), indexing="ij"); a = r * nc + c; b = r * nc + (c + 1) % nc; return np.stack([a, b, b + nc, a + nc], -1).reshape(-1, 4)
def wrap_radius(C, X, Y, NC, mx=.4):
    """distance to the skin along each ring direction, NaN free"""
    a = np.linspace(0, 2 * np.pi, NC, endpoint=False); R = np.zeros((len(C), NC))
    for i, c in enumerate(C):
        for j, t in enumerate(a):
            q, n, _, dd = BV.ray_cast(c.tolist(), (X[i] * np.cos(t) + Y[i] * np.sin(t)).tolist(), mx); R[i, j] = dd if q is not None else np.nan
        b = np.isnan(R[i])
        if b.all(): R[i] = R[i - 1] if i else .1
        elif b.any(): R[i, b] = np.interp(np.nonzero(b)[0], np.nonzero(~b)[0], R[i, ~b], period=NC)
    return R
def ringsmooth(R, it, along=1):
    for _ in range(it):
        R = .5 * R + .25 * (np.roll(R, 1, 1) + np.roll(R, -1, 1))
        if along: R[1:-1] = .5 * R[1:-1] + .25 * (R[:-2] + R[2:])
    return R
def frames(C):
    t = norm(np.gradient(C, axis=0)); X = norm(np.cross(np.tile([0, 1., 0], (len(C), 1)), t)); return t, X, np.cross(t, X)
OUT = {}
def sub(names): m = W1[F1].mean(1)[:, [bi[b] for b in names]].sum(1) > .5; return compact(V1, F1[m])[:2]
LR = lambda *n: [b + s for b in n for s in ("_l", "_r")]; SPN = ["spine_0%d" % i for i in range(1, 6)]

def jeans():
    """two tubes joined at the crotch line (each leg overlaps the middle by a few mm), long inseam stacked on the boot"""
    for sd, c in ((1, "l"), (-1, "r")):
        hp, kn, an = JH["thigh_" + c], JH["calf_" + c], JH["foot_" + c]; NR, NC = 118, 64; z = np.linspace(1.045, .112, NR); C = np.stack([np.interp(-z, [-1.05, -hp[2], -kn[2], -an[2]], [hp[0] * .80, hp[0] * .86, kn[0], an[0]]), np.interp(-z, [-1.05, -hp[2], -kn[2], -an[2]], [.0, .004, kn[1] + .008, an[1] + .010]), z], 1)
        X, Y = np.tile([1., 0, 0], (NR, 1)), np.tile([0, 1., 0], (NR, 1)); R = ringsmooth(wrap_radius(C, X, Y, NC, .25), 8); a = np.linspace(0, 2 * np.pi, NC, endpoint=False)
        ease = np.interp(-z, [-1.05, -.98, -.80, -.53, -.30, -.10], [.004, .008, .013, .018, .022, .022]); lo = np.interp(-z, [-1.05, -.53, -.30, -.10], [0, 0, .066, .072]); R = np.maximum(R + ease[:, None], lo[:, None])
        P = C[:, None] + np.stack([np.cos(a), np.sin(a), 0 * a], 1)[None] * R[..., None]; P[..., 0] = np.where(P[..., 0] * sd < -.004, -.004 * sd, P[..., 0]); P = P.reshape(-1, 3); q = np.stack([np.tile(a, NR) * .09, np.repeat(z, NC), np.full(NR * NC, sd * 3.)], 1)
        P += vnormals(P, grid_faces(NR, NC)) * 0; rad = norm((P - np.repeat(C, NC, 0)) * [1, 1, 0]); P += rad * (.0030 * fbm(q, 12, 3, 5))[:, None]
        pin = np.zeros((NR, NC)); pin[:9] = 1; pin[9:16] = np.linspace(.7, 0, 7)[:, None]; gz = np.repeat(z, NC); grow = .014 + .13 * np.exp(-((gz - .18) / .085) ** 2) + .075 * np.exp(-((gz - kn[2]) / .09) ** 2) + .03 * np.exp(-((gz - .88) / .06) ** 2); pin = np.maximum(pin, ((np.abs(P[:, 0]) < .020) & (P[:, 2] > .84)).reshape(NR, NC) * 1.); P[:, 1] = np.where(P[:, 2] > .84, P[:, 1], P[:, 1])
        t = time.time(); S = simulate(P, grid_faces(NR, NC), [sub(["pelvis"] + SPN[:2] + LR("thigh", "calf", "foot", "ball"))], 46, pin.ravel(), grow, mass=.6, tension=24, bending=.28, air=1.5, gap=.004, friction=20); OUT["jeans_" + c] = dict(V=S, nr=NR, nc=NC); print("jeans", c, round(time.time() - t, 1), "s", S.min(0).round(3), S.max(0).round(3))

def jacket():
    """torso shell with a front opening plus two sleeves; leather: stiff bending, extra sleeve length gives the elbow and cuff creases"""
    # cylinder up to the chest, then a fan toward the neck so the shoulders slope like the trapezius
    n1, n2, NC = 56, 34, 132; NR = n1 + n2; a = np.linspace(0, 2 * np.pi, NC, endpoint=False); z0 = 1.325; z1 = np.linspace(.965, z0, n1, endpoint=False); yc = lambda z: np.interp(z, [.95, 1.1, 1.3], [.004, .018, .030]); tv, tf = sub(["pelvis"] + SPN + ["neck_01", "neck_02"] + LR("clavicle", "thigh")); global BV; keep = BV; BV = bvh(tv, tf)
    C1 = np.stack([0 * z1, yc(z1), z1], 1); X, Y = np.tile([1., 0, 0], (n1, 1)), np.tile([0, 1., 0], (n1, 1)); R1 = np.minimum(wrap_radius(C1, X, Y, NC), .24); o = np.array([0, .030, z0]); pole = norm(np.array([0, -.010, 1.56]) - o); el = np.radians(np.linspace(0, 74, n2)); D1 = np.stack([np.cos(a), np.sin(a), 0 * a], 1); D = [D1] * n1; R2 = []
    for e in el:
        p_ = norm(np.array([0, 0, 1.]) * (1 - smooth(0, .6, e)) + pole * smooth(0, .6, e)); fx = np.array([1., 0, 0]); fy = np.cross(p_, fx); dr = np.cos(e) * (np.cos(a)[:, None] * fx + np.sin(a)[:, None] * fy) + np.sin(e) * p_; D.append(dr)
        q = np.array([(lambda r: r[3] if r[0] is not None else np.nan)(BV.ray_cast(o.tolist(), t.tolist(), .4)) for t in dr]); b = np.isnan(q); q[b] = np.interp(np.nonzero(b)[0], np.nonzero(~b)[0], q[~b], period=NC); R2.append(q)
    BV = keep; R = ringsmooth(np.concatenate([R1, np.array(R2)]), 9); D = np.array(D); C = np.concatenate([C1, np.tile(o, (n2, 1))]); en = np.r_[(z1 - .965) / (z0 - .965), 1 + np.degrees(el) / 74]; ease = np.interp(en, [0, .12, .32, .8, 1.2, 1.7, 2], [.016, .020, .034, .032, .026, .017, .014]); shl = np.exp(-((en - 1.42) / .30) ** 2)[:, None] * np.abs(np.cos(a))[None] ** 6 * .012
    P = (C[:, None] + D * (R + ease[:, None] + shl)[..., None]).reshape(-1, 3); P += D.reshape(-1, 3) * (.0035 * fbm(P * [1, 1, .8], 9, 3, 14))[:, None]; EN = np.repeat(en, NC); zz = P[:, 2]
    top = smooth(1.55, 1.80, EN); hem = 1 - smooth(.055, .13, EN); fr = np.degrees(np.abs(np.angle(np.exp(1j * (np.tile(a, NR) - 1.5 * np.pi))))); shp = np.abs(np.tile(np.cos(a), NR)) > .80; pin = np.clip(top + .75 * hem + .30 * (fr < 24) + .8 * shp * smooth(1.05, 1.25, EN), 0, 1); grow = .012 + .055 * np.exp(-((zz - 1.05) / .055) ** 2) + .02 * smooth(1.2, 1.32, zz) * (EN < 1.1)
    col = sub(["pelvis"] + SPN + ["neck_01"] + LR("clavicle", "thigh", "upperarm")); t = time.time(); S = simulate(P, grid_faces(NR, NC), [col], 40, pin, grow, mass=.9, tension=40, bending=2.2, air=1.5, gap=.010, friction=15); OUT["torso"] = dict(V=S, nr=NR, nc=NC); print("torso", round(time.time() - t, 1), "s", S.min(0).round(3), S.max(0).round(3))
    for sd, c in ((1, "l"), (-1, "r")):
        sh, el, wr = JH["upperarm_" + c], JH["lowerarm_" + c], JH["hand_" + c]; ua, fa = norm(el - sh), norm(wr - el); p0 = sh - ua * .022 + [-.020 * sd, 0, .006]; pe = wr + fa * .022; L1, L2 = np.linalg.norm(el - p0), np.linalg.norm(pe - el); NR, NC = 112, 56; s = np.linspace(0, L1 + L2, NR)
        C = np.where((s < L1)[:, None], p0 + (el - p0) * (s / L1)[:, None], el + (pe - el) * ((s - L1) / L2)[:, None])
        for _ in range(14): C[1:-1] = .5 * C[1:-1] + .25 * (C[:-2] + C[2:])
        t_, X, Y = frames(C); av, af = sub(LR("upperarm", "lowerarm", "clavicle", "hand")); BV = bvh(av, af); R = ringsmooth(np.clip(wrap_radius(C, X, Y, NC, .2), .02, .085), 8); BV = keep; u = s / s[-1]
        ease = np.interp(u, [0, .12, .45, .80, .95, 1], [.016, .020, .019, .020, .015, .013]); R = np.maximum(R + ease[:, None], np.interp(u, [0, .15, .5, .9, 1], [.070, .072, .060, .046, .044])[:, None]); P = tube(C, X, Y, R, R, NC).reshape(-1, 3); uu = np.repeat(u, NC); q = np.stack([np.tile(np.arange(NC), NR) / NC * .3, uu * .6, 0 * uu + 9 * sd], 1); amp = .35 + .65 * smooth(.12, .3, uu)
        P += norm(P - np.repeat(C, NC, 0)) * (.0045 * amp * fbm(q * [1, 1.7, 1], 13, 3, 21))[:, None]; pin = np.clip((1 - smooth(.10, .20, uu)) + .8 * smooth(.955, .975, uu), 0, 1); grow = .012 + .11 * np.exp(-((uu - .50) / .11) ** 2) + .10 * np.exp(-((uu - .86) / .07) ** 2)
        t = time.time(); S = simulate(P, grid_faces(NR, NC), [sub(LR("upperarm", "lowerarm", "hand", "clavicle"))], 40, pin, grow, mass=.8, tension=36, bending=1.3, air=1.5, gap=.006, friction=15); OUT["sleeve_" + c] = dict(V=S, nr=NR, nc=NC, s=s, C=C); print("sleeve", c, round(time.time() - t, 1), "s", S.min(0).round(3), S.max(0).round(3))

def sweater():
    NR, NC = 46, 96; z = np.linspace(.935, 1.60, NR); C = np.stack([0 * z, np.interp(z, [.95, 1.1, 1.3, 1.45, 1.52, 1.60], [.002, .012, .020, .010, -.012, -.030]), z], 1); X, Y = np.tile([1., 0, 0], (NR, 1)), np.tile([0, 1., 0], (NR, 1))
    global BV; keep = BV; tv, tf = sub(["pelvis"] + SPN + ["neck_01", "neck_02"] + LR("clavicle", "thigh")); BV = bvh(tv, tf); R = ringsmooth(np.minimum(wrap_radius(C, X, Y, NC), .20), 7); BV = keep; R += np.interp(z, [.95, 1.1, 1.4, 1.52, 1.545, 1.60], [.021, .016, .008, .007, .011, .012])[:, None]
    P = tube(C, X, Y, R, R, NC); OUT["sweater"] = dict(V=P.reshape(-1, 3), nr=NR, nc=NC)

if __name__ == "__main__":
    p = cache("ply_cloth.pkl")
    if os.path.exists(p): OUT.update(pickle.load(open(p, "rb")))
    for n in (sys.argv[1:] or ["sweater", "jacket", "jeans"]): globals()[n](); pickle.dump(OUT, open(p, "wb"))
