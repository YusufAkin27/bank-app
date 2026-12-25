"""SM_Hos_Radiator for REF1/REF11: 14 cast column sections, valve, unions, elbows, wall brackets.
Pivot floor centre; the back faces +Y (UE -Y), wall plane at y = +0.14; pipes leave towards -X at z 0.24 and 0.135.
    python3 radiator.py [geo bake tex export] [neutral ref close]"""
from heroprop import *
from heroprop import _aim

SL = "MI_Hero_Radiator"
IRON, PIPE, BRASS, WHEEL, RUSTY = range(1, 6)
N, PITCH, Z0, Z1, D = 14, .060, .105, .735, .095      # sections, spacing, bottom, top, half depth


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
        h.use(scale=.55 if inner else 1.1)
        cf = h.chart()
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
    p = [Vector(q) for q in ((x0 - .080, 0, zt), (x0 - .175, 0, zt), (x0 - .175, yw, zt - .05), (x0 - .175, yw, .240), (-1.060, yw, .240))]
    h.tube([p[0], p[1] + Vector((.03, 0, 0))], r, seg=18)
    h.tube([p[2] - (p[2] - p[1]).normalized() * .038 + Vector((0, 0, 0)), p[2] - (p[2] - p[1]).normalized() * .03], r, seg=18)
    elbow(h, p[0], p[1], p[2], r)
    h.tube([p[1] + (p[2] - p[1]).normalized() * .03, p[2] - (p[2] - p[1]).normalized() * .025], r, seg=18)
    elbow(h, p[1], p[2], p[3], r)
    h.tube([p[2] + Vector((0, 0, -.03)), Vector((p[2].x + .003, yw, .47)), p[3] + Vector((0, 0, .03))], r, rad=.4, seg=18)
    elbow(h, p[2], p[3], p[4], r)
    h.tube([p[3] + Vector((-.03, 0, 0)), Vector((-.85, yw + .001, .2385)), p[4]], r, rad=.5, seg=18, caps=False)
    # ---- return: lock-shield, elbow back to the wall
    zb2 = .135
    h.use(kind=BRASS)
    h.lathe([(.0150, 0), (.0220, 0), (.0230, .002), (.0230, .016), (.0215, .018), (.0150, .0185)], align((x0 - .013, 0, zb), (-1, 0, 0)), 6)
    h.lathe([(.0185, -.016), (.0200, -.012), (.0200, .012), (.0185, .016)], align((x0 - .050, 0, zb), (-1, 0, 0)), 20)
    h.lathe([(.0110, .014), (.0110, .034), (.0095, .037), (0, .038)], align((x0 - .050, 0, zb), (0, -1, 0)), 16)
    h.use(kind=PIPE)
    q = [Vector(a) for a in ((x0 - .030, 0, zb), (x0 - .105, 0, zb), (x0 - .105, yw, zb2), (-1.060, yw, zb2))]
    h.tube([q[0], q[1] + Vector((.03, 0, 0))], r, seg=18)
    e = (q[2] - q[1]).normalized()
    elbow(h, q[0], q[1], q[2], r)
    h.tube([q[1] + e * .025, q[2] - e * .025], r, seg=18)
    elbow(h, q[1], q[2], q[3], r)
    h.tube([q[2] + Vector((-.03, 0, 0)), Vector((-.80, yw - .001, zb2 + .001)), q[3]], r, rad=.5, seg=18, caps=False)
    # ---- couplings and two-part wall clips
    for x, z in ((-.735, .239), (-.70, zb2)):
        h.lathe([(r, -.024), (.0190, -.024), (.0200, -.021), (.0200, .021), (.0190, .024), (r, .024)], align((x, yw, z), (-1, 0, 0)), 20)
    h.use(kind=RUSTY)
    for x in (-.615, -.985):
        for z in (.240, zb2):
            for s in (-1, 1):
                h.lathe([(r + .0004, -.0095), (r + .0030, -.0090), (r + .0030, .0090), (r + .0004, .0095)], align((x, yw + .0008 * s, z), (-1, 0, 0)), 20)
            for s in (-1, 1):
                h.box((.018, .010, .0085), (x, yw, z + s * .0215), bevel=.001)
                h.screw((x, yw - .005, z + s * .0215), (0, -1, 0), .0040, .0022, "hex")
            h.tube([(x, yw + .015, z), (x, .138, z)], .0050, seg=10)
            h.lathe([(.0060, 0), (.0100, .0010), (.0170, .0060), (.0180, .0085)], align((x, .1310, z), (0, 1, 0)), 20)


def paint(cs):
    c = cs[SL]
    K = lambda *k: np.isin(c.kind, k).astype("f4")
    k = K(IRON, PIPE)
    low = ht.ss(c.z, .24, .08)
    c.edge = np.clip(c.edge + .02 * low, 0, 1)
    v, lv, halo = ht.painted(c, k, "rad", "#b3ab95", "#7f8b77", "#6b3b28", 1.10, 1.0, .33, 1.1, chip_f=34, orange=1.8)
    # cast skin under the paint, thick sagging coats
    c.h += K(IRON) * (c.noise(420, "cast", 3) - .5) * .11
    sag = c.noise(60, "sag", 4, stretch=(1, 1, .25))
    c.h += k * ht.ss(sag, .55, .8) * .12
    # flakes elongated along the columns, like REF1: dark vertical nicks on every rib
    f = c.noise(55, "fl", 5, stretch=(1, 1, .33)) * .7 + c.noise(200, "fl2", 3) * .3
    rim = ht.ss(np.abs(np.abs(c.y) - D), .020, .002) * K(IRON)
    m = ht.ss(f + rim * .055 + low * .07 + (1 - c.ao) * .10 + (np.abs(c.x) > .40) * .02, .735, .755) * k
    c.lay(ht.ss(f + rim * .055 + low * .07 + (1 - c.ao) * .10, .69, .735) * k * .7, ht.srgb("#83765c"), .6)
    c.h -= m * .10
    ht.rust(c, m, "rf", dh=.10)
    # water: brown weeps out of joints and from the unions
    src = ht.ss(1 - c.ao, .35, .75) * ht.ss(c.noise(38, "ws", 3), .52, .66) * ht.ss(c.z, .55, .66) + m * .9
    ht.runs(c, k, np.clip(src, 0, 1), "rw", .11, (.47, .28, .15), .75)
    ht.rust(c, k * ht.ss(low * .55 + c.noise(45, "lr", 4) * .6, .80, .92), "lr", dh=.2)
    c.tint(k * ht.ss(1 - c.aol, .35, .9) * .55, (.42, .37, .30))
    # brass, bakelite, bare clips
    b = K(BRASS)
    n = c.noise(60, "br", 4)
    c.lay(b, ht.srgb("#8a6a34")[None] * (.55 + .7 * n[:, None]), .34 + .25 * n, 1)
    c.lay(b * ht.ss(n + (1 - c.ao) * .4, .55, .75) * .8, ht.srgb("#2f3a2c") * (.6 + n[:, None]), .8, 0)
    c.lay(b * ht.ss(c.noise(90, "bp", 4), .62, .66) * .9, ht.srgb("#a9a18c"), .5, 0, .05)            # paint slopped over it
    w = K(WHEEL)
    c.lay(w, ht.srgb("#1b1613")[None] * (.7 + .6 * n[:, None]), .32 + .3 * n, 0)
    r = K(RUSTY)
    c.lay(r, ht.srgb("#5b554c"), .5, .8)
    ht.rust(c, r * ht.ss(n + (1 - c.ao) * .3, .36, .6), "rc")
    ht.dust(c, np.ones(len(k)), .65, "rd", "#6b6252")
    c.save("T_Hero_Radiator")


P = Prop("SM_Hos_Radiator", build, paint, {SL: surf("T_Hero_Radiator")}, {SL: 2048}, collision="box", ground=0.0, long=.07)

if __name__ == "__main__":
    def rl(o):
        bs.world((.02, .026, .035), 1.0)
        spot((.9, -3.0, 1.9), (.1, 0, .35), 330, (1, .88, .70), 34, .1, .9)
        area((-1.2, .1, 2.2), (0, -.4, .3), 1.5, 26, (.55, .72, 1))

    def neutral():
        stage(["SM_Hos_Radiator"], None, (1200, 850), ((-1.5, -2.1, 1.15), (-.22, 0, .36)), out="rad_neutral.png", fov=34, wall=.14)

    def ref():
        stage(["SM_Hos_Radiator"], None, (900, 900), ((-1.55, -1.05, 1.25), (-.18, 0, .38)), "ref", 42, wall=.14, out="rad_ref.png", setup=rl, exposure=.5)
        side_by_side("REF11_room_207.jpg", (0, 500, 440, 941), "rad_ref.png", "hero_radiator.png")

    def close():
        stage(["SM_Hos_Radiator"], None, (1000, 900), ((-.95, -.62, .98), (-.44, 0, .62)), out="rad_close.png", fov=40, wall=.14)
    P.main(neutral=neutral, ref=ref, close=close)
