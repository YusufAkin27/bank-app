"""Textured Cycles look-dev helpers for the characters (Blender renders, not Unreal screenshots)."""
from preview import *
def pbr(name, tex, folder, sss=0., bump=1.):
    """Principled material reading BC / DirectX N / ORM the way the engine masters do"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; p = nt.nodes["Principled BSDF"]
    def img(s, cs): n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load("%s/%s_%s.png" % (folder, tex, s), check_existing=True); n.image.colorspace_settings.name = cs; return n
    L.new(img("BC", "sRGB").outputs[0], p.inputs["Base Color"]); s = nt.nodes.new("ShaderNodeSeparateColor"); L.new(img("ORM", "Non-Color").outputs[0], s.inputs[0]); L.new(s.outputs[1], p.inputs["Roughness"]); L.new(s.outputs[2], p.inputs["Metallic"])
    a = nt.nodes.new("ShaderNodeSeparateColor"); L.new(img("N", "Non-Color").outputs[0], a.inputs[0]); inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L.new(a.outputs[1], inv.inputs[1])
    c = nt.nodes.new("ShaderNodeCombineColor"); L.new(a.outputs[0], c.inputs[0]); L.new(inv.outputs[0], c.inputs[1]); L.new(a.outputs[2], c.inputs[2]); n = nt.nodes.new("ShaderNodeNormalMap"); n.inputs[0].default_value = bump; L.new(c.outputs[0], n.inputs[1]); L.new(n.outputs[0], p.inputs["Normal"])
    if sss: p.inputs["Subsurface Weight"].default_value = sss; p.inputs["Subsurface Radius"].default_value = (.012, .006, .004); p.inputs["Subsurface Scale"].default_value = 1.
    return m
def textured(name, V, T, U, mat, mats):
    o = obj(name, V, T, None, True, U); [o.data.materials.append(m) for m in mats]; o.data.polygons.foreach_set("material_index", np.asarray(mat, np.int32)); return o
def witness(V=None, folder=TEX_OUT):
    L = np.load(cache("wit_low.npz")); return textured("wit", L["V"] if V is None else V, L["T"], L["U"], L["mat"], [pbr("MI_Wit_Skin", "T_Wit_Skin", folder, .18), pbr("MI_Wit_Cloth", "T_Wit_Cloth", folder)])
