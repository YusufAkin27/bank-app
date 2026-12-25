"""python3 preview_vehicle.py out.png front|rear|driver|cabin|amb"""
import sys
import math
from render_util import *
from vehicle_rig import parts
from mathutils import Matrix, Vector
out, view = sys.argv[1:3]; bs.reset(); meshes, mats = bs.load_manifests()
if view == "amb":
    bs.place("SM_Veh_Ambulance", Matrix(), meshes)
else:
    for tag, a, M in parts(doors={"DoorFL": 62} if view in ("front", "cabin") else {}, trunk=68 if view == "rear" else 0):
        bs.place(a, M, meshes, tag)
bs.build_materials(mats); bs.world((.5, .6, .75), 1.0)
s = bpy.data.lights.new("s", "SUN"); s.energy = 3.; s.angle = .05; so = bpy.data.objects.new("s", s); so.rotation_euler = (.7, .3, .9); bpy.context.scene.collection.objects.link(so)
me = bpy.data.meshes.new("fl"); me.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("fl", me); bpy.context.scene.collection.objects.link(o); me.materials.append(bpy.data.materials.new("_f"))
L, T, F = {"front": ((4.4, 3.8, 1.7), (.2, 0, .6), 45), "rear": ((-4.6, 3.0, 2.0), (-.4, 0, .6), 45), "driver": ((-.13, .36, 1.135), (1, .36, 1.10), 78), "cabin": ((-.2, 1.9, 1.5), (.3, 0, .8), 60), "amb": ((5.0, 5.2, 1.8), (.2, 0, 1.05), 48)}[view]
cd = bpy.data.cameras.new("c"); cd.angle = math.radians(F); cd.clip_start = .02; c = bpy.data.objects.new("c", cd); bpy.context.scene.collection.objects.link(c); c.location = L; c.rotation_euler = (Vector(T) - c.location).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.camera = c
render(out, (960, 540), 32, 1.2 if view in ("driver", "cabin") else 0, look="AgX - Base Contrast", grade=False)
