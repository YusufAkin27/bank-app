"""Tiny wrapper round Blender's cloth solver: grid garments, body colliders, headless frame stepping."""
import bpy
from chlib import *

def make(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

def simulate(V, F, colliders, frames=70, pin=None, grow=None, mass=.35, tension=18, bending=.08, air=1.5, gap=.004, quality=7, selfcol=False, friction=12, cb=None, internal=None):
    """V,F quads. pin: per vertex 0..1. grow: per vertex extra rest length (0.1 = 10 percent). colliders: [(V,F)]. Returns settled V."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.threads_mode = "FIXED"; sc.render.threads = 2
    for i, (cv, cf) in enumerate(colliders):
        c = make("col%d" % i, cv, cf); m = c.modifiers.new("Collision", "COLLISION")
        c.collision.thickness_outer = gap; c.collision.thickness_inner = .02; c.collision.cloth_friction = friction; c.collision.use_culling = True
    o = make("cloth", V, F)
    m = o.modifiers.new("Cloth", "CLOTH"); s = m.settings; c = m.collision_settings
    s.quality = quality; s.mass = mass; s.air_damping = air; s.tension_stiffness = tension; s.compression_stiffness = tension * .7
    s.shear_stiffness = tension * .35; s.bending_stiffness = bending; s.tension_damping = 8; s.compression_damping = 8; s.shear_damping = 5; s.bending_damping = .6
    c.collision_quality = 3; c.distance_min = gap; c.use_self_collision = selfcol; c.self_distance_min = .003; c.self_friction = 5
    if pin is not None:
        g = o.vertex_groups.new(name="pin")
        for i in np.nonzero(pin > 0)[0]: g.add([int(i)], float(pin[i]), "REPLACE")
        s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
    if grow is not None:
        g = o.vertex_groups.new(name="grow"); mx = float(grow.max())
        for i in range(len(V)): g.add([i], float(grow[i] / mx), "REPLACE")
        s.vertex_group_shrink = "grow"; s.shrink_min = 0.0; s.shrink_max = -mx
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames + 1
    for f in range(1, frames + 2):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    A = np.zeros(len(V) * 3); me.vertices.foreach_get("co", A); return A.reshape(-1, 3)
