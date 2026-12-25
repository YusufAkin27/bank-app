"""Generates SourceArt/Layouts/L_Hospital.json (UE cm)."""
from laykit import Layout
import corridor as C

L = Layout("L_Hospital")
BAYS, X1 = 12, 12 * 360
right = "wd" + "wwww" + "dww" + "dww" + "dww" + "dww" + "ww"
C.shell(L, BAYS, right[:22], rx=-40)
# end wall
L.mesh("SM_Hos_Wall_400_B", X1, -20, 0, 90)
L.actor("BSEmergencyLight", X1 - 4, 190, 262, 90, id="Light_CorridorEnd", rot=[0, 90, 0], Mesh="SM_Hos_EmergencyLamp", Circuit="Emergency", Lumens=160)

# ---- REF1 composition around door 207
RX, CAM = -40, 923
L.door("Door_207", 1313, 360, 180, leaf="SM_Hos_DoorLeaf_207", bStartOpen=True, MaxAngle=72)
L.actor("BSPropAnimator", 1316, 96, 0, 112, id="HT_Wheelchair", tags=["HT_Wheelchair"], Mesh="SM_Prop_Wheelchair", Motion="Roll", PropId="HT_Wheelchair")
L.mesh("SM_Hos_Radiator", 1235, 14, 0, 0)
L.actor("BSFluorescentLight", 1568, 202, 310, 90, id="Light_Ward_01", Mesh="SM_Hos_Fluoro", Circuit="Ward", FlickerMode="Faulty", Lumens=2600, Temperature=4200, bSwinging=False)
L.mesh("SM_Hos_HangCable", 1572, 212, 310, 60)
L.mesh("SM_Hos_Conduit_400", 1585, -20, 310, 90)
L.mesh("SM_Hos_ConduitSwitch", 1175, 360, 0, 180)
L.mesh("SM_Prop_NoticeBoard", 1505, 360, 186, 180)
L.mesh("SM_Prop_TrolleyB", 2090, 318, 0, 86)
L.mesh("SM_Prop_TrolleyA", 2270, 322, 0, 94)
L.mesh("SM_Sign_Door_207", 1260, 360, 243, 180)
for x in (1840, ):
    pass
for x, n in ((2000, "205"), (2600, "204"), (3200, "203"), (3800, "202")):
    L.door(f"Door_{n}", x - 87, 360, 180, bLocked=n != "205")
    L.mesh(f"SM_Sign_Door_{n}", x - 140, 360, 243, 180)
for x, l in ((1800, 280), (1200, 280), (2400, 280)):
    L.mesh(f"SM_Hos_Rail_{l}", x + 0, 360, 0, 180)
for i in (4, 5, 7, 8, 10):
    L.mesh("SM_Hos_Radiator", i * 360 + 190, 14)

L.actor("BSFluorescentLight", 640, 215, 310, 90, id="Light_Ward_02", Mesh="SM_Hos_Fluoro", Circuit="Ward", FlickerMode="Irregular", Lumens=1900, Temperature=3400, bSwinging=False)

# ---- room 207 (x 1200..1700, y 380..800)
for i in range(2):
    L.mesh("SM_Hos_FloorTile_400", 1160 + i * 400, 380, .2, scale=[1 if i == 0 else .25, 1.05, 1])
    L.mesh("SM_Hos_Ceiling_400", 1160 + i * 400, 380, 310, scale=[1 if i == 0 else .25, 1.05, 1])
L.mesh("SM_Hos_Wall_400_A", 1660, 380, 0, 90)
L.mesh("SM_Hos_Wall_400_C", 1160, 780, 0, -90)
L.mesh("SM_Hos_Wall_400_B", 1660, 780, 0, 180)
L.mesh("SM_Hos_Wall_100_A", 1260, 780, 0, 180)
L.mesh("SM_Prop_HospitalBed", 1550, 480, 0, 180)
L.mesh("SM_Prop_Nightstand", 1636, 610, 0, 90)
L.mesh("SM_Prop_BedsideLamp", 1636, 608, 66, 100)
L.mesh("SM_Prop_Curtain_080", 1610, 690, 60, 180)
L.light("point", 1631, 607, 84, id="Light_207_Lamp", intensity=900, temperature=2500, radius=600, source_radius=2.5)

# ---- outside
L.light("directional", 1000, -600, 900, (-32, 126, 0), id="Moon", intensity=22, unit="lux", temperature=9500, source_angle=.55, radius=0)
L.mesh("SM_Env_NightBackdrop", 923, 164, -570, -32, cast_shadow=False)
L.mesh("SM_Env_RidgeFar", 923, 164, 0, -40, cast_shadow=False)
L.mesh("SM_Env_RidgeNear", 923, 164, -150, -44, cast_shadow=False)
for i, (dx, dy) in enumerate(((0, -90), (90, -190), (-60, -330), (380, -150))):
    for k in range(3):
        L.mesh("SM_Env_RainCard", 1000 + dx + k * 400 - 200, dy, 40, rot=[0, 0, 0], cast_shadow=False)
L.mesh("SM_Env_BranchWindow", 1130, -110, 215, 20, cast_shadow=False)
L.mesh("SM_Env_BranchWindow", 1120, -75, 120, 8, scale=[.9, .9, .9], cast_shadow=False)
L.mesh("SM_Standin_Witness", 3960, 195, 0, 150, id="Previs_Witness")
L.camera("Cam_REF1", (CAM, 164, 126), (-3.1, -1.35, 0), 74)

if __name__ == "__main__":
    L.save()
