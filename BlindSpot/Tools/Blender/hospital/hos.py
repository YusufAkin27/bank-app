"""Shared helpers for the hospital mesh scripts: registry, caching, two-tone wall slabs."""
import sys, os, inspect, json, hashlib, math, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs
import bmesh, bpy
from mathutils import Vector, Matrix, noise as mnoise

HW, WU = 3.10, 4.0           # wall texture covers 4.0 m x 3.1 m
WALLS = ("MI_Hos_Wall", "MI_Hos_WallB", "MI_Hos_WallC", "MI_Hos_WallD")
WALL, WALLB = WALLS[:2]
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
REG = {}


def mesh(cat, collision="complex", **kw):
    """Register a function that fills a builder; the function name is the asset name."""
    def deco(f):
        REG[f.__name__] = (f, cat, dict(collision=collision, **kw))
        return f
    return deco


def add(name, f, cat, **kw):
    REG[name] = (f, cat, dict(collision="complex", **kw))


def drop_replaced():
    """Meshes delivered by the hero-prop agent (meshes_hero.json) replace ours: remove our manifest entries of the same name."""
    hp, mp = (os.path.join(bs.MAN, f"meshes_{k}.json") for k in ("hero", "hospital"))
    if os.path.exists(hp):
        hero = json.load(open(hp, encoding="utf-8"))
        bs._update_json(mp, lambda d: [d.pop(k, None) for k in hero])
        return set(hero)
    return set()


def build(argv, modfile):
    """Rebuild registered meshes whose source changed. argv: optional name filters, --force."""
    os.makedirs(CACHE, exist_ok=True)
    open(os.path.join(CACHE, ".gitignore"), "w").write("*\n")
    want = [a for a in argv if not a.startswith("-")]
    src = hashlib.md5(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hos.py"), "rb").read()).hexdigest()
    n, hero = 0, drop_replaced()
    for name, (f, cat, kw) in REG.items():
        if name in hero:
            continue
        if want and not any(w in name for w in want):
            continue
        clo = [str(c.cell_contents) for c in (f.__closure__ or ()) if not callable(c.cell_contents)]
        for w in {c[7:] for c in clo if c.startswith("MI_Hos_Wall")}:                  # flakes follow the loss mask of the wall texture
            mk = os.path.join(CACHE, f"wall_{w}_top.png")
            clo.append(hashlib.md5(open(mk, "rb").read()).hexdigest() if os.path.exists(mk) else "")
        key = hashlib.md5((inspect.getsource(f) + str(f.__defaults__) + str(clo) + str(kw) + src).encode()).hexdigest()
        cf = os.path.join(CACHE, name)
        fbx = os.path.join(bs.ART, "Meshes", cat, name + ".fbx")
        if "--force" not in argv and os.path.exists(cf) and open(cf).read() == key and os.path.exists(fbx):
            continue
        bs.reset()
        b = bs.MB(name)
        f(b)
        obj = b.finish()
        sys.stdout.flush()
        e = bs.export_mesh(obj, cat, "meshes_hospital", **kw)
        open(cf, "w").write(key)
        n += 1
        print("##", name, e["bounds_cm"], e["triangles"])
    print("built", n)


def slab(b, x0, x1, z0, z1, y0, y1, mat=WALL, uo=0.0, faces="FBLRTU", matb=None, step=.6, bev=0.0, disp=0.0):
    """Wall block in UE axes (metres): x along the wall, y towards the room, z up.
    Texture is locked to height: v = z / 3.1, u = x / 4 + uo.  Faces: F +Y, B -Y, L -X, R +X, T top, U under."""
    def P(x, y, z):
        return (x, -y, z)
    nx = max(1, round((x1 - x0) / step))
    nz = max(1, round((z1 - z0) / step))
    w = lambda x, z: (x / WU + uo, z / HW)
    for f in faces:
        if f == "F":
            c, u = [P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1)], [w(x0, z0), w(x1, z0), w(x1, z1), w(x0, z1)]
        elif f == "B":
            c, u = [P(x1, y0, z0), P(x0, y0, z0), P(x0, y0, z1), P(x1, y0, z1)], [w(-x1, z0), w(-x0, z0), w(-x0, z1), w(-x1, z1)]
        elif f == "L":
            c, u = [P(x0, y0, z0), P(x0, y1, z0), P(x0, y1, z1), P(x0, y0, z1)], [w(x0 + y0 - y1, z0), w(x0, z0), w(x0, z1), w(x0 + y0 - y1, z1)]
        elif f == "R":
            c, u = [P(x1, y1, z0), P(x1, y0, z0), P(x1, y0, z1), P(x1, y1, z1)], [w(x1, z0), w(x1 + y1 - y0, z0), w(x1 + y1 - y0, z1), w(x1, z1)]
        elif f == "T":
            c, u = [P(x0, y1, z1), P(x1, y1, z1), P(x1, y0, z1), P(x0, y0, z1)], [w(x0, z1), w(x1, z1), w(x1, z1 - .02), w(x0, z1 - .02)]
        else:
            c, u = [P(x0, y0, z0), P(x1, y0, z0), P(x1, y1, z0), P(x0, y1, z0)], [w(x0, z0), w(x1, z0), w(x1, z0 + .2), w(x0, z0 + .2)]
        m = matb if (matb and f == "B") else mat
        long = f in "FB"
        b.quad(c, m, uv=u, sub=(nx if f in "FBTU" else 1, nz if f in "FBLR" else 1))


def edge_round(b, x, y, z0, z1, sx, sy, r=.012, mat=WALL, uo=0.0):
    """Quarter-round plaster arris at a vertical outside corner. (sx, sy) = outward directions."""
    pts = []
    for i in range(5):
        a = math.pi / 2 * i / 4
        pts.append((x - sx * r + sx * r * math.cos(a), y - sy * r + sy * r * math.sin(a)))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        c = [(ax, -ay, z0), (bx, -by, z0), (bx, -by, z1), (ax, -ay, z1)]
        if sx * sy > 0:
            c = [c[1], c[0], c[3], c[2]]
        u = [(p[0] / WU + uo, p[2] / HW) for p in c]
        b.quad(c, mat, uv=u)


def skirting(b, x0, x1, y=0.0, h=.12, t=.016, mat="MI_Hos_StoneDark"):
    b.box((x1 - x0, t, h), ((x0 + x1) / 2, -(y + t / 2), h / 2), mat, bevel=.003, grain=0)


def screw(b, p, r=.004, rot=(90, 0, 0), mat="MI_Prop_Alu"):
    b.lathe([(r, 0), (r * .9, r * .35), (0, r * .5)], p, mat, rot, 8)
