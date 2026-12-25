"""SM_Prop_Wheelchair for REF1. Frame, wheels and castors: Poly Haven `wheelchair_01` (CC0), upholstery, spokes, arm pads and
folding footrests are ours. Steps: geo bake tex export | neutral ref close back"""
from heroprop import *

ID = "wheelchair_01"
FR, VI = "MI_Hero_WheelchairFrame", "MI_Hero_WheelchairVinyl"
CHR, TYR, GRIP, VIN, CAN, GUARD, SPOKE, BOLT, PLATE = range(1, 10)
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


def build(h):
    rng = h.rng
    me, parts = scan_parts()
    h.use(slot=FR)
    metres = 2048 / 778.27
    # castors point different ways: turn everything of a castor about its stem
    turn = {-1: 27, 1: -11}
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
        if n > 4000:
            # the frame: a knock in the left arm tube, slightly bent handle on the right
            for i in {v for f in fs for v in me.polygons[f].vertices}:
                c = me.vertices[i].co
                if c.x < 0 and c.z > .8 and c.y < .0:
                    c.z -= .006 * math.exp(-((c.y + .22) / .07) ** 2)
                    c.x += .004 * math.exp(-((c.y + .22) / .07) ** 2)
        if hi[2] > 1.0 and False:
            pass
        h.use(kind=k, scale=.8 if k == BOLT else 1.0)
        h.take(me, fs, [k] * n, M, metres)
    h.use(scale=1.0)

    # ---- spokes: 32 per wheel, laced three-cross from both hub flanges, nipples at the rim; one missing, two bent
    yc, zc = .1495, .3435
    for s in (-1, 1):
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

    # ---- skirt guards: plain sheet steel, hemmed on top, dented by knees and door frames
    for s in (-1, 1):
        def guard(u, v, s=s):
            y, z = -.462 + .594 * u, .566 + .176 * v
            z += (.055 * (1 - u) - .020) * .25
            e = smooth(min(u, 1 - u) / .10) * smooth(min(v + .05, 1.05 - v) / .15)
            d = .0045 * nz(u * 3.1 + s, v * 1.6, 8) - .0085 * math.exp(-((u - .62 + .1 * s) / .13) ** 2 - ((v - .45) / .32) ** 2) + .0018 * nz(u * 9, v * 5, s)
            return Vector((s * (.2915 + d * e), y, z))
        h.use(kind=GUARD, slot=FR, scale=1.0)
        h.sheet(guard if s > 0 else (lambda u, v: guard(1 - u, v)), 30, 10, .594, .176, thick=.0015)
        h.tube([guard(i / 24, 1) + Vector((-s * .0008, 0, 0)) for i in range(25)], .0032, seg=8, maxlen=.3)
        for u in (.0, 1.0):
            h.tube([guard(u, i / 6) + Vector((-s * .0008, 0, 0)) for i in range(7)], .0024, seg=8)

    # ---- folding footrests: hanger tube with clamp sleeves, strut, pressed plate with rolled rim and ribs
    for s in (-1, 1):
        x, yp = s * .277, -.452
        off = .0 if s > 0 else .006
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
        h.use(kind=CHR)
        h.lathe([(.0118, 0), (.0135, .002), (.0135, .012), (.0105, .016), (0, .0165)], align(end, dirv), 16)          # rubberless end plug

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
            f += math.exp(-d * d) * .0050 * smooth((ax - .45) / .5) * (1 if side == 0 else 1)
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
    h.sheet(lambda u, v: back(u, v) + Vector((0, 0, 0)), nu, nv, .56, z1 - z0, thick=.0028)
    for zz, rr in ((1.0, .0050), (0.0, .0045)):  # hems
        pts = [back(u / 34, zz) + Vector((0, -.0012, -.001 if zz else .001)) for u in range(35)]
        h.tube(pts, rr, seg=8, squash=.7, maxlen=.3)
    h.use(kind=VIN)
    for su in (.33, .67):                         # double-stitched welt
        h.tube([back(su, v / 26) + Vector((0, -.0030, 0)) for v in range(1, 26)], .0022, seg=6, squash=.8, caps=False)

    # ---- seat: vinyl over canvas, split along the front edge
    ya, yb = -.436, .086
    ys = [-.404, -.269, -.163, -.046, .073]

    def rail(y):
        return .5725 + (.073 - y) * .0655

    def seat(u, v):
        w = u * 2 - 1
        ax = abs(w)
        y = ya + (yb - ya) * v
        ridge = 0
        for q in ys:
            d = (y - q) / .034
            ridge += math.exp(-d * d) * .0045 * smooth((ax - .35) / .6)
        pull = 1 - ax ** 2.2
        z = rail(y) - .056 * pull * (.72 + .28 * math.sin(math.pi * v)) - .006 * (1 - ridge / .0045) * smooth((ax - .5) / .5) * pull
        z += ridge * .7 + .0070 * nz(w * 2.4, y * 6, 21) * pull
        rid = abs(nz(w * 2.2 + 1.1 * y, y * 13, 33))
        z += .0060 * (1 - smooth(rid / .22)) * pull * (.3 + .7 * smooth((nz(w * 2, y * 5, 12) + .25) / .5))
        z += .0020 * nz(w * 12, y * 22, 3) * pull
        fr = smooth((.085 - v) / .085)           # the front rolls under
        z -= fr * fr * .010
        yy = y + .004 * nz(w * 7, 1, 2) * fr
        lift = tear(w, v)
        z += lift * .0055
        e = smooth((ax - .93) / .07)
        return Vector((w * (XU + .0135), yy, z - e * .010))

    def tear(w, v):
        """0..1 near the lips of the two splits (vinyl curls up there)."""
        d = split(w, v)
        return math.exp(-((d - .02) / .035) ** 2) * (1 if d > 0 else .2)
    h.sheet(seat, 70, 56, .58, .53, thick=.0030)
    pts = [seat(u / 40, 0) + Vector((0, .002, -.003 + .0015 * nz(u * .9, 0, 0))) for u in range(41)]
    h.tube(pts, .0055, seg=8, maxlen=.3)
    h.tube([seat(u / 34, 1) + Vector((0, -.002, -.003)) for u in range(35)], .0048, seg=8, maxlen=.3)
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
        h.use(kind=CAN)
        h.poly([(p.x * .93, p.y * .985) for p in O], .006, M @ T(0, 0, -.006), bevel=.001)

    # ---- to game space: floor pivot, realistic width
    S = .90

    def fin(p):
        p = p * S
        ax = abs(p.x)
        d = .035
        p.x = math.copysign(ax - d if ax > .235 else ax * (.200 / .235), p.x)
        return Vector((p.x, p.y + .10, p.z - .006 * S))
    h.warp(fin)


def split(w, v):
    """Signed distance-like field of the seat splits (negative = open), in normalised seat space."""
    n = .5 * nz(w * 9, v * 9, 77) + .28 * nz(w * 23, v * 23, 7) + .14 * nz(w * 50, v * 50, 5)
    a = math.hypot((w + .50) / .34, (v - .02) / .20) - 1 + n * .8          # front left corner
    b = math.hypot((w - .50) / .27, (v - .05) / .13) - 1 + n * .9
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
    ht.chrome(c, K(CHR), "chr", .8, .25, base=np.clip(.75 + .25 * lum, .7, 1.15)[:, None])
    # scanned wear (scratches, smudges) modulates our base
    c.rough = np.where((met > 0) & own, c.rough * .75 + arm[:, 1] * .35, c.rough)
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
    ht.rubber(c, k, "ty", "#4f483d", "#746955", .7)
    n = c.noise(26, "tt", 4)
    c.tint(k * ht.ss(1 - np.where(own, arm[:, 0], 1), .1, .5) * .8, (.45, .42, .38))
    c.lay(k * ht.ss(n + (1 - c.ao) * .3, .62, .80) * .7, ht.srgb("#2c261f"), .9)
    ht.rubber(c, K(GRIP), "gr", "#15151a", "#3d3a38", .35)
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
    c.save("T_Hero_WheelchairVinyl")


def vinyl(c, k):
    """Brown leatherette: embossed grain, compression creases, cracked paint film, rubbed-through canvas, open splits."""
    n1, n2, n3 = c.noise(6, "v1", 4), c.noise(42, "v2", 4), c.noise(260, "v3", 3)
    lea = c.scan("fabric_leather_02", "diff", .42)
    lum = 1 if lea is None else np.clip(lea.mean(1) / lea.mean(), .4, 1.9)
    disp = c.scan("fabric_leather_02", "disp", .42)
    base = ht.srgb("#392a21")
    c.lay(np.ones(len(k)), base[None] * ((.62 + .62 * n1) * (.55 + .45 * lum) * (.9 + .2 * n3))[:, None], .31 + .16 * n2, 0)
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
    c.lay(k * wear * (.12 + .45 * top), ht.srgb("#6a5240")[None] * (.6 + .7 * n3[:, None]), .62)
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
    c.lay(lip * .8, ht.srgb("#8a5530"), .55, None, .35)
    fib = c.noise(1500, "f1", 2, stretch=(1, .12, 1)) * .5 + c.noise(1500, "f2", 2, stretch=(.12, 1, 1)) * .5
    foam = ht.srgb("#7a5230")[None] * (.25 + .55 * n2 + .55 * fib)[:, None]
    c.lay(op, foam, .92, 0, -.55)
    c.h += op * (fib - .5) * .16
    c.tint(op * ht.ss(n2 * .6 + n1 * .4, .42, .68) * .8, (.42, .33, .26))
    c.tint(k * (1 - op) * (1 - ht.ss(np.abs(sp), 0, .02)) * seat * .6, (.35, .3, .25))
    # stains, handling gloss, dust in the folds
    c.tint(k * ht.ss(c.noise(11, "st", 4), .52, .70) * .5, (.55, .50, .46))
    c.lay(k * ht.ss(c.noise(8, "gl", 3), .5, .72) * (1 - op) * .7, rough=.27)
    c.tint(k * ht.ss(1 - c.aol, .25, .8) * .5, (.55, .50, .45))
    k2 = 1 - k                                                                           # plywood under the pads
    c.lay(k2, ht.srgb("#5a4026")[None] * (.5 + .8 * c.noise(120, "pw", 3, stretch=(1, .08, 1)))[:, None], .8, 0)
    ht.dust(c, np.ones(len(k)), .28, "vd", "#7a6d5a")


P = Prop("SM_Prop_Wheelchair", build, paint, {FR: surf("T_Hero_WheelchairFrame"), VI: surf("T_Hero_WheelchairVinyl", "Fabric")}, {FR: 2048, VI: 2048},
         physics=True, collision="convex", mass=19.0, ground=0.0, source="polyhaven/" + ID, note="Frame, wheels, castors from Poly Haven wheelchair_01 (CC0), heavily modified; upholstery, spokes, pads, footrests ours.")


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
