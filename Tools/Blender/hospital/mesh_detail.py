"""Small architectural parts that tie the corridor together: ceiling cove, clipped cables, junction box, sockets, debris along the skirting.
Wall parts: pivot on the wall face, +X along the wall, front +Y (UE). mesh_detail.py [name filter ...] [--force]"""
from hos import *
import numpy as np


def surf(b, P, mat, uv, flip=False, smooth=True):
    """Smooth grid P[i][k] of points with shared vertices."""
    bm, lay, si = b.bm, b.bm.loops.layers.uv["UV0"], b.slot(mat)
    V = [[bm.verts.new(p) for p in row] for row in P]
    for i in range(len(P) - 1):
        for k in range(len(P[0]) - 1):
            ix = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
            f = bm.faces.new([V[a][c] for a, c in (ix[::-1] if flip else ix)])
            f.material_index, f.smooth = si, smooth
            for lp, (a, c) in zip(f.loops, ix[::-1] if flip else ix):
                lp[lay].uv = uv(a, c)


def fan(b, c, mat):
    f = b.bm.faces.new([b.bm.verts.new(p) for p in c])
    f.material_index = b.slot(mat)
    for lp in f.loops:
        lp[b.bm.loops.layers.uv["UV0"]].uv = (lp.vert.co.y, lp.vert.co.z)


def cove(L, seed, r=.045):
    """Plaster cove between wall and ceiling, cast in pieces; hairline gaps at the joints, two spots where it has fallen off. Pivot at the ceiling line."""
    def f(b):
        g = np.random.default_rng(seed)
        prof = [(0, 0), (0, -r)] + [(r - r * math.cos(t), -r + r * math.sin(t)) for t in np.linspace(.12, math.pi / 2 - .12, 6)] + [(r, 0)]
        x, holes = 0.0, sorted(g.uniform(.3, L - .5, 2))
        while x < L - .01:
            x1 = min(L, x + g.uniform(.45, 1.05))
            for h in holes:
                if x < h < x1:
                    x1 = h
            w = g.uniform(-.0015, .0015)
            n = max(2, round((x1 - x) / .12))
            rows = []
            for i in range(n + 1):
                xx = x + .0012 + (x1 - x - .0024) * i / n
                rough = .004 if i in (0, n) else .0012
                rows.append([(xx + g.uniform(-1, 1) * rough, -(p + w + g.uniform(-1, 1) * .0012 * (p > .002)), q + g.uniform(-1, 1) * .0012 * (q < -.002)) for p, q in prof])
            surf(b, rows, "MI_Hos_Cove", lambda i, k: (rows[i][k][0], k * .012))
            fan(b, rows[0][::-1], "MI_Hos_FlakeBack")
            fan(b, rows[n], "MI_Hos_FlakeBack")
            x = x1 + (g.uniform(.08, .22) if any(abs(x1 - h) < 1e-6 for h in holes) else 0)
    return f


add("SM_Hos_Cove_400", cove(4.0, 3), "Hospital", collision="none")
add("SM_Hos_Cove_288", cove(2.88, 8), "Hospital", collision="none")


@mesh("Hospital", collision="none")
def SM_Hos_CableRun_400(b):
    """Two rubber cables on nailed clips, added long after the building: slight slack between the clips, one clip has let go. Pivot on the wall, cable at z = 0."""
    g = np.random.default_rng(5)
    clips = [.12 + .47 * i + g.uniform(-.05, .05) for i in range(9)]
    lost = 5
    for z0, r, m in ((0, .0048, "MI_Hos_MetalBlack"), (-.017, .0034, "MI_Prop_CableGrey")):
        pts = [(0, -.009, z0)]
        xs = [0] + [c for i, c in enumerate(clips) if i != lost] + [4.0]
        for a, c in zip(xs, xs[1:]):
            sag = (.055 if a < clips[lost] < c else g.uniform(.002, .007)) * (1.15 if z0 else 1)
            for t in (.2, .4, .6, .8):
                pts.append((a + (c - a) * t, -.009 - .008 * (sag > .03) * math.sin(math.pi * t), z0 - sag * 4 * t * (1 - t)))
            pts.append((c, -.009, z0))
        b.tube(pts, r, m, 8)
    for i, c in enumerate(clips):
        if i == lost:
            b.cyl(.0022, .014, (c, -.007, .006), "MI_Hos_Rust", (90, 0, 14), 8)       # the nail stayed
            continue
        b.box((.013, .0165, .030), (c, -.0085, -.008), "MI_Prop_CableGrey", (0, g.uniform(-5, 5), 0), bevel=.0025)
        b.cyl(.0034, .003, (c, -.0175, .012), "MI_Hos_Rust", (90, 0, 0), 10, .0008)


@mesh("Hospital", collision="none")
def SM_Hos_JunctionBox(b):
    """Cast junction box 11 x 11 x 5 cm. One lid screw is gone, the lid hangs a little open; cable glands left and right."""
    m = "MI_Hos_MetalGrey"
    b.box((.110, .042, .110), (0, -.021, 0), m, bevel=.006, seg=3)
    b.box((.104, .005, .104), (.002, -.0475, -.001), m, (3.0, 2.0, 0), bevel=.002)
    for i, (x, z) in enumerate(((-.041, .041), (.041, .041), (-.041, -.041), (.041, -.041))):
        if i != 3:
            b.cyl(.0042, .003, (x, -.0515, z), "MI_Prop_Alu", (90, 0, 0), 12, .001)
            b.box((.0066, .0012, .0011), (x, -.0532, z), "MI_Hos_MetalBlack", (0, 33 * i + 10, 0), bevel=0)
        else:
            b.cyl(.0030, .001, (x, -.0500, z), "MI_Hos_MetalBlack", (90, 0, 0), 10, 0)
    for s in (-1, 1):
        b.cyl(.011, .020, (s * .063, -.020, .014), m, (0, 90, 0), 16, .002)
        b.cyl(.0085, .010, (s * .077, -.020, .014), "MI_Prop_CableGrey", (0, 90, 0), 14, .002)
        b.tube([(s * .070, -.020, .014), (s * .115, -.017, .012), (s * .150, -.009, 0)], .0048, "MI_Hos_MetalBlack", 8, .01)


@mesh("Hospital", collision="none")
def SM_Hos_Socket(b):
    """Round surface socket from the sixties, cracked bakelite body, two pin holes, earth clips; steel conduit from below the skirting."""
    m = "MI_Prop_Bakelite"
    b.lathe([(.042, 0), (.043, .012), (.040, .026), (.0365, .030), (.030, .030), (.0225, .028), (.0205, .0125), (0, .0125)], (0, 0, 0), m, (90, 0, 0), 40)
    b.cyl(.044, .006, (0, -.003, 0), "MI_Hos_StoneDark", (90, 0, 0), 32, .001)
    for x in (-.0095, .0095):
        b.cyl(.0026, .0012, (x, -.0130, 0), "MI_Hos_MetalBlack", (90, 0, 0), 12, 0)
    for z in (-.0165, .0165):
        b.box((.0045, .010, .0016), (0, -.0190, z), "MI_Prop_Alu", bevel=.0004)
    b.cyl(.0030, .002, (0, -.0136, 0), "MI_Hos_Rust", (90, 0, 0), 10, .0006)
    b.tube([(0, -.010, -.040), (0, -.010, -.300)], .0080, "MI_Hos_MetalGrey", 12)
    b.box((.036, .019, .014), (0, -.0095, -.170), "MI_Hos_Rust", bevel=.002)


def debris(seed, L=1.6):
    """What fell off the wall: plaster crumbs and curled paint in a wedge along the skirting. Pivot on the floor at the wall face."""
    def f(b):
        g = np.random.default_rng(seed)
        c = g.uniform(.4, L - .4, 3)
        for i in range(95):
            x = float(np.clip(g.normal(g.choice(c), .20), .03, L - .03))
            y = .022 + min(.42, g.exponential(.075))
            s = float(np.clip(g.lognormal(-4.75, .55), .0035, .040))
            h = s * g.uniform(.35, .75)
            b.box((s, s * g.uniform(.55, 1), h), (x, -y, h * .42), "MI_Hos_Rubble" if g.random() < .7 else "MI_Hos_FlakeBack",
                  (g.uniform(-14, 14), g.uniform(-14, 14), g.uniform(0, 360)), bevel=min(.0015, s * .08), seg=1, jitter=s * .16)
        for i in range(26):                                                      # paint flakes: thin, curled, lying or leaning
            x = float(np.clip(g.normal(g.choice(c), .25), .05, L - .05))
            y, s, an, k = .03 + min(.5, g.exponential(.10)), g.uniform(.012, .042), g.uniform(0, 6.28), g.uniform(.10, .30)
            q = [[None] * 4 for _ in range(4)]
            for u in range(4):
                for v in range(4):
                    p, w = (u / 3 - .5) * s * (1 + .3 * math.sin(v * 2 + i)), (v / 3 - .5) * s * .7 * (1 + .3 * math.cos(u * 3 + i))
                    q[u][v] = (x + p * math.cos(an) - w * math.sin(an), -(y + p * math.sin(an) + w * math.cos(an)), .0012 + (p * p) / s * k * 4)
            m = "MI_Hos_FlakeFront" if g.random() < .6 else "MI_Hos_FlakeBack"
            surf(b, q, m, lambda a, c: q[a][c][:2], flip=False)
            surf(b, q, "MI_Hos_FlakeBack", lambda a, c: q[a][c][:2], flip=True)
    return f


for i in range(3):
    add(f"SM_Hos_DebrisStrip_{'ABC'[i]}", debris(20 + i), "Hospital", collision="none")

if __name__ == "__main__":
    build(sys.argv[1:], __file__)
