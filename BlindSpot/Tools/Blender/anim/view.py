"""review views of clips: strips, two-view videos, graphs"""
from kit import *; import fastview as fv
_m = {}
def M_():
    if not _m: rig, W, L = mesh(); keep = np.ones(len(L["T"]), bool); T = L["T"]; mt = np.bincount(T.ravel(), np.repeat(L["mat"], 3), len(L["V"])) > 0; _m.update(V=L["V"], T=T, W=W, col=np.where(mt[:, None], [.24, .25, .29], [.74, .68, .62]))
    return _m
def shot(P, cam, shift=0., boxes=()): m = M_(); return fv.frame(cam, G.skin(P, m["V"], m["W"], G.bones), m["T"], m["col"], shift, boxes)
CAMS = {"side": (5.2, -.25, 1.25), "side2": (-5.2, -.25, 1.25), "front": (.9, -5.0, 1.45), "back": (-1.2, 4.9, 1.6), "q": (3.4, -4.0, 1.5)}
def cam(v, w=260, h=330, at=(0, -.12, 1.08), fov=27): return fv.Cam(np.array(CAMS[v]) + [at[0], 0, 0], at, fov, w, h)
def strip(C, path, frames, views=("side", "front"), PP=None, world=False, w=230, h=300, at=(0, -.12, 1.08), fov=27, boxes=()):
    ims, lab = [], []
    for v in views:
        for f in frames:
            P = PP[f] if PP else solve(C, f); sh = float(C["root_y"][f, 0]); a = np.array(at) + ([0, C["pel_p"][f, 1], 0] if world else 0); ims.append(shot(P, fv.Cam(a + CAMS[v] - [0, 0, 1.08 - at[2]], a, fov, w, h), 0 if world else sh, boxes)); lab.append("%s %d" % (v, f))
    return fv.strip(ims, len(frames), path, lab)
def movie(C, path, PP=None, views=("side", "q"), secs=None, w=400, h=440, at=(0, -.12, 1.05), fov=28, boxes=()):
    PP = PP or poses(C); n = C.n - 1 if C.loop else C.n; reps = max(1, int(np.ceil((secs or 0) * FPS / n))) if C.loop else 1; dist = float(C["root_y"][-1, 0]); ims = []
    for r in range(reps):
        for f in range(n):
            S = Image_new(w * len(views), h)
            for i, v in enumerate(views): S.paste(shot(PP[f], cam(v, w, h, at, fov), r * dist + float(C["root_y"][f, 0]), boxes), (i * w, 0))
            ims.append(S)
    fv.video(ims, path); return path
def Image_new(w, h): return fv.Image.new("RGB", (w, h))
