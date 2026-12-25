"""ARAS hands, step 2: nail plates, skin relief, colour, roughness -> T_Ply_Hands_{BC,N,ORM,M}. usage: step02_hand_tex.py RES [out folder]
Atlas: row 0 = right hand, row 1 = left hand; column 0 = palm chart, column 1 = back chart; nails in the free strip of each palm cell.
Relief is painted as a height image per chart (millimetres) on top of the sculpt normals, then turned into MikkTSpace DirectX normals."""
from handgeo import *
from scipy.ndimage import gaussian_filter as blur, map_coordinates
CELL = .288                                   # metres covered by one atlas cell
mix = lambda a, b, t: a + (np.asarray(b, np.float32) - a) * np.clip(t, 0, 1)[..., None]
NAIL = dict(thumb=(16.2, 15.5), index=(12.2, 12.4), middle=(12.6, 12.8), ring=(11.6, 12.2), pinky=(9.4, 10.0))   # width, length mm

def nail_fit(H, V, F, m):
    """smooth surface patch under every nail: b(t,a), millimetres"""
    out = {}; 
    for k, f in enumerate(FINGERS):
        t, a, b, d = (q * 1e3 for q in H.coord(f, V)); L1, L2 = H.len[f][1] * 1e3, H.len[f][2] * 1e3; on = (m[:, k] > .9) & (b > 0) & (t > L1); T1 = t[(m[:, k] > .9)].max(); w, l = NAIL[f]; t1 = T1 - 1.2; t0 = t1 - l
        z = on & (t > t0 - 3) & (t < t1 - 2.2) & (np.abs(a) < w * .5); q = lambda t, a: np.stack([np.ones_like(t), t - t0, (t - t0) ** 2, a, a * a, a * a * (t - t0)], -1); c = np.linalg.lstsq(q(t[z], a[z]), b[z], rcond=None)[0]
        c[2] = np.clip(c[2], -.022, -.006); c[4] = np.clip(c[4], -.075, -.040); zc = z & (np.abs(a) < 2); c[0] += (b[zc] - q(t[zc], a[zc]) @ c).mean()
        out[f] = dict(t0=t0, t1=t1, w=w, l=l, a0=0., b=(lambda c, q: lambda t, a: q(t, a) @ c)(c, q))
    return out

def nail_plate(H, f, n, nu=13, nv=11):
    """curved plate with a free edge and a returned lip; UV in metres"""
    ax, up = H.fr[f][2]; la = np.cross(ax, up); L01 = H.len[f][1] * 1e3; o = H.J[f][2]; u = np.linspace(-1, 1, nu); v = np.linspace(0, 1, nv); P, U = [], []
    for j, q in enumerate(np.r_[v, 1.0]):
        lip = j == nv; hw = n["w"] / 2 * (1 - .10 * (1 - q) ** 2); bow = 1.7 * (1 - u ** 2) if True else 0; t = n["t0"] + 1.3 * (1 - q) * (u ** 2) * .9 + q * (n["l"] - .2) + q ** 6 * bow * .9 - .3; a = u * hw
        b = n["b"](np.minimum(t, n["t1"] + 1.5), a) + .10 + .16 * q - .55 * np.abs(u) ** 7 - .9 * np.maximum(.12 - q, 0) / .12 * .5 + (-.42 if lip else 0); t = t - (.35 if lip else 0)
        P.append(o + (ax[None] * (t - L01)[:, None] + la[None] * a[:, None] + up[None] * b[:, None]) * 1e-3); U.append(np.stack([a * 1.05, np.full(nu, q * n["l"] + (.5 if lip else 0))], 1) * 1e-3)
    P, U = np.concatenate(P), np.concatenate(U); i, j = np.meshgrid(np.arange(nv), np.arange(nu - 1), indexing="ij"); a = (i * nu + j).ravel(); F = np.stack([a, a + 1, a + nu + 1, a + nu], 1)
    if np.cross(P[F[40, 1]] - P[F[40, 0]], P[F[40, 2]] - P[F[40, 0]]) @ up < 0: F = F[:, ::-1]
    return P, F, U[F]

def seat_nails(H, V, F, m, nf):
    """skin around the plates: bed pressed down, cuticle and side folds raised"""
    N = vnormals(V, F); h = np.zeros(len(V))
    for k, f in enumerate(FINGERS):
        n = nf[f]; t, a, b, d = (q * 1e3 for q in H.coord(f, V)); on = smooth(.6, .95, m[:, k]) * smooth(.0, .35, b / np.hypot(a, b)); hw = n["w"] / 2 * (1 - .10 * (1 - np.clip((t - n["t0"]) / n["l"], 0, 1)) ** 2); tc = n["t0"] + 1.2 * (a / hw) ** 2
        ins = smooth(.35, -.25, np.abs(a) - hw + .2) * smooth(-.3, .3, t - tc) * smooth(n["t1"] + .9, n["t1"] - .3, t); want = n["b"](t, np.clip(a, -hw, hw)) - .45; h += on * ins * np.clip(want - b, -1.6, .8)
        side = g(np.abs(a) - hw - .75, .8) * smooth(-1.5, 1, t - tc) * smooth(n["t1"] + 1, n["t1"] - 3.5, t); prox = g(t - tc + 1.0, 1.0) * smooth(1.2, -.5, np.abs(a) - hw); h += on * (.38 * side + .40 * prox)
    return V + N * h[:, None] * 1e-3


class Chart:
    def __init__(s, H, V, F, m, UV, F1, n1, UV1, px, seed, ts):
        s.H, s.px, s.seed = H, px, seed; R = int(round(CELL * px)); s.R = R; T, U = tri_of_quads(F, UV / CELL); tid, bar = raster(U, R); s.mask = tid >= 0; s.k = np.nonzero(s.mask)[0]; tid, bar = tid[s.mask], bar[s.mask]
        s.P = interp(V, T, tid, bar).astype(np.float32); s.N = norm(interp(vnormals(V, F), T, tid, bar)).astype(np.float32); s.m = interp(m, T, tid, bar).astype(np.float32); s.ts = ts; s.UV1, s.F1 = UV1, F1
    def img(s, x, fill=0.):
        a = np.full((s.R * s.R,) + x.shape[1:], fill, np.float32); a[s.k] = x; return a.reshape((s.R, s.R) + x.shape[1:])
    def pad(s, x, it=6):
        a = s.img(x if x.ndim > 1 else x[:, None]); return dilate(a, s.mask.reshape(s.R, s.R), it).reshape((s.R, s.R) + x.shape[1:])


def lines(ph, seed, width, spacing):
    """valley profile of numbered lines: phase in line units -> 0..1, every line with its own strength"""
    i = np.floor(ph); fr = np.abs(ph - i - .5) * spacing; r = np.random.RandomState(seed).rand(512).astype(np.float32); return np.exp(-(fr / width) ** 2) * (.35 + .65 * r[(i.astype(int)) % 512])

def crack(P, freq, stretch=(1, 1, 1)):
    from texbake import cell
    return cell(P * np.asarray(stretch), freq, "crack")

def relief(C):
    """height in millimetres and masks"""
    H, P, N, m, sd = C.H, C.P.astype(np.float64), C.N, C.m, C.seed; mm = P * 1e3; up = smooth(.0, .5, N[:, 2]); h = np.zeros(len(P)); K = np.zeros(len(P)); cre = np.zeros(len(P)); pad = np.zeros(len(P)); red = np.zeros(len(P)); tipm = np.zeros(len(P))
    w1, w2, w3 = vnoise(P, 140, 11 + sd), vnoise(P, 330, 12 + sd), vnoise(P, 55, 13 + sd); mf = m.sum(1); pal = smooth(.15, .6, -N[:, 2]) * (1 - smooth(.5, .9, mf)); psi = mm[:, 0] * .45 + mm[:, 1] * .88 + 1.6 * vnoise(P, 40, 14) + .3 * w1; bigdor = np.zeros(len(P))
    for k, f in enumerate(FINGERS):
        on = m[:, k] > .02
        if not on.any(): continue
        t, a, b, d = (q * 1e3 for q in H.coord(f, P[on])); w = smooth(.25, .8, m[on, k]); L0, L1, L2 = (q * 1e3 for q in H.len[f]); r = np.hypot(a, b) + 1e-6; phi = np.arctan2(a, b); c_ = b / r; dor, vol = smooth(.05, .55, c_), smooth(.0, .45, -c_); n1, n2, n3 = w1[on], w2[on], w3[on]; dh = np.zeros(on.sum()); cr = np.zeros(on.sum())
        for t0, env, sp, dep, wd in ([(0, 6.2, 1.95, .34, .30), (L1, 3.8, 1.45, .22, .24)] if k else [(L1, 6.5, 1.9, .34, .30), (0, 7, 2.3, .16, .4)]):
            s = (t - t0) * (1 + .30 * phi * phi) + .55 * n1 + .22 * n2; e = g(t - t0 + .6, env) * dor; l = lines(s / sp + 40, 7 * k + int(t0) + sd, wd, sp) * smooth(-.75, .1, n3 + .6 * n1 + .5); dh -= dep * e * l; cr += e * l * .9; l2 = lines(s / (sp * .42) + 90 + .5 * n1, 9 * k + 3 + sd, .16, sp * .42); dh -= .085 * e * l2; dh += .16 * e * g(t - t0, env * .5)
        cl = [(-1.1, .75, .36), (1.2, .55, .32), (L1 - .2, .75, .34), (L1 + 1.6, .22, .25)] if k else [(L1 - .8, .7, .36), (L1 + 1.1, .45, .3), (1.5, .6, .4), (-2.5, .4, .35)]
        if k: cl += [(-.56 * L0, .7, .4), (-.56 * L0 - 1.9, .35, .32)]
        for t0, dep, wd in cl: s = t - t0 - .45 * n1 - .7 * (1 - vol) * np.sign(t0 + .1) * .4 + .35 * (a / 6) ** 2 * (1 if t0 > 0 else -.3); e = smooth(-.15, .35, -c_) * (.7 + .3 * n3); l = g(s, wd); dh -= dep * .62 * e * l; dh += .10 * e * g(s, 1.3); cr += e * l
        for t0, n_ in ((.5 * L1, 4), (L1 + .30 * L2, 3), (-.28 * L0, 4)): dh -= .07 * g(t - t0, 5) * vol * lines((t + .8 * n1 + .5 * n3) / 1.7 + 30, 5 * k + 1 + sd, .16, 1.7) * smooth(0, .6, n1 + .3)
        lon = lines((phi * r + .5 * n1) / 1.25 + 20, 31 * k + sd, .15, 1.25) * smooth(-.1, .5, n3); dh -= .09 * lon * vol * (1 - g(t - L1 - .5 * L2, 6)); cr += .25 * lon * vol
        tc = L1 + .52 * L2; q = np.sqrt(a * a * .95 + np.maximum(t - tc, 0) ** 2 * .8 + 1.) + .55 * np.maximum(tc - t, 0) + .5 * n1 + .8 * n3; psi[on] = psi[on] * (1 - w) + q * w; pad[on] = np.maximum(pad[on], w * vol)
        h[on] += w * dh; cre[on] = np.maximum(cre[on], w * np.clip(cr, 0, 1)); K[on] = np.maximum(K[on], w * (g(t - (0 if k else L1), 6.5) + .6 * g(t - L1, 4.5)) * dor); tipm[on] = np.maximum(tipm[on], w * smooth(L1 + .25 * L2, L1 + .8 * L2, t)); bigdor[on] = np.maximum(bigdor[on], w * dor)
        if k: c = H.J[f][0] + np.array([0, .001, .0105]); K = np.maximum(K, .8 * g(np.linalg.norm((P - c) * [1, .8, 1], axis=1) * 1e3, 8) * up)
    wp = np.stack([mm[:, 0] + .7 * w1 + .3 * w2, mm[:, 1] + .7 * vnoise(P, 140, 21 + sd) + .3 * w2, mm[:, 2] * 0], 1)
    for i, (Q, wd, a) in enumerate(PALM.values()):
        dd, t = poly_dist(wp, spline(Q), 2); e = pal * smooth(0, .2, t) * smooth(1, .8, t); l = g(dd, wd * .5); h -= a * .55 * e * l; h += .10 * e * g(dd - 1.2, .8); cre = np.maximum(cre, e * l * min(1, a))
    c1, c2 = crack(P + .002 * w1[:, None], 85), crack(P + 7, 210); h -= pal * (.10 * (1 - smooth(0, .10, c1)) + .045 * (1 - smooth(0, .12, c2))); cre = np.maximum(cre, .35 * pal * (1 - smooth(0, .08, c1)))
    dorsal = np.clip(np.maximum(up * (1 - mf.clip(0, 1)), bigdor), 0, 1); st = (1, .72, 1); f1, f2 = crack(P + .0006 * w1[:, None], 620, st), crack(P + 3 + .0004 * w2[:, None], 1050, st); cells = (1 - smooth(0, .22, f1)); fine = (1 - smooth(0, .24, f2))
    h -= dorsal * (.050 * cells + .024 * fine) * (.65 + .5 * w3); tr = lines((mm[:, 1] + 1.2 * w3 + .8 * w1 + .15 * mm[:, 0]) / 1.35, 77 + sd, .2, 1.35) * smooth(-.2, .5, vnoise(P * [1, 2.2, 1], 95, 33 + sd)); h -= .075 * tr * up * (1 - mf.clip(0, 1)) * (1 + 1.2 * smooth(25, -10, mm[:, 1]))
    fr = np.clip(pal + pad, 0, 1); h += .020 * fr * np.sin(psi * 2 * np.pi / .52) * (1 - .8 * cre); h += .05 * vnoise(P, 800, 35 + sd) * dorsal * .25
    return h, dict(cre=np.clip(cre, 0, 1), K=K, dor=dorsal, fr=fr, tip=tipm, cells=cells, pal=pal, up=up, w3=w3, w1=w1, tr=tr)

def hairs(C, M, seed):
    """fine dark hairs on the outer back of the hand and the first phalanges, drawn along the skin"""
    from PIL import Image, ImageDraw
    rng = np.random.RandomState(90 + seed); P = C.P * 1e3; dens = M["dor"] * .0; mf = C.m.sum(1); dens = M["dor"] * np.where(mf > .5, 0, smooth(-22, 22, P[:, 0]) * smooth(92, 70, P[:, 1]) * .55 + .12 * smooth(20, -30, P[:, 1]))
    for k, f in enumerate(FINGERS[1:], 1): t = C.H.coord(f, C.P.astype(float))[0] * 1e3; dens = np.maximum(dens, (C.m[:, k] > .7) * M["dor"] * g(t + .45 * C.H.len[f][0] * 1e3 * .8, 6.5) * .9)
    n = int(dens.sum() / (C.px * 1e-3) ** 2 * .10); 
    if n < 5: return np.zeros((C.R, C.R), np.float32)
    ids = rng.choice(len(P), n, p=dens / dens.sum()); SS = 2; im = Image.new("L", (C.R * SS, C.R * SS)); D = ImageDraw.Draw(im); idx = np.full(C.R * C.R, -1); idx[C.k] = np.arange(len(C.k)); s = C.px * 1e-3
    for i in ids:
        x, y = C.k[i] % C.R, C.k[i] // C.R; ang = rng.normal(.95, .30); L = rng.uniform(3.5, 8) * s; cv = rng.normal(0, .5); pts = []
        for q in np.linspace(0, 1, 7): a = ang + cv * q; pts.append((x * SS, y * SS)); x += np.sin(a) * L / 6; y -= np.cos(a) * L / 6
        if idx[int(np.clip(y, 0, C.R - 1)) * C.R + int(np.clip(x, 0, C.R - 1))] < 0: continue
        v = int(rng.uniform(90, 235)); D.line(pts[:4], fill=v, width=max(1, int(round(.10 * s * SS)))); D.line(pts[3:], fill=int(v * .7), width=max(1, int(round(.07 * s * SS))))
    return np.asarray(im.resize((C.R, C.R), Image.BOX), np.float32) / 255

def beads(C, seed, n=26, trails=3):
    """standing rain drops: height mm and coverage; flattened caps with uneven outlines, mostly on surfaces that face up"""
    rng = np.random.RandomState(400 + seed); P = C.P.astype(np.float64) * 1e3; w = np.clip(C.N[:, 2], 0, 1) ** 1.5 + .06; w[C.P[:, 1] < -.02] = 0; h = np.zeros(len(P)); ids = rng.choice(len(P), n, p=w / w.sum()); wob = 1 + .22 * vnoise(C.P, 260, 55 + seed) + .10 * vnoise(C.P, 700, 56 + seed)
    for i in ids: R = rng.choice([.55, .8, 1.1, 1.5, 2.1], p=[.3, .3, .2, .14, .06]); d = np.linalg.norm((P - P[i]) * [1, rng.uniform(.7, 1), 1], axis=1) / R * wob; h = np.maximum(h, .42 * R * np.sqrt(np.clip(1 - d ** 2.4, 0, 1)))
    return h

def surf_normal(C, h):
    """sculpt normal bent by the height image (mm)"""
    R = C.R; hp = C.pad(h, 6)[..., None] * 1e-3; Pp = C.pad(C.P, 6); du = lambda a: (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2; dv = lambda a: (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2; q = lambda a: a.reshape(R * R, -1)[C.k]
    Pu, Pv, hu, hv = q(du(Pp)), q(dv(Pp)), q(du(hp))[:, 0], q(dv(hp))[:, 0]; a, b, c = (Pu * Pu).sum(1), (Pu * Pv).sum(1), (Pv * Pv).sum(1); det = np.maximum(a * c - b * b, 1e-18); A, B = (c * hu - b * hv) / det, (a * hv - b * hu) / det; G = Pu * A[:, None] + Pv * B[:, None]
    l = np.linalg.norm(G, axis=1); G *= (np.minimum(l, 1.6) / np.maximum(l, 1e-9))[:, None]; return norm(C.N - G)

def tspace(V, T, U, Nrm):
    """MikkTSpace corner frames of the game mesh with its export normals"""
    me = bpy.data.meshes.new("t"); me.from_pydata(V.tolist(), [], T.tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(T), bool)); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", U.ravel()); me.update(); me.normals_split_custom_set_from_vertices(Nrm.tolist()); me.calc_tangents(uvmap="UVMap")
    n = len(me.loops); t, nn, sg = np.zeros(n * 3), np.zeros(n * 3), np.zeros(n); me.loops.foreach_get("tangent", t); me.loops.foreach_get("normal", nn); me.loops.foreach_get("bitangent_sign", sg); bpy.data.meshes.remove(me); return t.reshape(-1, 3, 3), nn.reshape(-1, 3, 3), sg.reshape(-1, 3)
def to_tangent(n, fr, tid, bar):
    t, nn, sg = fr; c = lambda a: a[tid][:, 0] * bar[:, :1] + a[tid][:, 1] * bar[:, 1:2] + a[tid][:, 2] * bar[:, 2:3]; Tn, Nn = c(t), c(nn); B = np.cross(Nn, Tn) * np.sign((sg[tid] * bar).sum(1))[:, None]
    M = np.stack([Tn, B, Nn], 2); ok = np.abs(np.linalg.det(M)) > 1e-3; o = np.zeros_like(n); o[:, 2] = 1; o[ok] = np.linalg.solve(M[ok], n[ok][..., None])[..., 0]; o[:, 2] = np.maximum(o[:, 2], .05); o = norm(o); o[:, 1] *= -1; return o * .5 + .5

def skin(C, h, M, drop, hair):
    """colour (sRGB), roughness, SSS / vein mask"""
    P = C.P.astype(np.float64); sd = C.seed; n1, n2, n3, n4 = fbm(P, 22, 3, 81 + sd), fbm(P, 90, 3, 84 + sd), vnoise(P, 420, 87 + sd), vnoise(P, 9, 88 + sd); mm = P * 1e3; dor, pal = M["dor"], M["fr"]
    c = np.tile(np.array([.640, .505, .432], np.float32), (len(P), 1)); c = mix(c, [.690, .535, .468], pal * .85); c = mix(c, [.585, .440, .375], smooth(0, 1, n1 + .3 * n2) * .45); c = mix(c, [.700, .570, .490], smooth(0, 1, -n1 + .35 * n4) * .35)
    c = mix(c, [.610, .400, .350], np.clip(M["K"] * (.50 + .25 * n2) + M["tip"] * (.38 + .15 * n1), 0, .75)); c = mix(c, [.655, .425, .375], pal * smooth(.05, .9, n1 + .5 * n2) * .40); y = smooth(-.1, .8, vnoise(P, 60, 91 + sd)); c = mix(c, [.700, .580, .470], y * .20 * dor)
    v = np.zeros(len(P))
    for Q, wd, a in VEINS: dd, t = poly_dist(mm, spline(Q), 2); v = np.maximum(v, a / .85 * g(dd, wd * 1.25) * smooth(0, .15, t) * (1 - .8 * smooth(.75, 1, t)))
    v *= M["up"] * (1 - C.m.sum(1).clip(0, 1)) * (.6 + .4 * vnoise(P, 80, 92 + sd)); c = mix(c, [.500, .445, .430], v * .42)
    from texbake import cell
    fr_ = cell(P, 170, "cell"); fre = smooth(.20, .08, fr_) * (vnoise(P, 75, 93 + sd) > .25) * dor; c = mix(c, [.47, .315, .245], fre * .38)
    hb = C.pad(h, 8); cav = (hb - blur(hb, .55 * C.px * 1e-3)).reshape(-1)[C.k]; low = smooth(.02, .16, -cav); hi = smooth(.02, .14, cav); c = mix(c, [.41, .255, .215], low * .55); c = mix(c, [.735, .605, .530], hi * .22 * dor)
    dirt = np.clip(smooth(.15, .95, n1 * .6 + n4 * .5 + .35 * n2) * .55 + low * smooth(-.4, .5, n4 + n2 * .3) * .75 + M["cre"] * .22, 0, 1); c = mix(c, [.235, .180, .145], dirt * .42); c *= (1 + .045 * n3 + .03 * n2)[:, None]
    c = mix(c, [.13, .095, .075], C.pix(hair) * .80); wet = smooth(-.05, .75, n4 + .55 * n1 + .1); rough = .545 - .035 * dor + .05 * n2 + .05 * M["cre"] - .165 * wet - .03 * M["tip"]; rough = np.clip(rough, .27, .68)
    dm = smooth(.0, .06, drop); c *= (1 - .14 * wet - .10 * dm)[:, None]; rough = rough * (1 - dm) + .06 * dm; M["wet"] = wet; thin = np.clip(.35 + .5 * M["tip"] + .25 * smooth(.3, 1, C.m[:, 1:].sum(1)), 0, 1)
    return np.clip(c, 0, 1), rough, np.stack([np.clip(v * .5, 0, 1), wet * .4, thin], 1), low
Chart.pix = lambda s, im: im.reshape(-1)[s.k]

def nail_tex(f, w, l, px, seed):
    """plate image: bed, lunula, free edge with dirt, fine length ridges"""
    W, Lh = int((w * 1.12) * 1e-3 * px), int((l + 1.0) * 1e-3 * px); yy, xx = np.mgrid[0:Lh, 0:W]; a = (xx + .5) / W * 2 - 1; q = 1 - (yy + .5) / Lh; Q = np.stack([a.ravel() * w * .5e-3 + seed, q.ravel() * l * 1e-3, 0 * a.ravel()], 1); n1, n2 = fbm(Q, 160, 3, 5).reshape(Lh, W), vnoise(Q * [1, .04, 1], 2200, 6).reshape(Lh, W)
    c = np.zeros((Lh, W, 3), np.float32) + np.array([.700, .520, .465], np.float32); c = mix(c, [.755, .610, .555], smooth(.2, -.6, n1) * .4); lun = smooth(.22, .16, q + .10 * a * a + .012 * n1); c = mix(c, [.785, .690, .640], lun * .55 * (1 if f in ("thumb", "index", "middle") else .4)); fe = .885 + .030 * (1 - a * a) + .010 * n1; edge = smooth(fe - .012, fe + .012, q); c = mix(c, [.775, .725, .640], edge * .9); c = mix(c, [.64, .42, .37], g(q - fe + .035, .03) * .45)
    dirt = np.clip(edge * smooth(-.35, .5, n1 + .15) * .75 + smooth(.86, 1.0, np.abs(a)) * .65 + smooth(.045, .0, q) * .6, 0, 1); c = mix(c, [.17, .125, .095], dirt * .72); r = .36 + .06 * n1 + .22 * dirt; hh = .010 * n2 + .012 * n1; return c, r, hh, W, Lh


def build(RES, out, only=None):
    os.makedirs(out, exist_ok=True); D = np.load(cache("hand.npz")); V, F, m, F1, n1 = D["V"], D["F"], D["m"], D["F1"], int(D["n1"]); px = RES / 2 / CELL; H = Hand(); nf = nail_fit(H, V, F, m); V = seat_nails(H, V, F, m, nf); NV = vnormals(V, F); V1 = V[:n1]; N1 = NV[:n1]
    plates = {f: nail_plate(H, f, nf[f]) for f in FINGERS}; maps = {k: np.zeros((RES, RES, 3), np.float32) for k in ("BC", "N", "ORM", "M")}; maps["BC"][:] = .55, .42, .36; maps["N"][:] = .5, .5, 1; maps["ORM"][:] = 1, .5, 0; geo = {}
    aos = None
    for hi, seed in ((0, 0), (1, 500)):                                                     # right, left
        G = dict(V=[], T=[], U=[], N=[], tag=[]); off = 0
        for L_ in (0, 1):
            R = RES // 2; x0, y0 = L_ * R, hi * R; sh = np.array([.004, .006]); uv1 = D["UV1"][D["lab1"] == L_] + sh; uvh = D["UVh"][D["labh"] == L_] + sh; f1 = F1[D["lab1"] == L_]; T1, U1 = tri_of_quads(f1, uv1 / CELL)
            fr = tspace(V1, T1, U1, N1); C = Chart(H, V, F[D["labh"] == L_], m, uvh, f1, n1, uv1, px, seed + 1, fr); assert C.R == R, (C.R, R)
            NVi = interp(NV, tri_of_quads(F[D["labh"] == L_]), *[q[raster(tri_of_quads(F[D["labh"] == L_], uvh / CELL)[1], R)[0] >= 0] for q in raster(tri_of_quads(F[D["labh"] == L_], uvh / CELL)[1], R)]) if False else None
            C.N = norm(interp(NV, *C_tri(F[D["labh"] == L_], uvh / CELL, R))).astype(np.float32)
            h, M = relief(C); hair = hairs(C, M, seed + L_); drop = beads(C, seed + L_, 24 if L_ else 5); bc, ro, sm, low = skin(C, h, M, drop, hair); dm = smooth(.0, .06, drop); hh = h * (1 - .85 * dm) + drop + .035 * C.pix(hair) * (1 - dm); n = surf_normal(C, hh)
            tid, bar = raster(U1, R); ok = tid[C.k] >= 0; nt = np.zeros((len(C.k), 3)) + [.5, .5, 1]; nt[ok] = to_tangent(n[ok], fr, tid[C.k][ok], bar[C.k][ok]); ao = ambient(V, F, aos) if aos is None else aos; aos = ao; a = interp(ao, *C_tri(F[D["labh"] == L_], uvh / CELL, R)); a = np.clip(a * (1 - .45 * low), 0, 1)
            for key, q in (("BC", bc), ("N", nt), ("ORM", np.stack([a, ro, 0 * ro], 1)), ("M", sm)):
                im = C.pad(q.astype(np.float32), 10 if RES > 1500 else 5); msk = im.any(2); maps[key][y0:y0 + R, x0:x0 + R][msk] = im[msk]
            uvf = np.array([x0, 0]) / RES + U1 * .5 + np.array([0, .5 * (1 - hi)]); G["T"].append(T1 + off if False else T1); G["U"].append(uvf); G["tag"].append(np.zeros(len(T1), int)); print("hand", "RL"[hi], "chart", L_, "h mm p1 p99", np.percentile(hh, [1, 99]).round(3), flush=True)
        G["V"].append(V1); G["N"].append(N1); off = n1; ys = .012
        for f in FINGERS:
            P, Fq, Uq = plates[f]; T, U = tri_of_quads(Fq, Uq); w, l = NAIL[f]; c, r, hn, W, Lh = nail_tex(f, w, l, px, hi + FINGERS.index(f) * .1); ox = CELL - .0195; u = U + [w * .5e-3 * 1.12, 0] + [ox, ys]; n = vnormals(P, Fq); up = H.fr[f][2][1]; n = n if (n @ up).mean() > 0 else -n
            X0, Y1 = int(round(ox * px)), R - int(round(ys * px)); sl = (slice(hi * R + Y1 - Lh, hi * R + Y1), slice(X0, X0 + W)); maps["BC"][sl] = c; maps["ORM"][sl] = np.stack([np.ones_like(r), r, 0 * r], 2); maps["M"][sl] = [0, .2, .8]; gx, gy = np.gradient(hn, axis=1) * px * 1e-3, np.gradient(hn, axis=0) * px * 1e-3; maps["N"][sl] = norm(np.stack([-gx, -gy, np.ones_like(gx)], 2)) * .5 + .5      # image row grows downwards = DirectX green
            G["V"].append(P); G["N"].append(n); G["T"].append(T + off); G["U"].append(u / CELL * .5 + [0, .5 * (1 - hi)]); G["tag"].append(np.full(len(T), 1 + FINGERS.index(f))); off += len(P); ys += (l + 5) * 1e-3
        geo["RL"[hi]] = {k: np.concatenate(v) for k, v in G.items()}
    for k, a in maps.items(): save_png("%s/T_Ply_Hands_%s.png" % (out, k), a)
    np.savez(cache("hand_game.npz"), **{a + "_" + k: v for a, G in geo.items() for k, v in G.items()}, m1=m[:n1], n1=n1); print("game tris per hand", len(geo["R"]["T"]))

def C_tri(F, U, R): T, Ut = tri_of_quads(F, U); t, b = raster(Ut, R); k = t >= 0; return T, t[k], b[k]
def ambient(V, F, _=None, rays=24, dist=.05):
    p = cache("hand_ao.npy")
    if os.path.exists(p) and len(np.load(p)) == len(V) and os.path.getmtime(p) > os.path.getmtime(cache("hand.npz")): return np.load(p)
    from mathutils.bvhtree import BVHTree
    tr = BVHTree.FromPolygons(V.tolist(), F.tolist()); N = vnormals(V, F); D = norm(np.random.RandomState(1).normal(size=(rays, 3))); ao = np.ones(len(V))
    for i in range(len(V)):
        o = (V[i] + N[i] * .0006).tolist(); h = 0
        for q in norm(D + N[i] * 1.02):
            r = tr.ray_cast(o, q.tolist(), dist)
            if r[3] is not None: h += 1 - .6 * r[3] / dist
        ao[i] = 1 - h / rays
    ao = laplace(ao[:, None], F, 2, .5)[:, 0]; np.save(p, ao); return ao
if __name__ == "__main__": build(int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else TEX_OUT)
