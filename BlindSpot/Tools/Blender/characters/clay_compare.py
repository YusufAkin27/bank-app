"""Clay turnaround of the Witness next to the owner's clay sheet. Blender Cycles render, not an Unreal screenshot."""
import sys
from preview import *
from PIL import Image
k = np.load(cache("wit_low.npz")); s = reset(); s.view_settings.view_transform = "Standard"; world((.30, .30, .31), .55); a = clay("a", (.50, .485, .47), .62); o = obj("w", k["V"], k["T"], a, UV=k["U"]); b = clay("b", (.36, .35, .34), .85); o.data.materials.append(b); o.data.polygons.foreach_set("material_index", k["mat"])
s.render.film_transparent = True
ps = []; W, H = 420, 941
for i, (l, t) in enumerate([((0, -9, 1.12), (0, 0, 1.12)), ((-9, -.17, 1.12), (0, -.17, 1.12)), ((0, 9, 1.12), (0, 0, 1.12))]):
    for L in [x for x in bpy.data.objects if x.type == "LIGHT"]: bpy.data.objects.remove(L)
    d = norm(np.array(l) - np.array(t)); r = np.cross([0, 0, 1.], d); P = lambda u, v, w: tuple(np.array([0, -.1, 0]) + r * u + d * w + np.array([0, 0, v]))
    area(P(-1.6, 3.6, 2.2), (0, 0, 1.4), 62, .6); area(P(2.4, 2.0, .6), (0, 0, 1.3), 7, 1.0); area(P(.2, 3.2, -2.6), (0, 0, 1.6), 16, 1.0)
    c = cam(l, t, 50); c.data.type = "ORTHO"; c.data.ortho_scale = 941 * .0025; p = cache("clay_%d.png" % i); render(p, W, H, 32); ps.append(p)
ref = Image.open(REPO + "/SourceArt/References/REF10_witness_clay.jpg").convert("RGB")
O = Image.new("RGB", (W * 6, H), (82, 82, 82))
for i, cx in enumerate((247, 640, 1018)): O.paste(ref.crop((cx - W // 2, 0, cx + W // 2, H)), (i * W, 0))
for i, p in enumerate(ps): im = Image.open(p); O.paste(im, ((3 + i) * W, 0), im)
O.save(PRE_OUT + "/character_compare_clay.png"); print("ok")
