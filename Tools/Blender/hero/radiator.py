"""SM_Hos_Radiator for REF1/REF11: 14 cast column sections, valve, unions, elbows, wall brackets.
Pivot floor centre; the back faces +Y (UE -Y), wall plane at y = +0.14; the supply leaves towards -X at z 0.76,
a riser drops beside it into the floor.
    python3 radiator.py [geo bake tex export] [neutral ref close]"""
from heroprop import *
from heroprop import _aim

SL = "MI_Hero_Radiator"
IRON, PIPE, BRASS, WHEEL, RUSTY = range(1, 6)
N, PITCH, Z0, Z1, D = 14, .060, .105, .815, .095      # sections, spacing, bottom, top, half depth


def section(h, x, first, last):
    """One casting: rounded slab, outer loop column, groove, inner column (thickness follows the distance to the outline)."""
    hh, zc, r = (Z1 - Z0) / 2, (Z1 + Z0) / 2, .050
    ins = [0, .0012, .0040, .0085, .0145, .0210, .0300, .0390, .0450, .0510, .0565, .0620, .0690, .0780, .0935]

    def th(d):
        a = .0205 * math.sqrt(max(0, 1 - (1 - min(d, .021) / .021) ** 2))
        g = smooth((d - .034) / .015) - .78 * smooth((d - .056) / .014)
        return a - .0125 * g

    def ring(d):
        rr = max(0, r - d)
        ky, kz = D - d - rr, hh - d - rr
        out = []
        for sy, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(6):
                a = math.radians(a0 + 90 * i / 5)
                out.append((sy * ky + rr * math.cos(a), sz * kz + rr * math.sin(a)))
            if a0 in (0, 180):                       # top / bottom: no extra points; long sides get a few
                pass
        # long sides (between corner groups 1->2 and 3->0)
        o = []
        for i, p in enumerate(out):
            o.append(p)
            q = out[(i + 1) % len(out)]
            if abs(p[1] - q[1]) > .1:
                o += [(p[0] + (q[0] - p[0]) * k / 5, p[1] + (q[1] - p[1]) * k / 5) for k in range(1, 5)]
        return o
    sd = x * 37
    for s in (-1, 1):
        inner = not ((s < 0 and first) or (s > 0 and last))
        R_ = [ring(d) for d in ins]
        m = len(R_[0])
        verts = []
        for d, rg in zip(ins, R_):
            for y, z in rg:
                w = .0009 * mnoise.noise(Vector((sd, y * 30, z * 14))) * min(1, d / .01)
                verts.append(Vector((x + s * (th(d) + w), y, zc + z)))
        F, U, C = [], [], []
        run = [0]
        for i in range(m):
            a, b = R_[1][i], R_[1][(i + 1) % m]
            run.append(run[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        dl = [0]
        for a, b in zip(ins, ins[1:]):
            dl.append(dl[-1] + math.hypot(b - a, th(b) - th(a)))
        h.use(scale=1.25)
        cr = {}
        for k in range(3):                             # rim strips, four charts
            for i in range(m):
                q = int(i * 4 / m)
                if q not in cr:
                    cr[q] = h.chart()
                j = (i + 1) % m
                f = (k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i)
                u = [(-dl[k], run[i]), (-dl[k], run[i + 1]), (-dl[k + 1], run[i + 1]), (-dl[k + 1], run[i])]
                F.append(f if s > 0 else f[::-1])
                U.append(u if s > 0 else [(-a, b) for a, b in u[::-1]])
                C.append(cr[q])
        h.use(scale=.8 if inner else 1.1)                  # faces between two sections: three variants share texels
        h.dup(("in", s, round(x / PITCH + 20) % 3) if inner else None)
        cf = h.chart()
        h.dup(None)
        for k in range(3, len(ins) - 1):
            for i in range(m):
                j = (i + 1) % m
                f = [k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i]
                g = [f[0]]
                for q in f[1:]:
                    if (verts[q] - verts[g[-1]]).length > 1e-5 and (verts[q] - verts[g[0]]).length > 1e-5:
                        g.append(q)
                if len(g) > 2:
                    F.append(tuple(g) if s > 0 else tuple(g[::-1]))
                    U.append([(verts[q].y * s, verts[q].z) for q in F[-1]])
                    C.append(cf)
        # the last ring is a 3 mm wide loop: close it with one face
        k = (len(ins) - 1) * m
        g = []
        for i in range(m):
            if not g or (verts[k + i] - verts[g[-1]]).length > 1e-5:
                g.append(k + i)
        if (verts[g[0]] - verts[g[-1]]).length < 1e-5:
            g.pop()
        F.append(tuple(g) if s > 0 else tuple(g[::-1]))
        U.append([(verts[q].y * s, verts[q].z) for q in F[-1]])
        C.append(cf)
        h.add(verts, F, U, C)
    h.use(scale=1.0)


def elbow(h, a, b, c, r):
    """Cast elbow fitting between two pipe directions, with beaded sockets."""
    a, b, c = Vector(a), Vector(b), Vector(c)
    d1, d2 = (a - b).normalized(), (c - b).normalized()
    L = r * 2.6
    h.tube([b + d1 * L, b, b + d2 * L], r * 1.22, rad=r * 1.9, seg=18, step=10)
    for d in (d1, d2):
        p = b + d * L
        h.lathe([(r * 1.0, -.0065), (r * 1.42, -.0065), (r * 1.52, -.0035), (r * 1.52, .0005), (r * 1.36, .0035), (r * 1.0, .0035)], align(p, d), 20)


def build(h):
    L = N * PITCH
    x0 = -L / 2
    zt, zb = Z1 - .048, Z0 + .048
    h.use(kind=IRON, slot=SL)
    for i in range(N):
        section(h, x0 + PITCH * (i + .5), i == 0, i == N - 1)
    for i in range(N - 1):                              # nipple bosses between sections
        for z in (zt, zb):
            h.use(scale=.6)
            h.lathe([(.027, -.012), (.0285, -.0045), (.031, -.0035), (.031, .0035), (.0285, .0045), (.027, .012)], align((x0 + PITCH * (i + 1), 0, z), (1, 0, 0)), 20)
    h.use(scale=1.0)
    for x in (x0 + PITCH * .5, -x0 - PITCH * .5):       # cast feet on both end sections
        for y in (-.060, .060):
            h.lathe([(0, 0), (.0215, 0), (.0225, .0030), (.0215, .0070), (.0135, .0140), (.0115, .0300), (.0125, .0700), (.0165, .1050), (.0165, .1150)], T(x, y, 0), 18)
    for s in (-1, 1):                                   # bosses with hexagon plugs / bushes
        for z in (zt, zb):
            M = align((s * (L / 2 - .012), 0, z), (s, 0, 0))
            h.lathe([(.036, 0), (.036, .006), (.0325, .0095), (.0265, .0100)], M, 28)
            h.lathe([(.0245, .008), (.0245, .0185), (.0225, .0205), (.0140, .0208)] + ([(0, .0215)] if s > 0 else []), M, 6)
    h.use(kind=BRASS)                                   # bleed valve
    h.lathe([(.0060, .020), (.0060, .030), (.0045, .0315), (.0045, .0360), (0, .0365)], align((L / 2 - .012, 0, zt), (1, 0, 0)), 8)

    r = .0145
    xv = x0 - .072                                      # valve centre
    # ---- top: union nut, angle valve with wheel head, elbow, drop to the wall run
    h.use(kind=BRASS)
    h.lathe([(.0150, 0), (.0220, 0), (.0230, .002), (.0230, .017), (.0215, .019), (.0150, .0195)], align((x0 - .013, 0, zt), (-1, 0, 0)), 6)
    h.lathe([(.0150, -.004), (.0175, -.004), (.0175, .020), (.0190, .024), (.0190, .034), (.0165, .038), (.0145, .052)], align((x0 - .030, 0, zt), (-1, 0, 0)), 20)
    h.lathe([(.0185, -.017), (.0205, -.012), (.0205, .010), (.0150, .017), (.0150, .024)], T(xv, 0, zt), 20)
    h.lathe([(.0165, .020), (.0165, .032), (.0150, .034), (.0105, .034), (.0100, .045)], T(xv, 0, zt), 6)
    h.use(kind=WHEEL)
    n = 6                                               # lobed bakelite hand wheel
    seg = 36
    prof = [(.35, .040), (.80, .0405), (.98, .0440), (1.0, .0500), (.97, .0570), (.80, .0615), (.40, .0630), (0, .0632)]
    verts, F, U = [], [], []
    ch, ch2 = h.chart(), h.chart()
    C = []
    for q, z in prof:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            R_ = .0265 * q * (1 + .055 * math.cos(n * a) * (1 if q > .7 else 0))
            verts.append(Vector((xv + R_ * math.cos(a), R_ * math.sin(a), zt + z)))
    dl = [0]
    for a, b in zip(prof, prof[1:]):
        dl.append(dl[-1] + math.hypot((a[0] - b[0]) * .0265, a[1] - b[1]))
    for k in range(len(prof) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = (k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i)
            if k == len(prof) - 2:
                f = f[:2] + (f[2],)
            if k < 4:
                U.append([((i + (1 if v % seg == j and (j or i == seg - 1) and v % seg != i else 0)) / seg * .1665, dl[v // seg]) for v in f])
                C.append(ch)
            else:
                U.append([(verts[v].x, verts[v].y) for v in f])
                C.append(ch2)
            F.append(f)
    h.add(verts, F, U, C)
    h.use(kind=PIPE)
    yw = .055                                           # pipe line in front of the wall
    # REF1: the supply runs along the wall at the height of the upper connection, a riser drops beside the radiator into the floor
    xr = x0 - .190
    zs = zt - .010
    p0, c1 = Vector((x0 - .080, 0, zt)), Vector((xr + .075, 0, zt))
    h.tube([p0, c1 + Vector((.02, 0, 0))], r, seg=18)
    d = Vector((xr, yw, zs))
    elbow(h, p0, c1, Vector((xr + .035, yw - .012, zs)), r * .98)                         # set-off towards the wall
    h.tube([c1 + (Vector((xr + .035, yw, zs)) - c1).normalized() * .020, Vector((xr + .040, yw - .004, zs)), d], r, rad=.02, seg=18)

    def tee(c, d1, d2, d3):
        """Beaded cast tee: straight body and one branch."""
        c = Vector(c)
        h.tube([c + Vector(d1) * r * 2.5, c + Vector(d2) * r * 2.5], r * 1.24, seg=20)
        h.tube([c, c + Vector(d3) * r * 2.5], r * 1.22, seg=18)
        for e in (d1, d2, d3):
            h.lathe([(r * 1.0, -.0065), (r * 1.42, -.0065), (r * 1.52, -.0035), (r * 1.52, .0005), (r * 1.36, .0035), (r * 1.0, .0035)], align(c + Vector(e) * r * 2.5, e), 20)
    tee(d, (1, 0, 0), (-1, 0, 0), (0, 0, -1))
    h.tube([d, Vector((-.88, yw + .001, zs - .0015)), Vector((-1.060, yw, zs))], r, rad=.5, seg=18, caps=False)
    # lower connection into the riser
    h.use(kind=BRASS)
    h.lathe([(.0150, 0), (.0220, 0), (.0230, .002), (.0230, .016), (.0215, .018), (.0150, .0185)], align((x0 - .013, 0, zb), (-1, 0, 0)), 6)
    h.lathe([(.0185, -.016), (.0200, -.012), (.0200, .012), (.0185, .016)], align((x0 - .050, 0, zb), (-1, 0, 0)), 20)
    h.lathe([(.0110, .014), (.0110, .034), (.0095, .037), (0, .038)], align((x0 - .050, 0, zb), (0, -1, 0)), 16)
    h.use(kind=PIPE)
    c2 = Vector((xr + .075, 0, zb))
    h.tube([Vector((x0 - .030, 0, zb)), c2 + Vector((.02, 0, 0))], r, seg=18)
    elbow(h, Vector((x0 - .030, 0, zb)), c2, Vector((xr + .035, yw - .012, zb)), r * .98)
    h.tube([c2 + (Vector((xr + .035, yw, zb)) - c2).normalized() * .020, Vector((xr + .040, yw - .004, zb)), Vector((xr, yw, zb))], r, rad=.02, seg=18)
    tee((xr, yw, zb), (0, 0, 1), (0, 0, -1), (1, 0, 0))
    h.tube([d, Vector((xr + .0015, yw, (zs + zb) / 2)), Vector((xr, yw, zb))], r, rad=.5, seg=18)
    h.tube([Vector((xr, yw, zb)), Vector((xr, yw, 0))], r, seg=18, caps=False)
    h.lathe([(r, .0085), (.0230, .0080), (.0310, .0035), (.0330, 0)][::-1], T(xr, yw, 0), 24)             # floor rosette
    # ---- couplings and two-part wall clips
    for x, z in ((-.80, zs - .001),):
        h.lathe([(r, -.024), (.0190, -.024), (.0200, -.021), (.0200, .021), (.0190, .024), (r, .024)], align((x, yw, z), (-1, 0, 0)), 20)
    h.use(kind=RUSTY)
    for x in (-.70, -.985):
        for z in (zs - .001,):
            for s in (-1, 1):
                h.lathe([(r + .0004, -.0095), (r + .0030, -.0090), (r + .0030, .0090), (r + .0004, .0095)], align((x, yw + .0008 * s, z), (-1, 0, 0)), 20)
            for s in (-1, 1):
                h.box((.018, .010, .0085), (x, yw, z + s * .0215), bevel=.001)
                h.screw((x, yw - .005, z + s * .0215), (0, -1, 0), .0040, .0022, "hex")
            h.tube([(x, yw + .015, z), (x, .138, z)], .0050, seg=10)
            h.lathe([(.0060, 0), (.0100, .0010), (.0170, .0060), (.0180, .0085)], align((x, .1310, z), (0, 1, 0)), 20)


    # ---- wall brackets: forged arm under the nipples, wall plate with two coach bolts; hooked tie rod at the top
    for x in (x0 + PITCH * 3, x0 + PITCH * 11):
        h.use(kind=RUSTY)
        z = zb - .0315
        arm = [(.1335, z - .034), (.1335, z - .004), (.060, z - .001), (.040, z), (-.022, z), (-.026, z + .016), (-.033, z + .017), (-.034, z - .006), (-.026, z - .013), (.040, z - .014)]
        h.poly([(-y, q) for y, q in arm][::1], .0100, Matrix(((0, 0, 1, x - .005), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), bevel=.0015)
        h.box((.036, .0060, .118), (x, .1362, z - .012), bevel=.0014)
        for s in (-1, 1):
            h.lathe([(0, .0002), (.0105, .0002), (.0112, .0010), (.0105, .0018), (0, .0018)], align((x, .1332, z - .012 + s * .044), (0, -1, 0)), 18)
            h.screw((x, .1314, z - .012 + s * .044), (0, -1, 0), .0068, .0052, "hex")
        zz = zt + .036
        h.tube([(x, .137, zz), (x, .030, zz), (x, .012, zz - .006), (x, .004, zz - .020)], .0042, rad=.012, seg=12, endround=.002)
        h.lathe([(.0042, 0), (.0150, .0006), (.0160, .0030), (.0110, .0050), (.0042, .0055)], align((x, .1390, zz), (0, -1, 0)), 20)
        h.screw((x, .1335, zz), (0, -1, 0), .0078, .0060, "hex")


def paint(cs):
    c = cs[SL]
    K = lambda *k: np.isin(c.kind, k).astype("f4")
    k = K(IRON, PIPE)
    low = ht.ss(c.z, .24, .08)
    c.edge = np.clip(c.edge + .02 * low, 0, 1)
    v, lv, halo = ht.painted(c, k, "rad", "#8f8876", "#686859", "#4a2d21", 1.0, .8, .43, 1.2, chip_f=44, orange=1.8, bias=-.12)
    # cast skin under the paint, thick sagging coats
    c.h += K(IRON) * (c.noise(420, "cast", 3) - .5) * .11
    sag = c.noise(60, "sag", 4, stretch=(1, 1, .25))
    c.h += k * ht.ss(sag, .55, .8) * .12
    # flakes elongated along the columns, like REF1: dark vertical nicks on every rib
    f = c.noise(55, "fl", 5, stretch=(1, 1, .33)) * .7 + c.noise(200, "fl2", 3) * .3
    rim = ht.ss(np.abs(np.abs(c.y) - D), .020, .002) * K(IRON)
    m = ht.ss(f + rim * .055 + low * .07 + (1 - c.ao) * .10 + (np.abs(c.x) > .40) * .02, .825, .840) * k
    c.lay(ht.ss(f + rim * .055 + low * .07 + (1 - c.ao) * .10, .75, .80) * k * .6, ht.srgb("#6d614b"), .6)
    # small vertical nicks along the rib noses, dark to the iron
    _, cr, f1 = c.cells(.017, "nick", .7, stretch=(1, 1, .42))
    rd = .0005 + .0030 * cr ** 4
    nk = (1 - ht.ss(f1 + (c.noise(700, "nj", 2) - .5) * .0016, rd * .8, rd)) * (cr > .62 - .22 * rim - .15 * low) * k
    c.lay(nk, ht.srgb("#2a1c14"), .75, 0, -.10)
    c.lay(nk * (cr > .9), ht.RUST_M, .82)
    gr = c.noise(70, "gr", 4, stretch=(1, 1, .06))
    c.tint(k * ht.ss(gr, .48, .74) * .75, (.56, .49, .38))
    c.h -= m * .10
    ht.rust(c, m, "rf", dh=.10)
    # heat: the paint yellowed and browned towards the top and the inlet, crazed where it was hottest
    q1, q2 = c.noise(7, "ht1", 4), c.noise(60, "ht2", 4)
    heat = np.clip(ht.ss(c.z, .30, .84) * .75 + ht.ss(c.x, .10, -.44) * .45, 0, 1.1) * k
    c.tint(heat * ht.ss(q1 * .7 + q2 * .3, .30, .66) * .62, (.86, .70, .47))
    e, cv, _ = c.cells(.0062, "crz", .8, sel=heat > .5)
    z_ = ht.ss(heat, .55, .95) * ht.ss(q1 * .6 + q2 * .4, .50, .66)
    c.tint((1 - ht.ss(e, .00012, .00045)) * z_ * .75, (.40, .32, .24))
    c.h -= (1 - ht.ss(e, .00012, .00050)) * z_ * .10
    # remains of paint: whole flakes gone down to an older coat and dull oxidised iron, mostly low and on the noses
    pl = c.noise(17, "pl1", 5, stretch=(1, 1, .6)) * .60 + c.noise(120, "pl2", 4) * .28 + low * .10 + rim * .06
    a_, b_ = ht.ss(pl, .640, .650) * k, ht.ss(pl, .672, .684) * k
    c.lay(a_, ht.srgb("#5c5f51")[None] * (.7 + .5 * q2[:, None]), .58, 0, -.10)
    c.lay(b_, ht.srgb("#3b2c22")[None] * (.55 + .8 * q2[:, None]), .66, .25, -.12)
    ht.rust(c, b_ * ht.ss(q2, .48, .66) * .85, "plr", dh=.08)
    # gloss: hands polish the noses at hip height, the rest is chalky
    c.lay(k * (1 - b_) * ht.ss(c.noise(9, "gl", 4) + rim * .25 * ht.ss(c.z, .55, .75), .55, .80) * .7, rough=.27)
    c.lay(k * ht.ss(c.noise(12, "chk", 4), .52, .72) * .5, rough=.66)
    # water: brown weeps out of joints and from the unions
    src = ht.ss(1 - c.ao, .35, .75) * ht.ss(c.noise(38, "ws", 3), .52, .66) * ht.ss(c.z, .55, .66) + m * .9
    ht.runs(c, k, np.clip(src, 0, 1), "rw", .11, (.47, .28, .15), .75)
    ht.rust(c, k * ht.ss(low * .55 + c.noise(45, "lr", 4) * .6, .80, .92), "lr", dh=.2)
    c.tint(k * ht.ss(1 - c.aol, .22, .80) * .85, (.30, .25, .19))
    dt = ht.ss(c.up, .45, .95) * K(IRON, PIPE) * (.35 + .8 * c.noise(24, "dtp", 4))     # dust felt on the tops
    c.lay(np.clip(dt, 0, 1) * .65, ht.srgb("#665c4b")[None] * (.7 + .5 * c.noise(300, "dt2", 2)[:, None]), .92, 0, .03)
    # brass, bakelite, bare clips
    b = K(BRASS)
    n = c.noise(60, "br", 4)
    c.lay(b, ht.srgb("#6b5532")[None] * (.45 + .7 * n[:, None]), .40 + .25 * n, 1)
    c.lay(b * ht.ss(n + (1 - c.ao) * .4, .55, .75) * .8, ht.srgb("#2f3a2c") * (.6 + n[:, None]), .8, 0)
    c.lay(b * ht.ss(c.noise(90, "bp", 4), .62, .66) * .9, ht.srgb("#a9a18c"), .5, 0, .05)            # paint slopped over it
    w = K(WHEEL)
    c.lay(w, ht.srgb("#1b1613")[None] * (.7 + .6 * n[:, None]), .32 + .3 * n, 0)
    r = K(RUSTY)
    c.lay(r, ht.srgb("#5b554c"), .5, .8)
    ht.rust(c, r * ht.ss(n + (1 - c.ao) * .3, .36, .6), "rc")
    # dried water at the unions and tees: pale scale, green edge, dark tongues below
    L_ = N * PITCH / 2
    zt, zb = Z1 - .048, Z0 + .048
    src, dj = np.zeros(len(k), "f4"), np.full(len(k), 9.0, "f4")
    for p in ((-L_ - .013, 0, zt), (-L_ - .013, 0, zb), (-L_ - .030, 0, zt), (-L_ - .190, .055, zt - .010), (-L_ - .190, .055, zb), (-L_ - .115, 0, zt), (L_, 0, zb)):
        dj = np.minimum(dj, np.linalg.norm(c.P - np.array(p, "f4"), axis=1))
    s_ = ht.ss(dj, .060, .018)
    sc_ = ht.ss(q2 * .55 + c.noise(260, "sc", 3) * .25 + s_ * .35, .66, .78) * s_
    c.lay(sc_ * .75, ht.srgb("#9b988a")[None] * (.7 + .4 * q2[:, None]), .88, 0, .10)
    c.lay(ht.ss(sc_, .1, .4) * (1 - ht.ss(sc_, .4, .8)) * (K(BRASS) + .4 * s_) * .6, ht.srgb("#4d6656"), .85, 0)
    ht.runs(c, np.ones(len(k), "f4"), s_ * ht.ss(q2, .52, .66), "wj", .16, (.40, .27, .16), .85)
    # lint and dust along the foot
    c.lay(ht.ss(c.z, .20, .10) * ht.ss(c.up, .1, .7) * (.4 + .7 * q2) * .8, ht.srgb("#6a6255"), .95, 0, .10)
    ht.dust(c, np.ones(len(k)), .65, "rd", "#5d5443")
    c.save("T_Hero_Radiator")


P = Prop("SM_Hos_Radiator", build, paint, {SL: surf("T_Hero_Radiator")}, {SL: 2048}, collision="box", ground=0.0, long=.07)

if __name__ == "__main__":
    def rl(o):
        bs.world((.02, .026, .035), 1.0)
        spot((.9, -3.0, 1.9), (.1, 0, .35), 520, (1, .88, .70), 40, .1, .9)
        area((-1.2, .1, 2.2), (0, -.4, .3), 1.5, 26, (.55, .72, 1))

    def neutral():
        stage(["SM_Hos_Radiator"], None, (1200, 850), ((-1.5, -2.1, 1.15), (-.22, 0, .36)), out="rad_neutral.png", fov=34, wall=.14)

    def ref():
        stage(["SM_Hos_Radiator"], None, (900, 900), ((-1.52, -.92, 1.12), (-.24, 0, .44)), "ref", 42, wall=.14, out="rad_ref.png", setup=rl, exposure=.5)
        side_by_side("REF11_room_207.jpg", (0, 500, 440, 941), "rad_ref.png", "hero_radiator.png")

    def close():
        stage(["SM_Hos_Radiator"], None, (1000, 900), ((-.95, -.62, .98), (-.44, 0, .62)), out="rad_close.png", fov=40, wall=.14)
    P.main(neutral=neutral, ref=ref, close=close)
