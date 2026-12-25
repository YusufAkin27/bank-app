"""Import SourceArt/Textures/T_*.png and the shared default textures.

Regular mip streaming is used, not virtual texture streaming: nearly all textures are tiling 1-2K maps that repeat across
the screen, so page-level streaming saves little and costs feedback passes and a second set of sampler types."""
from bs_common import P_TEX, P_TEX_DEF, ROOT, Progress, enum, file_hash, guard, import_file, eal, mark, save, set_prop, up_to_date

SETTINGS = 3  # raise when apply() changes, forces a re-import


def kind_of(name):
    s = name.rsplit("_", 1)[-1]
    if s in ("N", "FlatN", "DetailN", "PoreN"):
        return "N"
    if s in ("ORM", "M", "DefaultORM", "Noise", "Drops", "Streaks", "Black"):
        return "MASKS"
    return "H" if s == "H" else "E" if s == "E" else "BC"


def apply(tex, name):
    k = kind_of(name)
    C = "TextureCompressionSettings"
    set_prop(tex, k in ("BC", "E"), "SRGB", "srgb")
    set_prop(tex, {"N": lambda: enum(C, "TC_NORMALMAP"), "MASKS": lambda: enum(C, "TC_MASKS"), "H": lambda: enum(C, "TC_GRAYSCALE"),
                   "BC": lambda: enum(C, "TC_BC7", "TC_DEFAULT"), "E": lambda: enum(C, "TC_BC7", "TC_DEFAULT")}[k](), "CompressionSettings")
    char = name.startswith(("T_Wit", "T_Ply", "T_Elif", "T_Player", "T_Aras"))
    group = ("TEXTUREGROUP_CHARACTER_NORMAL_MAP" if char else "TEXTUREGROUP_WORLD_NORMAL_MAP") if k == "N" else \
            ("TEXTUREGROUP_CHARACTER_SPECULAR" if char else "TEXTUREGROUP_WORLD_SPECULAR") if k in ("MASKS", "H") else \
            ("TEXTUREGROUP_CHARACTER" if char else "TEXTUREGROUP_WORLD")
    set_prop(tex, enum("TextureGroup", group), "LODGroup", "lod_group")
    if k == "N":
        set_prop(tex, False, "bFlipGreenChannel", "flip_green_channel")  # the sources are DirectX already
    set_prop(tex, False, "VirtualTextureStreaming", "virtual_texture_streaming")


def run(src, rep):
    jobs = [(p.stem, p, P_TEX_DEF) for p in sorted((ROOT / "Tools/Editor/DefaultTextures").glob("T_*.png"))]
    jobs += [(n, p, P_TEX) for n, p in src.texture_files().items()]
    for name, p, folder in Progress(jobs, "Textures"):
        with guard(rep, name):
            h = file_hash(p, f"tex{SETTINGS}")
            path = f"{folder}/{name}"
            if up_to_date(path, h):
                rep.count("unchanged")
                continue
            import_file(p, folder, name)
            tex = eal().load_asset(path)
            if tex is None:
                rep.error(f"{name}: import created no asset")
                continue
            apply(tex, name)
            mark(tex, h)
            save(tex)
            rep.count("imported")
