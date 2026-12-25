"""SourceArt/Layouts/fragments/corridor_dimensions.json: opening sizes and pivots for the hero-prop and exterior agents (UE cm)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs

man = json.load(open(os.path.join(bs.MAN, "meshes_hospital.json"), encoding="utf-8"))
lay = json.load(open(os.path.join(bs.LAY, "L_Hospital.json"), encoding="utf-8"))
P = {
 "SM_Hos_WindowSteel_260": "pivot = lower left corner of the 360 cm bay on the wall face; frame fills x 50..310, z 95..286, glazing plane y = -20",
 "SM_Hos_WindowGlass_260": "same pivot; panes at y about -20.4. Rain/condensation material MI_Hos_GlassWet belongs to the exterior agent",
 "SM_Hos_Sill_260": "same pivot; top z = 95, x 45..315, y -17 (window side) .. +7 (projects into the corridor)",
 "SM_Hos_Radiator": "pivot floor centre, back towards -Y (stands 4 cm off the wall when placed at y = 14), pipes leave towards -X at z 24 and 13.5, wall plane at y = -14 local",
 "SM_Hos_DoorFrame": "pivot = hinge at floor. Clear opening x 0..105, z 0..211; frame may use x -7..112, z 0..218, y +2.7 (corridor) .. -22.7 (room). Wall is y -20..0",
 "SM_Hos_DoorLeaf_207": "pivot = hinge at floor, leaf x 0..105, z 0.8..210, thickness y 0..-4.4, opens towards +Y. The face seen in REF1 is the y = -4.4 face: plate 207, kick plate and lever on BOTH faces. Vision slit on the hinge side x 16.5..32.5, z 142..200",
 "SM_Hos_DoorLeaf": "as DoorLeaf_207 without the plate", "SM_Hos_DoorLeafBlind": "as DoorLeaf_207 without plate and slit",
 "SM_Hos_DoorHandle": "pivot = spindle; code places it at x = LeafWidth-8 = 97, y = 0, z = 100 of the leaf and pitches it. Lever points to -X (hinge). Must cover both faces: y = 0 side and y = -4.4 side. Back plates belong to the leaf",
 "SM_Prop_Wheelchair": "pivot floor centre, front +Y, all four wheels at z = 0",
 "SM_Prop_TrolleyA": "pivot floor centre, front +Y", "SM_Prop_TrolleyB": "pivot floor centre, front +Y, cloth over the top",
 "SM_Prop_NoticeBoard": "pivot = board centre on the wall face, front +Y",
 "SM_Hos_Rail_280": "pivot on the wall face at the floor, runs x 0..280, board z 85..100, front +Y (also _200, _100, _040)",
 "SM_Hos_Fluoro": "pivot at the ceiling, tubes along X, hangs 11 cm. Slots: MI_Hos_TubeOn (emissive), MI_Hos_TubeEnd. Code puts a rect light 1 cm under the lowest point and scales the material by EmissiveScale",
 "SM_Hos_EmergencyLamp": "pivot on the wall plane, front +Y. Emissive slot MI_Hos_RedLens",
 "SM_Hos_ConduitSwitch": "pivot on the wall face at the floor, conduit x = 0 from z 310 to 144, switch box centre z = 138",
}
out = {
 "units": "cm, UE axes (X forward, Y right, Z up); local front/room side = +Y; slot names = MI_*; UV0 in metres for tiling materials (Tiling = repeats per metre)",
 "corridor": {"x": [0, 4320], "width_y": [0, 360], "ceiling_z": 310, "window_wall": "y = 0, faces +Y, outside is y < 0", "door_wall": "y = 360, faces -Y (modules have yaw 180)", "dado_z": 125,
              "wall_finish": "below 125 petrol green, above dirty cream; skirting 12 cm dark stone"},
 "window_bay": {"mesh": "SM_Hos_WallWin_360_A/B/C", "bay_pitch": 360, "first_bay_x": 0, "count": 12, "opening_x": [50, 310], "opening_z": [95, 286], "wall_thickness": 32, "outer_face_y": -32, "glazing_plane_y": -20,
                "pier": "x -36..36 around every multiple of 360, projects 14 cm into the corridor", "mullion_centres_x": [112, 180, 248], "rail_centres_z": [152, 220], "boarded_bays": [7, 8, 9, 10, 11]},
 "door_wall": {"module": "SM_Hos_WallDoor_200_*", "rough_opening": [120, 219], "wall_thickness": 20, "clear_opening": [105, 211]},
 "moon": "set in the layout (directional light 'Moon'); the exterior must not contain a shadow-casting light and its backdrop must not cast shadows",
 "camera": lay["cameras"],
 "exterior_fragment_format": {"file": "SourceArt/Layouts/fragments/corridor_exterior.json", "format": "same keys as a layout file (meshes, lights, decals, actors, volumes) in L_Hospital world coordinates; ids prefixed Ext_",
                              "replaces": ["SM_Env_NightBackdrop", "SM_Env_RidgeFar", "SM_Env_RidgeNear", "SM_Env_RainCard", "SM_Env_BranchWindow"], "note": "mesh entries may carry \"cast_shadow\": false; near branches may cast"},
 "pivots": {k: dict(note=v, **{a: man[k][a] for a in ("bounds_cm", "min_cm", "max_cm")}) for k, v in P.items() if k in man},
 "placements": [{"id": e["id"], "what": e.get("asset") or e["props"].get("LeafMesh") or e["props"].get("Mesh"), "loc": e["loc"], "rot": e["rot"], "props": e.get("props", {})}
                for e in lay["meshes"] + lay["actors"] if (e.get("asset") or e.get("props", {}).get("LeafMesh") or e.get("props", {}).get("Mesh")) in P and "Window" not in str(e.get("asset")) and "Sill" not in str(e.get("asset"))],
}
p = os.path.join(bs.LAY, "fragments", "corridor_dimensions.json")
os.makedirs(os.path.dirname(p), exist_ok=True)
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(p, len(out["pivots"]), len(out["placements"]))
