"""Physical materials, parameter collections, master materials from bs_masters.py and all material instances."""
import json
import hashlib
import re

import bs_masters
from bs_common import (HAS_CPP, P_INST, P_MASTER, P_MAT, P_PHYS, P_TEX_DEF, SURFACES, Progress, create_asset, enum, exists, get_prop, guard, load, mark,
                       save, set_prop, unreal, up_to_date)

BUILDER = 6  # raise when the graph builder changes


def mel():
    return unreal.MaterialEditingLibrary


# ---------------------------------------------------------------- physical materials and collections
FRICTION = {"Default": (.7, .1, 1.2), "Concrete": (.8, .1, 2.3), "Tile": (.5, .15, 2.2), "Wood": (.6, .25, .7), "Metal": (.45, .25, 7.8), "Water": (.2, .0, 1.0),
            "Mud": (.9, .0, 1.6), "Glass": (.35, .2, 2.5), "Fabric": (.95, .02, .3), "Dirt": (.9, .02, 1.5)}


def physical(rep):
    for i, s in enumerate(SURFACES):
        with guard(rep, f"PM_{s}"):
            pm = create_asset(f"PM_{s}", P_PHYS, unreal.PhysicalMaterial, unreal.PhysicalMaterialFactoryNew())
            f, r, d = FRICTION[s]
            set_prop(pm, enum("PhysicalSurface", "SURFACE_TYPE_DEFAULT" if i == 0 else f"SURFACE_TYPE{i}", "SurfaceType_Default" if i == 0 else f"SurfaceType{i}"),
                     "SurfaceType", rep=rep)
            set_prop(pm, f, "Friction")
            set_prop(pm, r, "Restitution")
            set_prop(pm, d, "Density")
            save(pm)
            rep.count("physical")


def collection(name, data, rep):
    """Keeps existing parameters (their ids are referenced by materials) and adds missing ones."""
    mpc = create_asset(name, P_MAT, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    for prop, cls, items, conv in (("ScalarParameters", unreal.CollectionScalarParameter, data["scalars"], float),
                                   ("VectorParameters", unreal.CollectionVectorParameter, data["vectors"], lambda v: unreal.LinearColor(*v))):
        arr = list(get_prop(mpc, prop))
        have = {str(p.get_editor_property("parameter_name")) for p in arr}
        for k, v in items.items():
            if k not in have:
                p = cls()
                p.set_editor_property("parameter_name", k)
                p.set_editor_property("default_value", conv(v))
                arr.append(p)
        if len(arr) != len(have):
            # VERIFY-UE58: parameter ids must come out unique; compared below.
            set_prop(mpc, arr, prop, rep=rep)
            ids = [str(p.get_editor_property("id")) for p in get_prop(mpc, prop)] if hasattr(cls, "id") else []
            if len(set(ids)) != len(ids):
                rep.error(f"{name}: duplicate parameter ids, open the asset once and save it")
    save(mpc)
    rep.count("collections")
    return mpc


# ---------------------------------------------------------------- graph
SAMPLER = {"Color": "SAMPLERTYPE_COLOR", "Normal": "SAMPLERTYPE_NORMAL", "Masks": "SAMPLERTYPE_MASKS"}
SHADING = {"UNLIT": "MSM_UNLIT", "DEFAULT_LIT": "MSM_DEFAULT_LIT", "SUBSURFACE": "MSM_SUBSURFACE", "TWO_SIDED_FOLIAGE": "MSM_TWO_SIDED_FOLIAGE", "SINGLE_LAYER_WATER": "MSM_SINGLE_LAYER_WATER"}


class Graph:
    """Builds one master. Nodes are created on demand and keyed by the name used in the HLSL."""

    def __init__(self, mat, spec, mpc):
        self.mat, self.spec, self.mpc = mat, spec, mpc
        self.nodes, self.row = {}, 0
        self.types = bs_masters.symbols(spec)

    def make(self, cls, x=-1400, **props):
        self.row += 1
        n = mel().create_material_expression(self.mat, getattr(unreal, "MaterialExpression" + cls), x, self.row * 90 - 900)
        if n is None:
            raise RuntimeError(f"cannot create {cls}")
        for k, v in props.items():
            if not set_prop(n, v, k):
                raise RuntimeError(f"{cls}.{k} cannot be set")
        return n

    def link(self, a, out, b, pin):
        if not mel().connect_material_expressions(a, out, b, pin):
            raise RuntimeError(f"link {type(a).__name__}[{out}] -> {type(b).__name__}[{pin}] failed")

    def source(self, name, vertex=False):
        """(node, output pin) of an HLSL symbol."""
        key = name + ("@v" if vertex and name in ("WP", "CamD") else "")
        if key not in self.nodes:
            self.nodes[key] = self._create(name, vertex)
        return self.nodes[key]

    def _create(self, name, vertex):
        s = self.spec
        if name in s["scalars"]:
            return self.make("ScalarParameter", ParameterName=name, DefaultValue=float(s["scalars"][name]), Group=group_of(name)), ""
        if name in s["vectors"]:
            v = tuple(s["vectors"][name]) + (1.0,)
            p = self.make("VectorParameter", ParameterName=name, DefaultValue=unreal.LinearColor(*v[:4]), Group="Colour")
            a = self.make("AppendVector")  # RGBA as one float4
            self.link(p, "", a, "A")
            self.link(p, "A", a, "B")
            return a, ""
        for w in list(bs_masters.WEATHER["scalars"]) + list(bs_masters.WEATHER["vectors"]):
            if name == bs_masters.weather_symbol(w):
                return self.make("CollectionParameter", Collection=self.mpc, ParameterName=w), ""
        if name == "UV":
            return self.make("TextureCoordinate"), ""
        if name == "WP":
            n = self.make("WorldPosition")
            if vertex:
                set_prop(n, enum("WorldPositionIncludedOffsets", "WPT_EXCLUDE_ALL_SHADER_OFFSETS"), "WorldPositionShaderOffset")
            return n, ""
        if name == "VN":
            return self.make("VertexNormalWS"), ""
        if name == "VC":
            v, a = self.make("VertexColor"), self.make("AppendVector")
            self.link(v, "", a, "A")
            self.link(v, "A", a, "B")
            return a, ""
        if name == "T":
            return self.make("Time"), ""
        if name == "CamV":
            return self.make("CameraVectorWS"), ""
        if name == "PIR":
            return self.make("PerInstanceRandom"), ""
        if name == "EyeA":
            return self.make("EyeAdaptation"), ""
        if name == "LP":
            return self.make("PreSkinnedPosition"), ""
        if name == "CamD":
            wp, _ = self.source("WP", vertex)
            cam = self.make("CameraPositionWS")
            return self.custom("CamD", "float", "return length(P - C);", {"P": (wp, ""), "C": (cam, "")}), ""
        raise KeyError(name)

    def custom(self, name, typ, code, inputs):
        n = self.make("Custom", x=-500, Code=code, Description=name,
                      OutputType=enum("CustomMaterialOutputType", {"float": "CMOT_FLOAT1", "float2": "CMOT_FLOAT2", "float3": "CMOT_FLOAT3", "float4": "CMOT_FLOAT4"}[typ]))
        pins = []
        for k in inputs:
            i = unreal.CustomInput()
            i.set_editor_property("input_name", k)
            pins.append(i)
        n.set_editor_property("inputs", pins)
        for k, (a, out) in inputs.items():
            self.link(a, out, n, k)
        return n

    def build(self):
        for node in self.spec["nodes"]:
            if node[0] == "sample":
                _, var, tex, uv = node
                default, kind = self.spec["textures"][tex]
                t = load(f"{P_TEX_DEF}/{default}")
                if t is None:
                    raise RuntimeError(f"{default} is missing, run the textures step first")
                n = self.make("TextureSampleParameter2D", x=-900, ParameterName=tex, Texture=t, SamplerType=enum("MaterialSamplerType", SAMPLER[kind]), Group="Textures")
                set_prop(n, enum("SamplerSourceMode", "SSM_WRAP_WORLD_GROUP_SETTINGS"), "SamplerSource")
                self.link(*self.nodes[uv], n, "UVs")
                if kind == "Normal":
                    self.nodes[var] = (n, "")
                else:
                    a = self.make("AppendVector", x=-700)
                    self.link(n, "", a, "A")
                    self.link(n, "A", a, "B")
                    self.nodes[var] = (a, "")
                self.types[var] = "float4"
                continue
            name, typ, code = node
            vertex = name == "wpo"
            used = [k for k in self.types if re.search(rf"(?<![\w.]){k}\b", code)]
            ins = {}
            for k in used:
                ins[k] = self.nodes[k] if k in self.nodes and not (vertex and k in ("WP", "CamD")) else self.source(k, vertex)
            self.nodes[name] = (self.custom(name, typ, code, ins), "")
            self.types[name] = typ
        for pin, var in self.spec["out"].items():
            if not mel().connect_material_property(*self.nodes[var], enum("MaterialProperty", "MP_" + pin)):
                raise RuntimeError(f"material output {pin} rejected {var}")
        if "water" in self.spec:
            w = self.make("SingleLayerWaterMaterialOutput", x=-100)
            for pin, var in self.spec["water"].items():
                self.link(*self.nodes[var], w, pin)


def group_of(name):
    for g, keys in (("UV", ("Tiling",)), ("Wetness", ("Wet", "Puddle", "Dry", "Rain", "Ripple", "Water")), ("Vertex colour", ("Vertex",)), ("Emissive", ("Emissive", "HotCore")),
                    ("Wind", ("Wind", "Sway", "Cloth")), ("Variation", ("Macro", "Dirt", "Hue", "Variation")), ("Detail", ("Detail", "Pore"))):
        if name.startswith(keys):
            return g
    return "Surface"


def set_usage(mat, u):
    """VERIFY-UE58: the library function has had two names; the flag itself is the fallback."""
    e = enum("MaterialUsage", "MATUSAGE_" + u)
    for f in ("set_material_usage", "set_base_material_usage"):
        if hasattr(mel(), f):
            getattr(mel(), f)(mat, e)
            return
    if not set_prop(mat, True, "used_with_" + u.lower()):
        raise RuntimeError("usage flag cannot be set")


def master_folder(spec):
    return P_MASTER if spec.get("folder") is None else P_MAT


def master(name, spec, mpc, rep):
    digest = hashlib.sha1(json.dumps([BUILDER, spec, bs_masters.WEATHER], sort_keys=True).encode()).hexdigest()
    path = f"{master_folder(spec)}/{name}"
    if up_to_date(path, digest):
        rep.count("masters unchanged")
        return
    mat = create_asset(name, master_folder(spec), unreal.Material, unreal.MaterialFactoryNew())
    mel().delete_all_material_expressions(mat)
    set_prop(mat, enum("MaterialDomain", "MD_" + spec.get("domain", "SURFACE")), "MaterialDomain", rep=rep)
    set_prop(mat, enum("BlendMode", "BLEND_" + spec["blend"]), "BlendMode", rep=rep)
    set_prop(mat, enum("MaterialShadingModel", SHADING[spec["shading"]]), "ShadingModel", rep=rep)
    set_prop(mat, bool(spec.get("two_sided")), "TwoSided", "two_sided", rep=rep)
    set_prop(mat, not spec.get("world_normal"), "bTangentSpaceNormal", rep=rep)
    if "clip" in spec:
        set_prop(mat, spec["clip"], "OpacityMaskClipValue", rep=rep)
    if spec.get("translucency"):
        set_prop(mat, enum("TranslucencyLightingMode", "TLM_" + spec["translucency"], "TLM_SURFACE_PER_PIXEL_LIGHTING"), "TranslucencyLightingMode", rep=rep)
    if "REFRACTION" in spec["out"]:
        # VERIFY-UE58: refraction by index of refraction; the property was renamed in 5.x.
        set_prop(mat, enum("RefractionMode", "RM_INDEX_OF_REFRACTION"), "RefractionMethod", "RefractionMode", rep=rep)
    if spec.get("ssr"):
        set_prop(mat, True, "bScreenSpaceReflections", rep=rep)
    for u in spec["usage"]:
        with guard(rep, f"{name} usage {u}"):
            set_usage(mat, u)
    Graph(mat, spec, mpc).build()
    mel().layout_material_expressions(mat)
    mel().recompile_material(mat)
    # VERIFY-UE58: statistics are zero when the shader did not compile.
    with guard(rep, f"{name} statistics"):
        st = mel().get_statistics(mat)
        n = st.get_editor_property("num_pixel_shader_instructions")
        rep.info(f"{name}: {n} pixel instructions, {st.get_editor_property('num_samplers')} samplers")
        if n == 0:
            rep.warn(f"{name}: no shader statistics; check the material in the editor for compile errors")
    mark(mat, digest)
    save(mat)
    rep.count("masters built")


# ---------------------------------------------------------------- instances
def instance(name, info, src, rep):
    spec = bs_masters.MASTERS[info["master"]]
    digest = hashlib.sha1(json.dumps([BUILDER, info, sorted(spec["scalars"])], sort_keys=True).encode()).hexdigest()
    path = f"{P_INST}/{name}"
    if up_to_date(path, digest):
        rep.count("instances unchanged")
        return
    parent = load(f"{master_folder(spec)}/{info['master']}")
    if parent is None:
        raise RuntimeError(f"{info['master']} is missing")
    mi = create_asset(name, P_INST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel().clear_all_material_instance_parameters(mi)
    mel().set_material_instance_parent(mi, parent)
    tex, sc = info.get("textures", {}), dict(info.get("scalars", {}))
    if "UseORM" in spec["scalars"]:
        sc.setdefault("UseORM", 1.0 if "ORM" in tex else 0.0)
    if "UseBC" in spec["scalars"]:
        sc.setdefault("UseBC", 1.0 if "BC" in tex else 0.0)
    if "E" in tex:
        sc.setdefault("EmissiveStrength", 1.0)
    for k, t in tex.items():
        if k not in spec["textures"]:
            continue
        p = src.asset_path(t) if exists(src.asset_path(t) or "") else f"{P_TEX_DEF}/{t}"
        a = load(p)
        if a is None:
            rep.error(f"{name}: texture {t} was not imported")
        elif not mel().set_material_instance_texture_parameter_value(mi, k, a):
            rep.error(f"{name}: texture parameter {k} rejected")
    for k, v in sc.items():
        if k in spec["scalars"] and not mel().set_material_instance_scalar_parameter_value(mi, k, float(v)):
            rep.error(f"{name}: scalar {k} rejected")
    for k, v in info.get("vectors", {}).items():
        if k in spec["vectors"] and not mel().set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*(list(v) + [1.0])[:4])):
            rep.error(f"{name}: vector {k} rejected")
    o = get_prop(mi, "BasePropertyOverrides")
    if sc.get("Masked"):
        set_prop(o, True, "bOverride_BlendMode", "override_blend_mode", rep=rep)
        set_prop(o, enum("BlendMode", "BLEND_MASKED"), "BlendMode", rep=rep)
    if "OpacityMaskClip" in sc:
        set_prop(o, True, "bOverride_OpacityMaskClipValue", "override_opacity_mask_clip_value", rep=rep)
        set_prop(o, float(sc["OpacityMaskClip"]), "OpacityMaskClipValue", rep=rep)
    if "TwoSided" in sc:
        set_prop(o, True, "bOverride_TwoSided", "override_two_sided", rep=rep)
        set_prop(o, bool(sc["TwoSided"]), "TwoSided", "two_sided", rep=rep)
    set_prop(mi, o, "BasePropertyOverrides", rep=rep)
    pm = load(f"{P_PHYS}/PM_{info.get('surface', 'Default')}")
    if pm:
        set_prop(mi, pm, "PhysMaterial", rep=rep)
    mel().update_material_instance(mi)
    mark(mi, digest)
    save(mi)
    rep.count("instances built")


def run(src, rep):
    if not HAS_CPP:  # the preview has no weather controller that drives the collection
        bs_masters.WEATHER["scalars"].update(RainIntensity=0.85, WindStrength=0.7, WindGust=0.35, Wetness=0.8)
    physical(rep)
    mpc = None
    with guard(rep, "MPC_Weather"):
        mpc = collection("MPC_Weather", bs_masters.WEATHER, rep)
    with guard(rep, "MPC_BlindSpot"):
        collection("MPC_BlindSpot", bs_masters.GAME, rep)
    if mpc is None:
        return
    for name, spec in Progress(bs_masters.MASTERS.items(), "Master materials"):
        with guard(rep, name):
            master(name, spec, mpc, rep)
    for name, info in Progress(src.materials.items(), "Material instances"):
        with guard(rep, name):
            instance(name, info, src, rep)
