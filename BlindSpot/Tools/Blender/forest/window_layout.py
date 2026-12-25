"""Writes SourceArt/Layouts/fragments/corridor_exterior.json (L_Hospital world, UE cm)."""
import json
import os
import numpy as np
from geo import bs

O = os.path.join(bs.LAY, "fragments", "corridor_exterior.json"); r = np.random.default_rng(12); E = []; C = (1300, 0, 0)


def add(i, a, loc, rot=(0, 0, 0), s=1., shadow=False, variant="", tags=()):
    E.append({"id": "Ext_" + i, "asset": a, "loc": [round(float(x), 1) for x in loc], "rot": [round(float(x), 1) for x in rot], "scale": [round(float(s), 3)] * 3, "movable": False, "physics": False, "variant": variant, "tags": list(tags), "cast_shadow": shadow})


for k in range(12):
    add(f"WindowGlass_{k+1:02d}", "SM_Ext_WindowGlass_" + "ABCAD"[(k * 2 + 1) % 5], (k * 360, 0, 0), tags=["Window.Glass"]); add(f"SillWet_{k+1:02d}", "SM_Ext_SillWet", (k * 360, 0, 0)); add(f"WindowLedge_{k+1:02d}", "SM_Ext_WindowLedge", (k * 360, 0, 0))
add("NightSky", "SM_Ext_NightSky", C); [add("Ridge" + n, "SM_Ext_Ridge" + n, C) for n in ("Far", "Mid", "Near", "Front")]; add("WindowBank", "SM_Ext_WindowBank", C)
gz = __import__("window_meshes").gz


def ground(x, y):
    return 100 * float(gz(np.array([(x - C[0]) / 100]), np.array([-y / 100]))[0])


# leafy trees close to the wall; bays 3-4 (REF1 foreground) and 7, 9 have foliage at the panes, the others keep the view open
for i, (x, y, yaw, s, a) in enumerate(((1090, -235, 20, 1.0, "A"), (560, -330, 130, .95, "B"), (2330, -270, 60, 1.05, "B"), (3120, -300, 200, 1., "A"))):
    add(f"WindowTree_{i+1:02d}", "SM_Ext_WindowTree_" + a, (x, y, ground(x, y) - 8), (0, yaw, 0), s)
for i, (x, y, z, p, yaw, ro, s, a) in enumerate(((1165, -92, 236, -2, 6, 0, .9, "A"), (1160, -78, 196, 0, 5, 10, .95, "A"), (1165, -72, 166, 4, 3, -8, .95, "B"), (1150, -80, 140, 4, 2, 12, 1.0, "C"), (1140, -74, 104, 12, 5, 0, 1.0, "D"), (1140, -112, 205, 10, -6, 5, .8, "D"),
                                                      (520, -92, 235, -6, 172, 0, 1., "B"), (2235, -90, 246, -10, 14, 0, 1., "B"), (2240, -96, 170, 0, -4, 0, 1., "D"), (3050, -100, 215, -5, 10, 0, 1.1, "A"))):
    add(f"Spray_{i+1:02d}", "SM_Ext_Spray_" + a, (x, y, z), (p, yaw, ro), s, tags=["Wind"])
# undergrowth on the bank
for i in range(22):
    x, y = r.uniform(-300, 4600), -r.uniform(330, 1500); add(f"Shrub_{i+1:02d}", "SM_Ext_Night_Laurel_A", (x, y, ground(x, y) - 5), (0, r.uniform(0, 360), 0), r.uniform(.9, 1.4))
for i, x in enumerate(range(-200, 4400, 360)):
    for j, y in enumerate((-45,)):
        add(f"Rain_{i+1:02d}{'ab'[j]}", "SM_Ext_RainVolume_" + "AB"[(i + j) % 2], (x, y, -20), variant="Previs", tags=["Previs.Rain"])
F = {"map": "L_Hospital", "units": "cm", "fragment": "corridor_exterior", "owner": "Tools/Blender/forest/window_layout.py", "meshes": E, "lights": [], "decals": [], "actors": [], "volumes": [],
     "replaces": ["SM_Env_NightBackdrop", "SM_Env_RidgeFar", "SM_Env_RidgeNear", "SM_Env_RainCard", "SM_Env_BranchWindow", "SM_Hos_WindowGlass_260"],
     "sky": {"mesh": "SM_Ext_NightSky", "moon_yaw": -33.2, "moon_elevation": 13.75, "note": "The visible moon is painted into the dome at the REF1 position. The directional light 'Moon' stays in the hospital layout and is steeper on purpose."},
     "notes": {"rain": "SM_Ext_RainVolume_* is variant Previs (Blender only). Unreal: one Niagara GPU emitter outside the window wall, box 4300 x 600 x 500 cm at y -20..-620, streak sprites 10-34 cm x 0.1-0.16 cm, velocity (90, 60, -900) cm/s, spawn rate scaled by the weather RainIntensity, no collision.",
               "fog": "Ridges carry their mist in T_Ext_RidgeMist_E. Set the height fog cutoff distance to about 60 m in L_Hospital, otherwise UE fog covers sky and ridges a second time.",
               "sill": "SM_Ext_SillWet lies 1 mm above SM_Hos_Sill_260 and the lower rail of SM_Hos_WindowSteel_260; move it if their heights change. SM_Ext_WindowLedge is the outer zinc ledge.",
               "wind": "Leaves use M_Foliage (WindSway, WindFlutter). Spray pivots are at the attachment point.",
               "glass": "MI_Hos_WindowGlass holds drops, rivulets, edge condensation, dirt and cracks in one layer; the Streaks slot (T_Ext_RainGlass_M) drives the running water. Panes must not cast shadows in Unreal; a moon source angle of 1.1-1.6 deg stands for the scattering of the wet glass.",
               "preview": "Set bs.TEX_LIMIT = 4096 before loading, otherwise the moon is blurred."}}
os.makedirs(os.path.dirname(O), exist_ok=True); json.dump(F, open(O, "w"), indent=1); print(len(E), "meshes")
