"""REF1 check: the exported SM_Witness_Silhouette.fbx 25 m away in a plain test corridor with a dim red light behind it."""
from look import *
s = reset(); world((.02, .025, .035), .25)
bpy.ops.import_scene.fbx(filepath=MESH_OUT + "/SM_Witness_Silhouette.fbx"); o = next(x for x in s.objects if x.type == "MESH"); print("import size", tuple(round(v, 3) for v in o.dimensions))
o.data.materials.clear(); [o.data.materials.append(m) for m in (pbr("a", "T_Wit_Skin", TEX_OUT, .18), pbr("b", "T_Wit_Cloth", TEX_OUT))]
o.location = (.15, 0, 0)
def box(a, b, m): a, b = np.array(a, float), np.array(b, float); c = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); return obj("b", c, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], m, False)
wall, flr = clay("wl", (.16, .18, .16), .7), clay("fl", (.07, .075, .075), .22)
box((-1.75, -30, -.1), (1.75, 6, 0), flr); box((-1.85, -30, 0), (-1.75, 6, 3.1), wall); box((1.75, -30, 0), (1.85, 6, 3.1), wall); box((-1.85, -30, 3.1), (1.85, 6, 3.2), wall); box((-1.85, 5.9, 0), (1.85, 6, 3.1), wall)
area((0, 3.5, 2.9), (0, 3.0, 0), 90, .5, (1, .06, .03)); [area((1.6, y, 1.9), (-1, y - .4, 0), 14, 1.0, (.45, .62, 1)) for y in (-23, -17, -11, -5)]
cam((-.35, -25, 1.62), (.05, 0, 1.45), 42); render(PRE_OUT + "/character_witness_silhouette_far.png", 960, 540, 48)
cam((-.35, -6, 1.62), (.05, 0, 1.25), 42); render(PRE_OUT + "/character_witness_silhouette_near.png", 960, 540, 32)
