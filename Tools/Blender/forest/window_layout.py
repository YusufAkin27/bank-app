"""Writes SourceArt/Layouts/fragments/corridor_exterior.json (L_Hospital world, UE cm)."""
import json
import os
import numpy as np
from geo import bs

O = os.path.join(bs.LAY, "fragments", "corridor_exterior.json"); r = np.random.default_rng(12); E = []; C = (1300, 0, 0); BROKEN = 5


def add(i, a, loc, rot=(0, 0, 0), s=1., shadow=False, variant="", tags=()):
    E.append({"id": "Ext_" + i, "asset": a, "loc": [round(float(x), 1) for x in loc], "rot": [round(float(x), 1) for x in rot], "scale": [round(float(s), 3)] * 3, "movable": False, "physics": False, "variant": variant, "tags": list(tags), "cast_shadow": shadow})


wm = __import__("window_meshes"); gz = wm.gz

for k in range(12):
    add(f"WindowGlass_{k+1:02d}", "SM_Ext_WindowGlass_" + ("E" if k == BROKEN else "ABCAD"[(k * 2 + 1) % 5]), (k * 360, 0, 0), tags=["Window.Glass"]); add(f"WindowPutty_{k+1:02d}", "SM_Ext_WindowPutty_" + "AB"[k % 2], (k * 360, 0, 0)); add(f"SillWet_{k+1:02d}", "SM_Ext_SillWet", (k * 360, 0, 0)); add(f"WindowLedge_{k+1:02d}", "SM_Ext_WindowLedge", (k * 360, 0, 0))
add("NightSky", "SM_Ext_NightSky", C, tags=["Sky.Night"]); [add("Ridge" + n, "SM_Ext_Ridge" + n, C, tags=["Sky.Mist"]) for n in ("Far", "Mid", "Near", "Front")]; add("WindowBank", "SM_Ext_WindowBank", C)


def ground(x, y):
    return 100 * float(gz(np.array([(x - C[0]) / 100]), np.array([-y / 100]))[0])


# leafy trees close to the wall; bays 3-4 (REF1 foreground) and 7, 9 have foliage at the panes, the others keep the view open
for i, (x, y, yaw, s, a) in enumerate(((1090, -235, 20, 1.0, "A"), (560, -330, 130, .95, "B"), (2330, -270, 60, 1.05, "B"), (3120, -300, 200, 1., "A"))):
    add(f"WindowTree_{i+1:02d}", "SM_Ext_WindowTree_" + a, (x, y, ground(x, y) - 8), (0, yaw, 0), s, tags=["Wind"])


def branch(i, a, loc, rot, s, shadow=True):
    """loc = where the branch starts; the pivot of the mesh lies 1.2 m below (see window_meshes.sprays)."""
    M = bs.ue_matrix((0, 0, 0), rot, (s, s, s)); d = M.to_3x3() @ __import__("mathutils").Vector((0, 0, 1.2)); add(i, "SM_Ext_Spray_" + a, (loc[0] - d.x * 100, loc[1] + d.y * 100, loc[2] - d.z * 100), rot, s, shadow, tags=["Wind"])


for i, (x, y, z, p, yaw, ro, s, a) in enumerate(((1165, -92, 236, -2, 6, 0, .9, "A"), (1160, -78, 196, 0, 5, 10, .95, "A"), (1165, -72, 166, 4, 3, -8, .95, "B"), (1150, -80, 140, 4, 2, 12, 1.0, "C"), (1140, -74, 104, 12, 5, 0, 1.0, "D"), (1140, -112, 205, 10, -6, 5, .8, "D"),
                                                      (520, -92, 235, -6, 172, 0, 1., "B"), (2235, -90, 246, -10, 14, 0, 1., "B"), (2240, -96, 170, 0, -4, 0, 1., "D"), (3050, -100, 215, -5, 10, 0, 1.1, "A"))):
    branch(f"Spray_{i+1:02d}", a, (x, y, z), (p, yaw, ro), s)
# boughs above the window heads, on the way of the moonlight (yaw -67, elevation 32): their moving leaf shadows fall through the panes on sill, floor and wall
for i, (k, u, z, d, p, yaw, s, a) in enumerate(((2, .30, 235, 150, -6, 12, 1.15, "A"), (3, .62, 255, 185, -4, 168, 1.1, "C"), (4, .25, 240, 210, -8, 8, 1.2, "A"), (5, .70, 215, 160, -2, 175, 1.1, "B"), (6, .35, 250, 230, -8, 20, 1.2, "C"), (8, .55, 230, 170, -5, 160, 1.15, "A"), (9, .30, 245, 200, -6, 5, 1.2, "C"))):
    branch(f"ShadowBough_{i+1:02d}", a, (k * 360 + 50 + 260 * u + .424 * d - 60 * np.cos(np.radians(yaw)), -d, z + .679 * d), (p, yaw, 0), s)
# undergrowth on the bank
for i in range(22):
    x, y = r.uniform(-300, 4600), -r.uniform(330, 1500); add(f"Shrub_{i+1:02d}", "SM_Ext_Night_Laurel_A", (x, y, ground(x, y) - 5), (0, r.uniform(0, 360), 0), r.uniform(.9, 1.4))
# firs, real geometry: young ones 7 - 28 m, tall ones 10 - 60 m. Nothing rises above the ridge line in the REF1 view (camera 931, 168, 125).
P, n = [], 0
while n < 52:
    young = n < 24; x = r.uniform(-1500, 6200); y = -(r.uniform(700, 2800) if young else r.uniform(1000, 6200)); g = ground(x, y); s = r.uniform(.8, 1.15); k = r.integers(3); H = ((880, 780, 590) if young else (1890, 1405, 1450))[k] * s; sink = 15 if young else r.uniform(80, 420); q = np.array([x, y]); D = np.hypot(x - 931, y - 168); yaw = np.degrees(np.arctan2(y - 168, x - 931)); el = np.degrees(np.arctan2(g - sink + H - 125, D))
    if any(np.hypot(*(q - o)) < (330 if young else 520) for o in P) or (-66 < yaw < -12 and el > -1.5) or (not young and y > -2400 and el > 26):
        continue
    P.append(q); n += 1; add(f"Fir_{n:02d}", ("SM_Ext_FirYoung_" if young else "SM_Ext_Fir_") + "ABC"[k], (x, y, g - sink), (r.normal(0, 1.5), r.uniform(0, 360), r.normal(0, 1.5)), s, tags=["Wind"])
# groups of firs with their own mist, 45 - 230 m, on the slopes of the two nearer ridges
for i in range(44):
    nm = "Front" if i < 26 else "Near"; a = np.radians(r.uniform(4, 176)); q = wm.ridge_surf(nm, np.array([a]), np.array([r.uniform(.02, 1.02) if nm == "Front" else r.uniform(.0, .55)]))[0]; add(f"FirGroup_{i+1:02d}", "SM_Ext_FirGroup_" + ("AB"[i % 2] if nm == "Front" else "C"), (C[0] + q[0] * 100, -q[1] * 100, q[2] * 100), (0, 90 - np.degrees(a) + r.uniform(-20, 20) + 180 * (i % 2), 0), r.uniform(.85, 1.1), tags=["Sky.Mist"])
for i, x in enumerate(range(-200, 4400, 360)):
    add(f"Rain_{i+1:02d}a", "SM_Ext_RainVolume_" + "AB"[i % 2], (x, -45, -20), variant="Previs", tags=["Previs.Rain"])
FL = {"yaw": -25.0, "bolt": "SM_Ext_Lightning_A"}; b = 70000
add("Lightning_01", "SM_Ext_Lightning_A", (C[0] + b * np.cos(np.radians(-25)), b * np.sin(np.radians(-25)), 3000), (0, 25, 0), variant="Lightning", tags=["Lightning.Bolt"]); add("Lightning_02", "SM_Ext_Lightning_B", (C[0] + b * np.cos(np.radians(-128)), b * np.sin(np.radians(-128)), 3000), (0, -40, 0), variant="Lightning", tags=["Lightning.Bolt"])
F = {"map": "L_Hospital", "units": "cm", "fragment": "corridor_exterior", "owner": "Tools/Blender/forest/window_layout.py", "meshes": E, "lights": [], "decals": [], "actors": [], "volumes": [],
     "replaces": ["SM_Env_NightBackdrop", "SM_Env_RidgeFar", "SM_Env_RidgeNear", "SM_Env_RainCard", "SM_Env_BranchWindow", "SM_Hos_WindowGlass_260"],
     "sky": {"mesh": "SM_Ext_NightSky", "moon_yaw": -33.2, "moon_elevation": 13.75, "note": "The visible moon is painted into the dome at the REF1 position. The directional light 'Moon' stays in the hospital layout and is steeper on purpose."},
     "lightning": {"variant": "Lightning", "light": {"type": "directional", "rot": [-24, 140, 0], "lux": 5200, "color": [0.74, 0.83, 1.0], "source_angle": 3.0, "cast_shadows": True}, "materials": {"MI_Ext_NightSky": "MI_Ext_NightSkyFlash", "MI_Ext_RidgeMist": "MI_Ext_RidgeMistFlash"},
                   "strokes_s": [[0.00, 1.0], [0.05, 0.25], [0.09, 0.85], [0.16, 0.10], [0.24, 0.55], [0.42, 0.0]],
                   "note": "ABSWeatherController already flashes a directional light and sets MPC scalar LightningFlash. Still needed in Unreal: show the actors tagged Lightning.Bolt and swap the two materials while a stroke is lit (OnLightning), and take the light yaw from the visible bolt instead of a random one."},
     "notes": {"rain": "SM_Ext_RainVolume_* is variant Previs (Blender only). Unreal: one Niagara GPU emitter outside the window wall, box 4300 x 600 x 500 cm at y -20..-620, streak sprites 10-34 cm x 0.1-0.16 cm, velocity (90, 60, -900) cm/s, spawn rate scaled by the weather RainIntensity, no collision.",
               "fog": "Ridges carry their mist in T_Ext_RidgeMist_E. Set the height fog cutoff distance to about 60 m in L_Hospital, otherwise UE fog covers sky and ridges a second time.",
               "sill": "SM_Ext_SillWet lies 1 mm above SM_Hos_Sill_260 and the lower rail of SM_Hos_WindowSteel_260; move it if their heights change. SM_Ext_WindowLedge is the outer zinc ledge.",
               "wind": "Leaves, twigs and firs use M_Foliage (WindSway, WindFlutter). Branch pivots lie 1.2 m below the attachment point because the sway grows with the height above the pivot. The sprays and shadow boughs cast shadows (cast_shadow true), so the window shadows move with the wind.",
               "firs": "SM_Ext_Fir_*, FirYoung_* and FirGroup_* are real geometry reduced from Poly Haven fir_tree_01 and fir_sapling_medium (CC0). Nanite on, no shadow needed.",
               "glass": "MI_Hos_WindowGlass holds drops, rivulets, edge condensation, dirt and cracks on the outer face; MI_Hos_GlassMarks (finger prints, scratches, lime, cobweb) lies 4 mm nearer on the room face; bay 6 has a broken pane with visible glass edge; the Streaks slot (T_Ext_RainGlass_M) drives the running water. Panes must not cast shadows in Unreal; a moon source angle of 1.1-1.6 deg stands for the scattering of the wet glass.",
               "preview": "Set bs.TEX_LIMIT = 4096 before loading, otherwise the moon is blurred."}}
os.makedirs(os.path.dirname(O), exist_ok=True); json.dump(F, open(O, "w"), indent=1); print(len(E), "meshes")
