"""Hand look-dev render from the game mesh and its textures. usage: look_hand.py <texture folder> <out.png> [R|L] [spp] [w]"""
from plib import *
def pbr(name, tex, folder, sss=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; p = nt.nodes["Principled BSDF"]
    def img(s, cs): n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load("%s/%s_%s.png" % (folder, tex, s), check_existing=True); n.image.colorspace_settings.name = cs; n.interpolation = "Cubic"; return n
    bc = img("BC", "sRGB"); L.new(bc.outputs[0], p.inputs["Base Color"]); s = nt.nodes.new("ShaderNodeSeparateColor"); L.new(img("ORM", "Non-Color").outputs[0], s.inputs[0]); L.new(s.outputs[1], p.inputs["Roughness"]); L.new(s.outputs[2], p.inputs["Metallic"])
    a = nt.nodes.new("ShaderNodeSeparateColor"); L.new(img("N", "Non-Color").outputs[0], a.inputs[0]); inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L.new(a.outputs[1], inv.inputs[1])
    c = nt.nodes.new("ShaderNodeCombineColor"); L.new(a.outputs[0], c.inputs[0]); L.new(inv.outputs[0], c.inputs[1]); L.new(a.outputs[2], c.inputs[2]); n = nt.nodes.new("ShaderNodeNormalMap"); n.uv_map = "UVMap"; L.new(c.outputs[0], n.inputs[1]); L.new(n.outputs[0], p.inputs["Normal"])
    if sss: p.subsurface_method = "RANDOM_WALK"; p.inputs["Subsurface Weight"].default_value = sss; p.inputs["Subsurface Radius"].default_value = (1., .36, .17); p.inputs["Subsurface Scale"].default_value = .0042; p.inputs["IOR"].default_value = 1.42
    return m
def hand_obj(folder, side="R", mat=None):
    G = np.load(cache("hand_game.npz")); V, N = G[side + "_V"], G[side + "_N"]; T, U = G[side + "_T"], G[side + "_U"]
    if side == "L": V, N, T, U = V * [-1, 1, 1], N * [-1, 1, 1], T[:, ::-1], U[:, ::-1]
    return mobj("hand" + side, V, T, mat or pbr("MI_Ply_Skin", "T_Ply_Hands", folder, .35), U, normals=N)
if __name__ == "__main__":
    fo, out = sys.argv[1:3]; sd = sys.argv[3] if len(sys.argv) > 3 else "R"; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 32; w = int(sys.argv[5]) if len(sys.argv) > 5 else 620
    scene((.16, .165, .175)); hand_obj(fo, sd); s = 1 if sd == "R" else -1; area((-.35 * s, .28, .40), (0, .08, 0), 5.5, .16, (1, .97, .93)); area((.5 * s, -.05, .25), (.0, .08, 0), 2.2, .35, (.75, .86, 1)); area((-.3 * s, .15, -.45), (0, .08, 0), 4.0, .22); ps = []
    for i, (e, t, up, ln) in enumerate([((.0, .075, .60), (.0, .075, 0), (0, 1, 0), 78), ((.0, .075, -.60), (.0, .075, 0), (0, 1, 0), 78), ((-.17, .25, .16), (-.008, .115, -.012), (0, 0, 1), 72), ((.02, .30, .16), (.0, .155, -.028), (0, 0, 1), 95)]):
        cam((e[0] * s, e[1], e[2]), (t[0] * s, t[1], t[2]), ln, up); p = WORK + "/lh_%d.png" % i; render(p, w, int(w * 1.05), spp); ps.append(p)
    strip(ps, out, 2)
