"""Static meshes from meshes_*.json: import, material slots, Nanite, collision, mass, size check against the manifest."""
import json

from bs_common import (ART, HASH_TAG, P_INST, Progress, console, eal, enum, file_hash, get_prop, guard, has_prop, import_file, load, mark, mesh_folder, save, set_prop,
                       subsystem, unreal, up_to_date)

SETTINGS = 4
NO_NANITE = {"M_Glass", "M_Water", "M_Decal"}  # translucent, single layer water and decal materials do not render on Nanite


def fbx_options(skeletal=False):
    o = unreal.FbxImportUI()
    for k, v in dict(bAutomatedImportShouldDetectType=False, bImportMesh=True, bImportAsSkeletal=skeletal, bImportMaterials=False, bImportTextures=False,
                     bImportAnimations=False, bOverrideFullName=True).items():
        set_prop(o, v, k)
    set_prop(o, enum("FBXImportType", "FBXIT_SKELETAL_MESH" if skeletal else "FBXIT_STATIC_MESH"), "MeshTypeToImport")
    if not skeletal:
        d = get_prop(o, "StaticMeshImportData")
        for k, v in dict(bCombineMeshes=True, bAutoGenerateCollision=False, bGenerateLightmapUVs=False, bOneConvexHullPerUCX=True, bRemoveDegenerates=True,
                         bBuildNanite=False, bConvertScene=True, bConvertSceneUnit=True, bForceFrontXAxis=False).items():
            set_prop(d, v, k)
        set_prop(d, enum("FBXNormalImportMethod", "FBXNIM_IMPORT_NORMALS"), "NormalImportMethod")
        set_prop(d, enum("VertexColorImportOption", "REPLACE"), "VertexColorImportOption")
    return o


def import_fbx(path, folder, name, options, rep):
    """The legacy importer honours FbxImportUI exactly, so it is asked for first; Interchange is the fallback.
    VERIFY-UE58: both console variable and legacy importer may be gone, then only the fallback runs."""
    console("Interchange.FeatureFlags.Import.FBX 0")
    try:
        import_file(path, folder, name, options)
    finally:
        console("Interchange.FeatureFlags.Import.FBX 1")
    a = load(f"{folder}/{name}")
    if a is None:
        got = import_file(path, folder, name)
        a = load(f"{folder}/{name}")
        if a is None:
            raise RuntimeError(f"import produced {got or 'nothing'} instead of {folder}/{name}")
        rep.warn(f"{name}: imported through Interchange defaults, check materials and collision")
    return a


def slot_materials(mesh, info, rep, name, prop="StaticMaterials"):
    """Assign MI_* by slot name; the FBX slot is named like the instance."""
    slots = list(get_prop(mesh, prop))
    want = info.get("slots", [])
    found = []
    for i, s in enumerate(slots):
        names = [str(get_prop(s, k)) for k in ("ImportedMaterialSlotName", "MaterialSlotName") if has_prop(s, k)]
        n = next((x for x in names if x in want), names[-1] if names else "")
        if n not in want and len(slots) == len(want):
            n = want[i]  # some exporters append .001
        mi = load(f"{P_INST}/{n}")
        if mi is None:
            rep.error(f"{name}: slot {i} ({n}) has no material instance")
            continue
        found.append(n)
        if prop == "StaticMaterials":
            mesh.set_material(i, mi)
        else:
            s.set_editor_property("material_interface", mi)
            slots[i] = s
    if prop != "StaticMaterials":
        set_prop(mesh, slots, prop, rep=rep)
    if set(found) != set(want):
        rep.warn(f"{name}: slots {found} do not match the manifest {want}")


def nanite(mesh, info, src, rep):
    masters = {src.materials.get(s, {}).get("master") for s in info["slots"]}
    on = bool(info.get("nanite")) and not masters & NO_NANITE
    if info.get("nanite") and not on:
        rep.count("nanite off (translucent slot)")
    ns = get_prop(mesh, "NaniteSettings")
    set_prop(ns, on, "bEnabled", rep=rep)
    if on and "M_Foliage" in masters:
        # VERIFY-UE58: bPreserveArea became the ShapePreservation enum in 5.7.
        if not set_prop(ns, True, "bPreserveArea"):
            with guard(rep, "Nanite shape preservation"):
                set_prop(ns, enum("NaniteShapePreservation", "PRESERVE_AREA"), "ShapePreservation", rep=rep)
    sub = subsystem("StaticMeshEditorSubsystem")
    if hasattr(sub, "set_nanite_settings"):
        sub.set_nanite_settings(mesh, ns, True)
    else:
        set_prop(mesh, ns, "NaniteSettings", rep=rep)


def collision(mesh, info, rep, name):
    kind = info["collision"]
    sub = subsystem("StaticMeshEditorSubsystem")

    def count():
        return sub.get_simple_collision_count(mesh) + (sub.get_convex_collision_count(mesh) if hasattr(sub, "get_convex_collision_count") else 0)

    if kind == "none":
        sub.remove_collisions(mesh)
    elif kind == "box" and count() == 0:  # UCX_ hulls from the FBX win over a plain box
        sub.add_simple_collisions(mesh, enum(("ScriptCollisionShapeType", "ScriptingCollisionShapeType"), "BOX"))
    elif kind == "convex" and count() == 0:
        sub.set_convex_decomposition_collisions(mesh, 8, 16, 100000)
    if kind in ("box", "convex") and count() == 0:
        rep.error(f"{name}: {kind} collision was not created")
    body = get_prop(mesh, "BodySetup") if has_prop(mesh, "BodySetup") else None  # VERIFY-UE58
    if body is None:
        if kind == "complex" or info.get("mass_kg"):
            rep.manual(f"{name}: set Collision Complexity / mass in the mesh editor ({kind}, {info.get('mass_kg')} kg)")
        return
    flag = {"complex": "CTF_USE_COMPLEX_AS_SIMPLE", "none": "CTF_USE_DEFAULT"}.get(kind, "CTF_USE_SIMPLE_AND_COMPLEX")
    set_prop(body, enum("CollisionTraceFlag", flag), "CollisionTraceFlag", rep=rep)
    if info.get("mass_kg"):
        with guard(rep, f"{name} mass"):
            inst = get_prop(body, "DefaultInstance")
            if not (set_prop(inst, True, "bOverrideMass") and set_prop(inst, float(info["mass_kg"]), "MassInKgOverride") and set_prop(body, inst, "DefaultInstance")):
                rep.warn("mass could not be stored on some meshes; BSPhysicsProp.MassKg still applies")


def size_check(mesh, info, rep, name):
    b = mesh.get_bounding_box()
    lo, hi = b.get_editor_property("min"), b.get_editor_property("max")
    got = [hi.x - lo.x, hi.y - lo.y, hi.z - lo.z]
    want = info["bounds_cm"]
    if any(abs(g - w) > max(.02 * w, .3) for g, w in zip(got, want)):
        ratio = [g / w for g, w in zip(got, want) if w > 1]
        hint = " (unit error?)" if ratio and (min(ratio) > 50 or max(ratio) < .02) else \
               " (axes swapped?)" if sorted(round(g) for g in got) == sorted(round(w) for w in want) else ""
        rep.error(f"{name}: size {[round(g, 1) for g in got]} cm, manifest says {want}{hint}")
    elif "min_cm" in info and any(abs(g - w) > max(.02 * s, .5) for g, w, s in zip([lo.x, lo.y, lo.z], info["min_cm"], want)):
        rep.error(f"{name}: pivot differs, min {[round(v, 1) for v in (lo.x, lo.y, lo.z)]} instead of {info['min_cm']} (mirrored axis?)")


def run(src, rep):
    for name, info in Progress([(k, v) for k, v in src.meshes.items() if v["kind"] == "static"], "Static meshes"):
        with guard(rep, name):
            p = ART / info["file"]
            if not p.exists():
                rep.error(f"{name}: {info['file']} is missing")
                continue
            if info.get("status") == "placeholder":
                rep.count("placeholders")
            keep = {k: info.get(k) for k in ("slots", "nanite", "collision", "mass_kg", "bounds_cm")}
            h = file_hash(p, f"mesh{SETTINGS}{json.dumps(keep, sort_keys=True)}")
            folder = mesh_folder(name, info)
            if up_to_date(f"{folder}/{name}", h):
                rep.count("unchanged")
                continue
            mesh = import_fbx(p, folder, name, fbx_options(), rep)
            if not isinstance(mesh, unreal.StaticMesh):
                rep.error(f"{name}: imported as {type(mesh).__name__}")
                continue
            before = len(rep.step["errors"])
            slot_materials(mesh, info, rep, name)
            nanite(mesh, info, src, rep)
            collision(mesh, info, rep, name)
            size_check(mesh, info, rep, name)
            if len(rep.step["errors"]) == before:
                mark(mesh, h)
            else:
                eal().remove_metadata_tag(mesh, HASH_TAG)  # a faulty mesh is tried again next time
            save(mesh)
            rep.count("imported")
