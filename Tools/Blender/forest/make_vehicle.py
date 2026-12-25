"""Original generic 1980s/90s three-box saloon with full interior, plus the derelict ambulance van.
Local frame: Blender +X = forward, +Y = driver (left) side, origin = ground under the middle of the car.
Separate meshes: body, interior, windshield, 4 doors, trunk lid, steering wheel, 2 wipers, needles, mirror, wheel. Pivots are listed in PARTS
(written to .cache/vehicle_parts.json and used by make_layout.py)."""
import json
import math
import sys
from geo import *
from mathutils import Vector, Matrix
import bmesh

PAINT, PLAST, SMOOTH, RUB, CHR, STEEL, GLASS, FAB = "MI_Veh_Paint", "MI_Veh_Plastic", "MI_Veh_PlasticSmooth", "MI_Veh_Rubber", "MI_Veh_Chrome", "MI_Veh_Steel", "MI_Veh_Glass", "MI_Veh_Fabric"
FA, RA, WR = 1.32, -1.20, .300                       # axles, wheel radius
CL = (.94, .955)                                     # cowl x, z
ss = lambda a, b, x: np.clip((np.asarray(x, float) - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def Yb(x, z):
    """Half width of the lower body."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    pl = .835 - .085 * np.clip((x - 1.15) / .95, 0, 1) ** 2.3 - .075 * np.clip((-1.2 - x) / .95, 0, 1) ** 2.3
    return pl - .060 * np.clip((.60 - z) / .38, 0, 1) ** 1.8 - .055 * np.clip((z - .66) / .30, 0, 1) ** 1.9 + .006 * np.exp(-((z - .655) / .012) ** 2)


Zb = lambda x: np.interp(x, [-2.14, -1.52, -1.0, .94, 1.5, 2.06], [.915, .955, .955, .955, .875, .765])       # belt / hood / deck edge height


def arch(x, lo):
    z = np.full(np.shape(x), float(lo))
    for c in (FA, RA):
        q = .365 ** 2 - (np.asarray(x) - c) ** 2; z = np.where(q > 0, np.maximum(z, .295 + np.sqrt(np.clip(q, 0, None))), z)
    return z


def xs(a, b, n):
    p = list(np.linspace(a, b, n))
    for c in (FA, RA):
        p += [c + .365 * math.cos(t) for t in np.linspace(0, np.pi, 17)]
    p = np.array(sorted(q for q in p if min(a, b) - 1e-6 <= q <= max(a, b) + 1e-6)); return p[np.r_[True, np.diff(p) > .004]]


def shell(g, P, mat, th=.022, inner=None, uv=None, ed=.004, flip=False):
    """Outer skin with a rolled 4 mm edge and folded return. P (nu,nv,3), normal = dU x dV (flip to invert)."""
    P = np.asarray(P, float)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))) * (-1 if flip else 1)
    e = np.zeros(P.shape[:2]); e[0] = e[-1] = 1; e[:, 0] = e[:, -1] = 1
    rx, ry, rz = (np.ptp(P[..., k]) for k in range(3)); uv = (np.stack([P[..., 1], P[..., 2]], -1) if rx < .25 * ry else np.stack([P[..., 0], P[..., 2] if rz > ry * .5 else P[..., 1]], -1)) if uv is None else uv
    Q = np.pad(P, ((1, 1), (1, 1), (0, 0)), mode="edge"); NN = np.pad(N, ((1, 1), (1, 1), (0, 0)), mode="edge"); U = np.pad(uv, ((1, 1), (1, 1), (0, 0)), mode="edge"); k = np.zeros(Q.shape[:2]); k[0] = k[-1] = 1; k[:, 0] = k[:, -1] = 1
    Q = Q - NN * (k * th)[..., None]; R = P.copy()                                      # pull the visible border slightly towards the inside for a soft highlight
    g.grid(Q, U, mat, flip=flip); g.grid(P - N * th, uv, inner or mat, flip=not flip)


def mir(P):
    return np.asarray(P) * [1, -1, 1]


def tube_box(g, pts, w, h, mat, up=(0, 0, 1), r=.35, seg=3):
    """Rounded rectangular bar along a polyline (w sideways, h along up)."""
    P = np.asarray(pts, float); n = len(P); T = unit(np.gradient(P, axis=0)); w = np.broadcast_to(w, n); h = np.broadcast_to(h, n); a = []
    for q in range(4):
        for k in range(seg + 1):
            t = (q + k / seg) * np.pi / 2; c, s = math.cos(t), math.sin(t); a.append((np.sign(round((math.cos(q * np.pi / 2 + np.pi / 4)), 6)) * (.5 - r / 2) + c * r / 2, np.sign(round(math.sin(q * np.pi / 2 + np.pi / 4), 6)) * (.5 - r / 2) + s * r / 2))
    a.append(a[0]); a = np.array(a); up = np.asarray(up, float); S = unit(np.cross(up, T)); U = np.cross(T, S)
    Q = P[:, None] + a[None, :, :1] * w[:, None, None] * S[:, None] + a[None, :, 1:] * h[:, None, None] * U[:, None]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    uv = np.stack(np.broadcast_arrays(s[:, None], (np.arange(len(a)) / len(a) * 2 * (w.mean() + h.mean()))[None]), -1); g.grid(Q, uv, mat)
    for i, f in ((0, True), (-1, False)):
        c = P[i]; ring = Q[i, :-1]; k = len(ring); g.add(np.vstack([ring, c]), np.array([[k, (j + 1) % k, j, j] if f else [k, j, (j + 1) % k, (j + 1) % k] for j in range(k)]), np.vstack([ring, c])[:, :2], mat)


def puff(g, c, size, mat, n=(3.2, 3.2, 3.2), res=14, bend=None, groove=0, axis=0):
    """Superellipsoid cushion; groove = stitched channels across `axis`."""
    s = np.tan(np.linspace(-np.pi / 4, np.pi / 4, res + 1)); a, b = np.meshgrid(s, s, indexing="ij"); o = np.ones_like(a); D = np.array(size) / 2
    for F in ((o, a, b), (-o, b, a), (b, o, a), (a, -o, b), (a, b, o), (b, a, -o)):
        d = np.stack(F, -1); r = (np.abs(d) ** 5).sum(-1) ** (-1 / 5); p = d * r[..., None]
        if groove:
            p = p * (1 - .05 * np.exp(-((((p[..., axis] + 1) * groove / 2) % 1 - .5) / .10) ** 2))[..., None]
        p = p * D
        if bend is not None:
            p = bend(p)
        ax = np.argmax(np.abs(d.reshape(-1, 3).mean(0))); u, v = [(1, 2), (0, 2), (0, 1)][ax]; q = p + c; g.grid(q, np.stack([q[..., u], q[..., v]], -1), mat)


def bx(mb, x, y, z, mat, bevel=.004, rot=(0, 0, 0), **k):
    """Box from ranges."""
    mb.box((abs(x[1] - x[0]), abs(y[1] - y[0]), abs(z[1] - z[0])), (sum(x) / 2, sum(y) / 2, sum(z) / 2), mat, rot, bevel, **k)


def join(name, parts):
    """Merge Geo / MB objects into one mesh, keep material slots."""
    obs = [p.finish(name + f"_{i}", 40) if isinstance(p, Geo) else p.finish(40) for i, p in enumerate(parts)]
    bm = bmesh.new(); mats = []
    out = bpy.data.meshes.new(name)
    for o in obs:
        me = o.data; mp = []
        for m in me.materials:
            n = m.name
            if n not in mats:
                mats.append(n)
            mp.append(mats.index(n))
        ix = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", ix); me.polygons.foreach_set("material_index", np.array(mp, np.int32)[ix]); bm.from_mesh(me)
    bm.to_mesh(out); bm.free()
    for n in mats:
        out.materials.append(bpy.data.materials[n])
    for o in obs:
        bpy.data.objects.remove(o)
    ob = bpy.data.objects.new(name, out); bpy.context.scene.collection.objects.link(ob); return ob


PARTS = {}


def part(name, parts, pivot, tag, coll="none", cat="Vehicle", **kw):
    o = join(name, parts); o.data.transform(Matrix.Translation(-Vector(pivot))); export(o, cat, coll, **kw)
    if tag:
        PARTS[tag] = {"asset": name, "pivot": [float(v) for v in pivot]}


# glasshouse key points (left side)
A0, A1 = np.array([.90, .765, .965]), np.array([.155, .615, 1.372])
B0, B1 = np.array([-.09, .775, .955]), np.array([-.16, .615, 1.385])
C0, C1 = np.array([-1.50, .755, .955]), np.array([-1.02, .605, 1.365])
D0, D1 = np.array([-1.02, .775, .955]), np.array([-.86, .61, 1.378])


def glass_quad(g, a, b, c, d, mat, nu=10, nv=8, bulge=(0, 0, 0), uvu=True):
    """a->b bottom, d->c top; UV 0..1."""
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij"); U, V = u[..., None], v[..., None]
    P = (np.asarray(a) * (1 - U) + np.asarray(b) * U) * (1 - V) + (np.asarray(d) * (1 - U) + np.asarray(c) * U) * V + np.array(bulge) * (4 * U * (1 - U))
    g.grid(P, np.stack([u, v], -1), mat); return P


def windshield_pts():
    lo, hi = np.array([.925, 0, .962]), np.array([.165, 0, 1.378]); return lo, hi


def body():
    g = Geo(); mb = bs.MB("b", 1)
    for sg in (1, -1):
        M = (lambda P: P) if sg > 0 else mir
        for a, b, lo in ((.985, 2.055, .27), (-2.10, -1.045, .27)):                      # front fender, rear quarter
            X = xs(a, b, 14); t = np.linspace(0, 1, 13); zl = arch(X, lo); zh = Zb(X) - .012; Z = zl[:, None] + (zh - zl)[:, None] * t; P = np.stack([np.broadcast_to(X[:, None], Z.shape), Yb(X[:, None], Z), Z], -1); shell(g, M(P), PAINT, flip=sg > 0)
        for c in (FA, RA):                                                                # rolled arch lip and black liner
            t = np.linspace(-.05, np.pi + .05, 25); x = c + .368 * np.cos(t); z = np.maximum(.27, .295 + .368 * np.sin(t)); y = Yb(x, z); g.tube(M(np.stack([x, y - .002, z], 1)), .008, PAINT, seg=6)
            x2 = np.stack([c + .40 * np.cos(t), c + .40 * np.cos(t)], 1); z2 = np.maximum(.24, .295 + .40 * np.sin(t)); L = np.stack([x2, np.stack([y - .02, np.full(25, .46)], 1), np.stack([z2, z2], 1)], -1); g.grid(M(L), L[..., :2], RUB, flip=sg > 0); g.grid(M(L), L[..., :2], RUB, flip=sg < 0)
        x = np.linspace(-.84, .97, 10); tube_box(g, M(np.stack([x, Yb(x, .24) - .03, np.full(10, .235)], 1)), .07, .085, PAINT)          # sill
        x = np.linspace(-1.06, .98, 12); z0 = np.linspace(0, 1, 2)
        for a, b, w in ((A0, A1, .052), (B0, B1, .055)):
            t = np.linspace(0, 1, 7)[:, None]; tube_box(g, M(a * (1 - t) + b * t + np.array([0, .012, 0]) * np.sin(t * np.pi)), w, .045, PAINT if a is A0 else SMOOTH, up=(0, 1, .3))
            tube_box(g, M(a * (1 - t) + b * t + np.array([-.018 if a is A0 else 0, -.030, -.012])), w * 1.15, .03, PLAST, up=(0, 1, .3))
        u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9), indexing="ij"); u, v = u[..., None], v[..., None]                # broad C pillar
        P = (C0 * (1 - u) + D0 * u) * (1 - v) + (C1 * (1 - u) + D1 * u) * v + np.array([0, .014, 0]) * np.sin(v * np.pi); shell(g, M(P), PAINT, .03, "MI_Veh_Headliner", flip=sg > 0)
        x = np.linspace(-1.04, .17, 14); rail = np.stack([x, np.interp(x, [-1.04, -.4, .17], [.603, .625, .617]), np.interp(x, [-1.04, -.4, .17], [1.366, 1.392, 1.376])], 1); tube_box(g, M(rail), .05, .035, PAINT); tube_box(g, M(rail - [0, .02, .02]), .06, .03, "MI_Veh_Headliner")
        tube_box(g, M(rail + [0, .024, .010]), .010, .012, RUB)
        mb.box((.03, .11, .045), (.60, sg * .80, 1.0), PLAST, bevel=.01); mb.box((.055, .17, .105), (.60, sg * .90, 1.025), PLAST, bevel=.022); mb.quad([(.571, sg * .90 + .072, .982), (.571, sg * .90 - .072, .982), (.571, sg * .90 - .072, 1.068), (.571, sg * .90 + .072, 1.068)], "MI_Veh_Mirror")
        # lamps
        x = 2.085
        mb.box((.05, .30, .13), (x - .015, sg * .55, .665), CHR, bevel=.012); mb.box((.03, .255, .105), (x + .004, sg * .54, .665), "MI_Veh_HeadLens", bevel=.012); mb.box((.05, .075, .115), (x - .022, sg * .715, .665), "MI_Veh_AmberLens", bevel=.012)
        for j, (mt, y0, w) in enumerate((("MI_Veh_TailLens", .60, .20), ("MI_Veh_AmberLens", .455, .075), ("MI_Veh_Mirror", .385, .055))):
            mb.box((.035, w, .13), (-2.128, sg * y0, .745), mt, bevel=.008)
        mb.box((.05, .39, .155), (-2.112, sg * .535, .745), RUB, bevel=.008)
        for k in range(2):
            mb.cyl(.012, .05, (.05, 0, 0), RUB) if False else None
    # hood, roof, rear deck frame
    X = np.linspace(.985, 2.06, 14); T = np.linspace(-1, 1, 19); Y = T[None] * (Yb(X, Zb(X)) - .012)[:, None]; Z = Zb(X)[:, None] + .038 * (1 - T[None] ** 2) * (1 - .3 * ss(1.6, 2.06, X))[:, None] + .010 * np.exp(-((np.abs(T[None]) - .55) / .05) ** 2); shell(g, np.stack([np.broadcast_to(X[:, None], Z.shape), Y, Z], -1), PAINT)
    X = np.linspace(-1.02, .165, 14); wy = np.interp(X, [-1.02, -.4, .165], [.598, .618, .612]); Z = np.interp(X, [-1.02, -.75, -.4, 0, .165], [1.372, 1.398, 1.405, 1.395, 1.380])[:, None] + .036 * (1 - T[None] ** 2); P = np.stack([np.broadcast_to(X[:, None], Z.shape), T[None] * wy[:, None], Z], -1); shell(g, P, PAINT, .012, "MI_Veh_Headliner")
    g.grid(P - [0, 0, .035], P[..., :2], "MI_Veh_Headliner", flip=True)
    for x, w, z in ((.945, .745, .958), (-1.475, .74, .945)):                                # cowl and parcel edge
        y = np.linspace(-w, w, 11); tube_box(g, np.stack([np.full(11, x) - (.02 * (y / w) ** 2 if x > 0 else 0), y, np.full(11, z) + .025 * (1 - (y / w) ** 2)], 1), .09 if x > 0 else .06, .03, SMOOTH if x > 0 else PAINT)
    glass_quad(g, (-1.47, .70, .985), (-1.47, -.70, .985), (-1.045, -.56, 1.372), (-1.045, .56, 1.372), GLASS, bulge=(-.03, 0, .02))
    for pts in ([(-1.475, .715, .975), (-1.04, .575, 1.378), (-1.04, -.575, 1.378), (-1.475, -.715, .975)], [(.935, .735, .958), (.165, .575, 1.378), (.165, -.575, 1.378), (.935, -.735, .958)]):
        P = np.array(pts); q = np.concatenate([np.linspace(P[i], P[i + 1], 9)[(1 if i else 0):] for i in range(3)]); g.tube(q, .009, RUB, seg=6)
    # nose, tail, bumpers
    y = np.linspace(-1, 1, 21)
    for sx, x0, za, zb in ((1, 2.068, .55, .765), (-1, -2.105, .55, .915)):
        z = np.linspace(za, zb, 5); Yh = Yb(x0, z); P = np.stack([np.broadcast_to((x0 - sx * .075 * np.abs(y) ** 3.2)[:, None], (21, 5)), y[:, None] * Yh[None], np.broadcast_to(z[None], (21, 5))], -1); shell(g, P, PAINT, flip=sx < 0)
        p = np.stack([x0 + sx * (.055 - .10 * np.abs(y) ** 4), y * .855, np.full(21, .445)], 1); tube_box(g, p, .13, .165, PLAST, r=.5); tube_box(g, p + [sx * .052, 0, .02], .045, .035, SMOOTH)
        p = np.stack([x0 - sx * (.03 + .08 * np.abs(y) ** 4), y * .80, np.full(21, .315)], 1); tube_box(g, p, .05, .12, PLAST)
        for sg in (1, -1):                                                                  # bumper ends wrap to the arch
            e = np.array([[x0 + sx * -.04, sg * .845, .445], [x0 - sx * .16, sg * .845, .445], [x0 - sx * .32, sg * .835, .445]]); tube_box(g, e, .05, .16, PLAST, r=.5)
    mb.box((.04, .74, .125), (2.075, 0, .665), RUB, bevel=.006)
    for k in range(6):
        mb.box((.02, .74, .009), (2.098, 0, .615 + k * .020), SMOOTH, bevel=.002)
    mb.box((.012, .10, .03), (2.108, 0, .67), CHR, bevel=.004)
    A = 2048.; pl = [(20 / A, (1024 - 676) / 1024), (620 / A, (1024 - 676) / 1024), (620 / A, (1024 - 540) / 1024), (20 / A, (1024 - 540) / 1024)]
    mb.quad([(2.195, -.26, .39), (2.195, .26, .39), (2.195, .26, .505), (2.195, -.26, .505)], "MI_Veh_Decals", uv=pl); mb.quad([(-2.232, .26, .39), (-2.232, -.26, .39), (-2.232, -.26, .505), (-2.232, .26, .505)], "MI_Veh_Decals", uv=pl)
    # structure: floor, firewall, trunk tub, engine bay cover, exhaust
    bx(mb, (-2.02, 1.02), (-.72, .72), (.20, .235), RUB); bx(mb, (.985, 1.01), (-.74, .74), (.22, .90), RUB); bx(mb, (1.0, 2.03), (-.45, .45), (.25, .60), RUB)
    bx(mb, (-1.06, -1.03), (-.70, .70), (.24, .94), "MI_Veh_Headliner"); bx(mb, (-2.03, -1.05), (-.50, .50), (.40, .42), "MI_Veh_Headliner")
    for sg in (1, -1):
        bx(mb, (-2.03, -1.05), (sg * .50, sg * .52), (.40, .86), "MI_Veh_Headliner"); bx(mb, (-2.05, -1.50), (sg * .665, sg * .70), (.84, .90), PAINT)
    bx(mb, (-2.05, -2.03), (-.70, .70), (.40, .60), "MI_Veh_Headliner"); mb.cyl(.022, .30, (-2.10, -.45, .27), STEEL, (0, 90, 0))
    part("SM_Veh_Sedan_Body", [g, mb], (0, 0, 0), "Body", "complex")


def trunk():
    g = Geo(); mb = bs.MB("t", 2); X = np.linspace(-2.095, -1.515, 8); T = np.linspace(-1, 1, 15); Z = Zb(X)[:, None] + .022 * (1 - T[None] ** 2); shell(g, np.stack([np.broadcast_to(X[:, None], Z.shape), T[None] * (Yb(X, Zb(X)) - .10)[:, None], Z], -1), PAINT, .016, RUB)
    y = np.linspace(-.62, .62, 9); z = np.linspace(.925, .60, 5); P = np.stack([np.broadcast_to((-2.112 + .012 * (y / .62) ** 2)[:, None], (9, 5)), np.broadcast_to(y[:, None], (9, 5)), np.broadcast_to(z, (9, 5))], -1); shell(g, P[:, :3], PAINT, .016)
    mb.box((.018, .30, .035), (-2.128, 0, .845), CHR, bevel=.005); mb.cyl(.013, .012, (-2.137, 0, .80), CHR, (0, 90, 0))
    part("SM_Veh_Sedan_TrunkLid", [g, mb], (-1.515, 0, .955), "TrunkLid")


def door(name, a, b, front, sg, tag):
    g = Geo(); mb = bs.MB(name, 3); M = (lambda P: P) if sg > 0 else mir; X = xs(b, a, 14); t = np.linspace(0, 1, 13); zl = arch(X, .285); zh = Zb(X) - .002; Z = zl[:, None] + (zh - zl)[:, None] * t
    shell(g, M(np.stack([np.broadcast_to(X[:, None], Z.shape), Yb(X[:, None], Z), Z], -1)), PAINT, .03, RUB, flip=sg > 0)
    top = lambda x: np.interp(x, [-1.04, -.4, .17], [1.345, 1.369, 1.353]); yt = lambda z: np.interp(z, [.955, 1.38], [.775, .617])
    if front:
        W = np.array([[a - .10, .955], [.175, top(.175)], [b + .035, top(b)], [b + .025, .955]])
    else:
        W = np.array([[a - .025, .955], [a - .035, top(a)], [-.835, top(-.835)], [b + .03, .955]])
    F = np.stack([W[:, 0], yt(W[:, 1]), W[:, 1]], 1); q = np.concatenate([np.linspace(F[i], F[i + 1], 7)[(1 if i else 0):] for i in range(3)]); tube_box(g, M(q), .028, .030, SMOOTH, up=(0, 1, .37)); tube_box(g, M(q - [0, .014, .006]), .030, .014, PLAST, up=(0, 1, .37))
    glass_quad(g, *(M(p) for p in ((F[0], F[3], F[2], F[1]) if sg > 0 else (F[3], F[0], F[1], F[2]))), GLASS, bulge=(0, 0, 0))
    if front:
        k = a - .33; p0 = np.array([k, yt(.96), .96]); p1 = np.array([k, yt(top(.175) - .02 if k < .175 else 1.20), top(.175) - .02 if k < .175 else np.interp(k, [.175, a - .10], [top(.175), .955])]); tube_box(g, M(np.linspace(p0, p1, 4)), .016, .016, SMOOTH, up=(0, 1, .37))
    x0, x1 = min(X) + .015, max(X) - .015; yi = .725; n = 12                                                           # inner trim
    XX = np.linspace(x0, x1, n); zl = np.maximum(arch(XX, .31), .31); T = np.linspace(0, 1, 11); Z = zl[:, None] + (.945 - zl)[:, None] * T; Y = yi + .010 * np.cos(T * 9)[None] * (T[None] < .5); P = np.stack([np.broadcast_to(XX[:, None], Z.shape), np.broadcast_to(Y, Z.shape), Z], -1); g.grid(M(P[:, :6]), P[:, :6][..., [0, 2]], FAB if False else PLAST, flip=sg < 0); g.grid(M(P[:, 5:]), P[:, 5:][..., [0, 2]], PLAST, flip=sg < 0)
    XM = (x0 + x1) / 2 - .03; L = min(.62, x1 - x0 - .10)
    puff(g, np.array([XM, sg * (yi - .035), .665]), (L, .085, .075), PLAST, res=8); puff(g, np.array([XM + .06, sg * (yi - .012), .80]), (L * .8, .03, .12), FAB, res=8); bx(mb, (x0 + .01, x1 - .01), (sg * (yi - .02), sg * (yi + .055)), (.935, .962), PLAST, .010)
    bx(mb, (XM - .20, XM + .14), (sg * (yi - .055), sg * yi), (.33, .45), PLAST, .012)
    hx = x1 - .22; mb.cyl(.026, .025, (hx - .12, sg * (yi - .02), .575), PLAST, (90, 0, 0)); mb.box((.12, .012, .022), (hx - .17, sg * (yi - .040), .60), PLAST, (0, -25, 0), .005); mb.cyl(.011, .04, (hx - .22, sg * (yi - .055), .625), SMOOTH, (90, 0, 0))
    mb.box((.10, .012, .045), (hx - .02, sg * (yi - .008), .77), CHR, bevel=.005); mb.box((.07, .012, .018), (hx - .02, sg * (yi - .018), .77), SMOOTH, bevel=.004)
    hx = min(X) + .115; mb.box((.17, .022, .040), (hx, sg * (float(Yb(hx, .80)) + .006), .80), SMOOTH, bevel=.008); mb.box((.12, .012, .020), (hx, sg * (float(Yb(hx, .80)) + .018), .803), CHR, bevel=.004)
    x = np.linspace(min(X) + .01, max(X) - .01, 8); zz = .53; x = x[arch(x, .28) < zz - .04]; tube_box(g, M(np.stack([x, Yb(x, zz) + .006, np.full(len(x), zz)], 1)), .016, .045, SMOOTH)
    part(name, [g, mb], (a, sg * .80, .60), tag)


def interior():
    g = Geo(); mb = bs.MB("i", 4); T = np.linspace(-1, 1, 25)
    # carpet, tunnel, sills
    X = np.linspace(-1.03, .97, 21); Y = np.linspace(-.72, .72, 33); xx, yy = np.meshgrid(X, Y, indexing="ij"); zz = .245 + .17 * np.exp(-(np.abs(yy) / .135) ** 4) + .10 * ss(.66, .72, np.abs(yy)) + .30 * ss(.72, .97, xx) + .11 * ss(-.62, -.72, xx); g.grid(np.stack([xx, yy, zz], -1), np.stack([xx, yy], -1), "MI_Veh_Headliner")
    # dash: lofted profile (x, z) from windshield base over the brow to the knee pad
    prof = np.array([(.945, .945), (.86, .958), (.74, .966), (.64, .967), (.595, .955), (.580, .930), (.592, .905), (.615, .80), (.64, .74), (.62, .715), (.60, .66), (.64, .60), (.74, .52), (.88, .48)]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; t = np.linspace(0, s[-1], 34); px, pz = np.interp(t, s, prof[:, 0]), np.interp(t, s, prof[:, 1])
    y = np.linspace(-.735, .735, 61); P = np.zeros((61, 34, 3)); P[..., 1] = y[:, None]; brow = np.exp(-(np.abs(y - .36) / .245) ** 6); P[..., 2] = pz[None] + .012 * (1 - (y[:, None] / .74) ** 2)
    fr = ((t > .22) & (t < .50)).astype(float); P[..., 0] = px[None] + .02 * (np.abs(y[:, None]) / .74) ** 3 - .045 * brow[:, None] * np.exp(-((t - .37) / .09) ** 2)[None]; P[..., 2] += (.030 * brow[:, None]) * np.exp(-((t - .30) / .10) ** 2)[None]
    g.grid(P, np.stack([np.broadcast_to(y[:, None], (61, 34)), np.broadcast_to(t[None], (61, 34))], -1), PLAST, flip=False)
    # instrument binnacle
    cy, cz, cx = .36, .868, .545; w, h = .335, .1225
    for (yy0, yy1, z0, z1) in ((cy - w / 2 - .02, cy + w / 2 + .02, cz + h / 2, cz + h / 2 + .022), (cy - w / 2 - .02, cy + w / 2 + .02, cz - h / 2 - .02, cz - h / 2), (cy - w / 2 - .022, cy - w / 2, cz - h / 2 - .02, cz + h / 2 + .02), (cy + w / 2, cy + w / 2 + .022, cz - h / 2 - .02, cz + h / 2 + .02)):
        bx(mb, (.485 if z0 > cz else .52, .62), (yy0, yy1), (z0, z1), PLAST, .008)
    U = lambda px0, py0, px1, py1: [(px0 / 2048, 1 - py1 / 1024), (px1 / 2048, 1 - py1 / 1024), (px1 / 2048, 1 - py0 / 1024), (px0 / 2048, 1 - py0 / 1024)]
    mb.quad([(cx + .006, cy + w / 2, cz - h / 2), (cx + .006, cy - w / 2, cz - h / 2), (cx + .016, cy - w / 2, cz + h / 2), (cx + .016, cy + w / 2, cz + h / 2)], "MI_Veh_Cluster", uv=U(0, 0, 1400, 512))
    # centre stack: vents, cassette radio, heater, ashtray
    ry = -.075; rz = .868; rw, rh = .205, .096
    bx(mb, (.545, .64), (ry - rw / 2 - .02, ry + rw / 2 + .02), (rz - rh / 2 - .015, rz + rh / 2 + .015), PLAST, .008); mb.quad([(.543, ry + rw / 2, rz - rh / 2), (.543, ry - rw / 2, rz - rh / 2), (.543, ry - rw / 2, rz + rh / 2), (.543, ry + rw / 2, rz + rh / 2)], "MI_Veh_Cluster", uv=U(1400, 0, 2048, 300))
    for yy1 in (ry + rw / 2 - .025, ry - rw / 2 + .025):
        mb.cyl(.0145, .022, (.533, yy1, rz + .004), SMOOTH, (0, 90, 0)); mb.cyl(.010, .026, (.529, yy1, rz + .004), STEEL, (0, 90, 0))
    mb.box((.010, .100, .010), (.541, ry, rz + .023), SMOOTH, bevel=.002)
    for vy, vw in ((.64, .13), (.135, .10), (-.25, .10), (-.63, .13)):
        bx(mb, (.560, .62), (vy - vw / 2 - .008, vy + vw / 2 + .008), (rz - .045, rz + .045), PLAST, .006); bx(mb, (.556, .562), (vy - vw / 2, vy + vw / 2), (rz - .036, rz + .036), RUB, .001)
        for k in range(5):
            mb.box((.012, vw, .0045), (.553, vy, rz - .028 + k * .014), SMOOTH, (0, 25, 0), .001)
    bx(mb, (.575, .66), (-.17, .02), (.735, .800), PLAST, .008)
    for k in range(3):
        mb.box((.012, .15, .006), (.572, ry, .752 + k * .017), RUB, bevel=.001); mb.box((.016, .012, .012), (.566, ry - .04 + k * .035, .752 + k * .017), STEEL, bevel=.002)
    bx(mb, (.585, .69), (-.15, .0), (.63, .70), PLAST, .010); bx(mb, (.583, .62), (-.70, -.26), (.735, .81), PLAST, .012); mb.box((.012, .06, .014), (.578, -.48, .795), SMOOTH, bevel=.004)
    # console, gear lever, handbrake
    bx(mb, (-.30, .64), (-.095, .095), (.36, .455), PLAST, .020); g.lathe = None; mb.lathe([(.075, 0), (.066, .02), (.045, .06), (.022, .10), (.014, .12)], (.27, 0, .45), RUB); mb.cyl(.007, .17, (.262, 0, .60), STEEL, (0, -6, 0)); mb.lathe([(0, -.03), (.016, -.026), (.022, 0), (.023, .018), (.014, .031), (0, .033)], (.252, 0, .70), SMOOTH, (0, -6, 0)); mb.box((.24, .028, .030), (-.12, 0, .505), PLAST, (0, -14, 0), .010); mb.box((.09, .034, .036), (-.215, 0, .530), SMOOTH, (0, -14, 0), .012)
    for py, pw in ((.24, .06), (.37, .055), (.48, .06)):
        mb.box((.012, pw, .07), (.80, py, .42), RUB, (0, 35, 0), .004); mb.box((.012, .015, .22), (.84, py, .52), STEEL, (0, 15, 0), .002)
    # column
    mb.cyl(.034, .16, (.50, .36, .775), PLAST, (0, 90 - 24, 0), r2=.042); mb.cyl(.006, .15, (.455, .47, .808), SMOOTH, (90, 0, 0)); mb.cyl(.006, .15, (.455, .25, .808), SMOOTH, (90, 0, 0)); mb.cyl(.009, .035, (.455, .555, .808), SMOOTH, (90, 0, 0)); mb.cyl(.009, .035, (.455, .165, .808), SMOOTH, (90, 0, 0))
    # seats
    for sy in (.36, -.36):
        puff(g, np.array([-.10, sy, .455]), (.52, .50, .17), FAB, groove=5, axis=1, bend=lambda p: p + np.stack([0 * p[..., 0], 0 * p[..., 0], .035 * p[..., 0] / .26 + .030 * (np.abs(p[..., 1]) / .25) ** 3], -1)); a = math.radians(17); R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
        puff(g, np.array([-.425, sy, .755]), (.13, .49, .60), FAB, groove=5, axis=1, bend=lambda p: (p + np.stack([.035 * (np.abs(p[..., 1]) / .245) ** 3, -.05 * p[..., 1] * p[..., 2], 0 * p[..., 0]], -1)) @ R.T); puff(g, np.array([-.535, sy, 1.135]), (.085, .27, .17), FAB, res=10)
        for k in (-.06, .06):
            mb.cyl(.006, .12, (-.525, sy + k, 1.04), STEEL)
        bx(mb, (-.32, .12), (sy - .20, sy + .20), (.26, .37), RUB, .01)
    puff(g, np.array([-.83, 0, .465]), (.46, 1.30, .17), FAB, groove=11, axis=1); puff(g, np.array([-1.035, 0, .74]), (.14, 1.30, .55), FAB, groove=11, axis=1, bend=lambda p: p - np.stack([.22 * p[..., 2], 0 * p[..., 0], 0 * p[..., 0]], -1)); bx(mb, (-1.47, -1.08), (-.70, .70), (.945, .965), "MI_Veh_Headliner")
    # visors, dome lamp, belts, clutter on the passenger seat
    for sy in (.33, -.33):
        mb.box((.15, .38, .018), (.10, sy, 1.352), "MI_Veh_Headliner", (0, 14, 0), .008)
    mb.box((.07, .11, .02), (-.25, 0, 1.385), "MI_Ext_LampDead", bevel=.006)
    for sg in (1, -1):
        tube_box(g, [[-.17, sg * .665, 1.18], [-.22, sg * .70, .90], [-.25, sg * .715, .40]], .046, .003, RUB, up=(0, 1, 0))
    mb.quad([(-.24, -.46, .557), (.02, -.50, .575), (.04, -.32, .575), (-.22, -.28, .557)], "MI_Ext_Paper", uv=[(.70, .0), (.99, .0), (.99, .49), (.70, .49)], sub=6, disp=lambda u, v: .012 * math.sin(u * 5) * math.sin(v * 4))
    part("SM_Veh_Sedan_Interior", [g, mb], (0, 0, 0), "Interior")


COL_T = math.radians(24)


def small_parts():
    # steering wheel: axis tilted 24 deg, centre in front of the driver; authored at identity so that local -X' is the rotation axis
    c = np.array([.385, .36, .802]); g = Geo(); mb = bs.MB("sw", 5); R = np.array([[math.cos(COL_T), 0, -math.sin(COL_T)], [0, 1, 0], [math.sin(COL_T), 0, math.cos(COL_T)]]); th = np.linspace(0, 2 * np.pi, 49)
    ring = np.stack([0 * th, .192 * np.sin(th), .192 * np.cos(th)], 1); P = ring[:, None]; ph = np.linspace(0, 2 * np.pi, 13); rr = .0145 * (1 + .05 * np.cos(ph * 4)); O = np.stack([np.zeros_like(th), np.sin(th), np.cos(th)], 1)
    Q = P + (np.cos(ph) * rr)[None, :, None] * O[:, None] + (np.sin(ph) * rr)[None, :, None] * np.array([1., 0, 0]); Q = Q * (1 + .0 * Q); g.grid(Q, np.stack(np.broadcast_arrays(th[:, None] * .19, ph[None] * .015), -1), PLAST, flip=False)
    for a in (100, 260, 180):
        t = math.radians(a); d = np.array([0, math.sin(t), math.cos(t)]); tube_box(g, [d * .045 + [.022, 0, 0], d * .11 + [.016, 0, 0], d * .186], [.055, .040, .030], .014, SMOOTH, up=(1, 0, 0))
    puff(g, np.array([.016, 0, -.004]), (.045, .125, .105), PLAST, res=10); mb.box((.004, .04, .016), (-.008, 0, 0), CHR, bevel=.002)
    o = join("SM_Veh_Sedan_SteeringWheel", [g, mb]); export(o, "Vehicle", "none"); PARTS["SteeringWheel"] = {"asset": "SM_Veh_Sedan_SteeringWheel", "pivot": c.tolist(), "pitch": -24.0, "note": "rotates about local X (column axis)"}
    # needles: pivot at the dial centre, pointing along local -Y at rest value handled by roll
    for nm, L, px, py, tag, roll in (("SM_Veh_Sedan_Needle", .052, 710, 352, "SpeedNeedle", 0), ("SM_Veh_Sedan_NeedleSmall", .030, 210, 330, "FuelNeedle", 0), ("SM_Veh_Sedan_NeedleSmall", .030, 1200, 330, "TempNeedle", 0)):
        mb = bs.MB(nm, 6); mb.box((.0016, L, .0032), (0, L / 2 - .008, 0), "MI_Veh_Needle", bevel=.0006, taper=None); mb.cyl(.0085 if L > .04 else .006, .004, (-.001, 0, 0), SMOOTH, (0, 90, 0)); w, h = .335, .1225
        y = .36 + w / 2 - px / 1400 * w; z = .868 + h / 2 - py / 512 * h; x = .545 + .008 + .006 * (z - .868 + h / 2) / h
        if tag != "TempNeedle":
            export(join(nm, [mb]), "Vehicle", "none")
        PARTS[tag] = {"asset": nm, "pivot": [x - .004, y, z], "note": "points to 0 km/h at roll 0 (needle along car-left); roll 1 deg per km/h" if tag == "SpeedNeedle" else "points left at roll 0; arc -30..210 deg on the dial"}
    # interior mirror
    g = Geo(); mb = bs.MB("m", 7); puff(g, np.array([0, 0, 0]), (.030, .245, .068), SMOOTH, res=10); mb.quad([(-.0158, .112, -.026), (-.0158, -.112, -.026), (-.0158, -.112, .026), (-.0158, .112, .026)], "MI_Veh_Mirror"); mb.cyl(.007, .09, (.035, 0, .035), SMOOTH, (0, 50, 0))
    part("SM_Veh_Sedan_Mirror", [g, mb], (0, 0, 0), None); PARTS["Mirror"] = {"asset": "SM_Veh_Sedan_Mirror", "pivot": [.285, .02, 1.268], "yaw_blender": 13.0}
    # windshield (own material so that the rain film can animate)
    g = Geo(); glass_quad(g, (.930, .715, .966), (.930, -.715, .966), (.168, -.560, 1.378), (.168, .560, 1.378), "MI_Veh_Windshield", 16, 10, bulge=(.045, 0, .02)); part("SM_Veh_Sedan_Windshield", [g], (0, 0, 0), "Windshield")
    # wipers: pivot = spindle; park position along car-right; local frame: X right->blade, Z = glass normal
    sl = unit(np.array([.168 - .930, 0, 1.378 - .966])); nrm = unit(np.cross([0, -1, 0], sl)) * 1.0
    nrm = nrm if nrm[2] > 0 else -nrm; L = .545
    g = Geo(); mb = bs.MB("w", 8); tube_box(g, [[0, 0, .010], [L * .30, 0, .022], [L * .62, 0, .020]], [.014, .010, .007], .006, SMOOTH); tube_box(g, [[L * .22, 0, .012], [L * .62, 0, .016], [L, 0, .012]], .005, .008, STEEL); tube_box(g, [[L * .20, 0, .004], [L, 0, .004]], .004, .008, RUB); mb.cyl(.013, .022, (0, 0, .008), SMOOTH)
    o = join("SM_Veh_Sedan_Wiper", [g, mb]); export(o, "Vehicle", "none")
    for tag, y in (("WiperL", .12), ("WiperR", -.42)):                                   # y left; texture arcs use the same spindles
        PARTS[tag] = {"asset": "SM_Veh_Sedan_Wiper", "pivot": [.958, y, .982], "slope": math.degrees(math.atan2(sl[2], -sl[0])), "note": "sweeps 0..146 deg about its local Z (glass normal)"}
    # wheel: axis = Y, hub cap outwards = +Y
    g = Geo(); mb = bs.MB("wh", 9); rp = np.array([(.185, .070), (.215, .088), (.262, .090), (.286, .080), (.300, .060), (.302, .0), (.300, -.060), (.286, -.080), (.262, -.090), (.215, -.088), (.185, -.070)]); th = np.linspace(0, 2 * np.pi, 41); Q = np.stack([rp[None, :, 0] * np.cos(th)[:, None], np.broadcast_to(rp[None, :, 1], (41, 11)), rp[None, :, 0] * np.sin(th)[:, None]], -1); g.grid(Q, np.stack(np.broadcast_arrays(th[:, None] / (2 * np.pi) * 4, np.linspace(0, 1, 11)[None]), -1), "MI_Veh_Tyre")
    mb.lathe([(.188, -.07), (.176, -.03), (.176, .03), (.190, .068), (.186, .074), (.168, .062), (.150, .040), (.11, .050), (.06, .056), (0, .056)], (0, 0, 0), STEEL, (-90, 0, 0), 40)
    for k in range(10):
        a = k * 36; mb.box((.030, .010, .05), (.130 * math.cos(math.radians(a)), .049, .130 * math.sin(math.radians(a))), RUB, (0, -a, 0), .004)
    mb.lathe([(.055, .05), (.050, .066), (0, .070)], (0, 0, 0), CHR, (-90, 0, 0), 24)
    part("SM_Veh_Wheel", [g, mb], (0, 0, 0), None)
    for tag, x, y, yw in (("WheelFL", FA, .70, 0), ("WheelFR", FA, -.70, 180), ("WheelRL", RA, .70, 0), ("WheelRR", RA, -.70, 180)):
        PARTS[tag] = {"asset": "SM_Veh_Wheel", "pivot": [x, y, WR], "yaw_blender": yw}


def ambulance():
    """Derelict 1980s high-roof van. Same frame; length 5.0 m, width 1.95 m, height 2.35 m, front = +X, flat tyres, one mesh."""
    g = Geo(); mb = bs.MB("amb", 10); AP, ST = "MI_Veh_AmbPaint", "MI_Veh_AmbStripe"; fa, ra, R = 1.62, -1.42, .39
    def yb(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float); return .965 - .13 * np.clip((x - 1.5) / 1.0, 0, 1) ** 2.4 - .05 * np.clip((.55 - z) / .3, 0, 1) ** 2 - .15 * np.clip((z - 1.25) / 1.05, 0, 1) ** 2.2
    top = lambda x: np.interp(x, [-2.5, -2.4, 1.0, 1.35, 1.92, 2.40, 2.5], [2.16, 2.25, 2.25, 2.12, 1.32, 1.17, 1.05])
    def lo(x):
        z = np.full(np.shape(x), .38)
        for c in (fa, ra):
            q = R ** 2 - (x - c) ** 2; z = np.where(q > 0, np.maximum(z, .34 + np.sqrt(np.clip(q, 0, None))), z)
        return z
    X = np.array(sorted(list(np.linspace(-2.5, 2.5, 46)) + [c + R * math.cos(t) for c in (fa, ra) for t in np.linspace(0, np.pi, 17)])); X = X[np.r_[True, np.diff(X) > .006]]
    bands = [(0, "a", AP), (.80, "s", ST), (1.0, "b", AP)]
    win = lambda x: ((x > .52) & (x < 1.42))
    for sg in (1, -1):
        M = (lambda P: P) if sg > 0 else mir
        def panel(x, z0, z1, mat, n=8):
            Z = z0[:, None] + (z1 - z0)[:, None] * np.linspace(0, 1, n); P = np.stack([np.broadcast_to(x[:, None], Z.shape), yb(x[:, None], Z), Z], -1); g.grid(M(P), P[..., [0, 2]] + (0 if sg > 0 else 3.3), mat, flip=sg > 0)
        l = np.minimum(lo(X), np.minimum(.82, top(X) - .2)); panel(X, l, np.full(len(X), .82), AP); panel(X, np.full(len(X), .82), np.full(len(X), 1.00), ST, 3); xl = X
        up = np.where(X > 1.40, top(X) - .045, np.minimum(top(X) - .10, 2.2)); W = (X > .50) & (X < 1.52); zb = np.full(len(X), 1.00); panel(X, zb, np.minimum(np.full(len(X), 1.22), np.maximum(up, 1.001)), AP, 3)
        a = X <= .52; panel(X[a], np.full(a.sum(), 1.22), up[a], AP, 9)
        P = np.array([[.55, 1.24], [.55, 1.93], [1.24, 1.93], [1.66, 1.24]]); F = np.stack([P[:, 0], yb(P[:, 0], P[:, 1]) - .012, P[:, 1]], 1); glass_quad(g, *(M(p) for p in ((F[3], F[0], F[1], F[2]) if sg > 0 else (F[0], F[3], F[2], F[1]))), "MI_Ext_Glass")
        q = np.concatenate([np.linspace(F[i], F[(i + 1) % 4], 6)[1:] for i in range(4)] + [F[1:2]]); g.tube(M(q), .016, RUB, seg=6)
        c4 = np.array([[1.66, 1.20], [1.95, 1.20], [1.40, 2.12], [1.23, 1.95]]); u, v = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 9), indexing="ij"); u, v = u[..., None], v[..., None]
        q2 = (c4[0] * (1 - u) + c4[1] * u) * (1 - v) + (c4[3] * (1 - u) + c4[2] * u) * v; P2 = np.stack([q2[..., 0], yb(q2[..., 0], q2[..., 1]) - .004, q2[..., 1]], -1); g.grid(M(P2), q2, AP, flip=sg > 0)
        x = np.linspace(.50, 1.40, 8); panel(x, np.full(8, 1.95), np.minimum(top(x) - .06, 2.18), AP, 3)
        for xx in (.50, 1.50):
            mb.box((.008, .010, .80 if xx < 1 else .55), (xx, sg * (float(yb(xx, .95)) + .001), .80 if xx > 1 else 1.0), RUB, bevel=.002)
        mb.box((.14, .025, .035), (.63, sg * (float(yb(.6, 1.1)) + .008), 1.10), SMOOTH, bevel=.006); mb.box((.05, .16, .24), (1.60, sg * 1.03, 1.42), SMOOTH, bevel=.02); mb.box((.03, .10, .02), (1.60, sg * .93, 1.34), SMOOTH, bevel=.004)
        if sg > 0 or True:                                                            # emblem + lettering
            U = lambda a, b, c, d: [(a / 2048, 1 - d / 1024), (c / 2048, 1 - d / 1024), (c / 2048, 1 - b / 1024), (a / 2048, 1 - b / 1024)]
            for x0, x1, z0, z1, uv in ((-.42, .20, 1.26, 1.88, U(890, 560, 1310, 980)), (-2.25, -.70, 1.38, 1.78, U(30, 725, 810, 875))):
                n = 6; xa = np.linspace(x0, x1, n); za = np.linspace(z0, z1, n); XX, ZZ = np.meshgrid(xa, za, indexing="ij"); s = (XX - x0) / (x1 - x0); s = s if sg < 0 else 1 - s; tt = (ZZ - z0) / (z1 - z0); g.grid(M(np.stack([XX, yb(XX, ZZ) + .004, ZZ], -1)), np.stack([uv[0][0] + s * (uv[1][0] - uv[0][0]), uv[0][1] + tt * (uv[2][1] - uv[0][1])], -1), "MI_Veh_Decals", flip=sg > 0)
        for c in (fa, ra):
            t = np.linspace(0, np.pi, 19); x = c + R * np.cos(t); z = .34 + R * np.sin(t); g.tube(M(np.stack([x, yb(x, z) + .004, z], 1)), .014, AP, seg=6); L = np.stack([np.stack([x, x], 1), np.stack([yb(x, z), np.full(19, .5)], 1), np.stack([z, z], 1)], -1); g.grid(M(L), L[..., :2], RUB); g.grid(M(L), L[..., :2], RUB, flip=True)
            th = np.linspace(0, 2 * np.pi, 33); rp = np.array([(.19, .08), (.28, .11), (.335, .08), (.345, 0), (.335, -.08), (.28, -.11), (.19, -.08)]); sq = lambda z: np.maximum(z, -.27); Q = np.stack([c + rp[None, :, 0] * np.cos(th)[:, None], sg * .80 + np.broadcast_to(rp[None, :, 1], (33, 7)), .28 + sq(rp[None, :, 0] * np.sin(th)[:, None])], -1); g.grid(Q, np.stack(np.broadcast_arrays(th[:, None] / 6.283 * 4, np.linspace(0, 1, 7)[None]), -1), "MI_Veh_Tyre"); mb.lathe([(.20, .02), (.17, .07), (.09, .055), (0, .09)], (c, sg * .80, .28), "MI_Ext_Rust", (-90 * sg, 0, 0), 24)
        mb.box((.05, .30, .20), (2.515, sg * .58, .80), "MI_Ext_Rust", bevel=.02); mb.cyl(.088, .05, (2.535, sg * .56, .80), "MI_Ext_LampDead", (0, 90, 0), 24); mb.box((.03, .09, .16), (2.505, sg * .785, .80), "MI_Veh_AmberLens", bevel=.01); mb.box((.04, .11, .28), (-2.515, sg * .84, .95), "MI_Veh_TailLens", bevel=.01)
    T = np.linspace(-1, 1, 21); x = np.concatenate([np.linspace(-2.5, 1.35, 20)]); Z = top(x)[:, None] - .10 * np.abs(T[None]) ** 6 - .05 * T[None] ** 2 + .012 * np.exp(-(((T[None] * 4) % 1 - .5) / .1) ** 2); P = np.stack([np.broadcast_to(x[:, None], Z.shape), T[None] * (yb(x, np.minimum(top(x) - .1, 2.15)))[:, None], Z], -1); g.grid(P, P[..., :2], AP)
    glass_quad(g, (1.92, .80, 1.32), (1.92, -.80, 1.32), (1.37, -.74, 2.08), (1.37, .74, 2.08), "MI_Ext_Glass", bulge=(.05, 0, 0)); q = np.array([(1.93, .81, 1.31), (1.37, .75, 2.09), (1.37, -.75, 2.09), (1.93, -.81, 1.31), (1.93, .81, 1.31)]); g.tube(np.concatenate([np.linspace(q[i], q[i + 1], 7)[1:] for i in range(4)]), .02, RUB, seg=6)
    for sg in (1, -1):
        tube_box(g, [[1.93, sg * .835, 1.27], [1.36, sg * .775, 2.12]], .07, .05, AP, up=(0, 1, 0))
    x = np.linspace(1.88, 2.5, 8); Z = top(x)[:, None] - .04 * T[None] ** 4; P = np.stack([np.broadcast_to(x[:, None], Z.shape), T[None] * yb(x, 1.05)[:, None], Z], -1); g.grid(P, P[..., :2], AP)
    z = np.linspace(.42, 1.07, 8); P = np.stack([np.broadcast_to((2.505 - .10 * np.abs(T) ** 4)[:, None], (21, 8)), T[:, None] * yb(2.5, z)[None], np.broadcast_to(z, (21, 8))], -1); g.grid(P, P[..., 1:], AP); z = np.linspace(.42, 2.2, 14); P = np.stack([np.broadcast_to((-2.5 + .04 * np.abs(T) ** 5)[:, None], (21, 14)), T[:, None] * yb(-2.5, z)[None], np.broadcast_to(z, (21, 14))], -1); g.grid(P, P[..., 1:], AP, flip=True)
    mb.box((.03, .80, .20), (2.52, 0, .80), RUB, bevel=.006)
    for k in range(6):
        mb.box((.016, .80, .010), (2.538, 0, .72 + k * .032), "MI_Ext_Rust", bevel=.002)
    for x0, sx in ((2.55, 1), (-2.56, -1)):
        tube_box(g, np.stack([x0 - sx * .10 * np.abs(T) ** 4, T * .98, np.full(21, .50)], 1), .07, .15, "MI_Ext_Rust")
    U = lambda a, b, c, d: [(a / 2048, 1 - d / 1024), (c / 2048, 1 - d / 1024), (c / 2048, 1 - b / 1024), (a / 2048, 1 - b / 1024)]; mb.quad([(2.17, -.52, 1.262), (2.17, .52, 1.262), (2.00, .52, 1.302), (2.00, -.52, 1.302)], "MI_Veh_Decals", uv=U(30, 865, 810, 1015)); mb.quad([(2.590, -.26, .44), (2.590, .26, .44), (2.590, .26, .56), (2.590, -.26, .56)], "MI_Veh_Decals", uv=U(20, 540, 620, 676))
    mb.box((.012, .012, 1.65), (-2.512, 0, 1.25), RUB, bevel=.002); [mb.quad([(-2.514, s * .42 + .27, 1.40), (-2.514, s * .42 - .27, 1.40), (-2.514, s * .42 - .25, 1.92), (-2.514, s * .42 + .25, 1.92)], "MI_Ext_Glass") for s in (1, -1)]
    mb.box((.30, 1.10, .10), (1.02, 0, 2.29), AP, bevel=.03); mb.cyl(.075, .13, (1.02, .36, 2.40), "MI_Veh_TailLens", seg=20); mb.cyl(.075, .13, (1.02, -.36, 2.40), "MI_Ext_LampDead", seg=20)
    bx(mb, (-2.45, 2.3), (-.80, .80), (.36, .42), RUB); bx(mb, (.42, .46), (-.85, .85), (.42, 2.1), "MI_Ext_Dark"); bx(mb, (1.45, 1.85), (-.82, .82), (.90, 1.22), RUB, .03)
    for sy in (.45, -.45):
        puff(g, np.array([.85, sy, .85]), (.50, .52, .16), "MI_Veh_Headliner"); puff(g, np.array([.60, sy, 1.20]), (.13, .50, .62), "MI_Veh_Headliner")
    g.tube(np.stack([1.42 + .05 * np.sin(np.linspace(0, 6.283, 25)), .45 + .21 * np.cos(np.linspace(0, 6.283, 25)), 1.24 + .20 * np.sin(np.linspace(0, 6.283, 25))], 1), .014, SMOOTH, seg=6)
    part("SM_Veh_Ambulance", [g, mb], (0, 0, 0), None, "complex", note="derelict static prop; original emblem, no protected symbols")


if __name__ == "__main__":
    f = sys.argv[1:]; W = {"body": body, "trunk": trunk, "interior": interior, "small": small_parts, "ambulance": ambulance,
                           "doors": lambda: [door("SM_Veh_Sedan_DoorFL", .97, -.085, True, 1, "DoorFL"), door("SM_Veh_Sedan_DoorFR", .97, -.085, True, -1, "DoorFR"), door("SM_Veh_Sedan_DoorRL", -.10, -1.03, False, 1, "DoorRL"), door("SM_Veh_Sedan_DoorRR", -.10, -1.03, False, -1, "DoorRR")]}
    pj = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "vehicle_parts.json")
    if os.path.exists(pj):
        PARTS.update(json.load(open(pj)))
    for k, fn in W.items():
        if not f or k in f:
            bs.reset(); fn()
    json.dump(PARTS, open(pj, "w"), indent=1)
