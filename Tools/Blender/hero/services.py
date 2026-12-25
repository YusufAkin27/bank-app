"""Ceiling and wall services of REF1: fluorescent batten, loose flex, emergency lamp, conduit with rotary switch, ceiling pipes,
conduit run, wooden bump rails.     python3 services.py [fluoro cable lamp switch pipes rail tube] [geo bake tex export] [look ...]"""
from heroprop import *
from heroprop import _aim

FX, SV, RL, TB = "MI_Hero_Fixture", "MI_Hero_Services", "MI_Hero_Rail", "MI_Hero_Tube"
SHEET, WHITE, BAKE_, STEEL, COPPER, FLEX, PIPE, PIPEG, PIPER, WOOD, BOXM = range(1, 12)


def fluoro(h):
    """Pressed trough, ballast spine, spring lamp holders, two tubes; hangs 11 cm, tubes along X."""
    L = 1.12
    h.use(kind=SHEET, slot=FX, scale=1.0)
    # thin-walled trough (y, z)
    out = [(-.1005, -.1040), (-.1020, -.1000), (-.1010, -.0940), (-.0900, -.0330), (-.0870, -.0262), (-.0800, -.0235)]
    out = out + [(-y, z) for y, z in out[::-1]]
    inn = [(.0985, -.1030), (.0995, -.0995), (.0880, -.0350), (.0850, -.0290), (.0790, -.0262)]
    inn = inn + [(-y, z) for y, z in inn[::-1]]
    def bow(x):
        return .0016 * mnoise.noise(Vector((x * 3, 1, 1)))
    xs = [-L / 2 + L * i / 14 for i in range(15)]
    for prof, k in ((out, SHEET), (inn, WHITE)):
        h.use(kind=k)
        dl = [0]
        for a, b in zip(prof, prof[1:]):
            dl.append(dl[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        m = len(prof)
        verts = [Vector((x, y + (bow(x) if abs(y) > .09 else 0), z + (bow(x + 5) * (1 if y > 0 else 2.2) if z < -.09 else 0))) for x in xs for y, z in prof]
        F, U = [], []
        ch = h.chart()
        for i in range(len(xs) - 1):
            for j in range(m - 1):
                q = (i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j)
                F.append(q)
                U.append([(dl[v % m], xs[v // m]) for v in q])
        # profile runs left-top-right: outside faces up; flip when needed
        n = (verts[F[0][1]] - verts[F[0][0]]).cross(verts[F[0][3]] - verts[F[0][0]])
        want = Vector((0, -1, 0)) if k == SHEET else Vector((0, -1, 0))
        if n.dot(want) < 0:
            F, U = [f[::-1] for f in F], [[(-a, b) for a, b in u[::-1]] for u in U]
        h.add(verts, F, U, [ch] * len(F))
    h.use(kind=SHEET)
    for s in (-1, 1):                                   # folded end caps
        h.poly([(-.0905, -.0330), (-.0870, -.0250), (-.0800, -.0225), (.0800, -.0225), (.0870, -.0250), (.0905, -.0330), (.1025, -.1000), (.1010, -.1050), (-.1010, -.1050), (-.1025, -.1000)][::-1],
               .0070, Matrix(((0, 0, 1, s * L / 2 - (.0062 if s < 0 else .0008)), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), bevel=.0018)
        for y in (-.070, .070):
            h.use(kind=STEEL)
            h.screw((s * (L / 2 + .0062), y, -.048), (s, 0, 0), .0042, .002, "slot", 12)
            h.use(kind=SHEET)
    h.use(kind=WHITE)
    h.box((L - .012, .056, .0200), (0, 0, -.0365), bevel=.003, cuts=.3)                                        # ballast spine
    h.use(kind=STEEL)
    for x in (-.30, .02, .31):
        h.screw((x, 0, -.0466), (0, 0, -1), .0055, .0028, "slot", 12)
    # suspension: rods with plates, back box with glands
    for x in (-.35, .35):
        h.lathe([(.0045, -.0240), (.0045, 0)], T(x, 0, 0), 10)
        h.lathe([(.0045, -.0030), (.0210, -.0025), (.0225, -.0008), (.0225, 0)], T(x, 0, 0), 22)
        h.lathe([(.0045, -.0235), (.0095, -.0235), (.0095, -.0170), (.0045, -.0170)], T(x, 0, 0), 6)
    h.use(kind=SHEET)
    h.box((.090, .060, .0225), (-.13, 0, -.0118), bevel=.003)
    h.use(kind=BAKE_)
    # holders, starters
    for s in (-1, 1):
        for y in (-.046, .046):
            h.box((.0150, .0270, .0560), (s * (L / 2 - .0150), y, -.0655), bevel=.0045, seg=3)
            h.lathe([(.0135, 0), (.0145, .0015), (.0145, .0060), (.0125, .0080)], align((s * (L / 2 - .0230), y, -.0790), (-s, 0, 0)), 20)
    h.lathe([(0, -.0820), (.0085, -.0815), (.0100, -.0790), (.0100, -.0465)][::1], T(.18, .0, 0), 18)
    # one holder has let go: its cover hangs on the wires, twisted flex in the trough
    h.use(kind=FLEX, scale=.8)
    for k, dy in enumerate((-.0035, .0035)):
        pts = [(-.13 + .002 * k, dy, -.0465), (-.10, dy * 1.5 + .012, -.052 - .003 * k), (.00, .029 + dy, -.050), (.17, .031 - dy, -.0525 + .002 * k), (.36, .028 + dy, -.050), (.50, .036 + dy, -.054 + .001 * k), (L / 2 - .022, .044 + dy, -.050)]
        h.tube(pts, .0017, rad=.05, seg=7, caps=False)
    pts = [(-.13, -.004, -.0465), (-.18, -.020, -.055), (-.30, -.026, -.0505), (-.44, -.030, -.0530), (-L / 2 + .024, -.044, -.052)]
    h.tube(pts, .0017, rad=.05, seg=7, caps=False)
    # tubes: glass on its own slot with a black-ended glow map, metal caps and pins on the atlas
    h.tile.add(TB)
    gl = L - .092
    for y in (-.046, .046):
        h.use(kind=0, slot=TB, scale=1.0)
        r, seg = .0130, 18
        xs2 = [-gl / 2 + gl * t for t in (0, .02, .04, .07, .11, .18, .5, .82, .89, .93, .96, .98, 1)]
        verts = [Vector((x, y + r * math.cos(2 * math.pi * i / seg), -.0790 + r * math.sin(2 * math.pi * i / seg))) for x in xs2 for i in range(seg)]
        F, U = [], []
        for k in range(len(xs2) - 1):
            for i in range(seg):
                j = (i + 1) % seg
                q = (k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i)
                F.append(q)
                v0, v1 = (xs2[k] + gl / 2) / gl, (xs2[k + 1] + gl / 2) / gl
                U.append([(i / seg, v0), ((i + 1) / seg, v0), ((i + 1) / seg, v1), (i / seg, v1)])
        h.add(verts, F, U, [h.chart()] * len(F))
        h.use(kind=STEEL, slot=FX)
        for s in (-1, 1):
            h.lathe([(.0130, -.0010), (.0136, 0), (.0136, .0110), (.0120, .0128), (.0030, .0130)], align((s * gl / 2, y, -.0790), (s, 0, 0)), 18)


def tube_tex():
    """Glow map: greenish-white middle, orange-brown to black ends with the grey cathode ring; U wraps."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hospital"))
    import texcore as tc
    H, W = 1024, 128
    v = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    d = np.minimum(v, 1 - v) * 1.028                      # metres from the nearer cap
    n = tc.fbm((H, W), "tb", 2, None, 1.6, ay=.3)
    a = tc.ss(d + (n - .5) * .030, .010, .105) ** 1.6
    ring = np.exp(-((d - .030) / .006) ** 2) * .12
    col = tc.lerp(tc.srgb("#c98f3c"), tc.srgb("#ffffff"), tc.ss(d, .03, .16)) * (a * (1 - ring) + .012)[..., None]
    tc.save_e("T_Hero_Tube", col)
    bc = tc.lerp(tc.srgb("#1a120c"), tc.srgb("#d9dccb"), np.clip(a * 1.2, 0, 1))
    dirt = tc.fbm((H, W), "td", 3, None, 1.8)
    tc.save_bc("T_Hero_Tube", bc * (.6 + .4 * dirt)[..., None])
    write_mats({TB: {"master": "M_Emissive", "textures": {"BC": "T_Hero_Tube_BC", "E": "T_Hero_Tube_E"}, "circuit": "Ward", "surface": "Glass",
                     "scalars": {"Tiling": 1, "RoughnessScale": 1, "NormalStrength": 1, "EmissiveStrength": 170, "Roughness": .22}, "vectors": {"Tint": [.86, 1.0, .34]}}})


def fixture_tex(cs):
    c = cs[FX]
    K = lambda *k: np.isin(c.kind, k).astype("f4")
    ht.painted(c, K(SHEET), "fx", "#77785f", "#5c6352", "#4d3324", 1.1, 1.0, .40, .5, chip_f=44, bias=-.14)
    w = K(WHITE)
    n1, n2 = c.noise(12, "f1", 4), c.noise(80, "f2", 4)
    ht.painted(c, w, "fw", "#c9c4ae", "#a49d84", "#6b4a35", .7, .8, .30, .2, chip_f=40)
    c.tint(w * ht.ss(np.abs(c.x), .36, .56) * (.4 + .6 * n1), (.58, .45, .30))          # heat browning at the ends
    c.tint(w * ht.ss(n1 * .7 + n2 * .3, .5, .7) * .5, (.55, .48, .36))
    lip = ht.ss(c.z, -.088, -.102) * K(SHEET, WHITE)
    ht.rust(c, ht.ss(lip * .22 + n2 * .5 + n1 * .3 + c.edge * .5, .75, .81) * K(SHEET, WHITE), "fr")
    b = K(BAKE_)
    c.lay(b, ht.srgb("#b8ab86")[None] * (.6 + .5 * n1[:, None]), .38 + .2 * n2, 0)
    c.tint(b * ht.ss(1 - c.ao, .1, .5), (.4, .32, .22))
    f = K(FLEX)
    c.lay(f, ht.srgb("#8d8362")[None] * (.6 + .6 * n2[:, None]), .6, 0)
    s = K(STEEL)
    ht.chrome(c, s, "fs", 1.2, .6)
    # dead flies and dust in the trough
    _, cr, f1 = c.cells(.017, "fly", sel=(w > 0) & (c.up < -.4))
    c.lay(w * (1 - ht.ss(f1, .0012, .0020)) * (cr > .72), ht.srgb("#17120d"), .9, 0, .1)
    ht.dust(c, np.ones(len(n1)), .9, "fd", "#5a5343")
    c.save("T_Hero_Fixture")


def cable(h):
    """Torn flex: leaves the batten, hangs in one bow and is caught on a clip 0.85 m away; origin = first end at the ceiling."""
    pts = []
    w, d = .85, .73
    for i in range(41):
        t = i / 40
        s = 4 * t * (1 - t)
        pts.append((w * t + .024 * math.sin(t * 8.5) * s, .045 * math.sin(t * 3.1) + .012 * math.sin(t * 13), -.092 * (1 - t) - d * s ** .92 * (1.10 - .24 * t) - .018 * t))
    h.use(kind=FLEX, slot=SV)
    h.tube(pts, .0043, seg=10, maxlen=.4, up=(0, 1, 0))
    h.use(kind=COPPER, scale=2)
    e = Vector(pts[0])
    for k in range(3):                                    # bared cores at the lamp end
        a = k * 2.1
        h.tube([e + Vector((.0012 * math.cos(a), .0012 * math.sin(a), -.002)), e + Vector((.003 * math.cos(a), .003 * math.sin(a), .010)), e + Vector((.009 * math.cos(a), .009 * math.sin(a), .020 + .004 * k))], .0011, seg=6, endround=.0004)
    h.use(kind=STEEL, scale=1)
    q = Vector(pts[-1])
    h.tube([q + Vector((-.012, 0, .017)), q + Vector((-.0065, 0, .003)), q + Vector((0, 0, -.0060)), q + Vector((.0065, 0, .003)), q + Vector((.012, 0, .017))], .0013, rad=.004, seg=8, squash=2, up=(0, 1, 0))
    h.box((.030, .010, .0018), tuple(q + Vector((0, 0, .0172))), bevel=.0005)
    h.screw(q + Vector((.0105, 0, .0163)), (0, 0, -1), .0030, .0016, "slot", 10)


def lamp(h):
    """Red bulkhead lamp: cast base, ribbed lens, wire guard, gland. Pivot on the wall plane, front = -Y."""
    h.use(kind=BOXM, slot=SV)
    from door import rrect
    W = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    h.poly(rrect(.232, .106, .030, 6), .030, W, bevel=.005, seg=3)
    h.poly(rrect(.218, .092, .026, 6), .010, W @ T(0, 0, .028), bevel=.003)
    for s in (-1, 1):
        h.poly(rrect(.026, .030, .008, 4), .012, W @ T(s * .1070, 0, .001), bevel=.003)
        h.use(kind=STEEL)
        h.screw((s * .1115, -.0135, 0), (0, -1, 0), .0045, .0024, "slot", 12)
        h.use(kind=BOXM)
    # lens: moulded glass with horizontal ribs
    RLN = "MI_Hos_RedLens"
    h.tile.add(RLN)
    h.use(kind=0, slot=RLN)
    a, b, hh = .0935, .0345, .046
    def lens(u, v):
        t, p = (u * 2 - 1), (v * 2 - 1)
        e = (1 - abs(t) ** 4.0) ** .5 * (1 - abs(p) ** 3.2) ** .5
        return Vector((a * t, -.036 - hh * .92 * e - .0012 * math.cos(p * 22) * e, b * p))
    h.sheet(lens, 36, 24, 2 * a, 2 * b)
    h.use(kind=STEEL, slot=SV)
    for x in (-.060, 0, .060):
        h.tube([(x, -.036, .0440), (x, -.084, .0360), (x, -.0868, .0), (x, -.084, -.0360), (x, -.036, -.0440)], .0021, rad=.012, seg=8)
    for z in (-.018, .018):
        h.tube([(-.1020, -.036, z), (-.0900, -.080, z), (0, -.0885, z), (.0900, -.080, z), (.1020, -.036, z)], .0021, rad=.016, seg=8)
    h.use(kind=BOXM)
    h.lathe([(.0130, 0), (.0130, .012), (.0110, .014), (.0085, .022)], T(.085, -.018, .050), 6)
    h.use(kind=PIPEG)
    h.tube([(.085, -.018, .066), (.085, -.018, .160)], .0062, seg=12, caps=False)


def switch(h):
    """Conduit from the ceiling to a cast box with a rotary switch (box centre z = 1.38). Pivot on the wall face at the floor."""
    from door import rrect
    h.use(kind=PIPE, slot=SV)
    pts = [(0, -.0185, 3.10), (.0012, -.0185, 2.55), (-.0008, -.0185, 1.95), (0, -.0185, 1.455)]
    h.tube(pts, .0095, rad=1.2, seg=16, caps=False)
    h.lathe([(.0095, -.020), (.0125, -.020), (.0132, -.018), (.0132, .018), (.0125, .020), (.0095, .020)], T(-.0004, -.0185, 2.06), 18)
    h.use(kind=STEEL)
    for z in (2.86, 1.72):
        h.tube([(-.026, -.0012, z), (-.0135, -.0014, z), (-.0105, -.0150, z), (0, -.0296, z), (.0105, -.0150, z), (.0135, -.0014, z), (.026, -.0012, z)], .0012, rad=.006, seg=10, squash=6.2, up=(0, 0, 1))
        for s in (-1, 1):
            h.screw((s * .0205, -.0024, z), (0, -1, 0), .0033, .0018, "slot", 10)
    W = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 1.38), (0, 0, 0, 1)))
    h.use(kind=BOXM)
    h.poly(rrect(.088, .118, .008, 4), .036, W, bevel=.003)
    h.poly(rrect(.092, .122, .009, 4), .0060, W @ T(0, 0, .036), bevel=.0022, seg=3)
    h.lathe([(.0125, 0), (.0125, .012), (.0105, .0150), (.0098, .020)], T(0, -.0185, 1.437), 6)
    h.use(kind=STEEL)
    for x, z in ((-.036, .050), (.036, .050), (.036, -.050)):         # the fourth screw is gone
        h.screw((x, -.0420, 1.38 + z), (0, -1, 0), .0038, .0020, "slot", 12)
    h.use(kind=BAKE_, scale=1.6)
    h.lathe([(.0240, 0), (.0250, .0010), (.0240, .0045), (.0170, .0062), (.0125, .0068), (0, .0068)], align((0, -.0418, 1.384), (0, -1, 0)), 32)
    h.box((.0092, .0170, .0330), (0, -.0555, 1.384), (0, 22, 0), bevel=.0034, seg=3, taper=(.82, 1))
    h.use(scale=1)


def pipes(h):
    """Three ceiling pipes on hangers (4 m module along +X, y from the wall) and the single conduit run, moved 1 m aside for the bake."""
    rng = h.rng
    p0 = h.part
    for y, z, r, k in ((.075, -.085, .0200, PIPE), (.135, -.075, .0120, PIPEG), (.190, -.080, .0160, PIPER)):
        h.use(kind=k, slot=SV)
        pts = [(4.0 * i / 10, y + (rng.uniform(-.003, .003) if 0 < i < 10 else 0), z + (rng.uniform(-.005, .003) if 0 < i < 10 else 0)) for i in range(11)]
        h.tube(pts, r, seg=16, caps=False, maxlen=.52)
        h.lathe([(r, -.026), (r + .0045, -.026), (r + .0055, -.023), (r + .0055, .023), (r + .0045, .026), (r, .026)], align((1.08, y, z), (1, 0, 0)), 18)
        h.use(kind=STEEL)
        for x in (.50, 2.30, 3.50):
            h.tube([(x, y + (r + .001) * math.cos(a), z + (r + .001) * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(20)]], .0014, closed=True, seg=8, squash=6, up=(1, 0, 0))
            h.lathe([(.0036, 0), (.0036, -z - r - .001)], T(x, y, z + r + .001), 8)
            h.lathe([(.0036, .0), (.0080, .0), (.0080, .0065), (.0036, .0065)], T(x, y, z + r + .003), 6)
            h.lathe([(.0036, -.0045), (.0150, -.0035), (.0165, 0)], T(x, y, 0), 16)
    h.tag("pipes", p0)
    p0 = h.part
    h.use(kind=PIPEG)
    pts = [(4.0 * i / 8, 1.0 + (rng.uniform(-.002, .002) if 0 < i < 8 else 0), -.028 + (rng.uniform(-.003, .002) if 0 < i < 8 else 0)) for i in range(9)]
    h.tube(pts, .0105, seg=14, caps=False, maxlen=.52)
    h.lathe([(.0105, -.022), (.0135, -.022), (.0142, -.019), (.0142, .019), (.0135, .022), (.0105, .022)], align((2.0, 1.0, -.028), (1, 0, 0)), 16)
    h.use(kind=STEEL)
    for x in (.35, 1.35, 2.55, 3.60):
        h.tube([(x, 1 - .028, -.0014), (x, 1 - .0150, -.0016), (x, 1 - .0115, -.0250), (x, 1, -.0400), (x, 1 + .0115, -.0250), (x, 1 + .0150, -.0016), (x, 1 + .028, -.0014)], .0013, rad=.007, seg=10, squash=6.2, up=(1, 0, 0))
        for s in (-1, 1):
            h.screw((x, 1 + s * .0220, -.0026), (0, 0, -1), .0034, .0018, "slot", 10)
    h.tag("conduit", p0)


def pipes_post(name, o):
    if "Conduit" in name:
        o.data.transform(T(0, -1.0, 0))
    else:
        # old asset: pipes sat at y = -0.075 .. -0.19 (UE +Y), keep that side
        o.data.transform(Matrix.Diagonal((1, -1, 1, 1)))
        o.data.flip_normals()


def services_tex(tex):
    def f(cs):
        c = cs[SV]
        K = lambda *k: np.isin(c.kind, k).astype("f4")
        n1, n2 = c.noise(20, "v1", 4), c.noise(110, "v2", 4)
        ht.painted(c, K(PIPE), "sp", "#b0a88f", "#7f8a74", "#6b4433", 1.2, 1.0, .38, 1, chip_f=30)
        ht.painted(c, K(BOXM), "sb", "#6d6d60", "#565b4f", "#4d3324", 1.1, 1.2, .40, 1, chip_f=34, orange=1.6)
        g = K(PIPEG)                                                      # galvanised, dull spangle
        _, cr, _ = c.cells(.009, "sg", .5, sel=g > 0)
        c.lay(g, ht.srgb("#7d7d78")[None] * (.55 + .35 * cr + .3 * n1)[:, None], .48 + .15 * cr, .85)
        ht.rust(c, g * ht.ss(n1 * .7 + n2 * .3 + (1 - c.ao) * .3, .62, .74), "sgr")
        r = K(PIPER)
        c.lay(r, ht.srgb("#4e463c"), .6, .4)
        ht.rust(c, r * ht.ss(n1 * .7 + n2 * .3, .30, .55), "srr", dh=.25)
        c.lay(r * ht.ss(n1, .66, .72), ht.srgb("#97907b"), .5, 0, .2)
        s = K(STEEL)
        c.lay(s, ht.srgb("#726c62")[None] * (.6 + .6 * n2[:, None]), .45, .9)
        ht.rust(c, s * ht.ss(n1 * .5 + n2 * .4 + (1 - c.ao) * .3, .46, .64), "ssr")
        b = K(BAKE_)
        c.lay(b, ht.srgb("#1c1512")[None] * (.7 + .8 * n1[:, None]), .30 + .25 * n2, 0)
        c.lay(b * ht.ss(c.edge, .05, .2) * .5, ht.srgb("#4d3a2c"), .4)
        f_ = K(FLEX)
        c.lay(f_, ht.srgb("#a3987a")[None] * (.55 + .55 * n1[:, None]), .55 + .2 * n2, 0)
        c.tint(f_ * ht.ss(n1 * .5 + n2 * .5, .5, .7) * .7, (.5, .42, .32))
        p = K(COPPER)
        c.lay(p, ht.srgb("#9a5a34")[None] * (.6 + .6 * n2[:, None]), .3, 1)
        ht.runs(c, K(PIPE, BOXM), ht.ss(1 - c.ao, .3, .6) * ht.ss(n2, .5, .62), "svr", .14, (.5, .32, .2), .8)
        ht.dust(c, np.ones(len(n1)), .8, "svd", "#5e5747")
        c.save(tex)
    return f


RAILS = {"280": 2.8, "200": 2.0, "100": 1.0, "040": .4}


def rail(h):
    """Oak bump rail 15 x 2.8 cm on steel standoffs, z 0.85 .. 1.00; four lengths side by side for one bake."""
    rng = h.rng
    for k, (nm, L) in enumerate(RAILS.items()):
        p0 = h.part
        oy = -k * 1.0
        h.use(kind=WOOD, slot=RL)
        b, r = .15, .0075
        prof = []
        for cx, cz, a0 in ((.0425 - r, .15 / 2 - r, 0), (.0165 + .002, .15 / 2 - .002, 90), (.0165 + .002, -.15 / 2 + .002, 180), (.0425 - r, -.15 / 2 + r, 270)):
            rr = r if a0 in (0, 270) else .002
            m = 5 if rr > .003 else 2
            prof += [(cx + rr * math.cos(math.radians(a0 + 90 * i / m)), cz + rr * math.sin(math.radians(a0 + 90 * i / m))) for i in range(m + 1)]
        # finer front face so knocks have geometry
        fr = [p for p in prof]
        i0 = max(range(len(fr)), key=lambda i: (abs(fr[i][0] - .0425) < 1e-6, fr[i][1] < 0))
        prof2 = fr + [(.0425, -.15 / 2 + r + (.15 - 2 * r) * j / 8) for j in range(1, 8)]
        n = max(4, round(L / .035))
        M = len(prof2)
        dl = [0]
        cp = prof2 + [prof2[0]]
        for a, q in zip(cp, cp[1:]):
            dl.append(dl[-1] + math.hypot(a[0] - q[0], a[1] - q[1]))
        verts = []
        for i in range(n + 1):
            x = L * i / n
            for d, z in prof2:
                nn = mnoise.noise(Vector((x * 7 + k * 9, z * 14, 3)))
                kn = smooth((nn - .28) / .2) * .0030 * (1 if d > .03 else 0)
                e = .0025 * smooth((mnoise.noise(Vector((x * 16, k * 3, z * 20))) - .22) / .2) if d > .03 and abs(z) > .06 else 0
                bw = .0015 * math.sin(math.pi * x / max(L, 1))
                verts.append(Vector((x, oy - (d - kn - e), .925 + z * (1 - e * 6) + bw)))
        F, U, C = [], [], []
        cut = 0.95
        ch = {}
        for i in range(n):
            q0 = int(L * i / n / cut)
            if q0 not in ch:
                ch[q0] = h.chart()
            for j in range(M):
                j2 = (j + 1) % M
                f = (i * M + j, i * M + j2, (i + 1) * M + j2, (i + 1) * M + j)
                F.append(f)
                U.append([(dl[j], L * i / n), (dl[j + 1], L * i / n), (dl[j + 1], L * (i + 1) / n), (dl[j], L * (i + 1) / n)])
                C.append(ch[q0])
        a, b_, c_ = (verts[F[0][q]] for q in (0, 1, 3))
        if (b_ - a).cross(c_ - a).dot(Vector((0, -1, 0)) if abs(prof2[0][0] - .0425) < 1e-6 else Vector((0, 0, 0))) < 0:
            F, U = [f[::-1] for f in F], [[(-p, q) for p, q in u[::-1]] for u in U]
        for i, s in ((0, -1), (n, 1)):
            f = [i * M + j for j in range(M)]
            nr = (verts[f[1]] - verts[f[0]])
            ce = h.chart()
            u = [(verts[q].y * -s, verts[q].z) for q in f]
            # outward test through the signed area seen from +X
            ar = sum(verts[f[t]].y * verts[f[(t + 1) % M]].z - verts[f[(t + 1) % M]].y * verts[f[t]].z for t in range(M))
            if (ar > 0) != (s > 0):
                f, u = f[::-1], u[::-1]
            F.append(tuple(f))
            U.append(u)
            C.append(ce)
        h.add(verts, F, U, C)
        xs = [L / 2] if L < .5 else ([.12, L - .12] if L < 1.5 else [.15 + (L - .30) * t / round((L - .3) / .85) for t in range(round((L - .3) / .85) + 1)])
        for x in xs:
            h.use(kind=STEEL)
            h.box((.046, .0165, .070), (x, oy - .0083, .925), bevel=.0015)
            for z in (.892, .958):
                # raised countersunk wood screw in a pressed cup washer, sunk into the board
                h.lathe([(0, .0002), (.0070, .0002), (.0088, .0013), (.0104, .0017), (.0114, .0010), (.0118, -.0004), (.0118, -.0030)][::-1], align((x, oy - .0424, z), (0, -1, 0)), 24)
                h.screw((x, oy - .0424, z), (0, -1, 0), .0082, .0030, "slot", 18)
        h.tag(nm, p0)


def rail_post(name, o):
    k = list(RAILS).index(name.rsplit("_", 1)[1])
    o.data.transform(T(0, k * 1.0, 0))


def rail_tex(cs):
    c = cs[RL]
    k = (c.kind == WOOD).astype("f4")
    n1, n2 = c.noise(5, "r1", 4), c.noise(60, "r2", 4)
    g = c.noise(230, "rg", 4, stretch=(.035, 1, 1))
    g2 = c.noise(900, "rg2", 2, stretch=(.02, 1, 1))
    w = c.scan("dark_wood", "diff", .9)
    l = 1 if w is None else np.clip(w.mean(1) / w.mean(), .4, 1.8)
    g3 = c.noise(1500, "rg3", 3, stretch=(.012, 1, 1))
    pore = ht.ss(c.noise(1900, "rgp", 2, stretch=(.03, 1, 1)), .62, .74)
    base = ht.srgb("#4d3222")[None] * ((.40 + .30 * g + .40 * g3 + .35 * n1) * (.7 + .3 * l))[:, None]
    c.lay(k, base, .30 + .22 * n1 + .1 * g, 0)
    c.h += k * ((g - .5) * .18 + (g2 - .5) * .08 + (g3 - .5) * .05 - pore * .06)
    c.tint(k * pore * .55, (.45, .40, .36))
    front = ht.ss(-c.N[:, 1], .4, .8)
    # varnish gone where beds and trolleys rub: edges and a band along the middle
    s = c.scratches(2600, "rs", .03, .5, .0011, axis=1, dev=.05)
    v = n2 * .40 + g * .22 + n1 * .20 + c.edge * 1.8 + s * .22 * front + ht.ss(c.z, .950, 1.0) * .27 + ht.ss(1 - c.aol, .08, .4) * .14 * front
    gone = ht.ss(v, .52, .70) * k                                                    # varnish thins out softly before it is gone
    c.lay(gone * .75, ht.srgb("#857260")[None] * (.55 + .5 * g3[:, None]), .55, 0)
    bare = ht.ss(v, .60, .72) * k
    c.lay(bare * .85, ht.srgb("#7d5c3e")[None] * (.5 + .7 * g[:, None]), .78, 0, -.06)
    c.lay(ht.ss(v, .74, .84) * k * .7, ht.srgb("#8f7c62")[None] * (.5 + .6 * g[:, None]), .85, 0, -.12)
    c.tint(s * k * .6, (.45, .42, .40))
    ck = c.noise(330, "rc", 2, stretch=(.012, 1, 1), ridged=True)
    c.lay(ht.ss(ck, .988, .996) * k * .8 * ht.ss(c.noise(14, "rcm", 3, stretch=(.3, 1, 1)), .56, .66), ht.srgb("#22170f"), .9, 0, -.5)      # drying checks
    c.tint(k * ht.ss(c.noise(9, "rst", 4), .5, .7) * .6, (.45, .42, .40))
    c.tint(k * ht.ss(1 - c.ao, .1, .7) * .55, (.50, .44, .38))
    st = (c.kind == STEEL).astype("f4")
    ht.chrome(c, st, "rst", 1.3, .8)
    ht.rust(c, st * ht.ss(n2 + (1 - c.ao) * .3, .42, .62), "rsr")
    ht.dust(c, np.ones(len(k)), .6, "rd", "#625845")
    c.save("T_Hero_Rail")


def own(slot, fn):
    """The small service props share builders but have one atlas each: point the slot name at the right one."""
    def f(x):
        global SV
        SV = slot
        fn(x)
    return f


def small(name, build, tag, res, **k):
    sl = "MI_Hero_" + tag
    return Prop(name, own(sl, build), own(sl, services_tex("T_Hero_" + tag)), {sl: surf("T_Hero_" + tag)}, {sl: res}, **k)


PROPS = {
    "fluoro": Prop("SM_Hos_Fluoro", fluoro, fixture_tex, {FX: surf("T_Hero_Fixture")}, {FX: 1024}, collision="none", long=.05, note="Tube glow map in MI_Hero_Tube (EmissiveStrength is driven by the light actor)."),
    "cable": small("SM_Hos_HangCable", cable, "HangCable", 512, collision="none"),
    "lamp": small("SM_Hos_EmergencyLamp", lamp, "EmergencyLamp", 1024, collision="none", long=.05),
    "switch": small("SM_Hos_ConduitSwitch", switch, "ConduitSwitch", 1024, long=.05),
    "pipes": small("SM_Hos_PipesCeil_400", pipes, "CeilingPipes", 2048, long=.06, variants={"SM_Hos_PipesCeil_400": ("conduit",), "SM_Hos_Conduit_400": ("pipes",)}, post=pipes_post),
    "rail": Prop("SM_Hos_Rail_280", rail, rail_tex, {RL: surf("T_Hero_Rail", "Wood")}, {RL: 2048}, long=.05,
                 variants={"SM_Hos_Rail_" + a: tuple(b for b in RAILS if b != a) for a in RAILS}, post=rail_post),
}
CAM = {   # asset, camera, target, fov
    "fluoro": ("SM_Hos_Fluoro", (.75, -.75, -.62), (.05, 0, -.06), 48), "cable": ("SM_Hos_HangCable", (.4, -1.6, -.3), (.42, 0, -.42), 40),
    "lamp": ("SM_Hos_EmergencyLamp", (.22, -.42, .14), (0, -.03, .01), 36), "switch": ("SM_Hos_ConduitSwitch", (.28, -.62, 1.58), (0, -.02, 1.46), 36),
    "pipes": ("SM_Hos_PipesCeil_400", (.1, 1.0, -.6), (1.0, .12, -.08), 46), "rail": ("SM_Hos_Rail_100", (.1, -.62, 1.2), (.42, 0, .93), 46)}

def lit():
    """REF1 crop: the fixture burning under a stained ceiling, with the loose flex. The rect light stands in for the light actor."""
    def on(o):
        bs.world((.02, .024, .03), 1.0)
        plane("ceil", [(-3, -3, 0), (-3, 3, 0), (3, 3, 0), (3, -3, 0)], "MI_Hos_Ceiling", [(0, 0), (0, 2.4), (2.4, 2.4), (2.4, 0)])
        _, m = bs.load_manifests()
        bs.build_materials(m)
        area((.3, -.6, -2.4), (.3, 0, 0), 2.6, 200, (.95, 1, .55))                       # light coming back from floor and walls
        area((-.1, -.55, -.10), (-.1, .3, -.02), .9, 10, (.95, 1, .5), size_y=.1)
    stage(["SM_Hos_Fluoro", "SM_Hos_HangCable"], [None, T(.02, .07, 0)], (1000, 490), ((.15, -2.35, -1.05), (.38, 0, -.32)), "ref", 44, out="sv_lit.png", floor=False, setup=on, exposure=-3.2)
    side_by_side("REF1_corridor_207.png", (848, 64, 1181, 226), "sv_lit.png", "hero_fluoro.png", 490)


if __name__ == "__main__":
    a = sys.argv[1:]
    who = [q for q in a if q in PROPS or q == "tube"] or ["tube"] + list(PROPS)
    steps = [q for q in a if q not in PROPS and q != "tube"] or ["geo", "bake", "tex", "export"]
    for w in who:
        for q in steps:
            if q == "lit":
                if w == who[0]:
                    lit()
            elif w == "tube":
                if q == "tex":
                    tube_tex()
            elif q == "look":
                nm, cam, tgt, fov = CAM[w]
                stage([nm], None, (1000, 800), (cam, tgt), out="sv_%s.png" % w, fov=fov, floor=False)
            else:
                getattr(PROPS[w], q)()
