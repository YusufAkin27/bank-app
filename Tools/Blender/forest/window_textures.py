"""Textures seen through and on the corridor windows. Usage: python3 window_textures.py [sky] [glass] [drip] [leaf] [sill] [mist] [marks] [flash]
T_Ext_NightSky_E       yaw 180 deg x elevation -8..82 deg; clouds from Poly Haven kloppenheim_07_puresky (CC0), graded, moon painted procedurally
T_Ext_RainGlass_*      2 x 2 pane atlas: beads, merging rivulets, edge condensation, dirt, one cracked pane (E = refracted sky in the drops); _M = drip mask
T_Ext_LeafWet_*        one ovate leaf (u across, v base to tip), veins, water film
T_Ext_GlassMarks_*     4 x 4 decal atlas on the room side of the panes: finger prints, hand drags, wipe arcs, scratches, lime drips, cobweb
T_Ext_NightSkyFlash_E  the same clouds lit from inside by a distant bolt
T_Ext_RidgeMist_E      mist colour against height for far / mid / near ridge (columns; the fourth repeats the third)"""
import glob
import sys
from scipy import ndimage as ndi
from tex_core import *

MOON_U, MOON_EL = 0.8156, 13.75     # texture u of the moon (u = (yaw + 180) / 180, yaw -33.2) and elevation in degrees
EL0, EL1 = -8., 82.


def rd(p):
    import bpy
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, "f4"); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3].copy()


FLASH_YAW, FLASH_EL = -25., 17.       # bolt position seen from the corridor middle


def sky(flash=False):
    src = rd(glob.glob(os.path.join(ROOT, "SourceArt/ThirdParty/polyhaven/kloppenheim_07_puresky/*4k.hdr"))[0]); h, w = src.shape[:2]; W, H = (2048, 1024) if flash else (4096, 2048)
    v, u = np.mgrid[0:H, 0:W].astype("f4"); yaw = u / W * 180 - 180; el = EL1 - v / H * (EL1 - EL0); myaw = MOON_U * 180 - 180
    # brightest cloud gap of the photograph (u .60, elevation 36) goes behind the moon; the horizon glow of the source is skipped
    su = (.604 + (yaw - myaw) / 360 * 1.0) % 1.0 * w; se = np.interp(el, [-8, 0, MOON_EL, 52, 82], [17, 23, 35.5, 70, 86]); sv = (90 - se) / 180 * h
    c = np.stack([ndi.map_coordinates(src[..., k], [sv, su], order=1, mode="grid-wrap") for k in range(3)], -1); L = c @ np.array([.25, .55, .20], "f4"); L = np.clip(L + 1.1 * (L - blur(L, 7)) + .8 * (L - blur(L, 2.5)), .02 * L, None); lo = blur(L, 160); det = np.clip(L / lo, .3, 3.2) ** 2.1
    dx = (yaw - myaw) * np.cos(np.radians(el)); d = np.hypot(dx, el - MOON_EL)
    glow = .80 * np.exp(-(d / 2.2) ** 1.1) + .105 * np.exp(-(d / 12) ** 1.2) + .060 * np.exp(-(d / 45) ** 2) + .036; hz = .85 + .35 * np.exp(-np.clip(el, 0, 99) / 9); I = glow * (.25 + .75 * det) * hz
    t = np.clip(I / .20, 0, 1)[..., None]; col = I[..., None] * lerp(np.array([.12, .27, .66], "f4"), np.array([.42, .68, 1.0], "f4"), t ** .8)
    if flash:                                                   # light source inside the clouds behind the bolt; detail stays visible, no flat white
        f = np.hypot((yaw - FLASH_YAW) * np.cos(np.radians(el)), (el - FLASH_EL - 6) * 1.25); I = (.62 * np.exp(-(f / 9) ** 1.2) + .30 * np.exp(-(f / 26) ** 1.3) + .10 * np.exp(-(f / 80) ** 2) + .015) * (.10 + 1.9 * blur((L / lo) ** 1.1 / (1.2 + (L / lo) ** 1.1), 1.2)); t = np.clip(I / .6, 0, 1)[..., None]; col = I[..., None] * lerp(np.array([.42, .50, .95], "f4"), np.array([.86, .90, 1.], "f4"), t); x = np.clip(col / 1.5, 0, 1); save("T_Ext_NightSkyFlash", e=np.where(x < .0031308, x * 12.92, 1.055 * np.clip(x, 1e-6, 1) ** (1 / 2.4) - .055)); return
    # moon: 1.56 degrees (about 42 px in the REF1 framing) like the reference, maria, soft limb, thin cloud veil
    R = .78; r = d / R; mx, my = dx / R, (el - MOON_EL) / R; n = fbm(1024, 5, 2.6, 2, 60); mar = ndi.map_coordinates(ss(.46, .66, n), [(my * .27 + .42) * 1023, (mx * .27 + .55) * 1023], order=1, mode="wrap"); fine = ndi.map_coordinates(fbm(1024, 6, 1.6, 6), [(my * .4 + .5) * 1023, (mx * .4 + .5) * 1023], order=1, mode="wrap")
    disc = ss(1.03, .97, r) * (.80 + .20 * np.sqrt(np.clip(1 - r * r, 0, 1))) * (1 - .34 * mar) * (.90 + .2 * fine); veil = 1.0
    m = (disc * veil)[..., None]; col = col * (1 - .8 * ss(1.03, .97, r)[..., None]) + m * np.array([.74, .90, 1.0], "f4") * 3.35
    col = col + .42 * np.exp(-(np.clip(r - 1, 0, None) / .50))[..., None] * np.array([.5, .75, 1.], "f4") * (r > 1)[..., None]
    x = col / 3.4; s = np.where(x < .0031308, x * 12.92, 1.055 * np.clip(x, 1e-6, 1) ** (1 / 2.4) - .055); s = s + np.random.default_rng(1).normal(0, .0028, s.shape[:2])[..., None]; save("T_Ext_NightSky", e=s)


def rain_layer(S, M, seed):
    """Beads and rivulets on an M metre square, tileable. Sizes in mm. Returns film alpha, emission, height normal parts, masks."""
    ar = (M / .9) ** 2
    px = S / (M * 1000); r = np.random.default_rng(seed); H = np.zeros((S, S), "f4"); trk = np.zeros((S, S), "f4"); ph = np.zeros((S, S), "f4"); yy, xx = np.mgrid[0:S, 0:S].astype("f4")

    def drop(cx, cy, a, b, hgt, sag=.0, wob=0.):
        k = int(max(a, b) * 1.5) + 2; iy = np.arange(int(cy) - k, int(cy) + k + 1); ix = np.arange(int(cx) - k, int(cx) + k + 1); Y, X = np.meshgrid(iy - cy, ix - cx, indexing="ij"); th = np.arctan2(Y, X); q = 1 + wob * (np.sin(2 * th + cx) * .6 + np.sin(3 * th + cy) * .4); s = 1 + sag * Y / b; d = (X / (a * q * s)) ** 2 + (Y / (b * q)) ** 2; hh = hgt * np.sqrt(np.clip(1 - d, 0, 1)); w = np.ix_(iy % S, ix % S); H[w] = np.maximum(H[w], hh)
    # rivulets: slow meander, width pulses, breaks up into beads, fat head
    clear = np.zeros((S, S), "f4")
    for i in range(int(380 * M / .9)):
        x = r.random() * S; y = r.random() * S; L = min(S * .98, (90 + r.exponential(330)) * px); w = r.choice([.45, .7, 1.1, 1.8], p=[.50, .32, .14, .04]) * r.uniform(.8, 1.2); n = int(L); drift = np.cumsum(ndi.gaussian_filter1d(r.normal(0, 1, n + 60), 26)[:n]) * .085; kinks = np.cumsum((r.random(n) < .008) * r.normal(0, 2.8, n)); kinks = ndi.gaussian_filter1d(kinks, 3); X = x + drift + kinks; Y = y + np.arange(n)
        g = ndi.gaussian_filter1d(r.random(n + 40), 9)[:n]; g = (g - g.min()) / (np.ptp(g) + 1e-6); cont = r.random() < .45; W = w * px * (.55 + .7 * g) * np.interp(np.arange(n), [0, n * .12, n], [.35, .9, 1]); on = np.ones(n) if cont else ss(.30, .46, g); p = r.random()
        for k in range(0, n, 1):
            ww = W[k] * on[k]
            if ww < .35:
                continue
            c = int(np.ceil(ww)) + 1; ix = np.arange(int(X[k]) - c, int(X[k]) + c + 1); q = 1 - ((ix - X[k]) / ww) ** 2; hh = np.sqrt(np.clip(q, 0, 1)) * ww * .55; row = int(Y[k]) % S; H[row, ix % S] = np.maximum(H[row, ix % S], hh); trk[row, ix % S] = 1; ph[row, ix % S] = p
        for k in range(0, n, 3):
            c = int(3.2 * px + w * px * 2); ix = np.arange(int(X[k]) - c, int(X[k]) + c + 1); row = np.arange(int(Y[k]) - 1, int(Y[k]) + 2) % S; clear[np.ix_(row, ix % S)] = np.maximum(clear[np.ix_(row, ix % S)], np.exp(-((ix - X[k]) / (c * .55)) ** 2)[None])
        a = max(1.3, w * 1.25) * px; drop(X[-1], Y[-1], a, a * r.uniform(1.25, 1.8), a * .75, .22, .06)
    # beads: density follows a soft noise and avoids the cleaned tracks
    dn = fbm(S, seed + 9, 2.4, 2, 24)
    for cnt, lo, hi, flat in ((26000, .35, .75, .55), (6000, .75, 1.3, .6), (1700, 1.3, 2.4, .62), (90, 2.3, 3.6, .55)):
        cnt = int(cnt * ar); X, Y = r.random(cnt) * S, r.random(cnt) * S; ok = (r.random(cnt) < ss(.25, .72, dn[Y.astype(int), X.astype(int)]) * 1.1 + .1) & (r.random(cnt) > clear[Y.astype(int), X.astype(int)] * 1.05); X, Y = X[ok], Y[ok]; A = r.uniform(lo, hi, len(X)) * px
        for x, y, a in zip(X, Y, A):
            drop(x, y, a, a * r.uniform(.95, 1.45), a * flat, .12 if lo > 1 else 0, .10 if lo > 1 else .04)
    Hs = ndi.gaussian_filter(H, .55, mode="wrap"); wet = ss(.10, .55, Hs); gx = (np.roll(Hs, -1, 1) - np.roll(Hs, 1, 1)) * .5; gy = (np.roll(Hs, -1, 0) - np.roll(Hs, 1, 0)) * .5; nz = 1 / np.sqrt(1 + gx * gx + gy * gy); nx, ny = -gx * nz, -gy * nz
    # what a drop shows: the inverted scene. Lower part = sky, upper part = dark ground, plus a small hot glint of the moon
    sky_ = ss(-.05, .75, ny) ; rim = ss(.45, .9, np.hypot(nx, ny)) * ss(-.2, .5, ny); lum = wet * (.10 + .62 * sky_ + .45 * rim); gl = np.exp(-(((nx + .30) / .17) ** 2 + ((ny - .50) / .17) ** 2)); var = .35 + 1.3 * fbm(S, seed + 12, 1.5, 3, 200) ** 1.5; lum = lum * var; lum = lum * (1.1 + 1.7 * trk * ss(.4, .8, fbm(S, seed + 15, 1.6, 3, ay=.15))); e = lum[..., None] * np.array([.42, .64, .95], "f4") + (gl * wet * (.7 + 1.5 * var))[..., None] * np.array([.8, .93, 1.], "f4")
    film = fbm(S, seed + 13, 2.2, 2) ; streak = fbm(S, seed + 14, 1.8, 2, ay=.06); dirt = np.clip(ss(.52, .95, film) * .05 + ss(.55, .9, streak) * .045, 0, 1); al = np.clip(np.maximum(dirt, wet * (.16 + .62 * np.clip(lum + gl, 0, 1))), 0, 1)
    return dict(al=al, e=np.clip(e, 0, 1), nx=nx, ny=ny, nz=nz, wet=wet, film=film, trk=trk, ph=ph)


def pane(c, C):
    r = np.random.default_rng(77 + c); y, x = np.mgrid[0:C, 0:C].astype("f4") / (C - 1); R = rain_layer(C, .68, 300 + c * 11)
    n1, n2, n3 = fbm(C, 80 + c, 2.4, 2, 30), fbm(C, 90 + c, 1.2, 20), fbm(C, 100 + c, 2., 3, ay=.12); d = np.minimum.reduce([x, 1 - x, y, 1 - y]); db = 1 - y; wv = (n1 - .5) * .16
    cond = np.exp(-np.clip(d + wv * .5, 0, 1) / .040) * .34 + np.exp(-np.clip(db + wv, 0, 1) / .13) * .30 + np.exp(-np.clip(np.minimum(x, 1 - x) + wv, 0, 1) / .06) * .10; cond *= (.55 + .9 * n2) * (.25 + .75 * ss(.10, .60, n1 + .1)); runs = ss(.62, .80, n3) * ss(.02, .4, y) * .55; cond = cond * (1 - runs)
    cor = np.minimum.reduce([np.hypot(x - a, y - b) * k for a, b, k in ((0, 1, 1), (1, 1, 1.05), (0, 0, 1.6), (1, 0, 1.6))]); dirt = np.clip(np.exp(-np.clip(cor + wv * .6, 0, 2) / .055) * .75 + np.exp(-np.clip(d, 0, 1) / .008) * .55, 0, .9) * (.5 + .8 * n2)
    col = np.zeros((C, C, 3), "f4") + np.array([.58, .66, .74], "f4"); col = mixc(col, (.16, .14, .11), np.clip(dirt / (dirt + cond + 1e-4), 0, 1)); a = np.clip(cond + dirt * (1 - cond), 0, 1); h = n2 * .3
    em = np.zeros((C, C, 3), "f4")
    B = np.zeros((C, C), "f4")
    for cnt, ra in ((16000, 1.0), (6000, 1.5), (3200, 2.3), (900, 3.3)):
        px_, py_ = r.random(cnt), r.random(cnt); dd = np.minimum.reduce([px_, 1 - px_, py_]); w = np.clip(np.exp(-dd / .030) * .6 + np.exp(-(1 - py_) / .10) * .9 + .02, 0, 1); ok = r.random(cnt) < w; X, Y = (px_[ok] * (C - 1)).astype(int), (py_[ok] * (C - 1)).astype(int); q = np.zeros((C, C), "f4"); q[Y, X] = r.uniform(.3, 1., len(X)); B = np.maximum(B, ndi.gaussian_filter(q, ra * 1.1) * 2 * np.pi * (ra * 1.1) ** 2)
    B = np.clip(B, 0, 1); low = np.clip(B - ndi.shift(B, (-1.3, 0), order=1), 0, 1); a = np.maximum(a, B * .55); em = em + (low * 2.2 + B * .22)[..., None] * np.array([.50, .72, 1.], "f4") * .75; h = h + B * 3
    if c == 3:                                                  # impact near the lower right, radial cracks with a few concentric arcs
        P = np.array([.70, .66]); crk = np.zeros((C, C), "f4"); segs = []
        from PIL import ImageDraw
        im = Image.new("L", (C * 2, C * 2), 0); dr = ImageDraw.Draw(im); rays = np.sort(r.random(11) * 2 * np.pi) + 0; ends = []
        for t0 in rays:
            p = P.copy(); t = t0; pts = [p.copy()]; Lr = r.uniform(.35, 1.3)
            while Lr > 0 and -.05 < p[0] < 1.05 and -.05 < p[1] < 1.05:
                s = r.uniform(.03, .10); t += r.normal(0, .10); p = p + s * np.array([np.cos(t), np.sin(t)]); pts.append(p.copy()); Lr -= s
            dr.line([tuple(q * C * 2) for q in pts], fill=255, width=5); ends.append(pts)
        for a0, b0 in zip(ends, ends[1:] + ends[:1]):
            for k in (1, 2):
                if len(a0) > k and len(b0) > k and r.random() < .62:
                    dr.line([tuple(a0[k] * C * 2), tuple((a0[k] + b0[k]) * C + r.normal(0, 8, 2)), tuple(b0[k] * C * 2)], fill=200, width=3)
        crk = np.asarray(im.resize((C, C), Image.LANCZOS), "f4") / 255; side = np.clip(np.roll(crk, 1, 1) - np.roll(crk, -1, 1) + .5, 0, 1); glint = crk * (.25 + .9 * side) * (.4 + fbm(C, 120, 1.4, 3, 60)); a = np.maximum(a, crk * .75); em = em + glint[..., None] * np.array([.55, .78, 1.], "f4") * .8; col = mixc(col, (.45, .52, .56), crk); h = h + crk * 4
    keep = 1 - R["wet"]; bc = mixc(mixc(np.zeros((C, C, 3), "f4") + np.array([.34, .37, .38], "f4"), col, np.clip(a * 3, 0, 1)), (.05, .07, .09), R["wet"]); al = np.maximum(R["al"], a); al = np.round(al * 85) / 85; bc = np.round(bc * 32) / 32; ha = np.clip(a, 1e-3, 1)[..., None]; E = np.maximum(R["e"], np.clip(em * .55, 0, 1)); E = E * (E.max(-1, keepdims=True) > .004); nh = normal(h, .6) * 2 - 1; n = np.stack([R["nx"] + nh[..., 0] * keep, R["ny"] + nh[..., 1] * keep, R["nz"]], -1); n = n / np.linalg.norm(n, axis=-1, keepdims=True); ro = lerp(.05 + .22 * ss(.4, .8, R["film"]) + .35 * np.clip(a * 1.2, 0, 1), .03, R["wet"])
    return dict(bc=bc.astype("f4"), al=al, e=np.clip(E, 0, 1) ** .4545, n=n * .5 + .5, ro=np.clip(ro, .03, 1))


def glass(C=2048):
    """2 x 2 atlas, one pane (0.68 m) per cell: rain layer, edge condensation and beads, corner dirt; cell 3 is cracked. E 4096, the rest 2048."""
    P = [pane(c, C) for c in range(4)]; T = lambda k: np.concatenate([np.concatenate([P[0][k], P[1][k]], 1), np.concatenate([P[2][k], P[3][k]], 1)], 0)
    save("T_Ext_RainGlass", e=T("e")); save("T_Ext_RainGlass", bc=T("bc"), n=T("n"), orm=(np.ones((2 * C, 2 * C), "f4"), T("ro"), np.zeros((2 * C, 2 * C), "f4")), alpha=T("al"), size=C)


def drip():
    """0.9 m tile in the channel order of T_BS_Streaks (RG normal, B coverage, A phase): running water in M_Glass."""
    R = rain_layer(1024, .9, 42); k = ndi.gaussian_filter(R["trk"], .8, mode="wrap"); k = k / max(k.max(), 1e-6); mk = np.stack([R["nx"] * R["trk"] * .5 + .5, R["ny"] * R["trk"] * .5 + .5, k, R["ph"]], -1); Image.fromarray((np.clip(mk, 0, 1) * 255).astype("u1")).save(os.path.join(TEX, "T_Ext_RainGlass_M.png"), compress_level=9)


def marks(C=512):
    """BC + alpha, N, ORM, E. Cells (left to right, top to bottom): 0-3 finger tips 10 cm, 4-5 hand drag 22 cm, 6-7 wipe arc 45 cm, 8-11 scratches 18 cm, 12-13 lime drips 25 cm, 14 cobweb 20 cm, 15 dead insect specks 15 cm."""
    from PIL import ImageDraw
    Y, X = np.mgrid[0:C, 0:C].astype("f4"); A = np.zeros((4 * C, 4 * C), "f4"); Ht = np.zeros_like(A); G = np.zeros_like(A)

    def finger(r, cx, cy, a, sc=1.):
        """One print: whorl ridges 0.5 mm apart (2.6 px), patchy contact."""
        ca, sa = np.cos(a), np.sin(a); x, y = (X - cx) * ca + (Y - cy) * sa, -(X - cx) * sa + (Y - cy) * ca; w = 40 * sc; h = 54 * sc; d = (x / w) ** 2 + (y / h) ** 2; n = fbm(C, int(r.integers(9999)), 2.2, 3, 40); ph = np.hypot(x * 1.25 + 9 * (n - .5) * 6, (y - 12) * .8 + 14 * (n - .5) * 5); rid = .5 + .5 * np.sin(ph / 2.75 * 2 * np.pi / 2.1); patch = ss(.28, .62, fbm(C, int(r.integers(9999)), 1.8, 4, 60)); return ss(1., .72, d) * patch * (.30 + .70 * rid)

    def strokes(r, items, width):
        im = Image.new("L", (C * 2, C * 2), 0); dr = ImageDraw.Draw(im)
        for pts, w, v in items:
            dr.line([tuple(p * 2) for p in pts], fill=int(v * 255), width=max(1, int(w * 2)))
        return np.asarray(im.resize((C, C), Image.LANCZOS), "f4") / 255
    for c in range(16):
        r = np.random.default_rng(4200 + c); edge = ss(0, .10, np.minimum.reduce([X, C - 1 - X, Y, C - 1 - Y]) / C); g = 0 * X; h = 0 * X
        if c < 4:
            a = np.maximum.reduce([finger(r, C * (.24 + .19 * i + r.normal(0, .012)), C * (.50 - .15 * np.sin(i * 1.05 + .3) + r.normal(0, .02)), r.normal(0, .15) + (i - 1.5) * .12, r.uniform(.85, 1.05)) * r.uniform(.5, 1.) for i in range(4 - c % 2)]) * .55
            if c > 1:                                           # slipped finger: short smear below the print
                sm = ndi.gaussian_filter1d(a, 26, axis=0, mode="constant"); a = np.maximum(a * .8, np.roll(sm, 34, 0) * .9)
        elif c < 6:                                             # four fingers dragged down, palm above
            a = 0 * X; st = fbm(C, 700 + c, 1.5, 6, ay=.02)
            for i in range(4):
                cx = C * (.26 + .16 * i) + 16 * np.sin(Y / C * 2.2 + i) * (1 if c == 4 else -1); y0 = C * (.20 + .05 * abs(i - 1.4)); L = C * r.uniform(.45, .65); yt = y0 + 26 * (1 - np.sqrt(np.clip(1 - ((X - cx) / 21) ** 2, 0, 1))); a = np.maximum(a, np.exp(-((X - cx) / 16) ** 4) * ss(0, 9, Y - yt) * ss(y0 + L, y0 + L * .30, Y + 60 * (st - .5)) * (.10 + 1.0 * ss(.2, .8, st)))
            a = a * .5
        elif c < 8:                                             # cloth wipe: thin concentric arcs
            cx, cy = (C * .1, C * 1.05) if c == 6 else (C * .95, C * 1.1); R = np.hypot(X - cx, Y - cy) + 5 * fbm(C, 720 + c, 2.4, 2, 12); ln = np.interp(R, np.arange(C * 2), ndi.gaussian_filter1d(r.random(C * 2), .8)); ln = ss(.52, .80, ln); a = ln * ss(C * .35, C * .55, R) * ss(C * 1.02, C * .80, R) * (.3 + .9 * fbm(C, 730 + c, 2, 3)) * .22
        elif c < 12:                                            # light scratches, a main direction and some strays
            m = r.uniform(0, 3.14); it = []
            for i in range(26):
                t = m + r.normal(0, .16) if i < 20 else r.uniform(0, 3.14); p = r.uniform(.1, .9, 2) * C; L = r.exponential(70) + 25; k = r.normal(0, .0012); s_ = np.linspace(-L / 2, L / 2, 14); it.append((np.stack([p[0] + np.cos(t + k * s_) * s_, p[1] + np.sin(t + k * s_) * s_], -1), .5 if i % 5 else 1., r.uniform(.25, .9)))
            a = strokes(r, it, 1) * (.35 + .8 * fbm(C, 740 + c, 1.6, 4)); h = -a * 1.6; g = a * .8; a = a * .75
        elif c < 14:                                            # lime left by drips that dried
            a = 0 * X
            for i in range(9):
                cx = r.uniform(.12, .88) * C + 5 * np.sin(Y / 60 + i); w = r.uniform(2.5, 7); y1 = r.uniform(.45, .95) * C; q = np.abs(X - cx) / w; ring = np.exp(-((q - 1) / .28) ** 2) + .25 * (q < 1); a = np.maximum(a, ring * ss(0, 60, Y) * ss(y1, y1 - 14, Y) * r.uniform(.4, 1))
            a = a * (.3 + .8 * fbm(C, 760 + c, 1.7, 5)) * .5
        elif c == 14:                                           # cobweb in the upper left corner
            it = []; rays = np.linspace(.02, 1.55, 9) + r.normal(0, .03, 9); E_ = [r.uniform(.62, .95) * C for _ in rays]
            it += [(np.array([[2, 2], [2 + np.cos(t) * L, 2 + np.sin(t) * L]]), .6, .75) for t, L in zip(rays, E_)]
            for k in range(13):
                f = .10 + k * .068 + r.normal(0, .008)
                for t0, L0, t1, L1 in zip(rays, E_, rays[1:], E_[1:]):
                    if r.random() < .88:
                        q = np.linspace(0, 1, 6)[:, None]; p0, p1 = [np.array([np.cos(t), np.sin(t)]) * L * f for t, L in ((t0, L0), (t1, L1))]; it.append((p0 + (p1 - p0) * q * 1. - (p0 + p1) * .5 * .10 * 4 * q * (1 - q), .45, .55))
            a = strokes(r, it, 1) * (.5 + .7 * fbm(C, 780, 1.5, 6)); g = a * .5; edge = ss(0, .06, np.minimum(C - 1 - X, C - 1 - Y) / C); a = a * .9
        else:
            a = 0 * X
            for i in range(34):
                cx, cy = r.normal(.5, .18, 2) * C; a = np.maximum(a, np.exp(-(((X - cx) / r.uniform(1.5, 4)) ** 2 + ((Y - cy) / r.uniform(1.5, 5)) ** 2)))
            a = a * .7
        s_ = np.s_[c // 4 * C:(c // 4 + 1) * C, c % 4 * C:(c % 4 + 1) * C]; A[s_] = np.clip(a, 0, 1) * edge; Ht[s_] = h * edge; G[s_] = np.maximum(g, a * .35) * edge
    dark = np.zeros_like(A); dark[3 * C:, 3 * C:] = 1; bc = np.where(dark[..., None] > 0, np.array([.05, .04, .03], "f4"), np.array([.46, .49, .50], "f4")); save("T_Ext_GlassMarks", bc=bc, n=normal(Ht, 1.), orm=(np.ones_like(A), .32 + .4 * A, np.zeros_like(A)), alpha=A, e=(G * (1 - dark))[..., None] ** .4545 * np.array([.72, .86, 1.], "f4"))


def leaf(S=512):
    y, x = np.mgrid[0:S, 0:S].astype("f4") / (S - 1); u = (x - .5) * 2; v = 1 - y; mid = np.exp(-(np.abs(u) / .022) ** 1.5); side = np.zeros_like(u)
    for k in range(9):
        c = .06 + k * .098; side = np.maximum(side, np.exp(-(np.abs(v - (c + .30 * np.abs(u) ** 1.25)) / .0075) ** 1.6) * (1 - np.abs(u) * .5))
    fine = fbm(S, 31, 1.4, 14); w = worley(S, 900, 32)[0]; net = np.exp(-((w[1] - w[0]) / .004)); big = fbm(S, 33, 2.4, 2, 20); g = ramp(big * .7 + fine * .3, [(0, (.10, .17, .075)), (.5, (.17, .27, .11)), (1, (.27, .36, .15))]); g = mixc(g, (.42, .48, .26), np.clip(mid * .75 + side * .45 + net * .10, 0, 1)); sp = ss(.72, .80, fbm(S, 34, 1.6, 6)); g = mixc(g, (.20, .13, .06), sp * .7); g = g * (1 - .25 * ss(.7, 1, np.abs(u)))[..., None]
    h = -mid * 1.2 - side * .8 - net * .15 + (np.sin((v - .30 * np.abs(u) ** 1.25) * 64) * .5) * .35 * (1 - mid); dr = np.zeros((S, S), "f4"); r = np.random.default_rng(3)
    for _ in range(90):
        a = r.uniform(3, 9); cx, cy = r.random(2) * S; d = ((x * S - cx) / a) ** 2 + ((y * S - cy) / (a * 1.15)) ** 2; dr = np.maximum(dr, np.sqrt(np.clip(1 - d, 0, 1)) * a * .35)
    film = ss(.35, .62, fbm(S, 35, 2., 2, 40)); n = normal(blur(h, .8) * 1.0 + dr, 1.1); save("T_Ext_LeafWet", bc=g, n=n, orm=(np.clip(1 - .3 * mid, 0, 1), np.clip(lerp(.55, .38, film) - .26 * (dr > .3), .10, 1), 0 * u))


def sill(W=2048, H=256):
    """Water on the window sill (upper 3/4: sill top, lower 1/4: steel rail). BC alpha = film, N = drops and film edge; 2.6 m wide."""
    y, x = np.mgrid[0:H, 0:W].astype("f4"); f = lambda s, b=2.2, lo=2, hi=None: fbm(W, s, b, lo, hi)[:H]
    v = y / (H * .75); p = f(201, 2.3, 6, 120) * .75 + f(202, 1.7, 30) * .25; film = ss(.50, .56, p + .16 * (1 - np.clip(v, 0, 1)) - .04); film[int(H * .75):] = ss(.46, .55, f(203, 1.8, 14)[int(H * .75):]); hgt = blur(film, 2.2) * 2.2; r = np.random.default_rng(8); D = np.zeros((H, W), "f4")
    for _ in range(1500):
        a = r.uniform(1.2, 2.6) * (2.0 if r.random() < .10 else 1); cx, cy = r.random() * W, r.random() * H; k = int(a) + 2; iy = np.clip(np.arange(int(cy) - k, int(cy) + k + 1), 0, H - 1); ix = np.arange(int(cx) - k, int(cx) + k + 1) % W; yy, xx = np.meshgrid(iy - cy, np.arange(int(cx) - k, int(cx) + k + 1) - cx, indexing="ij"); d = (xx / a) ** 2 + (yy / a) ** 2; w = np.ix_(iy, ix); D[w] = np.maximum(D[w], np.sqrt(np.clip(1 - d, 0, 1)) * a * .55)
    dm = np.clip(D, 0, 1); wet = np.maximum(film, dm); n = normal(hgt + D + f(204, 1.6, 20) * .5 * film, 1.0); damp = ss(.30, .55, p); save("T_Ext_SillWet", bc=np.zeros((H, W, 3), "f4") + np.array([.045, .045, .042], "f4"), n=n, orm=(np.ones((H, W), "f4"), lerp(lerp(.75, .32, damp), .035, wet), np.zeros((H, W), "f4")), alpha=np.clip(.10 + .22 * damp + .22 * film + .15 * dm, 0, 1))


def mist():
    """v = height above the foot of the ridge (0..1). Emission stands for moonlit mist in front of the slope; black trees keep their silhouette on the crest."""
    H, W = 512, 512; v = np.linspace(1, 0, H)[:, None]; n = fbm(512, 61, 2.6, 2); e = np.zeros((H, W, 3), "f4")
    for i, (top, bot, c) in enumerate((((.075), .125, (.28, .52, 1.0)), (.036, .056, (.21, .49, 1.0)), (.0130, .044, (.22, .50, .95)), (.0042, .024, (.22, .50, .95)))):
        s = np.s_[:, i * 128:(i + 1) * 128]; f = top + (bot - top) * np.clip(1 - v / .85, 0, 1) ** 1.6 * (.75 + .5 * n[s]); e[s] = f[..., None] * np.array(c, "f4")
    save("T_Ext_RidgeMist", e=np.where(e < .0031308, e * 12.92, 1.055 * np.clip(e, 1e-6, 1) ** (1 / 2.4) - .055))


if __name__ == "__main__":
    J = dict(sky=sky, glass=glass, drip=drip, leaf=leaf, marks=marks, flash=lambda: sky(True), sill=sill, mist=mist); a = sys.argv[1:] or list(J); import time
    for k in a:
        t = time.time(); J[k](); print(k, "%.0fs" % (time.time() - t), flush=True)
