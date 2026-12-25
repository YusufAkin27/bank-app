"""Skeletal meshes, their skeletons, physics assets and animations.

meshes_characters.json: `"type":"skeletal"` or a name starting with SK_; animations either inside `"animations"` of the mesh or as
own entries with `"type":"animation"` and `"mesh":"SK_X"`. `"folder"` selects Characters/<folder>. `"skeleton":"SK_Other"` shares a
skeleton; SK_Player* share the one of SK_PlayerBody without being told.
`"lods"`: list of LOD1.. FBX files with the same skeleton, or [] for none; without it the engine reduces the mesh (LODS below).
`"cloth"`: {"slot":"MI_Wit_Cloth","max_distance_cm":12}; the mask is vertex colour red, 0 = pinned, 255 = free."""
import json

from bs_common import ART, Progress, char_folder, enum, file_hash, get_prop, guard, load, mark, save, set_prop, subsystem, unreal, up_to_date
from bs_meshes import fbx_options, import_fbx, slot_materials

SETTINGS = 4
LODS = ((.5, .45), (.25, .22), (.12, .09))  # (share of the triangles, screen size); first-person arms get none


def skeleton_owner(src, name, info):
    o = info.get("skeleton")
    if o in src.meshes:
        return o if o != name else None
    return "SK_PlayerBody" if name.startswith("SK_Player") and name != "SK_PlayerBody" and "SK_PlayerBody" in src.meshes else None


def skeleton_of(src, name):
    info = src.meshes.get(name)
    mesh = load(f"{char_folder(name, info)}/{name}") if info else None
    return mesh.get_editor_property("skeleton") if mesh else None


def mesh(src, rep, name, info):
    p, folder, owner = ART / info["file"], char_folder(name, info), skeleton_owner(src, name, info)
    h = file_hash(p, f"skel{SETTINGS}{json.dumps([info.get('slots'), owner, info.get('lods'), info.get('cloth')])}")
    if up_to_date(f"{folder}/{name}", h):
        rep.count("unchanged")
        return
    o = fbx_options(skeletal=True)
    set_prop(o, True, "bCreatePhysicsAsset")
    if owner:
        sk = skeleton_of(src, owner)
        if sk is None:
            raise RuntimeError(f"shared skeleton of {owner} is missing")
        set_prop(o, sk, "Skeleton")
    d = get_prop(o, "SkeletalMeshImportData")
    for k, v in dict(bImportMorphTargets=True, bUpdateSkeletonReferencePose=False, bUseT0AsRefPose=False, bPreserveSmoothingGroups=True, bConvertScene=True,
                     bConvertSceneUnit=True, bForceFrontXAxis=False).items():
        set_prop(d, v, k)
    set_prop(d, enum("FBXNormalImportMethod", "FBXNIM_IMPORT_NORMALS"), "NormalImportMethod")
    set_prop(d, enum("VertexColorImportOption", "REPLACE"), "VertexColorImportOption")  # carries the cloth mask
    a = import_fbx(p, folder, name, o, rep)
    if not isinstance(a, unreal.SkeletalMesh):
        raise RuntimeError(f"imported as {type(a).__name__}")
    before = len(rep.step["errors"])
    slot_materials(a, info, rep, name, "Materials")
    if owner and get_prop(a, "Skeleton") != sk:
        rep.error(f"{name}: did not get the skeleton of {owner}; bone names must be a subset of it")
    if get_prop(a, "PhysicsAsset") is None:
        rep.manual(f"{name}: create a physics asset (right click the skeletal mesh > Create > Physics Asset)")
    if info.get("bounds_cm"):
        with guard(rep, f"{name} size"):
            got, want = a.get_bounds().get_editor_property("box_extent").z * 2, info["bounds_cm"][2]
            if not .6 < got / want < 1.8:  # skeletal bounds are padded by the engine, so only a wrong scale is an error
                rep.error(f"{name}: height {got:.0f} cm, manifest says {want:.0f} cm")
    with guard(rep, f"{name} LODs"):
        lods(a, name, info, rep)
    if info.get("cloth"):
        c = info["cloth"]
        rep.manual(f"{name}: cloth. Skeletal Mesh Editor > right click the section {c.get('slot')} > Create Clothing Data from Section; Clothing panel > MaxDistance mask > "
                   f"right click > Copy From Vertex Color > Red, scale so that the largest value is {c.get('max_distance_cm', 12)} cm; then right click the section > Apply Clothing Data. "
                   "Python has no function for this. Without it the skirt bones of the skeleton still move the cloth.")
    if len(rep.step["errors"]) == before:
        mark(a, h)
    save(a)
    if get_prop(a, "Skeleton"):
        save(get_prop(a, "Skeleton"))
    rep.count("skeletal meshes")


def lods(a, name, info, rep):
    """VERIFY-UE58: import_lod / regenerate_lod of SkeletalMeshEditorSubsystem and write access to LODInfo."""
    sub = subsystem("SkeletalMeshEditorSubsystem")
    files = info.get("lods")
    if files == [] or files is None and name.startswith("SK_Player"):
        return
    if files:
        for i, f in enumerate(files, 1):
            if sub.import_lod(a, i, str(ART / f)) != i:
                rep.error(f"{name}: LOD{i} ({f}) was not imported")
    elif not sub.regenerate_lod(a, len(LODS) + 1):
        rep.manual(f"{name}: LODs. Skeletal Mesh Editor > Asset Details > LOD Settings > Number of LODs {len(LODS) + 1} > Regenerate")
        return
    try:
        infos = list(get_prop(a, "LODInfo"))
        for i, (share, size) in enumerate(LODS[:len(infos) - 1], 1):
            s = get_prop(infos[i], "ScreenSize")
            set_prop(s, size, "Default")
            set_prop(infos[i], s, "ScreenSize")
            if not files:
                r = get_prop(infos[i], "ReductionSettings")
                set_prop(r, share, "NumOfTrianglesPercentage")
                set_prop(infos[i], r, "ReductionSettings")
        if not set_prop(a, infos, "LODInfo"):
            raise AttributeError("LODInfo is read only")
        if not files:
            sub.regenerate_lod(a, len(LODS) + 1)
    except Exception as e:
        rep.warn(f"{name}: LODs exist with the engine's default sizes and reduction ({e})")
    n, v = sub.get_lod_count(a), [sub.get_num_verts(a, i) for i in range(sub.get_lod_count(a))]
    rep.info(f"{name}: {n} LODs, vertices {v}")
    if any(y >= x for x, y in zip(v, v[1:])):
        rep.warn(f"{name}: a LOD is not smaller than the one before: {v}")


def animation(src, rep, name, info):
    p = ART / info["file"]
    owner = info.get("mesh") or info.get("skeleton")
    if owner not in src.meshes:
        folder = char_folder(name, info)
        owner = next((k for k, v in src.meshes.items() if v["kind"] == "skeletal" and char_folder(k, v) == folder and not skeleton_owner(src, k, v)), None)
    sk = skeleton_of(src, owner) if owner else None
    if sk is None:
        raise RuntimeError(f"no skeleton ({owner})")
    folder = char_folder(name, info) if info.get("folder") else char_folder(owner, src.meshes[owner])
    h = file_hash(p, f"anim{SETTINGS}{json.dumps([info.get('loop'), info.get('root_motion')])}")
    if up_to_date(f"{folder}/{name}", h):
        rep.count("unchanged")
        return
    o = unreal.FbxImportUI()
    for k, v in dict(bAutomatedImportShouldDetectType=False, bImportMesh=False, bImportAsSkeletal=True, bImportAnimations=True, bImportMaterials=False,
                     bImportTextures=False, bOverrideFullName=True, Skeleton=sk).items():
        set_prop(o, v, k)
    set_prop(o, enum("FBXImportType", "FBXIT_ANIMATION"), "MeshTypeToImport")
    d = get_prop(o, "AnimSequenceImportData")
    set_prop(d, enum("FBXAnimationLengthImportType", "FBXALIT_EXPORTED_TIME"), "AnimationLength")
    for k, v in dict(bImportBoneTracks=True, bRemoveRedundantKeys=False, bUseDefaultSampleRate=False, bConvertScene=True, bConvertSceneUnit=True).items():
        set_prop(d, v, k)
    a = import_fbx(p, folder, name, o, rep)
    if not isinstance(a, unreal.AnimSequence):
        raise RuntimeError(f"imported as {type(a).__name__}")
    if "root_motion" in info:
        set_prop(a, bool(info["root_motion"]), "bEnableRootMotion", rep=rep)
    if info.get("alias_of"):
        rep.count("clips under a second name for the C++ code")
    want = info.get("seconds")
    got = a.get_play_length() if hasattr(a, "get_play_length") else None  # VERIFY-UE58
    if want and got and abs(got - want) > .1:
        rep.warn(f"{name}: {got:.2f} s, manifest says {want:.2f} s")
    mark(a, h)
    save(a)
    rep.count("animations")


def run(src, rep):
    chars = [(k, v) for k, v in src.meshes.items() if v["kind"] == "skeletal"]
    chars.sort(key=lambda kv: skeleton_owner(src, *kv) is not None)  # owners of shared skeletons first
    if not chars:
        rep.warn("no skeletal meshes in the manifests")
    for name, info in Progress(chars, "Skeletal meshes"):
        with guard(rep, name):
            if info.get("status") == "placeholder":
                rep.count("placeholders")
            mesh(src, rep, name, info)
    for name, info in Progress([(k, v) for k, v in src.meshes.items() if v["kind"] == "animation"], "Animations"):
        with guard(rep, name):
            animation(src, rep, name, info)
