"""Writes SourceArt/Manifests/materials_forest.json. UVs are metres, so Tiling = repeats per metre.
To swap in scanned textures later, overwrite the T_* files (same names, same packing)."""
from geo import bs
import os

M = {}


def m(name, tex, tiling=1.0, surface="Default", master="M_Surface", tint=None, maps=("BC", "N", "ORM"), tex_from=None, **sc):
    t = {k: f"{tex}_{k}" for k in maps} if tex else {}
    s = {"Tiling": round(tiling, 4), "RoughnessScale": 1.0, "NormalStrength": 1.0}; s.update(sc)
    M[name] = {"master": master, "textures": t, "scalars": s, "vectors": {"Tint": tint or [1, 1, 1]}, "surface": surface}


# ground
m("MI_For_Ground", "T_For_Ground", 1 / 2.5, "Dirt", tint=[.85, .85, .8])
m("MI_For_Mud", "T_For_Mud", 1 / 2.5, "Mud")
m("MI_For_Asphalt", "T_For_Asphalt", 1 / 3, "Concrete")
m("MI_Ext_YardAsphalt", "T_Ext_YardAsphalt", 1 / 4, "Concrete", tint=[1.15, 1.12, 1.05])
m("MI_For_Gravel", "T_For_Gravel", 1 / 1.5, "Dirt")
m("MI_For_Water", None, 1, "Water", "M_Water", [.05, .055, .05], Roughness=.02, Opacity=.35)
# vegetation
m("MI_For_BarkSpruce", "T_For_BarkSpruce", 1, "Wood", RoughnessScale=.85)
m("MI_For_BarkBeech", "T_For_BarkBeech", 1, "Wood", tint=[.8, .8, .78])
m("MI_For_DeadWood", "T_For_DeadWood", 1, "Wood", tint=[.75, .72, .68])
m("MI_For_WoodCut", "T_For_WoodCut", 1, "Wood")
m("MI_For_Rock", "T_For_Rock", .5, "Concrete", tint=[.72, .72, .74], NormalStrength=1.2, RoughnessScale=.8)
for n in ("Spruce", "Beech", "Plants"):
    m(f"MI_For_{n}", f"T_For_{n}", 1, "Default", "M_Foliage", OpacityMaskClip=.4)
# Emissive strengths are nits, matched to the 680 lux moon and preview exposure 0.3 of L_Hospital (bslib PHOTO = .02 in previews).
# corridor windows and the view outside (Tools/Blender/forest/window_*.py)
G = dict(UseBC=1.0, UseORM=1.0)
m("MI_Hos_WindowGlass", "T_Ext_RainGlass", 1, "Glass", "M_Glass", maps=("BC", "N", "ORM", "E"), Opacity=.02, GlassTint=.95, EmissiveStrength=85., RainAmount=.45, RainFromWeather=1.0, DropTiling=1.5, StreakSpeed=.22, DropRefraction=.05, **G)
M["MI_Hos_WindowGlass"]["textures"]["Streaks"] = "T_Ext_RainGlass_M"


def glow(name, tex, strength):
    """Emission only: Tint darkens the base colour, EmissiveColor cancels it in the Unreal master (the Blender preview ignores both for emission)."""
    m(name, tex, 1, "Default", "M_Emissive", tint=[.01, .01, .01], maps=("E",), EmissiveStrength=strength, Roughness=1.0, Metallic=1.0); M[name]["vectors"]["EmissiveColor"] = [100, 100, 100]


glow("MI_Ext_NightSky", "T_Ext_NightSky", 120.)
glow("MI_Ext_RidgeMist", "T_Ext_RidgeMist", 38.)
glow("MI_Ext_NightSkyFlash", "T_Ext_NightSkyFlash", 900.)                        # lightning state: swapped in for the length of a stroke
glow("MI_Ext_RidgeMistFlash", "T_Ext_RidgeMist", 420.)
m("MI_Ext_Lightning", None, 1, "Default", "M_Emissive", tint=[.72, .82, 1.0], EmissiveStrength=60000., Roughness=1.0)
m("MI_Ext_LeafWet", "T_Ext_LeafWet", 1, "Default", "M_Foliage", tint=[.15, .19, .16], Transmission=.4, RoughnessScale=1.15, RainWet=1.0, WindSway=.12, WindFlutter=.6)
m("MI_Hos_GlassMarks", "T_Ext_GlassMarks", 1, "Glass", "M_Glass", maps=("BC", "N", "ORM", "E"), Opacity=.0, GlassTint=1.0, EmissiveStrength=16., RainAmount=0.0, **G)
m("MI_Hos_GlassEdge", None, 1, "Glass", "M_Glass", tint=[.42, .74, .62], Opacity=.45, GlassTint=.80, Roughness=.12, RainAmount=0.0)
m("MI_Ext_Putty", "T_Ext_Concrete", 2, "Concrete", tint=[.30, .28, .24], RoughnessScale=.95)
m("MI_Ext_Silicone", "T_Ext_Concrete", 1, "Plastic", tint=[.62, .60, .52], RoughnessScale=.55, NormalStrength=.4)
m("MI_Ext_FirNight", "T_Ext_FirTwig", 1, "Default", "M_Foliage", tint=[.10, .13, .115], maps=("BC",), Roughness=.75, Transmission=.15, RainWet=1.0, WindSway=.10, WindFlutter=.4)
m("MI_Ext_FirBark", "T_Ext_FirTwig", 1, "Default", "M_Foliage", tint=[.05, .045, .04], maps=("BC",), Roughness=.9, Transmission=.0, RainWet=1.0, WindSway=.10, WindFlutter=.0)
m("MI_Ext_TwigNight", "T_For_BarkBeech", 1, "Default", "M_Foliage", tint=[.03, .03, .028], maps=("BC", "N"), Roughness=.97, Transmission=.0, RainWet=1.0, WindSway=.12, WindFlutter=.6)
for a, b in (("MI_Ext_SprayLeaf", "MI_Ext_LeafWet"), ("MI_Ext_SprayTwig", "MI_Ext_TwigNight")):     # single branches: pivot only 1.2 m below, so the sway factor is larger
    M[a] = {**M[b], "scalars": {**M[b]["scalars"], "WindSway": 2.5, "WindFlutter": .8}}
m("MI_Ext_PlantsNight", "T_For_Plants", 1, "Default", "M_Foliage", tint=[.04, .05, .045], Transmission=.3, RainWet=1.0)
m("MI_Ext_BarkNight", "T_For_BarkBeech", 1, "Wood", tint=[.03, .03, .028], maps=("BC", "N"), Roughness=.97, Metallic=0.0)
m("MI_Ext_BankNight", "T_For_Ground", 1 / 2.5, "Dirt", tint=[.05, .065, .06])
m("MI_Ext_SillWater", "T_Ext_SillWet", 1, "Glass", "M_Glass", Opacity=.0, GlassTint=1.0, RainAmount=0.0, **G)
m("MI_Ext_LedgeWet", "T_Ext_PaintMetal", 1, "Metal", tint=[.10, .11, .12], RoughnessScale=.6)
m("MI_Ext_RainStreak", None, 1, "Default", "M_Glass", tint=[.7, .85, 1.0], Opacity=.25, GlassTint=1.0, Roughness=.1, EmissiveStrength=.0)
# buildings
m("MI_Ext_PlasterCream", "T_Ext_PlasterCream", 1 / 3, "Concrete")
m("MI_Ext_PlasterGreen", "T_Ext_PlasterGreen", 1 / 3, "Concrete")
m("MI_Ext_Concrete", "T_Ext_Concrete", .5, "Concrete", RoughnessScale=.9)
m("MI_Ext_Rust", "T_Ext_Rust", 1, "Metal", tint=[.62, .58, .56])
m("MI_Ext_PaintMetal", "T_Ext_PaintMetal", .7, "Metal")
m("MI_Ext_FrameDark", "T_Ext_PaintMetal", 1, "Metal", tint=[.42, .46, .42])
m("MI_Ext_DoorGreen", "T_Ext_PaintMetal", .7, "Metal", tint=[.42, .56, .48])
m("MI_Ext_Wood", "T_Ext_Wood", 1, "Wood")
m("MI_Ext_Floor", "T_Ext_Concrete", .8, "Concrete", tint=[.55, .55, .5])
m("MI_Ext_Glass", "T_Ext_GlassDirty", .5, "Glass", "M_Glass", Opacity=.10)
m("MI_Ext_GlassClean", None, 1, "Glass", "M_Glass", Opacity=.05, Roughness=.03)
m("MI_Ext_Curtain", "T_Ext_Curtain", 1, "Fabric", "M_Cloth")
m("MI_Ext_CurtainLit", "T_Ext_Curtain", 1, "Fabric", "M_Cloth", tint=[1.2, 1, .7], Translucency=.6)
m("MI_Ext_Dark", None, 1, "Concrete", tint=[.012, .013, .014], Roughness=.9)
m("MI_Ext_Black", None, 1, "Metal", tint=[.02, .02, .021], Roughness=.45)
m("MI_Ext_Bakelite", None, 1, "Metal", tint=[.016, .015, .014], Roughness=.22)
m("MI_Ext_Enamel", None, 1, "Metal", tint=[.62, .60, .52], Roughness=.25)
m("MI_Ext_Lamp", None, 1, "Glass", "M_Emissive", [1, .62, .28], EmissiveStrength=9)
m("MI_Ext_LampDead", None, 1, "Glass", tint=[.32, .31, .27], Roughness=.2)
m("MI_Ext_Signs", "T_Ext_Signs", 1, "Metal", maps=("BC", "ORM"))
m("MI_Ext_Paper", "T_Ext_Papers", 1, "Default", maps=("BC",), Roughness=.85)
# vehicles
m("MI_Veh_Paint", "T_Veh_Paint", 2, "Metal", NormalStrength=.45)
m("MI_Veh_Plastic", "T_Veh_Plastic", 1 / .16, "Default", NormalStrength=.45, RoughnessScale=.9)
m("MI_Veh_PlasticSmooth", None, 1, "Default", tint=[.018, .018, .019], Roughness=.35)
m("MI_Veh_Fabric", "T_Veh_Fabric", 1 / .4, "Fabric", "M_Cloth")
m("MI_Veh_Headliner", None, 1, "Fabric", "M_Cloth", [.16, .15, .13], Roughness=.95)
m("MI_Veh_Rubber", None, 1, "Default", tint=[.016, .016, .016], Roughness=.6)
m("MI_Veh_Tyre", "T_Veh_Tyre", 1, "Default")
m("MI_Veh_Chrome", None, 1, "Metal", tint=[.55, .55, .54], Roughness=.18, Metallic=1)
m("MI_Veh_Steel", None, 1, "Metal", tint=[.20, .20, .195], Roughness=.42, Metallic=1)
m("MI_Veh_Glass", None, 1, "Glass", "M_Glass", [.97, 1, .98], Opacity=.02, Roughness=.02, GlassTint=.90)
m("MI_Veh_Windshield", "T_Veh_Rain", 1, "Glass", "M_Glass", Opacity=.02, GlassTint=.93)
m("MI_Veh_HeadLens", None, 1, "Glass", "M_Emissive", [1, .72, .40], EmissiveStrength=12)
m("MI_Veh_TailLens", None, 1, "Glass", tint=[.16, .006, .005], Roughness=.12)
m("MI_Veh_AmberLens", None, 1, "Glass", tint=[.42, .13, .01], Roughness=.12)
m("MI_Veh_Mirror", None, 1, "Glass", tint=[.72, .74, .75], Roughness=.03, Metallic=1)
m("MI_Veh_Cluster", "T_Veh_Cluster", 1, "Glass", maps=("BC", "E"), Roughness=.3, EmissiveStrength=2.2)
m("MI_Veh_Needle", None, 1, "Default", "M_Emissive", [1, .24, .03], EmissiveStrength=2.5)
m("MI_Veh_AmbPaint", "T_Veh_AmbPaint", .5, "Metal")
m("MI_Veh_AmbStripe", "T_Veh_AmbPaint", .5, "Metal", tint=[.50, .045, .03])
m("MI_Veh_Decals", "T_Veh_Cluster", 1, "Metal", "M_Decal", maps=("BC",), Roughness=.4)
# distance
m("MI_For_Hill", "T_For_Ground", .05, "Dirt", tint=[.22, .30, .22], NormalStrength=.3)

if __name__ == "__main__":
    miss = sorted({t + ".png" for v in M.values() for t in v["textures"].values() if not os.path.exists(os.path.join(bs.TEX, t + ".png"))})
    bs.write_materials(M, "materials_forest"); print(len(M), "materials; textures still missing:", miss)
