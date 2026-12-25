"""Hero props, part 3: per-prop pipeline with cached steps, manifests and look-dev renders.

    python3 <prop>.py [geo] [bake] [tex] [export] [extra steps ...]     (no step = geo bake tex export)
A prop module defines   P = Prop("SM_X", build=fn(h), paint=fn(canvases), res={slot: px}, mats={...})   and calls P.main().
"""
import os, sys, json, time, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from herogeo import *
import herotex as ht
from herotex import CACHE

MATMAN = os.path.join(bs.MAN, "materials_hero.json")
MESHMAN = os.path.join(bs.MAN, "meshes_hero.json")


def write_mats(d):
    bs._update_json(MATMAN, lambda o: o.update(d))


def surf(tex, surface="Metal", master="M_Surface", tint=(1, 1, 1), **sc):
    """Unique (non tiling) hero atlas: the master's world-space macro noise is turned down, detail normal kept subtle."""
    s = dict(Tiling=1, RoughnessScale=1, NormalStrength=1, MacroStrength=.04, RoughnessVariation=.04, DetailTiling=14, DetailStrength=.06)
    s.update(sc)
    return {"master": master, "textures": {k: f"{tex}_{k}" for k in ("BC", "N", "ORM")}, "scalars": s, "vectors": {"Tint": list(tint)}, "surface": surface}


class Prop:
    def __init__(self, name, build, paint=None, mats=None, res=None, collision="complex", nanite=True, physics=False, mass=0.0, note=None,
                 source=None, edge_r=.003, short=.012, long=.10, ground=None, angle=38.0, pad=5, hide=(), variants=None, post=None, over=None):
        self.over = over or {}                                   # {asset: dict(physics=, mass=, collision=, note=, extra={manifest keys})}
        self.hide, self.variants, self.post = hide, variants or {}, post
        self.name, self.build, self.paint, self.mats, self.res = name, build, paint, mats or {}, res or {}
        self.collision, self.nanite, self.physics, self.mass, self.note, self.source = collision, nanite, physics, mass, note, source
        self.edge_r, self.short, self.long, self.ground, self.angle, self.pad = edge_r, short, long, ground, angle, pad

    def path(self, ext):
        return os.path.join(CACHE, self.name + ext)

    def geo(self):
        t = time.time()
        bs.reset()
        h = Hero(self.name)
        self.build(h)
        for s in h.slots:
            if s not in h.tile:
                self.res.setdefault(s, 1024)
        h.pack(self.res, self.pad)
        o = h.build(self.angle)
        for x in list(bpy.data.objects):
            if x is not o:
                bpy.data.objects.remove(x)
        bpy.ops.wm.save_as_mainfile(filepath=self.path(".blend"), check_existing=False)
        print(f"## {self.name} {bs.bounds_cm(o.data)} tris {bs.tri_count(o.data)} {time.time() - t:.1f}s")

    def load(self):
        bpy.ops.wm.open_mainfile(filepath=self.path(".blend"))
        bs._LIB.clear()
        bs._IMG.clear()
        return bpy.data.objects[self.name]

    def bake(self):
        t = time.time()
        o = self.load()
        tile = set(filter(None, o.get("tile", "").split(",")))
        self.cut(o, lambda f, p, m: m in tile or p in self.nobake(o))
        res = {m.name: self.res.get(m.name, 1024) for m in o.data.materials}
        r = ht.raster(o, res)
        t1 = time.time()
        b = ht.bake(o, res, self.edge_r, self.short, self.long, ground=self.ground)
        pickle.dump((r, b), open(self.path(".bake"), "wb"), 4)
        print(f"## bake raster {t1 - t:.1f}s cycles {time.time() - t1:.1f}s")

    def nobake(self, o):
        t = json.loads(o["tags"])
        return {p for k in self.hide for p in t.get(k, ())}

    @staticmethod
    def cut(o, fn):
        """Remove faces where fn(face, part, material name) is true, and the slots that become empty."""
        bm = bmesh.new()
        bm.from_mesh(o.data)
        lp = bm.faces.layers.int["part"]
        names = [m.name for m in o.data.materials]
        dead = [f for f in bm.faces if fn(f, f[lp], names[f.material_index])]
        if not dead:
            bm.free()
            return
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        used = sorted({f.material_index for f in bm.faces})
        for f in bm.faces:
            f.material_index = used.index(f.material_index)
        bm.to_mesh(o.data)
        bm.free()
        mats = [o.data.materials[i] for i in used]
        mi = np.empty(len(o.data.polygons), "i4")
        o.data.polygons.foreach_get("material_index", mi)
        o.data.materials.clear()
        for m in mats:
            o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", mi)
        if o.data.attributes.get("custom_normal"):
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        bs.shade(o, 38, True)

    def tex(self):
        t = time.time()
        r, b = pickle.load(open(self.path(".bake"), "rb"))
        self.paint({s: ht.Canvas(r[s], b[s]) for s in r})
        print(f"## tex {time.time() - t:.1f}s")

    def export(self):
        """variants: {asset name: tags to leave out}; default = the whole mesh under self.name."""
        write_mats(self.mats)
        for name, drop in (self.variants or {self.name: ()}).items():
            o = self.load()
            t = json.loads(o["tags"])
            dead = {p for k in drop for p in t.get(k, ())}
            if dead:
                self.cut(o, lambda f, p, m: p in dead)
            for a in ("kind", "part", "rot", "src"):
                if a in o.data.attributes:
                    o.data.attributes.remove(o.data.attributes[a])
            o.name = o.data.name = name
            if self.post:
                self.post(name, o)
            v = self.over.get(name, {})
            v = v() if callable(v) else v
            e = bs.export_mesh(o, "Hero", "meshes_hero", v.get("collision", self.collision), self.nanite, v.get("physics", self.physics), v.get("mass", self.mass), note=v.get("note", self.note))
            if v.get("extra"):
                bs._update_json(MESHMAN, lambda d: d[name].update(v["extra"]))
            if self.source:
                bs._update_json(MESHMAN, lambda d: d[name].__setitem__("source", self.source))
            print("##", name, e["bounds_cm"], e["min_cm"], e["max_cm"], e["triangles"])

    def main(self, **extra):
        for s in sys.argv[1:] or ["geo", "bake", "tex", "export"]:
            (extra[s] if s in extra else getattr(self, s))()
            sys.stdout.flush()


# ------------------------------------------------------------------ look-dev
def stage(names, xf=None, res=(900, 900), cam=None, light="neutral", fov=34, floor=True, wall=None, exposure=0.0, samples=40, out=None, setup=None,
          grade=False, time_limit=50):
    """Round-trip the exported FBX files into a small set. cam = (eye, target) in Blender metres."""
    bs.reset()
    meshes, mats = bs.load_manifests()
    meshes.update(json.load(open(MESHMAN)))
    mats.update(json.load(open(MATMAN)))
    objs = []
    for i, n in enumerate(names):
        o = bpy.data.objects.new(n, bs.import_mesh(n, meshes))
        bpy.context.scene.collection.objects.link(o)
        if xf and xf[i] is not None:
            o.matrix_world = xf[i]
        objs.append(o)
    if floor:
        s = 5
        plane("floor", [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], "_neutral" if light == "neutral" else "MI_Hos_Terrazzo", [(0, 0), (2 * s, 0), (2 * s, 2 * s), (0, 2 * s)])
    if wall is not None:
        plane("wall", [(-5, wall, 0), (5, wall, 0), (5, wall, 3.1), (-5, wall, 3.1)], "_neutral" if light == "neutral" else "MI_Hos_Wall", [(0, 0), (2.5, 0), (2.5, 1), (0, 1)])
    bs.build_materials(mats)
    nm = bpy.data.materials.get("_neutral")
    if nm:
        nm.use_nodes = True
        b = nm.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (.18, .18, .18, 1)
        b.inputs["Roughness"].default_value = .5
    if setup:
        setup(objs)
    if light == "neutral":
        bs.world((.32, .33, .35), .8)
        area((-2, -2.2, 2.6), (0, 0, .5), 1.6, 110)
        area((2.6, -1.0, 1.6), (0, 0, .5), 1.0, 28)
        area((.5, 2.6, 2.4), (0, 0, .5), 1.2, 45)
    elif not bpy.context.scene.world:
        bs.world((.02, .026, .04), 1.0)
    camera(cam[0], cam[1], fov)
    p = out if os.path.sep in out else os.path.join(CACHE, out)
    bs.render(p, res, samples, exposure, look="None" if light == "neutral" else "AgX - Medium High Contrast", grade=grade, time_limit=time_limit)
    return p


def plane(name, c, mat, uv):
    me = bpy.data.meshes.new(name)
    me.from_pydata(c, [], [(0, 1, 2, 3)])
    l = me.uv_layers.new(name="UV0")
    for d, u in zip(l.data, uv):
        d.uv = u
    me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _aim(p, t):
    p = Vector(p)
    return Matrix.Translation(p) @ (Vector(t) - p).to_track_quat('-Z', 'Y').to_matrix().to_4x4()


def area(loc, target, size, power, color=(1, 1, 1), spread=180, size_y=None):
    d = bpy.data.lights.new("a", 'AREA')
    d.shape, d.size, d.size_y, d.energy, d.color, d.spread = 'RECTANGLE', size, size_y or size, power, color, math.radians(spread)
    o = bpy.data.objects.new("a", d)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = _aim(loc, target)
    return o


def spot(loc, target, power, color, angle=40, radius=.05, blend=.6):
    d = bpy.data.lights.new("s", 'SPOT')
    d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = power, color, math.radians(angle), blend, radius
    o = bpy.data.objects.new("s", d)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = _aim(loc, target)
    return o


def camera(eye, tgt, fov):
    cd = bpy.data.cameras.new("cam")
    cd.angle, cd.clip_start = math.radians(fov), .02
    o = bpy.data.objects.new("cam", cd)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = _aim(eye, tgt)
    bpy.context.scene.camera = o


def side_by_side(ref, crop, render, out, h=900):
    from PIL import Image
    a = Image.open(os.path.join(bs.ART, "References", ref)).convert("RGB").crop(crop)
    b = Image.open(render if os.path.sep in render else os.path.join(CACHE, render)).convert("RGB")
    a, b = [i.resize((round(i.size[0] * h / i.size[1]), h), Image.LANCZOS) for i in (a, b)]
    o = Image.new("RGB", (a.size[0] + b.size[0] + 8, h), (255, 255, 255))
    o.paste(a, (0, 0))
    o.paste(b, (a.size[0] + 8, 0))
    p = os.path.join(bs.PRE, out)
    o.save(p)
    print(p)
