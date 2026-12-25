"""Cheap Cycles previews (CPU, 2 threads). Blender renders, not Unreal screenshots."""
import bpy, math
from chlib import *
from mathutils import Vector, Matrix

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"
    s.render.threads_mode = "FIXED"; s.render.threads = 1
    s.cycles.samples = 24; s.cycles.use_denoising = True; s.cycles.max_bounces = 4
    s.view_settings.view_transform = "AgX"; s.render.use_persistent_data = True
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.02, .022, .026, 1)
    return s
def world(c, k=1):
    b = bpy.context.scene.world.node_tree.nodes["Background"]; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = k
def obj(name, V, F, mat=None, smooth_=True, UV=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.update()
    if smooth_: me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if UV is not None: l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(UV).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def clay(name="clay", col=(.35, .34, .33), rough=.45):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Roughness"].default_value = rough; return m
def cam(loc, target, lens=50):
    c = bpy.data.cameras.new("c"); c.lens = lens; o = bpy.data.objects.new("c", c); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.camera = o; return o
def area(loc, target, power, size=1, col=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.energy = power; l.size = size; l.color = col
    o = bpy.data.objects.new("a", l); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def render(path, w=960, h=540, samples=24):
    s = bpy.context.scene; s.render.resolution_x = w; s.render.resolution_y = h; s.cycles.samples = samples
    s.render.filepath = path; s.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True)
def strip(paths, out, cols=None):
    from PIL import Image
    I = [Image.open(p).convert("RGB") for p in paths]; cols = cols or len(I); rows = -(-len(I) // cols); w, h = I[0].size
    S = Image.new("RGB", (w * cols, h * rows))
    for i, im in enumerate(I): S.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    S.save(out)
