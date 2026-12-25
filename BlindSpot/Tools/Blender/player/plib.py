"""Shared helpers of the first-person player (Aras) pipeline. Builds on characters/chlib.py and rig.py without changing them.

Canonical hand space ("H"): right hand, metres, wrist joint at the origin, +Y along the middle metacarpal towards the fingers,
+Z out of the back of the hand, +X towards the little finger side. The left hand is the X mirror.
"""
import os, sys
SCR = os.environ.setdefault("BS_CHAR_CACHE", "/tmp/claude-0/s/906908889259/scratchpad/player/cache")
HERE_P = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE_P, os.path.join(HERE_P, "..", "characters")]
from chlib import *  # noqa
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
THREADS = int(os.environ.get("BS_THREADS", "2"))
WORK = os.path.join(os.path.dirname(SCR), "img"); os.makedirs(WORK, exist_ok=True)


# ------------------------------------------------------------------ quick look renders
def scene(world=(.05, .055, .06), strength=1.):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = THREADS
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*world, 1); bg.inputs[1].default_value = strength
    return s

def clay(name="clay", col=(.45, .43, .41), rough=.55, metal=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal; return m

def mobj(name, V, F, mats=None, UV=None, mi=None, smooth_=True, normals=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F).tolist())
    for m in (mats if isinstance(mats, (list, tuple)) else [mats] if mats else []): me.materials.append(m)
    if smooth_: me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if mi is not None: me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    if UV is not None: l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(UV, float).ravel())
    me.update()
    if normals is not None: me.normals_split_custom_set_from_vertices(np.asarray(normals).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def look_at(o, eye, target, up=(0, 0, 1)):
    from mathutils import Matrix, Vector
    f = norm(np.asarray(target, float) - np.asarray(eye, float)); r = np.cross(f, up); r = norm(r if np.linalg.norm(r) > 1e-4 else np.cross(f, [0, 1, 0])); u = np.cross(r, f)
    M = np.eye(4); M[:3, 0] = r; M[:3, 1] = u; M[:3, 2] = -f; M[:3, 3] = eye; o.matrix_world = Matrix(M.tolist())

def cam(eye, target, lens=50, up=(0, 0, 1), hfov=None):
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); bpy.context.scene.collection.objects.link(o); look_at(o, eye, target, up)
    c.lens = lens; c.clip_start = .005
    if hfov: c.sensor_fit = "HORIZONTAL"; c.angle = np.radians(hfov)
    bpy.context.scene.camera = o; return o

def area(eye, target, watts, size, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.energy = watts; l.size = size; l.color = col; o = bpy.data.objects.new("a", l); bpy.context.scene.collection.objects.link(o); look_at(o, eye, target); return o

def render(path, w=640, h=480, spp=32, exposure=0., look="AgX - Medium High Contrast", bounces=4):
    s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.filepath = path; r.image_settings.file_format = "PNG"
    s.cycles.samples = spp; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .02 if spp < 200 else .005
    s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = bounces; s.cycles.sample_clamp_indirect = 4; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.view_settings.view_transform = "AgX"; s.view_settings.look = look; s.view_settings.exposure = exposure
    bpy.ops.render.render(write_still=True)

def strip(paths, out, cols=None):
    from PIL import Image
    I = [Image.open(p).convert("RGB") for p in paths]; cols = cols or len(I); w, h = I[0].size; rows = (len(I) + cols - 1) // cols
    o = Image.new("RGB", (w * cols, h * rows))
    for i, im in enumerate(I): o.paste(im, (w * (i % cols), h * (i // cols)))
    o.save(out)

def quad_edges(F): return np.unique(np.sort(edges_of(F), 1), axis=0)
