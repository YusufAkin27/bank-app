"""REF5 side by side: same framing and lighting on the game mesh with its 2K textures. Left = reference, right = Blender render."""
from look import *
from PIL import Image
s = reset(); world((.018, .018, .020), 1.); witness()
bk = clay("bk", (.016, .016, .017), .9); obj("wall", [[-6, 3, -1], [6, 3, -1], [6, 3, 6], [-6, 3, 6]], [[0, 1, 2, 3]], bk, False)
area((-.9, -2.6, 3.1), (0, -.3, 1.85), 62, 1.1, (.96, .98, 1)); area((2.4, 1.4, 2.7), (.1, -.2, 1.85), 60, .5, (.85, .92, 1)); area((-2.6, .9, 2.4), (0, 0, 1.75), 30, .5, (.85, .92, 1)); area((0, -3.4, 1.0), (0, 0, 1.6), 5, 1.6)
cam((-1.30, -2.25, 1.97), (-.085, -.17, 1.895), 105); r = cache("ref5.png"); render(r, 836, 941, 56)
A = Image.open(REPO + "/SourceArt/References/REF5_witness_model.png").convert("RGB"); A = A.crop((0, 0, 836, A.size[1])).resize((836, 941)); o = Image.new("RGB", (1672, 941)); o.paste(A, (0, 0)); o.paste(Image.open(r).convert("RGB"), (836, 0)); o.save(PRE_OUT + "/character_compare_ref5.png")
