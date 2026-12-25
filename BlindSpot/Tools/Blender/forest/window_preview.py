"""Blender test render of the window view in the current L_Hospital layout. window_preview.py build | out.png [ref|face|close|far] [samples] [exposure]"""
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
    bs.load_layout(p, variants=("Ward_Before", "Previs")); foliage_nodes(("MI_Ext_LeafWet", "MI_Ext_PlantsNight")); bs.world((.006, .008, .012), 1.); json.dump(L["cameras"], open(os.path.join(SP, "_cams.json"), "w")); bpy.ops.wm.save_as_mainfile(filepath=B, compress=False)


if sys.argv[1] == "build":
    build(); sys.exit()
out, view = sys.argv[1], (sys.argv[2:] + ["ref"])[0]; sm = int((sys.argv[3:] + ["40"])[0]); ex = float((sys.argv[4:] + ["0.3"])[0])
bpy.ops.wm.open_mainfile(filepath=B)
if True:                                       # refresh material values without rebuilding: any 5th argument
    _, mats = bs.load_manifests()
    for n in ("MI_Hos_WindowGlass", "MI_Ext_NightSky", "MI_Ext_RidgeMist", "MI_Ext_RainStreak"):
        bs.TEX_LIMIT = 4096; bs.make_material(n, mats[n], bpy.data.materials[n])
exterior_nodes(); K = next(c for c in json.load(open(os.path.join(SP, "_cams.json"))) if c["id"] == "Cam_REF1")
kk = {c["id"]: c for c in json.load(open(os.path.join(SP, "_cams.json")))}; Q = kk["Cam_Mid"]
C = {"mid": (Q["loc"], Q["rot"], Q["fov"], (0, 1, .25, 1)), "ref": (K["loc"], K["rot"], K["fov"], (0, .30, .45, 1)), "face": ((1260, 210, 160), (2, -90, 0), 74, (0, 1, 0, 1)), "close": ((1200, 45, 170), (4, -62, 0), 60, (0, 1, 0, 1)), "back": ((2420, 250, 160), (2, -152, 0), 78, (0, 1, 0, 1)), "far": ((2000, 180, 160), (3, -120, 0), 80, (0, 1, 0, 1))}[view]
bs.camera_ue(C[0], C[1], fov=C[2]); s = bpy.context.scene; s.render.use_border = True; s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = C[3]
render(out, (1672, 941) if view == "ref" else (1100, 619), sm, ex, bounces=3, time_limit=150, grade=False, denoise="raw" not in sys.argv, tbounce=28)

