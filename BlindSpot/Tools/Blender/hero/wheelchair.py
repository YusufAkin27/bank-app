"""SM_Prop_Wheelchair for REF1. Tyres, rims, castors, brake levers and small hardware: Poly Haven `wheelchair_01` (CC0). Tube frame with weld
beads, spokes, hubs, upholstery, stitches, arm pads and folding footrests are ours. The moving pieces are exported twice: inside the merged
physics prop and as separate meshes whose pivots sit on the real axes (see RIG). Steps: geo bake tex export | neutral ref close back"""
from heroprop import *

ID = "wheelchair_01"
FR, VI = "MI_Hero_WheelchairFrame", "MI_Hero_WheelchairVinyl"
CHR, TYR, GRIP, VIN, CAN, GUARD, SPOKE, BOLT, PLATE, WELD, THREAD, CANV = range(1, 13)
XU, RU = .2775, .0155                       # upright centre and radius in scan space


def yu(z):
    """Rear upright centre line."""
    pts = [(.50, .091), (.555, .107), (.82, .1255), (.90, .142), (1.0, .176), (1.06, .1915)]
    for (a, b), (c, d) in zip(pts, pts[1:]):
        if z <= c:
            return b + (d - b) * (z - a) / (c - a)
    return pts[-1][1]


def nz(x, y, z):
    return mnoise.noise(Vector((x, y, z)))


def scan_parts():
    """Loose parts of the scan with a material class and our edits (asymmetry, removals)."""
    bpy.ops.import_scene.gltf(filepath=os.path.join(ht.PH, ID, ID + "_2k.gltf"))
    o = next(o for o in bpy.data.objects if o.type == 'MESH')
    me = o.data.copy()
    me.transform(o.matrix_world)
    par = {}
    key = [tuple(round(c, 5) for c in v.co) for v in me.vertices]

    def find(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for p in me.polygons:
        r = find(key[p.vertices[0]])
        for v in p.vertices[1:]:
            par[find(key[v])] = r
    groups = {}
    for p in me.polygons:
        groups.setdefault(find(key[p.vertices[0]]), []).append(p.index)
    A, D = ht.scan_img(ID, "arm"), ht.scan_img(ID, "diff")
    out = []
    for fs in groups.values():
        P = np.array([me.vertices[v].co for f in fs for v in me.polygons[f].vertices])
        uv = np.array([np.mean([me.uv_layers[0].data[l].uv for l in me.polygons[f].loop_indices], 0) for f in fs])
        iy, ix = ((1 - uv[:, 1]) * 2047).astype(int).clip(0, 2047), (uv[:, 0] * 2047).astype(int).clip(0, 2047)
        out.append((fs, P.min(0), P.max(0), np.median(D[iy, ix], 0), np.median(A[iy, ix], 0)))
    return me, out


def fin(p):
    """Scan space -> game space (floor pivot, realistic width)."""
    S = .90
    p = Vector(p) * S
    ax = abs(p.x)
    d = .035
    p.x = math.copysign(ax - d if ax > .235 else ax * (.200 / .235), p.x)
    return Vector((p.x, p.y + .10, p.z - .006 * S))


PIV = {}                                    # plate hinges, filled by build()
JOINTS = []                                 # weld positions (scan space): rust starts there


def bead(h, c, d, r, m0, a, Rm, w=.0026):
    """Weld bead where a branch tube (centre line through c along d, radius r) meets a main tube (through m0 along a, radius Rm)."""
    c, d, m0, a = Vector(c), Vector(d).normalized(), Vector(m0), Vector(a).normalized()
    e1 = (a - d * a.dot(d))
    e1 = e1.normalized() if e1.length > 1e-4 else d.orthogonal().normalized()
    e2 = d.cross(e1)
    n = 40
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        p = c + (e1 * math.cos(t) + e2 * math.sin(t)) * (r + w * .25)
        q, v = p - m0, d
        q, v = q - a * q.dot(a), v - a * v.dot(a)
        A, B, C = v.dot(v), 2 * q.dot(v), q.dot(q) - (Rm + w * .10) ** 2
        D = B * B - 4 * A * C
        s = (-B + math.sqrt(D)) / (2 * A) if D > 0 else -B / (2 * A)
        pts.append(p + d * (s + w * (.25 + .30 * nz(p.x * 90, p.y * 90, p.z * 90 + i * .3))))
    for _ in range(3):                                                                   # molten metal rounds the fish-mouth corners
        pts = [(pts[i - 1] + pts[i] * 2 + pts[(i + 1) % n]) / 4 for i in range(n)]
    JOINTS.append(tuple(sum(pts, Vector()) / n))
    k0 = h.kind
    h.use(kind=WELD, scale=.8)
    ph = h.rng.uniform(0, 6)
    h.tube(pts, w, seg=7, closed=True, rfun=lambda t: 1 + .20 * math.sin(ph + 2 * math.pi * 17 * t) + .10 * math.sin(2 * math.pi * 5 * t + ph))
    h.use(kind=k0, scale=1.0)


def stitch(h, fn, n, length, t0, t1, pitch=.0078, r=.00055, skip=None, centre=None):
    """Row of thread stitches on a surface line fn(t); n = surface normal (or away from `centre`)."""
    k0, s0 = h.kind, h.scale
    h.use(kind=THREAD, scale=.6)
    m = int(length * (t1 - t0) / pitch)
    for i in range(m):
        t = t0 + (t1 - t0) * (i + .5) / m
        if h.rng.random() < .07 or (skip and skip(t)):
            continue
        h.dup(("st", i % 5))
        d = .29 * (t1 - t0) / m
        a, b, c = fn(max(0, t - d)), fn(t), fn(min(1, t + d))
        q = n if n is not None else ((b - centre).normalized())
        h.tube([a - q * r * .8, b + q * r * .9, c - q * r * .8], r, seg=5, caps=False)
    h.dup(None)
    h.use(kind=k0, scale=s0)


def frame(h):
    """Bent and welded tube frame, both sides mirrored with small differences."""
    JOINTS.clear()
    p0 = h.part
    r1, r2, r3 = .0128, .0112, .0155
    for s in (-1, 1):
        x = s * XU
        h.use(kind=CHR, slot=FR, scale=1.0)
        kn = .006 if s < 0 else 0                                                         # a knock in the left arm tube
        fpost = [(x, -.4662, .232), (x, -.4655, .262), (x, -.4505, .600), (x, -.4400, .800), (x, -.4350, .8890), (x + s * .003 * (kn > 0), -.225, .8815 - kn), (x, .122, .8605)]
        h.tube(fpost, r1, rad=[.10, .3, .3, .062, .16], seg=22, step=6)
        rear = [(x, .0290, .172), (x, .0455, .300), (x, .0935, .494), (x, .1085, .560), (x, .1255, .8205), (x, .1945 + .002 * s, 1.0880), (x + s * .002, .3150, 1.0905 - .004 * (s > 0))]
        h.tube(rear, r3, rad=[.12, .12, .10, .16, .038], seg=24, step=6)
        rails = [((x, -.4510, .5940), (x, .1090, .5574), r1), ((x, -.4548, .5265), (x, .0962, .4935), r1)]
        for a, b, r in rails:
            h.tube([a, b], r, seg=22)
        low = [(x, -.4635, .3155), (x, -.270, .3045), (x, -.1985, .3000), (x, -.1985, .1905)]
        h.tube(low, r1, rad=[.6, .062], seg=22, step=6)
        bot = [(x, -.2280, .1922), (x, .2560, .1726)]
        h.tube(bot, r1, seg=22, endround=.003)
        for q, d in ((bot[0], -1), (bot[1], 1)):                                          # plastic plugs in the open ends
            h.use(kind=GRIP)
            h.lathe([(r1 - .001, 0), (r1 + .0006, .0005), (r1 + .0004, .0030), (.0095, .0052), (0, .0060)], align(q, (0, d, -.04 * d)), 22)
            h.use(kind=CHR)
        D = [(x, .0745, .4240), (x, .1080, .4190), (x, .1370, .3930), (x, .1525, .3560), (x, .1500, .3230), (x, .1230, .3010), (x, .0840, .2950), (x, .0430, .2960)]
        h.tube(D, r2, rad=.05, seg=20, step=8)
        # axle plate and barrel
        h.lathe([(.0125, -.022), (.0190, -.0205), (.0200, -.0180), (.0200, .0180), (.0190, .0205), (.0125, .022)], align((x, .1495, .3435), (s, 0, 0)), 28)
        # welds: front post, rear upright, bottom rail
        up = lambda z: (x, yu(z), z)
        ax_f, ax_r = (0, .0446, 1), (0, .16, 1)
        bead(h, (x, -.4510, .5940), (0, 1, -.065), r1, (x, -.4508, .594), ax_f, r1)
        bead(h, (x, -.4548, .5265), (0, 1, -.060), r1, (x, -.4537, .5265), ax_f, r1)
        bead(h, (x, -.4635, .3155), (0, 1, -.057), r1, (x, -.4631, .3155), ax_f, r1)
        bead(h, (x, .1090, .5574), (0, -1, .065), r1, (x, .1080, .5574), (0, .19, 1), r3)
        bead(h, (x, .0962, .4935), (0, -1, .060), r1, (x, .0934, .4935), (0, .245, 1), r3)
        bead(h, (x, .122, .8605), (0, -1, .060), r1, (x, .1332, .8605), (0, .235, 1), r3)
        bead(h, (x, .0745, .4240), (0, 1, -.15), r2, (x, .0762, .4240), (0, .247, 1), r3)
        bead(h, (x, .0430, .2960), (0, 1, 0), r2, (x, .0448, .2960), (0, .19, 1), r3)
        bead(h, (x, .0290, .1820), (0, .125, 1), r3, (x, .0290, .1818), (0, 1, -.0405), r1)
        bead(h, (x, -.1985, .1905), (0, 0, 1), r1, (x, -.1985, .1910), (0, 1, -.0405), r1)
        # castor bearing head: pressed cup, lock ring, grease collar
        cup = T(x, -.4662, 0)
        h.lathe([(.0125, .2580), (.0150, .2575), (.0165, .2545), (.0165, .2505), (.0150, .2480), (.0150, .2450), (.0185, .2435), (.0230, .2405), (.0290, .2370), (.0330, .2330), (.0345, .2270), (.0338, .2215), (.0310, .2210), (.0290, .2225), (.0100, .2235)][::-1],
                cup, 36)
        h.use(kind=BOLT)
        h.lathe([(.0158, .2585), (.0172, .2590), (.0172, .2640), (.0158, .2650), (.0128, .2650)][::1], cup, 6)
        h.use(kind=GRIP)                                                                   # ribbed rubber hand grips, the right one split at the end
        g0 = Vector((x + s * .0012, .2100, 1.0890))
        gm = align(g0, (0, 1, .02 - .035 * (s > 0)))
        prof = [(.0156, 0), (.0186, .0004), (.0196, .0024), (.0196, .0070), (.0182, .0090)]
        for i in range(9):
            z = .0110 + i * .0105
            bulge = .0010 * math.sin(math.pi * i / 8)
            prof += [(.0178 + bulge, z), (.0190 + bulge, z + .0022), (.0190 + bulge, z + .0066), (.0178 + bulge, z + .0086)]
        prof += [(.0184, .1080), (.0200, .1095), (.0200, .1150), (.0186, .1185), (.0120, .1200), (0, .1203)]
        h.lathe(prof, gm, 32)
        h.use(kind=CHR)
    # folding cross brace: two struts that share a bolt; sleeves on the bottom rail, welded to the seat rail
    for k, (yb, sg) in enumerate(((-.036, 1), (-.074, -1))):
        a, b = Vector((-sg * XU, yb, .5665)), Vector((sg * XU, yb, .1855))
        d = (b - a).normalized()
        h.tube([a, b - d * .010], .0125, seg=22)
        bead(h, a, d, .0125, a, (0, 1, -.065), r1)
        h.lathe([(.0132, -.0165), (.0168, -.0155), (.0172, 0), (.0168, .0155), (.0132, .0165)], align((sg * XU, yb, .1848), (0, 1, -.0405)), 24)
        bead(h, b, -d, .0125, (sg * XU, yb, .1848), (0, 1, -.0405), .0172)
    h.use(kind=BOLT)
    for y, d in ((-.0225, 1), (-.0875, -1)):
        h.lathe([(.0125, 0), (.0125, .0014), (.0115, .0018), (0, .0018)], align((0, y, .376), (0, d, 0)), 20)
    h.tag("frame", p0)


def build(h):
    rng = h.rng
    me, parts = scan_parts()
    h.use(slot=FR)
    metres = 2048 / 778.27
    # castors point different ways: turn everything of a castor about its stem
    turn = TURN
    for fs, lo, hi, d, a in parts:
        teal = d[2] > d[0] * 3 or (500 < len(fs) < 600 and hi[2] > .7 and a[2] > .5)      # upholstery and the ribbed guards go
        spoke = hi[0] - lo[0] < .011 and abs(lo[0]) > .34 and hi[1] - lo[1] < .3 and len(fs) in (80, 100) and max(hi[1] - lo[1], hi[2] - lo[2]) > .15 and lo[2] < .4
        if teal or spoke:
            continue
        s = 1 if lo[0] + hi[0] > 0 else -1
        M = I4
        caster = hi[2] < .225 and hi[1] < -.40
        n = len(fs)
        k = CHR
        if n > 2000 and a[2] < .5:
            k = TYR
        elif caster and a[2] < .5:
            k = TYR
        elif a[2] < .5:
            k = GRIP
        elif 500 < n < 600 and hi[2] > .7:
            k = GUARD
        elif max(hi - lo) < .05:
            k = BOLT
        if caster:
            M = T(s * .277, -.466, 0) @ R(turn[s], 'Z') @ T(-s * .277, .466, 0)
        if n > 4000 or (n == 480 and hi[2] > 1.05):
            continue                                                                      # coarse frame and grips: rebuilt below
        c = (lo + hi) / 2
        side = "L" if s < 0 else "R"
        if n in (240, 216, 168) and abs(c[0]) > .33:
            continue                                                                      # hub: ours
        near = lambda y, z: abs(c[1] - y) < .006 and abs(c[2] - z) < .006 and n == 78
        if caster:
            grp = ("cwheel" if n in (1830, 800) else "castor") + side
        elif abs(c[0]) > .31 and c[1] < -.22 and c[2] > .42:                              # wheel lock: lever, jaw with its link, fixed clamp
            grp = "brake" + side if n in (138, 140) else "jaw" + side if n in (316, 188) or near(-.2895, .5125) or near(-.2455, .4855) else "frame"
        elif abs(c[0]) > .335 and hi[0] - lo[0] < .09 and math.hypot(c[1] - .149, c[2] - .3435) < .35:
            grp = "wheel" + side
        else:
            grp = "frame"
        p0 = h.part
        h.use(kind=k, scale=.8 if k == BOLT else 1.0)
        h.take(me, fs, [k] * n, M, metres)
        h.tag(grp, p0)
    h.use(scale=1.0)
    frame(h)

    # ---- spokes: 32 per wheel, laced three-cross from both hub flanges, nipples at the rim; one missing, two bent
    yc, zc = .1495, .3435
    for s in (-1, 1):
        p0 = h.part
        for i in range(36):
            if s < 0 and i == 19:
                continue
            h.use(kind=SPOKE, scale=.55)
            h.dup(("spoke", i % 6))
            a = 2 * math.pi * (i + .5) / 36
            side = 1 if i % 2 else -1
            b = a + math.radians(62) * (1 if (i // 2) % 2 else -1)
            p = Vector((s * (.3535 + side * .011), yc + .031 * math.cos(b), zc + .031 * math.sin(b)))
            q = Vector((s * .3605, yc + .3035 * math.cos(a), zc + .3035 * math.sin(a)))
            bow = Vector((s * rng.uniform(-.002, .002), 0, 0))
            if (s, i) in ((-1, 6), (1, 22)):
                bow = Vector((-s * .020, .008, .006))
            pts = [p + (q - p) * t + bow * (4 * t * (1 - t)) for t in (0, .2, .4, .6, .8, 1)]
            h.tube(pts, .00165, seg=6, caps=False)
            n = (q - pts[-2]).normalized()
            h.tube([q - n * .016, q - n * .004, q + n * .004], .0029, seg=6, caps=True)
            h.dup(None)
        h.use(kind=CHR, scale=.8)
        for side in (-1, 1):                    # drilled hub flanges
            h.lathe([(.012, -.0015), (.034, -.0015), (.0355, 0), (.034, .0015), (.012, .0015)], align((s * (.3535 + side * .011), yc, zc), (1, 0, 0)), 28)
        X = align((s * .3535, yc, zc), (s, 0, 0))
        h.use(scale=1.0)                         # barrel, domed cap, axle nut with its washer and a bent split pin
        h.lathe([(.0150, -.0125), (.0165, -.0100), (.0140, -.0060), (.0132, 0), (.0140, .0060), (.0165, .0100), (.0200, .0128), (.0215, .0160), (.0215, .0215), (.0200, .0240), (.0120, .0252), (0, .0252)], X, 32)
        h.use(kind=BOLT)
        h.lathe([(.0125, .0250), (.0125, .0264), (.0118, .0268), (0, .0268)], X, 24)
        h.lathe([(.0098, .0266), (.0098, .0325), (.0088, .0340), (.0052, .0342)], X, 6)
        h.lathe([(.0052, .0320), (.0052, .0385), (.0044, .0394), (0, .0395)], X, 14)
        h.tube([X @ Vector(q) for q in ((0, -.0070, .0368), (0, .0074, .0368), (.0030, .0092, .0362))], .0009, seg=6)
        h.lathe([(.0125, -.0420), (.0180, -.0410), (.0180, -.0250), (.0150, -.0240), (.0150, -.0120)], X, 24)      # inner spacer to the axle plate
        h.tag("wheelL" if s < 0 else "wheelR", p0)

    # ---- skirt guards: plain sheet steel, hemmed on top, dented by knees and door frames
    p0 = h.part
    for s in (-1, 1):
        def guard(u, v, s=s):
            y, z = -.462 + .594 * u, .566 + .176 * v
            z += (.055 * (1 - u) - .020) * .25
            e = smooth(min(u, 1 - u) / .10) * smooth(min(v + .05, 1.05 - v) / .15)
            d = .0045 * nz(u * 3.1 + s, v * 1.6, 8) * smooth((v - .12) / .3) - smooth((v - .12) / .3) * .0085 * math.exp(-((u - .62 + .1 * s) / .13) ** 2 - ((v - .45) / .32) ** 2) + .0018 * nz(u * 9, v * 5, s)
            return Vector((s * (.2925 + d * e), y, z))
        h.use(kind=GUARD, slot=FR, scale=1.0)
        h.sheet(guard if s > 0 else (lambda u, v: guard(1 - u, v)), 30, 10, .594, .176, thick=.0015)
        h.tube([guard(i / 24, 1) + Vector((-s * .0008, 0, 0)) for i in range(25)], .0032, seg=8, maxlen=.3)
        for u in (.0, 1.0):
            h.tube([guard(u, i / 6) + Vector((-s * .0008, 0, 0)) for i in range(7)], .0024, seg=8)

    h.tag("frame", p0)

    # ---- folding footrests: hanger tube with clamp sleeves, strut, pressed plate with rolled rim and ribs
    for s in (-1, 1):
        x, yp = s * .277, -.452
        off = .0 if s > 0 else .006
        p0 = h.part
        h.use(kind=CHR, scale=1.0)
        end = Vector((x + s * .002, -.712 - off, .118 - off))
        h.tube([(x, yp + .004, .535), (x, yp - .062, .535), end], .0118, rad=.055, seg=16, step=7, endround=.004)
        for zz, d in ((.535, .0), ):
            h.lathe([(.0145, -.019), (.0185, -.017), (.0195, 0), (.0185, .017), (.0145, .019)], T(x, yp, zz), 20)       # sleeve on the post
            h.box((.012, .020, .030), (x + s * .020, yp, zz), bevel=.002)
            h.use(kind=BOLT)
            h.screw((x + s * .026, yp, zz), (s, 0, 0), .0075, .005, "hex")
            h.use(kind=CHR)
        t = .60
        m = Vector((x, yp - .062, .535)).lerp(end, t)
        h.tube([(x, yp + .002, m.z + .012), (x, m.y, m.z)], .0088, seg=14)
        dirv = (end - Vector((x, yp - .062, .535))).normalized()
        h.lathe([(.0125, -.016), (.0160, -.014), (.0160, .014), (.0125, .016)], align(m, dirv), 18)
        h.lathe([(.0145, -.013), (.0180, -.011), (.0180, .011), (.0145, .013)], T(x, yp + .002, m.z + .012), 18)
        h.use(kind=CHR)
        h.lathe([(.0118, 0), (.0135, .002), (.0135, .012), (.0105, .016), (0, .0165)], align(end, dirv), 16)          # end plug
        h.tag("frame", p0)
        p0 = h.part
        # plate, hinged on the tube, folds up inwards; the left one droops
        piv = Vector((x, end.y + .020, end.z + .034))
        P = T(*piv) @ R(s * (8.5 if s < 0 else 2.0), 'Y') @ R(-13, 'X')
        h.lathe([(.0125, -.017), (.0165, -.015), (.0165, .015), (.0125, .017)], align(piv, dirv), 18)
        w, l, r = .247, .178, .020
        sx = -s
        c0 = Vector((sx * (.012 + w / 2), -.034, .010))
        out = []
        for cx, cy, a0 in ((w / 2 - r, l / 2 - r, 0), (-w / 2 + r, l / 2 - r, 90), (-w / 2 + r, -l / 2 + r, 180), (w / 2 - r, -l / 2 + r, 270)):
            out += [(cx + r * math.cos(math.radians(a0 + 90 * i / 6)), cy + r * math.sin(math.radians(a0 + 90 * i / 6))) for i in range(7)]
        h.use(kind=PLATE)
        # dish: top surface inside a rolled edge
        prof = [(0, -.0055), (.0030, -.0025), (.0036, .0015), (.0018, .0046), (-.0025, .0054), (-.0060, .0042), (-.0078, .0020)]
        rings = []
        outn = []
        for i, (px, py) in enumerate(out):
            a, b = Vector(out[i - 1]), Vector(out[(i + 1) % len(out)])
            t_ = (b - a).normalized()
            outn.append(Vector((t_.y, -t_.x)))
        n = len(out)
        verts, F, U, C = [], [], [], []
        ch1, ch2, ch3 = h.chart(), h.chart(), h.chart()
        seq = [(-.0065, -.0020), (-.0055, -.0055)] + prof
        for dx, dz in seq:
            verts += [Vector((out[i][0] + outn[i].x * dx, out[i][1] + outn[i].y * dx, dz)) for i in range(n)]
        run = [0]
        for i in range(n):
            run.append(run[-1] + (Vector(out[(i + 1) % n]) - Vector(out[i])).length)
        dl = [0]
        for a, b in zip(seq, seq[1:]):
            dl.append(dl[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        for k in range(len(seq) - 1):
            for i in range(n):
                j = (i + 1) % n
                F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
                U.append([(run[i], dl[k]), (run[i + 1], dl[k]), (run[i + 1], dl[k + 1]), (run[i], dl[k + 1])])
                C.append(ch1)
        k = (len(seq) - 1) * n
        F.append(tuple(k + i for i in range(n)))
        U.append([(verts[k + i].x, verts[k + i].y) for i in range(n)])
        C.append(ch2)
        F.append(tuple(range(n))[::-1])
        U.append([(-verts[i].x, verts[i].y) for i in range(n)][::-1])
        C.append(ch3)
        h.add(verts, F, U, C, P @ T(*c0))
        for i in range(9):                      # raised anti-slip ribs
            yy = -l / 2 + .024 + i * (l - .048) / 8
            h.box((w - .042 - (.02 if i in (0, 8) else 0), .0052, .0030), tuple(c0 + Vector((0, yy, .0028))), bevel=.0012, M=P)
        h.use(kind=CHR)
        h.tube([(0, -.002, .003), (sx * (w + .004), -.002, .003)], .0072, seg=12, M=P @ T(0, -.030, 0), endround=.003)
        h.box((w - .03, .020, .003), tuple(c0 + Vector((0, .042, -.005))), bevel=.001, M=P)
        h.use(kind=BOLT)
        for yy in (-.030, .042):
            h.screw(P @ Vector((sx * .030, yy, .0130)), P.to_3x3() @ Vector((0, 0, 1)), .0055, .0025, "dome")
        h.tag("footL" if s < 0 else "footR", p0)
        PIV["footL" if s < 0 else "footR"] = (piv, dirv)

    p0 = h.part
    # ---- back upholstery: slung behind the uprights, wrapped edges, hems, two seams
    h.use(kind=VIN, slot=VI)
    z0, z1 = .552, 1.040
    scr = [.569, .690, .807, .912, 1.006]

    def back(u, v, side=0):
        z = z0 + (z1 - z0) * v
        w = u * 2 - 1                            # -1..1
        ax = abs(w)
        # top hem hangs in a curve
        z -= .020 * (1 - w * w) * smooth((v - .6) / .4)
        y0 = yu(z) + RU
        pull = 1 - ax ** 2.4
        sag = .046 * pull * (.55 + .45 * math.sin(math.pi * min(1, v * 1.05)))
        # tension folds fan out from every screw, long vertical slack folds in the middle
        f = 0
        for zz in scr:
            d = (z - zz) / .030
            f += math.exp(-d * d) * .0068 * smooth((ax - .38) / .5) * (1 if side == 0 else 1)
        f += .0075 * nz(w * 2.6 + 3, z * 2.2, 5) * pull
        rid = abs(nz(w * 5.5 + .8 * z, z * 3.0 + w * 1.3, 9))
        f += .0065 * (1 - smooth(rid / .20)) * pull * (.35 + .65 * smooth((nz(w * 2, z * 4, 2) + .3) / .6))
        f += .0022 * nz(w * 13, z * 11, 1) * pull
        for su in (-.34, .34):                   # seams pull in
            f -= .0028 * math.exp(-((w - su) / .018) ** 2)
        x = w * (XU + .0125)
        e = smooth((ax - .955) / .045)           # edge curls round the tube
        return Vector((x, y0 + sag + f - e * .012, z + .0012 * nz(w * 9, z * 4, 4)))
    nu, nv = 68, 52
    h.sheet(back, nu, nv, .56, z1 - z0, thick=.0028, back=.6)
    for zz, rr in ((1.0, .0050), (0.0, .0045)):  # hems
        pts = [back(u / 34, zz) + Vector((0, -.0012, -.001 if zz else .001)) for u in range(35)]
        h.tube(pts, rr, seg=8, squash=.7, maxlen=.3)
    h.use(kind=VIN)
    for su in (.33, .67):                         # double-stitched welt
        h.tube([back(su, v / 26) + Vector((0, -.0030, 0)) for v in range(1, 26)], .0022, seg=6, squash=.8, caps=False)
    N_ = Vector((0, -1, 0))
    for su in (.33, .67):
        for o in (-.010, .010):
            stitch(h, lambda t, q=su + o: back(q, t), N_, .47, .02, .98)
    for su in (.060, .940):
        stitch(h, lambda t, q=su: back(q, t), N_, .47, .02, .97)
    stitch(h, lambda t: back(t, .970), N_, .53, .03, .97)
    stitch(h, lambda t: back(t, .028), N_, .53, .03, .97)

    # ---- seat: vinyl over canvas, split along the front edge
    ya, yb = -.436, .086
    ys = [-.404, -.269, -.163, -.046, .073]

    def rail(y):
        return .5725 + (.073 - y) * .0655

    def seat(u, v):
        w = u * 2 - 1
        ax = abs(w)
        cut = notch(w)
        y = ya + cut + (yb - ya - cut) * v
        ridge = 0
        for q in ys:
            d = (y - q) / .034
            ridge += math.exp(-d * d) * .0062 * smooth((ax - .35) / .6)
        pull = 1 - ax ** 2.2
        z = rail(y) - .064 * pull * (.72 + .28 * math.sin(math.pi * v)) - .006 * (1 - min(1, ridge / .0062)) * smooth((ax - .5) / .5) * pull
        z += ridge * .7 + .0070 * nz(w * 2.4, y * 6, 21) * pull
        rid = abs(nz(w * 2.2 + 1.1 * y, y * 13, 33))
        z += .0060 * (1 - smooth(rid / .22)) * pull * (.3 + .7 * smooth((nz(w * 2, y * 5, 12) + .25) / .5))
        z += .0020 * nz(w * 12, y * 22, 3) * pull
        # tension wrinkles between the rails: long and narrow, strongest behind the front edge and in the rear corners
        rd = abs(nz(w * 1.3 + 4, y * 19 + 1.6 * w * w, 51))
        z += .0052 * (1 - smooth(rd / .17)) * (.25 + .75 * pull) * smooth((nz(w * 1.4, y * 3, 6) + .30) / .5) * smooth((1.0 - ax) / .12)
        fr = smooth((.085 - v) / .085)           # the front rolls under, torn lips curl up instead
        cu = smooth(cut / .012)
        z += fr * fr * (-.010 * (1 - cu) + cu * (.007 + .008 * nz(w * 14, 4, 2)))
        yy = y + .004 * nz(w * 7, 1, 2) * fr
        lift = tear(w, v)
        z += lift * .0055
        e = smooth((ax - .93) / .07)
        return Vector((w * (XU + .0135), yy, z - e * .010))

    def tear(w, v):
        """0..1 near the lips of the two splits (vinyl curls up there)."""
        d = split(w, v)
        return math.exp(-((d - .02) / .035) ** 2) * (1 if d > 0 else .2)
    def notch(w):
        """Depth of the tears along the front edge."""
        a = math.exp(-((w + .52) / .17) ** 2) * .034 + math.exp(-((w - .60) / .10) ** 2) * .022 + math.exp(-((w - .10) / .045) ** 2) * .013
        return max(0, a * (1 + .9 * nz(w * 17, 2, 5) + .6 * nz(w * 47, 7, 1)) - .003)
    h.sheet(seat, 96, 42, .58, .53, thick=.0030, back=.6)

    def canvas(u, v):                                                                    # woven carrier under the vinyl, frayed in the tears
        p = seat(u, .012 + .97 * v)
        w = u * 2 - 1
        c = notch(w)
        return p + Vector((0, -c * .78 * (1 - v) ** 6 * (1 + .4 * nz(w * 40, 3, 3)), -.0052 - .012 * smooth(c / .012) * (1 - v) ** 14))
    h.use(kind=CANV, scale=.8)
    h.sheet(lambda u, v: canvas(u, v * .2), 96, 7, .58, .106, thick=.0010, back=.5)
    h.use(kind=THREAD, scale=.5)
    for i in range(46):                                                                  # loose threads
        w = rng.choice((-.52, -.52, .60)) + rng.gauss(0, .11)
        if notch(w) < .006:
            continue
        h.dup(("fray", i % 4))
        p = canvas((w + 1) / 2, .002)
        d = Vector((rng.gauss(0, .5), -1 + rng.gauss(0, .4), rng.gauss(-.3, .4))) * rng.uniform(.005, .014)
        h.tube([p + Vector((0, .003, -.0004)), p + d * .45, p + d * .8 + Vector((0, 0, -.0020)), p + d + Vector((0, 0, -.0060))], .00035, seg=4, caps=False)
    h.dup(None)
    h.use(kind=VIN, scale=1.0)
    run = []
    for i in range(82):                                                                  # rolled hem, interrupted by the tears
        w = i / 40 - 1
        if i < 81 and notch(w) < .0045:
            run.append(seat(i / 80, 0) + Vector((0, .002, -.003 + .0015 * nz(i * .45, 0, 0))))
        elif len(run) > 2:
            h.tube(run, .0055, seg=8, maxlen=.3, endround=.002)
            run = []
        else:
            run = []
    h.tube([seat(u / 34, 1) + Vector((0, -.002, -.003)) for u in range(35)], .0048, seg=8, maxlen=.3)
    Z_ = Vector((0, 0, 1))
    for u in (.062, .938):
        stitch(h, lambda t, q=u: seat(q, t), Z_, .52, .06, .97)
    stitch(h, lambda t: seat(t, .034), Z_, .53, .03, .97, skip=lambda t: notch(t * 2 - 1) > .003)
    stitch(h, lambda t: seat(t, .965), Z_, .53, .03, .97)
    # ---- arm pads: squashed vinyl over a plywood strip
    for s in (-1, 1):
        r = .026
        L, W, H = .345, .062, .034
        out = []
        for cx, cy, a0 in ((W / 2 - r, L / 2 - r, 0), (-W / 2 + r, L / 2 - r, 90), (-W / 2 + r, -L / 2 + r, 180), (W / 2 - r, -L / 2 + r, 270)):
            out += [(cx + r * math.cos(math.radians(a0 + 90 * i / 6)), cy + r * math.sin(math.radians(a0 + 90 * i / 6))) for i in range(7)]
        M = T(s * .2775, -.196, .8925) @ R(-2.7, 'X')
        bm = bmesh.new()
        prof = [(-.0045, 0), (0, .0035), (.0022, .012), (.0015, .022), (-.004, .0295), (-.012, .0335), (-.020, .0348)]
        nrm = []
        for i in range(len(out)):
            t_ = (Vector(out[(i + 1) % len(out)]) - Vector(out[i - 1])).normalized()
            nrm.append(Vector((t_.y, -t_.x)))
        # denser along the long sides so dents show
        O, N_ = [], []
        for i in range(len(out)):
            a, b = Vector(out[i]), Vector(out[(i + 1) % len(out)])
            k = max(1, round((b - a).length / .018))
            for j in range(k):
                O.append(a.lerp(b, j / k))
                N_.append(nrm[i].lerp(nrm[(i + 1) % len(out)], j / k).normalized())
        n = len(O)
        verts, F, U, C = [], [], [], []
        for d, z in prof:
            for p, q in zip(O, N_):
                c = p + q * d
                dn = .0016 * nz(c.x * 40 + s, c.y * 24, z * 40) - .0030 * smooth(z / .03) * math.exp(-((c.y - .06 * s) / .07) ** 2)
                verts.append(Vector((c.x + q.x * dn, c.y + q.y * dn, z + dn * smooth(z / .02))))
        ch1, ch2, ch3 = h.chart(), h.chart(), h.chart()
        run, dl = [0], [0]
        for i in range(n):
            run.append(run[-1] + (O[(i + 1) % n] - O[i]).length)
        for a, b in zip(prof, prof[1:]):
            dl.append(dl[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        for k in range(len(prof) - 1):
            for i in range(n):
                j = (i + 1) % n
                F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
                U.append([(run[i], dl[k]), (run[i + 1], dl[k]), (run[i + 1], dl[k + 1]), (run[i], dl[k + 1])])
                C.append(ch1)
        k = (len(prof) - 1) * n
        # top as cross strips (long sides are paired) keeps the cap well shaped
        F.append(tuple(k + i for i in range(n)))
        U.append([(verts[k + i].x, verts[k + i].y) for i in range(n)])
        C.append(ch2)
        F.append(tuple(range(n))[::-1])
        U.append([(-verts[i].x, verts[i].y) for i in range(n)][::-1])
        C.append(ch3)
        h.use(kind=VIN)
        h.add(verts, F, U, C, M)
        k_ = [O[i].copy() + N_[i] * .0004 for i in range(len(O))]
        k_.append(k_[0])
        stitch(h, lambda t: M @ Vector((k_[int(t * (len(k_) - 1))].lerp(k_[min(len(k_) - 1, int(t * (len(k_) - 1)) + 1)], t * (len(k_) - 1) % 1)).to_tuple() + (.0072,)),
               None, .72, 0, .995, centre=M @ Vector((0, 0, .0072)))
        h.use(kind=CAN)
        h.poly([(p.x * .93, p.y * .985) for p in O], .006, M @ T(0, 0, -.006), bevel=.001)

    h.tag("frame", p0)

    # ---- to game space: floor pivot, realistic width
    h.warp(fin)
    json.dump(dict({k: [list(p), list(d)] for k, (p, d) in PIV.items()}, joints=[list(fin(p)) for p in JOINTS]), open(os.path.join(ht.CACHE, "wheelchair_rig.json"), "w"))


def split(w, v):
    """Signed distance-like field of the seat splits (negative = open), in normalised seat space."""
    n = .5 * nz(w * 9, v * 9, 77) + .28 * nz(w * 23, v * 23, 7) + .14 * nz(w * 50, v * 50, 5)
    a = math.hypot((w + .50) / .25, (v - .03) / .15) - 1 + n * .8          # front left corner
    b = math.hypot((w - .60) / .17, (v - .04) / .10) - 1 + n * .9
    # long slit across the right half
    t = min(1, max(0, (w - .05) / .55))
    c = abs(v - (.52 + .10 * t + .05 * nz(w * 6, 0, 3))) / .030 - math.sin(math.pi * t) * (1 + n) if 0 < t < 1 else 9
    return min(a, b, c) * .2


def paint(cs):
    c = cs[FR]
    K = lambda *k: np.isin(c.kind, k).astype("f4")
    d, arm = c.own(ID, "diff"), c.own(ID, "arm")
    c.own_normal(ID)
    own = c.src[:, 0] >= 0
    lum = np.where(own, d.mean(1) / .27, 1)
    met = K(CHR, GUARD, SPOKE, BOLT, PLATE)
    J = np.array(json.load(open(os.path.join(ht.CACHE, "wheelchair_rig.json")))["joints"], "f4")
    dj, _ = ht.cKDTree(J).query(c.P, workers=2)
    joint = np.clip(1 - np.maximum(dj - .013, 0) / .034, 0, 1) ** 1.6                    # moisture and flux stay at the welds
    ht.chrome(c, K(CHR), "chr", .9, .42, base=np.clip(.75 + .25 * lum, .7, 1.15)[:, None])
    # scanned wear (scratches, smudges) modulates our base
    c.rough = np.where((met > 0) & own, c.rough * .75 + arm[:, 1] * .35, c.rough)
    # controlled oxidation: brown bloom and lifting plate around the welds, thin runs below them, bare again where hands and trousers rub
    m1, m2, m3 = c.noise(34, "ox1", 5), c.noise(150, "ox2", 4), c.noise(620, "ox3", 2)
    k = K(CHR, WELD)
    ox = m1 * .45 + m2 * .27 + m3 * .08 + joint * .30 + (1 - c.ao) * .22 + ht.ss(-c.up, .2, .9) * .05
    c.tint(k * ht.ss(ox, .52, .72) * .75, (.66, .47, .31))
    c.lay(k * ht.ss(ox, .54, .74) * .55, rough=.52)
    ht.rust(c, k * ht.ss(ox, .685, .755) * .92, "ox", dh=.05)
    k = K(WELD)
    c.lay(k * .55, ht.srgb("#5d554b")[None] * (.6 + .8 * m2[:, None]), .46, .9)
    c.tint(k * ht.ss(1 - c.ao, .05, .5) * .6, (.45, .34, .25))
    c.lay(K(CHR) * ht.ss(np.exp(-((c.y + .10) / .20) ** 2) * (c.z > .77) * .5 + m1 * .5, .55, .75) * .6, rough=.17)   # arm tubes polished by hands
    # skirt guards: dull rolled steel, stained
    k = K(GUARD)
    n1, n2, n3 = c.noise(9, "g1", 5), c.noise(60, "g2", 4), c.noise(500, "g3", 2, stretch=(1, 1, .1))
    c.lay(k, ht.srgb("#a7a49d")[None] * (.70 + .45 * n1[:, None]) * np.clip(.6 + .4 * lum, .5, 1.3)[:, None], .30 + .28 * n1 + .1 * n3, 1)
    c.tint(k * ht.ss(n2 * .35 + n1 * .65, .46, .74) * .5, (.62, .52, .42))
    s = c.scratches(1400, "gs", .01, .12, .0003)
    c.lay(k * s * .5, ht.srgb("#b5b0a6"), .3)
    c.h -= k * s * .02
    ht.rust(c, k * ht.ss(n2 * .45 + n1 * .35 + (1 - c.ao) * .5 + c.edge * .9, .68, .78), "gr")
    # spokes and bolts
    k = K(SPOKE)
    n = c.noise(45, "sp", 3)
    c.lay(k, ht.srgb("#b0a796")[None] * (.75 + .45 * n[:, None]), .28 + .2 * n, 1)
    ht.rust(c, k * ht.ss(n + ht.ss(c.z, .55, .05) * .10, .66, .82) * .85, "spr", dh=.02)
    k = K(BOLT)
    n = c.noise(120, "bo", 3)
    c.lay(k, ht.srgb("#77716a")[None] * (.7 + .5 * n[:, None]), .38 + .2 * n, 1)
    ht.rust(c, k * ht.ss(n * .8 + (1 - c.ao) * .45, .52, .72), "bor", dh=.03)
    # foot plates: cast aluminium, black grime between the ribs, polished ridge tops
    k = K(PLATE)
    n1, n2 = c.noise(18, "p1", 4), c.noise(230, "p2", 3)
    c.lay(k, ht.srgb("#8a8478")[None] * (.55 + .5 * n1[:, None]), .36 + .2 * n2, 1)
    g = k * np.clip(ht.ss(1 - c.ao, .03, .30) * .9 + ht.ss(n1 * .8 + n2 * .2, .55, .8) * .45, 0, 1)
    c.lay(g * .9, ht.srgb("#30281f") * (.6 + .8 * n2[:, None]), .7, 0)
    c.lay(k * ht.ss(c.edge, .06, .25) * ht.ss(n2, .3, .55), ht.srgb("#b3aea4"), .28, 1)
    ht.rust(c, k * ht.ss(n1 * .55 + n2 * .2 + (1 - c.ao) * .3, .60, .72) * .8, "plr", dh=.04)
    # tyres: perished grey-brown rubber, clean-worn tread, mud in the grooves
    k = K(TYR)
    ht.rubber(c, k, "ty", "#2e2a25", "#5a5243", .62)
    ra = np.hypot(c.y - .234, c.z - .3037) * (np.abs(c.x) > .27) + 9 * (np.abs(c.x) <= .27)
    c.lay(k * ht.ss(ra, .300, .3035) * ht.ss(c.noise(60, "tw", 4), .3, .6) * .55, ht.srgb("#4b463e")[None] * (.7 + .5 * c.noise(700, "tw2", 2)[:, None]), .58)   # tread worn smooth
    n = c.noise(26, "tt", 4)
    c.tint(k * ht.ss(1 - np.where(own, arm[:, 0], 1), .1, .5) * .8, (.45, .42, .38))
    c.lay(k * ht.ss(n + (1 - c.ao) * .3, .62, .80) * .7, ht.srgb("#2c261f"), .9)
    ht.rubber(c, K(GRIP), "gr", "#17161a", "#36322e", .25)
    c.lay(K(GRIP) * ht.ss(c.noise(30, "gw", 3), .5, .7) * .7, rough=.36)
    ht.dust(c, K(CHR, GUARD, BOLT, PLATE, TYR, GRIP), .20, "du")
    # water-line grime near the floor
    lo = ht.ss(c.z, .20, .02) * (.4 + .8 * c.noise(40, "lo", 4))
    c.tint(lo * (met > 0) * .6, (.62, .50, .38))
    c.rough += lo * met * .15
    c.save("T_Hero_WheelchairFrame")

    c = cs[VI]
    k = np.isin(c.kind, (VIN,)).astype("f4")
    vinyl(c, k)
    w = (c.kind == CANV).astype("f4")
    n1, n2 = c.noise(30, "cv1", 4), c.noise(240, "cv2", 3)
    wv = np.sin(c.x / .00085 * np.pi) * np.sin(c.y / .00085 * np.pi)
    c.lay(w, ht.srgb("#7b6a4e")[None] * (.45 + .45 * n1 + .25 * n2 + .12 * wv)[:, None], .93, 0)
    c.h += w * wv * .05
    c.tint(w * ht.ss(n1, .45, .7) * .7, (.50, .38, .28))
    t = (c.kind == THREAD).astype("f4")
    c.lay(t, ht.srgb("#9b8a68")[None] * (.45 + .6 * c.noise(60, "th", 3))[:, None], .85, 0)
    c.save("T_Hero_WheelchairVinyl")


def vinyl(c, k):
    """Brown leatherette: embossed grain, compression creases, cracked paint film, rubbed-through canvas, open splits."""
    n1, n2, n3 = c.noise(6, "v1", 4), c.noise(42, "v2", 4), c.noise(260, "v3", 3)
    lea = c.scan("fabric_leather_02", "diff", .42)
    lum = 1 if lea is None else np.clip(lea.mean(1) / lea.mean(), .4, 1.9)
    disp = c.scan("fabric_leather_02", "disp", .42)
    base = ht.srgb("#392a21")
    c.lay(np.ones(len(k)), base[None] * ((.62 + .62 * n1) * (.55 + .45 * lum) * (.9 + .2 * n3))[:, None], .25 + .17 * n2, 0)
    grain, _, _ = c.cells(.0017, "gr", .5)
    c.h += k * (np.minimum(grain, .0006) / .0006 * .045 + n3 * .02)
    if disp is not None:
        c.h += k * (disp[:, 0] - .5) * .22
    # creases: ridged noise pulled along the tension direction
    cr = c.noise(16, "cr", 4, ridged=True) * .6 + c.noise(46, "cr2", 3, ridged=True) * .4
    f = ht.ss(cr, .66, .88)
    c.h -= k * f * .42
    c.tint(k * f * .65, (.42, .38, .34))
    ridge = ht.ss(cr, .50, .64) * (1 - f)
    c.lay(k * ridge * ht.ss(n2, .45, .7) * .35, ht.srgb("#5f4a3c"), .5)                 # colour rubbed off along the folds
    # seat / pad wear zones, in game space
    top = ht.ss(c.up, .25, .8)
    wear = np.clip(ht.ss(n1 * .45 + n2 * .35 + n3 * .1 + c.edge * .8 + top * .12, .60, .80), 0, 1)
    c.lay(k * wear * (.10 + .26 * top), ht.srgb("#6a5240")[None] * (.6 + .7 * n3[:, None]), .62)
    # crack network, open where worn
    e, cv, _ = c.cells(.0085, "ck", 1.0)
    e2, _, _ = c.cells(.0034, "ck2", .8)
    act = ht.ss(n1 * .4 + n2 * .4 + top * .20 + f * .15, .42, .66)
    w = .00012 + .00055 * act * cv
    ck = (1 - ht.ss(e, w * .6, w * 1.4)) * act
    ck2 = (1 - ht.ss(e2, .00010, .00026)) * ht.ss(act, .55, .9) * .8
    m = np.maximum(ck, ck2) * k
    c.lay(m * .95, ht.srgb("#1d120b"), .85, 0, -.22)
    c.lay((1 - ht.ss(e, w, w * 2.2)) * act * k * .28, ht.srgb("#6b4e3a"), .6, None, .05)   # lifted pale lips
    # flaked patches down to the woven backing
    flk = ht.ss(n2 * .5 + n1 * .3 + cv * .22 + top * .07 + c.edge * .3, .85, .865) * ht.ss(act, .4, .7) * k * ht.ss(top, .3, .8)
    # splits of the seat, evaluated in the space the geometry was built in
    S = .90
    ax = np.abs(c.x)
    xs = np.sign(c.x) * np.where(ax > .200, ax + .035, ax / (.200 / .235)) / S
    ws, vs = xs / (XU + .0135), ((c.y - .10) / S + .436) / .522
    seat = (np.abs(ws) < 1.02) & (vs > -.03) & (vs < 1.02) & (c.z < .56) & (c.z > .42) & (k > 0)
    sp = np.full(len(k), 9.0, "f4")
    ids = np.nonzero(seat)[0]
    if len(ids):
        g = 420
        U, W = np.meshgrid(np.linspace(-1.05, 1.05, g), np.linspace(-.05, 1.05, g))
        G = np.array([split(a, b) for a, b in zip(U.ravel(), W.ravel())], "f4").reshape(g, g)
        sp[ids] = ht.ndi.map_coordinates(G, [(vs[ids] + .05) / 1.1 * (g - 1), (ws[ids] + 1.05) / 2.1 * (g - 1)], order=1, mode="nearest")
    sp = sp + (n3 - .5) * .035 + (n2 - .5) * .03
    op = np.maximum(1 - ht.ss(sp, -.004, .004), flk * .9)
    front = 1 - ht.ss(vs, .0, .55)                                                       # sweat and light bleach the front half most
    lip = (1 - ht.ss(sp, .0, .045)) * (1 - op) * seat
    c.lay(lip * ht.ss(n2 + n3 * .3, .5, .8) * .8, ht.srgb("#80502e"), .55, None, .35)
    fib = c.noise(1500, "f1", 2, stretch=(1, .12, 1)) * .5 + c.noise(1500, "f2", 2, stretch=(.12, 1, 1)) * .5
    streak = c.noise(26, "fs", 4, stretch=(1, .18, 1))
    foam = ht.srgb("#74512f")[None] * (.12 + .45 * n2 + .45 * fib + .35 * streak)[:, None]
    c.lay(op, foam, .92, 0, -.55)
    c.h += op * (fib - .5) * .16
    c.tint(op * ht.ss(n2 * .6 + n1 * .4, .42, .68) * .8, (.42, .33, .26))
    c.tint(k * (1 - op) * (1 - ht.ss(np.abs(sp), 0, .02)) * seat * .6, (.35, .3, .25))
    und = k * ht.ss(-c.up, .5, .85) * (c.z > .40) * (c.z < .56) * (np.abs(c.x) < .24) * (c.y < .2)       # underside: bare carrier cloth
    c.lay(und, ht.srgb("#5d5140")[None] * (.5 + .5 * n1 + .3 * fib)[:, None], .93, 0)
    # wrinkles that run to the screws: polished crests, dark valleys
    c.lay(k * (1 - op) * ht.ss(c.noise(13, "crest", 4, stretch=(.35, 1, 1), ridged=True), .62, .86) * top * .5, ht.srgb("#5b4230"), .30)
    # stains, handling gloss, dust in the folds
    c.tint(k * ht.ss(c.noise(11, "st", 4), .52, .70) * .5, (.55, .50, .46))
    c.lay(k * ht.ss(c.noise(8, "gl", 3), .5, .72) * (1 - op) * .7, rough=.27)
    c.tint(k * ht.ss(1 - c.aol, .25, .8) * .5, (.55, .50, .45))
    k2 = (c.kind == CAN).astype("f4")                                                                           # plywood under the pads
    c.lay(k2, ht.srgb("#5a4026")[None] * (.5 + .8 * c.noise(120, "pw", 3, stretch=(1, .08, 1)))[:, None], .8, 0)
    ht.dust(c, np.ones(len(k)), .28, "vd", "#7a6d5a")


TURN = {-1: 27, 1: -11}


def rig():
    """{piece: (tag, pivot in scan space, hinge axis, parent, limits in degrees)}; valid after build() ran in this process or from the cache."""
    c = json.load(open(os.path.join(ht.CACHE, "wheelchair_rig.json")))
    d = {}
    for s, k in ((-1, "L"), (1, "R")):
        M = T(s * .277, -.466, 0) @ R(TURN[s], 'Z')
        d["Wheel" + k] = ("wheel" + k, (s * .3535, .1495, .3435), (1, 0, 0), "Frame", None)
        d["Castor" + k] = ("castor" + k, (s * .277, -.4662, .2210), (0, 0, 1), "Frame", None)
        d["CastorWheel" + k] = ("cwheel" + k, tuple(M @ Vector((0, -.507 + .466, .1095))), tuple(M.to_3x3() @ Vector((1, 0, 0))), "Castor" + k, None)
        d["Footplate" + k] = ("foot" + k, c["foot" + k][0], c["foot" + k][1], "Frame", [0, 88])
        d["Brake" + k] = ("brake" + k, (s * .340, -.3205, .5235), (1, 0, 0), "Frame", [0, 42])
        d["BrakeJaw" + k] = ("jaw" + k, (s * .343, -.2535, .5185), (1, 0, 0), "Frame", [0, 18])
    return d


TAGS = ["frame"] + [t + k for t in ("wheel", "castor", "cwheel", "foot", "brake", "jaw") for k in "LR"]
PIECES = {"SM_Prop_Wheelchair_" + n + k: t + k for n, t in (("Wheel", "wheel"), ("Castor", "castor"), ("CastorWheel", "cwheel"), ("Footplate", "foot"), ("Brake", "brake"), ("BrakeJaw", "jaw")) for k in "LR"}
VARIANTS = {"SM_Prop_Wheelchair": (), "SM_Prop_Wheelchair_Frame": tuple(t for t in TAGS if t != "frame")}
VARIANTS.update({n: tuple(t for t in TAGS if t != g) for n, g in PIECES.items()})


def pivot(name, o):
    """Moving pieces: origin on the physical axis."""
    if name in PIECES:
        o.data.transform(Matrix.Translation(-fin(rig()[name.rsplit("_", 1)[1]][1])))


def over(name):
    if name == "SM_Prop_Wheelchair_Frame":
        return dict(physics=False, mass=12.0, note="Fixed frame of the animated wheelchair; the moving pieces attach at their rig.pivot_cm.")
    t, p, ax, parent, lim = rig()[name.rsplit("_", 1)[1]]
    p = fin(p)
    return dict(physics=False, mass=1.0, note="Moving piece of SM_Prop_Wheelchair; origin on its real axis.",
                extra={"rig": {"parent": "SM_Prop_Wheelchair_" + parent, "pivot_cm": [round(100 * p.x, 3), round(-100 * p.y, 3), round(100 * p.z, 3)],
                               "axis": [round(ax[0], 4), round(-ax[1], 4), round(ax[2], 4)], "limits_deg": lim}})


P = Prop("SM_Prop_Wheelchair", build, paint, {FR: surf("T_Hero_WheelchairFrame"), VI: surf("T_Hero_WheelchairVinyl", "Fabric")}, {FR: 2048, VI: 2048},
         physics=True, collision="convex", mass=19.0, ground=0.0, variants=VARIANTS, post=pivot, over={n: (lambda n=n: over(n)) for n in VARIANTS if n != "SM_Prop_Wheelchair"}, source="polyhaven/" + ID, note="Frame, wheels, castors from Poly Haven wheelchair_01 (CC0), heavily modified; upholstery, spokes, pads, footrests ours.")


def ref_light(objs):
    """REF1: warm-neutral light from the camera side, low, strong; blue moon from the window on the left."""
    bs.world((.03, .038, .055), 1.0)
    spot((-1.3, -3.3, 2.1), (.05, 0, .38), 760, (1, .88, .70), 30, .07, .7)
    area((-1.9, -2.2, 1.5), (0, 0, .5), 1.2, 13, (1, .88, .72))
    sun = bpy.data.lights.new("moon", 'SUN')
    sun.energy, sun.color, sun.angle = 1.1, (.55, .72, 1), .02
    o = bpy.data.objects.new("moon", sun)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = _aim((-3, -1.4, 3.2), (0, 0, 0))
    area((-3.0, 1.6, 1.9), (0, 0, .5), 1.8, 26, (.5, .68, 1))
    area((1.5, 3.0, 2.8), (0, 0, .8), .8, 7, (1, .85, .45))


if __name__ == "__main__":
    from heroprop import _aim
    turn = Matrix.Rotation(math.radians(33), 4, 'Z')
    N = ["SM_Prop_Wheelchair"]

    def neutral():
        stage(N, [turn], (1000, 1000), ((0, -3.1, 1.25), (0, 0, .47)), out="wc_neutral.png", fov=24)

    def ref():
        stage(N, [turn], (900, 950), ((-.20, -2.70, 1.40), (.02, -.02, .43)), "ref", 25, wall=1.1, out="wc_ref.png", setup=ref_light, exposure=.6)
        side_by_side("REF1_corridor_207.png", (480, 440, 840, 820), "wc_ref.png", "hero_wheelchair.png")

    def close():
        stage(N, [turn], (1100, 900), ((-.15, -1.25, 1.05), (.06, -.10, .52)), out="wc_close.png", fov=32)

    def closelow():
        stage(N, [turn], (1100, 900), ((-.75, -1.05, .55), (-.05, -.10, .26)), out="wc_closelow.png", fov=36)

    def back():
        stage(N, [Matrix.Rotation(math.radians(205), 4, 'Z')], (1000, 1000), ((0, -2.9, 1.35), (0, 0, .47)), out="wc_back.png", fov=25)
    def sides():
        """Both flanks under the same light: wear must be equivalent."""
        im = []
        for k, a in enumerate((90, -90)):
            f = stage(N, [Matrix.Rotation(math.radians(a), 4, 'Z')], (900, 850), ((0, -2.6, .95), (0, 0, .46)), out="wc_side%d.png" % k, fov=28)
            im.append(f)
    P.main(sides=sides, neutral=neutral, ref=ref, close=close, closelow=closelow, back=back)
