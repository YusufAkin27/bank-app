"""ARAS step 4: textures T_Ply_*, SK_PlayerBody / SK_PlayerArms FBX and manifest. usage: step13_ply_export.py [tex [RES]] [mesh]"""
import sys
from texbake import *
from rig import *
from step06_wit_export import manifest, bounds, fresh, OUT
D = np.load(cache("ply_parts.npz"), allow_pickle=True); PARTS = list(D["parts"]); MATS = [str(m) for m in D["mats"]]; bones = [str(b) for b in D["bones"]]; JH = dict(zip(bones, D["jh"])); JT = dict(zip(bones, D["jt"]))
def join(names):
    V, T, U, m, W, pid, o = [], [], [], [], [], [], 0
    for i, p in enumerate(PARTS):
        if names(p["name"]): V.append(p["V"]); T.append(p["T"] + o); U.append(p["U"]); m.append(np.full(len(p["T"]), p["mat"])); W.append(p["W"]); pid.append(np.full(len(p["T"]), i)); o += len(p["V"])
    return tuple(map(np.concatenate, (V, T, U, m, W, pid)))
def ply_rig():
    allb = ["root"] + bones + ["jaw"]; jh = [np.zeros(3)] + list(D["jh"]) + [JH["head"] + [0, -.040, .010]]; jt = [np.array([0, 0, .12])] + list(D["jt"]) + [JH["head"] + [0, -.105, -.025]]; return Rig(allb, jh, jt)
isbody = lambda n: not n.startswith("hand_"); isarms = lambda n: n.startswith(("sleeve", "hand_"))
def atlas(mat, RES, skip=()):
    V, T, U, m, W, pid = join(lambda n: PARTS[[p["name"] for p in PARTS].index(n)]["mat"] == mat and not n.startswith("handlo")); av, at, *_ = join(isbody); A = Atlas(V, T, U, RES, (av, at)); A.pid = pid[A.t]; hv, ht, hu, o = [], [], [], 0
    for p in PARTS:
        if p["mat"] == mat and not p["name"].startswith("handlo"): hv.append(p["hV"]); ht.append(p["hT"] + o); hu.append(p["hU"]); o += len(p["hV"])
    hv, ht, hu = map(np.concatenate, (hv, ht, hu)); t, b = raster(hu, RES); t, b = t[A.mask], b[A.mask]; ok = t >= 0; hn = vnormals(hv, ht); A.hN = A.N.copy(); A.hN[ok] = norm(interp(hn, ht, t[ok], b[ok])); fl = (A.hN * A.N).sum(1) < .2; A.hN[fl] = A.N[fl]
    cv = laplace(hv, ht, 8, .5); c = ((hv - cv) * hn).sum(1); A.cav = np.zeros(len(A.P)); A.cav[ok] = interp(c, ht, t[ok], b[ok]); A.cav = np.clip(A.cav / .0022, -1, 1); A.isp = lambda *n: np.isin(A.pid, [i for i, p in enumerate(PARTS) if p["name"].startswith(n)]); k = np.arange(RES * RES)[A.mask]; A.uv = np.stack([(k % RES + .5) / RES, 1 - (k // RES + .5) / RES], 1)
    A.r = np.array([[p["U"].reshape(-1, 2).min(0), p["U"].reshape(-1, 2).max(0)] for p in PARTS]); r = A.r[A.pid]; A.l = (A.uv - r[:, 0]) / (r[:, 1] - r[:, 0]); return A
def drops(P, N, dens=90, seed=0):
    """standing rain beads: height field and mask"""
    f = cell(P + seed * .17, dens, "cell"); keep = (vnoise(P, dens * .8, 300 + seed) > .34 - .22 * N[:, 2]) & (vnoise(P, 16, 310 + seed) > -.05 - .3 * N[:, 2]); r = .30; return np.where(keep, np.sqrt(np.clip(1 - (f / r) ** 2, 0, 1)), 0)

def jacket(RES):
    A = atlas(0, RES); P, N = A.P, A.hN; z = P[:, 2]; zipm = A.isp("zip"); n1, n2, n3 = fbm(P, 5, 3, 201), fbm(P, 24, 4, 202), fbm(P, 95, 3, 203); u, v = A.l[:, 0], A.l[:, 1]; sl, to = A.isp("sleeve"), A.isp("torso")
    c = np.tile([.185, .125, .106], (len(P), 1)); c = mix(c, [.225, .152, .124], smooth(-.1, 1, n1 + .25 * n2) * .6); c = mix(c, [.135, .094, .083], smooth(.05, 1, -n1 + .2 * n2) * .6)
    wear = smooth(.30, 1, A.cav + .20 * n2 + .06 * n3); c = mix(c, [.335, .232, .180], wear * .50); c = mix(c, [.080, .058, .052], smooth(.1, 1, -A.cav) * .65)
    # seams: yoke, waist band, cuffs, sleeve seam, all with double stitching
    yoke = 1.372 - .02 * (P[:, 0] / np.maximum(np.hypot(P[:, 0], P[:, 1]), 1e-6)) ** 2; sd = np.full(len(P), 9.); sd = np.where(to, np.minimum(np.abs(z - yoke), np.abs(z - 1.0125)), sd); vc, L_ = np.zeros(len(PARTS)), np.ones(len(PARTS)); ve = np.zeros(len(PARTS))
    for i_, p in enumerate(PARTS):          # cuff seam and cuff edge in the unwrapped sleeve (112 rings of 56 points)
        if p["name"].startswith("sleeve"):
            vv = np.zeros(len(p["hV"])); vv[p["hT"].ravel()] = p["hU"].reshape(-1, 2)[:, 1]; y0, y1 = p["hU"][..., 1].min(), p["hU"][..., 1].max(); G_ = p["hV"][:112 * 56].reshape(112, 56, 3); vc[i_] = (vv[100 * 56:102 * 56].mean() - y0) / (y1 - y0); ve[i_] = (vv[111 * 56:112 * 56].mean() - y0) / (y1 - y0); L_[i_] = np.linalg.norm(np.diff(G_, axis=0), axis=2).mean(1).sum() / ve[i_]
    sd = np.where(sl, np.minimum(np.abs(v - vc[A.pid]) * L_[A.pid], np.abs(v - ve[A.pid]) * L_[A.pid] + .0012), sd); al = np.where(to, P[:, 0] + P[:, 1], u * .33)
    seam = np.exp(-(sd / .0016) ** 2); st = np.exp(-((sd - .0052) / .0007) ** 2) * (np.sin(al * 2 * np.pi / .0055) > -.35); c = mix(c, [.055, .040, .036], seam * .8); c = mix(c, [.40, .29, .20], st * .75)
    scr = smooth(.80, .95, 1 - np.abs(fbm(P * [1, 1, .35], 34, 2, 205)) * 3) * (vnoise(P, 14, 206) > .15); c = mix(c, [.40, .29, .23], scr * .28); c *= (1 + .06 * n3)[:, None]
    up = N[:, 2]; wet = np.clip(.45 + .40 * up + .22 * fbm(P * [1, 1, .4], 6, 2, 207), 0, 1); d1, d2 = drops(P, N, 125, 1), drops(P, N, 230, 2); dm = np.maximum(d1, d2) > .05; rough = .46 - .10 * wet + .015 * n2 - .04 * wear + .08 * seam; rough = np.where(dm, .16, np.clip(rough, .20, .72)); c *= (1 - .18 * wet)[:, None]
    metal = np.zeros(len(P)); tooth = zipm & (u < .52) & (u > .08); tape = zipm & ~tooth; tz = np.sin(v * .52 * 2 * np.pi / .0036) > -.1; c[tooth] = np.where(tz[tooth, None], [.62, .55, .42], [.10, .08, .06]); metal[tooth & tz] = 1; rough[tooth] = .34; c[tape & (u < .75)] *= .8
    def micro(X):
        h = -.00009 * (1 - smooth(0, .26, cell(X, 380))) + .00010 * fbm(X, 22, 2, 210); s = np.where(to, np.minimum(np.abs(X[:, 2] - yoke), np.abs(X[:, 2] - 1.0125)), sd); h -= .0011 * np.exp(-(s / .0018) ** 2) - .0005 * np.exp(-((s - .0052) / .0009) ** 2) * st
        h += .0007 * drops(X, N, 125, 1) + .00035 * drops(X, N, 230, 2); return np.where(zipm, np.where(tooth, .0010 * np.sin((X[:, 2]) * 2 * np.pi / .0036), 0), h)
    A.write("T_Ply_Jacket", c, rough, micro, N, metal, 1 - .35 * smooth(.1, 1, -A.cav))

def lower(RES):
    A = atlas(1, RES); P, N = A.P, A.hN; z = P[:, 2]; je, bt, la = A.isp("jeans"), A.isp("boot", "shaft"), A.isp("laces"); n1, n2, n3 = fbm(P, 5, 3, 221), fbm(P, 20, 4, 222), fbm(P, 85, 3, 223); u, v = A.l[:, 0], A.l[:, 1]; s, t = u * .52, v * .95
    c = np.tile([.215, .222, .240], (len(P), 1)); front = smooth(0, -.7, N[:, 1]); fade = front * np.exp(-((z - .74) / .20) ** 2) * .8 + front * np.exp(-((z - .50) / .08) ** 2) * .5; c = mix(c, [.375, .380, .395], fade * (.6 + .4 * n2)); c = mix(c, [.33, .335, .35], smooth(.2, 1, A.cav) * .55); c = mix(c, [.11, .112, .122], smooth(.05, 1, -A.cav) * .6); c = mix(c, [.13, .133, .145], smooth(.2, 1, -n1) * .5)
    lx = np.minimum(np.abs(u - 0), np.abs(u - 1)) * .52; sd = np.minimum(lx, np.abs(u - .5) * .52); sm = np.exp(-(sd / .0018) ** 2) + np.exp(-(np.abs(z - 1.008) / .0018) ** 2); st = np.exp(-((sd - .006) / .0008) ** 2) * (np.sin(t * 2 * np.pi / .005) > -.3); c = mix(c, [.10, .10, .11], np.minimum(sm, 1) * .5); c = mix(c, [.36, .33, .28], st * .5)
    mud = smooth(.42, .10, z) * (.45 + .6 * smooth(-.4, .7, n2)); c = mix(c, [.205, .175, .140], mud * .5); wet = smooth(.55, .15, z + .12 * n2) * .8 + .2 * smooth(.2, .9, n1); c *= (1 - .28 * wet)[:, None]; twill = np.sin((s + t) * 2 * np.pi / .0028); c *= (1 + .09 * twill + .06 * n3)[:, None]; rough = .90 - .26 * wet
    b = np.tile([.250, .185, .140], (len(P), 1)); b = mix(b, [.355, .270, .205], smooth(.1, 1, n2 + .7 * A.cav) * .6); b = mix(b, [.125, .095, .080], smooth(.05, 1, -n1 - .5 * A.cav) * .7); sole = bt & (z < .0372) & A.isp("boot"); b[sole] = mix(np.tile([.105, .098, .092], (sole.sum(), 1)), [.24, .205, .165], smooth(-.3, .7, n2[sole]) * .55); b = mix(b, [.265, .225, .175], smooth(.075, .02, z) * smooth(-.4, .6, n2) * .55); br = np.clip(.52 + .16 * n2 - .12 * smooth(.3, 1, n1), .28, .8); br = np.where(sole, .74, br)
    c = np.where(bt[:, None], b, c); rough = np.where(bt, br, rough); c[la] = (np.array([.36, .29, .20]) * (1 + .25 * np.sin(v[la] * 220)[:, None])); rough[la] = .85
    def micro(X):
        dz = X[:, 2] - z; h = .00014 * np.sin((s + t + dz) * 2 * np.pi / .0028) + .0005 * fbm(X, 55, 3, 230) - .0010 * np.exp(-(sd / .002) ** 2) + .0010 * np.sin(z * 2 * np.pi / .010 + 3 * n2) * np.exp(-((sd - .005) / .005) ** 2) * .5
        hb = -.00035 * (1 - smooth(0, .24, cell(X, 200))) + .0005 * fbm(X, 45, 3, 231); return np.where(je, h, np.where(sole, .0005 * fbm(X, 90, 2, 232), hb))
    A.write("T_Ply_Lower", c, rough, micro, N, None, 1 - .35 * smooth(.1, 1, -A.cav))

def gear(RES):
    A = atlas(2, RES); P, N = A.P, A.hN; sw, bk = A.isp("sweater"), A.isp("buckle"); n1, n2, n3 = fbm(P, 7, 3, 241), fbm(P, 26, 4, 242), fbm(P, 90, 3, 243); u, v = A.l[:, 0], A.l[:, 1]; a_, b_ = u * .95, v * .72; k = 2 * np.pi / .0095; col = np.abs(np.sin(a_ * k / 2)); knit = col * (.6 + .4 * np.sin(b_ * 2 * np.pi / .0062 + np.pi * (np.sin(a_ * k) > 0))); rib = P[:, 2] > 1.54
    c = np.tile([.170, .176, .186], (len(P), 1)) * (.62 + .6 * knit)[:, None] * (1 + .10 * n3 + .10 * n1)[:, None]; g = np.tile([.330, .285, .205], (len(P), 1)); g = mix(g, [.43, .38, .285], smooth(.1, 1, n2 + .5 * A.cav) * .55); g = mix(g, [.185, .155, .110], smooth(0, 1, -n1 + .4 * n2) * .75); edge = np.minimum(np.minimum(u % 1, 1 - u % 1), np.minimum(v, 1 - v)); st = np.exp(-((edge - .05) / .006) ** 2) * (np.sin((u + v) * 260) > -.2); g = mix(g, [.50, .44, .33], st * .6); g *= (1 + .10 * np.sin(u * 900) * np.sin(v * 900) + .06 * n3)[:, None]
    c = np.where(sw[:, None], c, g); rough = np.where(sw, .95, .82 - .18 * smooth(0, .8, n1)); m = np.zeros(len(P)); c[bk] = np.array([.42, .36, .26]) * (1 + .2 * n2[bk, None]); m[bk] = 1; rough[bk] = .45
    hx = norm(np.cross([0, 0, 1.], N))
    def micro(X):
        d = X - P; a2 = a_ + (d * hx).sum(1); b2 = b_ + d[:, 2]; kn = np.abs(np.sin(a2 * k / 2)) * (.6 + .4 * np.sin(b2 * 2 * np.pi / .0062 + np.pi * (np.sin(a2 * k) > 0))); return np.where(sw, .0011 * kn + np.where(rib, .0012 * np.abs(np.sin(a2 * k / 4)), 0), np.where(bk, 0, .00022 * np.sin(X[:, 0] * 3500) * np.sin(X[:, 2] * 3500) + .0006 * fbm(X, 60, 3, 250)))
    A.write("T_Ply_Gear", c, rough, micro, N, m)

def hands(RES):
    A = atlas(3, RES); P, N = A.P, A.hN; n1, n2, n3 = fbm(P, 16, 3, 261), fbm(P, 60, 4, 262), fbm(P, 210, 3, 263); c = np.tile([.640, .530, .465], (len(P), 1)); c = mix(c, [.555, .425, .375], smooth(-.1, .9, n1 + .4 * n2) * .55); c = mix(c, [.705, .610, .545], smooth(0, 1, -n1 + .4 * n2) * .45); kn = np.zeros(len(P)); crease = np.zeros(len(P)); nail = np.zeros(len(P)); tip = np.zeros(len(P)); vein = np.zeros(len(P)); dorsal = np.zeros(len(P)); JN = []
    for sd, s in ((1, "l"), (-1, "r")):
        J = lambda b: JH[b + "_" + s]; lat = norm(J("index_01") - J("pinky_01")); mid = norm(J("middle_01") - J("hand")); dor = np.cross(mid, lat); dor *= np.sign(dor[0]) * sd; on = P[:, 0] * sd > 0; dorsal = np.where(on, smooth(.05, .6, N @ dor), dorsal)
        for f in ("thumb", "index", "middle", "ring", "pinky"):
            ax = norm(JT[f + "_03_" + s] - J(f + "_03")); dn = dor if f != "thumb" else norm(np.cross(ax, lat) * .3 + lat * .7 + dor * .35); dn = norm(dn - ax * (dn @ ax)); r = P - JT[f + "_03_" + s]; al = r @ ax; near = np.linalg.norm(r, axis=1) < .022; sidew = np.abs(r @ np.cross(ax, dn)); nail = np.maximum(nail, near * smooth(.55, .72, N @ dn) * smooth(-.0145, -.0130, al) * smooth(.0075, .0064, sidew) * smooth(.004, .001, al)); tip = np.maximum(tip, np.exp(-(np.linalg.norm(r, axis=1) / .013) ** 2))
            for k in (1, 2, 3): kn = np.maximum(kn, np.exp(-(np.linalg.norm(P - J("%s_0%d" % (f, k)) - dor * .006, axis=1) / (.013 if k == 1 else .009)) ** 2)); JN.append((J("%s_0%d" % (f, k)), norm(JT["%s_0%d_%s" % (f, k, s)] - J("%s_0%d" % (f, k))), k))
        for q0, q1, w_ in ((.10, .55, .0016), (.45, .30, .0014), (.75, .85, .0013)):
            a, b = J("hand") + lat * (.022 - .044 * q0), J("index_01") * (1 - q1) + J("pinky_01") * q1; t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), -.5, .9); w = np.cross(norm(b - a), dor); vein = np.maximum(vein, on * np.exp(-(((P - a - (b - a) * t[:, None]) @ w + .003 * np.sin(t * 7 + q0 * 9)) / w_) ** 2) * smooth(-.5, -.3, t) * smooth(.9, .7, t) * dorsal)
    c = mix(c, [.575, .390, .345], np.clip(kn * .55 + tip * .45, 0, .8)); c = mix(c, [.52, .455, .455], vein * .35); c = mix(c, [.735, .620, .560], nail * .75); c = mix(c, [.22, .16, .125], np.clip(nail * (.25 + .75 * smooth(.62, .95, tip)) * .62 + .16 * smooth(.2, 1, n1 - .3 * dorsal), 0, .62)); fr = (cell(P, 330, "cell") < .16) & (vnoise(P, 90, 266) > .15); c = mix(c, [.47, .30, .23], fr * .30 * dorsal); c *= (1 + .035 * n3)[:, None]; hair = smooth(.86, .97, 1 - np.abs(np.sin((P @ np.array([310., 90, 140])) + 5 * n2)) * 1.0) * (vnoise(P, 260, 268) > .1) * dorsal * smooth(.90, 1.0, P[:, 2]); c = mix(c, [.16, .11, .085], hair * .35)
    wet = smooth(-.25, .7, n1 + .3 * n2 + .1); rough = np.clip(.47 - .19 * wet + .04 * n2, .22, .60); rough = np.where(nail > .5, .30, rough)
    def micro(X):
        h = -.00016 * (1 - smooth(0, .28, cell(X, 520))) - .00009 * (1 - smooth(0, .22, cell(X, 230))) + .00022 * fbm(X, 170, 2, 270) + .0009 * vein
        for j, ax, k in JN: d = X - j; t = d @ ax; r = np.linalg.norm(d - t[:, None] * ax, axis=1); h -= (.00028 if k > 1 else .00012) * np.exp(-(t / .0065) ** 2) * (.5 + .5 * np.cos(t * 2 * np.pi / .0022 + 40 * r)) * (r < .016)
        return h * (1 - .85 * nail) + .0009 * nail
    A.write("T_Ply_Hands", c, rough, micro, N, None)

def mesh(name, sel, status, note):
    V, T, U, m, W, _ = join(sel); g = ply_rig(); W2 = np.concatenate([np.zeros((len(V), 1)), W, np.zeros((len(V), 1))], 1); used = sorted(set(m.tolist())); fresh(); ao = build_armature(g); mm = np.searchsorted(used, m); slots = [MATS[k] for k in used]
    o = make_mesh(name, V, T, U, mm, slots, W2, ["root"] + bones + ["jaw"], ao); fbx("%s/%s.fbx" % (OUT, name), [ao, o]); manifest("meshes_characters", {name: dict(file="Meshes/Characters/%s.fbx" % name, type="skeletal", folder="Player", category="Characters", skeleton="SK_PlayerBody", bounds_cm=bounds(V), nanite=False, collision="none", slots=slots, physics=False, mass_kg=0, status=status, note=note, triangles=int(len(T)), bones=len(g.order))}); print(name, len(T), "tris", bounds(V))
def materials():
    M = {}
    for k, t, ms in (("MI_Ply_Jacket", "Jacket", "M_Surface"), ("MI_Ply_Lower", "Lower", "M_Cloth"), ("MI_Ply_Gear", "Gear", "M_Cloth"), ("MI_Ply_Skin", "Hands", "M_Skin")): M[k] = dict(master=ms, textures={q: "T_Ply_%s_%s" % (t, q) for q in ("BC", "N", "ORM")}, scalars=dict(Tiling=1, UseORM=1, RoughnessScale=1, NormalStrength=1, **(dict(VeinStrength=0, SkinWet=.25, PoreStrength=.2) if ms == "M_Skin" else {})), vectors=dict(Tint=[1, 1, 1]), surface="Tile")
    manifest("materials_characters", M)
if __name__ == "__main__":
    a = sys.argv[1:] or ["tex", "2048", "mesh"]
    if "tex" in a: R = next((int(x) for x in a if x.isdigit()), 2048); only = [x for x in a if x in ("jacket", "lower", "gear", "hands")]; [globals()[k](R) for k in (only or ("jacket", "lower", "gear", "hands"))]
    if "mesh" in a: mesh("SK_PlayerBody", isbody, "final", "headless; head is SK_PlayerHead"); mesh("SK_PlayerArms", isarms, "final", "first person: jacket sleeves and hands, same origin and skeleton as the body"); materials()
