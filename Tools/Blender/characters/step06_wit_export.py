"""TANIK step 6: SK_Witness, SM_Witness_Silhouette, A_Wit_*.fbx and the manifest entries.
usage: step06_wit_export.py [mesh|silhouette|anims|all]"""
import sys, json
from wit_anim import *
OUT = os.path.join(REPO, "SourceArt/Meshes/Characters"); MAN = os.path.join(REPO, "SourceArt/Manifests"); os.makedirs(OUT, exist_ok=True)

def manifest(name, update):
    """merge into one of my manifest files, keeping the other entries"""
    p = os.path.join(MAN, name + ".json"); d = json.load(open(p)) if os.path.exists(p) else {}
    for k, v in update.items(): d[k] = {**d.get(k, {}), **v}
    json.dump(d, open(p + ".tmp", "w"), indent=1, ensure_ascii=False, sort_keys=True); os.replace(p + ".tmp", p)

def bounds(V): a = (V.max(0) - V.min(0)) * 100; return [round(float(x), 1) for x in a]
def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True)

def mesh(rig, W, wb, L):
    fresh(); ao = build_armature(rig); o = make_mesh("SK_Witness", L["V"], L["T"], L["U"], L["mat"], ["MI_Wit_Skin", "MI_Wit_Cloth"], W, wb, ao)
    fbx(OUT + "/SK_Witness.fbx", [ao, o]); v = L["V"]
    manifest("meshes_characters", {"SK_Witness": dict(file="Meshes/Characters/SK_Witness.fbx", type="skeletal", folder="Witness", category="Characters", skeleton="SK_Witness", bounds_cm=bounds(v), height_cm=round(float(v[:, 2].max() * 100), 1),
        nanite=False, collision="none", slots=["MI_Wit_Skin", "MI_Wit_Cloth"], physics=False, mass_kg=0, status="final", triangles=int(len(L["T"])), bones=len(rig.order), facing="+Y in UE component space (mesh yaw -90)")})
    print("SK_Witness", len(L["T"]), "tris", len(rig.order), "bones", bounds(v))

def silhouette(rig, W, wb, L):
    """REF1 far end: stooped, arms hanging away from the body, weight on one leg. Static, decimated."""
    w = Wit(rig, L["V"], W, wb); d = with_(IDLE, bend=15, comp=.55, side=4, neck=6, headp=4, headr=9, heady=-6, px=.02, pz=-.035, prz=5, clu_r=-8, clf_l=4, clf_r=6, sw_l=9, sw_r=13, out_l=5, out_r=4, el_l=11, el_r=17, curl_l=22, curl_r=28, spread_l=8, spread_r=6, fy_l=-.05, fy_r=.05, fx_l=.02, fx_r=.03, fyaw_l=9, fyaw_r=14)
    P = [w.build(d)] * 2; bake_tunic(rig, P, False); V = rig.skin(P[0], L["V"], W, wb); V[:, 2] -= V[:, 2].min()
    fresh(); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = .01
    me = bpy.data.meshes.new("SM_Witness_Silhouette"); me.from_pydata((V * CM).tolist(), [], L["T"].tolist())
    for m in ("MI_Wit_Skin", "MI_Wit_Cloth"): me.materials.append(bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", L["mat"].astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(L["T"]), bool)); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", L["U"].ravel()); me.update()
    o = bpy.data.objects.new("SM_Witness_Silhouette", me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = 14200 / len(L["T"]); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d"); n = len(o.data.polygons)
    bpy.ops.export_scene.fbx(filepath=OUT + "/SM_Witness_Silhouette.fbx", use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", axis_forward="Y", axis_up="Z", object_types={"MESH"}, mesh_smooth_type="FACE", bake_anim=False, path_mode="STRIP")
    co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3) / CM
    manifest("meshes_characters", {"SM_Witness_Silhouette": dict(file="Meshes/Characters/SM_Witness_Silhouette.fbx", folder="Witness", category="Characters", bounds_cm=bounds(co), nanite=False, collision="none", slots=["MI_Wit_Skin", "MI_Wit_Cloth"], physics=False, mass_kg=0, status="final", triangles=n)})
    print("SM_Witness_Silhouette", n, "tris", bounds(co))

def materials():
    tx = lambda n, *k: {q: "T_Wit_%s_%s" % (n, q) for q in ("BC", "N", "ORM") + k}
    manifest("materials_characters", {
        # veins are painted in BC; M only adds the engine-side tint, wet film and scattering mask
        "MI_Wit_Skin": dict(master="M_Skin", textures=tx("Skin", "M"), scalars=dict(Tiling=1, UseORM=1, RoughnessScale=1, NormalStrength=1, VeinStrength=.15, PoreStrength=.2, SkinWet=.35), vectors=dict(Tint=[1, 1, 1]), surface="Tile"),
        "MI_Wit_Cloth": dict(master="M_Cloth", textures=tx("Cloth"), scalars=dict(Tiling=1, UseORM=1, RoughnessScale=1, NormalStrength=1), vectors=dict(Tint=[1, 1, 1]), surface="Tile")})

def anims(rig, W, wb, L):
    w = Wit(rig, L["V"], W, wb); A = {}
    for name in CLIPS:
        P, ov = make(name, rig, w); fresh(); ao = build_armature(rig); key_action(ao, rig, name, P); fbx("%s/%s.fbx" % (OUT, name), [ao], anim=True)
        A[name] = dict(file="Meshes/Characters/%s.fbx" % name, seconds=round((len(P) - 1) / FPS, 4), loop=CLIPS[name][1], speed_cm_s=CLIPS[name][2], fps=FPS); print(name, len(P), "frames, leg reach", round(ov, 3))
    manifest("meshes_characters", {"SK_Witness": dict(animations=A)})

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"; a = load_rig()
    for k, f in (("mesh", mesh), ("silhouette", silhouette), ("anims", anims)):
        if what in (k, "all"): f(*a)
    materials()
