"""Modular architecture. Local axes are the contract's: wall along +X, room side +Y (UE), pivot lower left corner.
Usage: mesh_arch.py [name filter ...] [--force]"""
from hos import *
import numpy as np
from flakes import add_flakes

T = .20          # wall thickness, y -0.20 .. 0, both faces painted
BAY, WX0, WX1, SILL, HEAD = 3.60, .50, 3.10, .95, 2.86


# ------------------------------------------------------------------ walls
def uneven(b, L, seed, amp=.0045, holes=()):
    """Hand-trowelled plaster is never flat: soft bumps of a few millimetres on the room face. Zero at the module edges, at the floor and
    around openings, so neighbours and frames still meet."""
    r = np.random.default_rng(seed)
    P = [(r.uniform(1.2, 5.5), r.uniform(1.0, 4.5), r.uniform(0, 6.28), r.uniform(.4, 1)) for _ in range(7)]
    k0 = sum(p[3] for p in P) * .45
    for v in b.bm.verts:
        x, y, z = v.co
        if abs(y) > 1e-5 or not (.01 < x < L - .01) or not (.13 < z < HW - .01):
            continue
        e = min(x, L - x, z - .12, HW - z, *(max(a - x, x - c, z - h) for a, c, h in holes))
        if e <= 0:
            continue
        f = sum(q * math.sin(kx * x + ph) * math.cos(kz * z + ph * 1.7) for kx, kz, ph, q in P) / k0
        v.co.y -= amp * max(-1, min(1, f)) * min(1, e / .35)


def wall_plain(L, uo, mat):
    def f(b):
        slab(b, 0, L, 0, HW, -T, 0, mat, uo, "FB", step=.2)
        uneven(b, L, int(L * 100 + uo * 37))
        add_flakes(b, mat, uo, 0, L)
        skirting(b, 0, L)
        skirting(b, 0, L, y=-T - .016)
    return f


# the four wall textures (4 m each) join seamlessly in any order: letters A..D = whole texture, 2 m modules A..H = texture i // 2, half i % 2
for i, w in enumerate(WALLS):
    add(f"SM_Hos_Wall_400_{'ABCD'[i]}", wall_plain(4.0, 0.0, w), "Hospital")
    add(f"SM_Hos_Wall_100_{'ABCD'[i]}", wall_plain(1.0, .25 * i, w), "Hospital")
    for h in (0, 1):
        add(f"SM_Hos_Wall_200_{'ABCDEFGH'[i * 2 + h]}", wall_plain(2.0, .5 * h, w), "Hospital")
add("SM_Hos_Wall_060_A", wall_plain(.6, .55, WALLB), "Hospital")
add("SM_Hos_Wall_040_A", wall_plain(.4, .15, WALLB), "Hospital")


def wall_door(uo, mat, L=2.0, a=.40, w=1.20, h=2.19):
    def f(b):
        slab(b, 0, a, 0, HW, -T, 0, mat, uo, "FBR", step=.2)
        slab(b, a + w, L, 0, HW, -T, 0, mat, uo, "FBL", step=.2)
        slab(b, a, a + w, h, HW, -T, 0, mat, uo, "FBU", step=.2)
        uneven(b, L, int(L * 100 + uo * 37), holes=((a - .02, a + w + .02, h + .02),))
        add_flakes(b, mat, uo, 0, a - .07)
        add_flakes(b, mat, uo, a + w + .07, L)
        for x0, x1 in ((0, a - .065), (a + w + .065, L)):
            skirting(b, x0, x1)
            skirting(b, x0, x1, y=-T - .016)
    return f


for i in range(8):
    add(f"SM_Hos_WallDoor_200_{'ABCDEFGH'[i]}", wall_door(.5 * (i % 2), WALLS[i // 2]), "Hospital")


def wall_win(uo, m):
    """3.6 m bay: concrete pier (projects 14 cm), deep parapet, 2.6 m opening. Outer face y = -0.32."""
    def f(b):
        d, p = .32, .14
        slab(b, 0, WX0, 0, HW, -d, 0, m, uo, "B")
        slab(b, 0, WX0, 0, HW, -d, 0, "MI_Hos_Reveal", uo, "R", step=.3)       # window reveals: soaked, grey, no clean paint left
        slab(b, WX1, BAY, 0, HW, -d, 0, m, uo, "B")
        slab(b, WX1, BAY, 0, HW, -d, 0, "MI_Hos_Reveal", uo, "L", step=.3)
        slab(b, WX0, WX1, 0, SILL - .05, -d, 0, m, uo, "FBT", step=.5)
        slab(b, WX0, WX1, HEAD, HW, -d, 0, m, uo, "FB")
        slab(b, WX0, WX1, HEAD, HW, -d, 0, "MI_Hos_Reveal", uo, "U")
        # piers straddle the module joint: half here, half in the neighbour
        for x0, x1, s in ((0, .36, 1), (BAY - .36, BAY, -1)):
            pu = 0 if s > 0 else 1 - BAY / 4.0                                  # both halves meet at u = 0 / 1, where all wall textures are alike: no seam
            slab(b, x0, x1, 0, HW, 0, p - .012, m, pu, "R" if s > 0 else "L")
            a, c = (x0, x1 - .012) if s > 0 else (x0 + .012, x1)
            slab(b, a, c, 0, HW, 0, p, m, pu, "F")
            edge_round(b, x1 if s > 0 else x0, p, 0, HW, s, 1, mat=m, uo=pu)
            skirting(b, x0, x1, y=p)
            xs = x1 + .008 if s > 0 else x0 - .008
            b.box((.016, p + .016, .12), (xs, -(p + .016) / 2, .06), "MI_Hos_StoneDark", bevel=.003)
        add_flakes(b, m, uo, .37, BAY - .37, z1=.88, per_m2=9)
        for x0, x1 in ((0, .35), (BAY - .35, BAY)):
            add_flakes(b, m, 0 if x0 == 0 else 1 - BAY / 4.0, x0, x1, z1=2.6, y=.14)
        slab(b, .36, WX0, 0, HW, -.01, 0, m, uo, "F")
        slab(b, WX1, BAY - .36, 0, HW, -.01, 0, m, uo, "F")
        skirting(b, .36, BAY - .36)
    return f


for i, w in enumerate(WALLS):
    add(f"SM_Hos_WallWin_360_{'ABCD'[i]}", wall_win(.05, w), "Hospital")


@mesh("Hospital")
def SM_Hos_Beam_360(b):
    """Shallow cast beam across the corridor from pier to pier: pivot at the ceiling, centre line x = 0, runs y 0..360, hangs 15 cm.
    Arrises are broken in places and the soffit sags a few millimetres."""
    w, h, L, m = .36, .15, 3.60, "MI_Hos_Ceiling"
    r = .014
    prof = [(-w / 2, 0), (-w / 2, -h + r)] + [(-w / 2 + r - r * math.cos(a), -h + r - r * math.sin(a)) for a in (.52, 1.05)] + [(-w / 2 + r, -h), (w / 2 - r, -h)] \
        + [(w / 2 - r + r * math.sin(a), -h + r - r * math.cos(a)) for a in (.52, 1.05)] + [(w / 2, -h + r), (w / 2, 0)]
    n = 90
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        y = L * i / n
        row = []
        for j, (px, pz) in enumerate(prof):
            q = Vector((px * 6, y * 7, pz * 6))
            e = 1.0 if 1 <= j <= len(prof) - 2 else 0.0
            c = max(0, mnoise.noise(q * .9 + Vector((3, 1, 7))) - .28) * .05 if (j in (1, 2, 3, 4) or j >= len(prof) - 5) else 0      # spalled arris
            dx = -c * (1 if px > 0 else -1)
            row.append(bm.verts.new((px + dx * e, -y, pz + (c + mnoise.noise(q * .5) * .003) * e)))
        rows.append(row)
    for a, c in zip(rows, rows[1:]):
        for j in range(len(prof) - 1):
            bm.faces.new((a[j], a[j + 1], c[j + 1], c[j]))
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    if bm.faces[len(prof) // 2].normal.z > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    b.custom(bm, m)


@mesh("Hospital")
def SM_Hos_Sill_260(b):
    """Deep cast sill, blistered and wet; sits on the parapet, projects 7 cm into the corridor (pivot = bay corner)."""
    L, y0, y1, z = WX1 - WX0 + .10, -.17, .07, SILL
    x0 = WX0 - .05
    def d(u, v):
        p = Vector((u * 9, v * 1.6, 3.3))
        n = mnoise.noise(p * 2.2) * .5 + mnoise.noise(p * 6) * .3 + mnoise.noise(p * 15) * .15
        k = min(u, 1 - u, v, 1 - v) * 10
        return max(0, n) * .010 * min(1, k) - .0015 * abs(mnoise.noise(p * 11))
    b.quad([(x0, -y1 + .006, z), (x0 + L, -y1 + .006, z), (x0 + L, -y0, z), (x0, -y0, z)], "MI_Hos_SillPaint", uv="box", sub=(150, 16), disp=d)
    b.box((L, .05, .055), (x0 + L / 2, -(y1 - .025), z - .030), "MI_Hos_SillPaint", bevel=.006, grain=0)
    b.box((L, .20, .045), (x0 + L / 2, -(-.06), z - .030), "MI_Hos_SillPaint", bevel=.002, grain=0)


def bar(b, p, q, w, d, mat="MI_Hos_SteelFrame"):
    p, q = Vector(p), Vector(q)
    s = q - p
    vert = abs(s.z) > abs(s.x)
    size = (w, d, abs(s.z)) if vert else (abs(s.x), d, w)
    b.box(size, (p + q) / 2, mat, bevel=.0025)


WY = .20                      # glazing plane, metres behind the wall face
COLS = (WX0, WX0 + .62, WX0 + 1.30, WX0 + 1.98, WX1)
ROWS = (SILL, 1.52, 2.20, HEAD)


def pane_rects():
    for i in range(4):
        for j in range(3):
            yield i, j, COLS[i], COLS[i + 1], ROWS[j], ROWS[j + 1]


@mesh("Hospital")
def SM_Hos_WindowSteel_260(b):
    """Rolled-steel sash: heavy centre post, 4 x 3 lights, putty lines, one top-hung casement with stay."""
    o, m = .055, "MI_Hos_SteelFrame"
    y = WY
    bar(b, (WX0 + o / 2, y, SILL), (WX0 + o / 2, y, HEAD), o, .055)
    bar(b, (WX1 - o / 2, y, SILL), (WX1 - o / 2, y, HEAD), o, .055)
    bar(b, (WX0, y, SILL + o / 2), (WX1, y, SILL + o / 2), o, .058)
    bar(b, (WX0, y, HEAD - o / 2), (WX1, y, HEAD - o / 2), o, .058)
    bar(b, (COLS[2], y, SILL), (COLS[2], y, HEAD), .085, .075)
    for c in (COLS[1], COLS[3]):
        bar(b, (c, y, SILL), (c, y, HEAD), .034, .045)
        bar(b, (c, y - .022, SILL), (c, y - .022, HEAD), .014, .02)
    for r, w in ((ROWS[1], .034), (ROWS[2], .046)):
        bar(b, (WX0, y, r), (WX1, y, r), w, .046)
        bar(b, (WX0, y - .022, r), (WX1, y - .022, r), .014, .02)
    # opening light in the upper third, right of the post: second frame, hinges, stay
    x0, x1, z0, z1 = COLS[2] + .045, COLS[3] - .018, ROWS[2] + .024, HEAD - .056
    for p, q in (((x0, z0), (x1, z0)), ((x0, z1), (x1, z1)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1))):
        bar(b, (p[0], y - .034, p[1]), (q[0], y - .034, q[1]), .026, .022)
    b.tube([(x0 + .3, y - .045, z0 + .012), (x0 + .3, y - .075, z0 - .01), (x0 + .3, y - .08, z0 - .16)], .005, m, 8, .02)
    for x in (x0 + .08, x1 - .08):
        b.cyl(.008, .07, (x, y - .048, z1), m, (0, 90, 0), 10)


@mesh("Hospital", collision="box", nanite=False)
def SM_Hos_WindowGlass_260(b):
    """Panes with slight individual tilt so reflections break up; one pane has lost a corner."""
    for i, j, x0, x1, z0, z1 in pane_rects():
        t = [b.rng.uniform(-.0022, .0022) for _ in range(3)]
        y = WY + .004
        u0, v0 = b.rng.random(), b.rng.random()
        c = [(x0, y + t[0], z0), (x1, y + t[1], z0), (x1, y + t[2], z1), (x0, y + t[0] - t[1] + t[2], z1)]
        b.quad(c, "MI_Hos_GlassWet", uv=[(u0 + p[0], v0 + p[2]) for p in c])


@mesh("Hospital")
def SM_Hos_WindowBars_260(b):
    """Security bars for the Ward_After variant, fixed to the reveal on the room side."""
    m = "MI_Hos_Rust"
    for z in (SILL + .12, 1.9, HEAD - .12):
        b.box((WX1 - WX0, .008, .04), ((WX0 + WX1) / 2, .06, z), m, bevel=.002)
    n = 19
    for i in range(1, n):
        x = WX0 + (WX1 - WX0) * i / n
        bow = b.rng.uniform(-.006, .006)
        b.tube([(x, .06, SILL + .005), (x + bow, .06, 1.9), (x, .06, HEAD - .005)], .0085, m, 8)


@mesh("Hospital")
def SM_Hos_WindowBoards_260(b):
    """Planks and a ply sheet nailed over the opening from the room side; gaps leak light."""
    r = b.rng
    z = SILL + .03
    while z < HEAD - .05:
        h = r.uniform(.14, .23)
        if r.random() > .10:
            b.box((WX1 - WX0 + r.uniform(-.02, .12), .022, h - .012), ((WX0 + WX1) / 2 + r.uniform(-.02, .02), -.014 - .02 * (r.random() < .3), z + h / 2), "MI_Hos_Plank", rot=(0, r.uniform(-1.6, 1.6), 0), bevel=.003, grain=0)
        z += h
    for x in (WX0 + .35, WX1 - .42):
        b.box((.09, .022, HEAD - SILL - .1), (x, -.040, (HEAD + SILL) / 2), "MI_Hos_Plank", rot=(0, r.uniform(-2, 2), 0), bevel=.003, grain=2)


# ------------------------------------------------------------------ floors and ceilings (4 x 4 m, pivot corner, +X +Y)
def plane4(mat, up, lx=4.0, ly=4.0):
    def f(b):
        c = [(0, -ly, 0), (lx, -ly, 0), (lx, 0, 0), (0, 0, 0)]
        if not up:
            c = c[::-1]
        b.quad(c, mat, uv=[(p[0], p[1]) for p in c], sub=(4, 4))
    return f


add("SM_Hos_Floor_400", plane4("MI_Hos_Terrazzo", True), "Hospital")
add("SM_Hos_FloorTile_400", plane4("MI_Hos_FloorTile", True), "Hospital")
add("SM_Hos_FloorConcrete_400", plane4("MI_Hos_Concrete", True), "Hospital")
add("SM_Hos_Ceiling_400", plane4("MI_Hos_Ceiling", False), "Hospital")


@mesh("Hospital")
def SM_Hos_Threshold(b):
    """Worn brass-edged stone threshold under a door (pivot = door hinge, spans the 107 cm opening)."""
    b.box((1.19, .24, .012), (.53, .10, .004), "MI_Hos_StoneDark", bevel=.004, grain=0)


# ------------------------------------------------------------------ doors (pivot = hinge at floor, leaf along +X, opens towards +Y)
LW, LH, LT = 1.05, 2.10, .044


@mesh("Hospital")
def SM_Hos_DoorFrame(b):
    """Pressed steel frame, wraps a 20 cm wall; stops keep light out."""
    m = "MI_Hos_MetalGreen"
    x0, x1, h = -.010, LW + .010, LH + .012
    for x, s in ((x0, -1), (x1, 1)):
        b.box((.050, .245, h + .05), (x + s * .025, .10, (h + .05) / 2), m, bevel=.004)
        b.box((.075, .014, h + .065), (x + s * .042, -.020, (h + .065) / 2), m, bevel=.004)
        b.box((.075, .014, h + .065), (x + s * .042, .222, (h + .065) / 2), m, bevel=.004)
        b.box((.018, .035, h), (x - s * .006, LT + .022, h / 2), m, bevel=.002)
    b.box((x1 - x0 + .10, .245, .050), ((x0 + x1) / 2, .10, h + .025), m, bevel=.004)
    for y in (-.020, .222):
        b.box((x1 - x0 + .158, .014, .075), ((x0 + x1) / 2, y, h + .042), m, bevel=.004)
    b.box((x1 - x0, .035, .018), ((x0 + x1) / 2, LT + .022, h - .006), m, bevel=.002)
    for z in (.25, 1.05, 1.86):
        b.cyl(.009, .11, (-.006, -.006, z), "MI_Prop_Alu", seg=12)
    b.box((.003, .022, .16), (x1 - .001, LT / 2, 1.0), "MI_Prop_Alu", bevel=.001)


def leaf(plate, vision=True):
    def f(b):
        m = "MI_Hos_Door"
        wx0, wx1, wz0, wz1 = .165, .325, 1.42, 2.00            # tall narrow vision panel on the hinge side
        xs = (0, wx0, wx1, LW) if vision else (0, LW)
        zs = (.008, wz0, wz1, LH) if vision else (.008, LH)
        uv = lambda x, z: (x / LW, z / LH)
        for s in (0, 1):
            y = 0 if s == 0 else LT
            for i in range(len(xs) - 1):
                for j in range(len(zs) - 1):
                    if vision and i == 1 and j == 1:
                        continue
                    c = [(xs[i], y, zs[j]), (xs[i + 1], y, zs[j]), (xs[i + 1], y, zs[j + 1]), (xs[i], y, zs[j + 1])]
                    if s:
                        c = [c[1], c[0], c[3], c[2]]
                    b.quad(c, m, uv=[uv(p[0], p[2]) for p in c])
        E = [((0, LT, zs[0]), (0, 0, zs[0]), (0, 0, LH), (0, LT, LH)), ((LW, 0, zs[0]), (LW, LT, zs[0]), (LW, LT, LH), (LW, 0, LH)),
             ((0, 0, LH), (LW, 0, LH), (LW, LT, LH), (0, LT, LH)), ((0, LT, zs[0]), (LW, LT, zs[0]), (LW, 0, zs[0]), (0, 0, zs[0]))]
        for c in E:
            b.quad(c, m, uv=[(p[0] / LW * .98 + .01 + (p[1] - LT / 2) * .3 / LW, p[2] / LH) for p in c])
        for y in (-.0015, LT + .0015):
            b.box((LW - .09, .003, .28), (LW / 2, y, .165), "MI_Hos_MetalGreenWorn", bevel=.001, grain=0)     # kick plate
            for x in (.07, LW / 2, LW - .07):
                for z in (.045, .285):
                    screw(b, (x, y + (-.0015 if y < 0 else .0015), z), .004, (90 if y < 0 else -90, 0, 0))
        if vision:
            cx, cz, w, h = (wx0 + wx1) / 2, (wz0 + wz1) / 2, wx1 - wx0, wz1 - wz0
            for y in (-.004, LT + .004):
                for x in (wx0 - .006, wx1 + .006):
                    b.box((.022, .010, h + .034), (x, y, cz), "MI_Hos_MetalGreen", bevel=.003)
                for z in (wz0 - .006, wz1 + .006):
                    b.box((w + .034, .010, .022), (cx, y, z), "MI_Hos_MetalGreen", bevel=.003)
            b.box((w, .006, h), (cx, LT / 2, cz), "MI_Hos_GlassWired", bevel=0)
        for y, s in ((-.0012, 1), (LT + .0012, -1)):
            b.box((.052, .0024, .235), (LW - .08, y, 1.0), "MI_Prop_Chrome", bevel=.001)       # long back plate
            b.cyl(.008, .003, (LW - .08, y - s * .002, .925), "MI_Prop_PlasticBlack", (90, 0, 0), 12, .0005)
            for z in (.895, 1.105):
                screw(b, (LW - .08, y - s * .0012, z), .0035, (90 * s, 0, 0))
        b.box((.003, .024, .20), (LW + .0005, LT / 2, 1.0), "MI_Prop_Alu", bevel=.0008)
        b.box((.012, .012, .024), (LW + .004, LT / 2, 1.0), "MI_Prop_Chrome", bevel=.002)
        if plate:
            w, h, cx, cz = .200, .150, .60, 1.70
            for y, s in ((0, 1), (LT, -1)):
                b.box((w, .003, h), (cx, y - s * .0025, cz), "MI_Hos_MetalCream", bevel=.0012)
                c = [(cx - s * w / 2, y - s * .0043, cz - h / 2), (cx + s * w / 2, y - s * .0043, cz - h / 2), (cx + s * w / 2, y - s * .0043, cz + h / 2), (cx - s * w / 2, y - s * .0043, cz + h / 2)]
                b.quad(c, plate)
                for x in (cx - .088, cx + .088):
                    for z in (cz - .063, cz + .063):
                        screw(b, (x, y - s * .004, z), .0035, (90 * s, 0, 0), "MI_Hos_Rust")
        b.rng.seed(3)
    return f


add("SM_Hos_DoorLeaf_207", leaf("MI_Sign_Room207"), "Hospital")
add("SM_Hos_DoorLeaf", leaf(None), "Hospital")
add("SM_Hos_DoorLeafBlind", leaf(None, False), "Hospital")


@mesh("Hospital", collision="none")
def SM_Hos_DoorHandle(b):
    """Lever pair on one spindle; pivot = spindle at the hinge-side plane of the leaf, lever points to the hinge (-X)."""
    m = "MI_Prop_Chrome"
    for y, s in ((0, 1), (LT, -1)):
        b.cyl(.013, .012, (0, y - s * .006, 0), m, (90, 0, 0), 18)
        b.tube([(0, y, 0), (0, y - s * .052, 0), (-.125, y - s * .052, -.004)], .0092, m, 12, .018, 6)
        b.lathe([(.0092, 0), (.0096, .003), (.006, .010), (0, .011)], (-.125, y - s * .052, -.004), m, (0, -90, 0), 12)


# ------------------------------------------------------------------ services
@mesh("Hospital", collision="box")
def SM_Hos_Radiator(b):
    """Column cast-iron radiator, 14 sections, 60 cm high on feet, with valve and tail pipe. Pivot floor centre, back at y=-0.10."""
    m, n, p = "MI_Hos_RadiatorPaint", 14, .060
    L = n * p
    z0, z1 = .10, .74
    for i in range(n):
        x = -L / 2 + p * (i + .5)
        for y in (-.062, 0, .062):
            b.tube([(x, y, z0 + .03), (x, y, z1 - .03)], .0165, m, 10, caps=False)
        for z in (z0 + .035, z1 - .035):
            b.lathe([(0, -.022), (.030, -.022), (.038, -.014), (.038, .014), (.030, .022), (0, .022)], (x, 0, z), m, (0, 90, 0), 16, scale=(1, 2.45, 1))
        if i in (1, n - 2):
            for y in (-.05, .05):
                b.lathe([(.022, 0), (.024, .012), (.015, .06), (.017, .11)], (x, y, 0), m, seg=10)
    for z in (z0 + .035, z1 - .035):
        for s in (-1, 1):
            b.cyl(.024, .022, (s * (L / 2 + .008), 0, z), m, (0, 90, 0), 6, .002)
    x = -L / 2 - .02
    b.cyl(.020, .055, (x - .035, 0, z1 - .035), "MI_Prop_Brass", (0, 90, 0), 8)
    b.lathe([(.012, 0), (.024, .006), (.026, .022), (.018, .034), (0, .036)], (x - .045, 0, z1 - .012), "MI_Prop_PlasticBlack", seg=12)
    pi = "MI_Hos_RadiatorPaint"
    b.tube([(x - .05, 0, z1 - .035), (x - .15, 0, z1 - .035), (x - .15, .055, z1 - .035), (x - .15, .055, .24), (x - .62, .055, .24)], .0145, pi, 12, .045, 6)
    b.tube([(x, 0, z0 + .035), (x - .08, 0, z0 + .035), (x - .08, .055, z0 + .035), (x - .62, .055, z0 + .035)], .0145, pi, 12, .04, 6)
    for z in (.24, z0 + .035):
        b.cyl(.021, .035, (x - .40, .055, z), "MI_Hos_Rust", (0, 90, 0), 8)
        b.box((.02, .03, .05), (x - .55, .085, z), "MI_Hos_Rust", bevel=.003)


def pipes(L, spec, seed):
    def f(b):
        for y, z, r, m in spec:
            pts = [(L * i / 8, y + (b.rng.uniform(-.003, .003) if 0 < i < 8 else 0), z + (b.rng.uniform(-.006, .002) if 0 < i < 8 else 0)) for i in range(9)]
            b.tube(pts, r, m, 12)
            for x in (.5, L / 2 + .3, L - .5):
                b.tube([(x, y, z), (x, y, 0)], .004, "MI_Hos_Rust", 6, caps=False)
                b.cyl(r + .004, .018, (x, y, z), "MI_Hos_Rust", (0, 90, 0), 12, .001)
            b.cyl(r + .006, .05, (L * .27, y, z), m, (0, 90, 0), 10)
    return f


# hung below z=0 (ceiling plane), running along +X, y towards the room
add("SM_Hos_PipesCeil_400", pipes(4.0, [(-.075, -.085, .020, "MI_Hos_MetalCream"), (-.135, -.075, .012, "MI_Hos_MetalGrey"), (-.19, -.080, .016, "MI_Hos_Rust")], 1), "Hospital")
add("SM_Hos_Conduit_400", pipes(4.0, [(0, -.028, .0105, "MI_Hos_MetalGrey")], 2), "Hospital")


@mesh("Hospital")
def SM_Hos_ConduitSwitch(b):
    """Vertical conduit from the ceiling to an old rotary switch at 1.35 m. Pivot on the wall face at the floor."""
    b.tube([(0, -.018, HW), (0, -.018, 1.44)], .0095, "MI_Hos_MetalCream", 10)
    b.cyl(.0135, .035, (0, -.018, 2.05), "MI_Hos_MetalCream", seg=10)
    for z in (2.8, 1.75):
        b.box((.045, .004, .016), (0, -.004, z), "MI_Hos_Rust", bevel=.001)
        b.cyl(.0125, .014, (0, -.018, z), "MI_Hos_Rust", seg=10)
    b.box((.095, .042, .125), (0, -.021, 1.38), "MI_Prop_PlasticBeige", bevel=.007, seg=3)
    b.lathe([(.021, 0), (.021, .008), (.017, .012), (0, .012)], (0, -.042, 1.38), "MI_Prop_PlasticBlack", (90, 0, 0), 20)
    b.box((.007, .018, .030), (0, -.058, 1.38), "MI_Prop_PlasticBlack", bevel=.002, rot=(0, 18, 0))
    for z in (1.33, 1.43):
        screw(b, (0, -.042, z), .004)


@mesh("Hospital", collision="none")
def SM_Hos_Fluoro(b):
    """Twin-lamp batten with bent white reflector, blackened tube ends. Pivot at the ceiling, tubes along X, hangs 9 cm."""
    m, L = "MI_Hos_MetalCream", 1.12
    for x in (-.35, .35):
        b.cyl(.007, .035, (x, 0, -.0175), "MI_Hos_Rust", seg=8)
    b.box((L, .070, .038), (0, 0, -.052), m, bevel=.004)
    for s in (-1, 1):
        a = [(-L / 2, s * .034, -.036), (L / 2, s * .034, -.036), (L / 2, s * .100, -.066), (-L / 2, s * .100, -.066)]
        b.quad(a if s < 0 else a[::-1], m, uv="box", double=True, sub=(10, 1))
        b.box((L, .004, .012), (0, s * .100, -.071), m, bevel=.001)
        b.box((.014, .204, .044), (s * L / 2, 0, -.055), m, bevel=.003)
        for y in (-.042, .042):
            b.box((.018, .026, .044), (s * (L / 2 - .016), y, -.088), "MI_Prop_PlasticBeige", bevel=.004)
    for y, e in ((-.042, "MI_Hos_TubeOn"), (.042, "MI_Hos_TubeOn")):
        r = .0125
        b.lathe([(r, -(L / 2 - .10)), (r, L / 2 - .10)], (0, y, -.092), e, (0, 90, 0), 14)
        for s in (-1, 1):
            b.cyl(r, .075, (s * (L / 2 - .0625), y, -.092), "MI_Hos_TubeEnd", (0, 90, 0), 14, .0005)


@mesh("Hospital", collision="none")
def SM_Hos_HangCable(b):
    """Loose flex: leaves the lamp, sags 75 cm and is caught on a clip 0.85 m away. Pivot = first end at the ceiling."""
    pts = [(0, 0, -.09)]
    w, d = .85, .72
    for i in range(1, 25):
        t = i / 24
        pts.append((w * t + .02 * math.sin(t * 9), .05 * math.sin(t * 3.1), -.09 * (1 - t) - 4 * d * t * (1 - t) * (1.12 - .3 * t) - .02 * t))
    b.tube(pts, .0042, "MI_Prop_RubberCream", 8)
    b.box((.02, .02, .012), (w, .05 * math.sin(3.1), -.012), "MI_Prop_Alu", bevel=.002)


@mesh("Hospital", collision="none")
def SM_Hos_EmergencyLamp(b):
    """Red bulkhead lamp. Pivot on the wall/bracket plane, faces +Y."""
    b.box((.24, .055, .11), (0, -.0275, 0), "MI_Hos_MetalGrey", bevel=.008)
    b.box((.20, .030, .075), (0, -.066, 0), "MI_Hos_RedLens", bevel=.010, seg=3)
    for x in (-.06, 0, .06):
        b.tube([(x, -.055, .045), (x, -.088, .040), (x, -.088, -.040), (x, -.055, -.045)], .0022, "MI_Hos_Rust", 6, .01)
    b.tube([(.10, -.02, .05), (.10, -.02, .16)], .006, "MI_Hos_MetalGrey", 8)


def rail(L):
    def f(b):
        b.box((L, .028, .15), (L / 2, -.030, .925), "MI_Hos_WoodDark", bevel=.006, seg=3, grain=0, cuts=0)
        for x in ((.12, L - .12) if L < 1.5 else (.15, L / 2, L - .15)):
            b.box((.05, .017, .06), (x, -.0085, .925), "MI_Hos_Rust", bevel=.002)
            for z in (.885, .965):
                screw(b, (x, -.044, z), .005)
    return f


for L in (2.8, 2.0, 1.0, .4):
    add(f"SM_Hos_Rail_{int(L * 100):03d}", rail(L), "Hospital")


if __name__ == "__main__":
    build(sys.argv[1:], __file__)
