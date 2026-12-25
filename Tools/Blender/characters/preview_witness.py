"""Witness previews from the exported data: contact sheet of all clips, three-quarter view, face close-up. usage: preview_witness.py sheet|views"""
import sys
from look import *
from wit_anim import *
from PIL import Image, ImageDraw
rig, W, wb, L = load_rig(); w = Wit(rig, L["V"], W, wb); s = reset(); s.cycles.max_bounces = 3; what = sys.argv[1]
fl = clay("f", (.055, .057, .06), .35); bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(fl); o = witness()
def pose(P): o.data.vertices.foreach_set("co", rig.skin(P, L["V"], W, wb).ravel()); o.data.update()
if what == "sheet":
    world((.10, .115, .13), .8); area((-2.5, -3, 4), (0, 0, 1.2), 300, 1., (1, .95, .88)); area((3, 2, 3), (0, 0, 1.2), 260, 1., (.7, .85, 1)); N = 6; CW, CH = 270, 300; S = Image.new("RGB", (N * CW, len(CLIPS) * CH)); D = ImageDraw.Draw(S); cam((-4.0, -2.7, 1.30), (0, -.15, 1.05), 45)
    for r, name in enumerate(CLIPS):
        P, _ = make(name, rig, w); lp = CLIPS[name][1]
        for i in range(N):
            f = int(round(i * (len(P) - 1) / (N if lp else N - 1))); f = {"A_Wit_Attack": [0, 9, 14, 18, 22, 36], "A_Wit_InspectLocker": [0, 18, 34, 47, 69, 96]}.get(name, [f] * N)[i]; pose(P[f]); p = cache("sheet.png"); render(p, CW, CH, 10); S.paste(Image.open(p).convert("RGB"), (i * CW, r * CH)); D.text((i * CW + 6, r * CH + CH - 16), "%s  %.2f s" % (name, f / FPS), fill=(200, 200, 200))
        S.save(PRE_OUT + "/character_witness_anim_sheet.png")
else:
    world((.02, .025, .035), .5); area((-2.2, -2.2, 2.9), (0, 0, 1.5), 80, .5, (.75, .86, 1)); area((2.0, 1.8, 2.5), (0, 0, 1.4), 90, .6, (1, .55, .35)); bk = clay("bk", (.05, .055, .055), .8); obj("wall", [[-6, 3, -1], [6, 3, -1], [6, 3, 6], [-6, 3, 6]], [[0, 1, 2, 3]], bk, False)
    pose(w.build(with_(IDLE, headr=8, heady=-8))); cam((-2.3, -3.6, 1.45), (0, -.1, 1.14), 40); render(PRE_OUT + "/character_witness_threequarter.png", 960, 540, 40); cam((-.55, -1.55, 1.78), (0, -.33, 1.98), 60); render(PRE_OUT + "/character_witness_face.png", 960, 540, 40)
