"""Room 207 and corridor furniture (REF11, REF1): enamel bed with ticking mattress and folded blanket, green steel bedside cabinet,
brass lamp, two service trolleys, notice board with curled papers, dark skirting.
    python3 ward.py [bed cabinet lamp trolley board skirt] [geo bake tex export] [look]"""
from heroprop import *
from heroprop import _aim
from door import rrect

BD, MT, CB, LP, TR, CL, NB, SK = ("MI_Hero_" + s for s in ("Bed", "Mattress", "Cabinet", "BrassLamp", "Trolley", "Cloth", "NoticeBoard", "Skirting"))
ENAMEL, WIRE, FOOT, TICK, PIPING, WOOL, CREAM, GREEN, CHROME, BRASS, INNER, TUBE, TRAY, RUB, CLOTH, GLASS, WOODF, CORK, PIN, STONE = range(1, 21)
PAPER = 100
FRONT = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # local XY -> XZ, local +Z -> towards the viewer (-Y)
nz = lambda a, b=0.0, c=0.0: mnoise.noise(Vector((a, b, c)))


# ------------------------------------------------------------------ bed
BL, BW = 1.94, .90


def bed(h):
    """Iron bed, head at -X: bent tube ends, pressed side rails on corner castings, wire base, cup feet."""
    h.use(kind=ENAMEL, slot=BD)
    r = .0190
    for sx, H, n in ((-1, 1.015, 5), (1, .840, 5)):
        x = sx * BL / 2
        w = BW / 2 - r
        h.tube([(x, -w, .085), (x + sx * .003, -w, .5), (x, -w, H - r), (x, 0, H - r + .002), (x, w, H - r), (x, w, .5), (x, w, .085)], r, rad=.115, seg=18, step=7, maxlen=.5)
        for z in (H - .135, .455):                                                       # cross bars
            h.tube([(x, -w, z), (x, 0, z - .002), (x, w, z)], .0095, seg=12)
        for i in range(n):
            y = -w + 2 * w * (i + 1) / (n + 1)
            b = (.012 if (i == 3 and sx < 0) else 0)
            h.tube([(x, y, .455), (x + b, y + b * .6, .66), (x, y, H - .135)], .0068, rad=.2, seg=10, maxlen=.3)
            h.tube([(x, y, H - .135), (x, y, H - r)], .0068, seg=10)
            for z in (.455, H - .135):                                                   # cast knuckles at the crossings
                h.lathe([(.0070, -.013), (.0115, -.011), (.0135, -.004), (.0135, .004), (.0115, .011), (.0070, .013)], T(x, y, z), 12)
        for y in (-w, w):
            for z, q in ((.455, .024), (H - .135, .020)):
                h.lathe([(r, -q), (r + .0035, -q + .002), (r + .0045, 0), (r + .0035, q - .002), (r, q)], T(x, y, z), 18)
            # corner casting that takes the side rail wedge
            h.box((.050, .046, .105), (x - sx * .012, y, .372), bevel=.006, seg=3)
            h.box((.030, .014, .085), (x - sx * .045, y + (.020 if y > 0 else -.020), .372), bevel=.003)
            h.use(kind=WIRE)
            h.screw((x + sx * .0135, y, .395), (sx, 0, 0), .0075, .005, "hex")
            h.use(kind=ENAMEL)
            # foot: rust-ringed cup
            h.use(kind=FOOT)
            h.lathe([(0, 0), (.0320, 0), (.0350, .004), (.0355, .014), (.0300, .026), (.0235, .036), (.0225, .060), (.0245, .066), (.0245, .088), (.0195, .092)], T(x, y, 0), 24)
            h.use(kind=ENAMEL)
            # scroll brace
            p = [(x - sx * .012, y, .165), (x - sx * .060, y, .185), (x - sx * .150, y, .275), (x - sx * .215, y, .320), (x - sx * .245, y, .342)]
            h.tube(p, .0075, rad=.05, seg=10, squash=.55, up=(0, 1, 0))
    for sy in (-1, 1):                                                                   # pressed angle rails, slightly bowed
        y = sy * (BW / 2 - .002)
        n = 14
        path = [(-BL / 2 + .055 + (BL - .11) * i / n, y - sy * .004 * math.sin(math.pi * i / n), .372 - .007 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        P = [(-.0022, -.047), (.0022, -.047), (.0022, .0445), (.0040, .0465), (.0300, .0470), (.0300, .0500), (.0010, .0500), (-.0016, .0485), (-.0022, .0455)]
        P = [(-a * sy, b) for a, b in P]
        if sy > 0:
            P = P[::-1]
        h.sweep(P if sy < 0 else P, path, up=(0, 0, 1), maxlen=.5)
        h.use(kind=WIRE)
        for i in range(9):
            h.screw((-BL / 2 + .15 + i * (BL - .30) / 8, y + sy * .0020, .388), (0, sy, 0), .0050, .0026, "dome", 12)
        h.use(kind=ENAMEL)
    h.use(kind=WIRE, scale=.5)                                                           # wire base: long flats and hooks
    for i in range(9):
        y = -BW / 2 + .06 + i * (BW - .12) / 8
        h.tube([(-BL / 2 + .06, y, .424), (-.4, y, .413), (.2, y, .409), (BL / 2 - .06, y, .424)], .0016, rad=1, seg=6, caps=False)
    for i in range(15):
        x = -BL / 2 + .10 + i * (BL - .20) / 14
        s = .012 * math.sin(math.pi * i / 14)
        h.tube([(x, -BW / 2 + .030, .422), (x, 0, .417 - s), (x, BW / 2 - .030, .422)], .0085, rad=.4, seg=8, squash=.2, up=(0, 0, 1), caps=False)
    # ---- mattress
    ML, MW, Z0, Z1, RC = 1.835, .845, .432, .555, .075
    a, b = ML / 2, MW / 2
    tuft = [(-.70 + .35 * i, y) for i in range(5) for y in (-.21, .21)] + [(-.52 + .35 * i, 0) for i in range(4)]

    def plan(u, v):
        x, y = (2 * u - 1) * a, (2 * v - 1) * b
        kx, ky = max(0, (abs(x) - (a - RC)) / RC), max(0, (abs(y) - (b - RC)) / RC)
        qx, qy = kx * math.sqrt(1 - ky * ky / 2), ky * math.sqrt(1 - kx * kx / 2)
        x = math.copysign(min(abs(x), a - RC) + qx * RC, x)
        y = math.copysign(min(abs(y), b - RC) + qy * RC, y)
        d = min(a - abs(x), b - abs(y)) if not (kx and ky) else RC * (1 - math.hypot(qx, qy))
        return x, y, max(0, d)

    def sag(x, y):
        return -.030 * math.exp(-((x + .15) / .55) ** 2 - (y / .28) ** 2) + .009 * nz(x * 2.1, y * 2.6, 3)

    def top(u, v):
        x, y, d = plan(u, v)
        z = Z1 + .024 * (1 - math.exp(-d / .035)) + sag(x, y) * smooth(d / .12)
        z += sum(-.013 * math.exp(-((x - p) ** 2 + (y - q) ** 2) / .0011) for p, q in tuft)
        z += (.0045 * abs(nz(x * 9 + 3 * nz(x * 2, y * 2), y * 3.0, 7)) + .003 * nz(x * 5, y * 16, 2)) * smooth(d / .03)
        return Vector((x, y, z))
    h.use(kind=TICK, slot=MT)
    h.sheet(top, 150, 72, ML, MW)
    h.use(scale=.35)
    h.sheet(lambda u, v: Vector((*plan(1 - u, v)[:2], Z0 - .004 * smooth(plan(1 - u, v)[2] / .05))), 40, 20, ML, MW)
    h.use(scale=1.0)
    per = []
    for cx, cy, a0 in ((a - RC, b - RC, 0), (-a + RC, b - RC, 90), (-a + RC, -b + RC, 180), (a - RC, -b + RC, 270)):
        per += [Vector((cx + RC * math.cos(math.radians(a0 + 90 * i / 8)), cy + RC * math.sin(math.radians(a0 + 90 * i / 8)), 0)) for i in range(9)]
    ln = [0]
    for p, q in zip(per, per[1:] + per[:1]):
        ln.append(ln[-1] + (q - p).length)
    Lp = ln[-1]

    def at(t):
        t = (t % 1) * Lp
        k = max(i for i in range(len(per)) if ln[i] <= t)
        p, q = per[k], per[(k + 1) % len(per)]
        f = (t - ln[k]) / max(1e-9, ln[k + 1] - ln[k])
        e = (q - p).normalized()
        return p.lerp(q, f), Vector((e.y, -e.x, 0))

    def lift(p):
        return .006 * nz(p.x * 3, p.y * 3, 9) - (.010 * math.exp(-((p.x + .1) / .5) ** 2) if abs(p.y) > b - .02 else 0)

    def side(t, v):
        p, n = at(t)
        o = .013 * math.sin(math.pi * v) + .0035 * nz(t * 40, v * 3, 4) * math.sin(math.pi * v)
        q = p + n * o
        return Vector((q.x, q.y, Z0 + (Z1 + lift(p) - Z0) * v))
    m = 6
    for k in range(m):
        h.sheet(lambda u, v, k=k: side((k + u) / m + .06, v), 40, 8, Lp / m, .125)
    h.use(kind=PIPING)
    for z in (0, 1):
        for k in range(4):
            h.tube([at((k + i / 40) / 4)[0] + at((k + i / 40) / 4)[1] * .0015 + Vector((0, 0, (Z1 + lift(at((k + i / 40) / 4)[0]) if z else Z0))) for i in range(41)], .0052, seg=8, caps=False, maxlen=1.6)
    for p, q in tuft:                                                                    # leather tuft buttons
        z = min(top((p / a + 1) / 2, (q / b + 1) / 2).z, 9)
        h.lathe([(.0085, 0), (.0080, .0015), (.0050, .0026), (0, .0028)], T(p, q, z - .0005), 12)
    # ---- folded wool blanket towards the foot
    h.use(kind=WOOL)
    XW, YW, th, st, lay = .205, .275, .0275, .0325, 4                                    # centre line: the rounded folds face the long sides (REF11)
    pts, z = [], th / 2
    for i in range(lay):
        d = 1 if i % 2 == 0 else -1
        ins = (0, .012, .004, .016)[i]
        for j in range(17):
            pts.append((d * (YW - ins) * (j / 8 - 1), z))
        if i < lay - 1:
            for j in range(1, 8):
                w = math.pi * j / 8
                pts.append((d * (YW - ins + st * .62 * math.sin(w)), z + st * (1 - math.cos(w)) / 2))
        z += st
    cu = [0]
    for p, q in zip(pts, pts[1:]):
        cu.append(cu[-1] + math.dist(p, q))
    N = len(pts) - 1

    def blk(u, v):
        s = u * cu[-1]
        k = min(N - 1, max(i for i in range(N) if cu[i] <= s + 1e-9))
        f = (s - cu[k]) / max(1e-9, cu[k + 1] - cu[k])
        lerp = lambda i: pts[k][i] + (pts[k + 1][i] - pts[k][i]) * f
        dy, dz = pts[min(N, k + 2)][0] - pts[max(0, k - 1)][0], pts[min(N, k + 2)][1] - pts[max(0, k - 1)][1]
        l = math.hypot(dy, dz) or 1
        y, zz = lerp(0) + dz / l * th / 2, lerp(1) - dy / l * th / 2
        ex, ey, hz = abs(2 * v - 1), abs(y) / YW, zz / (lay * st)
        x = (v - .5) * 2 * XW * (1 - .05 * hz) + .009 * nz(y * 5, hz * 5, 1) + .006 * nz(hz * 6, 3, v * 2)
        base = Z1 + .012 + sag(x + .63, y) * .8
        lump = .010 * nz(x * 6, y * 6, 2 + hz) + .004 * nz(x * 14, y * 12, hz * 4)
        zz += lump * (.3 + hz) - hz * (.026 * smooth((ex - .55) / .45) + .022 * smooth((ey - .55) / .45))
        y += .007 * nz(x * 6, hz * 4, 7) + .012 * hz * math.sin(x * 9)
        return R(4, 'Z') @ Vector((x, y, base + zz)) + Vector((.63, .01, 0))
    h.sheet(blk, 110, 34, cu[-1], 2 * XW, thick=th)


def cloth_base(c, k, col, tag, weave=.0009):
    n1, n2, n3 = c.noise(5, tag + "1", 4), c.noise(40, tag + "2", 4), c.noise(420, tag + "3", 2)
    c.lay(k, np.asarray(col) * (.72 + .36 * n1 + .16 * n3)[:, None], .88 + .06 * n3, 0)
    w = np.sin(c.x / weave * np.pi) * np.sin((c.y + c.z) / weave * np.pi)
    c.h += k * (w * .025 + (n3 - .5) * .05)
    f = c.noise(17, tag + "4", 4, ridged=True) * .7 + c.noise(48, tag + "5", 3, ridged=True) * .3
    c.h += k * ht.ss(f, .6, .95) * .45
    c.tint(k * ht.ss(1 - c.ao, .15, .8) * .6, (.55, .47, .38))
    return n1, n2, n3


def stains(c, k, tag, amt=1.0):
    """Tide-marked water and body stains."""
    s = c.noise(3.4, tag + "s", 5) * .8 + c.noise(26, tag + "t", 4) * .2
    m = ht.ss(s, .50, .54)
    ring = m * (1 - ht.ss(s, .54, .575))
    c.tint(k * m * .35 * amt, (.70, .55, .36))
    c.tint(k * ring * .60 * amt, (.50, .33, .18))
    s2 = c.noise(7.0, tag + "u", 5)
    c.tint(k * ht.ss(s2, .52, .78) * .45 * amt, (.62, .50, .37))
    c.tint(k * ht.ss(c.noise(70, tag + "v", 4) * .7 + s * .3, .70, .78) * .45 * amt, (.42, .33, .23))


def bed_tex(cs):
    c = cs[BD]
    k = (c.kind == ENAMEL).astype("f4")
    ht.painted(c, k, "bd", "#c9bd9d", "#a59a7c", "#5c3b28", 1.35, 1.25, .30, .9, chip_f=30)
    lo = ht.ss(c.z, .45, .10)
    n1, n2 = c.noise(26, "b1", 5), c.noise(130, "b2", 4)
    j = ht.ss(1 - c.ao, .10, .55)
    m = ht.ss(n1 * .55 + n2 * .22 + j * .16 + lo * .05 + c.edge * .6, .655, .70) * k
    ht.rust(c, m, "br", dh=.13)
    ht.runs(c, k, np.clip(m + j * ht.ss(n2, .5, .62), 0, 1), "brn", .10, (.58, .36, .19), .85)
    c.tint(k * ht.ss(n1, .5, .72) * .35, (.62, .50, .36))
    w = (c.kind == WIRE).astype("f4")
    c.lay(w, ht.srgb("#6a635a"), .5, .8)
    ht.rust(c, w * ht.ss(n1 * .6 + n2 * .4 + (1 - c.ao) * .2, .40, .60), "bw")
    f = (c.kind == FOOT).astype("f4")
    c.lay(f, ht.srgb("#2a211a")[None] * (.6 + .8 * n1[:, None]), .5, .3)
    ht.rust(c, f * ht.ss(n1 * .6 + n2 * .4, .46, .62) * .8, "bf")
    ht.dust(c, np.ones(len(k)), .5, "bdd", "#6e6350")
    c.save("T_Hero_Bed")
    c = cs[MT]
    k = (c.kind == TICK).astype("f4")
    n1, n2, n3 = cloth_base(c, k, ht.srgb("#b9ab8f"), "mt")
    sx = c.x + .004 * (c.noise(3, "wv", 3) - .5) * 4 + np.where(np.abs(c.N[:, 0]) > .7, c.y, 0)
    ph = (sx / .118) % 1
    def band(a, b):
        return (ht.ss(ph, a, a + .012) * (1 - ht.ss(ph, b - .012, b)))
    yarn = .72 + .5 * n3
    c.lay(k * band(.06, .34) * .80 * yarn, ht.srgb("#50545a"), .9)
    c.lay(k * (band(.42, .455) + band(.50, .535)) * .75 * yarn, ht.srgb("#5b4a41"), .9)
    c.lay(k * band(.62, .80) * .55 * yarn, ht.srgb("#7f7a74"), .9)
    c.lay(k * (band(.86, .885) + band(.94, .965)) * .7 * yarn, ht.srgb("#50545a"), .9)
    c.tint(k * ht.ss(n1 * .5 + n2 * .5, .42, .62) * .35, (1.25, 1.15, 1.0))              # bleached, threadbare
    p = (c.kind == PIPING).astype("f4")
    c.lay(p, ht.srgb("#6f6351")[None] * (.6 + .7 * n2[:, None]), .85, 0)
    stains(c, np.clip(k + p, 0, 1), "ms")
    c.tint((k + p) * ht.ss(1 - c.aol, .2, .8) * .6, (.45, .38, .30))
    w = (c.kind == WOOL).astype("f4")
    fz = c.noise(1100, "wf", 2, stretch=(1, .25, 1)) * .5 + c.noise(1100, "wg", 2, stretch=(.25, 1, 1)) * .5
    c.lay(w, ht.srgb("#62615c")[None] * (.45 + .55 * fz + .35 * n2)[:, None], .95, 0)
    c.h += w * ((fz - .5) * .30 + (n2 - .5) * .30)
    edge = w * (np.abs(np.abs(c.x - .63 + (c.y - .01) * .07) - .186) < .010)
    st = (np.sin(c.y / .009 * 2 * np.pi) > .1)
    c.lay(edge * st * .7, ht.srgb("#9a968c"), .9, 0, .12)
    c.tint(w * ht.ss(n1, .5, .7) * .5, (.70, .62, .52))
    ht.dust(c, np.ones(len(k)), .35, "mdd", "#877b66")
    c.save("T_Hero_Mattress")


# ------------------------------------------------------------------ bedside cabinet
def cabinet(h):
    """Sheet-steel hospital locker 42 x 38 x 84: folded shell on four legs, inset drawer, dented door, worn cream top."""
    W, D, H = .405, .375, .84
    h.use(kind=GREEN, slot=CB)
    z0, z1 = .125, .800
    zc, hh = (z0 + z1) / 2, z1 - z0
    def dent(p):
        q = p.copy()
        s = smooth(min(abs(p.z - z0), abs(z1 - p.z)) / .06)
        q.x += math.copysign(.0028, p.x) * nz(p.y * 6, p.z * 6, p.x) * s * smooth((D / 2 - abs(p.y)) / .05)
        q.y += (.003 * nz(p.x * 5, p.z * 5, 3)) * s * smooth((W / 2 - abs(p.x)) / .05) * (1 if p.y > 0 else 0)
        return q
    k0 = len(h.v)
    fw = .022
    dz0, dz1, rz0, rz1 = .140, .605, .630, .775                                          # door and drawer openings
    # shell: sides, back, bottom as one thin box; front frame with two real openings
    h.box((.0140, D - .012, hh), (-W / 2 + .007, .006, zc), bevel=.0035, seg=3, cuts=.06)
    h.box((.0140, D - .012, hh), (W / 2 - .007, .006, zc), bevel=.0035, seg=3, cuts=.06)
    h.box((W - .02, .008, hh - .01), (0, D / 2 - .005, zc), bevel=.001, cuts=.08)
    h.box((W - .02, D - .02, .008), (0, 0, z0 + .006), bevel=.001)
    k1 = len(h.v)
    for i in range(k0, k1):
        h.v[i] = tuple(dent(Vector(h.v[i])))
    F = FRONT @ T(0, 0, D / 2 - .014)
    out = [(-W / 2 + .004, z0), (W / 2 - .004, z0), (W / 2 - .004, z1), (-W / 2 + .004, z1)]
    ow = W / 2 - .020
    hole = lambda a, b: [(x, z + (a + b) / 2) for x, z in rrect(2 * ow, b - a, .010, 4)][::-1]
    h.poly(out, .013, F, bevel=.0014, holes=[hole(dz0, dz1), hole(rz0, rz1)])
    h.use(kind=INNER)
    h.box((W - .03, .003, hh - .02), (0, -D / 2 + .040, zc), bevel=.0004)                # dark back of the reveals
    h.use(kind=GREEN)
    for s in (-1, 1):                                                                    # pressed legs
        for t in (-1, 1):
            h.box((.030, .030, .150), (s * (W / 2 - .017), t * (D / 2 - .017), .087), bevel=.004, seg=3, taper=(1.25, 1.25))
            h.use(kind=FOOT)
            h.lathe([(0, 0), (.0165, 0), (.0185, .003), (.0185, .012), (.0150, .015)], T(s * (W / 2 - .017), t * (D / 2 - .017), 0), 16)
            h.use(kind=GREEN)

    def panel(cx, cz, w, hgt, M, puff, sd):
        """Folded door / drawer front: pillowed face, radiused edge, returns."""
        ins = [(0, -.016), (0, -.0022), (.0007, -.0008), (.0022, 0), (.012, .0006)]
        o = rrect(w, hgt, .0095, 4)
        rings = []
        for i, z in ins:
            rings.append([(x - math.copysign(min(i, abs(x)), x), y - math.copysign(min(i, abs(y)), y), z) for x, y in o])
        m = len(o)
        dl = [0]
        for a, b in zip(ins, ins[1:]):
            dl.append(dl[-1] + math.dist(a, b))
        per = [0]
        for a, b in zip(o, o[1:] + o[:1]):
            per.append(per[-1] + math.dist(a, b))
        verts = [M @ Vector((x + cx, y + cz, z)) for r in rings for x, y, z in r]
        Fs, U, C = [], [], []
        ch = [h.chart() for _ in range(4)]
        for r in range(len(ins) - 1):
            for i in range(m):
                j = (i + 1) % m
                Fs.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
                U.append([(per[i], dl[r]), (per[i + 1], dl[r]), (per[i + 1], dl[r + 1]), (per[i], dl[r + 1])])
                C.append(ch[min(3, int(i * 4 / m))])
        h.add(verts, Fs, U, C)
        a, b = w - .024, hgt - .024
        def face(u, v):
            x, y = (u - .5) * a, (v - .5) * b
            e = min(u, 1 - u, 1) * a, min(v, 1 - v) * b
            f = smooth(min(e) / .05)
            z = .0006 + puff * f + f * (.0030 * nz(x * 7 + sd, y * 7, 1) - .0085 * math.exp(-((x - .06) / .05) ** 2 - ((y + .11) / .07) ** 2) * (1 if hgt > .3 else 0))
            return M @ Vector((x + cx, y + cz, z))
        h.sheet(face, 22, 28 if hgt > .3 else 12, a, b)
    Md = FRONT @ T(0, 0, D / 2 + .0015) @ T(-ow + .003, 0, 0) @ R(-2.2, 'Y') @ T(ow - .003, 0, 0)                # door stands a finger open
    panel(0, (dz0 + dz1) / 2, 2 * ow - .006, dz1 - dz0 - .006, Md, .0012, 3)
    Mr = FRONT @ T(0, 0, D / 2 + .009)
    panel(0, (rz0 + rz1) / 2, 2 * ow - .006, rz1 - rz0 - .006, Mr, .0008, 9)
    for z in (.205, .540):                                                               # hinge knuckles
        for i in range(3):
            h.lathe([(0, 0), (.0046, 0), (.0050, .0006), (.0050, .0170), (.0046, .0176), (0, .0176)], T(-ow + .001, -D / 2 - .0045, z + i * .0180), 14)
    h.use(kind=CHROME)
    p = Mr @ Vector((0, (rz0 + rz1) / 2 + .004, 0))
    h.tube([(p.x - .046, p.y + .001, p.z + .004), (p.x - .044, p.y - .017, p.z + .002), (p.x, p.y - .024, p.z - .004), (p.x + .044, p.y - .017, p.z + .002), (p.x + .046, p.y + .001, p.z + .004)], .0052, rad=.014, seg=14)
    for s in (-1, 1):
        h.lathe([(.0110, 0), (.0110, .0010), (.0080, .0030), (.0052, .0040)], align((p.x + s * .046, p.y + .0005, p.z + .004), (0, -1, 0)), 18)
    q = Md @ Vector((ow - .040, .400, .0014))
    h.poly(rrect(.022, .092, .009, 5), .0020, FRONT @ T(q.x, q.z, -q.y - .001), bevel=.0008)
    h.tube([(q.x, q.y, q.z + .034), (q.x, q.y - .020, q.z + .028), (q.x, q.y - .023, q.z), (q.x, q.y - .020, q.z - .028), (q.x, q.y, q.z - .034)], .0048, rad=.012, seg=14)
    # top: folded tray edge with a raised lip, sagging a little
    h.use(kind=CREAM)
    o = rrect(W + .035, D + .025, .014, 5)
    prof = [(0, z1 - .002), (.0, z1 + .0015), (0, H - .008), (-.0004, H - .003), (-.0020, H - .0006), (-.0045, H), (-.0100, H - .0004), (-.0140, H - .0022)]
    m = len(o)
    per, dl = [0], [0]
    for a, b in zip(o, o[1:] + o[:1]):
        per.append(per[-1] + math.dist(a, b))
    for a, b in zip(prof, prof[1:]):
        dl.append(dl[-1] + math.dist(a, b))
    verts = [Vector((x + math.copysign(i, x), y + math.copysign(i, y), z)) for i, z in prof for x, y in o]
    ch = [h.chart() for _ in range(4)]
    Fs, U, C = [], [], []
    for r in range(len(prof) - 1):
        for i in range(m):
            j = (i + 1) % m
            Fs.append((r * m + i, r * m + j, (r + 1) * m + j, (r + 1) * m + i))
            U.append([(per[i], dl[r]), (per[i + 1], dl[r]), (per[i + 1], dl[r + 1]), (per[i], dl[r + 1])])
            C.append(ch[min(3, int(i * 4 / m))])
    h.add(verts, Fs, U, C)
    a, b = W + .035 - .0276, D + .025 - .0276
    h.sheet(lambda u, v: Vector(((u - .5) * a, (v - .5) * b, H - .0022 - .0016 * math.sin(math.pi * u) * math.sin(math.pi * v) + .0006 * nz(u * 5, v * 5, 1))), 16, 14, a, b)
    h.use(scale=.3)
    h.poly(rrect(W + .034, D + .024, .013, 5), .002, T(0, 0, z1 - .003), bevel=.0004)


def cabinet_tex(cs):
    c = cs[CB]
    g, t = (c.kind == GREEN).astype("f4"), (c.kind == CREAM).astype("f4")
    ht.painted(c, g, "cg", "#54675a", "#7d8a76", "#6b3f2b", 1.15, 1.2, .36, 1.1, chip_f=28, orange=1.4)
    ht.painted(c, t, "ct", "#b8ab8a", "#7b8a78", "#6b3f2b", 1.3, 1.3, .34, .3, chip_f=22)
    n1, n2 = c.noise(22, "c1", 5), c.noise(130, "c2", 4)
    lo = ht.ss(c.z, .30, .04)
    m = ht.ss(n1 * .55 + n2 * .22 + lo * .12 + (1 - c.ao) * .14 + c.edge * .6, .70, .745) * (g + t)
    ht.rust(c, m, "cr", dh=.13)
    ht.runs(c, g, np.clip(m + ht.ss(1 - c.ao, .3, .6) * ht.ss(n2, .5, .6), 0, 1), "crn", .10, (.50, .33, .21), .8)
    # ring marks and scratches on the top
    for i, (x, y, r) in enumerate(((.07, -.06, .036), (.10, -.03, .037), (-.12, .05, .030), (-.02, -.10, .041))):
        d = np.abs(np.hypot(c.x - x, c.y - y) - r)
        c.tint(t * (c.up > .7) * (1 - ht.ss(d, .0008, .0026)) * ht.ss(n1, .35, .6) * .7, (.42, .30, .19))
    s = c.scratches(900, "cs", .02, .16, .0004)
    c.lay((g + t) * s * .6, ht.srgb("#a8a08a"), .5, 0, -.02)
    hand = np.exp(-((c.x - .13) / .05) ** 2 - ((c.z - .42) / .09) ** 2) + np.exp(-(c.x / .09) ** 2 - ((c.z - .70) / .04) ** 2)
    c.tint(g * (c.N[:, 1] < -.6) * np.clip(hand, 0, 1) * (.4 + .7 * n2), (.55, .47, .36))
    ht.chrome(c, (c.kind == CHROME).astype("f4"), "cc", 1.2, .5)
    c.lay((c.kind == INNER).astype("f4"), ht.srgb("#14120e"), .9)
    c.lay((c.kind == FOOT).astype("f4"), ht.srgb("#1d1a17"), .7)
    ht.dust(c, np.ones(len(g)), .6, "cd", "#6e6350")
    c.save("T_Hero_Cabinet")


# ------------------------------------------------------------------ brass lamp
def lamp(h):
    """Swan-neck desk lamp: stepped spun base, two-part arm with ball joint, dished shade with rolled lip, glowing bulb."""
    h.use(kind=BRASS, slot=LP)
    h.lathe([(0, 0), (.0640, 0), (.0660, .0016), (.0660, .0060), (.0640, .0082), (.0590, .0092), (.0585, .0120), (.0560, .0142), (.0480, .0165), (.0340, .0210), (.0230, .0290),
             (.0175, .0380), (.0165, .0430), (.0190, .0450), (.0190, .0490), (.0150, .0520), (.0115, .0600), (.0115, .0660)], seg=48)
    J = Vector((0, .040, .108))
    h.tube([(0, 0, .060), (0, .004, .080), J], .0062, rad=.03, seg=16)
    h.lathe([(0, -.0115), (.0060, -.0105), (.0105, -.0060), (.0118, 0), (.0105, .0060), (.0060, .0105), (0, .0115)], T(*J), 24)
    h.lathe([(.0045, 0), (.0088, .0005), (.0092, .0030), (.0088, .0060), (.0045, .0066)], align(J + Vector((.0085, 0, 0)), (1, 0, 0)), 20)
    S = Vector((0, .012, .262))
    neck = [J, J + Vector((0, .022, .060)), Vector((0, .066, .215)), Vector((0, .050, .258)), S]
    h.tube(neck, .0052, rad=.045, seg=16, step=7)
    h.lathe([(.0058, 0), (.0085, .001), (.0085, .007), (.0058, .008)], align(J + Vector((0, .010, .026)), (0, .35, 1)), 18)
    tilt = T(0, -.030, .205) @ R(9, 'X')
    h.lathe([(.0060, .0830), (.0110, .0815), (.0135, .0765), (.0135, .0640), (.0165, .0610)][::-1], tilt, 28)                   # cap that takes the neck
    h.tube([S, S + Vector((0, -.018, .006)), tilt @ Vector((0, .004, .080))], .0052, rad=.02, seg=16)
    shade = [(.0880, .0000), (.0895, .0012), (.0890, .0030), (.0870, .0032), (.0860, .0100), (.0800, .0290), (.0680, .0450), (.0480, .0570), (.0280, .0620), (.0160, .0635)]
    h.lathe(shade, tilt, 56)
    h.use(kind=INNER)
    h.lathe([(.0160, .0615), (.0280, .0600), (.0470, .0552), (.0665, .0435), (.0785, .0280), (.0845, .0095), (.0862, .0008), (.0880, .0000)], tilt, 56)
    h.use(kind=BRASS)
    h.lathe([(.0120, .0385), (.0135, .0385), (.0150, .0400), (.0150, .0600)], tilt, 24)
    h.tile.add("MI_Prop_BulbWarm")
    h.use(kind=0, slot="MI_Prop_BulbWarm")
    h.lathe([(0, -.0060), (.0080, -.0045), (.0155, .0010), (.0190, .0090), (.0175, .0180), (.0130, .0280), (.0118, .0400)], tilt, 24)
    h.use(kind=RUB, slot=LP)
    h.tube([(0, .062, .005), (.004, .085, .0035), (.020, .110, .0032), (.030, .132, .0032)], .0030, rad=.03, seg=8)               # flex leaves at the back
    for i, p in enumerate(h.v):                                                          # 41 cm tall, 26 cm shade as in REF11
        h.v[i] = tuple(1.45 * a for a in p)


def lamp_tex(cs):
    c = cs[LP]
    b = (c.kind == BRASS).astype("f4")
    n1, n2, n3 = c.noise(24, "l1", 5), c.noise(150, "l2", 4), c.noise(1400, "l3", 2, stretch=(1, 1, .2))
    c.lay(b, ht.srgb("#b58a4c")[None] * (.66 + .42 * n1 + .10 * n3)[:, None], .24 + .16 * n1 + .06 * n3, 1)
    tar = ht.ss(n1 * .6 + n2 * .25 + (1 - c.ao) * .55 - c.edge * 1.5, .46, .72)
    c.lay(b * tar * .85, ht.srgb("#4f3719")[None] * (.6 + .7 * n2[:, None]), .46, .85)
    c.lay(b * ht.ss(n2 * .6 + (1 - c.ao) * .6, .72, .85) * .7, ht.srgb("#4e6350"), .85, 0, .04)                              # verdigris in the seams
    _, cr, f1 = c.cells(.0035, "lp", sel=b > 0)
    c.lay(b * (1 - ht.ss(f1, .0002, .0004)) * (cr > .5), ht.srgb("#21170c"), .7, .5, -.03)
    c.lay(b * c.scratches(400, "ls", .004, .04, .00018) * .5, ht.srgb("#d9b26e"), .3)
    i = (c.kind == INNER).astype("f4")
    c.lay(i, ht.srgb("#c9bd9f")[None] * (.75 + .3 * n1[:, None]), .42, 0)
    c.tint(i * ht.ss(c.noise(40, "li", 3), .55, .7) * .6, (.55, .42, .28))
    c.lay((c.kind == RUB).astype("f4"), ht.srgb("#2a1c14"), .7, 0)
    ht.dust(c, np.ones(len(b)), .55, "ld", "#6e6350")
    c.save("T_Hero_BrassLamp")


# ------------------------------------------------------------------ trolleys
def castor(h, x, y, z, yaw, r=.038):
    """Swivel castor under (x, y, z): stem collar, pressed fork, rubber wheel standing on the floor."""
    h.use(kind=TUBE)
    h.lathe([(.0125, 0), (.0125, -.010), (.0165, -.012), (.0165, -.018), (.0140, -.021), (0, -.0215)][::-1], T(x, y, z), 18)
    M = T(x, y, 0) @ R(yaw, 'Z')
    e = .020
    for s in (-1, 1):
        P = [(-.013, z - .024), (-.015, z - .032), (e - .011, r + .002), (e - .008, r - .008), (e, r - .0115), (e + .008, r - .008), (e + .011, r + .002), (.017, z - .032), (.013, z - .024)]
        h.poly(P[::1], .0022, M @ Matrix(((1, 0, 0, 0), (0, 0, -1, s * .0145 + .0011), (0, 1, 0, 0), (0, 0, 0, 1))), bevel=.0006)
    h.box((.032, .032, .0030), tuple(M @ Vector((.001, 0, z - .0235))), (0, 0, yaw), bevel=.0010)
    W = M @ T(e, 0, r) @ R(90, 'X')
    h.lathe([(0, -.0165), (.0060, -.0165), (.0066, -.0155), (.0066, .0155), (.0060, .0165), (0, .0165)], W, 6)
    h.lathe([(.0066, -.0105), (.0180, -.0100), (.0205, -.0075), (.0205, .0075), (.0180, .0100), (.0066, .0105)], W, 22)
    h.use(kind=RUB)
    h.lathe([(.0200, -.0085), (.0290, -.0090), (.0350, -.0075), (r - .0006, -.0040), (r, 0), (r - .0006, .0040), (.0350, .0075), (.0290, .0090), (.0200, .0085)], W, 28)


def tray(h, w, d, z, lip, M=I4):
    """Pressed shelf: flat bottom with a cove and an outward rolled edge (z = floor of the tray)."""
    r = .022
    per = [Vector((x, y, z)) for x, y in rrect(w, d, r, 5)]
    c, n = 0, len(per)
    prof = [(-.0130, -.0012), (-.0045, -.0002), (-.0005, .0045), (0, .0100), (.0002, lip - .004), (.0022, lip - .0004), (.0050, lip), (.0070, lip - .0022), (.0066, lip - .0050),
            (.0048, lip - .0056), (.0034, lip - .0045), (.0014, lip - .0052), (.0012, .0090), (.0004, .0030), (-.0036, -.0016), (-.0130, -.0024)]
    m = len(prof)
    verts, F, U, C = [], [], [], []
    for a, b in prof:
        for p in per:
            sx, sy = math.copysign(1, p.x), math.copysign(1, p.y)
            cx, cy = sx * (w / 2 - r), sy * (d / 2 - r)
            v = Vector((p.x - cx, p.y - cy, 0))
            v = v.normalized() if v.length > 1e-6 else Vector((sx, 0, 0))
            verts.append(M @ (p + v * a + Vector((0, 0, b))))
    pl, dl = [0], [0]
    for a, b in zip(per, per[1:] + per[:1]):
        pl.append(pl[-1] + (b - a).length)
    for a, b in zip(prof, prof[1:]):
        dl.append(dl[-1] + math.dist(a, b))
    ch = [h.chart() for _ in range(4)]
    for k in range(m - 1):
        for i in range(n):
            j = (i + 1) % n
            F.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j)[::-1])
            U.append([(pl[i], dl[k]), (pl[i], dl[k + 1]), (pl[i + 1], dl[k + 1]), (pl[i + 1], dl[k])][::-1])
            C.append(ch[min(3, int(i * 4 / n))])
    # inside of the tray must face up: check one floor strip face
    a, b, c_ = (verts[F[0][q]] for q in range(3))
    if (b - a).cross(c_ - a).z < 0:
        F, U = [f[::-1] for f in F], [[(-p, q) for p, q in u[::-1]] for u in U]
    h.add(verts, F, U, C)
    a, b = w - .026, d - .026
    q = rrect(a, b, r - .013, 5)
    h.sheet(lambda u, v: M @ Vector(((u - .5) * a, (v - .5) * b, z - .0012 - .0030 * math.sin(math.pi * u) * math.sin(math.pi * v) + .0007 * nz(u * 6, v * 5, z * 9))), 18, 12, a, b)
    h.use(scale=.35)
    h.sheet(lambda u, v: M @ Vector(((.5 - u) * a, (v - .5) * b, z - .0024 - .0030 * math.sin(math.pi * u) * math.sin(math.pi * v))), 12, 8, a, b)
    h.use(scale=1.0)


def trolley(h):
    r = .0095
    # ---- A: three open shelves with gallery rails and a bent handle
    p0 = h.part
    w, d = .62, .42
    h.use(kind=TUBE, slot=TR)
    X, Y, Zt = w / 2 + .012, d / 2 + .012, .868
    for s in (-1, 1):
        h.tube([(s * X, -Y, .092), (s * X, -Y, Zt - r), (s * X, Y, Zt - r), (s * X, Y, .092)], r, rad=.045, seg=16)
    for y in (-Y, Y):
        h.tube([(-X, y, Zt - .030), (0, y + .002, Zt - .032), (X, y, Zt - .030)], .0060, seg=12)
    for z in (.780, .490, .200):
        tray(h, w, d, z, .026)
        for sx in (-1, 1):
            for sy in (-1, 1):
                h.use(kind=PIN)
                h.screw((sx * (w / 2 + .0015), sy * (d / 2 - .034), z + .013), (-sx, 0, 0), .0042, .0022, "slot", 12)
                h.use(kind=TUBE)
                h.box((.0060, .040, .016), (sx * (w / 2 + .006), sy * (d / 2 - .022), z + .013), bevel=.0014)
    for y in (-Y, Y):
        h.tube([(-X, y, .150), (X, y, .150)], .0060, seg=12)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        castor(h, sx * X, sy * Y, .094, (25, 160, 205, 75)[i])
    # left-overs: kidney dish, instrument tray, bandage rolls, brown bottles
    h.use(kind=TRAY)
    K = T(-.14, -.05, .7795) @ R(24, 'Z')
    def dish(u, v, o=0.0):
        a = 2 * math.pi * u
        rr = v
        x, y = .115 * math.cos(a) * rr, .055 * math.sin(a) * rr
        y += -.042 * (x / .115) ** 2 + .015
        e = smooth((rr - .62) / .30)
        return K @ Vector((x, y, .0012 + .034 * e + (.0015 if rr > .97 else 0) + o))
    h.sheet(lambda u, v: dish(u, max(v, .002)), 40, 14, .42, .13, thick=.0012)
    M2 = T(.13, .04, .7805) @ R(-9, 'Z') @ T(0, 0, 0)
    tray(h, .24, .16, .0036, .016, M2)
    h.use(kind=CLOTH, slot=TR)
    for x, y, q, rr in ((-.10, .11, 0, .024), (-.045, .115, 50, .021)):
        h.lathe([(0, 0), (rr * .9, .0005), (rr, .003), (rr, .052), (rr * .9, .0545), (rr * .55, .0530), (rr * .2, .0545), (0, .0540)], T(x, y, .7795) @ R(q, 'Z'), 26)
    h.use(kind=GLASS)
    for x, y, z, s in ((-.21, .06, .4895, 1.0), (-.14, .10, .4895, .86), (.18, -.08, .1995, 1.15)):
        h.lathe([(0, .001), (.026, 0), (.0290, .002), (.0295, .006), (.0295, .078), (.0270, .090), (.0165, .100), (.0125, .106), (.0125, .116), (.0145, .117), (.0145, .122), (.0120, .1235)], T(x, y, z) @ Matrix.Scale(s, 4), 26)
        h.use(kind=RUB)
        h.lathe([(.0120, .1200), (.0118, .1300), (.0100, .1330), (0, .1335)], T(x, y, z) @ Matrix.Scale(s, 4), 18)
        h.use(kind=GLASS)
    h.tag("A", p0)
    # ---- B: two shelves, sheet thrown over the top. Modelled 1.4 m away, moved back on export
    p0 = h.part
    n0 = len(h.v)
    w, d, X, Y, Zt = .58, .40, .302, .212, .845
    h.use(kind=TUBE, slot=TR)
    for s in (-1, 1):
        h.tube([(s * X, -Y, .092), (s * X, -Y, Zt - r), (s * X, Y, Zt - r), (s * X, Y, .092)], r, rad=.06, seg=16)
    for y in (-Y, Y):
        for z in (Zt - r - .002, .170):
            h.tube([(-X, y, z), (X, y, z)], .0068, seg=12)
    for z in (.215,):
        tray(h, w, d, z, .024)
        for sx in (-1, 1):
            for sy in (-1, 1):
                h.box((.0060, .040, .016), (sx * (w / 2 + .006), sy * (d / 2 - .022), z + .012), bevel=.0014)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        castor(h, sx * X, sy * Y, .094, (150, 20, 80, 230)[i])
    h.use(kind=CLOTH, slot=CL)
    # REF1: a linen sack hangs inside the frame from an inner rail; the posts and the top rail stay visible
    ix, iy, zi, rr = X - r - .011, Y - r - .011, .792, .0055
    pts = [(x, y) for x, y in rrect(2 * ix, 2 * iy, .030, 6)]
    ln = [0]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        ln.append(ln[-1] + math.dist(p, q))
    Lp = ln[-1]

    def at(t):
        t = (t % 1) * Lp
        k = max(i for i in range(len(pts)) if ln[i] <= t)
        p, q = Vector(pts[k]).to_3d(), Vector(pts[(k + 1) % len(pts)]).to_3d()
        e = (q - p).normalized()
        return p.lerp(q, (t - ln[k]) / max(1e-9, ln[k + 1] - ln[k])), Vector((e.y, -e.x, 0))

    def per(f, m):                                                                       # periodic fold noise along the rim
        a = 2 * math.pi * f
        return Vector((math.cos(a) * m, math.sin(a) * m, 0))

    def sack(t, v):
        p, n = at(t)
        q = per(t, 1.0)
        drop = .375 + .022 * nz(q.x * 2, q.y * 2, 4) + .010 * nz(q.x * 9, q.y * 9, 1)
        if v < .10:                                                                      # over the rail
            a = math.pi * (1 - v / .10)
            return p + n * (rr * 1.25 * math.cos(a)) + Vector((0, 0, zi + rr * 1.25 * math.sin(a)))
        w = (v - .10) / .90
        g = smooth(w / .55)
        f1 = nz(q.x * 3.2, q.y * 3.2, w * .7 + 3)
        am = .35 + .65 * smooth(.5 + 1.2 * nz(q.x * 1.7, q.y * 1.7, 8))
        f = .0085 * math.sin(t * Lp * 62 + 5 * f1 + w * .8) * am * (.25 + .75 * g) + .011 * f1 * g + .0035 * nz(q.x * 11, q.y * 11, w * 5) + .004 * nz(q.x * 5, q.y * 5, w * 9) * g
        belly = .006 * math.sin(math.pi * min(1, w * 1.1)) - .012 * w
        return p + n * (rr * 1.25 + min(.010, f + belly)) + Vector((0, 0, zi - drop * w))
    m = 4
    for k in range(m):
        h.sheet(lambda u, v, k=k: sack((k + 1 - u) / m + .07, 1 - v), 62, 34, Lp / m, .40, thick=.0014)

    def lid(u, v):
        x, y = (2 * u - 1) * (ix - .002), (2 * v - 1) * (iy - .002)
        e = min(ix - abs(x), iy - abs(y))
        s_ = smooth(e / .09)
        z = zi + .004 - .050 * s_ + s_ * (.022 * nz(x * 5, y * 6, 2) + .012 * abs(nz(x * 9 + 2 * nz(x * 3, y * 3), y * 7, 4)) + .005 * abs(nz(x * 21, y * 14, 6)))
        return Vector((x, y, z))
    h.sheet(lid, 64, 48, 2 * ix, 2 * iy)
    h.use(kind=TUBE, slot=TR)
    h.tube([Vector((x, y, zi)) for x, y in pts], rr, closed=True, seg=8, maxlen=.5)
    for sx in (-1, 1):                                                                   # welded lugs to the posts
        for sy in (-1, 1):
            h.tube([(sx * (ix - .004), sy * (iy - .004), zi), (sx * X, sy * Y, zi)], .0040, seg=8)
    for i in range(n0, len(h.v)):
        p = h.v[i]
        h.v[i] = (p[0], p[1] + 1.4, p[2])
    h.tag("B", p0)


def trolley_post(name, o):
    if name.endswith("B"):
        o.data.transform(T(0, -1.4, 0))


def trolley_tex(cs):
    c = cs[TR]
    K = lambda *k: np.isin(c.kind, k).astype("f4")
    n1, n2 = c.noise(20, "t1", 5), c.noise(120, "t2", 4)
    ht.chrome(c, K(TUBE), "tt", 1.35, .5)
    ht.painted(c, K(TRAY), "tr", "#c3bda9", "#8d8c80", "#4c3a2e", 1.1, 1.3, .24, .2, chip_f=34)
    t = K(TUBE)
    lo = ht.ss(c.z, .30, .04)
    ht.rust(c, t * ht.ss(n1 * .55 + n2 * .25 + (1 - c.ao) * .4 + lo * .08, .64, .74), "trr", dh=.05)
    flat = t * (np.abs(c.up) > .8)
    c.tint(flat * ht.ss(c.noise(8, "tst", 5), .48, .66) * .7, (.52, .42, .31))
    ht.rust(c, K(TRAY) * ht.ss(n1 * .6 + n2 * .2 + c.edge * .9, .73, .78), "tre")
    c.lay(K(PIN), ht.srgb("#6b655b"), .45, .9)
    ht.rubber(c, K(RUB), "tru", "#2b2723", "#57504a", .6)
    cl = K(CLOTH)
    cloth_base(c, cl, ht.srgb("#b9ae96"), "tc")
    lam = np.sin(np.hypot(c.x + .10, c.y - .11) / .0013 * np.pi)
    c.tint(cl * (np.abs(c.up) > .7) * (lam > .3) * .5, (.5, .43, .34))
    g = K(GLASS)
    c.lay(g, ht.srgb("#2b1408")[None] * (.7 + .6 * n1[:, None]), .10 + .10 * n2, 0)
    lab = g * (np.abs(c.up) < .3) * (c.N[:, 1] < .25) * (((c.z - .20) % .29 > .024) & ((c.z - .20) % .29 < .066))
    c.lay(lab * ht.ss(n1 * .5 + n2 * .5, .40, .44), ht.srgb("#a08e68")[None] * (.6 + .5 * n2[:, None]), .8, 0, .05)
    ht.dust(c, np.ones(len(t)), 1.0, "tdd", "#6e6350")
    c.save("T_Hero_Trolley")
    c = cs[CL]
    k = np.ones(len(c.x), "f4")
    cloth_base(c, k, ht.srgb("#8f8676"), "dc", .0011)
    stains(c, k, "ds", .5)
    lowr = ht.ss(c.z, .56, .42)
    c.tint(lowr * (.3 + .8 * c.noise(14, "dl", 4)) * .6, (.58, .48, .36))
    c.save("T_Hero_Cloth")


# ------------------------------------------------------------------ notice board
HEADS = [("NÖBET LİSTESİ", 1), ("DUYURU", 0), ("ZİYARET SAATLERİ", 2), ("YANGIN TALİMATI", 0), ("İLAÇ ÇİZELGESİ", 1), ("HASTA HAKLARI", 0), ("KAYIP EŞYA", 3)]
PAPERS = [(-.335, .060, .210, .297, 2.0), (-.105, .090, .210, .297, -1.6), (.120, .045, .210, .297, 1.0), (.345, .115, .180, .250, -3.2), (-.285, -.215, .200, .140, -4.0),
          (.335, -.155, .148, .210, 3.4), (.075, -.235, .150, .105, 6.0)]


def board(h):
    W, H = 1.05, .815
    h.use(kind=WOODF, slot=NB)
    from door import mitre
    c = [(-W / 2 + .045, -H / 2 + .045), (W / 2 - .045, -H / 2 + .045), (W / 2 - .045, H / 2 - .045), (-W / 2 + .045, H / 2 - .045)]
    mitre(h, c, [(.045, 0), (.045, .026), (.0425, .0295), (.0350, .0310), (.0290, .0295), (.0260, .0265), (.0120, .0250), (.0080, .0225), (.0035, .0215), (0, .0190), (0, .0090)], FRONT)
    h.use(kind=CORK)
    a, b = W - .085, H - .085
    h.sheet(lambda u, v: Vector(((u - .5) * a, -.0100 - .0016 * nz(u * 4, v * 4, 1), (v - .5) * b)), 30, 24, a, b)
    h.use(kind=WOODF, scale=.3)
    h.box((W - .02, .004, H - .02), (0, -.0022, 0), bevel=.0005)
    for i, (x, z, w, hh, rot) in enumerate(PAPERS):
        rg = random.Random(i * 7 + 3)
        cu = [rg.uniform(.004, .018) for _ in range(4)]                                  # bl br tl tr
        if i == 1:
            cu[1] = .034
        if i == 3:
            cu[0] = .030
        torn = i in (2, 4)
        ph = rg.uniform(0, 9)
        lift0 = .0012 * (i + 1) * .6 + .0010

        def pf(u, v):
            if torn:                                                                     # ragged tear: the lowest row follows it
                e = .09 + .09 * nz(u * 4, i, 3) + .030 * nz(u * 17, i, 5) + .016 * nz(u * 47, i, 6) + (.17 * smooth((u - .55) / .4) if i == 2 else 0)
                v = e + (1 - e) * v
            p = Vector(((u - .5) * w, (v - .5) * hh, 0))
            zz = lift0 + .0030 * (nz(u * 2.2, v * 2.5, ph) + .5) + .0012 * nz(u * 8, v * 8, ph)
            for q, (cx, cy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
                d = 1 - (abs(u - cx) * w + abs(v - cy) * hh) / (.085 if q < 2 else .045)
                if d > 0:
                    zz += cu[q] * d * d * (1 if q < 2 else .35)
                    p.x += (1 if cx == 0 else -1) * cu[q] * d * d * .45
                    p.y += (1 if cy == 0 else -1) * cu[q] * d * d * .45
            zz += .010 * smooth((.25 - v) / .25) * (.5 + .5 * nz(ph, u * 1.3))              # bottom bellies out
            zz *= 1 - math.exp(-((u - .5) * w) ** 2 / .0006 - ((v - .955) * hh) ** 2 / .0006)
            q = R(rot, 'Z') @ p
            return Vector((x + q.x, -.0118 - max(.0004, zz), z + q.y))
        h.use(kind=PAPER + i, scale=1.0)
        h.sheet(pf, 60 if torn else 24, 32, w, hh, thick=.00025)
        h.use(kind=PIN)
        q = R(rot, 'Z') @ Vector((0, .455 * hh, 0))
        h.lathe([(.0045, 0), (.0052, .0010), (.0046, .0042), (.0030, .0056), (0, .0060)], align((x + q.x, -.0120, z + q.y), (.1, -1, .15)), 14)
    for x, z in ((.44, .29), (-.44, -.32), (.20, -.10), (-.05, -.31)):                    # left-over pins
        h.lathe([(.0045, -.001), (.0052, .0010), (.0046, .0042), (.0030, .0056), (0, .0060)], align((x, -.0105, z), (0, -1, 0)), 14)


def paper_img(i):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    x, z, w, hh, _ = PAPERS[i]
    s = 2600
    W, H = int(w * s), int(hh * s)
    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)
    B = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf") if os.path.exists(p)), None)
    fn = lambda q: ImageFont.truetype(B, q) if B else ImageFont.load_default(q)
    k = W / 546
    hd, kind = HEADS[i]
    if W > H:
        k = H / 420
    d.text((W / 2, 40 * k), "KUZEYTEPE NÖROLOJİK ARAŞTIRMA HASTANESİ", font=fn(max(9, int(15 * k))), fill=70, anchor="mm")
    d.line([(40 * k, 62 * k), (W - 40 * k, 62 * k)], fill=70, width=3)
    d.text((W / 2, 98 * k), hd, font=fn(int(34 * k)), fill=35, anchor="mm")
    rg = random.Random(i)
    y0, y1 = 140 * k, H - 50 * k
    if kind == 1:
        n = 13
        for q in range(n + 1):
            y = y0 + (y1 - y0) * q / n
            d.line([(40 * k, y), (W - 40 * k, y)], fill=95, width=2)
        for q in (0, .2, .6, .8, 1):
            xx = 40 * k + (W - 80 * k) * q
            d.line([(xx, y0), (xx, y1)], fill=95, width=2)
        for q in range(n):                                                                # scribbled entries
            for a, b in ((.03, .17), (.23, .55), (.63, .77), (.83, .95)):
                if rg.random() < .8:
                    xx, e = 40 * k + (W - 80 * k) * a, 40 * k + (W - 80 * k) * (a + (b - a) * rg.uniform(.5, 1))
                    y = y0 + (y1 - y0) * (q + .62) / n
                    pts = []
                    while xx < e:
                        pts.append((xx, y + rg.uniform(-7, 5) * k))
                        xx += rg.uniform(3, 7) * k
                    d.line(pts, fill=60, width=max(2, int(2 * k)))
    elif kind == 2:
        for q, t in enumerate(("Hafta içi  14.00 - 16.00", "Cumartesi  13.00 - 17.00", "Pazar  13.00 - 17.00", "", "Yoğun bakım katına", "ziyaretçi alınmaz.", "", "1998 / Başhekimlik")):
            d.text((W / 2, y0 + (30 + q * 52) * k), t, font=fn(int(25 * k)), fill=55, anchor="mm")
    else:
        y = y0 + 6 * k
        while y < y1:
            xx, e = 44 * k, W - 44 * k - (rg.random() ** 3) * 200 * k
            while xx < e:
                l = rg.uniform(14, 70) * k
                d.line([(xx, y), (min(e, xx + l), y)], fill=95, width=max(3, int(6 * k)))
                xx += l + 9 * k
            y += (24 if rg.random() > .12 else 46) * k
    im = im.filter(ImageFilter.GaussianBlur(1.0))
    return np.asarray(im, "f4") / 255


def board_tex(cs):
    c = cs[NB]
    n1, n2, n3 = c.noise(9, "n1", 5), c.noise(70, "n2", 4), c.noise(420, "n3", 3)
    w = (c.kind == WOODF).astype("f4")
    vert = np.abs(c.x) > .48
    g = np.where(vert, c.noise(240, "ng", 4, stretch=(1, 1, .04)), c.noise(240, "ng", 4, stretch=(.04, 1, 1)))
    c.lay(w, ht.srgb("#3d2616")[None] * (.45 + .75 * g + .3 * n1)[:, None], .42 + .2 * g, 0)
    c.h += w * (g - .5) * .16
    c.lay(w * ht.ss(c.edge * 2 + n2 * .5 + g * .2, .55, .8) * .7, ht.srgb("#7b5d40")[None] * (.6 + .6 * g[:, None]), .75, 0, -.05)
    k = (c.kind == CORK).astype("f4")
    e, cv, _ = c.cells(.0036, "ck", .8, sel=k > 0)
    c.lay(k, ht.srgb("#665340")[None] * (.62 + .30 * cv + .35 * n1)[:, None], .92, 0)
    c.lay(k * (cv > .86) * .45, ht.srgb("#3a2817"), .95)
    c.h += k * (np.minimum(e, .0008) / .0008 * .16 + (n3 - .5) * .15)
    for i in range(14):                                                                   # pale rectangles and pin holes where notices were
        pass
    pale = np.zeros(len(k), "f4")
    for x, z, a, b in ((-.12, -.20, .21, .28), (.33, .16, .24, .20), (-.36, .12, .16, .40)):
        pale = np.maximum(pale, (np.abs(c.x - x) < a / 2) & (np.abs(c.z - z) < b / 2))
    c.tint(k * pale * .5, (1.35, 1.3, 1.22))
    stains(c, k, "nk", .9)
    for i, (x, z, pw, ph, rot) in enumerate(PAPERS):
        s = np.nonzero(c.kind == PAPER + i)[0]
        if not len(s):
            continue
        q = np.radians(-rot)
        dx, dz = c.x[s] - x, c.z[s] - z
        u, v = (dx * np.cos(q) - dz * np.sin(q)) / pw + .5, (dx * np.sin(q) + dz * np.cos(q)) / ph + .5
        im = paper_img(i)
        ink = 1 - ht.ndi.map_coordinates(im, [(1 - v) * (im.shape[0] - 1), u * (im.shape[1] - 1)], order=1, mode="nearest")
        ink *= (c.N[s, 1] < 0) * (.55 + .45 * ht.ss(n2[s], .3, .5))
        m = np.zeros(len(k), "f4")
        m[s] = 1
        tone = ht.srgb(("#c2b28a", "#b9a67a", "#cbbd9a", "#b5a479", "#bfae86", "#c4b590", "#b8a57c")[i])
        c.lay(m, tone[None] * (.72 + .36 * n1 + .10 * n3)[:, None], .82, 0)
        ed = np.zeros(len(k), "f4")
        ed[s] = 1 - ht.ss(np.minimum(np.minimum(u, 1 - u) * pw, np.minimum(v, 1 - v) * ph), .001, .030)
        c.tint(ed * (.5 + .6 * n2), (.62, .47, .30))
        fold = np.zeros(len(k), "f4")
        fold[s] = 1 - ht.ss(np.minimum(np.abs(v - .5) * ph, np.abs(u - .5) * pw if i % 2 else 9), .0003, .0014)
        c.tint(fold * .4, (.55, .45, .33))
        c.h += fold * -.12
        im2 = np.zeros(len(k), "f4")
        im2[s] = ink
        c.lay(np.clip(im2 * 1.15, 0, 1), ht.srgb("#231f1a"), .8)
        c.h += m * (n2 - .5) * .22
    p = (c.kind >= PAPER).astype("f4")
    stains(c, p, "np", .7)
    c.lay(p * ht.ss(c.noise(90, "nf", 4) * .7 + n1 * .3, .72, .80) * .4, ht.srgb("#6a5534"), .85)      # foxing
    b = (c.kind == PIN).astype("f4")
    c.lay(b, ht.srgb("#7a6a4a")[None] * (.7 + .5 * n2[:, None]), .35, 1)
    ht.rust(c, b * ht.ss(n2, .45, .6), "npr", dh=.02)
    ht.dust(c, np.ones(len(k)), .5, "nd", "#6e6350")
    c.save("T_Hero_NoticeBoard")


# ------------------------------------------------------------------ skirting
def skirt(h):
    """Dark cast-stone skirting for one 3.6 m bay, 12 cm high, coved foot; pivot wall face at floor, left end."""
    h.use(kind=STONE, slot=SK)
    prof = [(0, .1215), (.0110, .1215), (.0145, .1200), (.0165, .1165), (.0168, .0600), (.0168, .0260), (.0185, .0130), (.0225, .0055), (.0290, .0015), (.0300, 0)]
    n = 90
    M = len(prof)
    dl = [0]
    for a, b in zip(prof, prof[1:]):
        dl.append(dl[-1] + math.dist(a, b))
    L = 3.6
    verts = []
    for i in range(n + 1):
        x = L * i / n
        for j, (d, z) in enumerate(prof):
            bite = smooth((nz(x * 8, 2, 6) + .3 * nz(x * 31, 1, 1) - .40) / .12) * (1 if 1 <= j <= 3 else 0) * (1 if 0 < i < n else 0)
            verts.append(Vector((x, -(d - bite * .0060), z - bite * .0075)))
    F, U, C = [], [], []
    ch = [h.chart() for _ in range(3)]
    for i in range(n):
        for j in range(M - 1):
            F.append((i * M + j, i * M + j + 1, (i + 1) * M + j + 1, (i + 1) * M + j))
            U.append([(dl[j], L * i / n), (dl[j + 1], L * i / n), (dl[j + 1], L * (i + 1) / n), (dl[j], L * (i + 1) / n)])
            C.append(ch[i * 3 // n])
    a, b, c_ = verts[0], verts[1], verts[M]
    if (b - a).cross(c_ - a).z < 0:
        F, U = [f[::-1] for f in F], [[(-p, q) for p, q in u[::-1]] for u in U]
    h.add(verts, F, U, C)


def skirt_tex(cs):
    c = cs[SK]
    k = np.ones(len(c.x), "f4")
    n1, n2, n3 = c.noise(6, "s1", 5), c.noise(60, "s2", 4), c.noise(400, "s3", 3)
    c.lay(k, ht.srgb("#2b2824")[None] * (.6 + .6 * n1 + .3 * n3)[:, None], .30 + .25 * n2, 0)
    _, cv, f1 = c.cells(.006, "sa", .5)
    c.lay((cv > .78) * (1 - ht.ss(f1, .0010, .0018)) * .5, ht.srgb("#6b655a"), .35)       # aggregate
    c.h += (n3 - .5) * .10
    ch_ = ht.ss(c.edge * 1.6 + n2 * .6 + n1 * .2, .66, .74)
    c.lay(ch_ * .8, ht.srgb("#6a6154")[None] * (.6 + .6 * n3[:, None]), .85, 0, -.25)
    s = c.scratches(1800, "ss", .02, .18, .0006, axis=1, dev=.06)
    c.lay(s * .16, ht.srgb("#77705f"), .7)
    top = ht.ss(c.up, .5, .9)
    c.lay(np.clip(top * (.5 + .6 * n1), 0, 1) * .8, ht.srgb("#5e5545")[None] * (.6 + .6 * n3[:, None]), .92, 0, .04)
    lo = ht.ss(c.z, .035, .004) * (.4 + .9 * n1)
    c.lay(np.clip(lo, 0, 1) * .75, ht.srgb("#3b3226")[None] * (.6 + .6 * n2[:, None]), .8)
    tide = 1 - ht.ss(np.abs(c.z - .030 - .012 * (n1 - .5) * 2), .0012, .0045)
    c.lay(tide * .12 * ht.ss(c.noise(4, "std", 3), .52, .7), ht.srgb("#8a8068"), .8)
    c.lay(ht.ss(c.noise(8, "sw", 4), .5, .62) * ht.ss(c.z, .07, .02) * .7, rough=.14)         # still wet at the foot
    j = np.abs(((c.x + 0.6) % 1.2) - .6)
    c.lay((1 - ht.ss(np.abs(j - 0), .0006, .0014)), ht.srgb("#120f0b"), .9, 0, -.3)
    c.save("T_Hero_Skirting")


PROPS = {
    "bed": Prop("SM_Prop_HospitalBed", bed, bed_tex, {BD: surf("T_Hero_Bed"), MT: surf("T_Hero_Mattress", "Fabric")}, {BD: 2048, MT: 2048}, ground=0.0, long=.10),
    "cabinet": Prop("SM_Prop_Nightstand", cabinet, cabinet_tex, {CB: surf("T_Hero_Cabinet")}, {CB: 2048}, ground=0.0, long=.07),
    "lamp": Prop("SM_Prop_BedsideLamp", lamp, lamp_tex, {LP: surf("T_Hero_BrassLamp")}, {LP: 1024}, collision="box", long=.04),
    "trolley": Prop("SM_Prop_TrolleyA", trolley, trolley_tex, {TR: surf("T_Hero_Trolley"), CL: surf("T_Hero_Cloth", "Fabric")}, {TR: 2048, CL: 1024}, ground=0.0, long=.07, collision="convex",
                    variants={"SM_Prop_TrolleyA": ("B",), "SM_Prop_TrolleyB": ("A",)}, post=trolley_post),
    "board": Prop("SM_Prop_NoticeBoard", board, board_tex, {NB: surf("T_Hero_NoticeBoard", "Wood")}, {NB: 2048}, long=.05),
    "skirt": Prop("SM_Hos_Skirting_360", skirt, skirt_tex, {SK: surf("T_Hero_Skirting", "Concrete")}, {SK: 1024}, ground=0.0, long=.05),
}
S_ = "SM_Prop_"
CAM = {"bed": ([S_ + "HospitalBed"], None, (-.7, -2.7, 1.35), (0, 0, .45), 42), "cabinet": ([S_ + "Nightstand"], None, (.85, -1.45, 1.25), (0, 0, .44), 36),
       "lamp": ([S_ + "BedsideLamp"], None, (.60, -.66, .43), (0, .015, .19), 34), "board": ([S_ + "NoticeBoard"], None, (-.45, -1.15, .1), (0, 0, 0), 46),
       "trolley": ([S_ + "TrolleyA", S_ + "TrolleyB"], [T(-.42, .1, 0) @ R(12, 'Z'), T(.42, -.1, 0) @ R(-14, 'Z')], (.25, -2.5, 1.45), (0, 0, .46), 38),
       "skirt": (["SM_Hos_Skirting_360"], None, (.1, -.6, .35), (.45, 0, .05), 46)}


def room207(o):
    """REF11: warm bulb on the cabinet, cold window behind the viewer to the left."""
    bs.world((.02, .024, .035), 1.0)
    l = bpy.data.lights.new("bulb", 'POINT')
    l.energy, l.color, l.shadow_soft_size = 14, (1, .60, .28), .02
    b = bpy.data.objects.new("bulb", l)
    bpy.context.scene.collection.objects.link(b)
    b.location = (-1.285, .012, 1.115)
    area((-1.0, -3.2, 2.0), (0, 0, .4), 1.2, 30, (.55, .70, 1))
    area((1.6, -2.4, 2.2), (0, 0, .5), 1.2, 14, (1, .84, .62))


CART, BOARD = (905, 395, 1055, 555), (1120, 195, 1290, 560)                 # crops of REF1
LOOKS = {"room", "carts", "wallset"}

if __name__ == "__main__":
    a = sys.argv[1:]
    who = [q for q in a if q in PROPS] or ([] if LOOKS & set(a) else list(PROPS))
    steps = [q for q in a if q not in PROPS and q not in LOOKS] or (["geo", "bake", "tex", "export"] if who else [])
    for w in who:
        for q in steps:
            if q == "look":
                n, xf, cam, tgt, fov = CAM[w]
                stage(n, xf, (1200, 850), (cam, tgt), out="wd_%s.png" % w, fov=fov, floor=w not in ("board", "lamp"), wall=.02 if w == "board" else None)
            else:
                getattr(PROPS[w], q)()
    if "carts" in a or "wallset" in a:
        def dim(o):
            bs.world((.03, .035, .045), 1.0)
            area((-2.6, -1.2, 2.4), (0, 0, .5), 1.4, 28, (.60, .74, 1))
            area((1.6, -2.6, 2.5), (0, 0, .7), 1.0, 22, (.98, 1, .70))
    if "carts" in a:
        stage([S_ + "TrolleyA", S_ + "TrolleyB"], [T(-.42, .42, 0) @ R(-8, 'Z'), T(.10, -.12, 0) @ R(-10, 'Z')], (820, 900), ((-.35, -2.5, 1.30), (-.16, 0, .46)), "ref", 32, wall=1.4, out="wd_carts.png", setup=dim, exposure=.6)
        side_by_side("REF1_corridor_207.png", CART, "wd_carts.png", "hero_carts.png", 900)
    if "wallset" in a:
        stage([S_ + "NoticeBoard", "SM_Hos_Rail_200", "SM_Hos_Skirting_360", "SM_Hos_ConduitSwitch"], [T(-.1, 0, 1.62), T(-1.0, 0, 0), T(-1.9, 0, 0), T(.95, 0, 0)], (1100, 1000),
              ((-1.5, -2.6, 1.55), (-.02, 0, 1.12)), "ref", 46, wall=0.0, out="wd_wallset.png", setup=dim, exposure=.6)
        side_by_side("REF1_corridor_207.png", BOARD, "wd_wallset.png", "hero_wallset.png", 900)
    if "room" in a:
        stage([S_ + "HospitalBed", S_ + "Nightstand", S_ + "BedsideLamp"], [None, T(-1.29, .06, 0), T(-1.29, .08, .838)], (1270, 640), ((-.05, -3.3, 1.25), (-.22, 0, .60)), "ref", 50, wall=.60, out="wd_room.png",
              setup=room207, exposure=.5)
        side_by_side("REF11_room_207.jpg", (475, 360, 1050, 650), "wd_room.png", "hero_room207_set.png", 640)
