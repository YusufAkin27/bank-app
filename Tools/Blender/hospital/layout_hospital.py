"""Generates SourceArt/Layouts/L_Hospital.json and L_Test_Corridor.json (UE cm). Both hold the same REF1 corridor.
Positions come from the reference through solve_camera.py: loc (931, 168, 125), pitch -4.18, yaw -1.19, fov 75.7."""
import json, os
from laykit import Layout, bs
import corridor as C

BAYS, X1 = 12, 12 * 360
CAM = (931, 168, 125)
FRAG = os.path.join(bs.LAY, "fragments", "corridor_exterior.json")


def corridor(L):
    C.shell(L, BAYS, ("wd" + "wwww" + "dww" + "dww" + "dww" + "dww" + "ww")[:22], rx=-40, boarded=(7, 8, 9, 10, 11), sky=340)
    # far end: a doorway with its leaf ajar and an unlit lobby behind it, so the dark has real depth
    L.mesh("SM_Hos_Wall_100_B", X1, -20, 0, 90)
    L.mesh("SM_Hos_WallDoor_200_C", X1, 80, 0, 90)
    L.mesh("SM_Hos_Wall_100_D", X1, 280, 0, 90)
    L.door("Door_End", X1, 127, 90, leaf="SM_Hos_DoorLeafBlind", bStartOpen=True, MaxAngle=38, bLocked=False)
    L.mesh("SM_Hos_Floor_400", X1, -20)
    L.mesh("SM_Hos_Ceiling_400", X1, -20, C.H)
    L.mesh("SM_Hos_Wall_400_A", X1, 0)
    L.mesh("SM_Hos_Wall_400_C", X1 + 400, C.W, 0, 180)
    L.mesh("SM_Hos_Wall_400_B", X1 + 400, -20, 0, 90)
    L.light("point", X1 + 330, 90, 210, id="Light_EndLobby", intensity=60, temperature=9000, color=[.62, .80, 1], radius=600, source_radius=25, specular=0)
    L.mesh("SM_Hos_Wall_400_D", 0, 380, 0, -90)
    L.actor("BSEmergencyLight", X1 - 4, 180, 262, id="Light_CorridorEnd", rot=[0, 90, 0], Mesh="SM_Hos_EmergencyLamp", Circuit="Emergency", Lumens=420)

    # ---- door 207 and what stands around it
    L.door("Door_207", 1313, 360, 180, leaf="SM_Hos_DoorLeaf_207", bStartOpen=True, MaxAngle=62)
    L.actor("BSPropAnimator", 1279, 110, 0, 47, id="HT_Wheelchair", tags=["HT_Wheelchair"], Mesh="SM_Prop_Wheelchair", Motion="Roll", PropId="HT_Wheelchair")
    L.mesh("SM_Hos_Radiator", 1184, 14)
    L.actor("BSFluorescentLight", 1568, 202, 310, 90, id="Light_Ward_01", Mesh="SM_Hos_Fluoro", Circuit="Ward", FlickerMode="Faulty", Lumens=1000, Temperature=5600, bSwinging=False)
    # what the bare tubes throw sideways and onto the ceiling (the actor's rect light only shines down)
    L.light("point", 1568, 202, 286, id="Light_Ward_01_Spill", intensity=460, temperature=5600, color=[.90, 1, .56], radius=330, source_radius=6, circuit="Ward", tags=["Circuit.Ward"], shadows=False)
    L.mesh("SM_Hos_HangCable", 1572, 212, 310, 60)
    L.mesh("SM_Hos_Conduit_400", 1585, -20, 310, 90)
    L.mesh("SM_Hos_ConduitSwitch", 1198, 360, 0, 180)
    L.mesh("SM_Prop_NoticeBoard", 1652, 360, 172, 180)
    L.mesh("SM_Prop_TrolleyB", 2150, 312, 0, 86)
    L.mesh("SM_Prop_TrolleyA", 2262, 300, 0, 97)
    L.mesh("SM_Sign_Door_207", 1274, 360, 238, 180)
    for x, n in ((2000, "205"), (2600, "204"), (3200, "203"), (3800, "202")):
        L.door(f"Door_{n}", x - 87, 360, 180, bLocked=True)
        L.mesh(f"SM_Sign_Door_{n}", x - 140, 360, 243, 180)
    for x in (1800, 1200, 2400):
        L.mesh("SM_Hos_Rail_280", x, 360, 0, 180)
    for i in (4, 5, 7, 8, 10):
        L.mesh("SM_Hos_Radiator", i * 360 + 190, 14)

    # key light of REF1: mains emergency lamp on the pier just left of the frame. Low, close and small, so the wheelchair throws a long crisp
    # shadow to the right over the wet floor. (The moon cannot do this: the sill blocks the floor next to the window.)
    L.mesh("SM_Hos_WallLamp", 1080, 14, 152, id="Lamp_Pier")
    L.light("spot", 1088, 33, 153, (-23, 33, 0), id="Light_PierLamp", intensity=1600, unit="cd", temperature=5600, color=[1, .98, .90], inner=9, outer=40, radius=900, source_radius=1.2,
            circuit="Emergency", tags=["Circuit.Emergency"])
    # floor history, bottom to top. Wear map 4.0 x 3.6 m: yaw -90 = as painted, 90 = turned round
    for k in range(-(-X1 // 400)):
        L.decal(f"MI_Decal_FloorWear{'AB'[(k * 5 // 3) % 2]}", 200 + k * 400, 180, .05, (-90, -90 if k % 4 in (0, 3) else 90, 0), 400, 360, 10, id=f"FloorWear_{k + 1:02d}", sort=0)
    for k, (x, y, yaw) in enumerate(((1448, 152, -78), (1762, 205, -86), (2075, 218, -92))):
        L.decal("MI_Decal_WheelTracks", x, y, .12, (-90, yaw, 0), 320, 80, 10, id=f"WheelTracks_{k + 1}", sort=1)
    for k, (x, y, yaw) in enumerate(((1010, 250, -96), (1390, 262, 82), (1905, 158, -84), (2130, 190, -97), (3010, 214, 95), (3270, 190, 86))):
        L.decal("MI_Decal_Footprints", x, y, .16, (-90, yaw, 0), 240, 60, 10, id=f"Footprints_{k + 1}", sort=2)
    # standing water where it can come from: leaks, sills, the wet doorway of 207. The chair's shadow falls on damp, not on standing water
    for k, (m, x, y, yaw, w, h) in enumerate((("A", 1085, 262, 20, 170, 130), ("B", 1060, 62, 90, 110, 240), ("B", 1440, 50, 88, 80, 260), ("A", 1236, 384, 100, 150, 110),
                                              ("B", 1560, 226, 10, 150, 200), ("A", 1835, 120, 60, 160, 130), ("B", 2210, 90, 95, 120, 280), ("A", 2620, 235, 140, 180, 150), ("B", 3260, 150, 5, 160, 280), ("A", 620, 215, 75, 200, 160))):
        L.decal(f"MI_Decal_Puddle{m}", x, y, .3, (-90, yaw, 0), w, h, 8, id=f"Puddle_{k + 1:02d}", sort=3)

    # ---- wall history. Damage has a cause: leaks under the pipe joints, scuffs at bed height, grease at the switch, holes where something hung
    def wall(m, x, z, w, h, window=False, y=None, **k):
        return L.decal("MI_Decal_" + m, x, (.6 if window else 359.4) if y is None else y, z, (0, -90 if window else 90, 0), w, h, 6, sort=4, **k)
    for x, w in ((1790, 160), (2560, 190), (3420, 170)):
        wall("LeakA", x, 230, w, 160)
    wall("LeakA", 1080, 245, 70, 130, True, 14.6)
    wall("LeakA", 2160, 240, 70, 140, True, 14.6)
    for x in (1995, 2760, 3600):
        wall("Scuffs", x, 62, 200, 50)
    wall("PosterRemains", 1900, 158, 78, 98)
    wall("PosterRemains", 2985, 150, 70, 88)
    for x, z in ((1536, 172), (2440, 160), (3130, 176)):
        wall("ScrewHoles", x, z, 40, 40)
    wall("HandGrime", 1198, 134, 46, 46)
    wall("HandGrime", 2042, 106, 44, 44)

    # ---- trim and installation
    for k in range(-(-X1 // 400)):
        sx = min(1, (X1 - k * 400) / 400)
        L.mesh("SM_Hos_Cove_400", k * 400 + 400 * sx, C.W, C.H, 180, scale=[sx, 1, 1])
        if sx == 1:
            L.mesh("SM_Hos_CableRun_400", (k + 1) * 400, C.W, 284, 180)
    for i in range(BAYS):
        L.mesh("SM_Hos_Cove_288", i * 360 + 36, 0, C.H)
    for x in (1735, 2905):
        L.mesh("SM_Hos_JunctionBox", x, C.W, 283, 180)
    for x in (1785, 2470, 3290):
        L.mesh("SM_Hos_Socket", x, C.W, 34, 180)
    L.mesh("SM_Hos_Socket", 2158, 14, 34)
    for k, (x, y, yaw) in enumerate(((1200, 0, 0), (1570, 0, 0), (2320, 0, 0), (3080, 0, 0), (1900, C.W, 180), (2870, C.W, 180), (3560, C.W, 180))):
        L.mesh(f"SM_Hos_DebrisStrip_{'ABC'[k % 3]}", x, y, 0, yaw)
    L.actor("BSWeatherController", 2000, -900, 600, id="Weather", RainIntensity=.7, WindStrength=.5, MinLightning=25, MaxLightning=70, LightningLux=2600)
    # the lamp behind the camera hangs by one chain, its reflector reaches door 207
    L.actor("BSFluorescentLight", 600, 118, 310, 90, id="Light_Ward_02", Mesh="SM_Hos_Fluoro", Circuit="Ward", FlickerMode="Irregular", Lumens=220, Temperature=6000, bSwinging=False)
    L.light("spot", 640, 60, 268, (-16.5, 11.5, 0), id="Light_Ward_02_Pool", intensity=4200, unit="cd", temperature=6000, color=[1, .98, .92], inner=3, outer=17, radius=1500,
            source_radius=7, circuit="Ward", tags=["Circuit.Ward"])

    # ---- room 207 as far as it is seen through the door
    for i in range(2):
        s = [1 if i == 0 else .25, 1.05, 1]
        L.mesh("SM_Hos_Floor_400", 1160 + i * 400, 380, .2, scale=s)
        L.mesh("SM_Hos_Ceiling_400", 1160 + i * 400, 380, 310, scale=s)
    L.mesh("SM_Hos_Wall_400_A", 1660, 380, 0, 90)
    L.mesh("SM_Hos_Wall_400_C", 1160, 780, 0, -90)
    L.mesh("SM_Hos_Wall_400_B", 1660, 780, 0, 180)
    L.mesh("SM_Hos_Wall_100_A", 1260, 780, 0, 180)
    L.mesh("SM_Prop_HospitalBed", 1530, 522, 0, 180)
    L.mesh("SM_Prop_Nightstand", 1621, 606, 0, 90)
    L.mesh("SM_Prop_BedsideLamp", 1621, 600, 84, 100)
    L.mesh("SM_Prop_Curtain_080", 1654, 522, 62, 90)
    L.light("point", 1614, 599, 103, id="Light_207_Lamp", intensity=700, temperature=3000, radius=700, source_radius=2.5, circuit="Ward")
    L.actor("BSFluorescentLight", 1470, 640, 310, 90, id="Light_207_Ceiling", Mesh="SM_Hos_Fluoro", Circuit="Ward", FlickerMode="Steady", Lumens=900, Temperature=3700, bSwinging=False)

    # ---- outside: moon here, everything visible from the exterior agent's fragment
    L.light("directional", 1000, -600, 900, (-32, 113, 0), id="Moon", intensity=720, unit="lux", temperature=7600, color=[.72, .87, 1], source_angle=1.4, volumetric=.2, radius=0)
    for k, v in json.load(open(FRAG, encoding="utf-8")).items():
        if k in ("meshes", "lights", "decals", "actors", "volumes"):
            L.d[k] += v
    L.mesh("SM_Env_DustMotes", 1080, 0, 0, id="Previs_Dust", variant="Previs", cast_shadow=False)
    # the red lamp's light thrown back by the end wall and the wet floor: the figure stands dark in front of it, down to the feet
    L.light("point", X1 - 95, 175, 80, id="Light_CorridorEnd_Bounce", intensity=130, temperature=6500, color=[1, .05, .03], radius=900, source_radius=20, circuit="Emergency", tags=["Circuit.Emergency"])
    L.mesh("SM_Witness_Silhouette", 3150, 160, 0, -8, id="Previs_Witness", variant="Previs")

    # ---- cameras: the reference view and the review views (the corridor must hold from everywhere)
    L.camera("Cam_REF1", CAM, (-4.18, -1.19, 0), 75.7)
    L.camera("Cam_Back", (2620, 205, 160), (-5, 180, 0), 78)
    L.camera("Cam_Center", (1990, 205, 160), (-3, -3, 0), 76)
    L.camera("Cam_Mid", (1500, 318, 160), (-3, -118, 0), 82)
    L.camera("Cam_Window", (1330, 128, 158), (-4, -66, 0), 62)
    L.camera("Cam_FloorClose", (1120, 262, 92), (-38, -18, 0), 58)
    L.camera("Cam_WallClose", (1700, 292, 118), (-14, 62, 0), 72)
    L.camera("Cam_Ceiling", (1330, 175, 128), (34, 14, 0), 74)
    L.camera("Cam_FloorLow", (1030, 230, 26), (2, -8, 0), 76)
    L.camera("Cam_Flashlight", (1640, 268, 160), (-12, 201, 0), 80)      # 3.9 m from the chair, its shadow falls on the parapet
    L.camera("Cam_Witness", (2010, 190, 160), (-2, -1, 0), 58)
    # ---- states of the same set. In Unreal: circuits = UBSPowerSubsystem, lightning = Weather.TriggerLightning, witness = the creature
    L.d["states"] = {"Normal": {}, "FlashlightOn": {"flashlight": True}, "PowerCut": {"circuits_off": ["Ward"]}, "Lightning": {"lightning": True},
                     "WitnessFar": {"witness": [3150, 160, 0, -8]}, "WitnessNear": {"witness": [2390, 196, 0, 4]}}


FOG = {"density": .03, "height_falloff": .05, "volumetric": True, "color": [.36, .42, .50], "cutoff_distance": 6000}
# EV100 = log2(nits of middle grey / .216). The previews map 6-7 nits to middle grey (exposure +0.3, PHOTO .02), that is EV100 5.1
POST = {"exposure_min": 4.7, "exposure_max": 5.2, "vignette": .1, "grain": .03, "saturation": .9, "tint_shadows": [.94, 1.0, 1.05]}

if __name__ == "__main__":
    a = Layout("L_Hospital", FOG, POST)
    corridor(a)
    a.save()
    t = Layout("L_Test_Corridor", FOG, POST)
    corridor(t)
    t.actor("BSPlayerStart", 480, 180, 0, 0, id="Start_Corridor")
    t.volume("nav", (0, 0, -20), (X1, 780, 310), id="Nav_Corridor")
    t.save()
