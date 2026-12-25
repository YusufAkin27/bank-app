"""Checks on the built maps: missing assets, floating props, light load, navigation, required ids, map check."""
from bs_common import HAS_CPP, console, enum, exists, guard, map_path, subsystem, unreal
from bs_maps import GEN

CONTACT = 3.0        # cm a resting object may hover
MAX_SHADOWED = 4     # shadow-casting local lights that may overlap at one light
MAX_LIGHTS = 60


def trace(world, a, b, ignore):
    """Hit distance along a->b or None."""
    h = unreal.SystemLibrary.line_trace_single(world, a, b, enum("TraceTypeQuery", "TRACE_TYPE_QUERY1"), True, ignore, enum("DrawDebugTrace", "NONE"), True)
    if h is None:
        return None
    t = h.to_tuple()
    if not t[0] and not t[1]:
        return None
    return (t[4] - a).length() if hasattr(t[4], "length") else None


def assets(src, rep):
    for n in list(src.meshes) + list(src.materials) + list(src.texture_files()):
        if not exists(src.asset_path(n)):
            rep.error(f"asset {src.asset_path(n)} does not exist")
    for c, i in src.audio.items():
        for f in i["files"]:
            if not exists(f"/Game/BlindSpot/{f[:-4]}"):
                rep.error(f"sound {f} was not imported")
    for t in src.tables:
        if not exists(f"/Game/BlindSpot/Data/{t}"):
            rep.error(f"data table {t} does not exist")


def floating(world, name, actors, rep):
    """A placed mesh must touch something below, above or beside it."""
    n = 0  # the first 30 are listed
    for a in actors:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c, e = a.get_actor_bounds(False)
        if max(e.x, e.y, e.z) > 400 or min(e.x, e.y, e.z) < .05 or str(a.get_folder_path()).startswith("Meshes/Env"):
            continue
        best = None
        for d in (unreal.Vector(0, 0, -1), unreal.Vector(0, 0, 1), unreal.Vector(1, 0, 0), unreal.Vector(-1, 0, 0), unreal.Vector(0, 1, 0), unreal.Vector(0, -1, 0)):
            half = abs(d.x) * e.x + abs(d.y) * e.y + abs(d.z) * e.z
            for ox, oy in ((0, 0), (.7, .7), (-.7, -.7), (.7, -.7), (-.7, .7)):
                o = unreal.Vector(c.x + ox * e.x * (d.x == 0), c.y + oy * e.y * (d.y == 0), c.z)
                r = trace(world, o, o + d * (half + 100), [a])
                if r is not None:
                    best = min(best, r - half) if best is not None else r - half
            if best is not None and best <= CONTACT:
                break
        if best is None or best > CONTACT:
            n += 1
            if n > 30:
                continue
            rep.warn(f"{name}.{a.get_actor_label()}: floats, nearest surface {'more than 100' if best is None else round(best, 1)} cm away")
    rep.count("floating props", n)


def lights(name, actors, rep):
    ls = []
    for a in actors:
        for c in a.get_components_by_class(unreal.LocalLightComponent):
            if c.get_editor_property("cast_shadows") and not a.get_actor_label().startswith("Preview_"):  # those are off until a key is pressed
                ls.append((a.get_actor_label(), c.get_world_location(), c.get_editor_property("attenuation_radius")))
    rep.info(f"{name}: {len(ls)} shadow-casting local lights")
    if len(ls) > MAX_LIGHTS:
        rep.warn(f"{name}: {len(ls)} shadow-casting lights, aim for {MAX_LIGHTS}")
    for la, pa, ra in ls:
        over = [lb for lb, pb, rb in ls if lb != la and (pa - pb).length() < rb]
        if len(over) > MAX_SHADOWED:
            rep.warn(f"{name}.{la}: lit by {len(over)} further shadow lights: {', '.join(over[:6])}")


def navigation(world, src, name, actors, rep):
    if not any(v["type"] == "nav" for v in src.layouts[name].get("volumes", [])):
        return
    ext, bad = unreal.Vector(60, 60, 150), []
    for a in actors:
        if type(a).__name__ in ("BSPatrolPoint", "PlayerStart"):
            # VERIFY-UE58: returns the point, or None when there is no navmesh.
            if unreal.NavigationSystemV1.project_point_to_navigation(world, a.get_actor_location(), None, None, ext) is None:
                bad.append(a.get_actor_label())
    if bad:
        rep.error(f"{name}: no navigation at {', '.join(bad[:20])}{' ...' if len(bad) > 20 else ''}")
    else:
        rep.count("maps with navigation")


def run(src, rep):
    if not HAS_CPP:
        rep.info("content-only preview: actors are stand-ins, navigation is not built")
    assets(src, rep)
    for name, L in src.layouts.items():
        with guard(rep, f"{name} validation"):
            if not exists(map_path(name)):
                rep.error(f"{name}: map does not exist")
                continue
            subsystem("LevelEditorSubsystem").load_level(map_path(name))
            world = subsystem("UnrealEditorSubsystem").get_editor_world()
            actors = [a for a in subsystem("EditorActorSubsystem").get_all_level_actors() if a and a.actor_has_tag(GEN)]
            labels = {str(t) for a in actors for t in a.tags}
            want = {e["id"] for s in ("meshes", "lights", "decals", "cameras") + (("actors", "volumes") if HAS_CPP else ()) for e in L.get(s, [])}
            if want - labels:
                rep.error(f"{name}: {len(want - labels)} entries were not placed: {', '.join(sorted(want - labels)[:15])}")
            if HAS_CPP:
                lost = src.missing(name, labels)
                if lost:
                    rep.warn(f"{name}: {len(lost)} entries of REQUIREMENTS.md are missing: {', '.join(lost)}")
            for a in actors:
                if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.get_editor_property("static_mesh") is None:
                    rep.error(f"{name}.{a.get_actor_label()}: mesh is empty")
            with guard(rep, f"{name} floating props"):
                floating(world, name, actors, rep)
            with guard(rep, f"{name} lights"):
                lights(name, actors, rep)
            with guard(rep, f"{name} navigation"):
                if HAS_CPP:
                    navigation(world, src, name, actors, rep)
            console("MAP CHECK DONTDISPLAYDIALOG")  # results go to the log as MapCheck: lines
            rep.count("maps")

