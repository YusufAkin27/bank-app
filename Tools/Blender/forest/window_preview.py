"""Blender test render of the window view in the current L_Hospital layout. window_preview.py build | out.png [view] [samples] [exposure] [flash] [final] [raw]; views: see C"""
import json
import sys
from render_util import *

bs.PHOTO = .02                                            # same physical light scale as hospital/preview.py
B = os.path.join(SP, "_window.blend")


def build():
    """Window wall, floor and ceiling of the current corridor layout plus the exterior fragment, cached as .blend for quick renders."""
    bs.reset(); bs.TEX_LIMIT = 4096; L = json.load(open(os.path.join(bs.LAY, "L_Hospital.json"))); F = json.load(open(os.path.join(bs.LAY, "fragments/corridor_exterior.json")))
    keep = ("Wall", "WallWin", "WindowSteel", "Sill", "Floor", "Ceiling", "Radiator", "Boards", "Pier")
    L["meshes"] = [e for e in L["meshes"] if any(k in e["asset"] for k in keep) and e["asset"] not in F["replaces"] and not e["id"].startswith("Ext_")] + F["meshes"]; L["actors"] = []; p = os.path.join(SP, "_window_test.json"); json.dump(L, open(p, "w"))
    bs.load_layout(p, variants=("Ward_Before", "Previs", "Lightning")); foliage_nodes(("MI_Ext_LeafWet", "MI_Ext_SprayLeaf", "MI_Ext_PlantsNight")); bs.world((.006, .008, .012), 1.); json.dump(L["cameras"], open(os.path.join(SP, "_cams.json"), "w")); bpy.ops.wm.save_as_mainfile(filepath=B, compress=False)


if sys.argv[1] == "build":
    build(); sys.exit()
out, view = sys.argv[1], (sys.argv[2:] + ["ref"])[0]; sm = int((sys.argv[3:] + ["40"])[0]); ex = float((sys.argv[4:] + ["0.3"])[0])
bpy.ops.wm.open_mainfile(filepath=B)
fast = "final" not in sys.argv; flash = "flash" in sys.argv; _, mats = bs.load_manifests(); F = json.load(open(os.path.join(bs.LAY, "fragments/corridor_exterior.json")))["lightning"]
for n in ("MI_Hos_WindowGlass", "MI_Hos_GlassMarks", "MI_Ext_NightSky", "MI_Ext_RidgeMist", "MI_Ext_RainStreak"):     # refresh values without rebuilding
    bs.TEX_LIMIT = 4096; bs.make_material(n, mats[F["materials"].get(n, n) if flash else n], bpy.data.materials[n])
for o in bpy.data.objects:
    if "Lightning" in o.name:
        o.hide_render = not flash or "_02" in o.name
if flash:
    l = bpy.data.lights.new("Flash", "SUN"); l.energy = F["light"]["lux"] * bs.PHOTO; l.color = F["light"]["color"]; l.angle = np.radians(F["light"]["source_angle"]); o = bpy.data.objects.new("Flash", l); p, y = np.radians(F["light"]["rot"][:2]); d = __import__("mathutils").Vector((np.cos(p) * np.cos(y), -np.cos(p) * np.sin(y), np.sin(p))); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o)
exterior_nodes(); K = json.load(open(os.path.join(SP, "_cams.json"))); K = {c["id"]: (c["loc"], c["rot"], c["fov"], (0, 1, 0, 1)) for c in K}
C = {"ref": K["Cam_REF1"][:3] + ((0, .30, .45, 1),), "mid": K["Cam_Mid"], "back": ((2420, 250, 160), (2, -152, 0), 78, (0, 1, 0, 1)), "far": ((2000, 180, 160), (3, -120, 0), 80, (0, 1, 0, 1)), "face": ((1260, 210, 160), (2, -90, 0), 74, (0, 1, 0, 1)),
     "close": ((1200, 45, 170), (4, -62, 0), 60, (0, 1, 0, 1)), "nose": ((1492, 2, 158), (3, -78, 0), 62, (0, 1, 0, 1)), "win": K["Cam_Window"], "drops": ((1225, 28, 128), (-3, -66, 0), 46, (0, 1, 0, 1)), "forest": ((1985, -30, 175), (-7, -82, 0), 78, (0, 1, 0, 1)), "broken": ((2020, 95, 160), (-6, -58, 0), 58, (0, 1, 0, 1))}[view]
bs.camera_ue(C[0], C[1], fov=C[2]); s = bpy.context.scene; s.render.use_border = s.render.use_crop_to_border = view == "ref"; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = C[3]
render(out, (1920, 1080) if not fast else (1672, 941) if view == "ref" else (1100, 619), sm, ex, bounces=3 if fast else 5, time_limit=150 if fast else 0, grade=False, denoise="raw" not in sys.argv, tbounce=28 if fast else 48)
