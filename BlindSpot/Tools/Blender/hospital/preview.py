"""Render previews from layout cameras. preview.py <Map> <CamId> <out.png> [samples] [--ref REF.png cmp.png] [--exp N] [--fog D] [--w W] [--flash]
Threads and noise level through BS_THREADS and BS_NOISE. --flash adds the player's flashlight at the camera."""
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, "..", "common"), os.path.join(H, "..", "forest")]
import bslib as bs

bs.PHOTO = .02          # physical light scale, see bslib.light_energy
FLASH_SCALE = 52        # what the component uses at EV100 4.7-5.2 (core 4938 cd, spill 520 cd)
FOGCOL = (.86, .92, 1.0)


def scene(mp, cam, fog=0.0, tex_limit=4096, variants=("Ward_Before", "Previs"), world=(.006, .008, .012), flash=False, state="Normal", **kw):
    """Assemble a map as seen by one of its cameras. state = an entry of the layout's "states"."""
    bs.reset()
    bs.TEX_LIMIT = tex_limit
    d = bs.load_layout(mp, variants=variants, **kw)
    try:                                    # exterior by the forest agent: preview shaders and sampling hints
        import render_util as ru
        ru.exterior_nodes()
        ru.foliage_nodes(("MI_Ext_LeafWet", "MI_Ext_PlantsNight"))
    except Exception as ex:
        print("exterior helpers:", ex)
    st = d.get("states", {}).get(state, {})
    flash = flash or st.get("flashlight", False)
    ob = bs.bpy.data.objects
    if st.get("circuits_off"):
        off = [e["id"] for e in d["lights"] if e.get("circuit") in st["circuits_off"]] + [e["id"] for e in d["actors"] if e.get("props", {}).get("Circuit") in st["circuits_off"]]
        dead = {k for k, v in bs.load_manifests()[1].items() if v.get("circuit") in st["circuits_off"]}
        for o in list(ob):
            if o.type == 'LIGHT' and any(o.name.startswith(i) for i in off):
                bs.bpy.data.objects.remove(o)
        for m in bs.bpy.data.materials:
            if m.name in dead and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        n.inputs["Emission Strength"].default_value = 0
                        for l in list(n.inputs["Emission Strength"].links):
                            m.node_tree.links.remove(l)
                    elif n.type == 'EMISSION':
                        n.inputs["Strength"].default_value = 0
    if st.get("lightning"):
        w = next(e for e in d["actors"] if e["class"] == "BSWeatherController")
        bs.add_light("directional", bs.ue_matrix((2000, -900, 600), (-41, 78, 0)), w["props"]["LightningLux"], (.80, .90, 1.0), "Lightning", radius=0, unit="lux")
    if st.get("witness"):
        for o in ob:
            if o.name.startswith("Previs_Witness"):
                x, y, z, a = st["witness"]
                o.matrix_world = bs.ue_matrix((x, y, z), (0, a, 0))
    c = next(c for c in d["cameras"] if c["id"] == cam)
    bs.camera_ue(c["loc"], c["rot"], fov=c["fov"])
    bs.world(world, 1)
    if flash:                               # as BSFlashlight: held low on the right, warm-white bulb, hot core and soft spill
        M = bs.ue_matrix(c["loc"], c["rot"]) @ bs.ue_matrix((26, 15, -17), (2, -2, 0))
        for n, cd, i, o in (("Core", 95, 4, 15), ("Spill", 10, 12, 40)):        # numbers of UBSFlashlightComponent x the beam multiplier this map needs
            bs.add_light("spot", M, cd * FLASH_SCALE, bs.kelvin(4300), "Flash_" + n, inner=i, outer=o, radius=.012, unit="cd")
    for e in d["lights"]:                   # "specular": 0 = fill light that must not show up as a panel in wet floors
        if e.get("specular", 1) == 0 and e["id"] in bs.bpy.data.objects:
            bs.bpy.data.objects[e["id"]].visible_glossy = False
    if fog:
        # moon shafts: Unreal computes them in a coarse froxel grid at the light's volumetric strength, which gives weak soft beams. Same here:
        # the sharp moon lights surfaces only, a wide weak twin lights the haze only.
        vol = {e["id"]: e.get("volumetric", 1) for e in d["lights"]}
        for o in [o for o in bs.bpy.context.scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']:
            o.visible_volume_scatter = False
            t = o.copy()
            t.data = o.data.copy()
            t.data.angle, t.data.energy = .16, o.data.energy * vol.get(o.name, .2)
            t.visible_volume_scatter = True
            t.visible_diffuse = t.visible_glossy = t.visible_transmission = t.visible_camera = False
            bs.bpy.context.scene.collection.objects.link(t)
        # thin haze everywhere, thicker towards the far end (in Unreal: height fog with a start distance does the same)
        bs.fog_box((1, 1, 1), (3230, 359, 309), fog, FOGCOL, .45)
        bs.fog_box((3230, 1, 1), (4316, 359, 309), fog * 30, FOGCOL, .3)
    return d


def shot(mp, cam, out, samples=32, exposure=0, fog=0.0, res=(960, 540), **kw):
    scene(mp, cam, fog, **kw)
    return bs.render(out, res, samples, exposure, bounces=8, threads=int(os.environ.get("BS_THREADS", 2)), clamp=6, noise=float(os.environ.get("BS_NOISE", .03)), transparent=64, bracket=(-.5, .5) if os.environ.get("BS_BRACKET") else ())


if __name__ == "__main__":
    a = sys.argv[1:]
    g = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    shot(a[0], a[1], a[2], int(a[3]) if len(a) > 3 and a[3].isdigit() else 32, g("--exp", 0.0), g("--fog", 0.0), res=(g("--w", 960), round(g("--w", 960) * .5625)), flash="--flash" in a, state=g("--state", "Normal"))
    if "--ref" in a:
        i = a.index("--ref")
        bs.compare(os.path.join(bs.ART, "References", a[i + 1]), a[2], a[i + 2])
