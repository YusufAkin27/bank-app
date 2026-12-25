"""TANIK step 1: re-proportion the donor cage, loft neck + egg head, unwrap. -> cache wit_cage.npz"""
import bpy
from chlib import *
from uvpack import pack

d = load_base(); V = d["wit"].astype(float); bn = d["bones"]; W = d["W"].astype(float)
J = {n: p.astype(float) for n, p in zip(d["jnames"], d["jwit"])}
body = d["gnames"].index("body")
F = d["F"][d["G"] == body]; FT = d["FT"][d["G"] == body]

# --- new rest skeleton ------------------------------------------------------------------
# proportions measured on REF10 (0.25 cm/px): kyphosis, neck level and forward, slight scoliosis in x
SP = {"pelvis": (0, .015, 1.130), "spine_01": (.002, .024, 1.230), "spine_02": (.006, .050, 1.385), "spine_03": (.010, .066, 1.540),
      "spine_04": (.010, .052, 1.705), "spine_05": (.006, .006, 1.862), "neck_01": (.000, -.092, 1.982), "neck_02": (-.003, -.212, 2.018), "head": (-.006, -.338, 2.048)}
UP = np.array([0, 0, .0])          # overall height knob
SP = {k: np.array(v, float) + UP for k, v in SP.items()}; sn = list(SP)
SPO = {"pelvis": .121, "spine_01": .208, "spine_02": .298, "spine_03": .388, "spine_04": .478, "spine_05": .568, "neck_01": .673, "neck_02": .718, "head": .762}
chain = ["pelvis", "spine-4", "spine-3", "spine-2", "spine-1", "neck", "head"]
zs = [J["joint-" + c][2] for c in chain]; ys = [J["joint-" + c][1] for c in chain]
osp = {k: np.array([0, np.interp(z, zs, ys), z]) for k, z in SPO.items()}

O, N = {}, {}      # old / new (head, tail)
for a, b in zip(sn[:-1], sn[1:]): O[a] = (osp[a], osp[b]); N[a] = (SP[a], SP[b])
O["head"] = (osp["head"], J["joint-head-2"]); N["head"] = (SP["head"], SP["head"] + [0, -.12, .06])
S5 = rot_between(O["spine_05"][1] - O["spine_05"][0], N["spine_05"][1] - N["spine_05"][0])
FING = {"thumb": 1, "index": 2, "middle": 3, "ring": 4, "pinky": 5}
THICK = {"pelvis": 1.02, "spine_01": .98, "spine_02": .98, "spine_03": 1.0, "spine_04": 1.04, "spine_05": 1.05, "neck_01": .95, "neck_02": .95, "head": 1,
         "clavicle": 1.08, "upperarm": 1.34, "lowerarm": 1.24, "thigh": .84, "calf": .84, "foot": 1.30, "ball": 1.36}
A = {}
for s in (1, -1):
    c = "l" if s > 0 else "r"; jj = lambda n: J["joint-%s-%s" % (c, n)]
    cl = SP["spine_05"] + S5 @ ((jj("clavicle") - osp["spine_05"]) * 1.10)
    dn = 0 if s > 0 else -.018                                  # right shoulder hangs lower, right forearm is longer
    sh = np.array([.212 * s, -.088, 1.888 + dn]) + UP
    el = np.array([.290 * s, .010, 1.548 + dn]); wr = np.array([.310 * s, -.112, 1.158 + dn * 1.8])
    hp = np.array([.118 * s, .012, 1.105]) + UP; kn = np.array([.132 * s, -.022, .615]); an = np.array([.145 * s, .035, .098])
    fb = np.array([.165 * s, -.140, .022]); ft = np.array([.175 * s, -.232, .016])
    for b, o, n in (("clavicle_", (jj("clavicle"), jj("shoulder")), (cl, sh)), ("upperarm_", (jj("shoulder"), jj("elbow")), (sh, el)),
                    ("lowerarm_", (jj("elbow"), jj("hand")), (el, wr)), ("thigh_", (jj("upper-leg"), jj("knee")), (hp, kn)),
                    ("calf_", (jj("knee"), jj("ankle")), (kn, an)), ("foot_", (jj("ankle"), jj("foot-1")), (an, fb)),
                    ("ball_", (jj("foot-1"), jj("foot-2")), (fb, ft))): O[b + c] = o; N[b + c] = n
    # hand: follow the forearm swing, fingers hang down, palm turned to the thigh; long phalanges
    _, Rf = affine(O["lowerarm_" + c], N["lowerarm_" + c], 1)
    mid = jj("finger-3-1"); wo = jj("hand"); tgt = norm(np.array([.03 * s, -.10, -1.0]))
    R = axis_rot(tgt, 25 * s) @ rot_between(Rf @ norm(mid - wo), tgt) @ Rf
    fa = norm(mid - wo); M = np.eye(4); M[:3, :3] = R @ (np.eye(3) * 1.16 + .30 * np.outer(fa, fa)); M[:3, 3] = wr - M[:3, :3] @ wo
    A["hand_" + c] = M; tf = lambda p: M[:3, :3] @ p + M[:3, 3]
    O["hand_" + c] = (wo, mid); N["hand_" + c] = (wr, tf(mid))
    for f, i in FING.items():
        p = tf(jj("finger-%d-1" % i))
        for k in (1, 2, 3):
            a, b = jj("finger-%d-%d" % (i, k)), jj("finger-%d-%d" % (i, k + 1)); v = R @ norm(b - a); q = .45 if f != "thumb" else .62
            v = norm(v * (1 - q) + tgt * q); L = np.linalg.norm(b - a) * (2.35 if f != "thumb" else 1.70)
            n = "%s_0%d_%s" % (f, k, c); O[n] = (a, b); N[n] = (p, p + v * L); A[n], _ = affine(O[n], N[n], 1.40 if f != "thumb" else 1.28, R); p = p + v * L
for b in O:
    k = b[:-2] if b[-2:] in ("_l", "_r") else b
    if b not in A: A[b], _ = affine(O[b], N[b], THICK[k])

# --- weights: redistribute the axial chain to 5 spine + 2 neck bones --------------------
bones = sn + [b for b in O if b[-2:] in ("_l", "_r")]; bi = {b: i for i, b in enumerate(bones)}
WN = np.zeros((len(V), len(bones)))
ax = W[:, [bn.index(b) for b in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head")]].sum(1)
cz = [(osp[a][2] + osp[b][2]) / 2 for a, b in zip(sn[:-1], sn[1:])] + [.83]; z = V[:, 2]
for i in range(9):
    w = np.ones(len(V))
    if i > 0: w = np.minimum(w, smooth(cz[i - 1], cz[i], z))
    if i < 8: w = np.minimum(w, 1 - smooth(cz[i], cz[i + 1], z))
    WN[:, i] = w * ax
for b in bn:
    if b in bi and b[-2:] in ("_l", "_r"): WN[:, bi[b]] = W[:, bn.index(b)]
WN /= np.maximum(WN.sum(1, keepdims=True), 1e-9)
H = np.concatenate([V, np.ones((len(V), 1))], 1)
V2 = sum(WN[:, bi[b]][:, None] * (H @ A[b].T)[:, :3] for b in bones)
for c in "lr":                     # bony shoulder head, then the upper arm tapers to a stick; elbow and wrist stay knobbly
    for b, prof in (("upperarm_", ([0, .10, .32, .7, 1], [.92, .98, .96, .92, .96])), ("lowerarm_", ([0, .10, .28, .60, .88, 1], [.98, 1.03, 1.02, .90, .90, .98]))):
        a, e = N[b + c]; ax_ = norm(e - a); L = np.linalg.norm(e - a); r = V2 - a; tt = np.clip(r @ ax_ / L, 0, 1); w = WN[:, bi[b + c]]
        rad = r - (r @ ax_)[:, None] * ax_; V2 += rad * ((np.interp(tt, *prof) - 1) * w)[:, None]

# --- drop the donor head (its own UV islands), keep everything below the neck loop --------
par = np.arange(len(d["VT"]))
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for f in FT:
    r = find(f[0])
    for t in f[1:]: par[find(t)] = r
root = np.array([find(t) for t in FT[:, 0]]); fc = V[F].mean(1)
headish = np.zeros(len(F), bool)
for r in np.unique(root):
    if fc[root == r][:, 2].mean() > .6: headish |= root == r
headish |= (fc[:, 2] > .655) & (np.abs(fc[:, 0]) < .12)
Fb = F[~headish]; FTb = FT[~headish]
loops, be = boundary_loops(Fb); loop = max(loops, key=len); L0 = np.array(loop); nL = len(L0)
print("kept", len(Fb), "loops", [len(l) for l in loops], "neck loop", nL, V2[L0].mean(0))

# --- egg ---------------------------------------------------------------------------------
EC = np.array([-.008, -.446, 2.106]) + UP; eR = (.103, .114); eH = .161; eK = .20
tilt = euler(10, -3, 3); ez, ex = tilt @ [0, 0, 1.], tilt @ [1., 0, 0]; ey = np.cross(ez, ex)   # wide end up/back, point down/forward
def egg_radius(D):
    dz, dx, dy = D @ ez, D @ ex, D @ ey; lo, hi = np.zeros(len(D)), np.full(len(D), .4)
    for _ in range(40):
        r = (lo + hi) / 2; t = r * dz / eH; g = np.maximum(1 + eK * t - .10 * t * t, .2)
        f = (r * dx / (eR[0] * g)) ** 2 + (r * dy / (eR[1] * g)) ** 2 + t * t
        hi = np.where(f > 1, r, hi); lo = np.where(f > 1, lo, r)
    return (lo + hi) / 2
# --- loft ----------------------------------------------------------------------------------
P0 = V2[L0]; c0 = P0.mean(0); att = norm(np.array([.0, .93, -.36]))      # neck enters at the back, below the middle
ctrl = np.array([c0, c0 + [0, -.060, .030], SP["neck_02"] + [0, .01, -.002], EC + att * .085])
def bez(t): t = np.atleast_1d(t)[:, None]; return (1 - t) ** 3 * ctrl[0] + 3 * (1 - t) ** 2 * t * ctrl[1] + 3 * (1 - t) * t * t * ctrl[2] + t ** 3 * ctrl[3]
nr = 14; ts = np.linspace(0, 1, nr + 1); C = bez(ts); Tn = norm(np.gradient(bez(np.linspace(0, 1, 901)), axis=0))[(ts * 900).astype(int)]
nrm0 = np.linalg.svd(P0 - c0)[2][2]; nrm0 *= np.sign(nrm0 @ Tn[0])
def frame(t): x = norm(np.array([1., 0, 0]) - t * t[0]); return x, np.cross(t, x)
x0, y0 = frame(nrm0); q = P0 - c0; phi = np.arctan2(q @ y0, q @ x0); rad0 = np.hypot(q @ x0, q @ y0); off0 = q @ nrm0
# even out the azimuths gradually so the egg gets regular meridians
order = np.sign(np.sum(np.angle(np.exp(1j * (np.roll(phi, -1) - phi))))); k0 = 0
even = phi[0] + order * np.arange(nL) * 2 * np.pi / nL; even += np.angle(np.mean(np.exp(1j * (phi - even))))
dphi = np.angle(np.exp(1j * (even - phi)))
rings = [P0]
for i in range(1, nr + 1):
    t = ts[i]; x, y = frame(Tn[i]); ph = phi + dphi * smooth(0, .8, t)
    rx = np.interp(t, [0, .18, .40, .72, 1], [.142, .112, .076, .054, .052]); ry = np.interp(t, [0, .18, .40, .72, 1], [.122, .100, .074, .055, .058])
    r = 1 / np.sqrt((np.cos(ph) / rx) ** 2 + (np.sin(ph) / ry) ** 2); w = 1 - smooth(0, .42, t); r = r * (1 - w) + rad0 * w * (1 - .25 * t)
    rings.append(C[i] + r[:, None] * (np.cos(ph)[:, None] * x + np.sin(ph)[:, None] * y) + (w * off0)[:, None] * Tn[i])
fw = -att; x, y = frame(fw); ph = phi + dphi; nh = 10
for i in range(1, nh + 1):
    th = np.radians(np.interp(i, [1, nh], [40, 140])); D = -np.cos(th) * fw + np.sin(th) * (np.cos(ph)[:, None] * x + np.sin(ph)[:, None] * y)
    rings.append(EC + D * egg_radius(D)[:, None])
verts = [V2]; base = len(V2); ids = [L0]; Fl = []; k = np.arange(nL); k2 = (k + 1) % nL
for i in range(1, len(rings)): ids.append(np.arange(base, base + nL)); verts.append(rings[i]); base += nL
for a, b in zip(ids[:-1], ids[1:]): Fl.append(np.stack([a[k2], a[k], b[k], b[k2]], 1))
# grid cap: no pole on the face
ga = nL // 4; gb = nL // 2 - ga; j0 = int(np.argmin(np.abs(np.angle(np.exp(1j * (ph - np.radians(45)))))))
ring = np.roll(ids[-1], -j0); RP = np.roll(rings[-1], -j0, 0); g = -np.ones((ga + 1, gb + 1), int); gp = np.zeros((ga + 1, gb + 1, 3))
seq = [(i, 0) for i in range(ga)] + [(ga, j) for j in range(gb)] + [(ga - i, gb) for i in range(ga)] + [(0, gb - j) for j in range(gb)]
for q_, (i, j) in enumerate(seq): g[i, j] = ring[q_]; gp[i, j] = RP[q_]
for i in range(1, ga):
    for j in range(1, gb):
        u, v = i / ga, j / gb
        p = (1 - u) * gp[0, j] + u * gp[ga, j] + (1 - v) * gp[i, 0] + v * gp[i, gb] - ((1 - u) * (1 - v) * gp[0, 0] + u * (1 - v) * gp[ga, 0] + (1 - u) * v * gp[0, gb] + u * v * gp[ga, gb])
        dd = norm(p - EC); verts.append((EC + dd * egg_radius(dd[None])[0])[None]); g[i, j] = base; base += 1
gf = np.array([[g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]] for i in range(ga) for j in range(gb)])
VA = np.concatenate(verts)
halfedges = lambda ff: {(int(f[k]), int(f[(k + 1) % 4])) for f in ff for k in range(4)}
bs = {(int(a), int(b)) for a, b in be}
if halfedges(Fl[0]) & bs: Fl = [f[:, ::-1] for f in Fl]
if halfedges(gf) & halfedges(Fl[-1]): gf = gf[:, ::-1]
FL = np.concatenate(Fl); Fall = np.concatenate([Fb, FL, gf]); nB = len(Fb)
# loft weights
WA = np.zeros((len(VA), len(bones))); WA[:len(V2)] = WN; lo = len(V2); nk = np.arange(lo, lo + nL * nr); t = np.repeat(ts[1:], nL)
w1 = 1 - smooth(.30, .62, t); wh = smooth(.70, 1.02, t); s5 = w1 * (1 - smooth(0, .22, t)) * .5
WA[nk, bi["spine_05"]] = s5; WA[nk, bi["neck_01"]] = w1 - s5; WA[nk, bi["neck_02"]] = np.clip(1 - w1 - wh, 0, 1); WA[nk, bi["head"]] = wh
WA[lo + nL * nr:, bi["head"]] = 1; WA /= np.maximum(WA.sum(1, keepdims=True), 1e-9)
m = np.zeros(len(VA))
for i, v in ((0, .95), (1, 1.), (2, .9), (3, .7), (4, .4), (nr - 1, .6), (nr, 1), (nr + 1, 1), (nr + 2, .6), (nr + 3, .2)): m[ids[i]] = v
rn = np.linalg.norm(VA[:len(V2)] - c0, axis=1); m[:len(V2)] = np.maximum(m[:len(V2)], .95 * (1 - smooth(.10, .20, rn)) * (V2[:, 2] > 1.78))     # no step between neck and shoulder
for i in range(5, 9): m[ids[i]] = np.maximum(m[ids[i]], [.4, .3, .2, .1][i - 5])
VA = laplace(VA, Fall, 34, .6, m)
VA, Fall, used, WA = compact(VA, Fall, WA)
sel = np.clip(WA[:, :6].sum(1) + sum(WA[:, bi[b + c]] for c in "lr" for b in ("clavicle_", "upperarm_")), 0, 1)
VA = laplace(VA, Fall, 2, .35, sel); WA = laplace(WA, Fall, 2, .5)
g0 = VA[:, 2].min(); VA[:, 2] -= g0
print("height", VA[:, 2].max(), "verts", len(VA), "quads", len(Fall))

# --- seams + unwrap (region cuts, donor seams, one throat seam for neck/head) ---------------
me = bpy.data.meshes.new("cage"); me.from_pydata(VA.tolist(), [], Fall.tolist()); me.update()
ob = bpy.data.objects.new("cage", me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
def region(b):
    s = b[:-2]
    return 1 if s in ("upperarm", "lowerarm") else 2 if s in ("thigh", "calf") else 4 if s in ("foot", "ball") else 3 if s == "hand" or s[-3:-1] == "_0" else 0
reg = np.array([region(b) for b in bones])[WA.argmax(1)]; fr = np.round(np.median(reg[Fall], axis=1)).astype(int)
nbm = {}
for fi, f in enumerate(Fall):
    for k in range(4): nbm.setdefault((min(f[k], f[(k + 1) % 4]), max(f[k], f[(k + 1) % 4])), []).append(fi)
nbp = np.array([v for v in nbm.values() if len(v) == 2])
for _ in range(12):                # majority filter so region cuts are clean
    cn = np.zeros((len(Fall), 5)); cn[np.arange(len(Fall)), fr] += 1.5
    np.add.at(cn, (nbp[:, 0], fr[nbp[:, 1]]), 1); np.add.at(cn, (nbp[:, 1], fr[nbp[:, 0]]), 1); fr = cn.argmax(1)
ek = {}
for fi, f in enumerate(Fall):
    for k in range(4):
        a, b = int(f[k]), int(f[(k + 1) % 4]); ta, tb = (FTb[fi, k], FTb[fi, (k + 1) % 4]) if fi < nB else (0, 0)
        ek.setdefault((min(a, b), max(a, b)), []).append((fi, (ta, tb) if a < b else (tb, ta)))
seam = {}
for e, fs in ek.items():
    if len(fs) < 2: seam[e] = True; continue
    (f1, t1), (f2, t2) = fs; b1, b2 = f1 < nB, f2 < nB
    seam[e] = (t1 != t2 or fr[f1] != fr[f2]) if b1 and b2 else b1 != b2
def islands():
    adj = [[] for _ in Fall]
    for e, fs in ek.items():
        if len(fs) == 2 and not seam[e]: adj[fs[0][0]].append(fs[1][0]); adj[fs[1][0]].append(fs[0][0])
    isl = -np.ones(len(Fall), int); ni = 0
    for i in range(len(Fall)):
        if isl[i] >= 0: continue
        st = [i]; isl[i] = ni
        while st:
            for y_ in adj[st.pop()]:
                if isl[y_] < 0: isl[y_] = ni; st.append(y_)
        ni += 1
    return isl, ni
for _ in range(4):                 # dissolve crumbs into the neighbour they share most edges with
    isl, ni = islands(); size = np.bincount(isl); best = {}
    for e, fs in ek.items():
        if len(fs) == 2 and seam[e]:
            a, b = isl[fs[0][0]], isl[fs[1][0]]
            for p_, q_ in ((a, b), (b, a)):
                if size[p_] < 60 and size[q_] > size[p_]: best.setdefault(p_, {}).setdefault(q_, []).append(e)
    if not best: break
    for p_, o in best.items():
        for e in o[max(o, key=lambda q: len(o[q]))]: seam[e] = False
xa, ya = frame(Tn[4]); th = np.arctan2(ya @ [0, 0, -1.], xa @ [0, 0, -1.]); kth = int(np.argmin(np.abs(np.angle(np.exp(1j * (ph - th))))))
idn = [np.searchsorted(used, i) for i in ids]
for a, b in zip(idn[:-5], idn[1:-4]): seam[(int(min(a[kth], b[kth])), int(max(a[kth], b[kth])))] = True
rim = idn[nr + 6]           # the face half of the egg is its own island: one piece, even texel density
for a, b in zip(rim, np.roll(rim, -1)): seam[(int(min(a, b)), int(max(a, b)))] = True
for ed in me.edges: a, b = ed.vertices; ed.use_seam = bool(seam[(min(a, b), max(a, b))])
me.uv_layers.new(name="UVMap"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.004); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); UV = uv.reshape(-1, 4, 2).copy()
isl, ni = islands()
for k in range(ni):       # texel budget: head/neck and hands up, gown-covered legs down
    m = isl == k; r = np.bincount(fr[m], minlength=5).argmax(); hd = WA[Fall[m]].mean((0, 1))[bi["head"]]; s = 2.1 if hd > .95 else 1.5 if hd > .25 else {2: .45, 3: 1.45, 4: .8}.get(r, 1.0)
    UV[m] = (UV[m] - UV[m].mean((0, 1))) * s; print("island", k, m.sum(), "region", r, "scale", s)
UV = pack(UV, isl, ni); print('uv range', UV.min((0, 1)), UV.max((0, 1)))
jh = np.array([N[b][0] for b in bones]); jt = np.array([N[b][1] for b in bones]); jh[:, 2] -= g0; jt[:, 2] -= g0; EC[2] -= g0
np.savez(cache("wit_cage.npz"), V=VA, F=Fall, UV=UV, W=WA, bones=np.array(bones), loft=np.arange(len(Fall)) >= nB, jh=jh, jt=jt, egg=np.stack([EC, ex, ey, ez]))
