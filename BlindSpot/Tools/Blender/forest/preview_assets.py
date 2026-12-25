"""Neutral studio render of assets: python3 preview_assets.py out.png dist height fov samples ASSET[@x,y,yaw] ... (daylight, for inspection only)."""
import sys
import math
from render_util import *
from mathutils import Matrix
out, dist, h, fov, sm = sys.argv[1], *map(float, sys.argv[2:6])
bs.reset(); meshes, mats = bs.load_manifests(); x = 0
for a in sys.argv[6:]:
    n, _, p = a.partition("@"); px, py, yaw = map(float, p.split(",")) if p else (0, 0, 0)
    bs.place(n, Matrix.Translation((px, py, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z"), meshes)
me = bpy.data.meshes.new("fl"); me.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("fl", me); bpy.context.scene.collection.objects.link(o)
me.materials.append(bpy.data.materials.new("_floor")); m = me.materials[0]; m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.12, .12, .12, 1)
bs.build_materials(mats); foliage_nodes(); bs.world((.55, .65, .8), .7)
s = bpy.data.lights.new("s", "SUN"); s.energy = 3; s.angle = .05; so = bpy.data.objects.new("s", s); so.rotation_euler = (.8, .2, .5); bpy.context.scene.collection.objects.link(so)
from mathutils import Vector
cd = bpy.data.cameras.new("c"); cd.angle = math.radians(fov); c = bpy.data.objects.new("c", cd); bpy.context.scene.collection.objects.link(c); c.location = (dist * .25, -dist, h * 1.35); tgt = Vector((0, 0, h * .85 if h > 3 else h * .5))
c.rotation_euler = (tgt - c.location).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.camera = c
render(out, (960, 540), int(sm), 0, look="AgX - Base Contrast", grade=False, bounces=3)
