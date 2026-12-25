"""TANIK step 3: ragged trousers and sleeveless tunic (REF10), simulated. -> wit_cloth.npz"""
import time
from chlib import *
from clothsim import simulate
from mathutils import Vector
d = np.load(cache("wit_sculpt.npz")); bones = [str(b) for b in d["bones"]]; bi = {b: i for i, b in enumerate(bones)}
c0 = np.load(cache("wit_cage.npz")); F1 = c0["F"]; nv = len(c0["V"])
V1, F1, _, _, _ = catmull_clark(c0["V"], c0["F"]); BV = d["VS"][:len(V1)]; BF = F1; BW = d["W"][:len(V1)]     # sculpted level 1 mesh
JH = {b: d["jh"][i] for b, i in bi.items()}
rng = np.random.RandomState(7)
def grid_faces(nr, nc, wrap=True):
    r, c = np.meshgrid(np.arange(nr - 1), np.arange(nc if wrap else nc - 1), indexing="ij"); a = r * nc + c; b = r * nc + (c + 1) % nc
    return np.stack([a, b, b + nc, a + nc], -1).reshape(-1, 4)

# --- trousers: one tube per leg ------------------------------------------------------------
NC, NR = 72, 104; legs = []
for sd, c in ((1, "l"), (-1, "r")):
    hip, kn, an = JH["thigh_" + c], JH["calf_" + c], JH["foot_" + c]; zt, zb = 1.135, .175
    z = np.linspace(zt, zb, NR); a = np.linspace(0, 2 * np.pi, NC, endpoint=False)
    ctr = np.stack([np.interp(-z, [-1.15, -kn[2], -.17], [hip[0] * .92, kn[0], an[0]]), np.interp(-z, [-1.15, -kn[2], -.17], [hip[1] + .005, kn[1], an[1] - .002]), z], 1)
    rx = np.interp(-z, [-1.15, -1.0, -.62, -.17], [.080, .092, .084, .076]); ry = np.interp(-z, [-1.15, -1.0, -.62, -.17], [.108, .112, .094, .084])
    R = np.stack([ctr[:, 0][:, None] + rx[:, None] * np.cos(a), ctr[:, 1][:, None] + ry[:, None] * np.sin(a), np.repeat(z[:, None], NC, 1)], -1)
    R[..., 0] = np.where(R[..., 0] * sd < .004, .004 * sd, R[..., 0])
    P = R.reshape(-1, 3); P += .002 * fbm(P, 9, 2, 3)[:, None] * norm(P - np.repeat(ctr, NC, 0))
    F = grid_faces(NR, NC)[:, ::-1] if True else 0
    pin = np.zeros((NR, NC)); pin[:4] = 1; pin[4:14] = np.linspace(.6, 0, 10)[:, None]
    gz = np.repeat(z[:, None], NC, 1); grow = .05 + .14 * np.exp(-((gz - .60) / .12) ** 2) + .17 * np.exp(-((gz - .27) / .10) ** 2) + .05 * np.exp(-((gz - .98) / .08) ** 2)
    m = (BV[BF].mean(1)[:, 0] * sd > -.02) & (BV[BF].mean(1)[:, 2] < 1.3) & (BW[BF].mean(1)[:, [bi[b] for b in bones if b[-2:] in ("_l", "_r") and b[:-2] in ("pelvis", "thigh", "calf", "foot", "ball")] + [0, 1]].sum(1) > .5)
    cv, cf, _ = compact(BV, BF[m]); t = time.time()
    S = simulate(P, F, [(cv, cf)], 60, pin.ravel(), grow.ravel(), mass=.4, tension=14, bending=.12); print("leg", c, round(time.time() - t, 1), "s", S.min(0).round(3), S.max(0).round(3)); legs.append((S, F))

# --- tunic: cylinder below the chest, spherical fan above it with the pole at the neck -------
TC, TRl, TRu = 176, 92, 36; tor = [bi[b] for b in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r")]
from mathutils.bvhtree import BVHTree
tm = BW[BF].mean(1)[:, tor].sum(1) > .45; tv, tf, _ = compact(BV, BF[tm]); TREE = bvh(tv, tf)
a = np.linspace(0, 2 * np.pi, TC, endpoint=False)          # 0 = left (+X), 90 = back, 270 = front
z0 = 1.700; zhem = .790
rows = []
def hit(o, dr, default):
    h = TREE.ray_cast(Vector(o), Vector(dr), .5); return h[3] if h[0] is not None else default
yc = lambda z: np.interp(z, [.8, 1.10, 1.40, 1.55, 1.70], [.012, .012, .010, .010, -.014])
for z in np.linspace(zhem, z0, TRl, endpoint=False):
    t = (z - zhem) / (z0 - zhem); o = np.array([0, yc(z), z]); dr = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    tgt = 1 / np.sqrt((np.cos(a) / np.interp(z, [.79, 1.05, 1.45, 1.7], [.222, .205, .172, .165])) ** 2 + (np.sin(a) / np.interp(z, [.79, 1.05, 1.45, 1.7], [.166, .150, .140, .135])) ** 2)
    r = np.array([hit(o, q, .1) for q in dr]) if z > 1.12 else np.zeros(TC); rows.append(o + dr * np.maximum(tgt, r + .010)[:, None])
o = np.array([0, yc(z0), z0]); pole = norm(np.array([0, -.095, 1.99]) - o); fx = np.array([1., 0, 0]); fy = np.cross(pole, fx); el = np.radians(np.linspace(0, 80, TRu))
for e in el:
    p_ = norm(np.array([0, 0, 1.]) * (1 - smooth(0, .5, e)) + pole * smooth(0, .5, e)); fy = norm(np.cross(p_, fx))
    dr = np.cos(e) * (np.cos(a)[:, None] * fx + np.sin(a)[:, None] * fy) + np.sin(e) * p_
    r = np.array([hit(o, q, np.nan) for q in dr]); bad = np.isnan(r); r[bad] = np.interp(np.nonzero(bad)[0], np.nonzero(~bad)[0], r[~bad], period=TC) if bad.any() and (~bad).any() else .2
    rr = r + .008; rr = np.maximum(rr, 0); rows.append(o + dr * rr[:, None])
G = np.array(rows); nr = len(G); print("tunic grid", G.shape)
# smooth the wrap so the sheet does not copy every bone
for _ in range(10):
    H = G.copy(); H[1:-1] = (G[:-2] + G[2:] + np.roll(G[1:-1], 1, 1) + np.roll(G[1:-1], -1, 1)) / 4; up = np.zeros(nr); up[TRl - 26:] = 1; G += (.5 * up)[:, None, None] * (H - G)
ang = np.degrees(a); ri = np.arange(nr); E = np.where(ri < TRl, (ri - TRl) * 1.6, np.degrees(np.r_[np.zeros(TRl), el])[ri] if True else 0)
AA, EE = np.meshgrid(ang, E); dl = np.abs((AA + 180) % 360 - 180); drr = np.abs(AA - 180); sidea = np.minimum(dl, drr)      # angle from the side
# armholes: deep ellipse on each side; neckline: wide low scoop in front, shallow behind
arm = ((sidea) / 27.) ** 2 + ((EE - 24.) / np.where(EE > 24., 27., 25.)) ** 2 < 1
front = np.cos(np.radians(AA - 270)); front = np.clip(front, -1, 1)
neckE = np.interp(front, [-1, -.3, .15, .6, 1], [76, 76, 68, 60, 53])
cut = arm | (EE > neckE)
F = grid_faces(nr, TC); keep = cut.ravel()[F].sum(1) < 2
P = G.reshape(-1, 3); Pc, Fc, used = compact(P, F[keep]); R_, C_ = used // TC, used % TC
e_ = EE.ravel()[used]; s_ = sidea.ravel()[used]; f_ = front.ravel()[used]; z = Pc[:, 2]
strap = smooth(50, 58, e_) * (1 - smooth(52, 66, s_)); pin = strap * .9
grow = .05 + .07 * smooth(.25, .9, f_) * smooth(1.30, 1.56, z) + .07 * (1 - smooth(.85, 1.25, z)) + .06 * smooth(.4, .9, -f_) * smooth(1.3, 1.6, z)
mA = BW[BF].mean(1); legs_ = sum(mA[:, bi[b]] for b in bones if b[:-2] in ("calf", "foot", "ball") or "_0" in b and b[-2:] in ("_l", "_r") or b[:-2] in ("hand", "lowerarm"))
cv, cf, _ = compact(BV, BF[(legs_ < .5) & (mA[:, bi["head"]] < .5)])
LC = []
for lv, lf in legs: q = compact(lv, lf[lv[lf].mean(1)[:, 2] < 1.02]); LC.append((q[0], q[1]))
t = time.time(); S = simulate(Pc, Fc, [(cv, cf)] + LC, 70, pin, grow, mass=.45, tension=13, bending=.10, air=1.2, friction=20)
print("tunic", len(Pc), round(time.time() - t, 1), "s", S.min(0).round(3), S.max(0).round(3))
np.savez(cache("wit_cloth.npz"), tV=S, tF=Fc, tR=R_, tC=C_, tNR=nr, tNC=TC, lV=legs[0][0], lF=legs[0][1], rV=legs[1][0], rF=legs[1][1], lNC=NC, lNR=NR, tE=e_, tS=s_, tFr=f_)
