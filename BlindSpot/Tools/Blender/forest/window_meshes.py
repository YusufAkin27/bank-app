"""Meshes outside and on the corridor windows. Usage: python3 window_meshes.py [glass putty sky ridges ground sprays sill tree night rain bolt]
Corridor frame (Blender metres): x along the corridor, outside = +Y (UE -Y), glazing plane y = .20. Pivots: glass = window bay (as SM_Hos_WindowGlass_260);
sky and ridges = corridor midpoint at floor level (UE 1300, 0, 0); sprays = attachment point, growing along +X, room side -Y; rain = lower left near corner."""
import sys
from geo import *
import scipy.ndimage as ndi

XS, ZS = (.50, 1.12, 1.80, 2.48, 3.10), (.95, 1.52, 2.20, 2.86)


def cellv(c, u, v, inset=.004):
    """UV inside cell c of a 2 x 2 atlas (0 = top left)."""
    return ((c % 2) + inset + u * (1 - 2 * inset)) / 2, (1 - c // 2 + inset + v * (1 - 2 * inset)) / 2


HW, HZ = (.058, .023, .047, .023, .058), (.068, .023, .028, .058)      # half widths of the steel in front of the pane edges (hero/window.py)
MARKS = {0: .10, 1: .10, 2: .10, 3: .10, 4: .22, 5: .22, 6: .45, 7: .45, 8: .18, 9: .18, 10: .20, 11: .16, 12: .25, 13: .25, 14: .20, 15: .15}


def uv_pane(c, f):
    return lambda u, v: cellv(c, 1 - u if f else u, v)


def broken(g, x0, x1, z0, z1, r):
    """Pane with a missing piece: both faces, the 4 mm green edge round the hole, loose shards on the sill. Hole centre = impact point of atlas cell 3."""
    w, h = x1 - x0, z1 - z0; cu, cv = .70, .34; n = 23; th = np.sort(np.r_[(np.arange(n) + r.uniform(-.38, .38, n)) / n * 2 * np.pi]); rad = np.interp(np.arange(n), np.arange(0, n + 1, 1), np.abs(r.normal(.0, .055, n + 1)) + .085) * np.where(np.arange(n) % 3 == 0, 1.75, 1.); H = np.stack([cu + np.cos(th) * rad, cv + np.sin(th) * rad * w / h], -1); H = np.clip(H, .03, .97)
    B = []
    for t in th:                                                # ray from the hole centre to the pane border
        c, s = np.cos(t), np.sin(t) * w / h; k = min([q for q in ((1 - cu) / c if c > 0 else -cu / c, (1 - cv) / s if s > 0 else -cv / s) if q > 0]); B.append([cu + c * k, cv + s * k])
    B = np.clip(np.array(B), 0, 1); ring, bd = [], []
    for i in range(n):
        ring.append(H[i]); bd.append(B[i]); a, b = B[i], B[(i + 1) % n]
        if abs(a[0] - b[0]) > 1e-6 and abs(a[1] - b[1]) > 1e-6:   # the border turns a corner between two rays
            q = [p for p in ((a[0], b[1]), (b[0], a[1])) if p[0] in (0., 1.) and p[1] in (0., 1.)]; q = q[0] if q else (round(a[0]), round(a[1])); ring.append((H[i] + H[(i + 1) % n]) / 2); bd.append(np.array(q, float))
    ring, bd = np.array(ring), np.array(bd); m = len(ring); W = lambda P, y: np.stack([x0 + P[:, 0] * w, np.full(len(P), y), z0 + P[:, 1] * h], -1); U = lambda P: np.array([cellv(3, *p) for p in P]); q = np.arange(m); q2 = (q + 1) % m; F = np.stack([q, q2, q2 + m, q + m], -1)
    g.add(np.r_[W(ring, .206), W(bd, .206)], F, np.r_[U(ring), U(bd)], "MI_Hos_WindowGlass"); a = np.r_[q, 0]; P = W(ring, .206)[a]; g.grid(np.stack([P, P - [0, .004, 0]], 1), np.stack([np.arange(m + 1) * .05, np.arange(m + 1) * .05 + .02], -1)[:, None].repeat(2, 1), "MI_Hos_GlassEdge")
    for i in range(9):                                          # shards: thin prisms on the sill and one leaning against the rail
        c = np.array([x0 + cu * w + r.normal(-.05, .13), r.uniform(-.01, .12), .9465]); k = r.integers(3, 6); t = np.sort(r.random(k)) * 6.28; q = r.uniform(.012, .045) * r.uniform(.5, 1.2, k); T = np.stack([np.cos(t) * q, np.sin(t) * q, 0 * t], -1) + c
        g.add(np.r_[T + [0, 0, .004]], np.array([[0, j, j + 1, j + 1] for j in range(1, k - 1)]), T[:, :2] * 3 % 1 * .4 + .05, "MI_Hos_GlassEdge"); a = np.r_[np.arange(k), 0]; g.grid(np.stack([T[a] + [0, 0, .004], T[a]], 1), np.zeros((k + 1, 2, 2)) + .1, "MI_Hos_GlassEdge")


def glass():
    """Twelve panes per window. Outer face (rain, dirt, condensation) at y .206, marks on the room face 4 mm nearer, so finger prints and drops shift against each other."""
    for n, (nm, crack) in enumerate((("A", None), ("B", (2, 0)), ("C", None), ("D", (1, 1)), ("E", (2, 1)))):
        bs.reset(); g = Geo(); r = np.random.default_rng(500 + n)
        for i in range(4):
            for j in range(3):
                x0, x1, z0, z1 = XS[i], XS[i + 1], ZS[j], ZS[j + 1]; t = r.normal(0, .0011, 4)
                if nm == "E" and crack == (i, j):
                    broken(g, x0, x1, z0, z1, r); continue
                P = np.array([[[x0, .206 + t[0], z0], [x0, .206 + t[1], z1]], [[x1, .206 + t[2], z0], [x1, .206 + t[3], z1]]]); c = 3 if crack == (i, j) else r.integers(3); f = r.random() < .5
                U = np.array([[cellv(c, 1. if f else 0., 0.), cellv(c, 1. if f else 0., 1.)], [cellv(c, 0. if f else 1., 0.), cellv(c, 0. if f else 1., 1.)]]); g.grid(P, U, "MI_Hos_WindowGlass")
                a0, a1, b0, b1 = x0 + HW[i], x1 - HW[i + 1], z0 + HZ[j], z1 - HZ[j + 1]; S = []
                S += [(int(r.integers(6)), .75 if j < 2 else .15), (int(r.integers(6, 8)), .45), (int(r.integers(8, 12)), .9), (int(r.integers(12, 14)), .5), (14, .22), (15, .4)]
                for l, (k, pr) in enumerate(S):
                    if r.random() > pr:
                        continue
                    s = MARKS[k] * r.uniform(.85, 1.2); s = min(s, a1 - a0 - .01, b1 - b0 - .01); cx, cz = r.uniform(a0, a1 - s), r.uniform(b0, b1 - s) if k > 5 or j else r.uniform(b0, b0 + (b1 - b0 - s) * .8); m = r.random() < .5
                    if k == 14:
                        cx, cz = (a1 - s if m else a0), b1 - s
                    if k in (12, 13):
                        cz = b1 - s
                    y = .2020 - .00025 * l + t.mean(); P = np.array([[[cx, y, cz], [cx, y, cz + s]], [[cx + s, y, cz], [cx + s, y, cz + s]]]); q = .012; ua, ub = ((k % 4) + (1 - q if m else q)) / 4, ((k % 4) + (q if m else 1 - q)) / 4; va, vb = (3 - k // 4 + q) / 4, (4 - k // 4 - q) / 4; g.grid(P, np.array([[[ua, va], [ua, vb]], [[ub, va], [ub, vb]]]), "MI_Hos_GlassMarks")
        export_small(g.finish("SM_Ext_WindowGlass_" + nm), "box")


def putty():
    """Old glazing compound on both faces of the glass: dark cracked putty outside, a later silicone repair with an uneven thumb-drawn edge inside."""
    for k in range(2):
        bs.reset(); g = Geo(); r = np.random.default_rng(610 + k)
        for i in range(4):
            for j in range(3):
                a0, a1, b0, b1 = XS[i] + HW[i], XS[i + 1] - HW[i + 1], ZS[j] + HZ[j], ZS[j + 1] - HZ[j + 1]
                for side, (p, q, inn) in enumerate((((a0, b0), (a1, b0), (0, 1)), ((a0, b1), (a1, b1), (0, -1)), ((a0, b0), (a0, b1), (1, 0)), ((a1, b0), (a1, b1), (-1, 0)))):
                    for face in ("out", "in"):
                        if face == "in" and r.random() > (.55 if side != 1 else .3):
                            continue
                        L = np.hypot(q[0] - p[0], q[1] - p[1]); n = max(8, int(L / .012)); t = np.linspace(0, 1, n); nz_ = lambda s: ndi.gaussian_filter1d(r.normal(0, 1, n + 40), s)[20:-20] * s ** .5 * 1.9
                        w = (.0075 + .0022 * nz_(2.2) + .0014 * nz_(.8)) if face == "out" else (.0085 + .0036 * nz_(3.5)); gap = (nz_(3) > 1.35) if face == "out" else (t < r.uniform(-.2, .3)) | (t > r.uniform(.7, 1.2)); w = np.where(gap, .0006, np.clip(w, .002, .020)); hgt = np.where(gap, .0002, (.0020 if face == "out" else .0013) * (1 + .3 * nz_(1.5))); hgt = np.clip(hgt, .0002, .004)
                        o = np.array([p[0], 0, p[1]]) + np.outer(t, [q[0] - p[0], 0, q[1] - p[1]]); d = np.array([inn[0], 0, inn[1]]); y0, sg = (.2068, 1) if face == "out" else (.2012, -1); prof = ((-.006, 0.), (-.004, 1.), (.45, 1.05), (.85, .62), (1., 0.)); P = []
                        for f, hh in prof:
                            off = np.full(n, f) if f < 0 else f * w; P.append(o + d * off[:, None] + np.stack([0 * t, y0 + sg * hh * hgt, 0 * t], -1))
                        P = np.stack(P, 1); u = np.stack(np.broadcast_arrays((t * L * 1.5)[:, None], np.linspace(0, .04, len(prof))[None] + r.random() * .9), -1); fl = (np.cross(P[1, 0] - P[0, 0], P[0, 2] - P[0, 0])[1] > 0) != (sg > 0); g.grid(P, u, "MI_Ext_Putty" if face == "out" else "MI_Ext_Silicone", flip=bool(fl))
        export_small(g.finish("SM_Ext_WindowPutty_" + "AB"[k], smooth_angle=50))


def export_small(o, coll="none", **kw):
    """Few triangles: skip the size check of geo.export but keep the view layer sync."""
    bpy.context.view_layer.update(); o.select_set(True); e = bs.export_mesh(o, "Exterior", "meshes_forest", collision=coll, nanite=False, **kw); print(o.name, e["triangles"], "tris", [round(x) for x in e["bounds_cm"]], flush=True)


def sky(R=1500.):
    bs.reset(); g = Geo(); n, m = 97, 37; yaw = np.radians(np.linspace(-180, 0, n)); el = np.radians(np.linspace(-8, 82, m)); Y, E = np.meshgrid(yaw, el, indexing="ij")
    P = np.stack([R * np.cos(Y) * np.cos(E), -R * np.sin(Y) * np.cos(E), R * np.sin(E)], -1); U = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"), -1); g.grid(P, U, "MI_Ext_NightSky"); export_small(g.finish("SM_Ext_NightSky"))


def nz(x, seed, scale, oct=4):
    """Smooth 1D/2D value noise by random sinusoids (cheap, seeded)."""
    r = np.random.default_rng(seed); x = np.atleast_2d(x); s = np.zeros(x.shape[:-1])
    for o in range(oct):
        for _ in range(5):
            a = r.random() * 2 * np.pi; k = 2 ** o / scale * r.uniform(.7, 1.4); s = s + np.sin((x[..., 0] * np.cos(a) + x[..., 1] * np.sin(a)) * k * 2 * np.pi + r.random() * 6.28) * .5 ** o / 5 ** .5
    return s


def ridge_surf(nm, a, t):
    c = RIDGES[nm]; top = c["crest"](a); s = np.clip(t, 0, 1); d = c["d0"] + (c["d1"] - c["d0"]) * t; x, y = d * np.cos(a), d * np.sin(a); rise = s ** .85 * (3 - 2 * s) * .5 + .5 * s ** 1.6; z = c["foot"] + (top - c["foot"]) * rise - np.clip(t - 1, 0, 1) ** 1.3 * 160; z = z + nz(np.stack([x, y], -1), 7 + c["col"], c["d0"] * .22) * (top - c["foot"]) * .055 * np.minimum(1, t * 3); return np.stack([x, y, z], -1)


RIDGES = {"Far": dict(d0=820., d1=1150., crest=lambda a: 176 + 36 * np.sin(a * 2.1 + 2.4) + 20 * np.sin(a * 5.3 + 2.), n=6500, h=(8, 13), col=0, foot=-60., teeth=5),
          "Mid": dict(d0=330., d1=520., crest=lambda a: 77 + 13 * np.sin(a * 2.35 + .35) + 6 * np.sin(a * 7.1 + 1.0) + 3 * np.sin(a * 17), n=11500, h=(6, 11), col=1, foot=-48., teeth=8),
          "Front": dict(d0=42., d1=112., crest=lambda a: -13 + 3 * np.sin(a * 3.7 + 1.) + 2 * np.sin(a * 9.1), n=0, h=(7, 15), col=3, foot=-27., teeth=15),
          "Near": dict(d0=120., d1=235., crest=lambda a: -4 + 9 * np.sin(a * 3.1 + 2.6) + 4 * np.sin(a * 8.3), n=2600, h=(8, 16), col=2, foot=-34., teeth=16)}


def crown(o, k):
    """Outline (left, right, height) with k levels; the bare trunk is cut so that the crown starts near the ground, height 1."""
    z0 = o[0, 2]; z = (o[:, 2] - z0) / (1 - z0); f = 1.12 / (1 - z0) * .8; i = np.unique(np.linspace(0, len(z) - 1, k).astype(int)); jag = np.where(np.arange(len(i)) % 2, .72, 1.)[:, None]; return np.r_[np.c_[o[i, :2] * f * jag, z[i]], [[.003, .003, 1.02]]]


def away(P):
    """Normals towards the hospital and down: the moon stands behind and above the ridges, so they stay unlit silhouettes in every renderer."""
    n = -P * [1, 1, 0]; n = n / np.linalg.norm(n, axis=-1, keepdims=True); return unit(n + [0, 0, -.75])


def ridges():
    from window_firs import outlines
    OUT = outlines()
    for nm, c in RIDGES.items():
        bs.reset(); r = np.random.default_rng(len(nm) * 31 + c["col"]); g = Geo(); na, nd = 150, 26; A = np.linspace(np.radians(-4), np.radians(184), na); T = np.linspace(0, 1.35, nd)

        surf = lambda a, t: ridge_surf(nm, a, t)
        zmax = c["crest"](A).max() + c["h"][1]; vv = lambda z: np.clip((z - c["foot"]) / (zmax - c["foot"]), .002, .998); uc = lambda u: (c["col"] + .04 + .92 * u) / 4
        a, t = np.meshgrid(A, T, indexing="ij"); P = surf(a, t); g.grid(P, np.stack([uc((np.sin(a * 23) * .5 + .5) * .9 + .05), vv(P[..., 2] - 2.5)], -1), "MI_Ext_RidgeMist", flip=True, normals=away(P))
        # trees: 30 % on the crest line, the rest on the slope that faces the hospital
        n = c["n"]; a = r.uniform(A[0], A[-1], n); cr = r.random(n) < .30; t = np.where(cr, r.uniform(.93, 1.03, n), r.random(n) ** .8); B = surf(a, t); clump = nz(B[:, :2], 90 + c["col"], c["d0"] * .10, 3); keep = clump > -.85; pr = [crown(o, c["teeth"]) for o in OUT]; V, Q, U, k0 = [], [], [], 0
        for i in np.nonzero(keep)[0]:
            h = r.uniform(*c["h"]) * (1 + .22 * np.clip(clump[i], -1, 1)) * (1.18 if r.random() < .06 else 1); p = pr[r.integers(24)]; m = len(p); b = B[i] - [0, 0, .05 * h]; yaw0 = a[i] + np.pi / 2 + r.uniform(-.35, .35); uu = uc(r.random()); lean = r.normal(0, .025, 2)
            for f in range(3 if nm == "Front" else 2):
                dx, dy = np.cos(yaw0 + f * np.pi / (3 if nm == "Front" else 2)), np.sin(yaw0 + f * np.pi / (3 if nm == "Front" else 2)); sw = r.random() < .5; Z = p[:, 2] * h; vtx = np.empty((2 * m, 3))
                for s in (0, 1):
                    w = p[:, s ^ sw] * h * (1 if s else -1); vtx[s::2] = np.stack([b[0] + dx * w + lean[0] * Z, b[1] + dy * w + lean[1] * Z, b[2] + Z], -1)
                j = np.arange(m - 1) * 2 + k0; Q.append(np.stack([j, j + 1, j + 3, j + 2], -1)); V.append(vtx); U.append(np.stack([np.full(2 * m, uu), vv(vtx[:, 2] + (vtx[:, 2] - b[2] - .6 * h) * (1.1 if nm in ("Near", "Front") else .5) - 1.)], -1)); k0 += 2 * m
        if V:
            g.add(np.concatenate(V), np.concatenate(Q), np.concatenate(U), "MI_Ext_RidgeMist", normals=away(np.concatenate(V)))
        export(g.finish("SM_Ext_Ridge" + nm, custom=True), "Exterior", "none")


def ground():
    """Overgrown bank below the windows falling into the valley, 90 x 110 m, storey height 4.6 m above the outside ground."""
    bs.reset(); g = Geo(); x = np.linspace(-45, 45, 91); y = .35 + np.linspace(0, 1, 70) ** 1.5 * 115; X, Y = np.meshgrid(x, y, indexing="ij"); Z = gz(X, Y); P = np.stack([X, Y, Z], -1); g.grid(P, P[..., :2], "MI_Ext_BankNight", normals=np.broadcast_to(unit([-.10, -.80, .25]), P.shape)); export(g.finish("SM_Ext_WindowBank", custom=True), "Exterior", "complex")


def gz(X, Y):
    return -4.6 - .05 * Y - 24 * np.clip((Y - 9) / 105, 0, 1) ** 1.35 + nz(np.stack([X, Y], -1), 71, 22.) * .8 * np.clip(Y / 6, 0, 1)


def leafmesh(g, p, d, up, L, r, curl=None):
    """One ovate leaf, 5 x 7 grid. d = stalk to tip direction, up = upper side."""
    nu, nv = 5, 7; u = np.linspace(-1, 1, nu)[:, None]; v = np.linspace(0, 1, nv)[None]; w = .5 * L * r.uniform(.46, .58) * np.sin(np.pi * np.clip(v, 0, 1) ** .78) ** .85 * (1 - .10 * v); w = np.where(v > .999, .001, np.maximum(w, .0012)); F = frame(d, up); cup = r.uniform(.12, .35); c = r.uniform(.15, .55) if curl is None else curl; tw = r.normal(0, .35)
    X = v * L * np.ones_like(u); Y = u * w; Zl = np.abs(u) ** 1.4 * w * cup - c * L * v ** 2 * .5 + .010 * L * np.sin(v * 15 + u * 3) * np.abs(u); ca, sa = np.cos(tw * v), np.sin(tw * v); Q = np.stack([X, Y * ca - Zl * sa, Y * sa + Zl * ca], -1) @ F.T + p; g.grid(Q, np.stack([np.broadcast_to(u * .5 + .5, X.shape), np.broadcast_to(v, X.shape)], -1), "MI_Ext_LeafWet")


def spray(g, r, L=1.7, M=None, dens=1., leaf=(.075, .125), droop=.22):
    """Leafy branch along +X, drooping tips, alternate twigs that end in a hanging tuft."""
    n = 26; t = np.linspace(0, 1, n); wob = np.cumsum(r.normal(0, .010, (n, 3)), 0); P = np.stack([t * L, wob[:, 1], wob[:, 2] + .10 * L * np.sin(t * 2.2) - droop * L * t ** 2.2], -1); T = unit(np.gradient(P, axis=0)); g2 = Geo(); g2.tube(P, .0085 * L / 1.7 * (1 - t) ** .8 + .0016, "MI_Ext_TwigNight", seg=7)

    def tuft(p, d, k, s=1.):
        side = unit(np.cross(d, [0, 0, 1.]))
        for i in range(k):
            a = (i - (k - 1) / 2) * r.uniform(.55, .85); dd = unit(d * np.cos(a) + side * np.sin(a) + np.array([0, 0, -r.uniform(.25, .95)])); st = p + dd * r.uniform(.008, .022); g2.tube(np.stack([p, st]), [.0014, .0010], "MI_Ext_TwigNight", seg=4); leafmesh(g2, st, dd, unit(np.array([r.normal(0, .35), r.normal(0, .35), 1.])), r.uniform(*leaf) * s * (1.1 if abs(a) < .3 else .9), r)
    sg = 1
    for s in np.arange(.16, .985, .070 / dens * 1.7 / L):
        i = int(s * (n - 1)); sg = -sg; tl = L * r.uniform(.12, .26) * (1.15 - s); S = unit(np.cross(T[i], [0, 0, 1.])) * sg; d = unit(T[i] * r.uniform(.5, .9) + S * r.uniform(.6, 1.) + np.array([0, 0, r.uniform(-.25, .35)])); m = 7; q = np.linspace(0, 1, m)[:, None]; W = P[i] + d * q * tl + np.array([0, 0, -.30 * tl]) * q ** 2 + np.cumsum(r.normal(0, .0035, (m, 3)), 0) * (q > 0); g2.tube(W, np.linspace(.0032, .0013, m), "MI_Ext_TwigNight", seg=5); wd = unit(W[-1] - W[-2]); tuft(W[-1], wd, r.integers(3, 6))
        for j in range(2, m - 1, 2 if dens > .8 else 3):
            wd = unit(W[j + 1] - W[j]); o = unit(np.cross(wd, [0, 0, 1.])) * (1 if j % 4 else -1); tuft(W[j], unit(wd * .5 + o), r.integers(1, 3), .92)
    tuft(P[-1], T[-1], 5, 1.05); g.merge(g2, M); return g


def sill():
    """Water film and drops on the sill and the lower steel rail (pivot = window bay), and a sloped zinc ledge outside that hides the moonlit masonry."""
    bs.reset(); g = Geo(); X = (.52, 3.08)
    for y0, y1, z, v0, v1 in ((.156, -.037, .9434, 1., .40), (-.027, -.063, .9484, .39, .26), (.2015, .1735, 1.0094, .24, .02)):
        P = np.array([[[x, y0, z], [x, y1, z]] for x in X]); g.grid(P, np.array([[[u, v0], [u, v1]] for u in (0., 1.)]), "MI_Ext_SillWater", flip=True)
    r = np.random.default_rng(11)                               # dirty wet putty on the inner step of the two upper rails, uneven edge with gaps: breaks the even moonlit line
    for y0, z in ((.1712, 1.5346), (.1672, 2.2196)):
        x = X[0]
        while x < X[1] - .03:
            e = min(x + r.uniform(.10, .55), X[1]); n = max(3, int((e - x) / .012)); xs = np.linspace(x, e, n); w = np.sin(np.linspace(0, np.pi, n)) ** .25; w = w * np.clip(ndi.gaussian_filter1d(r.normal(0, 1, n), 1.5) * .22 + .92, .5, 1.03)
            P = np.stack([np.stack([xs, .1925 - w * (.1925 - y0), np.full(n, z)], -1), np.stack([xs, np.full(n, .1925), np.full(n, z + .0006)], -1)], 1); g.grid(P, P[..., :2] * 1.0, "MI_Ext_LedgeWet", flip=False); x = e + r.uniform(.004, .03)
    export_small(g.finish("SM_Ext_SillWet")); bs.reset(); g = Geo(); n = 40; r = np.random.default_rng(5); x = np.linspace(.47, 3.13, n); pr = [(.2085, 1.0075), (.232, 1.004), (.36, .958), (.372, .952), (.373, .915)]; P = np.array([[[a, y + r.normal(0, .0008), z + r.normal(0, .0012)] for y, z in pr] for a in x]); s = np.r_[0, np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pr, pr[1:])])]; g.grid(P, np.stack(np.broadcast_arrays(x[:, None], s[None]), -1), "MI_Ext_LedgeWet"); export_small(g.finish("SM_Ext_WindowLedge", smooth_angle=40))


def dark_twigs(g):
    """Bark normals point away from the moon (which stands behind the branches), so twigs read as silhouettes instead of light grey lines."""
    k = g.slot("MI_Ext_TwigNight"); n = -unit([.40, .74, .53]); back = []
    for i, m in enumerate(list(g.m)):
        if m[0] == k:
            g.nr[i] = np.broadcast_to(n.astype("f4"), g.nr[i].shape)
        elif g.mats[m[0]] == "MI_Ext_LeafWet" and len(g.v[i]) == 35:      # leaves: blade turned away from the moon, only the rim keeps its true normal
            P = g.v[i].reshape(5, 7, 3); t = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
            keep = np.array([.16, .0, -.12, .0, .16])[:, None]; lay = lambda t: unit(t + n * np.maximum(0, -(t @ n) - keep)[..., None]).reshape(-1, 3).astype("f4")
            # two sheets, one per side: a renderer that flips normals on back faces would otherwise light the far side fully
            back.append((g.v[i] - (t * .0003).reshape(-1, 3), g.q[i][:, ::-1] - g.q[i].min(), g.uv[i], lay(-t))); g.nr[i] = lay(t)
    for v, q, uv, nr in back:
        g.add(v, q, uv, "MI_Ext_LeafWet", normals=nr)
    return g


def sprays():
    for k, (L, dens, dr) in enumerate(((1.7, 1., .22), (1.35, .9, .34), (2.1, .85, .16), (1.0, 1.1, .45))):
        bs.reset(); g = Geo(); spray(g, np.random.default_rng(800 + k * 3), L, None, dens, droop=dr); dark_twigs(g); g.v = [v + np.array([0, 0, 1.2], "f4") for v in g.v]; g.mats = [{"MI_Ext_LeafWet": "MI_Ext_SprayLeaf", "MI_Ext_TwigNight": "MI_Ext_SprayTwig"}[x] for x in g.mats]     # pivot 1.2 m below the branch: the wind in M_Foliage grows with the height above the pivot
        export(g.finish("SM_Ext_Spray_" + "ABCD"[k], custom=True), "Exterior", "none")


def tree():
    """Hornbeam-like tree whose crown fills the lower part of a window; pivot at the trunk foot, crown top about 7.6 m."""
    for k in range(2):
        bs.reset(); r = np.random.default_rng(900 + k * 7); g = Geo(); n = 40; t = np.linspace(0, 1, n); H = 7.4; P = np.stack([.35 * np.sin(t * 3 + k) + np.cumsum(r.normal(0, .012, n)), .25 * np.sin(t * 2.2 + 2 * k) + np.cumsum(r.normal(0, .012, n)), t * H - .3], -1); g.tube(P, .10 * (1 - t) ** .8 + .012, "MI_Ext_TwigNight", seg=14)
        for s in np.linspace(.40, .985, 20):
            i = int(s * (n - 1)); az = r.random() * 2 * np.pi; L = 1.9 * (1.15 - s) + .45; d = np.array([np.cos(az), np.sin(az), r.uniform(.15, .7)]); m = 9; q = np.linspace(0, 1, m)[:, None]; W = P[i] + unit(d) * q * L * .9 + np.cumsum(r.normal(0, .014, (m, 3)), 0) * (q > 0); g.tube(W, np.linspace(.030, .009, m) * (1.2 - s * .6), "MI_Ext_TwigNight", seg=7)
            for j in (3, 5, 8):
                a2 = az + r.uniform(-1., 1.); M = np.eye(4); M[:3, :3] = frame([np.cos(a2), np.sin(a2), r.uniform(-.15, .35)]); M[:3, 3] = W[j]; spray(g, r, r.uniform(.75, 1.25), M, .62, (.08, .13), .3)
        export(dark_twigs(g).finish("SM_Ext_WindowTree_" + "AB"[k], custom=True), "Exterior", "none")


NIGHT = {"MI_For_Spruce": "MI_Ext_SpruceNight", "MI_For_BarkSpruce": "MI_Ext_BarkNight", "MI_For_BarkBeech": "MI_Ext_BarkNight", "MI_For_Plants": "MI_Ext_PlantsNight", "MI_For_DeadWood": "MI_Ext_BarkNight"}


def night():
    """Copies of forest plants with materials for wet foliage seen against the light (dark, separate from the forest level)."""
    meshes, _ = bs.load_manifests()
    for a in ("Laurel_A",):
        bs.reset(); bs._LIB.clear(); me = bs.import_mesh("SM_For_" + a, meshes); o = bpy.data.objects.new("SM_Ext_Night_" + a, me); bpy.context.scene.collection.objects.link(o)
        for i, x in enumerate(me.materials):
            n = NIGHT[x.name.split(".")[0]]; me.materials[i] = bpy.data.materials.get(n) or bpy.data.materials.new(n)
        export(o, "Exterior", "none")


def rain():
    """Falling rain, 3.6 x 3.0 x 4.2 m box of three-sided streaks (previs only; Unreal: Niagara, see the fragment notes)."""
    for k in range(2):
        bs.reset(); g = Geo(); r = np.random.default_rng(60 + k); n = 1100; p = r.random((n, 3)) * [3.6, 3.0, 4.2]; L = r.uniform(.10, .34, n) * (.6 + .5 * r.random(n)); w = r.uniform(.00025, .0006, n) * (1 + p[:, 1] * .35); d = np.array([.018, -.012, -1.]) + r.normal(0, .012, (n, 3)); d = d / np.linalg.norm(d, axis=1, keepdims=True); V, U = [], []
        for q in range(3):
            a = q * 2.094; o = np.stack([np.cos(a) * w, np.sin(a) * w, 0 * w], -1); V += [p + o * .3, p + d * (L * .5)[:, None] + o, p + d * L[:, None] + o * .3]; U += [np.zeros((n, 2))] * 3
        V = np.stack(V, 1).reshape(-1, 3); b = np.arange(n)[:, None] * 9; Q = np.concatenate([np.stack([b + 3 * q + s, b + 3 * ((q + 1) % 3) + s, b + 3 * ((q + 1) % 3) + s + 1, b + 3 * q + s + 1], -1).reshape(-1, 4) for q in range(3) for s in (0, 1)]); g.add(V, Q, np.zeros((len(V), 2)), "MI_Ext_RainStreak"); export_small(g.finish("SM_Ext_RainVolume_" + "AB"[k]))


def bolt():
    """Lightning strokes 700 m away (pivot = foot of the bolt): main channel and side branches, 0.5 - 1.6 m wide tubes."""
    for k in range(2):
        bs.reset(); g = Geo(); r = np.random.default_rng(33 + k * 5)

        def path(p, q, dev, n=7):
            P = [np.array(p, float), np.array(q, float)]
            for _ in range(n):
                N = []
                for a, b in zip(P, P[1:]):
                    N += [a, (a + b) / 2 + r.normal(0, 1, 3) * [1, 1, .45] * np.linalg.norm(b - a) * dev]
                P = N + [P[-1]]
            return np.array(P)
        M = path((r.uniform(-70, 70), 40, 430), (0, 0, 0), .115); t = np.linspace(0, 1, len(M)); g.tube(M, 1.25 - .35 * t, "MI_Ext_Lightning", seg=5)
        for s in np.sort(r.random(8)) * .8 + .05:
            i = int(s * (len(M) - 1)); L = r.uniform(50, 170) * (1.1 - s); B = path(M[i], M[i] + np.array([r.choice([-1, 1]) * r.uniform(.4, 1.) * L, r.normal(0, .2) * L, -r.uniform(.5, 1.1) * L]), .13, 5); g.tube(B, np.linspace(.62, .12, len(B)), "MI_Ext_Lightning", seg=4)
            if r.random() < .6:
                j = len(B) // 2; b = path(B[j], B[j] + np.array([r.normal(0, .5), 0, -.5]) * L * .5, .14, 4); g.tube(b, np.linspace(.3, .08, len(b)), "MI_Ext_Lightning", seg=3)
        export_small(g.finish("SM_Ext_Lightning_" + "AB"[k]))


if __name__ == "__main__":
    J = dict(glass=glass, sky=sky, ridges=ridges, ground=ground, sprays=sprays, sill=sill, tree=tree, night=night, rain=rain, putty=putty, bolt=bolt)
    for k in sys.argv[1:] or J:
        J[k]()
