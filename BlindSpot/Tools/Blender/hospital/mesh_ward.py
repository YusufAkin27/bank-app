"""Ward furniture and corridor dressing. Pivot floor centre, front = +Y (UE) = -Y here.
Usage: mesh_ward.py [name filter ...] [--force]"""
from hos import *

CH, RU, AL = "MI_Prop_Chrome", "MI_Prop_Rubber", "MI_Prop_Alu"


def wheel(b, c, R, r, spokes, axis_x=True, seg=40, rim=CH, w=.012, hub=.022):
    """Spoked wheel in the YZ plane at centre c."""
    c = Vector(c)
    P = lambda a, rad, dx=0: c + Vector((dx, rad * math.cos(a), rad * math.sin(a)))
    ring = lambda rad, dx=0: [P(2 * math.pi * i / seg, rad, dx) for i in range(seg)]
    b.tube(ring(R - r), r, RU, 10, closed=True)
    b.tube(ring(R - 2 * r - .003), .0065, rim, 8, closed=True)
    b.cyl(hub * .55, .062, c, rim, (0, 90, 0), 14)
    for s in (-1, 1):
        b.cyl(hub, .006, c + Vector((s * .024, 0, 0)), rim, (0, 90, 0), 18, .001)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        s = 1 if i % 2 else -1
        a2 = a + (.55 if (i // 2) % 2 else -.55)
        b.tube([P(a2, hub * .8, s * .022), P(a, R - 2 * r - .004)], .0012, rim, 4, caps=False)


@mesh("Furniture", collision="convex", physics=True, mass=19.0)
def SM_Prop_Wheelchair(b):
    """1970s folding chair: chrome tube, cracked leatherette, one sagging footplate."""
    rng = b.rng
    W, zs = .23, .50                         # half width, seat height
    for s in (-1, 1):
        x = s * W
        wheel(b, (s * (W + .055), .11, .305), .305, .013, 28)
        b.tube([(s * (W + .098), .11 + .262 * math.cos(2 * math.pi * i / 40), .305 + .262 * math.sin(2 * math.pi * i / 40)) for i in range(40)], .0075, CH, 8, closed=True)
        for i in range(6):
            a = 2 * math.pi * (i + .3) / 6
            q = (.11 + .265 * math.cos(a), .305 + .265 * math.sin(a))
            b.tube([(s * (W + .062), *q), (s * (W + .098), *q)], .003, CH, 6)
        # frame: rear upright with bent push handle, side rails, front post into the footrest hanger
        b.tube([(x, .235, .965), (x, .175, .945), (x, .165, .88), (x, .17, .52), (x, .17, .20), (x, .10, .185), (x, -.24, .185)], .0112, CH, 12, .05, 6)
        b.tube([(x, .255, .965), (x, .195, .955)], .0165, RU, 12)
        b.tube([(x, .17, zs), (x, -.265, zs), (x, -.315, .42), (x, -.375, .14)], .0112, CH, 12, .05, 6)
        b.tube([(x, -.225, zs), (x, -.225, .16)], .0112, CH, 12)
        b.tube([(x, .16, .735), (x, -.14, .735), (x, -.195, .70), (x, -.20, zs)], .0108, CH, 12, .045, 6)
        b.box((.052, .245, .026), (x, .03, .757), "MI_Prop_Leather", bevel=.010, seg=3, grain=1)
        b.box((.003, .29, .175), (s * (W - .002), .005, .605), AL, bevel=.001)
        # casters
        b.tube([(x, -.225, .185), (x, -.225, .165)], .013, CH, 12)
        yaw = (-22 if s < 0 else 31) + rng.uniform(-4, 4)
        q = Matrix.Rotation(math.radians(yaw), 3, 'Z')
        for t in (-.017, .017):
            pts = [Vector((t, 0, .155)), Vector((t, .012, .13)), Vector((t, .030, .075))]
            b.tube([Vector((x, -.225, 0)) + q @ p for p in pts], .0055, CH, 8)
        b.box((.045, .03, .008), (x, -.225, .158), CH, rot=(0, 0, yaw), bevel=.002)
        cc = Vector((x, -.225, 0)) + q @ Vector((0, .030, .075))
        b.lathe([(0, -.013), (.05, -.012), (.069, -.012), (.075, -.006), (.075, .006), (.069, .012), (.05, .012), (0, .013)], cc, RU, (0, 90, yaw), 26)
        for t in (-.0135, .0135):
            b.cyl(.044, .002, cc + q @ Vector((t, 0, 0)), CH, (0, 90, yaw), 22, .0005)
        # footrest
        b.tube([(x, -.352, .235), (x, -.395, .105), (x - s * .02, -.402, .098)], .009, CH, 10, .02)
        drop = 9 if s < 0 else 2
        b.box((.165, .145, .010), (x - s * .095, -.425, .100 - (.008 if s < 0 else 0)), AL, rot=(-7, s * drop, 0), bevel=.004)
        for k in range(5):
            b.box((.14, .006, .004), (x - s * .095, -.475 + k * .025, .108 - (.008 if s < 0 else 0) + (k - 2) * -.003), RU, rot=(-7, s * drop, 0), bevel=.001)
        b.tube([(x, .10, .46), (x + s * .005, .02, .49), (x + s * .004, -.09, .56)], .006, CH, 8, .01)      # brake
        b.cyl(.009, .05, (x + s * .004, -.10, .565), RU, (65, 0, 0), 10)
    for s in (1, -1):
        b.tube([(-s * W, .06 * s, .20), (s * (W - .012), .06 * s, zs - .012)], .0095, CH, 10)                # X brace
    b.tube([(-W, .17, .20), (W, .17, .20)], .0085, CH, 10)
    # slung seat and back
    def seat(u, v):
        return -.040 * math.sin(math.pi * u) * (.65 + .35 * math.sin(math.pi * v)) + .004 * mnoise.noise(Vector((u * 5, v * 6, 1)))
    b.quad([(-W, -.255, zs + .013), (W, -.255, zs + .013), (W, .150, zs + .013), (-W, .150, zs + .013)], "MI_Prop_Leather", uv="box", sub=(20, 16), double=True, disp=seat)
    def back(u, v):
        return -.036 * math.sin(math.pi * u) * (.6 + .4 * math.sin(math.pi * v)) + .005 * mnoise.noise(Vector((u * 4, v * 6, 7)))
    b.quad([(-W, .150, .56), (W, .150, .56), (W, .152, .915), (-W, .152, .915)], "MI_Prop_Leather", uv="box", sub=(20, 16), double=True, disp=back)
    for s in (-1, 1):
        for k in range(5):
            b.lathe([(.006, 0), (.004, .003), (0, .004)], (s * (W - .012), .1475 - .001, .59 + k * .075), CH, (90, 0, 0), 8)
            b.lathe([(.006, 0), (.004, .003), (0, .004)], (s * (W - .012), -.23 + k * .085, zs + .016), CH, seg=8)


def trolley(cloth):
    def f(b):
        L, D, H = .62, .42, .86
        for x in (-L / 2, L / 2):
            for y in (-D / 2, D / 2):
                b.tube([(x, y, .115), (x, y, H)], .0105, CH, 10)
                b.cyl(.013, .03, (x, y, .11), CH, seg=10)
                a = b.rng.uniform(0, 360)
                q = Matrix.Rotation(math.radians(a), 3, 'Z')
                o = Vector((x, y, .045)) + q @ Vector((0, .02, 0))
                b.lathe([(0, -.011), (.036, -.011), (.044, -.006), (.044, .006), (.036, .011), (0, .011)], o, RU, (0, 90, a), 18)
                for t in (-.016, .016):
                    b.tube([Vector((x, y, .10)) + q @ Vector((t, 0, 0)), o + q @ Vector((t, 0, 0))], .004, CH, 6)
        for x in (-L / 2, L / 2):
            b.tube([(x, -D / 2, H), (x, D / 2, H)], .0105, CH, 10)
        for y in (-D / 2, D / 2):
            b.tube([(-L / 2, y, H), (L / 2, y, H)], .0085, CH, 10)
        for z in ((.24, .56, .815) if not cloth else (.24, .815)):
            b.box((L, D, .004), (0, 0, z), AL, bevel=.001)
            for y in (-D / 2, D / 2):
                b.box((L, .003, .032), (0, y, z + .014), AL, bevel=.001)
            for x in (-L / 2, L / 2):
                b.box((.003, D, .032), (x, 0, z + .014), AL, bevel=.001)
        if cloth:
            # sheet thrown over the top, hanging front and back with folds
            n, m = 44, 60
            bm = bmesh.new()
            uvl = bm.loops.layers.uv.new("UV0")
            tot = D + .08 + .55 + .36
            grid = []
            for j in range(m + 1):
                s = j / m * tot - .55
                row = []
                for i in range(n + 1):
                    u = i / n
                    x = (u - .5) * (L + .05)
                    fold = mnoise.noise(Vector((u * 7.5, 3.1, 0))) * .030 + mnoise.noise(Vector((u * 16, 9.1, s * 1.2))) * .010
                    zt = H + .016
                    if s < 0:
                        k = min(1, -s / .12)
                        p = Vector((x * (1 - .05 * k), -D / 2 - .022 - abs(fold) * k * 1.3, zt + s))
                    elif s > D + .08:
                        d = s - D - .08
                        p = Vector((x, D / 2 + .022 + abs(fold) * min(1, d / .1), zt - d))
                    else:
                        t = s / (D + .08)
                        p = Vector((x, -D / 2 - .022 + (D + .044) * t, zt + .008 * mnoise.noise(Vector((u * 5, t * 5, 5))) - .018 * math.sin(math.pi * t) * math.sin(math.pi * u)))
                    if j == 0:
                        p.z += .02 * mnoise.noise(Vector((u * 5, 0, 2)))
                    row.append(bm.verts.new(p))
                grid.append(row)
            for j in range(m):
                for i in range(n):
                    fc = bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
                    for l, (a, c) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                        l[uvl].uv = (a / n * L, c / m * tot)
            b.custom(bm, "MI_Prop_Linen2S", uv=None)
        else:
            b.lathe([(.06, 0), (.085, .05), (.088, .052), (.083, .05), (.058, .004), (0, .004)], (-.14, .03, .817), "MI_Prop_Enamel", seg=28)
            b.box((.20, .12, .05), (.12, -.05, .843), "MI_Prop_Enamel", rot=(0, 0, 12), bevel=.012, seg=3)
            for i in range(3):
                b.lathe([(0, 0), (.020, 0), (.022, .004), (.022, .055), (.012, .068), (.012, .080), (0, .080)], (-.20 + i * .055, .10 - .02 * i, .562), "MI_Prop_GlassBrown", seg=16)
            b.box((.26, .20, .10), (.13, .04, .294), "MI_Prop_Linen", rot=(0, 0, 5), bevel=.03, seg=4)
    return f


add("SM_Prop_TrolleyA", trolley(False), "Furniture")
add("SM_Prop_TrolleyB", trolley(True), "Furniture")


@mesh("Furniture")
def SM_Prop_NoticeBoard(b):
    """Wood-framed cork board, 1.0 x 0.78 m, curled notices. Pivot at board centre on the wall face."""
    W, H = 1.0, .78
    b.box((W, .012, H), (0, -.008, 0), "MI_Prop_Cork", bevel=.001)
    for z in (-H / 2, H / 2):
        b.box((W + .05, .026, .035), (0, -.013, z), "MI_Hos_WoodDark", bevel=.004, grain=0)
    for x in (-W / 2, W / 2):
        b.box((.035, .026, H - .035), (x, -.013, 0), "MI_Hos_WoodDark", bevel=.004, grain=2)
    # (centre x, z, tile in the 4x2 atlas, tilt)
    for k, (x, z, t, a) in enumerate(((-.32, .06, 0, -1.2), (-.075, .10, 4, 1.8), (.17, .04, 6, -.8), (.37, .13, 1, 3.4), (.36, -.20, 5, -5))):
        w, h = .205, .290
        if t == 5:
            w, h = .14, .198
        u0, v0 = (t % 4) / 4, 1 - (t // 4 + 1) / 2
        R = Matrix.Rotation(math.radians(a), 3, 'Y')
        cs = [Vector((x, -.0165 - k * .0008, z)) + R @ Vector(p) for p in ((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2))]
        cu = b.rng.uniform(.010, .034)
        sd = b.rng.random()
        b.quad(cs, "MI_Prop_Notices", uv=((u0, v0), (u0 + .25, v0), (u0 + .25, v0 + .5), (u0, v0 + .5)), sub=(6, 10),
               disp=lambda u, v, cu=cu, sd=sd: cu * (max(0, .45 - v) / .45) ** 2 * (u if sd > .5 else 1 - u) + .003 * math.sin(v * 5 + sd * 9) ** 2)
        for dx in ((-.4, .4) if k % 2 else (0,)):
            p = cs[3].lerp(cs[2], .5 + dx) - Vector((0, 0, .012))
            b.lathe([(.004, 0), (.005, .003), (.003, .007), (0, .008)], p, "MI_Hos_MetalRed", (90, 0, 0), 10)


def lintel(i):
    def f(b):
        w, h = .16, .12
        b.box((w, .003, h), (0, -.002, 0), "MI_Hos_MetalCream", bevel=.001)
        u, v = (i % 4) / 4, 1 - (i // 4 + 1) / 4
        b.quad([(-w / 2, -.0038, -h / 2), (w / 2, -.0038, -h / 2), (w / 2, -.0038, h / 2), (-w / 2, -.0038, h / 2)], "MI_Sign_Rooms",
               uv=((u, v), (u + .25, v), (u + .25, v + .25), (u, v + .25)))
        for x in (-.07, .07):
            screw(b, (x, -.004, 0), .003, (90, 0, 0), "MI_Hos_Rust")
    return f


for i, r in enumerate(["201", "202", "203", "204", "205", "206", "207", "208", "209", "210", "211", "212", "Kiler", "Personel", "Elektrik", "Guvenlik"]):
    add(f"SM_Sign_Door_{r}", lintel(i), "Hospital")


@mesh("Furniture")
def SM_Prop_HospitalBed(b):
    """White enamelled iron bed, 200 x 92 cm, sprung base, thin stained mattress, thrown sheet and pillow. Head at -X."""
    m, L, W = "MI_Prop_Enamel", 1.98, .92
    for x, h, lean in ((-L / 2, 1.02, -.01), (L / 2, .86, .01)):
        b.tube([(x, -W / 2, .10), (x, -W / 2, h), (x, W / 2, h), (x, W / 2, .10)], .0165, m, 14, .09, 8)
        b.tube([(x, -W / 2, .40), (x, W / 2, .40)], .0125, m, 12)
        for i in range(1, 6):
            y = -W / 2 + W * i / 6
            b.tube([(x, y, .40), (x + b.rng.uniform(-.003, .003), y + (.012 if i == 4 else 0), h)], .0075, m, 8, caps=False)
        for y in (-W / 2, W / 2):
            b.lathe([(0, -.014), (.045, -.012), (.052, 0), (.045, .012), (0, .014)], (x, y, .052), RU, (0, 90, b.rng.uniform(-40, 40)), 20)
            b.box((.036, .036, .018), (x, y, .108), AL, bevel=.003)
    for y in (-W / 2 + .01, W / 2 - .01):
        b.box((L, .012, .045), (0, y, .42), m, bevel=.003)
    for i in range(13):
        x = -L / 2 + .12 + i * (L - .24) / 12
        b.box((.024, W - .02, .004), (x, 0, .432), AL, bevel=.001)
    def top(p):
        return .010 * mnoise.noise(Vector((p.x * 2.4, p.y * 3, 1))) + .005 * mnoise.noise(Vector((p.x * 9, p.y * 9, 4)))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * (L - .08), v.co.y * (W - .05), v.co.z * .11))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.03, segments=4, profile=.5, affect='EDGES')
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .5], cuts=22, use_grid_fill=True)
    for v in bm.verts:
        if v.co.z > 0:
            v.co.z += top(v.co) - .022 * math.exp(-((v.co.x + .1) / .45) ** 2 - (v.co.y / .22) ** 2)
    b.custom(bm, "MI_Prop_Mattress", (0, 0, .492))
    # sheet dragged towards the foot
    n, k = 46, 40
    bm = bmesh.new()
    ul = bm.loops.layers.uv.new("UV0")
    g = []
    for j in range(k + 1):
        t = j / k
        row = []
        for i in range(n + 1):
            u = i / n
            x = -.10 + u * 1.02 + .16 * mnoise.noise(Vector((t * 2.2, 0, 3))) * (1 - u)
            s = (t - .5) * 1.36
            y = max(-W / 2 - .012, min(W / 2 + .012, s))
            over = max(0, abs(s) - W / 2)
            f1 = mnoise.noise(Vector((u * 7, t * 2.2, 2)))
            z = .558 + .020 * abs(f1) + .022 * abs(mnoise.noise(Vector((u * 13 + t * 3, t * 5, 8)))) * (1 - u * .5) - over
            if over > 0:
                y += (1 if s > 0 else -1) * .022 * abs(mnoise.noise(Vector((u * 11, 5, over * 2)))) * min(1, over / .06)
            row.append(bm.verts.new((x, y, max(.18, z))))
        g.append(row)
    for j in range(k):
        for i in range(n):
            f = bm.faces.new([g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]])
            for l, (a, c) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[ul].uv = (a / n * 1.05, c / k * 1.36)
    b.custom(bm, "MI_Prop_Linen2S", uv=None)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1)
    for v in bm.verts:
        c = v.co
        sq = lambda a: math.copysign(abs(a) ** .55, a)
        z = c.z * .062 * (1 - .35 * (abs(sq(c.x)) ** 4 + abs(sq(c.y)) ** 4) / 2)
        v.co = Vector((sq(c.x) * .20, sq(c.y) * .31, z + .012 * mnoise.noise(Vector((c.x * 2, c.y * 2, 0)))))
    b.custom(bm, "MI_Prop_Linen", (-.74, .02, .605), (0, -6, 4))


@mesh("Furniture")
def SM_Prop_Nightstand(b):
    """Painted wooden bedside cabinet, drawer ajar, 42 x 38 x 84 cm."""
    w, W, D, H = "MI_Hos_WoodDark", .42, .38, .84
    b.box((W + .02, D + .02, .022), (0, 0, H - .011), w, bevel=.004, grain=0)
    for x in (-W / 2 + .009, W / 2 - .009):
        b.box((.018, D, H - .022), (x, 0, (H - .022) / 2), w, bevel=.002)
    b.box((W - .036, .010, H - .1), (0, D / 2 - .006, H / 2 + .02), w, bevel=0)
    for z in (.08, .60):
        b.box((W - .036, D - .02, .016), (0, 0, z), w, bevel=.001, grain=0)
    b.box((W - .042, .016, .155), (0, -D / 2 - .028, .715), w, bevel=.004, grain=0)
    for x in (-.17, .17):
        b.box((.010, .06, .12), (x, -D / 2 + .01, .71), w, bevel=0)
    b.box((W - .042, .016, .50), (.012, -D / 2 + .012, .34), w, rot=(0, 0, -7), bevel=.004)
    b.lathe([(.006, 0), (.006, .012), (.013, .018), (.010, .028), (0, .030)], (0, -D / 2 - .036, .715), "MI_Prop_Brass", (90, 0, 0), 14)
    b.lathe([(.006, 0), (.006, .012), (.013, .018), (.010, .028), (0, .030)], (.14, -D / 2 - .012, .42), "MI_Prop_Brass", (90, 0, 0), 14)


@mesh("Props", collision="box")
def SM_Prop_BedsideLamp(b):
    """Small enamel lamp with a flat metal shade; bulb slot is emissive."""
    b.lathe([(0, 0), (.062, 0), (.066, .006), (.058, .016), (.016, .024), (.010, .034)], (0, 0, 0), "MI_Hos_MetalCream", seg=28)
    b.tube([(0, 0, .02), (0, 0, .185), (0, -.035, .235)], .0065, "MI_Prop_Brass", 10, .03)
    b.lathe([(.088, 0), (.084, .010), (.045, .048), (.022, .058), (.020, .075), (0, .078)], (0, -.045, .205), "MI_Hos_MetalCream", (12, 0, 0), 30)
    b.lathe([(0, .056), (.020, .054), (.043, .045), (.082, .008), (.088, 0)], (0, -.045, .205), "MI_Prop_ShadeInner", (12, 0, 0), 30)
    b.lathe([(0, -.012), (.014, -.008), (.019, .006), (.014, .024), (.010, .040)], (0, -.045, .205), "MI_Prop_BulbWarm", (12, 0, 0), 16)


def curtain(L, H, folds):
    def f(b):
        n, m = int(folds * 12), 26
        bm = bmesh.new()
        ul = bm.loops.layers.uv.new("UV0")
        g = []
        for j in range(m + 1):
            z = H * j / m
            row = []
            for i in range(n + 1):
                u = i / n
                a = 2 * math.pi * folds * (u + .02 * mnoise.noise(Vector((u * 6, 0, 1))))
                amp = .035 * (.65 + .5 * mnoise.noise(Vector((u * 5, z * .5, 2)))) * (1.15 - .35 * z / H)
                x = u * L + .012 * math.sin(a * 2) + .03 * mnoise.noise(Vector((u * 3, z, 4))) * (1 - z / H)
                hem = .02 * mnoise.noise(Vector((u * 8, 1, 1))) if j == 0 else 0
                row.append(bm.verts.new((x, amp * math.sin(a), z + hem)))
            g.append(row)
        for j in range(m):
            for i in range(n):
                fc = bm.faces.new([g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]])
                for l, (a, c) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    l[ul].uv = (a / n * L * 1.7, c / m * H)
        b.custom(bm, "MI_Prop_Curtain", uv=None)
        b.tube([(-.05, 0, H + .025), (L + .05, 0, H + .025)], .010, "MI_Hos_Rust", 8)
        for i in range(int(folds * 1.5) + 1):
            x = L * i / int(folds * 1.5)
            b.tube([(x + .001 * k, .016 * math.cos(k * .785), H + .022 + .018 * math.sin(k * .785)) for k in range(8)], .0014, "MI_Prop_Alu", 5, closed=True)
    return f


@mesh("Hospital", collision="none", nanite=False, status="placeholder", note="Blender previews only; Unreal uses a Niagara dust emitter")
def SM_Env_DustMotes(b):
    """Fine dust drifting in the air of 10 m of corridor: tiny flat specks, 0.3-1.1 mm."""
    for _ in range(5200):
        x, y, z = b.rng.uniform(0, 10), b.rng.uniform(.1, 3.5), b.rng.uniform(.2, 2.95)
        r = .00030 + .0008 * b.rng.random() ** 4
        u, v = Vector([b.rng.gauss(0, 1) for _ in range(3)]).normalized(), Vector([b.rng.gauss(0, 1) for _ in range(3)]).normalized()
        p = Vector((x, -y, z))
        b.quad([p + u * r, p + v * r, p - u * r, p - v * r], "MI_Env_Dust", double=True)


@mesh("Hospital")
def SM_Hos_WallLamp(b):
    """Mains emergency wall lamp: cast junction box, conduit to the ceiling, turned-out round reflector head with prismatic glass and wire guard.
    Pivot on the wall face at the lamp centre, front +Y, head turned down the corridor."""
    m = "MI_Hos_MetalGrey"
    b.cyl(.056, .045, (0, -.024, -.10), m, (90, 0, 0), 28, .004)                              # round cast junction box with screwed lid
    b.cyl(.050, .006, (0, -.050, -.10), m, (90, 0, 0), 28, .002)
    for a in (45, 165, 285):
        b.cyl(.0045, .004, (.038 * math.cos(math.radians(a)), -.055, -.10 + .038 * math.sin(math.radians(a))), "MI_Prop_Alu", (90, 0, 0), 8)
    b.cyl(.013, .030, (0, -.024, -.034), "MI_Hos_Rust", seg=12)                                # gland, then steel conduit up to the ceiling pipes
    b.tube([(-.030, -.016, -.05), (-.030, -.016, .20), (-.030, -.016, 1.58)], .0085, m, 10)
    b.tube([(0, -.024, -.05), (-.012, -.018, -.045), (-.030, -.016, -.03)], .0085, m, 10, .01)
    for z in (.32, .86, 1.40):
        b.box((.046, .022, .016), (-.030, -.012, z), "MI_Hos_Rust", bevel=.002)
    b.tube([(0, -.05, -.085), (0, -.07, -.060), (.018, -.085, -.02), (.03, -.10, 0)], .008, m, 10, .02)      # short swan neck
    R = Matrix.Translation((.045, -.125, 0)) @ Matrix.Rotation(math.radians(-33), 4, 'Z') @ Matrix.Rotation(math.radians(-24), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'Y')
    n0 = len(b.bm.verts) if hasattr(b, "bm") else 0
    rot = [math.degrees(a) for a in R.to_euler()]
    p = R.translation
    b.lathe([(.012, -.075), (.040, -.060), (.066, -.020), (.072, .006), (.072, .016), (.067, .016)], p, m, rot, 28)
    b.lathe([(.067, .012), (.055, -.012), (.030, -.036), (.012, -.045)], p, "MI_Prop_Alu", rot, 28)
    b.lathe([(.066, .010), (.034, .016), (0, .018)], p, "MI_Prop_LampFront", rot, 28)
    for a in range(0, 180, 45):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        b.tube([R @ Vector((.072 * c * t, .072 * s_ * t, .018 + .020 * (1 - t * t))) - Vector((0, 0, 0)) for t in (-1, -.7, -.35, 0, .35, .7, 1)], .0016, "MI_Prop_Alu", 6)


add("SM_Prop_Curtain_080", curtain(.8, 1.95, 6), "Furniture")
add("SM_Prop_Curtain_200", curtain(2.0, 2.05, 13), "Furniture")


# ------------------------------------------------------------------ exterior seen through the windows
@mesh("Props", collision="none", status="placeholder", note="Matte sky for interior maps; replace by the level sky when present. Must not cast shadows.")
def SM_Env_NightBackdrop(b):
    """90 degree cylinder wall, radius 90 m, centred on the pivot, moon towards +X at 15 degrees elevation."""
    R, n = 90.0, 24
    for i in range(n):
        a0, a1 = [math.radians(-60 + 120 * (i + k) / n) for k in (0, 1)]
        u0, u1 = 1 - i / n, 1 - (i + 1) / n                      # +Y Blender is left when looking along +X
        z0, z1 = -34.0, 71.0
        p = lambda a, z: (R * math.cos(a), R * math.sin(a), z)
        # vertical span 105 m, 188 m wide: moon row v = .62 lands at 31 m -> lifted by the layout
        b.quad([p(a1, z0), p(a0, z0), p(a0, z1), p(a1, z1)], "MI_Env_NightSky", uv=((u1, 0), (u0, 0), (u0, 1), (u1, 1)))


def ridge(R, base, amp, seed, tree, mat):
    def f(b):
        n = 2600
        bm = bmesh.new()
        top, bot = [], []
        for i in range(n + 1):
            a = math.radians(-62 + 124 * i / n)
            s = a * R
            z = base + amp * (mnoise.noise(Vector((s * .030, seed, 0))) + .4 * mnoise.noise(Vector((s * .09, seed, 5))))
            for k, (q, h) in enumerate(((.36, 1.0), (.23, .7), (.61, 1.25))):      # overlapping conifer tips of three sizes
                w = tree * q
                c = math.floor(s / w)
                rr = mnoise.noise(Vector((c * 3.71, seed + k * 7, 9))) * .5 + .5
                t = 1 - abs((s / w - c) * 2 - 1)
                z = max(z, base + amp * (mnoise.noise(Vector((s * .030, seed, 0))) + .4 * mnoise.noise(Vector((s * .09, seed, 5)))) + tree * h * (.2 + 1.1 * rr * rr) * t)
            top.append(bm.verts.new((R * math.cos(a), R * math.sin(a), z)))
            bot.append(bm.verts.new((R * .92 * math.cos(a), R * .92 * math.sin(a), -40)))
        for i in range(n):
            bm.faces.new([bot[i + 1], bot[i], top[i], top[i + 1]])
        b.custom(bm, mat, uv="box")
    return f


add("SM_Env_RidgeFar", ridge(80, 13, 8, 1.3, .9, "MI_Env_RidgeFar"), "Props", status="placeholder", note="Silhouette ridge for interior windows; no shadows.")
add("SM_Env_RidgeNear", ridge(55, 1, 6, 4.7, 1.6, "MI_Env_RidgeNear"), "Props", status="placeholder", note="Silhouette ridge for interior windows; no shadows.")


@mesh("Props", collision="none", status="placeholder", note="Static rain card; Niagara rain from BSWeatherController replaces it in game.")
def SM_Env_RainCard(b):
    b.quad([(0, 0, 0), (4, 0, 0), (4, 0, 4), (0, 0, 4)], "MI_Env_Rain", uv=((0, 0), (1.6, 0), (1.6, 1.6), (0, 1.6)))


@mesh("Props", collision="none")
def SM_Env_BranchWindow(b):
    """Broad-leaved branch brushing the glass. Pivot at the stem, grows along +X, fans out 1.9 m."""
    r = b.rng
    leaf_uv = ((0, 0), (1, 0), (1, 1), (0, 1))

    def leafat(p, d, s):
        d = d.normalized()
        side = d.cross(Vector((r.uniform(-.4, .4), r.uniform(-.4, .4), 1))).normalized()
        up = side.cross(d)
        out = [(0, 0), (.25, .30), (.55, .36), (.82, .20), (1.0, 0), (.82, -.20), (.55, -.36), (.25, -.30)]
        bm = bmesh.new()
        vs = [bm.verts.new(p + d * (a * s) + side * (c * s) + up * (-.22 * s * a * a + abs(c) * .35 * s)) for a, c in out]
        mid = [bm.verts.new(p + d * (a * s) + up * (-.22 * s * a * a)) for a in (.35, .7)]
        for q in ((vs[0], vs[1], mid[0]), (vs[1], vs[2], mid[1], mid[0]), (vs[2], vs[3], mid[1]), (vs[3], vs[4], mid[1]), (vs[4], vs[5], mid[1]), (vs[5], vs[6], mid[1]), (vs[6], vs[7], mid[0], mid[1]), (vs[7], vs[0], mid[0])):
            bm.faces.new(q)
        b.custom(bm, "MI_Env_LeafDark", uv="box")

    def grow(p, d, L, rad, depth):
        pts = [p]
        k = 7
        for i in range(k):
            d = (d + Vector((r.uniform(-.22, .22), r.uniform(-.16, .16), r.uniform(-.20, .18) - .02 * i))).normalized()
            p = p + d * (L / k)
            pts.append(p)
            if depth > 0 and i in (1, 2, 3, 4, 5):
                sd = (d + Vector((r.uniform(-.7, .7), r.uniform(-.5, .5), r.uniform(-.9, .9)))).normalized()
                grow(p, sd, L * r.uniform(.35, .55), rad * .55, depth - 1)
            if depth < 2:
                for _ in range(2 if i % 2 else 1):
                    leafat(p, (d * .5 + Vector((r.uniform(-1, 1), r.uniform(-.7, .7), r.uniform(-1, .5)))), r.uniform(.055, .095))
        b.tube(pts, rad, "MI_Env_BarkDark", 6, rfun=lambda t: 1 - .7 * t)
    grow(Vector((0, 0, 0)), Vector((1, 0, .12)), 1.7, .013, 2)


# ------------------------------------------------------------------ stand-in figure
@mesh("Props", collision="none", nanite=False, status="placeholder", note="Previs silhouette with REF10 proportions; SK_Witness replaces it. Do not ship.")
def SM_Standin_Witness(b):
    """Stooped 2.2 m figure facing +Y (UE)."""
    m = "MI_Standin_Dark"
    V = Vector
    def limb(pts, radii, seg=12):
        P = [V(p) for p in pts]
        n = len(P) - 1
        def rf(t):
            k = min(n - 1, int(t * n))
            f = t * n - k
            return radii[k] * (1 - f) + radii[k + 1] * f
        b.tube(P, 1.0, m, seg, rfun=rf)
    for s in (-1, 1):
        limb([(s * .09, .02, 1.08), (s * .11, -.02, .82), (s * .10, -.05, .58), (s * .11, .02, .30), (s * .11, .05, .08)], [.10, .085, .060, .062, .040])
        limb([(s * .11, .09, .05), (s * .115, -.02, .045), (s * .12, -.17, .02)], [.038, .040, .022])
        limb([(s * .19, -.10, 1.72), (s * .245, -.10, 1.50), (s * .25, -.09, 1.28), (s * .235, -.17, 1.02), (s * .225, -.24, .80), (s * .225, -.26, .62)], [.052, .040, .033, .030, .024, .012])
    limb([(0, .03, .70), (0, .03, .95), (0, .05, 1.12), (0, .06, 1.35), (0, -.02, 1.60), (0, -.10, 1.76), (0, -.17, 1.80)], [.20, .175, .14, .155, .175, .12, .05], 18)
    limb([(-.20, -.09, 1.73), (0, -.08, 1.77), (.20, -.09, 1.73)], [.05, .09, .05])
    limb([(0, -.13, 1.79), (0, -.28, 1.88), (0, -.40, 1.95)], [.055, .042, .046])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
    for v in bm.verts:
        c = v.co
        k = 1 - .22 * (1 - c.z) / 2
        v.co = V((c.x * .088 * k, c.y * .105 * k, c.z * .145))
    b.custom(bm, m, (0, -.45, 1.98), (24, 0, 0))


if __name__ == "__main__":
    build(sys.argv[1:], __file__)
