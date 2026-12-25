"""Player previews from the game parts (Blender renders, not Unreal). usage: preview_player.py fp|body [texture folder]"""
import sys
from look import *
from step13_ply_export import join, isbody, isarms, ply_rig, bones, MATS, JH, JT
from rig import *
TX = sys.argv[2] if len(sys.argv) > 2 else TEX_OUT; TN = ["Jacket", "Lower", "Gear", "Hands"]
def mats(): return [pbr(m, "T_Ply_" + t, TX, .10 if t == "Hands" else 0) for m, t in zip(MATS, TN)]
def curl(P, c, amt, thumb=.4):
    al = norm(JH["middle_01_" + c] - JH["hand_" + c]); lat = norm(JH["index_01_" + c] - JH["pinky_01_" + c]); pal = np.cross(al, lat); pal *= -np.sign(pal[0]) * (1 if c == "l" else -1); ax = np.cross(al, pal)
    for f in ("index", "middle", "ring", "pinky"):
        for k, w in ((1, .9), (2, 1.2), (3, .7)): b = "%s_0%d_%s" % (f, k, c); M = P.R[b]; P.turn(b, M @ axis_rot(ax, amt * w) @ M.T)
    for k in (1, 2, 3): b = "thumb_0%d_%s" % (k, c); M = P.R[b]; P.turn(b, M @ axis_rot(norm(al * .6 + pal * .4), (-1 if c == "l" else 1) * amt * thumb * (1 if k > 1 else .4)) @ M.T)
def aim_hand(P, c, fwd, palm):
    b = "hand_" + c; al = norm(JH["middle_01_" + c] - JH[b]); lat = norm(JH["index_01_" + c] - JH["pinky_01_" + c]); pal = np.cross(al, lat); pal *= -np.sign(pal[0]) * (1 if c == "l" else -1); pal = norm(pal - al * (pal @ al)); fwd = norm(np.array(fwd, float)); palm = np.array(palm, float); palm = norm(palm - fwd * (palm @ fwd)); P.set_rot(b, np.stack([fwd, palm, np.cross(fwd, palm)], 1) @ np.stack([al, pal, np.cross(al, pal)], 1).T)
def grip(P, barrel, r=.0165):
    """right hand closed round a torch barrel (preview stand-in; the game uses the flashlight component's mesh). Returns barrel centre"""
    c = "r"; H = "hand_r"; lat = norm(P.X["index_01_r"] - P.X["pinky_01_r"]); al = norm(P.X["middle_01_r"] - P.X[H]); pal = norm(np.cross(al, lat)); dn = norm(P.X["middle_03_r"] - P.X["middle_01_r"]); pal *= np.sign(pal @ dn) or 1
    o = P.X["middle_01_r"] - al * .010 + pal * (r + .013); b = norm(np.asarray(barrel, float))
    for f in ("index", "middle", "ring", "pinky"):
        for k, tgt in ((1, 62), (2, 78), (3, 42)):
            n = "%s_0%d_r" % (f, k); ax = np.cross(al, pal); P.turn(n, ax, tgt * {"index": .92, "middle": 1, "ring": 1.03, "pinky": 1.08}[f])
    for k, a1, a2 in ((1, 34, 8), (2, 22, 0), (3, 26, 0)):
        n = "thumb_0%d_r" % k; P.turn(n, np.cross(al, pal), a1); P.turn(n, pal, a2) if a2 else None
    return o, b
def torch(o, b, r=.0165):
    """plain black torch: only a preview prop"""
    prof = [(-.095, .0), (-.095, r * .98), (-.088, r), (.070, r), (.082, r * 1.10), (.100, r * 1.62), (.128, r * 1.70), (.132, r * 1.62), (.130, r * 1.45), (.118, 0)]; x = norm(np.cross(b, [0, 0, 1.])); y = np.cross(b, x); a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    V = np.concatenate([o + b * d + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * q for d, q in prof]); F = np.array([[i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j] for i in range(len(prof) - 1) for j in range(40)]); m = clay("torch", (.014, .014, .015), .34); m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = .8; ob = obj("torch", V, F, m); ob.modifiers.new("b", "BEVEL").width = .0012; return ob
if __name__ == "__main__":
    s = reset(); g = ply_rig()
    if sys.argv[1] == "fp":
        V, T, U, m, W, _ = join(isarms); P = g.pose(); W2 = W
        for sd, c, goal, fw, pm, cu in ((1, "l", (.17, -.42, 1.36), (-.25, -1, .30), (-.8, 0, -.6), 22), (-1, "r", (-.205, -.40, 1.335), (.62, -.58, .30), (.45, .15, -.80), 0)): P.limb("upperarm_" + c, "lowerarm_" + c, "hand_" + c, np.array(goal), np.array([.55 * sd, .3, -1.])); aim_hand(P, c, fw, pm); curl(P, c, cu) if cu else torch(*grip(P, (.07, -1, .0)))
        world((.05, .06, .075), .6); V = g.skin(P, V, W2, bones); mm = np.searchsorted(sorted(set(m.tolist())), m); M = mats(); textured("arms", V, T, U, mm, [M[k] for k in sorted(set(m.tolist()))]); area((-.9, .1, 2.3), (0, -.5, 1.35), 16, .25, (1, .95, .86)); area((1.3, -1.2, 2.0), (0, -.45, 1.35), 12, .5, (.65, .8, 1)); bk = clay("bk", (.05, .055, .055), .8); obj("wall", [[-6, -3, -1], [6, -3, -1], [6, -3, 6], [-6, -3, 6]], [[0, 1, 2, 3]], bk, False)
        cam((0, -.04, 1.60), (0, -.62, 1.31), 24); render(PRE_OUT + "/character_player_arms_fp.png", 960, 540, 48)
        c = P.X["hand_l"]; cam(c + [-.10, .22, .24], c + [-.02, -.09, 0], 50); render(PRE_OUT + "/character_player_hand.png", 960, 540, 48)
        c = P.X["hand_r"]; cam(c + [.16, .24, .22], c + [.03, -.07, -.01], 50); render(cache("hand_r.png"), 960, 540, 48); strip([PRE_OUT + "/character_player_hand.png", cache("hand_r.png")], PRE_OUT + "/character_player_hand.png")
    else:
        V, T, U, m, W, _ = join(isbody); world((.10, .10, .105), .6); textured("body", V, T, U, m, mats()); H = np.load(cache("ply_head.npz")) if os.path.exists(cache("ply_head.npz")) else None
        if H is not None: textured("head", H["V"], H["T"], H["U"], H["mat"], [pbr("h", "T_Ply_Head", TX, .10), pbr("e", "T_Ply_Eye", TX), pbr("hr", "T_Ply_Hair", TX)])
        area((-1.8, -2.8, 3.0), (0, 0, 1.2), 110, .8, (1, .97, .93)); area((2.4, 2.4, 2.8), (0, 0, 1.2), 120, .8, (.85, .92, 1)); area((-2.4, 2.2, 2.4), (0, 0, 1.2), 70, .8); bk = clay("bk", (.10, .10, .102), .9); bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(bk); ps = []
        for i, (e, t, f) in enumerate([((0, -6, 1.05), (0, 0, .92), 92), ((0, 6, 1.05), (0, 0, .92), 92), ((-.55, -1.5, 1.62), (0, 0, 1.50), 62)]): cam(e, t, f); p = cache("pb_%d.png" % i); render(p, 460, 941, 32); ps.append(p)
        strip(ps, cache("pb.png")); from PIL import Image; A = Image.open(REPO + "/SourceArt/References/REF7_aras.png").convert("RGB").crop((800, 0, 1672, 941)); B = Image.open(cache("pb.png")); o = Image.new("RGB", (872 + B.size[0], 941)); o.paste(A, (0, 0)); o.paste(B, (872, 0)); o.save(PRE_OUT + "/character_compare_ref7.png")
