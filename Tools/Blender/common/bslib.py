"""BLIND SPOT shared Blender library (bpy module, Blender 5.x, no GPU).

Conventions (TECHNICAL_DESIGN.md section 2)
  Author in Blender metres, Z up.  UE = (100x, -100y, 100z), yaw_ue = -rotz.
  "Front / room side" of walls and furniture = UE +Y = Blender -Y.
  UV0 is in METRES for tiling materials (1 UV = 1 m); the material scalar `Tiling` = repeats per metre.
  Meshes with their own unique image (signs, photos, screens) use 0..1 UVs and Tiling 1.
  Decal textures carry opacity in the alpha channel of the BC file.

Typical use
    import sys; sys.path.insert(0, ".../Tools/Blender/common"); import bslib as bs
    b = bs.MB("SM_Hos_Box"); b.box((1,.5,.4), (0,0,.2), "MI_Hos_Wood"); obj = b.finish()
    bs.export_mesh(obj, "Hospital", "meshes_hospital", collision="box")
"""
import bpy, bmesh, json, math, os, random, time, fcntl, zlib
from mathutils import Matrix, Vector, Euler, noise as mnoise

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ART = os.path.join(ROOT, "SourceArt")
TEX = os.path.join(ART, "Textures")
MAN = os.path.join(ART, "Manifests")
LAY = os.path.join(ART, "Layouts")
PRE = os.path.join(ART, "Previews")
VERSION = 1


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _LIB.clear()
    _IMG.clear()


def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ------------------------------------------------------------------ mesh builder
class MB:
    """Accumulates bevelled, UV-mapped parts into one mesh. All sizes in metres."""

    def __init__(self, name, seed=None):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UV0")
        self.mats = []
        self.rng = random.Random(seed if seed is not None else name)

    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _merge(self, bm, mat, M, uv="box", grain=None, uvoff=None, smooth=True, uvscale=1.0):
        layer = bm.loops.layers.uv.get("UV0") or bm.loops.layers.uv.new("UV0")
        if uv == "box":
            off = uvoff if uvoff is not None else (self.rng.random() * 7, self.rng.random() * 7)
            box_uv(bm, layer, off, grain, uvscale)
        idx = self.slot(mat)
        for f in bm.faces:
            f.material_index = idx
            f.smooth = smooth
        bm.transform(M)
        if M.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        tmp = bpy.data.meshes.new("tmp")
        bm.to_mesh(tmp)
        bm.free()
        self.bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

    @staticmethod
    def xf(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        """rot in Blender degrees XYZ."""
        return Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector(scale))

    def box(self, size, loc, mat, rot=(0, 0, 0), bevel=0.003, seg=2, grain="auto", cuts=0, jitter=0.0, uvoff=None, taper=None):
        """Bevelled box centred on loc. grain = axis index the texture V follows ('auto' = longest)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            top = v.co.z > 0
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
            if taper and top:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
        if cuts:
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
        b = min(bevel, min(size) * 0.45)
        if b > 0 and not cuts:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        if jitter:
            self._jitter(bm, jitter, 3.0)
        g = max(range(3), key=lambda i: size[i]) if grain == "auto" else grain
        self._merge(bm, mat, self.xf(loc, rot), grain=g, uvoff=uvoff)

    def _jitter(self, bm, amt, freq):
        o = Vector([self.rng.random() * 100 for _ in range(3)])
        for v in bm.verts:
            v.co += mnoise.noise_vector(v.co * freq + o) * amt

    def cyl(self, r, h, loc, mat, rot=(0, 0, 0), seg=20, bevel=0.0015, r2=None, caps=True):
        """Cylinder along local Z, centred on loc."""
        r2 = r if r2 is None else r2
        b = min(bevel, r * .4, h * .4, r2 * .4 if r2 else bevel)
        prof = [(0, -h / 2)] if caps else []
        if b > 0 and caps:
            prof += [(r - b, -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (max(r2 - b, 0.0001), h / 2)]
        else:
            prof += [(r, -h / 2), (r2, h / 2)]
        if caps:
            prof.append((0, h / 2))
        self.lathe(prof, loc, mat, rot, seg)

    def lathe(self, profile, loc, mat, rot=(0, 0, 0), seg=24, arc=360.0, scale=(1, 1, 1), smooth=True):
        """Revolve [(radius, z)...] around local Z; bottom to top gives outward normals."""
        bm = bmesh.new()
        layer = bm.loops.layers.uv.new("UV0")
        n = seg if arc >= 360 else seg + 1
        rings = []
        for r, z in profile:
            if r <= 1e-6:
                rings.append([bm.verts.new((0, 0, z))])
            else:
                rings.append([bm.verts.new((r * math.cos(math.radians(arc) * i / seg), r * math.sin(math.radians(arc) * i / seg), z)) for i in range(n)])
        rmax = max(p[0] for p in profile)
        d = [0]
        for a, b in zip(profile, profile[1:]):
            d.append(d[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        o = (self.rng.random() * 5, self.rng.random() * 5)
        circ = max(0.02, 2 * math.pi * rmax * arc / 360)
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            for i in range(seg):
                j = (i + 1) % n
                if len(A) == 1 and len(B) == 1:
                    continue
                if len(A) == 1:
                    vs, us = [A[0], B[j], B[i]], [(i + .5, k), (i + 1, k + 1), (i, k + 1)]
                elif len(B) == 1:
                    vs, us = [A[i], A[j], B[0]], [(i, k), (i + 1, k), (i + .5, k + 1)]
                else:
                    vs, us = [A[i], A[j], B[j], B[i]], [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]
                try:
                    f = bm.faces.new(vs)
                except ValueError:
                    continue
                for l, (u, kk) in zip(f.loops, us):
                    l[layer].uv = (o[0] + circ * u / seg, o[1] + d[kk])
        self._merge(bm, mat, self.xf(loc, rot, scale), uv=None, smooth=smooth)

    def tube(self, pts, r, mat, seg=10, corner=0.0, csteps=5, closed=False, caps=True, rfun=None):
        """Sweep a circle along a polyline; corner>0 rounds the corners with that radius."""
        P = [Vector(p) for p in pts]
        if corner > 0 and len(P) > 2:
            Q = [P[0]]
            for a, b, c in zip(P, P[1:], P[2:]):
                d1, d2 = (a - b), (c - b)
                k = min(corner, d1.length * .49, d2.length * .49)
                s, e = b + d1.normalized() * k, b + d2.normalized() * k
                for i in range(csteps + 1):
                    t = i / csteps
                    Q.append(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t)
            Q.append(P[-1])
            P = Q
        bm = bmesh.new()
        layer = bm.loops.layers.uv.new("UV0")
        n = len(P)
        T = []
        for i in range(n):
            if closed:
                T.append((P[(i + 1) % n] - P[i - 1]).normalized())
            else:
                T.append((P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized())
        up = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
        N = (up - T[0] * up.dot(T[0])).normalized()
        rings, L = [], [0.0]
        for i in range(n):
            if i:
                N = N - T[i] * N.dot(T[i])
                N = N.normalized() if N.length > 1e-6 else T[i].orthogonal().normalized()
                L.append(L[-1] + (P[i] - P[i - 1]).length)
            B = T[i].cross(N)
            rr = r * (rfun(i / (n - 1)) if rfun else 1)
            rings.append([bm.verts.new(P[i] + (N * math.cos(2 * math.pi * k / seg) + B * math.sin(2 * math.pi * k / seg)) * rr) for k in range(seg)])
        o = (self.rng.random() * 5, self.rng.random() * 5)
        circ = 2 * math.pi * r
        for i in range(n if closed else n - 1):
            A, B2 = rings[i], rings[(i + 1) % n]
            l1 = L[i + 1] if i + 1 < n else L[i] + (P[0] - P[i]).length
            for k in range(seg):
                j = (k + 1) % seg
                f = bm.faces.new([A[k], A[j], B2[j], B2[k]])
                for l, (u, v) in zip(f.loops, [(k, L[i]), (k + 1, L[i]), (k + 1, l1), (k, l1)]):
                    l[layer].uv = (o[0] + circ * u / seg, o[1] + v)
        if caps and not closed:
            for ring, rev in ((rings[0], True), (rings[-1], False)):
                f = bm.faces.new(ring[::-1] if rev else ring)
                for l in f.loops:
                    l[layer].uv = (l.vert.co.x, l.vert.co.y)
        self._merge(bm, mat, Matrix.Identity(4), uv=None)

    def quad(self, corners, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1)), sub=1, double=False, disp=None, uvoff=None):
        """Quad from 4 corners (CCW seen from the front). uv='box' = metres. disp(u,v) = offset along the normal."""
        bm = bmesh.new()
        layer = bm.loops.layers.uv.new("UV0")
        c = [Vector(p) for p in corners]
        nrm = (c[1] - c[0]).cross(c[3] - c[0]).normalized()
        su, sv = (sub, sub) if isinstance(sub, int) else sub
        g = [[None] * (su + 1) for _ in range(sv + 1)]
        for j in range(sv + 1):
            for i in range(su + 1):
                u, v = i / su, j / sv
                p = (c[0] * (1 - u) + c[1] * u) * (1 - v) + (c[3] * (1 - u) + c[2] * u) * v
                if disp:
                    p = p + nrm * disp(u, v)
                g[j][i] = bm.verts.new(p)
        w, h = (c[1] - c[0]).length, (c[3] - c[0]).length
        if uv == "box":
            o = uvoff or (self.rng.random() * 5, self.rng.random() * 5)
            uv = ((o[0], o[1]), (o[0] + w, o[1]), (o[0] + w, o[1] + h), (o[0], o[1] + h))
        U = [Vector((a[0], a[1])) for a in uv]
        for j in range(sv):
            for i in range(su):
                f = bm.faces.new([g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]])
                for l, (a, b) in zip(f.loops, [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]):
                    s, t = a / su, b / sv
                    l[layer].uv = (U[0] * (1 - s) + U[1] * s) * (1 - t) + (U[3] * (1 - s) + U[2] * s) * t
        if double:
            geom = bmesh.ops.duplicate(bm, geom=bm.faces[:])
            fs = [e for e in geom["geom"] if isinstance(e, bmesh.types.BMFace)]
            bmesh.ops.reverse_faces(bm, faces=fs)
            for v in {v for f in fs for v in f.verts}:
                v.co -= nrm * 0.0006
        self._merge(bm, mat, Matrix.Identity(4), uv=None)

    def poly(self, pts, depth, loc, mat, rot=(0, 0, 0), bevel=0.002, grain=None, uvoff=None, uvscale=1.0, seg=2):
        """Extrude a simple 2D outline (XY) by depth along local +Z."""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((p[0], p[1], 0)) for p in pts])
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z += depth
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bevel > 0:
            es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > .6]
            bmesh.ops.bevel(bm, geom=es, offset=min(bevel, depth * .4), segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        big = [f for f in bm.faces if len(f.verts) > 4]
        if big:
            bmesh.ops.triangulate(bm, faces=big)
        self._merge(bm, mat, self.xf(loc, rot), grain=grain, uvoff=uvoff, uvscale=uvscale)

    def custom(self, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), uv="box", grain=None, smooth=True, uvoff=None):
        """Merge your own bmesh (it is freed here)."""
        self._merge(bm, mat, self.xf(loc, rot, scale), uv=uv, grain=grain, smooth=smooth, uvoff=uvoff)

    def warp(self, fn):
        """Apply fn(Vector)->Vector to all vertices so far (dents, sag, lean)."""
        for v in self.bm.verts:
            v.co = fn(v.co.copy())

    def dent(self, amt=0.004, freq=4.0):
        self._jitter(self.bm, amt, freq)

    def finish(self, angle=35.0, weighted=True, weld=0.0):
        if weld:
            bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts[:], dist=weld)
        me = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        obj = _link(bpy.data.objects.new(self.name, me))
        shade(obj, angle, weighted)
        return obj


def box_uv(bm, layer, off=(0, 0), grain=None, scale=1.0):
    """Box projection in metres. V runs along the `grain` axis when given (else Z on sides, Y on top)."""
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
        s = 1 if n[ax] >= 0 else -1
        if ax == 1:
            s = -s
        if grain is not None and grain == a:
            a, b, s = b, a, -s
        for l in f.loops:
            c = l.vert.co
            l[layer].uv = (off[0] + c[a] * s * scale, off[1] + c[b] * scale)


def shade(obj, angle=35.0, weighted=True):
    me = obj.data
    lim = math.radians(angle)
    bm = bmesh.new()
    bm.from_mesh(me)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(0) > lim)
    bm.to_mesh(me)
    bm.free()
    if weighted:
        m = obj.modifiers.new("wn", "WEIGHTED_NORMAL")
        m.keep_sharp = True
        m.weight = 60
        apply_modifiers(obj)


def apply_modifiers(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old, obj.data = obj.data, me
    obj.modifiers.clear()
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me.name = obj.name


# ------------------------------------------------------------------ export
def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def bounds_cm(me):
    """(size, min, max) in UE centimetres."""
    if not me.vertices:
        return [0, 0, 0], [0, 0, 0], [0, 0, 0]
    xs, ys, zs = zip(*[v.co for v in me.vertices])
    lo = [min(xs) * 100, -max(ys) * 100, min(zs) * 100]
    hi = [max(xs) * 100, -min(ys) * 100, max(zs) * 100]
    return [round(b - a, 2) for a, b in zip(lo, hi)], [round(a, 2) for a in lo], [round(a, 2) for a in hi]


def export_fbx(objs, path, armature=False, **kw):
    """Static meshes: vertices in centimetres, identity node transforms, axes equal to UE's import space
    (Z up, -Y front, right handed), so UE only flips Y: ue = (100x, -100y, 100z).
    armature=True leaves data untouched (metres, UnitScaleFactor 100); pass exporter options through kw."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc = bpy.context.scene
    old = sc.unit_settings.scale_length
    objs = list(objs) if isinstance(objs, (list, tuple)) else [objs]
    saved = []
    if not armature:
        S = Matrix.Scale(100.0, 4)
        for o in objs:
            orig, nm = o.data, o.data.name
            cp = orig.copy()
            cp.transform(S)
            orig.name = nm + "_src"
            o.data = cp
            cp.name = o.name
            saved.append((o, orig, nm))
        sc.unit_settings.scale_length = 0.01
    for o in bpy.context.view_layer.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    args = dict(filepath=path, use_selection=True, global_scale=1.0, apply_unit_scale=True,
                apply_scale_options='FBX_SCALE_NONE', axis_forward='Y', axis_up='Z', object_types={'MESH', 'ARMATURE'},
                use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=False, add_leaf_bones=False,
                bake_anim=False, path_mode='STRIP', embed_textures=False)
    args.update(kw)
    try:
        bpy.ops.export_scene.fbx(**args)
    finally:
        sc.unit_settings.scale_length = old
        for o, orig, nm in saved:
            t = o.data
            o.data = orig
            bpy.data.meshes.remove(t)
            orig.name = nm


def _update_json(path, fn):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        d = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        fn(d)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(sorted(d.items())), f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    try:
        os.remove(path + ".lock")
    except OSError:
        pass


def export_mesh(obj, category, manifest, collision="complex", nanite=True, physics=False, mass=0.0, status="final", note=None):
    """FBX + manifest entry (bounds, slots, triangles). `manifest` is the file name without .json."""
    me = obj.data
    rel = f"Meshes/{category}/{obj.name}.fbx"
    export_fbx(obj, os.path.join(ART, rel))
    size, lo, hi = bounds_cm(me)
    e = {"file": rel, "category": category, "bounds_cm": size, "min_cm": lo, "max_cm": hi, "nanite": nanite,
         "collision": collision, "slots": [m.name for m in me.materials], "physics": physics, "mass_kg": mass,
         "status": status, "triangles": tri_count(me)}
    if note:
        e["note"] = note
    _update_json(os.path.join(MAN, manifest + ".json"), lambda d: d.__setitem__(obj.name, e))
    return e


def write_materials(mats, manifest):
    """Replace the content of a materials_*.json manifest."""
    def f(d):
        d.clear()
        d.update(mats)
    _update_json(os.path.join(MAN, manifest + ".json"), f)


# ------------------------------------------------------------------ UE <-> Blender
def ue_matrix(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """UE cm + [pitch,yaw,roll] degrees -> Blender metre matrix (exact, handedness-safe)."""
    p, y, r = [math.radians(a) for a in rot]
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    X = (cp * cy, cp * sy, sp)
    Y = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp)
    Z = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    R = Matrix(((X[0], Y[0], Z[0]), (X[1], Y[1], Z[1]), (X[2], Y[2], Z[2])))
    F = Matrix.Diagonal((1, -1, 1))
    M = (F @ R @ F @ Matrix.Diagonal(Vector(scale))).to_4x4()
    M.translation = Vector((loc[0] / 100, -loc[1] / 100, loc[2] / 100))
    return M


# ------------------------------------------------------------------ manifests / material preview
def load_manifests():
    meshes, mats = {}, {}
    if os.path.isdir(MAN):
        for f in sorted(os.listdir(MAN), key=lambda f: ("hero" in f, f)):      # hero versions win
            if not f.endswith(".json"):
                continue
            d = json.load(open(os.path.join(MAN, f), encoding="utf-8"))
            if f.startswith("materials"):
                mats.update(d)
            else:
                meshes.update({k: v for k, v in d.items() if isinstance(v, dict) and "file" in v})
    return meshes, mats


_LIB, _IMG = {}, {}
TEX_LIMIT = 2048


def _wait_png(p, limit=90):
    """Other scripts may be writing the file right now: wait until the PNG has its end chunk."""
    for _ in range(limit):
        try:
            with open(p, "rb") as f:
                f.seek(-12, 2)
                if f.read(12)[4:8] == b"IEND":
                    return
        except OSError:
            pass
        time.sleep(1)
    print("INCOMPLETE PNG", p)


def _img(name, color):
    if not name:
        return None
    key = (name, color)
    if key in _IMG:
        return _IMG[key]
    p = os.path.join(TEX, name + ".png")
    if not os.path.exists(p):
        print("MISSING TEXTURE", name)
        _IMG[key] = None
        return None
    _wait_png(p)
    im = bpy.data.images.load(p)
    if max(im.size) > TEX_LIMIT:
        k = TEX_LIMIT / max(im.size)
        im.scale(int(im.size[0] * k), int(im.size[1] * k))
    im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    _IMG[key] = im
    return im


def make_material(name, spec, mat=None):
    """Cycles approximation of the UE masters from one manifest entry (N is DirectX: green is flipped here)."""
    mat = mat or bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "Principled BSDF"
    L.new(bsdf.outputs[0], out.inputs[0])
    if not spec:
        bsdf.inputs["Base Color"].default_value = (.8, 0, .8, 1)
        return mat
    sc, vec, tex, master = spec.get("scalars", {}), spec.get("vectors", {}), spec.get("textures", {}), spec.get("master", "M_Surface")
    tint = list(vec.get("Tint", [1, 1, 1]))[:3]
    uv = N.new("ShaderNodeUVMap")
    mp = N.new("ShaderNodeMapping")
    t = sc.get("Tiling", 1)
    mp.inputs["Scale"].default_value = (sc.get("TilingU", t), sc.get("TilingV", t), 1)
    L.new(uv.outputs[0], mp.inputs[0])

    def node(im):
        n = N.new("ShaderNodeTexImage")
        n.image = im
        L.new(mp.outputs[0], n.inputs[0])
        return n

    def math_(op, a, b):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    def mul_col(a, fac, b_socket=None, b_value=None):
        m = N.new("ShaderNodeMix")
        m.data_type, m.blend_type = 'RGBA', 'MULTIPLY'
        m.inputs[0].default_value = fac
        L.new(a, m.inputs[6])
        if b_socket:
            L.new(b_socket, m.inputs[7])
        else:
            m.inputs[7].default_value = b_value
        return m.outputs[2]

    bc, nm, orm = _img(tex.get("BC"), True), _img(tex.get("N"), False), _img(tex.get("ORM"), False)
    alpha = col = None
    if bc:
        b = node(bc)
        col = mul_col(b.outputs[0], 1, b_value=(*tint, 1))
        alpha = b.outputs[1]
    if orm:
        sp = N.new("ShaderNodeSeparateColor")
        L.new(node(orm).outputs[0], sp.inputs[0])
        L.new(math_('MULTIPLY', sp.outputs[1], sc.get("RoughnessScale", 1)), bsdf.inputs["Roughness"])
        L.new(sp.outputs[2], bsdf.inputs["Metallic"])
        if col:
            cc = N.new("ShaderNodeCombineColor")
            for i in range(3):
                L.new(sp.outputs[0], cc.inputs[i])
            col = mul_col(col, .6, b_socket=cc.outputs[0])
    else:
        bsdf.inputs["Roughness"].default_value = sc.get("Roughness", .6)
        bsdf.inputs["Metallic"].default_value = sc.get("Metallic", 0)
    film = pud = None
    if master == "M_Surface" and (sc.get("Wetness") or sc.get("PuddleAmount") or sc.get("MacroStrength")):
        # same recipe as the UE master: world-space macro noise drives tone, a thin film and standing water
        geo = N.new("ShaderNodeNewGeometry")

        def noise(period, off):
            n = N.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = 1 / period
            n.inputs["Detail"].default_value = 4
            v = N.new("ShaderNodeVectorMath")
            v.inputs[1].default_value = (off, off * 1.7, off * .6)
            L.new(geo.outputs["Position"], v.inputs[0])
            L.new(v.outputs[0], n.inputs["Vector"])
            return n.outputs[0]

        def step(x, lo, hi):
            n = N.new("ShaderNodeMapRange")
            n.interpolation_type = 'SMOOTHSTEP'
            n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
            L.new(x, n.inputs[0])
            return n.outputs[0]

        def mixf(f, x, y):
            n = N.new("ShaderNodeMix")
            for i, q in ((0, f), (2, x), (3, y)):
                if isinstance(q, (int, float)):
                    n.inputs[i].default_value = q
                else:
                    L.new(q, n.inputs[i])
            return n.outputs[0]

        ps = sc.get("MacroScale", 3.0)
        n1, n2 = noise(ps, 3.1), noise(ps / 5.3, 7.7)
        if col and sc.get("MacroStrength"):
            f = mixf(sc["MacroStrength"], 1.0, math_('ADD', .25, math_('MULTIPLY', n1, 1.5)))
            cc = N.new("ShaderNodeCombineColor")
            for i in range(3):
                L.new(f, cc.inputs[i])
            col = mul_col(col, 1, b_socket=cc.outputs[0])
        if sc.get("Wetness"):
            film = math_('MULTIPLY', mixf(sc.get("DryPatches", .6), 1.0, step(n2, .36, .56)), sc["Wetness"])
        if sc.get("PuddleAmount"):
            m = math_('SUBTRACT', 1.0, math_('ADD', math_('MULTIPLY', n1, .65), math_('MULTIPLY', n2, .35)))
            e0 = .72 - .44 * sc["PuddleAmount"]
            pud = step(m, e0, e0 + sc.get("PuddleSoftness", .12) * .5)
        r = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].links else sc.get("Roughness", .6)
        if film:
            wr = math_('ADD', sc.get("WetRoughness", .07), math_('MULTIPLY', n2, .10))
            r = mixf(film, r, math_('MINIMUM', r, wr))
            wetc = mixf(film, 1.0, sc.get("WetDarkening", .72))
        else:
            wetc = 1.0
        if pud:
            r = mixf(pud, r, .02)
            wetc = mixf(pud, wetc, sc.get("WetDarkening", .72) * .92)
        if not isinstance(r, float):
            L.new(r, bsdf.inputs["Roughness"])
        if col and not isinstance(wetc, float):
            cc = N.new("ShaderNodeCombineColor")
            for i in range(3):
                L.new(wetc, cc.inputs[i])
            col = mul_col(col, 1, b_socket=cc.outputs[0])
    if col:
        L.new(col, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*tint, 1)
    if nm:
        sp = N.new("ShaderNodeSeparateColor")
        L.new(node(nm).outputs[0], sp.inputs[0])
        cb = N.new("ShaderNodeCombineColor")
        L.new(sp.outputs[0], cb.inputs[0])
        L.new(math_('SUBTRACT', 1.0, sp.outputs[1]), cb.inputs[1])
        L.new(sp.outputs[2], cb.inputs[2])
        ncol = cb.outputs[0]
        det = os.path.join(ROOT, "Tools", "Editor", "DefaultTextures", "T_BS_DetailN.png")
        if sc.get("DetailStrength") and master == "M_Surface" and os.path.exists(det):      # fine grain, added like in the UE master (only when set explicitly)
            dim = bpy.data.images.load(det, check_existing=True)
            dim.colorspace_settings.name = 'Non-Color'
            dt = N.new("ShaderNodeTexImage")
            dt.image = dim
            dm = N.new("ShaderNodeVectorMath")
            dm.operation = 'SCALE'
            dm.inputs[3].default_value = sc.get("DetailTiling", 6)
            L.new(mp.outputs[0], dm.inputs[0])
            L.new(dm.outputs[0], dt.inputs[0])
            ds = N.new("ShaderNodeSeparateColor")
            L.new(dt.outputs[0], ds.inputs[0])
            ks = sc["DetailStrength"]
            add = N.new("ShaderNodeCombineColor")
            src = (sp.outputs[0], math_('SUBTRACT', 1.0, sp.outputs[1]))
            dsr = (ds.outputs[0], math_('SUBTRACT', 1.0, ds.outputs[1]))
            for i in range(2):
                L.new(math_('ADD', src[i], math_('MULTIPLY', math_('SUBTRACT', dsr[i], .5), ks)), add.inputs[i])
            L.new(sp.outputs[2], add.inputs[2])
            ncol = add.outputs[0]
        nn = N.new("ShaderNodeNormalMap")
        ns = sc.get("NormalStrength", 1)
        if film or pud:                     # water levels the surface
            q = mixf(film, ns, ns * sc.get("WetFlatten", .35)) if film else ns
            q = mixf(pud, q, .02) if pud else q
            L.new(q, nn.inputs["Strength"])
        else:
            nn.inputs["Strength"].default_value = ns
        L.new(ncol, nn.inputs["Color"])
        L.new(nn.outputs[0], bsdf.inputs["Normal"])
    em = _img(tex.get("E"), True)
    if master == "M_Emissive" or em:
        if em:
            L.new(node(em).outputs[0], bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = (*tint, 1)
        bsdf.inputs["Emission Strength"].default_value = _nits(sc.get("EmissiveStrength", 1))
    elif master == "M_Decal" and sc.get("EmissiveStrength"):
        bsdf.inputs["Emission Color"].default_value = (*tint, 1)
        bsdf.inputs["Emission Strength"].default_value = _nits(sc["EmissiveStrength"])
    if PHOTO is not None and bsdf.inputs["Emission Strength"].default_value > 0:
        # lamps light the scene through real lights (as in UE); the glowing mesh is only seen directly or mirrored
        lp = N.new("ShaderNodeLightPath")
        v = math_('ADD', lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
        v = math_('MINIMUM', math_('ADD', v, lp.outputs["Is Transmission Ray"]), 1.0)
        L.new(math_('MULTIPLY', v, bsdf.inputs["Emission Strength"].default_value), bsdf.inputs["Emission Strength"])
        mat.cycles.emission_sampling = 'NONE'
    if master in ("M_Glass", "M_Water"):
        tr = N.new("ShaderNodeBsdfTransparent")
        g = sc.get("GlassTint", .92)
        tr.inputs[0].default_value = (g * tint[0], g * tint[1], g * tint[2], 1)
        mx = N.new("ShaderNodeMixShader")
        fr = N.new("ShaderNodeFresnel")
        fr.inputs[0].default_value = 1.45
        base = math_('ADD', fr.outputs[0], sc.get("Opacity", .12))
        if alpha:
            base = math_('MULTIPLY', base, alpha) if master == "M_Water" else math_('ADD', fr.outputs[0], alpha)
        cl = N.new("ShaderNodeClamp")
        L.new(base, cl.inputs[0])
        L.new(cl.outputs[0], mx.inputs[0])
        L.new(tr.outputs[0], mx.inputs[1])
        L.new(bsdf.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs[0])
    elif (master in ("M_Decal", "M_Foliage") or sc.get("Masked")) and alpha:
        L.new(math_('MULTIPLY', alpha, sc.get("Opacity", 1)), bsdf.inputs["Alpha"])
    if master == "M_Cloth":
        bsdf.inputs["Sheen Weight"].default_value = .25
    if master == "M_Skin":
        bsdf.inputs["Subsurface Weight"].default_value = .15
        bsdf.inputs["Subsurface Radius"].default_value = (.012, .004, .002)
    return mat


# ------------------------------------------------------------------ layout loader
def import_mesh(asset, meshes):
    """Imports the exported FBX (a true round trip) and returns cached mesh data in metres."""
    if asset in _LIB:
        return _LIB[asset]
    e = meshes.get(asset)
    p = os.path.join(ART, e["file"]) if e else None
    if not p or not os.path.exists(p):
        print("MISSING MESH", asset)
        _LIB[asset] = None
        return None
    before = set(bpy.data.objects)
    bpy.ops.wm.fbx_import(filepath=p, use_custom_normals=True, use_anim=False)
    new = [o for o in bpy.data.objects if o not in before]
    m = next(o for o in new if o.type == 'MESH')
    me = m.data.copy()
    me.transform(m.matrix_world)
    me.name = asset
    for i, mt in enumerate(me.materials):
        nm = e["slots"][i] if i < len(e["slots"]) else mt.name
        if mt is None or mt.name != nm:
            me.materials[i] = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    old = [(o.data, list(o.data.materials)) for o in new if o.type == 'MESH']
    for o in new:
        bpy.data.objects.remove(o)
    for d, ms in old:
        bpy.data.meshes.remove(d)
        for x in ms:
            if x and not x.users:
                bpy.data.materials.remove(x)
    _LIB[asset] = me
    return me


def place(asset, M, meshes, name=None):
    me = import_mesh(asset, meshes)
    if not me:
        return None
    o = _link(bpy.data.objects.new(name or asset, me))
    o.matrix_world = M
    return o


def kelvin(t):
    """Linear RGB of a black body, normalised to max 1."""
    t = t / 100
    r = 1 if t <= 66 else min(1, 1.292936 * (t - 60) ** -.1332)
    g = min(1, max(0, (.390082 * math.log(t) - .631841) if t <= 66 else 1.12989 * (t - 60) ** -.0755))
    b = 1 if t >= 66 else (0 if t <= 19 else min(1, max(0, .543207 * math.log(t - 10) - 1.196254)))
    return [c ** 2.2 for c in (r, g, b)]


LM_TO_W = 1 / 60.0      # preview constant; overall exposure is set on the view transform
SUN_SCALE = 0.6         # preview irradiance per UE lux
# Physical mode (opt-in, set by the caller): W/m2 per lux. All light kinds and emissives (nits) then share one scale,
# with factors measured against Cycles: E*r2 = P/4pi for point and spot, P/pi for an area light, E = energy for the sun.
PHOTO = None


def light_energy(kind, v, unit="lm"):
    """Cycles energy for a UE intensity. UE: point cd = lm/4pi, rect and spot cd = lm/pi."""
    if PHOTO is None:
        return v * SUN_SCALE if kind == "directional" else v * (12.57 if unit == "cd" else 1) * LM_TO_W
    if kind == "directional":
        return v * PHOTO
    cd = v if unit == "cd" else v / (4 * math.pi if kind == "point" else math.pi)
    return cd * PHOTO * (math.pi if kind == "rect" else 4 * math.pi)


def _nits(v):
    return v * (PHOTO or 1)


def add_light(kind, M, lm, color, name="L", size=(.1, .1), inner=20, outer=45, radius=.03, shadows=True, unit="lm"):
    d = bpy.data.lights.new(name, {'spot': 'SPOT', 'point': 'POINT', 'rect': 'AREA', 'directional': 'SUN'}[kind])
    d.color = color
    d.energy = light_energy(kind, lm, unit)
    d.use_shadow = shadows
    if kind == 'rect':
        d.shape = 'RECTANGLE'
        d.size, d.size_y = size
    elif kind == 'spot':
        d.spot_size = math.radians(outer * 2)
        d.spot_blend = max(0, min(1, 1 - inner / outer))
        d.shadow_soft_size = radius
    elif kind == 'point':
        d.shadow_soft_size = radius
    o = _link(bpy.data.objects.new(name, d))
    # UE lights shine along +X with width on Y; Blender lights shine along -Z with size on X
    o.matrix_world = M @ AIM if kind != 'point' else M
    return o


# columns: Blender light X = local Y, Y = local Z, -Z = local X
AIM = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

FLICKER = {"Steady": 1.0, "Faulty": .75, "Irregular": .55, "Broken": 0.0}


def load_layout(name_or_path, variants=(), door_angles=None, lights_off=(), flicker=None, skip=(), actors=True):
    """Assemble SourceArt/Layouts/<name>.json. Entries that carry a variant appear only if it is in `variants`.
    lights_off: actor/light ids or circuit names. door_angles: {door id: degrees}. Returns the layout dict."""
    path = name_or_path if os.path.sep in name_or_path else os.path.join(LAY, name_or_path + ".json")
    d = json.load(open(path, encoding="utf-8"))
    meshes, mats = load_manifests()
    fl = dict(FLICKER, **(flicker or {}))

    def on(e):
        return (not e.get("variant") or e["variant"] in variants) and e.get("id") not in skip

    def mx(e):
        return ue_matrix(e["loc"], e.get("rot", (0, 0, 0)), e.get("scale", (1, 1, 1)))

    for e in d.get("meshes", []):
        if on(e):
            o = place(e["asset"], mx(e), meshes, e.get("id") or e["asset"])
            if o and e.get("cast_shadow") is False:
                o.visible_shadow = False
    for e in d.get("lights", []):
        if not on(e) or e["type"] == "sky" or e.get("id") in lights_off:
            continue
        c = [a * b for a, b in zip(e.get("color", (1, 1, 1)), kelvin(e.get("temperature", 6500)))]
        if e["type"] == "directional":
            o = add_light("directional", mx(e), e["intensity"], c, e.get("id", "sun"))
            o.data.angle = math.radians(e.get("source_angle", .6))
        else:
            add_light(e["type"], mx(e), e["intensity"], c, e.get("id", "L"), (e.get("width", 10) / 100, e.get("height", 10) / 100),
                      e.get("inner", 20), e.get("outer", 45), e.get("source_radius", 3) / 100, e.get("shadows", True), e.get("unit", "lm"))
    for e in d.get("decals", []):
        if on(e):
            place_decal(e)
    if actors:
        for e in d.get("actors", []):
            if on(e):
                _place_actor(e, meshes, mx(e), door_angles or {}, fl, lights_off)
    build_materials(mats)
    return d


def build_materials(mats):
    """Give every material in the file its preview shader; unknown names turn magenta."""
    for m in list(bpy.data.materials):
        if m.name.startswith("_") or not m.users:
            continue
        if m.name not in mats:
            print("NO MATERIAL SPEC", m.name)
        make_material(m.name, mats.get(m.name), m)


def place_decal(e):
    """Decals project along local +X; the preview is a quad just in front of the surface at the box centre."""
    M = ue_matrix(e["loc"], e.get("rot", (0, 0, 0)))
    _, dy, dz = [s / 100 for s in e["size"]]
    me = bpy.data.meshes.new(e["material"])
    h = -.0015 - .0002 * (zlib.crc32(str(e.get("id")).encode()) % 7)
    # seen along +X, UE +Y is on the right, which is Blender -Y
    me.from_pydata([(h, dy / 2, -dz / 2), (h, -dy / 2, -dz / 2), (h, -dy / 2, dz / 2), (h, dy / 2, dz / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UV0")
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l.uv = c
    me.materials.append(bpy.data.materials.get(e["material"]) or bpy.data.materials.new(e["material"]))
    o = _link(bpy.data.objects.new(e.get("id") or "decal", me))
    o.matrix_world = M
    o.visible_shadow = False
    return o


# handle position on a door leaf, measured from the hinge (LeafWidth - inset, height); keep equal to ABSDoorActor
HANDLE_INSET, HANDLE_Z = 8.0, 100.0


def _place_actor(e, meshes, M, door_angles, fl, lights_off):
    p, c = e.get("props", {}), e["class"]
    nm = e.get("id") or c
    if c == "BSDoorActor":
        if p.get("FrameMesh"):
            place(p["FrameMesh"], M, meshes, nm + "_frame")
        a = door_angles.get(nm, p.get("MaxAngle", 100) if p.get("bStartOpen") else 0)
        L = M @ ue_matrix(rot=(0, a, 0))
        if p.get("LeafMesh"):
            place(p["LeafMesh"], L, meshes, nm + "_leaf")
        if p.get("HandleMesh"):
            place(p["HandleMesh"], L @ ue_matrix((p.get("LeafWidth", 100) - HANDLE_INSET, 0, HANDLE_Z)), meshes, nm + "_handle")
        return
    pair = {"BSDrawerActor": ("BodyMesh", "DrawerMesh"), "BSHidingSpot": ("Mesh", "DoorMesh")}.get(c, ("Mesh",))
    for k in pair:
        if not p.get(k):
            continue
        D = M
        if k == "DoorMesh":                 # hinge = lower left front corner of the body, as ABSHidingSpot does
            body = import_mesh(p.get("Mesh"), meshes)
            if body:
                lo, hi = bounds_cm(body)
                D = M @ ue_matrix((lo[0], hi[1], lo[2]), (0, (door_angles or {}).get(nm, 0), 0))
        place(p[k], D, meshes, nm if k == "Mesh" else nm + "_" + k)
    off = nm in lights_off or p.get("Circuit") in lights_off
    if c == "BSFluorescentLight" and not off:
        k = fl.get(nm, fl.get(p.get("FlickerMode", "Steady"), 1))
        if k > 0:
            add_light("rect", M @ ue_matrix((0, 0, -13), (-90, 90, 0)), p.get("Lumens", 1800) * k, kelvin(p.get("Temperature", 4000)), nm + "_L", (1.15, .10))
    if c == "BSEmergencyLight" and not off:
        add_light("point", M @ ue_matrix((0, 14, 0)), p.get("Lumens", 120), (1, .03, .015), nm + "_L", radius=.05)


# ------------------------------------------------------------------ rendering
def camera_ue(loc, rot=None, target=None, fov=74, dof=None, fstop=4):
    """Camera given in UE cm; `rot` as in the layout `cameras` list, or `target`. fov = horizontal degrees."""
    cd = bpy.data.cameras.new("cam")
    cd.angle = math.radians(fov)
    cd.clip_start = .02
    cd.clip_end = 3000
    o = _link(bpy.data.objects.new("cam", cd))
    if target is not None:
        p = ue_matrix(loc).translation
        t = ue_matrix(target).translation
        o.matrix_world = Matrix.Translation(p) @ (t - p).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    else:
        o.matrix_world = ue_matrix(loc, rot or (0, 0, 0)) @ AIM
    if dof:
        cd.dof.use_dof = True
        cd.dof.focus_distance = dof / 100
        cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o
    return o


def world(color=(.01, .013, .02), strength=1.0):
    w = bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    bg = w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength
    out = w.node_tree.nodes.new("ShaderNodeOutputWorld")
    w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    return w


def fog_box(lo, hi, density=.02, color=(.8, .85, .9), aniso=.35):
    """Homogeneous scattering volume between two UE cm corners."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    me = bpy.data.meshes.new("_fog")
    bm.to_mesh(me)
    bm.free()
    o = _link(bpy.data.objects.new("_fog", me))
    a, b = ue_matrix(lo).translation, ue_matrix(hi).translation
    o.location = (a + b) / 2
    o.scale = [abs(x) for x in (b - a)]
    m = bpy.data.materials.new("_fog")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    v = m.node_tree.nodes.new("ShaderNodeVolumeScatter")
    v.inputs["Color"].default_value = (*color, 1)
    v.inputs["Density"].default_value = density
    v.inputs["Anisotropy"].default_value = aniso
    out = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    m.node_tree.links.new(v.outputs[0], out.inputs[1])
    me.materials.append(m)
    return o


def render(path, res=(960, 540), samples=48, exposure=0.0, look="AgX - Medium High Contrast", bounces=4, threads=2, clamp=4.0,
           time_limit=0, noise=.03, volume_bounces=0, transparent=12, bracket=(), grade=True, vignette=.08, grain=0.0, sat=.85):
    """Cycles CPU render, OIDN denoised, optional light grade. Returns seconds."""
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = noise
    c.use_denoising = True
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
        c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        c.denoising_prefilter = 'ACCURATE'
    except Exception as ex:
        print("denoiser:", ex)
    c.max_bounces = bounces
    c.diffuse_bounces = c.glossy_bounces = min(3, bounces) if bounces <= 4 else bounces - 2
    c.transparent_max_bounces = transparent
    c.transmission_bounces = 2
    c.volume_bounces = volume_bounces
    c.sample_clamp_indirect = clamp
    c.caustics_reflective = c.caustics_refractive = False
    c.time_limit = time_limit
    s.render.threads_mode = 'FIXED'
    s.render.threads = threads
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = 'AgX'
    try:
        s.view_settings.look = look
    except TypeError:
        s.view_settings.look = 'None'
    s.view_settings.exposure = exposure
    if not s.world:
        world()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    for ev in bracket:                      # same render at other exposures: <path>_ev+0.5.png
        s.view_settings.exposure = exposure + ev
        p = f"{path[:-4]}_ev{ev:+.1f}.png"
        bpy.data.images["Render Result"].save_render(p, scene=s)
        if grade:
            _grade(p, vignette, grain, sat)
    if grade:
        _grade(path, vignette, grain, sat)
    dt = time.time() - t
    print(f"RENDER {path} {dt:.1f}s")
    return dt


def _grade(path, vignette, grain, sat):
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(path).convert("RGB")).astype("f4") / 255
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    r = ((x / w - .5) ** 2 + (y / h - .5) ** 2 * .6) * 2.6
    a = a * (1 - vignette * np.clip(r, 0, 1) ** 1.2)[..., None]
    l = a.mean(2, keepdims=True)
    a = l + (a - l) * sat
    n = np.random.default_rng(3).normal(0, grain, (h, w, 1)) * (.4 + .6 * np.sqrt(np.clip(l, 0, 1)))
    Image.fromarray((np.clip(a + n, 0, 1) * 255).astype("u1")).save(path)


def compare(ref_path, render_path, out_path, width=960):
    """Side-by-side (reference | render) plus luminance statistics. The reference is only ever used for this."""
    import numpy as np
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in (ref_path, render_path)]
    h = round(width * ims[1].size[1] / ims[1].size[0])
    ims = [i.resize((width, h), Image.LANCZOS) for i in ims]
    o = Image.new("RGB", (width * 2 + 8, h), (255, 255, 255))
    o.paste(ims[0], (0, 0))
    o.paste(ims[1], (width + 8, 0))
    o.save(out_path)
    st = {}
    for n, i in zip(("ref", "render"), ims):
        a = np.asarray(i).astype("f4") / 255
        l = a @ np.array([.2126, .7152, .0722], "f4")
        g = l[:h // 3 * 3, :width // 4 * 4].reshape(3, h // 3, 4, width // 4).mean((1, 3))
        st[n] = {"mean": round(float(l.mean()), 3), "p5": round(float(np.percentile(l, 5)), 3), "p50": round(float(np.percentile(l, 50)), 3),
                 "p95": round(float(np.percentile(l, 95)), 3), "rgb": [round(float(x), 3) for x in a.mean((0, 1))], "grid3x4": np.round(g, 2).tolist()}
        print(n, st[n])
    return st


def contact_sheet(path, names, cols=4, cell=1.6, res=(960, 540), samples=24, view=(25, 35), exposure=0.0):
    """Quick look at individual meshes, each scaled to fit its cell. view = (tilt, turn) degrees."""
    reset()
    meshes, mats = load_manifests()
    rows = math.ceil(len(names) / cols)
    for i, n in enumerate(names):
        me = import_mesh(n, meshes)
        if not me:
            continue
        o = _link(bpy.data.objects.new(n, me))
        lo = Vector([min(v.co[k] for v in me.vertices) for k in range(3)])
        hi = Vector([max(v.co[k] for v in me.vertices) for k in range(3)])
        k = (cell * .8) / max((hi - lo).length * .85, .001)
        R = Matrix.Rotation(math.radians(view[0]), 4, 'X') @ Matrix.Rotation(math.radians(view[1]), 4, 'Z')
        o.matrix_world = Matrix.Translation(((i % cols) * cell, 0, (rows - 1 - i // cols) * cell * .9)) @ R @ Matrix.Scale(k, 4) @ Matrix.Translation(-(lo + hi) / 2)
    build_materials(mats)
    W, H = cols * cell, rows * cell * .9
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = max(W, H * res[0] / res[1])
    o = _link(bpy.data.objects.new("c", cd))
    o.location = ((cols - 1) * cell / 2, -20, (rows - 1) * cell * .45)
    o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.scene.camera = o
    world((.22, .24, .27), 1)
    s = bpy.data.lights.new("k", 'SUN')
    s.energy, s.angle = 3, .2
    so = _link(bpy.data.objects.new("k", s))
    so.rotation_euler = (math.radians(50), 0, math.radians(-40))
    return render(path, res, samples, exposure, grade=False, look="None")
