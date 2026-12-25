"""SM_Hos_WindowSteel_260 and SM_Hos_Sill_260 for REF1. Pivot = lower left corner of the 360 cm bay on the wall face (UE +Y = room = -Y here).
Opening x 0.50 .. 3.10, z 0.95 .. 2.86, glazing plane y = +0.20.
    python3 window.py [steel|sill] [geo bake tex export] [neutral ref sillclose]"""
from heroprop import *
from heroprop import _aim

ST, SI = "MI_Hero_WindowSteel", "MI_Hero_Sill"
X0, X1, ZB, ZT, GY = .50, 3.10, .95, 2.86, .20
COLS, ROWS = (X0, X0 + .62, X0 + 1.30, X0 + 1.98, X1), (ZB, 1.52, 2.20, ZT)
PAINT, PUTTY, BRASS, PIN, SILIC = 1, 2, 3, 4, 5


def bar(h, p, q, w, front, back=.2225, step=.010, lip=.010):
    """Rolled-steel section: wide flange against the glass, chamfered web towards the room (front = y of the room face)."""
    a = w / 2
    d = lambda y: GY - y                                 # profile height = towards the room
    P = [(a, d(back)), (a, d(GY - .006)), (a - .0008, d(GY - .0070)), (a - lip + .001, d(GY - .0085)), (a - lip, d(GY - .0105)),
         (a - lip, d(front + step * .6)), (a - lip - .0012, d(front + step * .25)), (a - lip - step * .55, d(front + .0004)), (a - lip - step * .8, d(front))]
    P = P + [(-x, y) for x, y in P[::-1]]
    p, q = Vector(p), Vector(q)
    n = max(2, round((q - p).length / .16))
    rng = h.rng
    path = [p.lerp(q, i / n) + (Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * .0004 if 0 < i < n else Vector()) for i in range(n + 1)]
    h.sweep(P, path, up=(0, -1, 0), caps=True, maxlen=.65)


def steel(h):
    h.use(kind=PAINT, slot=ST)
    o = .058
    y = GY
    # outer frame, sill rail with a drip upstand, head
    for x in (X0 + o / 2, X1 - o / 2):
        bar(h, (x, y, ZB + .0012), (x, y, ZT - .0012), o, .160)
    bar(h, (X0 + o * .7, y, ZT - o / 2), (X1 - o * .7, y, ZT - o / 2), o, .163)
    bar(h, (X0 + o * .7, y, ZB + .034), (X1 - o * .7, y, ZB + .034), .068, .157)
    h.box((X1 - X0 - .06, .030, .010), ((X0 + X1) / 2, .150, ZB + .005), bevel=.002, cuts=.2)
    # coupled centre post: two bars and a cover strip with bolts
    bar(h, (COLS[2], y, ZB + .02), (COLS[2], y, ZT - .02), .094, .148, step=.012, lip=.012)
    h.box((.030, .0045, ZT - ZB - .10), (COLS[2], .1465, (ZB + ZT) / 2), bevel=.0012, cuts=.25)
    h.use(kind=PIN)
    for i in range(7):
        h.screw((COLS[2], .1440, ZB + .13 + i * (ZT - ZB - .26) / 6), (0, -1, 0), .0065, .0040, "hex")
    h.use(kind=PAINT)
    for x in (COLS[1], COLS[3]):
        bar(h, (x, y, ZB + .05), (x, y, ZT - .04), .046, .166)
    for z, w, f in ((ROWS[1], .046, .1645), (ROWS[2], .056, .160)):
        for a, b in ((X0 + o * .6, COLS[2] - .03), (COLS[2] + .03, X1 - o * .6)):
            bar(h, (a, y, z), (b, y, z), w, f)
    # joints: small welded gussets / pins where muntins cross
    h.use(kind=PIN)
    for x in (COLS[1], COLS[3]):
        for z in ROWS[1:3]:
            h.screw((x, .1595 if z == ROWS[2] else .1640, z), (0, -1, 0), .0045, .0022, "dome", 12)
    # frame fixings into the reveal: countersunk screws in the outer bars, one missing (empty hole)
    for x, d in ((X0 + .012, 1), (X1 - .012, -1)):
        for i in range(5):
            z = ZB + .16 + i * (ZT - ZB - .32) / 4
            if (i, d) == (3, 1):
                h.lathe([(.0052, .0004), (.0030, -.0002), (0, -.0010)][::-1], align((x, .1598, z), (0, -1, 0)), 14)
                continue
            h.lathe([(.0066, 0), (.0062, .0009), (.0052, .0012)], align((x, .1600, z), (0, -1, 0)), 16)
            h.screw((x, .1594, z), (0, -1, 0), .0052, .0016, "slot", 14)
    for i in range(6):
        h.screw((X0 + .22 + i * (X1 - X0 - .44) / 5, .1624, ZT - .012), (0, -1, 0), .0052, .0018, "slot", 14)
    # perished sealant between frame and plaster: lumpy, torn, missing in places
    h.use(kind=SILIC, scale=.8)
    for e, (p, q, up) in enumerate((((X0, ZB + .012), (X0, ZT), (1, 0, 0)), ((X1, ZT), (X1, ZB + .012), (-1, 0, 0)), ((X0, ZT), (X1, ZT), (0, 0, -1)))):
        P_, Q_ = Vector((p[0], .1605, p[1])), Vector((q[0], .1605, q[1]))
        L_ = (Q_ - P_).length
        n = round(L_ / .012)
        g = lambda t, e=e, L_=L_: max(.05, 1 + .45 * mnoise.noise(Vector((t * L_ * 34, e * 9, 0))) + .3 * mnoise.noise(Vector((t * L_ * 90, e, 4))) - 1.2 * smooth((mnoise.noise(Vector((t * L_ * 4.5, e * 5, 7))) - .30) / .05))
        h.sweep([(-.001, -.002), (.0085, -.001), (.0076, .0026), (.0046, .0058), (.0010, .0078), (-.001, .0080)], [P_.lerp(Q_, k / n) for k in range(n + 1)], up=up, sfun=g, caps=True, maxlen=.7)
    # putty fillets round every light, cracked and partly gone
    h.use(kind=PUTTY, scale=.8)
    hw = {0: o, 1: .023, 2: .047, 3: .023, 4: o}
    hz = {0: .068, 1: .023, 2: .028, 3: o}
    for i in range(4):
        for j in range(3):
            a0, a1 = COLS[i] + hw[i], COLS[i + 1] - hw[i + 1]
            b0, b1 = ROWS[j] + hz[j], ROWS[j + 1] - hz[j + 1]
            for e, (p, q, up) in enumerate((((a0, b0), (a1, b0), (0, 0, 1)), ((a1, b0), (a1, b1), (-1, 0, 0)), ((a1, b1), (a0, b1), (0, 0, -1)), ((a0, b1), (a0, b0), (1, 0, 0)))):
                P_, Q_ = Vector((p[0], y - .0032, p[1])), Vector((q[0], y - .0032, q[1]))
                n = max(4, round((Q_ - P_).length / .022))
                sd = i * 7 + j * 31 + e * 3
                f = lambda t, sd=sd, L=(Q_ - P_).length: max(.04, 1.0 + .5 * mnoise.noise(Vector((t * L * 28, sd, 0))) - 1.1 * smooth((mnoise.noise(Vector((t * L * 6, sd, 5))) - .28) / .06))
                s = 1
                h.sweep([(0, 0), (.0070 * s, 0), (.0062, .0030), (.0030, .0072), (0, .0085)][::1], [P_.lerp(Q_, k / n) for k in range(n + 1)], up=up, sfun=f, caps=True, maxlen=.7)
    # opening light top right of the post: second frame, butt hinges, stay with peg, cockspur latch
    h.use(kind=PAINT, scale=1.0)
    x0, x1, z0, z1 = COLS[2] + .050, COLS[3] - .020, ROWS[2] + .030, ZT - .060
    cs = [(x0 + .026, z0 + .026), (x1 - .026, z0 + .026), (x1 - .026, z1 - .026), (x0 + .026, z1 - .026)]
    F = Matrix(((1, 0, 0, 0), (0, 0, -1, .1665), (0, 1, 0, 0), (0, 0, 0, 1)))
    from door import mitre
    mitre(h, cs, [(.024, -.006), (.0245, .0075), (.0225, .0100), (.0060, .0100), (.0040, .0085), (.0040, .0010), (.0005, -.0005), (0, -.0060)], F)
    for x in (x0 + .09, x1 - .09):
        for k in range(3):
            h.lathe([(0, 0), (.0062, 0), (.0070, .0008), (.0070, .0212), (.0062, .022), (0, .022)], align((x - .034 + k * .0225, .1500, z1 + .001), (1, 0, 0)), 14)
        h.box((.066, .003, .030), (x, .1560, z1 - .014), bevel=.0008)
    h.use(kind=BRASS)
    xc = (x0 + x1) / 2
    h.box((.030, .005, .060), (xc, .1545, z0 + .014), bevel=.0012)                                                          # latch plate
    h.lathe([(.0095, 0), (.0100, .004), (.0080, .010), (.0060, .014)], align((xc, .152, z0 + .024), (0, -1, 0)), 18)
    h.tube([(xc, .1400, z0 + .024), (xc, .1330, z0 + .020), (xc + .006, .1270, z0 - .020), (xc + .008, .1250, z0 - .075)], .0058, rad=.012, seg=12, squash=.75, endround=.003)
    h.box((.0065, .030, .012), (xc - .001, .147, z0 + .024), bevel=.0015)
    h.box((.250, .0040, .013), (xc - .130, .1490, z0 - .004), (0, 1.5, 0), bevel=.001)                                       # stay arm
    for k in range(5):
        h.lathe([(.0021, 0), (.0036, 0), (.0036, .0006), (.0021, .0006)], align((xc - .030 - k * .045, .1470, z0 - .0045 - k * .0012), (0, -1, 0)), 12)
    h.lathe([(0, 0), (.0036, 0), (.0036, .010), (.0026, .012), (0, .0122)], T(xc - .165, .1475, z0 - .010), 12)


def steel_tex(cs):
    c = cs[ST]
    k = (c.kind == PAINT).astype("f4") + (c.kind == PIN)
    wet = ht.ss(c.z, 1.35, .96)                           # sill rail rusts most
    c.edge = np.clip(c.edge + .012 * wet, 0, 1)
    v, lv, _ = ht.painted(c, k, "ws", "#4b4a41", "#76786a", "#5f3625", 1.25, 1.1, .36, 1.1, chip_f=30, orange=1.6)
    n1, n2 = c.noise(36, "w1", 5), c.noise(150, "w2", 4)
    # blistered paint, rust breaking out along the lower rails and at joints
    hor = ht.ss(c.up, .3, .8) + ht.ss(1 - c.ao, .15, .6) * .6
    m = ht.ss(n1 * .62 + n2 * .22 + wet * .13 + hor * .10 + c.edge * .5, .66, .72) * k
    b = ht.ss(n1 * .62 + n2 * .22 + wet * .13 + hor * .10, .56, .66) * k
    c.h += b * .20
    c.tint(b * .6, (.66, .52, .40))
    ht.rust(c, m, "wr", dh=.2)
    ht.runs(c, k, ht.ss(1 - c.ao, .3, .6) * ht.ss(n2, .5, .62), "wrn", .12, (.50, .32, .20), .8)
    # condensation film and droplets on the lower bars
    _, cr, f1 = c.cells(.0062, "dr", sel=(c.z < 1.6) & (c.y < .185))
    d = (cr ** 2.4) * .0026
    dr = (1 - ht.ss(f1, d * .75, d)) * ht.ss(cr, .35, .5) * ht.ss(c.noise(9, "dw", 3) + wet * .3, .5, .62)
    c.h += dr * .5
    c.lay(dr, rough=.05)
    c.metal *= 1 - dr
    c.lay(k * wet * ht.ss(c.noise(14, "wf", 4), .42, .6) * (1 - m * .6), rough=.16)
    p = (c.kind == PUTTY).astype("f4")
    e, _, _ = c.cells(.011, "pc", .7, sel=p > 0)
    n = c.noise(120, "pt", 4)
    c.lay(p, ht.srgb("#6c6455")[None] * (.5 + .7 * n[:, None]), .82, 0)
    c.lay(p * (1 - ht.ss(e, .0002, .0009)), ht.srgb("#1a1612"), .9, 0, -.4)
    c.h += p * (n - .5) * .5
    c.lay(p * ht.ss(c.noise(20, "pm", 4), .52, .7) * .8, ht.srgb("#23221b"), .7)      # mould
    q = (c.kind == SILIC).astype("f4")
    c.lay(q, ht.srgb("#7d7767")[None] * (.55 + .5 * n1 + .2 * n2)[:, None], .55 + .2 * n2, 0)
    c.lay(q * ht.ss(c.noise(26, "sm", 4) + wet * .2, .48, .66) * .85, ht.srgb("#1e1f18"), .75)           # black mould
    c.h += q * (c.noise(300, "sl", 3) - .5) * .5
    b = (c.kind == BRASS).astype("f4")
    c.lay(b, ht.srgb("#7d6a45")[None] * (.5 + .7 * n1[:, None]), .36 + .3 * n2, .9)
    ht.rust(c, b * ht.ss(n1 + (1 - c.ao) * .4, .58, .75), "wb", dh=.04)
    ht.dust(c, 1 - wet * .8, .5, "wd", "#57503f")
    c.save("T_Hero_WindowSteel")


# ------------------------------------------------------------------ sill
SX, SL_ = X0 - .05, X1 - X0 + .10
YF, YB = -.070, .170


def relief(x, y):
    """Top surface offset (m): worn hollows, trowel waves; the low parts hold water."""
    a = mnoise.noise(Vector((x * 1.7, y * 5, 3))) * .0022 + mnoise.noise(Vector((x * 6, y * 9, 8))) * .0013
    f = smooth((y - YF) / .03)
    return a * f - .0010


def sill(h):
    h.use(kind=1, slot=SI)
    R_ = .009
    H = .056
    # profile from the back over the top, round the nose, drip groove, underside
    prof = [(YB, 0)]
    m = 16
    prof += [(YB + (YF + R_ - YB) * i / m, 0) for i in range(1, m + 1)]
    prof += [(YF + R_ - R_ * math.sin(a), -R_ + R_ * math.cos(a)) for a in [math.pi / 2 * i / 5 for i in range(1, 6)]]
    prof += [(YF, -.020), (YF + .0004, -.032), (YF, -H + .006), (YF + .002, -H + .0015), (YF + .006, -H), (YF + .016, -H), (YF + .018, -H + .006), (YF + .024, -H + .006), (YF + .026, -H), (.0, -H), (.02, -H)]
    nx = 135
    half = nx // 2 + 1
    dl = [0]
    for a, b in zip(prof, prof[1:]):
        dl.append(dl[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
    verts = []
    for i in range(nx + 1):
        x = SX + SL_ * i / nx
        for j, (y, z) in enumerate(prof):
            top = j <= m
            dz = relief(x, y) if top else 0
            nose = math.exp(-((j - m - 3) / 3.5) ** 2)
            # knocked-off bites along the nose
            bite = smooth((mnoise.noise(Vector((x * 11, 2, 7))) + .35 * mnoise.noise(Vector((x * 37, 5, 1))) - .34) / .14) * nose
            dy = bite * .010 + (.0011 * mnoise.noise(Vector((x * 14, z * 60, 5))) if j > m else 0)
            verts.append(Vector((x, y + dy, ZB - .0014 + z + dz - bite * .0065 * (1 if j <= m + 5 else -.2))))
    M = len(prof)
    F, U, C = [], [], []
    ch = [h.chart(), h.chart()]
    for i in range(nx):
        for j in range(M - 1):
            F.append((i * M + j, i * M + j + 1, (i + 1) * M + j + 1, (i + 1) * M + j))
            U.append([(dl[j], SL_ * i / nx), (dl[j + 1], SL_ * i / nx), (dl[j + 1], SL_ * (i + 1) / nx), (dl[j], SL_ * (i + 1) / nx)])
            C.append(ch[0 if i < half else 1])
    c2 = [h.chart(), h.chart()]
    for e, i in ((0, 0), (1, nx)):
        f = [i * M + j for j in range(M)]
        f = f if e == 0 else f[::-1]
        F.append(tuple(f))
        U.append([(verts[q].y * (-1 if e == 0 else 1), verts[q].z) for q in f])
        C.append(c2[e])
    h.add(verts, F, U, C)


def sill_tex(cs):
    c = cs[SI]
    one = np.ones(len(c.x), "f4")
    n1, n2, n3 = c.noise(5, "s1", 5), c.noise(30, "s2", 5), c.noise(170, "s3", 4)
    top = ht.ss(c.up, .55, .9)
    conc = ht.srgb("#5c5347")[None] * (.55 + .5 * n2 + .35 * n3)[:, None]
    ag, cv, f1 = c.cells(.0075, "ag", .5)
    conc = conc * (.75 + .5 * cv[:, None])
    c.lay(one, conc, .80, 0)
    c.h += (n3 - .5) * .35 + (n2 - .5) * .5
    # surviving paint film: islands with curled, thick edges and blisters
    f = n1 * .30 + n2 * .45 + n3 * .14 + (1 - c.edge * 5) * .10 - top * .03
    film = ht.ss(f, .50, .512)
    lip = film * (1 - ht.ss(f, .512, .56))
    paint = ht.srgb("#8a8068")[None] * (.62 + .55 * c.noise(9, "sp", 4) + .12 * n3)[:, None]
    c.lay(film, paint, .46, 0, .55)
    c.h += lip * .55
    bl = ht.ss(c.noise(24, "bl", 3), .60, .76) * film
    c.h += bl * 1.3
    crk, _, _ = c.cells(.021, "sc", 1.8)
    ck = (1 - ht.ss(crk, .0002, .0010)) * film * ht.ss(n2 * .6 + n1 * .4, .42, .6) * (.12 + .88 * top) * ht.ss(c.noise(15, "ckm", 3), .36, .56)
    c.lay(ck, ht.srgb("#241d15"), .85, 0, -.5)
    c.tint((1 - ht.ss(np.abs(f - .506), 0, .02)) * .8, (.45, .40, .33))
    # silt, mould, rust weeping from the frame along the back
    c.tint(ht.ss(c.noise(13, "si", 5), .48, .70) * .75, (.42, .37, .29))
    back = ht.ss(c.y, .10, .165) * top
    c.tint(back * (.4 + .8 * n2) * .9, (.52, .32, .18))
    c.lay(back * ht.ss(n2 * .5 + n3 * .5, .52, .66) * .8, ht.RUST_M, .8)
    c.lay(ht.ss(c.noise(60, "mo", 4) * .6 + n1 * .4, .60, .74) * .8, ht.srgb("#191a12"), .75)
    # front face: dirt runs from the lip
    face = ht.ss(-c.N[:, 1], .5, .9)
    ht.runs(c, face, ht.ss(c.z, ZB - .014, ZB - .010) * ht.ss(c.noise(45, "fr", 3), .45, .58), "srn", .05, (.34, .27, .20), .95)
    # ---- standing water: everything below the level is flat, dark and mirror smooth
    H_ = np.array([relief(x, y) for x, y in zip(np.linspace(SX, SX + SL_, 1200).repeat(110), np.tile(np.linspace(YF, YB, 110), 1200))], "f4").reshape(1200, 110)
    g = ht.ndi.map_coordinates(H_, [(c.x - SX) / SL_ * 1199, (c.y - YF) / (YB - YF) * 109], order=1, mode="nearest") * 1000            # mm
    hh = g + (c.h - c.soft(c.h, 40)) * .9 + (n2 - .5) * 1.0
    lvl = -1.05
    w = (1 - ht.ss(hh, lvl - .06, lvl + .10)) * top * ht.ss(c.y, YF + .008, YF + .020)
    damp = (1 - ht.ss(hh, lvl, lvl + 1.5)) * top
    c.tint(damp * .85, (.42, .40, .38))
    c.lay(damp * .8, rough=.22)
    c.lay(w, rough=.035)
    c.tint(w * .6, (.60, .62, .62))
    flat = c.soft(c.h, 24)
    c.h = c.h * (1 - w) + (flat * .02 + ht.ss(hh, lvl - .5, lvl) * .22 + (c.noise(26, "rip", 2) - .5) * .10) * w                       # meniscus and faint ripple
    # splash beads outside the puddles
    for sz, sd in ((.0105, "d1"), (.0050, "d2")):
        _, cr, f1 = c.cells(sz, sd, sel=top > .3)
        r = sz * .34 * (.35 + .65 * cr)
        q = np.clip(1 - (f1 / r) ** 2, 0, 1)
        on = (cr > .38) * (1 - w) * top * ht.ss(c.noise(8, sd, 3) + ht.ss(c.y, 0, .16) * .25, .48, .60)
        c.h += np.sqrt(q) * r * 1000 * .42 * on
        c.lay((q > .02) * on, rough=.04)
        c.tint((q > .02) * on * .5, (.6, .6, .6))
    c.save("T_Hero_Sill", nstrength=.9)


STEEL = Prop("SM_Hos_WindowSteel_260", steel, steel_tex, {ST: surf("T_Hero_WindowSteel")}, {ST: 2048}, long=.06)
SILL = Prop("SM_Hos_Sill_260", sill, sill_tex, {SI: surf("T_Hero_Sill", "Concrete", MacroStrength=.03, DetailStrength=0.0)}, {SI: 2048}, long=.06, edge_r=.004)

if __name__ == "__main__":
    N_ = ["SM_Hos_WindowSteel_260", "SM_Hos_Sill_260", "SM_Hos_WindowGlass_260"]

    def night(o):
        """Moon through the opening plus a dim cold sky card; corridor bounce from the right."""
        bs.world((.03, .045, .085), 1.0)
        s = bpy.data.lights.new("moon", 'SUN')
        s.energy, s.color, s.angle = 3.2, (.55, .72, 1), .012
        l = bpy.data.objects.new("moon", s)
        bpy.context.scene.collection.objects.link(l)
        l.matrix_world = _aim((2.6, 3.0, 4.0), (1.2, 0, .9))
        area((1.8, 2.2, 1.9), (1.8, 0, 1.6), 3.4, 26, (.45, .62, 1), size_y=2.2)
        area((3.6, -2.4, 1.4), (1.8, 0, 1.2), 1.0, 14, (1, .85, .62))

    def neutral():
        stage(N_[:2], None, (1200, 900), ((-.1, -2.6, 1.95), (1.8, .1, 1.72)), out="win_neutral.png", fov=52, floor=False)

    def ref():
        stage(N_, None, (900, 900), ((-.05, -1.55, 1.62), (1.66, .1, 1.56)), "ref", 66, out="win_ref.png", floor=False, setup=night, exposure=.5)
        side_by_side("REF1_corridor_207.png", (0, 40, 500, 560), "win_ref.png", "hero_window.png")

    def sillclose():
        stage(N_, None, (1200, 800), ((.55, -.62, 1.38), (1.35, .06, .95)), "ref", 50, out="win_sill.png", floor=False, setup=night, exposure=.7)
    a = sys.argv[1:]
    who = [STEEL, SILL]
    if a and a[0] in ("steel", "sill"):
        who = [STEEL if a[0] == "steel" else SILL]
        a = a[1:]
    look = dict(neutral=neutral, ref=ref, sillclose=sillclose)
    for p in who:
        for s in ([s for s in a if s not in look] or ([] if a else ["geo", "bake", "tex", "export"])):
            getattr(p, s)()
    for s in a:
        if s in look:
            look[s]()
