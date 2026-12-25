"""Writes SourceArt/Manifests/materials_hospital.json. Tiling = repeats per metre of UV0 (UV0 is in metres)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs

M = {}


def m(name, tex=None, master="M_Surface", surface="Default", tint=(1, 1, 1), maps="BC N ORM", status="final", circuit=None, note=None, source=None, **sc):
    t = {}
    if tex:
        t = {k: f"T_{tex}_{k}" for k in maps.split()}
        for k in t.values():
            if not os.path.exists(os.path.join(bs.TEX, k + ".png")):
                print("missing texture", k)
    s = dict(Tiling=1, RoughnessScale=1, NormalStrength=1)
    s.update(sc)
    e = {"master": master, "textures": t, "scalars": s, "vectors": {"Tint": list(tint)}, "surface": surface, "status": status}
    if circuit:
        e["circuit"] = circuit
    if source:
        e["source"] = source
    if note:
        e["note"] = note
    M["MI_" + name] = e


# architecture (walls carry their own 0..1-in-height UVs, so Tiling stays 1)
m("Hos_FlakeBack", "Hos_Rubble", surface="Concrete", Tiling=2, tint=(1.5, 1.45, 1.3))
SRC = "Poly Haven CC0 scans peeling_painted_wall, worn_plaster_wall, rough_plaster_broken, worn_mossy_plasterwall, re-coloured and re-assembled (tex_wall.py)"
for w in ("", "B", "C", "D"):
    m("Hos_Wall" + w, "Hos_Wall" + w, surface="Concrete", DetailTiling=14, DetailStrength=.45, source=SRC)
m("Hos_Reveal", "Hos_WallC", surface="Concrete", tint=(.40, .42, .41), DetailTiling=14, DetailStrength=.45, source=SRC)
m("Hos_Terrazzo", "Hos_Terrazzo", surface="Tile", Tiling=.5, Wetness=1, WetRoughness=.04, DryPatches=.62, PuddleAmount=.50, RoughnessScale=.75, WetDarkening=.55, MacroStrength=.3, MacroScale=1.7, tint=(.84, .90, 1.0), source="procedural aggregate, micro relief and roughness detail from Poly Haven terrazzo_tiles (CC0)")
m("Decal_PuddleA", "Decal_PuddleA", "M_Decal", "Tile", NormalStrength=1.8)
m("Decal_PuddleB", "Decal_PuddleB", "M_Decal", "Tile", NormalStrength=1.8)
m("Hos_Cove", "Hos_Ceiling", surface="Concrete", Tiling=.25, tint=(.92, .92, .88), DetailTiling=40, DetailStrength=.4)
m("Hos_FlakeFront", "Hos_WallB", surface="Concrete", tint=(1, 1, 1))
m("Prop_CableGrey", None, surface="Rubber", tint=(.10, .098, .088), Roughness=.62)
m("Prop_Bakelite", None, surface="Plastic", tint=(.17, .115, .070), Roughness=.34)
for d in ("FloorWearA", "FloorWearB", "Footprints", "WheelTracks", "LeakA", "PosterRemains", "ScrewHoles", "Scuffs", "HandGrime"):
    m("Decal_" + d, "Decal_" + d, "M_Decal", "Concrete")
m("Hos_Ceiling", "Hos_Ceiling", surface="Concrete", Tiling=.25, MacroStrength=.35, MacroScale=3.4, source="stains and layers procedural, detail from Poly Haven worn_plaster_wall, rough_plaster_broken, dirty_concrete (CC0)")
m("Hos_Concrete", "Hos_Concrete", surface="Concrete", Tiling=.5)
m("Hos_Tile", "Hos_Tile", surface="Tile", Tiling=.6667)
m("Hos_FloorTile", "Hos_FloorTile", surface="Tile", Tiling=.625)
m("Hos_StoneDark", "Hos_StoneDark", surface="Tile")
m("Hos_SillPaint", "Hos_MetalCream", surface="Concrete", RoughnessScale=.35, tint=(.62, .66, .66), Tiling=.8)
m("Hos_SteelFrame", "Hos_SteelFrame", surface="Metal", Tiling=1.5)
m("Hos_MetalCream", "Hos_MetalCream", surface="Metal", Tiling=1.5)
m("Hos_RadiatorPaint", "Hos_MetalCream", surface="Metal", Tiling=2, tint=(.80, .82, .78))
m("Hos_MetalGreen", "Hos_MetalGreen", surface="Metal", Tiling=1.3)
m("Hos_MetalGreenWorn", "Hos_MetalGreen", surface="Metal", Tiling=2.2, tint=(.85, .88, .82))
m("Hos_MetalGrey", "Hos_MetalGrey", surface="Metal", Tiling=1.5)
m("Hos_MetalBlack", "Hos_MetalBlack", surface="Metal", Tiling=2)
m("Hos_MetalRed", "Hos_MetalRed", surface="Metal", Tiling=2)
m("Hos_Rust", "Hos_Rust", surface="Metal", Tiling=2)
m("Hos_Door", "Hos_Door", surface="Metal")
m("Hos_WoodDark", "Hos_WoodDark", surface="Wood")
m("Hos_Plank", "Hos_WoodDark", surface="Wood", tint=(1.7, 1.75, 1.8), RoughnessScale=1.7)
m("Hos_Rubble", "Hos_Rubble", surface="Concrete", Tiling=2)
m("Hos_GlassWet", "Hos_GlassWet", "M_Glass", "Glass", maps="BC N ORM E", Opacity=.02, EmissiveStrength=20, GlassTint=.94)
m("Hos_GlassWired", "Hos_GlassWired", "M_Glass", "Glass", Tiling=4, Opacity=.1)
# lights
m("Hos_TubeOn", None, "M_Emissive", "Glass", tint=(.86, 1.0, .34), EmissiveStrength=260, Roughness=.3, circuit="Ward")
m("Hos_TubeEnd", None, surface="Glass", tint=(.035, .026, .018), Roughness=.35)
m("Hos_RedLens", None, "M_Emissive", "Glass", tint=(1.0, .02, .012), EmissiveStrength=160, Roughness=.25)
m("Prop_BulbWarm", None, "M_Emissive", "Glass", tint=(1.0, .62, .28), EmissiveStrength=2500)
m("Prop_ShadeInner", None, surface="Metal", tint=(.62, .55, .42), Roughness=.5)
# props
m("Prop_Chrome", "Prop_Chrome", surface="Metal", Tiling=2)
m("Prop_Alu", "Prop_Alu", surface="Metal", Tiling=1.5)
m("Prop_Brass", "Prop_Brass", surface="Metal", Tiling=3)
m("Prop_Rubber", "Prop_Rubber", surface="Fabric", Tiling=2)
m("Prop_RubberCream", "Prop_Rubber", surface="Fabric", tint=(6, 5, 3.4), Tiling=2)
m("Prop_Leather", "Prop_Leather", surface="Fabric", Tiling=2)
m("Prop_Linen", "Prop_Linen", "M_Cloth", "Fabric")
m("Prop_Linen2S", "Prop_Linen", "M_Cloth", "Fabric", TwoSided=1)
m("Prop_Mattress", "Prop_Linen", "M_Cloth", "Fabric", tint=(.78, .70, .56))
m("Prop_Curtain", "Prop_Curtain", "M_Cloth", "Fabric", TwoSided=1)
m("Prop_Paper", "Prop_Paper", surface="Fabric", Tiling=2)
m("Prop_Notices", "Prop_Notices", surface="Fabric")
m("Prop_Cork", "Prop_Cork", surface="Wood", Tiling=2)
m("Prop_PlasticBeige", "Prop_PlasticBeige", surface="Default", Tiling=1)
m("Prop_PlasticBlack", "Prop_PlasticBlack", surface="Default", Tiling=2)
m("Prop_Enamel", "Prop_Enamel", surface="Metal", Tiling=1.5)
m("Prop_GlassBrown", None, "M_Glass", "Glass", tint=(.42, .17, .04), Roughness=.06, Opacity=.25)
m("Sign_Room207", "Hos_SignRoom207", surface="Metal")
m("Sign_Rooms", "Hos_SignRooms", surface="Metal")
# exterior mattes
m("Env_NightSky", "Hos_NightSky", "M_Emissive", maps="E", EmissiveStrength=130, status="placeholder")
m("Env_RidgeFar", None, "M_Emissive", tint=(.012, .021, .036), EmissiveStrength=130, status="placeholder")
m("Env_RidgeNear", None, "M_Emissive", tint=(.0045, .0080, .0130), EmissiveStrength=130, status="placeholder")
m("Env_Rain", "Hos_RainCard", "M_Glass", maps="BC", Opacity=0, EmissiveStrength=14, tint=(.62, .76, 1.0), status="placeholder")
m("Env_Dust", None, tint=(.75, .72, .66), Roughness=.8, status="placeholder")
m("Prop_LampFront", None, "M_Emissive", "Glass", tint=(1.0, .93, .76), EmissiveStrength=420, circuit="Emergency")
m("Env_LeafDark", None, "M_Foliage", tint=(.012, .019, .011), Roughness=.6)
m("Env_BarkDark", None, tint=(.02, .016, .012), Roughness=.7)
m("Standin_Dark", None, tint=(.012, .011, .010), Roughness=.6, status="placeholder")

if __name__ == "__main__":
    bs.write_materials(M, "materials_hospital")
    print(len(M), "materials")
