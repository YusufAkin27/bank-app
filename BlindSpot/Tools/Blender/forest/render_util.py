"""Cycles preview settings for foliage scenes (deep alpha stacks, two-sided foliage). Blender renders only: not Unreal screenshots."""
from geo import *

FOLIAGE = ("MI_For_Spruce", "MI_For_Beech", "MI_For_Plants")


def foliage_nodes(names=FOLIAGE, trans=.45, clip=.4):
    """Mimic M_Foliage: masked alpha plus two-sided transmission."""
    for n in names:
        m = bpy.data.materials.get(n)
        if not m or not m.node_tree or not m.node_tree.nodes.get("Principled BSDF"):
            continue
        nt = m.node_tree; N, L = nt.nodes, nt.links; b = N["Principled BSDF"]; out = next(x for x in N if x.type == "OUTPUT_MATERIAL")
        al = b.inputs["Alpha"].links[0].from_socket if b.inputs["Alpha"].is_linked else None
        for l in list(b.inputs["Alpha"].links):
            L.remove(l)
        b.inputs["Alpha"].default_value = 1; b.inputs["Specular IOR Level"].default_value = .35
        tr = N.new("ShaderNodeBsdfTranslucent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = trans
        L.new(b.inputs["Base Color"].links[0].from_socket, tr.inputs[0]); L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); src = mx.outputs[0]
        if al:
            g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = clip; L.new(al, g.inputs[0])
            t = N.new("ShaderNodeBsdfTransparent"); m2 = N.new("ShaderNodeMixShader"); L.new(g.outputs[0], m2.inputs[0]); L.new(t.outputs[0], m2.inputs[1]); L.new(src, m2.inputs[2]); src = m2.outputs[0]
        L.new(src, out.inputs[0])


def exterior_nodes():
    """Preview speed-ups for the window exterior: hundreds of thousands of emissive triangles must not be sampled as lights; rain is plain see-through glow."""
    for n in ("MI_Ext_NightSky", "MI_Ext_RidgeMist", "MI_Hos_WindowGlass", "MI_Hos_GlassHaze", "MI_Ext_RainStreak"):
        m = bpy.data.materials.get(n)
        if m:
            m.cycles.emission_sampling = "NONE"
    m = bpy.data.materials.get("MI_Ext_RainStreak")
    if m:
        nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links; o = N.new("ShaderNodeOutputMaterial"); t = N.new("ShaderNodeBsdfTransparent"); e = N.new("ShaderNodeEmission"); a = N.new("ShaderNodeAddShader"); t.inputs[0].default_value = (.94, .94, .94, 1); e.inputs[0].default_value = (.45, .65, 1, 1); e.inputs[1].default_value = .012; L.new(t.outputs[0], a.inputs[0]); L.new(e.outputs[0], a.inputs[1]); L.new(a.outputs[0], o.inputs[0])


def render(path, res=(960, 540), samples=48, exposure=0., look="AgX - Medium High Contrast", bounces=4, threads=2, time_limit=0, grade=True, clamp=3., step=2., denoise=True, tbounce=96, **g):
    s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles
    c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04
    c.use_denoising = denoise; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = bounces; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 2; c.transparent_max_bounces = tbounce; c.volume_bounces = 0
    c.sample_clamp_indirect = clamp; c.sample_clamp_direct = 0; c.caustics_reflective = c.caustics_refractive = False; c.time_limit = time_limit
    c.use_light_tree = True
    s.render.threads_mode = "FIXED"; s.render.threads = threads; s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"; s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = look
    except TypeError:
        s.view_settings.look = "None"
    s.view_settings.exposure = exposure; s.render.filepath = path
    import time
    t = time.time(); bpy.ops.render.render(write_still=True)
    if grade:
        bs._grade(path, g.get("vignette", .35), g.get("grain", .015), g.get("sat", .9))
    print(f"RENDER {path} {time.time()-t:.0f}s", flush=True)
