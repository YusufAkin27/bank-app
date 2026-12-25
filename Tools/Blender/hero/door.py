"""Door 207 for REF1: SM_Hos_DoorLeaf_207 (+ DoorLeaf, DoorLeafBlind variants), SM_Hos_DoorFrame, SM_Hos_DoorHandle.
Pivot = hinge at the floor, leaf along +X, thickness y 0 .. +0.044 (UE 0 .. -4.4), opens towards -Y (UE +Y).
    python3 door.py leaf geo bake tex export | frame ... | handle ... | neutral ref edge plate"""
from heroprop import *
from heroprop import _aim
from PIL import Image, ImageDraw, ImageFont

LW, LH, LT, Z0 = 1.05, 2.10, .044, .008
SX0, SX1, SZ0, SZ1 = .165, .325, 1.34, 1.94          # vision slit
HX, HZ = LW - .08, 1.00                               # spindle
TILE = .6                                               # wired glass texture, metres
HINGES = (.26, 1.05, 1.84)
PX, PZ, PW, PH_ = .665, 1.655, .225, .140             # number plate
A, B, HW, GL, FM = "MI_Hero_Door207A", "MI_Hero_Door207B", "MI_Hero_DoorHardware", "MI_Hero_GlassWired", "MI_Hero_DoorFrame"
PAINT, STEEL, ENAMEL, DARK, BEAD, KICK, EDGE, BLANK = range(1, 9)


def rrect(w, h, r, n=6):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return out


def keyhole(cx, cy, r=.0052, l=.013, w=.0032):
    a0 = math.asin(w / r)
    c = [(cx + r * math.sin(a), cy + r * math.cos(a)) for a in [-(math.pi - a0) + (2 * math.pi - 2 * a0) * i / 14 for i in range(15)]]
    return c + [(cx + w * .8, cy - l), (cx - w * .8, cy - l)]


def side(s):
    """Local frame on a leaf face: x right, y up, z out of the face. s=0: y=0 face (-Y), s=1: y=LT face (+Y)."""
    if s == 0:
        return Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return Matrix(((-1, 0, 0, 0), (0, 0, 1, LT), (0, 1, 0, 0), (0, 0, 0, 1)))


def leaf(h):
    sg = lambda s: -1 if s else 1                       # local x sign on that face
    # ---- skin: two pressed trays; each face with rolled rim is one part, slot per face
    r = .0032
    for s in (0, 1):
        h.use(kind=PAINT, slot=B if s else A, scale=1.0)
        F = side(s)
        x0, x1 = (0, LW) if not s else (-LW, 0)
        hx0, hx1 = (SX0, SX1) if not s else (-SX1, -SX0)
        xs = [x0 + r, hx0, hx1, x1 - r]
        zs = [Z0 + r, SZ0, SZ1, LH - r]
        def grid(a, st=.105):
            o = []
            for p, q in zip(a, a[1:]):
                n = max(1, round((q - p) / st))
                o += [p + (q - p) * i / n for i in range(n)]
            return o + [a[-1]]
        gx, gz = grid(xs), grid(zs)
        verts, FC, U = [], [], []
        # flat face with very slight oil-canning, zero at the borders
        def bul(x, z):
            X = -x if s else x
            e = min(X, LW - X, z - Z0, LH - z, .12) / .12
            d = max(SX0 - X, X - SX1, SZ0 - z, z - SZ1, 0)
            return .0011 * mnoise.noise(Vector((X * 2.3 + 9 * s, z * 1.9, 4))) * smooth(e) * smooth(d / .10)
        for z in gz:
            for x in gx:
                verts.append(Vector((x, z, bul(x, z))))
        nx = len(gx)
        for j in range(len(gz) - 1):
            for i in range(nx - 1):
                if hx0 - 1e-6 <= gx[i] < hx1 - 1e-6 and SZ0 - 1e-6 <= gz[j] < SZ1 - 1e-6:
                    continue
                q = (j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
                FC.append(q)
                U.append([(verts[k].x, verts[k].y) for k in q])
        ch = h.chart()
        C = [ch] * len(FC)
        # rolled rim to half the thickness, seam in the middle of the edge
        rim = [((gx[i], gz[0]), (0, -1)) for i in range(nx)] + [((gx[-1], z), (1, 0)) for z in gz] + [((x, gz[-1]), (0, 1)) for x in gx[::-1]] + [((gx[0], z), (-1, 0)) for z in gz[::-1]]
        arc = [(r * math.sin(a), r * math.cos(a) - r) for a in [math.pi / 2 * i / 4 for i in range(5)]] + [(r, -LT * .32), (r, -LT / 2 + .0008), (r - .0009, -LT / 2 + .0001)]
        n = len(rim)
        base = len(verts)
        dl = [0]
        for a, b in zip(arc, arc[1:]):
            dl.append(dl[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        for (p, o), k in [(q, k) for k in range(len(arc)) for q in rim]:
            verts.append(Vector((p[0] + o[0] * arc[k][0], p[1] + o[1] * arc[k][0], arc[k][1])))
        run = 0
        prev = None
        for i in range(n):
            j = (i + 1) % n
            corner = rim[i][1] != rim[j][1]
            ln = r * 1.57 if corner else (Vector(rim[j][0]) - Vector(rim[i][0])).length
            if rim[i][1] != prev:
                ce, prev = h.chart(), rim[i][1]
            if ln > 1e-6 or corner:
                for k in range(len(arc) - 1):
                    q = (base + k * n + i, base + (k + 1) * n + i, base + (k + 1) * n + j, base + k * n + j)
                    FC.append(q)
                    U.append([(dl[k], run), (dl[k + 1], run), (dl[k + 1], run + ln), (dl[k], run + ln)])
                    C.append(ce)
            run += ln
        h.use(kind=PAINT)
        h.add(verts, FC, U, C, F)
        # ---- kick plate with rivets
        h.use(kind=KICK)
        kw, kh, kc = LW - .085, .285, .168
        out = [(x, y) for x, y in rrect(kw, kh, .006, 3)]
        h.poly(out, .0016, F @ T((x0 + x1) / 2, kc, .0002), bevel=.0007)
        for i in range(8):
            for z in (kc - kh / 2 + .016, kc + kh / 2 - .016):
                h.screw(F @ Vector(((x0 + x1) / 2 - kw / 2 + .018 + (kw - .036) * i / 7, z, .0018)), F.to_3x3() @ Vector((0, 0, 1)), .0046, .0020, "dome", 10)
        # ---- bead frame around the slit: moulded, mitred, screwed
        h.use(kind=BEAD)
        g = .003
        prof = [(.031, -.0005), (.0318, .0030), (.0300, .0052), (.0240, .0060), (.0215, .0078), (.0150, .0092), (.0065, .0095), (.0030, .0082), (.0005, .0050), (.0, -.0010), (-.0005, -LT / 2 + .0055)]
        cs = [(hx0 + g, SZ0 + g), (hx1 - g, SZ0 + g), (hx1 - g, SZ1 - g), (hx0 + g, SZ1 - g)]
        mitre(h, cs, prof, F)
        cx = (hx0 + hx1) / 2
        for dx, z in ((0, SZ0 - .011), (0, SZ1 + .011), (-(SX1 - SX0) / 2 - .011, 1.50), (-(SX1 - SX0) / 2 - .011, 1.78), ((SX1 - SX0) / 2 + .011, 1.50), ((SX1 - SX0) / 2 + .011, 1.78)):
            h.screw(F @ Vector((cx + dx, z, .0092)), F.to_3x3() @ Vector((0, 0, 1)), .0040, .0016, "slot", 10)
        # ---- number plate: rolled enamel plate, one screw missing on the back face
        p0 = h.part
        h.use(kind=ENAMEL, scale=1.35)
        px = PX if not s else -PX
        h.poly(rrect(PW, PH_, .008, 4), .0022, F @ T(px, PZ, .0006) @ R(-.6 if s else .4, 'Z'), bevel=.0010, seg=3)
        h.use(kind=STEEL, slot=HW, scale=1.0)
        for i, (dx, dz) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
            if s == 0 and i == 2:
                continue
            h.screw(F @ Vector((px + dx * (PW / 2 - .014), PZ + dz * (PH_ / 2 - .014), .0028)), F.to_3x3() @ Vector((0, 0, 1)), .0048, .0022, "slot")
        h.tag("plate", p0)
        # ---- long handle plate with a real keyhole
        hx = HX if not s else -HX
        h.use(kind=STEEL, slot=HW, scale=1.5)
        h.poly(rrect(.046, .235, .007, 5), .0036, F @ T(hx, HZ - .022, .0002), bevel=.0012, seg=3, holes=[keyhole(0, -.066)])
        h.use(kind=DARK, scale=.5)
        h.poly(rrect(.016, .026, .002, 2), .0004, F @ T(hx, HZ - .092, .0002), bevel=0)
        h.use(kind=STEEL, scale=1.5)
        h.lathe([(.0118, .0030), (.0168, .0036), (.0172, .0052), (.0160, .0066), (.0118, .0070), (.0112, .0050)], F @ T(hx, HZ, 0), 28)
        for dx in (-.0145, .0145):
            for z in (HZ - .022 - .106, HZ - .022 + .106):
                h.screw(F @ Vector((hx + dx, z, .0036)), F.to_3x3() @ Vector((0, 0, 1)), .0034, .0017, "slot", 12)
    # ---- blanking panel for the blind variant
    p0 = h.part
    h.use(kind=BLANK, slot=A, scale=.8)
    h.box((SX1 - SX0 - .003, .010, SZ1 - SZ0 - .003), ((SX0 + SX1) / 2, LT / 2, (SZ0 + SZ1) / 2), bevel=.001)
    h.tag("blank", p0)
    # ---- wired glass: two faces and the steel mesh between them
    p0 = h.part
    h.tile.add(GL)
    h.use(kind=0, slot=GL)
    for s in (0, 1):
        F = side(s)
        hx0, hx1 = (SX0, SX1) if not s else (-SX1, -SX0)
        c = [Vector((hx0, SZ0, -.0185)), Vector((hx1, SZ0, -.0185)), Vector((hx1, SZ1, -.0185)), Vector((hx0, SZ1, -.0185))]
        h.add(c, [(0, 1, 2, 3)], [[(v.x, v.y) for v in c]], [h.chart()], F)
    h.use(kind=STEEL, slot=HW, scale=.25)
    a, b = .0125, .0125 * 24 / 14                                 # diamond half pitch
    cxm, w, zc0 = (SX0 + SX1) / 2, SX1 - SX0, SZ0
    dirs = Vector((a, 0, b)).normalized()
    for sgn in (-1, 1):
        for k in range(-60, 61):
            xs = SX0 + k * a                            # line x = xs + sgn * a / b * (z - SZ0)
            t0, t1 = 0.0, SZ1 - SZ0
            m = sgn * a / b
            lo, hi = sorted(((SX0 - xs) / m, (SX1 - xs) / m))
            t0, t1 = max(t0, lo), min(t1, hi)
            if t1 - t0 > .004 and k % 2 == 0:
                pts = []
                n = max(1, int((t1 - t0) / (b * 1.5)))
                for i in range(n + 1):
                    t = t0 + (t1 - t0) * i / n
                    pts.append((xs + m * t + .0006 * mnoise.noise(Vector((k, t * 9, sgn))), LT / 2 + sgn * .0005, SZ0 + t))
                h.dup(("wire", 0))
                h.tube(pts, .00055, seg=5, caps=False, maxlen=None)
                h.dup(None)
    h.tag("glass", p0)
    # ---- lock edge: face plate, latch, key bolt recess
    h.use(kind=STEEL, slot=HW, scale=1.3)
    E = Matrix(((0, 0, 1, LW - .0002), (1, 0, 0, LT / 2), (0, 1, 0, HZ - .022), (0, 0, 0, 1)))       # x -> y, y -> z, z -> +X
    h.poly(rrect(.022, .215, .0030, 3), .0018, E, bevel=.0005, holes=[[(-.007, .036), (-.007, .010), (.007, .010), (.007, .036)][::-1], [(-.0045, -.040), (-.0045, -.075), (.0045, -.075), (.0045, -.040)][::-1]])
    for z in (-.098, .098):
        h.screw(E @ Vector((0, z, .0018)), (1, 0, 0), .0042, .0008, "slot", 12)
    bm = bmesh.new()                                     # sprung latch with its slope towards the stop
    vs = [bm.verts.new(p) for p in ((-.0062, .0108, 0), (.0062, .0108, 0), (.0062, .0108, .0125), (-.0062, .0108, .0030), (-.0062, .0352, 0), (.0062, .0352, 0), (.0062, .0352, .0125), (-.0062, .0352, .0030))]
    for f in ((0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (3, 2, 6, 7), (4, 0, 3, 7)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold], offset=.0011, segments=2, profile=.5, affect='EDGES')
    h.from_bm(bm, E)
    h.use(kind=DARK, scale=.5)
    h.box((.0155, .030, .001), (0, .023, .0002), bevel=0, M=E)
    h.box((.010, .038, .001), (0, -.0575, .0002), bevel=0, M=E)
    # ---- leaf half of the three hinges: plate let into the edge, knuckles 2 and 4 on the pivot axis
    for z in HINGES:
        h.use(kind=STEEL, slot=HW, scale=1.0)
        for i in (1, 3):
            knuckle(h, z, i)
        h.box((.0024, .036, .108), (-.0006, .0215, z), bevel=.0006)
        for dz, dy in ((-.040, .028), (-.014, .018), (.014, .028), (.040, .018)):
            h.screw((-.0018, dy, z + dz), (-1, 0, 0), .0042, .0008, "slot", 10)


def knuckle(h, z, i, L=.110, r=.0082):
    a = z - L / 2 + L * i / 5
    h.lathe([(.0045, .0003), (r - .0009, .0003), (r, .0012), (r, L / 5 - .0012), (r - .0009, L / 5 - .0003), (.0045, L / 5 - .0003)], T(0, 0, a), 18)


def mitre(h, cs, prof, F):
    """Closed picture-frame moulding: corners cs (CCW), prof = (outwards, height)."""
    dl = [0]
    for a, b in zip(prof, prof[1:]):
        dl.append(dl[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    dr = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i in range(4):
        j = (i + 1) % 4
        verts, FC, U = [], [], []
        ch = h.chart()
        L = (Vector(cs[j]) - Vector(cs[i])).length
        for k, (o, z) in enumerate(prof):
            verts += [Vector((cs[i][0] + dr[i][0] * o, cs[i][1] + dr[i][1] * o, z)), Vector((cs[j][0] + dr[j][0] * o, cs[j][1] + dr[j][1] * o, z))]
        for k in range(len(prof) - 1):
            a, b, c, d = 2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2
            FC.append((a, b, c, d))
            U.append([(-prof[k][0], dl[k]), (L + prof[k][0], dl[k]), (L + prof[k + 1][0], dl[k + 1]), (-prof[k + 1][0], dl[k + 1])])
        h.add(verts, FC, U, [ch] * len(FC), F)


# ------------------------------------------------------------------ paint
GREEN, GREEN_OLD, PRIMER = "#56645a", "#65705f", "#4d2f24"


def glyphs(text, w, h, px=2400):
    im = Image.new("L", (int(px * w), int(px * h)), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", int(px * h * .74))
    b = d.textbbox((0, 0), text, font=f, stroke_width=int(px * .0008))
    d.text(((im.size[0] - b[2] - b[0]) / 2, (im.size[1] - b[3] - b[1]) / 2), text, font=f, fill=255, stroke_width=int(px * .0008))
    return np.asarray(im, "f4") / 255


def door_paint(c, k, seed, X, dists, edge=1.0, chips=1.0):
    """The hospital green shared by leaf and frame. X = distance from the hinge."""
    g = c.scan("green_metal_rust", "diff", 1.35, off=(.2, .1) if seed == "a" else (.63, .47))
    if X is None:
        bias, hot = -.12, np.clip(c.edge * 4, 0, 1) + ht.ss(c.z, .16, .0) * .8
    else:                                             # rust belongs to the leading edge, the bottom 15 cm and the hinges
        hot = np.maximum(np.exp(-np.maximum(LW - X, 0) / .016), np.exp(-np.maximum(c.z - .008, 0) / .050))
        for zh in HINGES:
            hot = np.maximum(hot, np.exp(-np.maximum(X, 0) / .022) * np.exp(-((c.z - zh) / .085) ** 2))
        bias = -.17 + .135 * hot
    v, lv, halo = ht.painted(c, k, (seed, "p"), GREEN, GREEN_OLD, PRIMER, chips, edge, .36, .35, chip_f=36, bias=bias)
    # roller stipple, fine vertical grime
    rl = c.noise(620, (seed, "rl"), 2)
    c.h += k * (ht.ss(rl, .35, .75) - .5) * .055
    st = c.noise(150, (seed, "g1"), 4, stretch=(1, 1, .055)) * .55 + c.noise(52, (seed, "g2"), 4, stretch=(1, 1, .07)) * .45
    pt = ht.ss(c.noise(4.5, (seed, "g3"), 4), .40, .66)                               # streaks come and go in patches
    c.tint(k * ht.ss(st, .54, .76) * (.05 + .34 * pt), (.56, .54, .47))
    c.tint(k * ht.ss(c.noise(11, (seed, "g4"), 5), .48, .72) * .30, (.72, .70, .62))
    # many pin-head chips, denser where the door is handled and kicked
    zone = np.clip(hot * 1.2 + (0 if X is None else np.exp(-((X - HX) / .16) ** 2 - ((c.z - HZ) / .28) ** 2)) + ht.ss(c.z, .55, .1) * .5, 0, 1)
    _, cr, f1 = c.cells(.013, (seed, "tc"), .9)
    rd = .0004 + .0020 * cr ** 5
    tc_ = (1 - ht.ss(f1 + (c.noise(900, (seed, "tj"), 2) - .5) * .0016, rd * .8, rd)) * (cr > .86 - .42 * zone) * k
    c.lay(tc_, ht.srgb("#33241b"), .72, 0, -.07)
    c.lay(tc_ * (cr > .93), ht.RUST_M, .8, 0)
    if g is not None:
        l = g.mean(1) / g.mean()
        c.col *= (.55 + .45 * np.clip(l, .5, 2.2))[:, None]
        yel = np.clip((g[:, 0] / (g[:, 1] + 1e-4) - .95) / .35, 0, 1) * k             # scanned rust spots with their runs
        c.lay(yel * .30, ht.RUST_L * .5, .7, 0)
        n = c.scan("green_metal_rust", "disp", 1.35, off=(.2, .1) if seed == "a" else (.63, .47))
        c.h += k * (n[:, 0] - n[:, 0].mean()) * .9
    n1, n2 = c.noise(5, (seed, "n1"), 4), c.noise(70, (seed, "n2"), 4)
    # rising damp and rust blisters at the foot
    foot = ht.ss(c.z, .17, .0) * .9 + ht.ss(c.z, .06, .0) * .4
    b = ht.ss(n2 * .5 + c.noise(24, (seed, "ft"), 4) * .5 + foot * .22 + c.edge * .5 - .14 * ht.ss(c.z, .14, .48), .74, .80) * k * (c.z < .5)
    c.h += b * .18
    ht.rust(c, b, (seed, "ft"), dh=.25)
    c.tint(k * foot * (.4 + .8 * n1) * .7, (.58, .48, .38))
    s = c.scratches(900, (seed, "sc"), .02, .30, .0005)
    c.lay(s * k * .55, ht.srgb("#8b9a86"), .5, None, -.03)
    # black scuffs of trolleys, mostly 15 - 40 cm up
    s = c.scratches(1400, (seed, "sk"), .02, .22, .0016, axis=0, dev=.22) * ht.ss(np.abs(c.z - .30), .28, .05)
    c.tint(np.clip(s * 1.3, 0, 1) * k * ht.ss(n1, .35, .6), (.35, .34, .33))
    return v, lv


def leaf_tex(cs):
    a_u = lambda c: c.x
    for slot, s, tex in ((A, 0, "T_Hero_Door207A"), (B, 1, "T_Hero_Door207B")):
        c = cs[slot]
        Kp = np.isin(c.kind, (PAINT, BEAD, KICK, BLANK)).astype("f4")
        X = c.x
        lk = ht.ss(X, LW - .012, LW - .001) * (c.kind == PAINT)                        # free edge takes the knocks
        c.edge = np.clip(c.edge + lk * .035 + (c.kind == KICK) * .01, 0, 1)
        chips = 1.0
        door_paint(c, Kp, "ab"[s], X, None, 1.0, chips)
        # free edge face: worn to the pale old coat, rust islands
        n = c.noise(38, ("fe", s), 5, stretch=(1, 1, .45))
        pale = lk * ht.ss(n, .30, .46)
        c.lay(pale * .85, ht.srgb("#a3aa9a") * (.75 + .5 * c.noise(200, "fe2", 3)[:, None]), .55, 0, -.03)
        ht.rust(c, lk * ht.ss(n * .8 + c.edge * .8, .60, .68), ("fer", s))
        # wear and grease around the handle
        d = np.hypot((X - HX) / .10, (c.z - HZ + .02) / .19)
        face = (c.kind == PAINT) * (np.abs(c.N[:, 1]) > .6)
        n2 = c.noise(46, ("hw", s), 5)
        grease = np.exp(-(d / 1.35) ** 2) * face
        c.tint(grease * (.45 + .6 * n2) * .85, (.40, .35, .29))
        c.lay(grease * n2 * .7, rough=.30)
        w = ht.ss(np.exp(-(d / 1.0) ** 2) * .62 + n2 * .55, .86, .90) * face
        c.lay(w, ht.srgb(GREEN_OLD) * (.6 + .5 * n2[:, None]), .5, 0, -.06)
        w2 = ht.ss(np.exp(-(d / .9) ** 2) * .60 + n2 * .58, .94, .98) * face
        c.lay(w2, ht.srgb("#5a4a3c"), .5, .3, -.04)
        ht.rust(c, w2 * ht.ss(n2, .55, .75), ("hr", s), dh=.05)
        # pushing hand at shoulder height, boot at the bottom
        c.tint(face * np.exp(-((X - .80) / .16) ** 2 - ((c.z - 1.28) / .16) ** 2) * c.noise(20, "pal", 4) * .55, (.55, .50, .42))
        s_ = c.scratches(1500, ("hs", s), .008, .09, .0004, dev=1.2) * np.exp(-(d / 1.7) ** 2) * face       # rings and keys round the handle
        c.lay(np.clip(s_ * 1.6, 0, 1) * .8, ht.srgb("#87908a"), .5, 0, -.03)
        # kick plate: its own sheet, dull from boots, bright at the rim, dirt line around it
        kp = (c.kind == KICK).astype("f4")
        nk = c.noise(26, ("kp", s), 5, stretch=(.35, 1, 1))
        c.tint(kp * (.35 + .6 * nk), (.74, .72, .66))
        c.lay(kp * ht.ss(c.edge, .04, .16) * ht.ss(nk, .22, .42), ht.srgb("#a29b8c"), .40, .7)
        bare = kp * ht.ss(nk * .7 + n2 * .3, .60, .68)
        c.lay(bare * .75, ht.srgb("#6d6a62")[None] * (.6 + .6 * n2[:, None]), .45, .75, -.05)
        c.tint((c.kind == PAINT) * (1 - ht.ss(np.abs(c.z - .3115), .0005, .004)) * (X > .04) * (X < LW - .04) * .85, (.35, .30, .24))
        # rust weeping from screws, plate edges, kick plate, slit corners
        src = np.zeros(len(X), "f4")
        for x, z, r in ([(PX + dx * (PW / 2 - .014), PZ + dz * (PH_ / 2 - .014), .007) for dx in (-1, 1) for dz in (-1, 1)] +
                        [(HX + dx, HZ - .022 - .108, .008) for dx in (-.0145, .0145)] + [(SX0 - .02, SZ0 - .02, .012), (SX1 + .02, SZ0 - .02, .012), ((SX0 + SX1) / 2, SZ0 - .028, .007)]):
            src = np.maximum(src, 1 - ht.ss(np.hypot(X - x, c.z - z), r * .6, r * 1.3))
        src = np.maximum(src, ht.ss(np.abs(c.z - (PZ - PH_ / 2)), .004, .001) * (np.abs(X - PX) < PW / 2) * ht.ss(c.noise(60, "ps", 3), .5, .62))
        src = np.maximum(src, ht.ss(np.abs(c.z - .310), .004, .001) * ht.ss(c.noise(40, "ks", 3), .52, .66) * (c.kind != KICK))
        src = np.maximum(src, ht.ss(np.abs(c.z - (SZ0 - .035)), .004, .001) * (np.abs(X - (SX0 + SX1) / 2) < .1) * ht.ss(c.noise(50, "ss", 3), .45, .6))
        ht.runs(c, face, src, ("rr", s), .16, (.50, .30, .15), .85)
        ht.runs(c, face, src * ht.ss(c.noise(30, "ls", 3), .5, .6), ("rl", s), .55, (.55, .42, .30), .6)
        near = src * face
        ht.rust(c, near * ht.ss(c.noise(300, "nr", 3), .3, .6) * .8, "nr2", dh=.04)
        # number plate: cream enamel, stove-chipped rim, black figures
        k = (c.kind == ENAMEL).astype("f4")
        n1, n3 = c.noise(9, "e1", 4), c.noise(130, "e2", 4)
        c.lay(k, ht.srgb("#cbbf9f")[None] * (.72 + .36 * n1 + .10 * n3)[:, None], .30 + .2 * n1, 0)
        th = math.radians(-.6 if s else .4)
        lx, lz = (X - PX) * (-1 if s else 1), c.z - PZ
        lx, lz = lx * math.cos(th) + lz * math.sin(th), -lx * math.sin(th) + lz * math.cos(th)
        G = glyphs("207", PW, PH_)
        t = ht.ndi.map_coordinates(G, [(.5 - lz / PH_) * G.shape[0], (.5 + lx / PW) * G.shape[1]], order=1, mode="constant") * k * (np.abs(c.N[:, 1]) > .8)
        wear = ht.ss(n3 * .7 + n1 * .3, .80, .86)
        c.lay(t * (1 - wear * .85), ht.srgb("#17150f") * (.8 + .8 * n3[:, None]), .42, 0, .03)
        bd = np.minimum(PW / 2 - np.abs(lx), PH_ / 2 - np.abs(lz))
        c.tint(k * ht.ss(n1 * .6 + n3 * .4, .5, .75) * .55, (.62, .50, .36))
        hs = np.min([np.hypot(np.abs(lx) - (PW / 2 - .014), np.abs(lz) - (PH_ / 2 - .014))], 0)
        c.tint(k * ht.ss(hs, .022, .004) * .75, (.55, .35, .20))
        rr = ht.ss(n3 * .55 + ht.ss(bd, .0028, .0002) * .26 + ht.ss(hs, .009, .004) * .34, .66, .73) * k
        ht.rust(c, rr, ("pl", s), dh=.05)
        ht.dust(c, np.ones(len(X)), .35, ("dd", s))
        c.save(tex)
    c = cs[HW]
    hardware(c)
    c.save("T_Hero_DoorHardware")


def hardware(c, seed="hw"):
    k = (c.kind == STEEL).astype("f4")
    ht.chrome(c, k, seed, 1.15, .75)
    n = c.noise(60, (seed, "b"), 4)
    c.tint(k * ht.ss(n * .6 + (1 - c.edge * 6) * .25, .45, .7) * .40, (.66, .57, .48))    # patina, edges stay bright
    c.lay(k * ht.ss(c.edge, .03, .14) * .7, ht.srgb("#c9c1b2"), .20, 1)
    # satin, not mirror: decades of hands and steel wool
    c.lay(k * .55, ht.srgb("#a59d90")[None] * (.75 + .4 * n[:, None]), None, None)
    c.rough = np.where(k > 0, np.maximum(c.rough, .33 + .12 * n), c.rough)
    c.lay(1 - k, ht.srgb("#0b0a09"), .8, 0)


def frame(h):
    """Pressed-steel frame around a 20 cm wall; profile (out from the opening edge, y)."""
    x0, x1, H = -.010, LW + .010, LH + .012
    r = .003
    P = [(.0790, -.004), (.0795, -.0235), (.0765, -.0268), (.0060, -.0270), (.0022, -.0262), (.0002, -.0235), (0, .0480),
         (-.0010, .0495), (-.0165, .0500), (-.0180, .0520), (-.0180, .0930), (-.0165, .0950), (-.0010, .0955), (0, .0970),
         (0, .2255), (.0022, .2282), (.0060, .2290), (.0765, .2288), (.0795, .2255), (.0790, .206)]
    dl = [0]
    for a, b in zip(P, P[1:]):
        dl.append(dl[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    h.use(kind=PAINT, slot=FM)
    n = 7
    def pt(side_, a, y, t):
        if side_ == 0:
            return Vector((x0 - a, y, (H + a) * t))
        if side_ == 1:
            return Vector((x0 - a + (x1 - x0 + 2 * a) * t, y, H + a))
        return Vector((x1 + a, y, (H + a) * (1 - t)))
    for sd in range(3):
        # split into three charts across the profile so the strips pack well
        for k0, k1 in ((0, 6), (6, 13), (13, len(P) - 1)):
            verts, F, U = [], [], []
            ch = h.chart()
            m = 6
            for k in range(k0, k1 + 1):
                a, y = P[k]
                for i in range(m + 1):
                    verts.append(pt(sd, a, y, i / m))
            L = H if sd != 1 else x1 - x0
            for k in range(k1 - k0):
                for i in range(m):
                    q = (k * (m + 1) + i, (k + 1) * (m + 1) + i, (k + 1) * (m + 1) + i + 1, k * (m + 1) + i + 1)
                    F.append(q)
                    U.append([(dl[k0 + k + (1 if j in (1, 2) else 0)], (i + (1 if j > 1 else 0)) / m * L) for j in range(4)])
            h.add(verts, F, U, [ch] * len(F))
    # strike plate let into the closing jamb, bent lip, two dark pockets
    h.use(kind=STEEL, scale=1.6)
    M = Matrix(((0, 0, -1, x1 + .0002), (1, 0, 0, LT / 2 - .004), (0, 1, 0, HZ - .022), (0, 0, 0, 1)))          # x -> y, y -> z, z -> -X
    M = Matrix(((0, 0, -1, x1 + .0002), (-1, 0, 0, LT / 2 - .004), (0, 1, 0, HZ - .022), (0, 0, 0, 1)))
    h.poly(rrect(.030, .190, .003, 3), .0016, M, bevel=.0005, holes=[[(-.008, .038), (-.008, .008), (.008, .008), (.008, .038)][::-1], [(-.0055, -.038), (-.0055, -.077), (.0055, -.077), (.0055, -.038)][::-1]])
    h.box((.012, .040, .0014), (.0195, .023, .0024), (0, 28, 0), bevel=.0005, M=M)
    for z in (-.086, .086):
        h.screw(M @ Vector((0, z, .0016)), (-1, 0, 0), .0042, .0009, "slot", 12)
    h.use(kind=DARK, scale=.5)
    h.box((.017, .031, .0008), (0, .023, 0), bevel=0, M=M)
    h.box((.012, .040, .0008), (0, -.0575, 0), bevel=0, M=M)
    # frame half of the hinges
    for z in HINGES:
        h.use(kind=STEEL, scale=1.2)
        for i in (0, 2, 4):
            knuckle(h, z, i)
        for s in (-1, 1):
            M = T(0, 0, z + s * .0552) @ (R(180, 'X') if s < 0 else I4)
            h.lathe([(.0070, -.0002), (.0074, .0010), (.0052, .0030), (.0050, .0045), (.0030, .0062), (0, .0066)], M, 16)       # finial of the pin
        h.box((.0022, .040, .108), (x0 + .0009, .0205, z), bevel=.0006)
        for dz, dy in ((-.040, .029), (-.014, .018), (.014, .029), (.040, .018)):
            h.screw((x0 + .0020, dy, z + dz), (1, 0, 0), .0042, .0008, "slot", 10)
    # plinth welds and three fixing screws per jamb in the stop
    h.use(kind=STEEL, scale=1.0)
    for x, d in ((x0 + .018, 1), (x1 - .018, -1)):
        for z in (.35, 1.10, 1.80):
            h.screw((x, .073, z), (d, 0, 0), .0046, .0010, "slot", 12)


def frame_tex(cs):
    c = cs[FM]
    k = (c.kind == PAINT).astype("f4")
    c.edge = np.clip(c.edge * 1.15, 0, 1)
    door_paint(c, k, "f", None, None, 1.1, 1.15)
    n = c.noise(30, "fw", 5)
    # shoulder-height wear and trolley dents on the corridor side
    z = np.exp(-((c.z - .55) / .35) ** 2) * .6 + np.exp(-((c.z - 1.1) / .22) ** 2) * .4
    w = ht.ss(c.edge * 1.6 + n * .62 + z * .10, .70, .76) * k
    c.lay(w, ht.srgb(GREEN_OLD) * (.65 + .5 * n[:, None]), .58, 0, -.05)
    ht.rust(c, ht.ss(c.edge * 1.5 + n * .62 + z * .08, .82, .88) * k, "fr2")
    k2 = (c.kind == STEEL).astype("f4")
    ht.chrome(c, k2, "fs", 1.4, .8)
    ht.rust(c, k2 * ht.ss(c.noise(70, "fsr", 4) + (1 - c.ao) * .4, .55, .75), "fsr2")
    c.lay((c.kind == DARK).astype("f4"), ht.srgb("#0b0a09"), .85, 0)
    ht.dust(c, np.ones(len(k)), .5, "fd")
    c.save("T_Hero_DoorFrame")


def handle(h):
    """Lever pair on one spindle; origin = spindle in the y=0 face, lever towards -X (hinge)."""
    h.use(kind=STEEL, slot="MI_Hero_DoorHandle")
    N = 20
    circ = [(.0093 * math.cos(2 * math.pi * i / N), .0093 * math.sin(2 * math.pi * i / N)) for i in range(N)]
    def sq(a, b, e):
        o = []
        for i in range(N):
            t = 2 * math.pi * i / N
            c, s = math.cos(t), math.sin(t)
            o.append((a * math.copysign(abs(c) ** e, c), b * math.copysign(abs(s) ** e, s)))
        return o
    for y, s in ((0, 1), (LT, -1)):
        path = fillet([(0, y + s * .004, 0), (0, y - s * .046, 0), (-.060, y - s * .049, .0005), (-.128, y - s * .046, -.0035)], [.016, .12], 8)
        tot = sum((b - a).length for a, b in zip(path, path[1:]))
        bar = sq(.0068, .0112, .42)
        def pf(t, bar=bar):
            k = smooth((t * tot - .036) / .030)
            q = 1 - .10 * smooth((t - .5) / .5)
            return [((1 - k) * a[0] + k * b[0] * q, (1 - k) * a[1] + k * b[1] * q) for a, b in zip(circ, bar)]
        dense = []
        for a, b in zip(path, path[1:]):
            n = max(1, round((b - a).length / .009))
            dense += [a.lerp(b, i / n) for i in range(n)]
        dense.append(path[-1])
        h.sweep(circ, dense, pfun=pf, up=(0, 0, 1), endround=.0012)
        h.lathe([(.0095, 0), (.0118, .0003), (.0122, .0020), (.0118, .0036), (.0094, .0042)], align((0, y - s * .0066, 0), (0, -s, 0)), 24)      # collar


def handle_tex(cs):
    c = cs["MI_Hero_DoorHandle"]
    hardware(c, "hd")
    g = np.exp(-((c.x + .075) / .05) ** 2)                          # palm polish
    c.rough = c.rough * (1 - .25 * g)
    c.lay(g * ht.ss(c.noise(50, "pp", 3), .4, .6) * .5, ht.srgb("#bdb3a2"), .26, 1)
    c.save("T_Hero_DoorHandle")


def glass_tex():
    """Cast wired glass, tiles over 0.5 m: hammered relief, dirt film; opacity in BC alpha."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hospital"))
    import texcore as tc
    n = 1024
    S = (n, n)
    e, cv, f1 = tc.voronoi(S, 5200, "gl", 1)
    ham = tc.blur(1 - np.clip(f1 / f1.max() * 1.9, 0, 1) ** 2, 1.4) * .34 + tc.fbm(S, "gw", 3, 40) * .35
    d1, d2 = tc.fbm(S, "gd", 2, None, 1.6), tc.fbm(S, "gs", 3, None, 1.8, ay=.12)
    dirt = tc.ss(d1 * .6 + d2 * .4, .35, .8)
    rel = tc.ss(ham, np.percentile(ham, 5), np.percentile(ham, 95))
    col = tc.lerp(tc.srgb("#b8925a"), tc.srgb("#4a341c"), np.clip(dirt + .5 * (1 - rel), 0, 1))
    tc.save_bc("T_Hero_GlassWired", col, .08 + .26 * dirt + .22 * (1 - rel))
    # scattered room light: every hammered facet catches a different part of the lamp, wires and dirt stay dark
    Z, x = (1 - (np.mgrid[0:n, 0:n] + .5) / n) * TILE
    x = TILE - x                                                       # u to the right, v up: z = 1.2 + Z on the leaf
    wire = np.ones(S, "f4")
    for q in (1, -1):                                                  # in step with the mesh seen from the corridor face (u = -x)
        p = (-x - SX0 - q * 14 / 24 * (Z + 1.2 - SZ0)) / .025
        wire *= ht.ss(np.abs(p - np.round(p)) * .025, .0005, .0015)
    dz = np.abs((Z + 1.2) - 1.73)
    dz = np.minimum(dz, TILE - dz)
    spot_ = .16 + .84 * np.exp(-(dz / .115) ** 2)                      # hot spot where the lamp sits
    fac = tc.ss(cv * .55 + rel * .45, .25, .90) ** 1.6
    glow = (.05 + .95 * fac) * wire * (1 - .75 * dirt) * (.55 + .45 * tc.ss(d1, .35, .7)) * spot_
    tc.save_e("T_Hero_GlassWired", np.clip(glow, 0, 1)[..., None] * tc.lerp(np.array([1.0, .50, .17]), np.array([1.0, .68, .34]), spot_ * fac))
    tc.save_n("T_Hero_GlassWired", ham, n / TILE, 1.5)
    tc.save_orm("T_Hero_GlassWired", np.ones(S, "f4"), .10 + .45 * dirt, 0.0)


GLASS = dict(surf("T_Hero_GlassWired", "Glass", "M_Glass"), scalars={"Tiling": 1 / TILE, "Opacity": .10, "GlassTint": .9, "NormalStrength": 1, "RoughnessScale": 1})
LIT = json.loads(json.dumps(GLASS))                                    # 207: the lit ward behind the pane, goes out with its circuit
LIT["textures"]["E"] = "T_Hero_GlassWired_E"
LIT["scalars"]["EmissiveStrength"] = 8
LIT["circuit"] = "Ward"


def leaf_post(name, o):
    """The other doors stand in front of dark rooms: same glass without the glow."""
    if name == "SM_Hos_DoorLeaf":
        for i, m in enumerate(o.data.materials):
            if m.name == GL:
                o.data.materials[i] = bpy.data.materials.new(GL + "Dark")


LEAF = Prop("SM_Hos_DoorLeaf_207", leaf, leaf_tex, {
    A: surf("T_Hero_Door207A"), B: surf("T_Hero_Door207B"), HW: surf("T_Hero_DoorHardware"),
    GL: LIT, GL + "Dark": GLASS},
    {A: 2048, B: 2048, HW: 1024}, hide=("glass",), ground=0.0, post=leaf_post,
    variants={"SM_Hos_DoorLeaf_207": ("blank",), "SM_Hos_DoorLeaf": ("blank", "plate"), "SM_Hos_DoorLeafBlind": ("glass", "plate")},
    note="Slit z 134-194 (REF1). Back plates and hinge knuckles belong to the leaf; the axis is the pivot.")
FRAME = Prop("SM_Hos_DoorFrame", frame, frame_tex, {FM: surf("T_Hero_DoorFrame")}, {FM: 2048}, ground=0.0)
HANDLE = Prop("SM_Hos_DoorHandle", handle, handle_tex, {"MI_Hero_DoorHandle": surf("T_Hero_DoorHandle")}, {"MI_Hero_DoorHandle": 1024}, collision="none")

NAMES = ["SM_Hos_DoorFrame", "SM_Hos_DoorLeaf_207", "SM_Hos_DoorHandle"]


def xfs(open_deg=100, base=I4):
    """Blender: the leaf opens towards -Y, i.e. negative rotation about Z."""
    L = base @ R(-open_deg, 'Z')
    return [base, L, L @ T(HX, 0, HZ)]


if __name__ == "__main__":
    def ref_light(objs):
        bs.world((.02, .024, .03), 1.0)
        spot((-3.0, -3.6, 1.9), (-.2, -.4, .9), 330, (1, .90, .74), 40, .12, .9)
        area((2.4, -1.8, 2.7), (-.1, -.5, 1.2), 1.1, 10, (1, .86, .5), size_y=.1)
        area((-3.2, -.6, 1.9), (0, -.6, 1.0), 1.6, 34, (.55, .72, 1))
        area((.55, 1.6, 1.7), (.4, 0, 1.6), .7, 60, (1, .55, .18))
    # corridor camera sees the y=+LT face, hinge on the right
    BASE = R(180, 'Z')

    def neutral():
        stage(NAMES, xfs(0), (900, 1150), ((-1.2, -4.4, 1.5), (.52, 0, 1.06)), out="door_neutral.png", fov=30)

    def ref():
        # in REF1 the door wall is on the right: wall normal towards the left of the picture
        base = R(-90, 'Z')
        stage(NAMES, xfs(104, base), (560, 1000), ((-2.55, -2.35, 1.42), (-.42, -.02, 1.02)), "ref", 40, floor=True, out="door_ref.png", setup=lambda o: door_light(), exposure=.4)
        side_by_side("REF1_corridor_207.png", (1262, 80, 1676, 820), "door_ref.png", "hero_door207.png", 1000)

    def edge():
        stage(NAMES, xfs(100), (900, 900), ((-1.25, -1.55, 1.25), (-.20, -.98, 1.02)), out="door_edge.png", fov=30)

    def plate():
        stage(NAMES, xfs(100), (900, 900), ((-1.45, -.55, 1.70), (-.10, -.52, 1.62)), out="door_plate.png", fov=36)

    def door_light():
        """Corridor wall with the opening, lit room behind it, and the room lamp shining through the slit."""
        w = "MI_Hos_Wall"
        for i, (a, b) in enumerate((((0, 3.0), (0, .07)), ((0, -1.12), (0, -4.0)), ((2.4, 2.0), (2.4, -3.0)))):
            L = abs(a[1] - b[1]) / 2.5
            plane("w%d" % i, [(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], 3.1), (a[0], a[1], 3.1)], w, [(0, 0), (L, 0), (L, 1), (0, 1)])
        plane("hd", [(0, .07, 2.19), (0, -1.12, 2.19), (0, -1.12, 3.1), (0, .07, 3.1)], w, [(0, .71), (.48, .71), (.48, 1), (0, 1)])
        _, m = bs.load_manifests()
        bs.build_materials(m)
        l = bpy.data.lights.new("lamp", 'POINT')
        l.energy, l.color, l.shadow_soft_size = 24, (1, .70, .42), .04
        o = bpy.data.objects.new("lamp", l)
        bpy.context.scene.collection.objects.link(o)
        o.location = (1.7, -.9, 1.15)
        area((-.22, .75, 1.78), (-.26, 0, 1.70), .30, 1.1, (1, .50, .16), size_y=.42)
        bs.world((.02, .024, .03), 1.0)
        spot((-3.2, -2.9, 1.7), (-.5, -.1, .80), 420, (1, .90, .74), 42, .12, .9)
        area((-1.2, 2.6, 2.75), (-.5, .1, 1.3), 1.1, 9, (1, .86, .5), size_y=.1)
        area((-3.4, 1.2, 1.9), (-.5, 0, 1.0), 1.4, 80, (.55, .72, 1))
        area((1.5, -.35, 1.5), (0, -.4, 1.6), .8, 40, (1, .55, .18))
    a = sys.argv[1:]
    who = [LEAF, FRAME, HANDLE]
    if a and a[0] in ("leaf", "frame", "handle"):
        who = [{"leaf": LEAF, "frame": FRAME, "handle": HANDLE}[a[0]]]
        a = a[1:]
    look = {"neutral": neutral, "ref": ref, "edge": edge, "plate": plate, "glass": glass_tex}
    steps = [s for s in a if s not in look] or ([] if a else ["geo", "bake", "tex", "export"])
    if not a:
        glass_tex()
    for p in who:
        for s in steps:
            getattr(p, s)()
    for s in a:
        if s in look:
            look[s]()
