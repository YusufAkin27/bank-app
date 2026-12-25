"""TANIK step 5: T_Wit_Skin_* and T_Wit_Cloth_* (BC, N DirectX, ORM). All patterns are evaluated in 3D per texel. """
import sys
from chlib import *
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter
TEX_OUT = os.environ.get('BS_CHAR_TEX', TEX_OUT)
RES = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
S = np.load(cache("wit_sculpt.npz")); L = np.load(cache("wit_low.npz")); HC = np.load(cache("wit_hi_cloth.npz"))
bones = [str(b) for b in S["bones"]]; bi = {b: i for i, b in enumerate(bones)}; JH = {b: S["jh"][i] for b, i in bi.items()}; JT = {b: S["jt"][i] for b, i in bi.items()}

# ---- tileable volumes for the expensive cell noises
def volume(kind, n=128, cells=16):
    p = cache("vol_%s_%d.npy" % (kind, n))
    if os.path.exists(p): return np.load(p)
    G = np.random.RandomState(5).rand(cells, cells, cells, 3).astype(np.float32); g = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing="ij"), -1).reshape(-1, 3).astype(np.float32) * cells / n
    I = np.floor(g).astype(int); f = g - I; f1 = np.full(len(g), 9., np.float32); f2 = f1.copy()
    for o in np.stack(np.meshgrid(*[(-1, 0, 1)] * 3, indexing="ij"), -1).reshape(-1, 3):
        c = (I + o) % cells; d = np.linalg.norm(G[c[:, 0], c[:, 1], c[:, 2]] + o - f, axis=1); f2 = np.where(d < f1, f1, np.minimum(f2, d)); f1 = np.minimum(f1, d)
    v = (f2 - f1 if kind == "crack" else f1).reshape(n, n, n).astype(np.float32); np.save(p, v); return v
VC, VF = volume("crack"), volume("cell")
def cell(P, freq, V=VC):
    return map_coordinates(V, ((np.asarray(P) * freq / 16 * 128) % 128).T, order=1, mode="grid-wrap", prefilter=False)

def low_tbn(mat):
    """tangent frame of the exported mesh for one material, from Blender's own MikkTSpace"""
    me = bpy.data.meshes.new("t"); me.from_pydata(L["V"].tolist(), [], L["T"].tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(L["T"]), bool))
    l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", L["U"].ravel()); me.update(); me.calc_tangents(uvmap="UVMap"); n = len(me.loops)
    t, nn, s = np.zeros(n * 3), np.zeros(n * 3), np.zeros(n); me.loops.foreach_get("tangent", t); me.loops.foreach_get("normal", nn); me.loops.foreach_get("bitangent_sign", s)
    m = L["mat"] == mat; return L["V"], L["T"][m], L["U"][m], t.reshape(-1, 3, 3)[m], nn.reshape(-1, 3, 3)[m], s.reshape(-1, 3)[m]

def corner_interp(A, tid, bar): a = A[tid]; return a[:, 0] * bar[:, :1] + a[:, 1] * bar[:, 1:2] + a[:, 2] * bar[:, 2:3]

def ao_vertices(V, T, Vq, Nq, rays=28, dist=.35):
    from mathutils.bvhtree import BVHTree
    tr = BVHTree.FromPolygons(V.tolist(), T.tolist()); rs = np.random.RandomState(1); D = norm(rs.normal(size=(rays, 3))); out = np.zeros(len(Vq))
    for i in range(len(Vq)):
        n = Nq[i]; o = Vq[i] + n * .0025; d = norm(D + n * 1.02); h = 0.
        for q in d:
            r = tr.ray_cast(o.tolist(), q.tolist(), dist)
            if r[3] is not None: h += 1 - .5 * r[3] / dist
        out[i] = 1 - h / rays
    return out

def finish(name, mask, tid, bar, hiN, P, micro, mat, bc, rough, ao, eps=.0007):
    """compose the tangent-space normal from hi-poly normal + micro height field and write the three maps"""
    V, T, U, Tg, Nn, Sg = low_tbn(mat); lt, lb = raster(U, RES); lt, lb = lt[mask], lb[mask]; ok = lt >= 0; lt = np.maximum(lt, 0)
    a = norm(np.cross(hiN, [.31, .52, .79])); b = np.cross(hiN, a); h0 = micro(P); ga = (micro(P + a * eps) - h0) / eps; gb = (micro(P + b * eps) - h0) / eps
    n = norm(hiN - np.clip(ga, -1.2, 1.2)[:, None] * a - np.clip(gb, -1.2, 1.2)[:, None] * b)
    N = corner_interp(Nn, lt, lb); TT = corner_interp(Tg, lt, lb); s = np.sign((Sg[lt] * lb).sum(1)); B = np.cross(N, TT) * s[:, None]
    # the shader rebuilds n = x*T + y*B + z*N with unnormalised interpolants
    M = np.stack([TT, B, N], 2); det = np.abs(np.linalg.det(M)); good = ok & (det > 1e-3); ts = np.zeros_like(n); ts[:, 2] = 1; ts[good] = np.linalg.solve(M[good], n[good][..., None])[..., 0]
    ts = norm(ts); ts[:, 2] = np.maximum(ts[:, 2], .05); ts = norm(ts); ts[:, 1] *= -1        # DirectX: green down
    m2 = mask.reshape(RES, RES)
    def img(x): q = np.zeros((RES * RES, x.shape[1])); q[mask] = x; return dilate(q.reshape(RES, RES, -1), m2, 10)
    nm = img(ts * .5 + .5); nm[~(img(np.ones((mask.sum(), 1)))[..., 0] > 0)] = (.5, .5, 1); b_ = img(bc); b_[b_.sum(-1) == 0] = bc.mean(0)
    save_png("%s/T_Wit_%s_N.png" % (TEX_OUT, name), nm); save_png("%s/T_Wit_%s_BC.png" % (TEX_OUT, name), b_)
    save_png("%s/T_Wit_%s_ORM.png" % (TEX_OUT, name), img(np.stack([ao, rough, 0 * ao], 1))); print(name, "coverage", round(mask.mean(), 3), "BC mean", bc.mean(0).round(3), "rough", rough.mean().round(3))

mix = lambda a, b, t: a + (np.asarray(b) - a) * np.clip(t, 0, 1)[:, None]

def skin():
    V, F, UV, W = S["VS"], S["F"], S["UV"], S["W"]; T, U = tri_of_quads(F, UV); tid, bar = raster(U, RES); mask = tid >= 0; tid, bar = tid[mask], bar[mask]
    P = interp(V, T, tid, bar); N = norm(interp(S["NS"], T, tid, bar)); P0 = interp(S["V0"], T, tid, bar)
    g = lambda f: interp(sum(W[:, bi[b]] for b in bones if f(b)), T, tid, bar)
    head = g(lambda b: b == "head"); hand = g(lambda b: b.startswith("hand") or ("_0" in b and b[-2:] in ("_l", "_r"))); foot = g(lambda b: b[:-2] in ("foot", "ball")); arm = g(lambda b: b[:-2] in ("upperarm", "lowerarm"))
    egg = smooth(.55, .95, head)
    # concavity from the sculpt height: dark in the grooves, thin and light on the bone
    hs = S["h"]; cav = interp(hs - laplace(hs, F, 14, .5), T, tid, bar); cav = np.clip(cav / .0016, -1, 1)
    dd, ii = cKDTree(S["VP"]).query(P, distance_upper_bound=.02); ii = np.minimum(ii, len(S["VW"]) - 1); _d = P - S["VP"][ii]; dd = np.where(np.isfinite(dd), np.linalg.norm(_d - N * (_d * N).sum(1)[:, None], axis=1), np.inf)      # along the skin: samples are chords and sink under the curved head
    vw = S["VW"][ii] * .52; vein = np.where(np.isfinite(dd), np.exp(-(dd / np.maximum(vw * .46, .00042)) ** 2), 0); halo = np.where(np.isfinite(dd), np.exp(-(dd / (vw * 2.2 + .0012)) ** 2), 0)
    vk = np.clip(.55 + .6 * smooth(-.5, .6, fbm(P, 9, 2, 71)), 0, 1.1); vein *= vk; halo *= vk
    wp = P + .020 * np.stack([fbm(P, 11, 3, 72 + k_) for k_ in range(3)], 1); cap = (1 - smooth(.0, .055, np.abs(fbm(wp, 9, 2, 76)))) * smooth(-.35, .5, fbm(P, 6, 2, 77)) + .7 * (1 - smooth(.0, .06, np.abs(fbm(wp, 19, 2, 78)))) * smooth(-.2, .6, fbm(P, 8, 2, 79))      # faint capillary web
    n1, n2, n3 = fbm(P, 6, 3, 60), fbm(P, 22, 4, 61), fbm(P, 90, 3, 62)
    spots = smooth(.24, .10, cell(P, 150, VF)) * (vnoise(P, 40, 63) > -.1) + .7 * smooth(.20, .08, cell(P + .37, 290, VF)) * (vnoise(P, 60, 64) > .1)
    # --- colour (sRGB values): chalk grey-beige, cold; REF10 pale, REF5 veins
    c = np.tile(np.array([.655, .612, .575]), (len(P), 1)); c = mix(c, [.70, .665, .635], smooth(-.2, .9, n1)); c = mix(c, [.545, .475, .445], smooth(.0, 1.0, -n1 + .4 * n2) * .75)
    c = mix(c, [.60, .50, .475], smooth(.1, 1.0, n2) * .40 * (1 - .6 * egg)); lum = (c @ [.3, .55, .15])[:, None]; c = (lum + (c - lum) * .50) * [.735, .720, .700]; c = mix(c, [.425, .395, .430], cap * .42); c = mix(c, [.425, .395, .455], halo * .55); c = mix(c, [.255, .255, .350], vein * .60)
    c = mix(c, [.40, .315, .285], smooth(.05, .9, -cav) * .62); c = mix(c, [.735, .69, .645], smooth(.2, 1, cav) * .45)
    blood = hand * .55 + foot * .45; kn = np.zeros(len(P))
    for cs in "lr":
        for b, r in [("lowerarm_", .045)] + [(f + k, .016) for f in ("index_0", "middle_0", "ring_0", "pinky_0") for k in ("1_", "2_", "3_")]: kn = np.maximum(kn, np.exp(-(np.linalg.norm(P - JH[b + cs], axis=1) / r) ** 2))
    c = mix(c, [.565, .415, .385], np.clip(kn * .55 + blood * .30 * (.6 + .4 * n2), 0, .8)); c = mix(c, [.43, .355, .30], spots * (.16 + .26 * egg) * (1 - .6 * hand) * (1 - np.clip(vein * 1.3 + halo * .6, 0, 1)))
    c *= (1 + .05 * n3 + .035 * fbm(P, 260, 2, 65))[:, None]
    # eggshell: paler, almost no hue, faint brown freckles
    c = mix(c, c * [1.06, 1.075, 1.085], egg * .8)
    # nails and grime
    nail = np.zeros(len(P)); tip = np.zeros(len(P))
    for cs in "lr":
        v1 = norm(JT["middle_01_" + cs] - JH["middle_01_" + cs]); v3 = norm(JT["middle_03_" + cs] - JH["middle_03_" + cs]); dor = -norm((v3 - v1) - v1 * ((v3 - v1) @ v1))
        for f in ("thumb", "index", "middle", "ring", "pinky"):
            a, b = JH[f + "_03_" + cs], JT[f + "_03_" + cs]; ax = norm(b - a); r = P - b; al = r @ ax; near_ = np.linalg.norm(r, axis=1) < .030; tip = np.maximum(tip, np.exp(-(np.linalg.norm(r, axis=1) / .022) ** 2))
            d_ = dor if f != "thumb" else norm(dor - ax * (dor @ ax)); nail = np.maximum(nail, near_ * smooth(.35, .6, N @ d_) * smooth(-.021, -.018, al) * 1.0)
    c = mix(c, [.45, .385, .30], nail * .75); c = mix(c, [.20, .165, .13], np.clip(nail * smooth(.2, .9, n2 + .4) * .5 + tip * .38, 0, .75))
    z = P[:, 2]; dirt = np.clip(foot * (1 - smooth(.015, .16, z)) * .85 + foot * .18 + hand * .16, 0, 1) * (.55 + .6 * smooth(-.6, .8, fbm(P, 18, 4, 66))); c = mix(c, [.245, .195, .150], dirt * .85)
    c = mix(c, [.30, .25, .20], smooth(.55, 1.1, fbm(P * [1, 1, .22], 13, 4, 67)) * .40 * (1 - egg))       # dried run marks
    # --- wetness: skull and shoulders hold a film, streaks run down
    up = N[:, 2]; streak = fbm(P * [1, 1, .16], 30, 3, 68); wet = np.clip(.50 + .35 * up + .16 * streak + .12 * egg, 0, 1)
    rough = .42 - .10 * wet + .015 * n2 + .06 * smooth(.3, 1, -cav) + .22 * dirt - .05 * vein; rough = np.clip(rough + .03 * n3, .24, .78); rough = np.where(nail > .5, .34 + .25 * dirt, rough)
    ao_v = ao_vertices(L["V"], L["T"], L["V"], vnormals(L["V"], L["T"]))
    lt, lb = raster(L["U"][L["mat"] == 0], RES); q = lt[mask]; ok = q >= 0; ao = np.ones(len(P)); ao[ok] = interp(ao_v, L["T"][L["mat"] == 0], q[ok], lb[mask][ok]); np.save(cache("wit_ao.npy"), ao_v)
    ao = np.clip(ao ** .8 * (1 - .35 * smooth(.1, 1, -cav)), 0, 1); c *= (.72 + .28 * ao)[:, None]
    egt = egg.astype(np.float32); hnd = np.clip(hand + foot, 0, 1); vP = cKDTree(S["VP"])
    def micro(X):
        h = -.00020 * (1 - smooth(.0, .30, cell(X, 260))) * (1 - .92 * egt) - .00006 * (1 - smooth(.0, .24, cell(X * [1, 1, 1.0], 120))) * (1 - egt) - (.00015 * (1 - smooth(0, .3, cell(X, 330))) + .00007 * (1 - smooth(0, .3, cell(X, 620)))) * egt
        h = h + .00016 * fbm(X, 130, 2, 80) * (1 - .25 * egt) + .00016 * fbm(X, 420, 2, 81) * (1 - .45 * egt) - .00035 * (1 - smooth(.0, .28, cell(X * [1, 1, 2.6], 150))) * hnd
        d, i = vP.query(X, distance_upper_bound=.012); i = np.minimum(i, len(S["VW"]) - 1); e_ = X - S["VP"][i]; d = np.where(np.isfinite(d), np.linalg.norm(e_ - N * (e_ * N).sum(1)[:, None], axis=1), np.inf); return h + np.where(np.isfinite(d), .00020 * np.exp(-(d / np.maximum(S["VW"][i] * .6, .0007)) ** 2), 0)
    finish("Skin", mask, tid, bar, N, P, micro, 0, c, rough, ao)
    thin = np.clip(.25 + .5 * hand + .25 * arm + .30 * smooth(.2, 1, cav), 0, 1); q = np.zeros((RES * RES, 3)); q[mask] = np.stack([np.clip(vein + .35 * halo, 0, 1), wet, thin], 1); save_png(TEX_OUT + "/T_Wit_Skin_M.png", dilate(q.reshape(RES, RES, 3), mask.reshape(RES, RES), 10))

def cloth():
    V, F, UV = HC["V"], HC["F"], HC["U"]; T, U = tri_of_quads(F, UV); tid, bar = raster(U, RES); lt, _ = raster(L["U"][L["mat"] == 1], RES); mask = tid >= 0; tid, bar = tid[mask], bar[mask]
    Nv = vnormals(V, F); P = interp(V, T, tid, bar); N = norm(interp(Nv, T, tid, bar)); k = (np.arange(RES * RES)[mask]); uu = (k % RES + .5) / RES; vv = 1 - (k // RES + .5) / RES
    leg = uu > .55; s = np.where(leg, (uu - .554) % .224 / .216 * .55, uu / .542 * 1.10); t = np.where(leg, vv * .96, vv * 1.32)       # metric warp/weft coordinates
    # distance to a border (hem, neck, armhole, holes)
    bv = np.unique(boundary_loops(F)[1]); db, _ = cKDTree(V[bv]).query(P); band = smooth(.016, .010, db) * (P[:, 2] > 1.45)
    c1 = laplace(V, F, 8, .5); cav = interp(((V - c1) * Nv).sum(1), T, tid, bar); cav = np.clip(cav / .0022, -1, 1)
    n1, n2, n3 = fbm(P, 5, 3, 160), fbm(P, 19, 4, 161), fbm(P, 75, 3, 162); z = P[:, 2]
    stripe = .5 + .5 * np.sin(s * 2 * np.pi / .0170 + .6 * n2); stripe = smooth(.35, .75, stripe)
    c = np.tile(np.array([.205, .206, .212]), (len(P), 1)); c = mix(c, [.315, .315, .318], stripe * .62); c = mix(c, [.345, .335, .31], smooth(.0, 1.1, n1 + .3 * n2) * .55); c = mix(c, [.165, .165, .165], smooth(.1, 1.0, -n1 + .3 * n2) * .6)
    c = mix(c, [.355, .345, .325], smooth(.2, 1, cav) * .45); c = mix(c, [.12, .115, .11], smooth(.1, 1, -cav) * .55)
    rust = smooth(.35, 1.0, fbm(P, 11, 4, 163)) * smooth(-.4, .5, n1 + .2); c = mix(c, [.33, .235, .16], rust * .26)
    mud = np.clip(smooth(.55, .16, z) * .75 + .55 * smooth(1.05, .74, z) * (~leg) + .30 * smooth(.3, 1, n2), 0, 1) * (.45 + .65 * smooth(-.5, .7, fbm(P, 15, 4, 164))); c = mix(c, [.275, .225, .165], mud * .45)
    lu = np.where(leg, ((uu - .554) % .224) / .216, .5); sm = np.where(leg, np.exp(-(np.minimum(lu, 1 - lu) / .010) ** 2) + np.exp(-((lu - .5) / .010) ** 2), 0); c = mix(c, [.13, .125, .12], sm * .55)      # side seams
    edge = smooth(.018, .002, db) * (.5 + .5 * smooth(-.4, .5, n2)); c = mix(c, [.50, .475, .43], edge * .45); c = mix(c, [.62, .59, .54], smooth(.0045, .0005, db) * .55); c *= (1 + .07 * n3)[:, None]
    wetp = smooth(-.1, .9, fbm(P * [1, 1, .4], 7, 3, 165) + .25); c *= (1 - .26 * wetp)[:, None]
    c = (c * .66 + [.0, .001, .004]) * (1 + .15 * np.sin(s * 2 * np.pi / .0060) + .05 * np.sin(t * 2 * np.pi / .0060))[:, None]
    rough = np.clip(.88 - .30 * wetp + .05 * n3 + .06 * mud, .48, .97)
    ao_v = np.load(cache("wit_ao.npy")); q = lt[mask]; ok = q >= 0; ao = np.ones(len(P)); lb = raster(L["U"][L["mat"] == 1], RES)[1][mask]; ao[ok] = interp(ao_v, L["T"][L["mat"] == 1], q[ok], lb[ok]); ao = np.clip(.12 + .88 * ao, 0, 1) * (1 - .25 * smooth(.2, 1, -cav)); c *= (.75 + .25 * ao)[:, None]
    # weave lives in warp/weft space, crumple in 3D: pack (s,t) through a closure keyed on position deltas
    a = norm(np.cross(N, [.31, .52, .79]));
    def weave(s_, t_): x = s_ * 2 * np.pi / .0060; y = t_ * 2 * np.pi / .0060; return .00036 * (np.sin(x) * .75 + .25 * np.sin(y + np.pi * (np.sin(x) > 0)))
    zax = norm(np.array([0, 0, 1.]) - N * N[:, 2:3]); hax = np.cross(zax, N)
    def micro(X):
        d = X - P; w = weave(s + (d * hax).sum(1), t + (d * zax).sum(1)); return w + .00060 * fbm(X, 60, 3, 170) - .00055 * (1 - smooth(0, .30, cell(X, 60))) * .7 + .0009 * band * 1.0 + .0004 * band * np.sin((s + (d * hax).sum(1)) * 2 * np.pi / .006)
    finish("Cloth", mask, tid, bar, N, P, micro, 1, c, rough, ao)
if __name__ == "__main__":
    skin(); cloth()
