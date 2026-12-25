"""Saves the assembled corridor as KorNokta/Blender/V05/Koridor_V05.blend (all cameras, relative texture paths, 3840x2160 GPU settings) and reopens it
to prove that nothing is missing. save_blend.py [out.blend] | --check [file.blend]
In Blender on the owner's PC: choose a camera (Ctrl Numpad 0), F12."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "common"))
import bpy
OUT = os.path.abspath(os.path.join(H, "..", "..", "..", "KorNokta", "Blender", "V05", "Koridor_V05.blend"))


def check(p):
    bpy.ops.wm.open_mainfile(filepath=p)
    bad, ab, n = [], [], 0
    for i in bpy.data.images:
        if i.source != 'FILE' or not i.users:
            continue
        n += 1
        if not i.filepath.startswith("//"):
            ab.append(i.filepath)
        if not os.path.exists(bpy.path.abspath(i.filepath)):
            bad.append(i.filepath)
    s = bpy.context.scene
    cams = sorted(o.name for o in s.objects if o.type == 'CAMERA')
    nomat = [o.name for o in s.objects if o.type == 'MESH' and (not o.data.materials or any(m is None for m in o.data.materials))]
    print(f"{os.path.basename(p)}: {os.path.getsize(p) / 1e6:.0f} MB, {len(s.objects)} objects, {n} images, missing {bad}, absolute paths {ab}, objects without material {nomat[:8]}, cameras {cams}")
    return not bad and not ab and s.camera


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--check":
        sys.exit(0 if check(os.path.abspath(a[1]) if len(a) > 1 else OUT) else 1)
    import bslib as bs, preview
    p = os.path.abspath(a[0]) if a else OUT
    d = preview.scene("L_Hospital", "Cam_REF1", fog=.0014, tex_limit=1 << 20)
    s = bpy.context.scene
    main = s.camera
    main.name = "Cam_REF1"
    for c in d["cameras"]:
        if c["id"] != "Cam_REF1":
            bs.camera_ue(c["loc"], c["rot"], fov=c["fov"])
            s.camera.name = c["id"]
    s.camera = main
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.use_denoising, c.device = 512, True, .01, True, 'GPU'
    c.max_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 10, 64, 6
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 3840, 2160, 100
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = 'AgX', 'AgX - Medium High Contrast', .3
    bpy.data.orphans_purge(do_recursive=True)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    s.name = "Koridor_V05"
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, relative_remap=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    sys.exit(0 if check(p) else 1)
