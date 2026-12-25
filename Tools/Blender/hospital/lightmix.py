"""Tune the lights without re-rendering: one Cycles render with a light group per lamp, mixed offline.
lightmix.py render <Map> <Cam> <cache.exr> [samples]     lightmix.py mix <cache.exr> <out.png> exposure [group=gain[,r,g,b]] ..."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))

GROUPS = (("Moon", "Moon"), ("Light_WindowSky", "Sky"), ("Light_Ward_01", "Tube"), ("Light_Ward_02", "Pool"), ("Light_CorridorEnd", "Red"), ("Light_207_Lamp", "Lamp"), ("Light_207", "Room"))


def render(mp, cam, out, samples):
    import bpy, bslib as bs
    bs.PHOTO = .02
    bs.reset()
    bs.TEX_LIMIT = 4096
    d = bs.load_layout(mp, variants=("Ward_Before", "Previs"))
    c = next(c for c in d["cameras"] if c["id"] == cam)
    bs.camera_ue(c["loc"], c["rot"], fov=c["fov"])
    bs.world((.006, .008, .012))
    vl = bpy.context.view_layer
    for g in sorted({g for _, g in GROUPS}) + ["Emit"]:
        vl.lightgroups.add(name=g)
    bpy.context.scene.world.lightgroup = "Sky"
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.lightgroup = next((g for p, g in GROUPS if o.name.startswith(p)), "Emit")
        elif o.type == 'MESH':
            o.lightgroup = "Emit"
    s = bpy.context.scene
    real = s.render.image_settings
    # reuse bslib's sampling setup, but keep linear layers
    fmt = {}
    _r = bpy.ops.render.render
    s.render.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(real, "media_type") else real.media_type
    s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    c = s.cycles
    s.render.engine, c.device, c.samples, c.use_denoising = 'CYCLES', 'CPU', samples, False
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 6, 4, 4, 12, 4
    c.caustics_reflective = c.caustics_refractive = False
    s.render.threads_mode, s.render.threads = 'FIXED', 3
    s.render.resolution_x, s.render.resolution_y = 640, 360
    s.render.filepath = out
    _r(write_still=True)


def load(p):
    import OpenEXR
    f = OpenEXR.File(p)
    out = {}
    for part in f.parts:
        for n, ch in part.channels.items():
            if "Combined_" in n:
                out[n.split("Combined_")[1].split(".")[0]] = np.asarray(ch.pixels)[..., :3].astype("f4")
    return out


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "render":
        render(a[2], a[3], a[4], int(a[5]) if len(a) > 5 else 24)
    else:
        import bpy
        L = load(a[2])
        im = 0
        for k, v in L.items():
            g = next((x.split("=")[1] for x in a[5:] if x.split("=")[0] == k), "1")
            g = [float(x) for x in g.split(",")]
            print(k, "mean", float(v.mean()), "gain", g)
            im = im + v * g[0] * np.array(g[1:] or [1, 1, 1], "f4")
        h, w = im.shape[:2]
        b = bpy.data.images.new("m", w, h, float_buffer=True)
        b.pixels = np.dstack([im[::-1], np.ones((h, w), "f4")]).ravel()
        s = bpy.context.scene
        s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = 'AgX', 'AgX - Medium High Contrast', float(a[4])
        s.render.image_settings.file_format = 'PNG'
        b.save_render(a[3], scene=s)
