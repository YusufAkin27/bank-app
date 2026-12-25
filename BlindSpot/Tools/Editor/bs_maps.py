"""SourceArt/Layouts/*.json -> .umap. A rebuild removes only actors tagged BS.Generated, so hand-placed additions survive."""
import math
import random
import re
from collections import defaultdict

from bs_common import (GAME, HAS_CPP, P_AUDIO, P_INST, Progress, console, create_asset, eal, enum, exists, get_prop, guard, has_prop, load, map_path, save, set_prop, snake, subsystem, unreal)
from bs_source import LAYOUT_CLASS_ALIASES, PROP_ALIASES
import bs_states

GEN = "BS.Generated"
ISM_MIN, ISM_CELL = 6, 3000.0
KEEP_SINGLE = ("HT_", "Mark_", "Speaker_", "Tree_Fallen", "Light_", "Door_", "Car")  # looked up by id at runtime


def vec(v, d=(0, 0, 0)):
    return unreal.Vector(*[float(x) for x in (v or d)])


def rot(r):
    p, y, ro = (list(r or (0, 0, 0)) + [0, 0, 0])[:3]
    return unreal.Rotator(pitch=float(p), yaw=float(y), roll=float(ro))


def axes(r):
    """Unit axes of a rotator (pitch, yaw, roll), the rows of the engine's rotation matrix."""
    (sp, cp), (sy, cy), (sr, cr) = [(math.sin(math.radians(a)), math.cos(math.radians(a))) for a in (list(r or ()) + [0, 0, 0])[:3]]
    return [(cp * cy, cp * sy, sp), (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp), (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)]


def attach(e, loc, r=(0, 0, 0)):
    """World loc and rot of a part given in the local frame of layout entry `e`."""
    A = axes(e.get("rot"))

    def turn(v):
        return [sum(v[i] * A[i][k] for i in range(3)) for k in range(3)]

    X, Y, Z = (turn(v) for v in axes(r))
    yaw = math.atan2(X[1], X[0])
    side = (-math.sin(yaw), math.cos(yaw), 0)
    rot_ = [math.atan2(X[2], math.hypot(X[0], X[1])), yaw, math.atan2(sum(a * b for a, b in zip(Z, side)), sum(a * b for a, b in zip(Y, side)))]
    return {"loc": [a + b for a, b in zip(e["loc"], turn(loc))], "rot": [math.degrees(v) for v in rot_]}


class Builder:
    def __init__(self, name, layout, src, rep):
        self.name, self.L, self.src, self.rep = name, layout, src, rep
        self.eas = subsystem("EditorActorSubsystem")

    # ------------------------------------------------------------ helpers
    def spawn(self, cls_or_asset, e, folder):
        f = self.eas.spawn_actor_from_class if isinstance(cls_or_asset, type) or isinstance(cls_or_asset, unreal.Class) else self.eas.spawn_actor_from_object
        a = f(cls_or_asset, vec(e.get("loc")), rot(e.get("rot")))
        if a is None:
            raise RuntimeError("spawn failed")
        a.set_actor_label(e["id"], mark_dirty=False)
        a.set_folder_path(folder)
        tags = [GEN, e["id"], *e.get("tags", [])]
        if e.get("variant"):
            tags += [f"Variant.{e['variant']}", f"Variant:{e['variant']}"]
        a.set_editor_property("tags", list(dict.fromkeys(tags)))
        self.rep.count(folder.split("/")[0])
        return a

    @staticmethod
    def is_target(e):
        """Horror events move or hide everything whose id or tag starts with HT_."""
        return any(str(t).startswith("HT_") for t in (e["id"], *e.get("tags", [])))

    def asset(self, name, who):
        p = self.src.asset_path(name)
        a = load(p) if p else None
        if a is None:
            self.rep.error(f"{self.name}.{who}: asset {name} ({p}) is missing")
        return a

    def convert(self, v, typ, who):
        """JSON value -> Python value for the C++ type string found in the header."""
        typ = typ.replace(" ", "")
        m = re.fullmatch(r"TArray<(.+)>", typ)
        if m:
            return [self.convert(x, m[1], who) for x in v]
        m = re.fullmatch(r"TMap<([^,]+),(.+)>", typ)
        if m:
            return {self.convert(k, m[1], who): self.convert(x, m[2], who) for k, x in v.items()}
        if re.match(r"(TSoftClassPtr|TSubclassOf)<", typ):
            return unreal.load_class(None, v if v.startswith("/") else f"/Script/BlindSpot.{v}")
        if re.match(r"T(Soft)?ObjectPtr<", typ) or typ.endswith("*"):
            return self.asset(v, who) if v and v != "None" else None
        m = re.fullmatch(r"(?:TEnumAsByte<)?E(\w+)>?", typ)
        if m:
            return enum(m[1], snake(v).upper(), v.upper())
        if typ in ("FName", "FString"):
            return "None" if v is None and typ == "FName" else str(v)
        if typ == "FText":
            return unreal.Text(v)
        if typ == "FVector":
            return vec(v)
        if typ == "FVector2D":
            return unreal.Vector2D(*v)
        if typ == "FRotator":
            return rot(v)
        if typ == "FLinearColor":
            return unreal.LinearColor(*(list(v) + [1.0])[:4])
        if typ == "bool":
            return bool(v)
        if typ in ("int32", "uint8"):
            return int(v)
        if typ in ("float", "double"):
            return float(v)
        m = re.fullmatch(r"F(\w+)", typ)
        if m and m[1] in self.src.cpp["structs"]:
            s = getattr(unreal, m[1])()
            fields = self.src.cpp["structs"][m[1]]["props"]
            for k, x in v.items():
                set_prop(s, self.convert(x, fields[k]["type"], who), k, rep=self.rep)
            return s
        return v

    # ------------------------------------------------------------ sections
    def open(self):
        path = map_path(self.name)
        les = subsystem("LevelEditorSubsystem")
        if exists(path):
            if not les.load_level(path):
                raise RuntimeError(f"cannot open {path}")
            old = [a for a in self.eas.get_all_level_actors() if a and a.actor_has_tag(GEN)]
            if old:
                self.eas.destroy_actors(old)
            self.rep.info(f"{self.name}: rebuilding, {len(old)} generated actors removed")
        elif not les.new_level(path):
            raise RuntimeError(f"cannot create {path}")

    def meshes(self):
        groups, single = defaultdict(list), []
        self.needed = set(self.src.required.get(self.name, {}).get("ids", {}))
        for e in self.L.get("meshes", []):
            fixed = e["id"] not in self.needed and not (e.get("movable") or e.get("physics") or e.get("cast_shadow") is False or e.get("variant") or e.get("tags")) and not e["id"].startswith(KEEP_SINGLE)
            if fixed:
                groups[e["asset"], math.floor(e["loc"][0] / ISM_CELL), math.floor(e["loc"][1] / ISM_CELL)].append(e)
            else:
                single.append(e)
        for k, items in list(groups.items()):
            if len(items) < ISM_MIN or not self.instanced(k, items):
                single += items
        for e in Progress(single, f"{self.name} meshes"):
            with guard(self.rep, f"{self.name}.{e['id']}"):
                mesh = self.asset(e["asset"], e["id"])
                if mesh is None:
                    continue
                a = self.spawn(mesh, e, f"Meshes/{self.src.meshes[e['asset']].get('category', 'Props')}")
                a.set_actor_scale3d(vec(e.get("scale"), (1, 1, 1)))
                c = a.static_mesh_component
                self.mesh_component(c, e["asset"])
                if e.get("cast_shadow") is False:
                    c.set_cast_shadow(False)
                self.glow_tag(a, e["asset"], e)
                if e.get("movable") or e.get("physics") or e.get("variant") or self.is_target(e):
                    c.set_mobility(enum("ComponentMobility", "MOVABLE"))
                if e.get("physics"):
                    c.set_collision_profile_name("PhysicsActor")
                    c.set_simulate_physics(True)

    def glow_tag(self, a, asset, e):
        """Lamp housings go dark with the light next to them (preview)."""
        if HAS_CPP or not bs_states.glows(asset) or "Emergency" in str(e.get("props", {}).get("Circuit")):
            return
        near = [x for x in self.L.get("lights", []) if x.get("loc") and math.dist(x["loc"], e["loc"]) < 60]
        if not near or any(bs_states.on_mains(x) for x in near):
            a.set_editor_property("tags", [*a.get_editor_property("tags"), bs_states.GLOW])

    def mesh_component(self, c, asset):
        info = self.src.meshes[asset]
        if info["collision"] == "none":
            c.set_collision_profile_name("NoCollision")
        masters = {self.src.materials.get(s, {}).get("master") for s in info.get("slots", [])}
        if "M_Foliage" in masters:  # wind beyond 50 m only costs shadow cache
            set_prop(c, 5000, "WorldPositionOffsetDisableDistance", rep=self.rep)
        if masters and masters <= {"M_Glass", "M_Water", "M_Decal"}:
            c.set_cast_shadow(False)

    def instanced(self, key, items):
        """One actor with an instanced component for repeated fixed meshes. False = could not, spawn them one by one."""
        asset, cx, cy = key
        mesh = load(self.src.asset_path(asset) or "")
        if mesh is None:
            return False
        try:
            self.mesh_component(self.instances(f"ISM_{asset}_{cx}_{cy}", mesh, items), asset)
            self.rep.count("instances", len(items))
            return True
        except Exception as ex:
            self.rep.warn(f"instancing not available, placing single actors ({type(ex).__name__}: {ex})")
            return False

    def instances(self, label, mesh, items):
        """VERIFY-UE58: component creation on a placed actor from Python."""
        # The group carries the ids of its members, so a lookup by id never comes back empty.
        a = self.spawn(unreal.Actor, {"id": label, "loc": [0, 0, 0], "tags": [e["id"] for e in items if "id" in e]}, "Instanced")
        try:
            sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
            lib = unreal.SubobjectDataBlueprintFunctionLibrary
            root = sds.k2_gather_subobject_data_for_instance(a)[0]
            h, why = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.InstancedStaticMeshComponent))
            c = lib.get_object(sds.k2_find_subobject_data_from_handle(h))
            if c is None:
                raise RuntimeError(f"component not created: {why}")
            c.set_static_mesh(mesh)
            c.set_mobility(enum("ComponentMobility", "STATIC"))
            c.add_instances([unreal.Transform(location=vec(e["loc"]), rotation=rot(e.get("rot")), scale=vec(e.get("scale"), (1, 1, 1))) for e in items], False, True)
            if c.get_instance_count() != len(items):
                raise RuntimeError(f"{c.get_instance_count()} of {len(items)} instances")
            return c
        except Exception:
            self.eas.destroy_actor(a)
            raise

    LIGHTS = {"spot": "SpotLight", "point": "PointLight", "rect": "RectLight", "directional": "DirectionalLight", "sky": "SkyLight"}

    def lights(self):
        outdoor = any(e["type"] == "sky" for e in self.L.get("lights", []))
        for e in self.L.get("lights", []):
            with guard(self.rep, f"{self.name}.{e['id']}"):
                self.light(e, outdoor)
        if outdoor:
            with guard(self.rep, f"{self.name} sky"):
                self.spawn(unreal.SkyAtmosphere, {"id": "BS_SkyAtmosphere"}, "Atmosphere")

    def light(self, e, outdoor):
        t = e["type"]
        tag = f"Circuit.{e['circuit']}" if e.get("circuit") else None
        if tag and tag not in (e.get("tags") or []):  # UBSLightingStateSubsystem finds plain lights by this tag
            e = {**e, "tags": [*(e.get("tags") or []), tag]}
        if not HAS_CPP and bs_states.on_mains(e):  # switched off by the PowerCut state of the preview
            e = {**e, "tags": [*e.get("tags", []), bs_states.MAINS, f"{bs_states.BASE}{e.get('intensity', 0)}"]}
        a = self.spawn(getattr(unreal, self.LIGHTS[t]), e, "Lights")
        c = get_prop(a, "LightComponent")
        c.set_mobility(enum("ComponentMobility", "MOVABLE"))

        def p(v, *names):
            set_prop(c, v, *names, rep=self.rep)

        p(bool(e.get("shadows", True)), "CastShadows", "cast_shadows")
        p(float(e.get("volumetric", 1)), "VolumetricScatteringIntensity")
        if t == "sky":
            p(float(e.get("intensity", 1)), "Intensity")
            p(True, "bRealTimeCapture")
            c.set_light_color(unreal.LinearColor(*e.get("color", [1, 1, 1])))
            return
        if t != "directional":  # the unit must be set before the value
            p(enum("LightUnits", "CANDELAS" if e.get("unit") == "cd" else "LUMENS"), "IntensityUnits")
            p(float(e.get("radius") or 800), "AttenuationRadius")
        p(float(e.get("intensity", 0)), "Intensity")
        p(True, "bUseTemperature")
        p(float(e.get("temperature", 6500)), "Temperature")
        c.set_light_color(unreal.LinearColor(*e.get("color", [1, 1, 1])), False)
        if t == "spot":
            p(float(e.get("inner", 20)), "InnerConeAngle")
            p(float(e.get("outer", 45)), "OuterConeAngle")
        if t in ("spot", "point"):
            p(float(e.get("source_radius", 1.5)), "SourceRadius")
            p(float(e.get("source_length", 0)), "SourceLength")
        if t == "rect":
            p(float(e.get("width", 64)), "SourceWidth")
            p(float(e.get("height", 64)), "SourceHeight")
            p(float(e.get("barn_door_length", 0)), "BarnDoorLength")
        if t == "directional":
            # Penumbra width = distance to the mullion x source angle in radians: 0.53 degrees is the real moon, 1-3 degrees reads as thin haze.
            p(float(e.get("source_angle", 0.53)), "LightSourceAngle")
            p(float(e.get("soft_source_angle", 0)), "LightSourceSoftAngle")
            p(outdoor, "bAtmosphereSunLight")
            p(True, "bCastVolumetricShadow", "cast_volumetric_shadow")
            self.rep.info(f"{self.name}: moon {e.get('intensity')} lux, source angle {e.get('source_angle', 0.53)} degrees")

    def decals(self):
        for i, e in enumerate(self.L.get("decals", [])):
            with guard(self.rep, f"{self.name}.{e['id']}"):
                mi = load(f"{P_INST}/{e['material']}")
                if mi is None:
                    self.rep.error(f"{self.name}.{e['id']}: {e['material']} is missing")
                    continue
                a = self.spawn(unreal.DecalActor, e, "Decals")
                c = get_prop(a, "Decal")
                c.set_decal_material(mi)
                set_prop(c, vec(e.get("size"), (10, 100, 100)), "DecalSize", rep=self.rep)
                set_prop(c, int(e.get("sort", i % 50)), "SortOrder", rep=self.rep)
                if e.get("movable") or e.get("variant") or self.is_target(e):
                    c.set_mobility(enum("ComponentMobility", "MOVABLE"))

    def actors(self):
        for e in Progress(self.L.get("actors", []), f"{self.name} actors"):
            with guard(self.rep, f"{self.name}.{e['id']}"):
                cname = LAYOUT_CLASS_ALIASES.get(e["class"], e["class"])
                if not HAS_CPP:
                    self.stand_in(e)
                    continue
                cls = getattr(unreal, cname, None) if not cname.startswith("BS") else unreal.load_class(None, f"/Script/BlindSpot.{cname}")
                if cls is None:
                    self.rep.error(f"{self.name}.{e['id']}: class {cname} does not exist; was the C++ module compiled?")
                    continue
                a = self.spawn(cls, e, f"Actors/{e['class']}")
                a.set_actor_scale3d(vec(e.get("scale"), (1, 1, 1)))
                props = self.src.class_props(cname)
                for k, v in e.get("props", {}).items():
                    k2 = PROP_ALIASES.get((cname, k), k)
                    typ = props.get(k2, {}).get("type")
                    if typ is None:
                        self.rep.error(f"{self.name}.{e['id']}: {cname} has no property {k}")
                    elif not set_prop(a, self.convert(v, typ, e["id"]), k2):
                        self.rep.error(f"{self.name}.{e['id']}: {cname}.{k} = {v!r} was rejected")
                if "PersistentId" in props and "PersistentId" not in e.get("props", {}):
                    set_prop(a, e["id"], "PersistentId", rep=self.rep)
                # Runs OnConstruction with the final values, so meshes appear in the editor.
                self.touch(a)

    def stand_in(self, e):
        """Preview without C++: the visible part of an actor as plain meshes and lights. Same placement as the C++ classes."""
        p, c, k = e.get("props", {}), e["class"], self.rep
        if c == "BSPlayerStart":
            return  # preview_start() places the only one
        used = 0

        def mesh(asset, at, suffix="", shadow=True):
            m = self.asset(asset, e["id"])
            if m:
                a = self.spawn(m, {**e, **at, "id": e["id"] + suffix}, f"Actors/{c}")
                a.set_actor_scale3d(vec(e.get("scale"), (1, 1, 1)))
                self.mesh_component(a.static_mesh_component, asset)
                self.glow_tag(a, asset, e)
                if not shadow:
                    a.static_mesh_component.set_cast_shadow(False)
                return a

        here = {"loc": e["loc"], "rot": e.get("rot") or [0, 0, 0]}
        lamp = c in ("BSFluorescentLight", "BSEmergencyLight")
        if c == "BSDoorActor":
            leaf = attach(e, (0, 0, 0), (0, p.get("MaxAngle", 100) if p.get("bStartOpen") else 0, 0))
            for key, at in (("FrameMesh", here), ("LeafMesh", leaf), ("HandleMesh", {**attach(leaf, (p.get("LeafWidth", 100) - 8, 0, 100))})):
                if p.get(key):
                    mesh(p[key], at, "" if key == "FrameMesh" else f"_{key[:-4]}")
                    used += 1
        else:
            for key, v in p.items():
                parts = self.src.meshes.get(v, {}).get("assembly") if key == "Mesh" and isinstance(v, str) else None
                if parts:
                    self.assembly(e, parts, mesh)
                    used += 1
                elif key.endswith("Mesh") and isinstance(v, str) and v in self.src.meshes:
                    mesh(v, here, "" if key == "Mesh" else f"_{key[:-4]}", shadow=not lamp)
                    used += 1
        if lamp:
            info = self.src.meshes.get(p.get("Mesh"), {})
            lo, hi = info.get("min_cm", [-60, -8, -8]), info.get("max_cm", [60, 8, 0])
            mid = [(a + b) / 2 for a, b in zip(lo, hi)]
            light = {"id": e["id"] + "_Light", "tags": [*e.get("tags", []), f"Circuit.{p.get('Circuit', 'Main')}"], "shadows": p.get("bCastShadows", True), "variant": e.get("variant"),
                     "volumetric": p.get("VolumetricScattering", 1.0 if c == "BSFluorescentLight" else 1.5), "color": [1, 1, 1]}
            if c == "BSFluorescentLight" and not p.get("bCaged"):
                light.update(attach(e, (mid[0], mid[1], lo[2] - 1), (-90, 0, 0)), type="rect", intensity=p.get("Lumens", 1800), temperature=p.get("Temperature", 4300),
                             radius=p.get("AttenuationRadius", 1100), height=max((hi[0] - lo[0]) * .94, 4), width=max((hi[1] - lo[1]) * .8, 4))
            else:
                red = c == "BSEmergencyLight" and not p.get("bCaged")
                light.update(attach(e, mid), type="point", intensity=p.get("Lumens", 90), temperature=6500 if red else p.get("BulbTemperature", 2300),
                             color=p.get("LightColor", [1, .045, .02]) if red else [1, 1, 1], radius=p.get("AttenuationRadius", 900), source_radius=3)
            self.light(light, False)
            used += 1
            if p.get("FlickerMode", "Steady") != "Steady":
                k.info("lamps burn steadily in the preview, flicker needs the C++ module")
        k.count("stand-ins" if used else "actors without a visible part")

    def assembly(self, e, parts, mesh):
        """Body and moving parts as separate actors, each part attached to its parent, so that the pivots can be tried in the editor."""
        made = {}
        for n, q in enumerate(parts):
            at = attach({"loc": e["loc"], "rot": e.get("rot") or [0, 0, 0]}, [v * s for v, s in zip(q.get("loc", (0, 0, 0)), e.get("scale") or (1, 1, 1))], q.get("rot", (0, 0, 0)))
            a = mesh(q["asset"], at, f"_{q.get('name', n)}" if n else "")
            if a is None:
                continue
            a.static_mesh_component.set_mobility(enum("ComponentMobility", "MOVABLE"))
            made[q.get("name", q["asset"])] = a
            if n:
                keep = enum("AttachmentRule", "KEEP_WORLD")
                a.attach_to_actor(made.get(q.get("parent")) or next(iter(made.values())), "", keep, keep, keep, False)
        self.rep.count("assembly parts", len(made))

    def touch(self, a):
        t = a.get_actor_transform()
        if hasattr(self.eas, "set_actor_transform"):
            self.eas.set_actor_transform(a, t)
        else:
            a.set_actor_transform(t, False, False)

    def volumes(self):
        for e in self.L.get("volumes", []):
            with guard(self.rep, f"{self.name}.{e['id']}"):
                t, pr = e["type"], e.get("props", {})
                if not HAS_CPP and t in ("area", "nav"):
                    continue
                cls = {"nav": "NavMeshBoundsVolume", "blocking": "BlockingVolume", "reverb": "AudioVolume", "post": "PostProcessVolume"}.get(t)
                a = self.spawn(getattr(unreal, cls) if cls else unreal.load_class(None, "/Script/BlindSpot.BSAreaVolume"), e, "Volumes")
                self.extent(a, e)
                if t == "area":
                    props = self.src.class_props("BSAreaVolume")
                    for k, v in pr.items():
                        if k in props:
                            set_prop(a, self.convert(v, props[k]["type"], e["id"]), k, rep=self.rep)
                if t == "reverb":
                    fx = load(f"{P_AUDIO}/Mix/RV_{pr.get('RoomSize', 'Medium')}")
                    if fx is None:
                        self.rep.error(f"{self.name}.{e['id']}: no reverb for RoomSize {pr.get('RoomSize')}")
                    s = unreal.ReverbSettings()
                    for k, v in dict(bApplyReverb=True, ReverbEffect=fx, Volume=float(pr.get("Volume", .6)), FadeTime=float(pr.get("FadeTime", 1.2))).items():
                        set_prop(s, v, k, rep=self.rep)
                    a.set_reverb_settings(s)
                    a.set_priority(float(pr.get("Priority", 1)))
                if t == "post":
                    self.post_settings(a, {**self.L.get("post", {}), **pr})
                    set_prop(a, float(pr.get("Priority", 1)), "Priority")
                    set_prop(a, float(pr.get("BlendRadius", 100)), "BlendRadius")

    def extent(self, a, e):
        """Half sizes from the layout -> box component, Extent property or brush, then measured."""
        ex = [float(v) for v in e["extent"]]
        box = a.get_component_by_class(unreal.BoxComponent)
        if has_prop(a, "Extent"):
            set_prop(a, vec(ex), "Extent", rep=self.rep)
            self.touch(a)
        elif has_prop(a, "BoxExtent"):
            set_prop(a, vec(ex), "BoxExtent", rep=self.rep)
            self.touch(a)
        elif box:
            box.set_box_extent(vec(ex), True)
        else:
            # The volume factory gives every placed volume a 200 cm cube brush; the actor scale makes it the wanted size.
            a.set_actor_scale3d(unreal.Vector(*[v / 100.0 for v in ex]))
            self.touch(a)
        o = a.get_actor_bounds(False)[1]
        if e["type"] != "area" and any(abs(g - w) > max(2, .03 * w) for g, w in zip((o.x, o.y, o.z), ex)) and not any(e.get("rot") or []):
            self.rep.error(f"{self.name}.{e['id']}: volume measures {[round(o.x), round(o.y), round(o.z)]} instead of {ex}")
            self.rep.manual(f"{self.name}: set the brush of {e['id']} by hand (Details > Brush Settings), half size {ex}")

    # ------------------------------------------------------------ look
    def post_settings(self, vol, p):
        s = get_prop(vol, "Settings")

        def put(v, name, *alt):
            ok = set_prop(s, v, name, *alt, rep=self.rep)
            o = [f"bOverride_{n}" for n in (name, *alt)] + [f"override_{snake(n)}" for n in (name, *alt)]
            if ok and not set_prop(s, True, *o):
                self.rep.warn(f"post process: override switch of {name} not found")

        lo, hi = p.get("exposure_min"), p.get("exposure_max")
        if lo is not None and hi is not None:  # EV100, narrow range: dark stays dark
            put(float(lo), "AutoExposureMinBrightness")
            put(float(hi), "AutoExposureMaxBrightness")
            put(float(p.get("exposure_bias", 0)), "AutoExposureBias")
            put(1.2, "AutoExposureSpeedUp")
            put(.6, "AutoExposureSpeedDown")
        if "vignette" in p:
            put(float(p["vignette"]), "VignetteIntensity")
        if "grain" in p:
            put(float(p["grain"]), "FilmGrainIntensity")
        if "saturation" in p:
            put(unreal.Vector4(1, 1, 1, float(p["saturation"])), "ColorSaturation")
        if "contrast" in p:
            put(unreal.Vector4(1, 1, 1, float(p["contrast"])), "ColorContrast")
        if "tint_shadows" in p:
            put(unreal.Vector4(*p["tint_shadows"], 1), "ColorGainShadows")
        put(float(p.get("bloom", .45)), "BloomIntensity")
        put(enum("DynamicGlobalIlluminationMethod", "LUMEN"), "DynamicGlobalIlluminationMethod")
        put(enum("ReflectionMethod", "LUMEN"), "ReflectionMethod")
        put(float(p.get("reflection_quality", 1.5)), "LumenReflectionQuality")
        set_prop(vol, s, "Settings", rep=self.rep)

    def look(self):
        with guard(self.rep, f"{self.name} post"):
            a = self.spawn(unreal.PostProcessVolume, {"id": "BS_PostGlobal"}, "Atmosphere")
            set_prop(a, True, "bUnbound", rep=self.rep)
            self.post_settings(a, self.L.get("post", {}))
        f = self.L.get("fog")
        if f:
            with guard(self.rep, f"{self.name} fog"):
                a = self.spawn(unreal.ExponentialHeightFog, {"id": "BS_Fog", "loc": f.get("loc", [0, 0, 0])}, "Atmosphere")
                c = get_prop(a, "Component")
                set_prop(c, float(f.get("density", .02)), "FogDensity", rep=self.rep)
                set_prop(c, float(f.get("height_falloff", .2)), "FogHeightFalloff", rep=self.rep)
                # The layout colour is a hue; the light comes from the lamps through volumetric scattering.
                amb = f.get("ambient", .004)
                set_prop(c, unreal.LinearColor(*[x * amb for x in f.get("color", [.4, .45, .5])]), "FogInscatteringLuminance", "FogInscatteringColor", rep=self.rep)
                set_prop(c, bool(f.get("volumetric", True)), "bEnableVolumetricFog", "volumetric_fog", "enable_volumetric_fog", rep=self.rep)
                set_prop(c, float(f.get("anisotropy", .45)), "VolumetricFogScatteringDistribution", rep=self.rep)
                set_prop(c, float(f.get("distance", 6000)), "VolumetricFogDistance", rep=self.rep)
                with guard(self.rep, "fog albedo"):
                    m = max(f.get("color", [1, 1, 1])) or 1
                    set_prop(c, unreal.Color(*[int(255 * x / m) for x in reversed(f.get("color", [1, 1, 1]))], 255), "VolumetricFogAlbedo", rep=self.rep)

    def cameras(self):
        for e in self.L.get("cameras", []):
            with guard(self.rep, f"{self.name}.{e['id']}"):
                a = self.spawn(unreal.CameraActor, e, "Cameras")
                c = get_prop(a, "CameraComponent")
                set_prop(c, float(e.get("fov", 74)), "FieldOfView", rep=self.rep)
                set_prop(c, False, "bConstrainAspectRatio", rep=self.rep)

    def dust(self):
        """Motes: `dust` in the layout, a list of {loc, extent, count}; without it a box in front of the first camera (preview)."""
        boxes = self.L.get("dust")
        if boxes is None and not HAS_CPP and self.L.get("cameras"):
            c = self.L["cameras"][0]
            f = axes([0, c["rot"][1], 0])[0]
            boxes = [{"loc": [c["loc"][0] + f[0] * 650, c["loc"][1] + f[1] * 650, 155], "extent": [130 + abs(f[0]) * 620, 130 + abs(f[1]) * 620, 140], "count": 1800}]
        quad, mi = load("/Engine/BasicShapes/Plane"), load(f"{P_INST}/MI_FX_Dust")
        for n, b in enumerate(boxes or []):
            if quad is None or mi is None:
                raise RuntimeError("dust quad or material is missing")
            rnd = random.Random(n + 1)
            c = self.instances(f"FX_Dust_{n + 1}", quad, [
                {"loc": [b["loc"][k] + rnd.uniform(-1, 1) * b["extent"][k] for k in range(3)], "rot": [rnd.uniform(0, 360) for _ in range(3)],
                 "scale": [rnd.uniform(.0025, .008)] * 3} for _ in range(int(b.get("count", 1000)))])  # the plane is 100 cm wide
            c.set_material(0, mi)
            c.set_cast_shadow(False)
            c.set_collision_profile_name("NoCollision")
            set_prop(c, 1, "NumCustomDataFloats")
            set_prop(c, n + 7, "InstancingRandomSeed", rep=self.rep)

    def preview_start(self):
        """Preview only: one player start and a pawn that walks at eye height (engine DefaultPawn held on a horizontal plane)."""
        cam = (self.L.get("cameras") or [{"loc": [0, 0, 160], "rot": [0, 0, 0]}])[0]
        self.spawn(unreal.PlayerStart, {"id": "Preview_Start", "loc": [*cam["loc"][:2], 164], "rot": [0, cam["rot"][1], 0]}, "Preview")

        def blueprint(name, parent):
            f = unreal.BlueprintFactory()
            f.set_editor_property("parent_class", parent)
            bp = create_asset(name, f"{GAME}/Preview", unreal.Blueprint, f)
            if hasattr(unreal, "BlueprintEditorLibrary"):
                unreal.BlueprintEditorLibrary.compile_blueprint(bp)
            return bp, unreal.get_default_object(bp.generated_class())

        # VERIFY-UE58: component defaults written to the class default object must survive saving.
        bp, d = blueprint("BP_PreviewPawn", unreal.DefaultPawn)
        m = get_prop(d, "MovementComponent")
        for v, k in ((150.0, "MaxSpeed"), (700.0, "Acceleration"), (900.0, "Deceleration"), (True, "bConstrainToPlane"), (unreal.Vector(0, 0, 1), "PlaneConstraintNormal")):
            set_prop(m, v, k, rep=self.rep)
        set_prop(m, enum("PlaneConstraintAxisSetting", "Z"), "PlaneConstraintAxisSetting", rep=self.rep)
        set_prop(get_prop(d, "CollisionComponent"), 24.0, "SphereRadius", rep=self.rep)
        body = get_prop(d, "MeshComponent")
        set_prop(body, False, "bVisible", rep=self.rep)
        set_prop(body, False, "CastShadow", rep=self.rep)
        save(bp)
        gm, g = blueprint("BP_PreviewGameMode", unreal.GameModeBase)
        set_prop(g, bp.generated_class(), "DefaultPawnClass", rep=self.rep)
        save(gm)
        return gm.generated_class()

    def world(self):
        w = subsystem("UnrealEditorSubsystem").get_editor_world()
        ws = w.get_world_settings() if hasattr(w, "get_world_settings") else unreal.GameplayStatics.get_all_actors_of_class(w, unreal.WorldSettings)[0]
        gm = unreal.load_class(None, f"/Script/BlindSpot.{self.L.get('game_mode', 'BSGameMode')}") if HAS_CPP else self.preview_start()
        if gm is None or not set_prop(ws, gm, "DefaultGameMode", rep=self.rep):
            self.rep.error(f"{self.name}: game mode not set")
        set_prop(ws, True, "bForceNoPrecomputedLighting", rep=self.rep)

    def states(self):
        if not HAS_CPP:
            bs_states.build(self)

    def build(self):
        self.open()
        for part in (self.world, self.look, self.meshes, self.lights, self.decals, self.actors, self.volumes, self.cameras, self.dust, self.states):
            with guard(self.rep, f"{self.name} {part.__name__}"):
                part()
        les = subsystem("LevelEditorSubsystem")
        if not les.save_current_level():
            self.rep.error(f"{self.name}: could not be saved")
        if HAS_CPP and any(v["type"] == "nav" for v in self.L.get("volumes", [])):
            with guard(self.rep, f"{self.name} navigation"):
                # Reload first: bounds register with their final size only on load.
                les.load_level(map_path(self.name))
                console("RebuildNavigation")
                les.save_current_level()


def run(src, rep):
    if not src.layouts:
        rep.error("no layouts in SourceArt/Layouts")
    for name, L in src.layouts.items():
        with guard(rep, name):
            rep.info(f"building {name}")
            Builder(name, L, src, rep).build()
            rep.count("maps")
    eal().save_directory("/Game/BlindSpot/Maps", only_if_is_dirty=True, recursive=True)
