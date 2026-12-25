"""Clay or textured turntable of the Witness. usage: turntable.py OUT.png [clay|tex] view,view,... [w h samples]
views: front back right left top low neck neckback hand feet head cloth  (Blender renders, not Unreal screenshots)"""
import sys
from look import *
VIEWS = {  # location, target, lens
 "front": ((0, -7.2, 1.25), (0, -.12, 1.12), 100), "back": ((0, 7.2, 1.35), (0, -.05, 1.12), 100), "right": ((-7.2, -.1, 1.25), (0, -.15, 1.12), 100), "left": ((7.2, -.1, 1.25), (0, -.15, 1.12), 100),
 "top": ((.5, -2.4, 4.9), (0, -.15, 1.35), 50), "low": ((.45, -2.7, .35), (0, -.15, 1.25), 32), "ref5": ((-1.30, -2.25, 1.97), (-.085, -.17, 1.895), 105),
 "neck": ((-.55, -1.75, 2.02), (-.02, -.14, 1.86), 85), "neckback": ((.75, 1.75, 2.35), (0, .0, 1.80), 80), "head": ((-.75, -1.55, 2.12), (0, -.43, 2.09), 95), "headside": ((-1.8, -.40, 2.10), (0, -.40, 2.08), 95),
 "hand": ((-.95, -.95, .95), (-.36, -.06, .86), 85), "palm": ((.55, .55, .85), (-.33, -.03, .84), 95), "feet": ((-.75, -1.05, .55), (0, -.03, .09), 60), "cloth": ((-.9, -2.6, 1.45), (0, -.05, 1.35), 65), "elbow": ((-1.6, .9, 1.45), (-.27, .02, 1.38), 100), "throat": ((-.75, -1.15, 1.62), (-.03, -.08, 1.93), 80), "neckside": ((-1.7, .05, 2.05), (-.03, -.12, 1.93), 85), "nape": ((-.7, .9, 2.55), (-.02, -.02, 1.90), 75), "arm": ((-1.5, -1.7, 1.55), (-.27, -.05, 1.52), 62), "armside": ((-2.3, .25, 1.6), (-.25, -.04, 1.50), 62), "headfront": ((-.25, -2.0, 2.02), (0, -.43, 2.08), 110), "backup": ((.5, 2.0, 2.3), (0, .0, 1.65), 58)}
def lights():
    world((.05, .052, .058), .7); area((-1.7, -2.6, 3.2), (0, -.2, 1.5), 80, .9, (1, .985, .96)); area((2.6, -1.6, 1.8), (0, -.1, 1.3), 18, 1.4, (.85, .92, 1)); area((2.0, 2.4, 3.0), (0, 0, 1.5), 95, .6, (.86, .93, 1)); area((-2.4, 2.0, 2.2), (0, 0, 1.4), 45, .6, (.9, .95, 1))
    bk = clay("bk", (.045, .045, .047), .9); bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(bk)
def hi_clay(cloth=True):
    S = np.load(cache("wit_sculpt.npz")); obj("hi", S["VS"], S["F"], clay("c", (.30, .295, .285), .42))
    if cloth and os.path.exists(cache("wit_hi_cloth.npz")): H = np.load(cache("wit_hi_cloth.npz")); obj("cl", H["V"], H["F"], clay("k", (.13, .13, .135), .85))
def low_clay():
    L = np.load(cache("wit_low.npz")); textured("low", L["V"], L["T"], L["U"], L["mat"], [clay("c", (.30, .295, .285), .42), clay("k", (.13, .13, .135), .85)])
if __name__ == "__main__":
    out, kind, vs = sys.argv[1], sys.argv[2], sys.argv[3].split(","); w, h, n = (int(x) for x in (sys.argv[4:7] if len(sys.argv) > 6 else (420, 600, 14))); reset(); lights()
    hi_clay() if kind == "clay" else hi_clay(False) if kind == "body" else low_clay() if kind == "low" else witness(); ps = []
    for v in vs: cam(*VIEWS[v]); p = cache("tt_%s_%s.png" % (kind, v)); render(p, w, h, n); ps.append(p)
    strip(ps, out, min(len(ps), 4))
