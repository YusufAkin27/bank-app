"""Extreme poses for weights: fast shaded sheet + numbers (edge stretch, limb cross-section kept). usage: deform_test.py out.png [close]"""
import sys
from wrig import *; import fastview as fv
rig, W, L = mesh(); V, T, mat = L["V"], L["T"], L["mat"]; wb = rig.bones
COL = np.where((np.bincount(T.ravel(), np.repeat(mat, 3), len(V)) > 0)[:, None], [.23, .24, .27], [.72, .66, .60])
def fist(P, c, d=70):
    f1 = norm(rig.t["middle_01" + c] - rig.h["middle_01" + c]); f3 = norm(rig.t["middle_03" + c] - rig.h["middle_03" + c]); al = norm(rig.h["middle_01" + c] - rig.h["hand" + c]); ax = np.cross(al, norm((f3 - f1) - f1 * ((f3 - f1) @ f1)))
    for f in FING:
        for i in (1, 2, 3): b = "%s_0%d%s" % (f, i, c); M = P.R[b]; P.turn(b, M @ axis_rot(ax, d * (.45 if f == "thumb" else 1.)) @ M.T)
def pose(k):
    P = rig.pose(); h = rig.h
    if k == "rest": pass
    if k == "arm raised": P.turn("clavicle_l", Y, -22); P.turn("upperarm_l", Y, -135); P.turn("lowerarm_l", X, -25)
    if k == "arm forward": P.turn("clavicle_l", Z, -12); P.turn("upperarm_l", X, -95)
    if k == "elbow 125": P.turn("upperarm_l", X, -30); P.turn("lowerarm_l", X, -125)
    if k == "forearm roll 110": P.turn("upperarm_l", X, -60); a = norm(P.X["hand_l"] - P.X["lowerarm_l"]); P.turn("hand_l", a, 110)
    if k == "wrist bent": P.turn("upperarm_l", X, -60); P.turn("hand_l", X, 75)
    if k == "fist": P.turn("upperarm_l", X, -60); fist(P, "_l", 78)
    if k == "neck 80":
        for b, a in (("neck_01", 18), ("neck_02", 22), ("head", 40)): P.turn(b, Z, a)
    if k == "neck up":
        for b, a in (("neck_01", -20), ("neck_02", -25), ("head", -20)): P.turn(b, X, a)
    if k in ("crouch", "crawl"):
        P.move("pelvis", np.array([0, .12, -.62 if k == "crouch" else -.52]))
        if k == "crawl": P.turn("pelvis", X, 62)
        for i, b in enumerate(SPINE): P.turn(b, X, 7 if k == "crouch" else 1)
        for c, s in (("l", 1), ("r", -1)):
            P.limb("thigh_" + c, "calf_" + c, "foot_" + c, h["foot_" + c] + ([.05 * s, 0, 0] if k == "crouch" else [0, .55, .02]), np.array([.35 * s, -1., 0 if k == "crouch" else -1.])); P.set_rot("foot_" + c, np.eye(3) if k == "crouch" else axis_rot(X, 70)); P.set_rot("ball_" + c, np.eye(3))
            if k == "crawl": P.limb("upperarm_" + c, "lowerarm_" + c, "hand_" + c, np.array([.26 * s, -.62, .11]), np.array([.7 * s, .5, .2])); P.turn("hand_" + c, X, -70); P.turn("neck_01", X, -18); P.turn("head", X, -18)
    return drive(P)
KS = ["rest", "arm raised", "arm forward", "elbow 125", "forearm roll 110", "wrist bent", "fist", "neck 80", "neck up", "crouch", "crawl"]
AIM = {"rest": ((0, 0, 1.15), 2.9), "arm raised": ((.2, 0, 1.95), 1.5), "arm forward": ((.2, -.2, 1.8), 1.4), "elbow 125": ((.28, -.2, 1.6), .9), "forearm roll 110": ((.3, -.4, 1.55), 1.0), "wrist bent": ((.3, -.5, 1.4), .7), "fist": ((.3, -.55, 1.4), .7), "neck 80": ((0, -.2, 2.0), 1.0), "neck up": ((0, -.2, 2.05), 1.0), "crouch": ((0, 0, .75), 2.0), "crawl": ((0, -.3, .6), 2.2)}
if __name__ == "__main__":
    E = np.unique(np.sort(edges_of(T), 1), axis=0); E = E[np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) > .004]; l0 = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); ims, lab = [], []
    for k in KS:
        P = pose(k); O = rig.skin(P, V, W, wb); l = np.linalg.norm(O[E[:, 0]] - O[E[:, 1]], axis=1) / l0; print("%-18s edge length ratio p0.5 %.2f  p99.5 %.2f  max %.2f" % (k, np.percentile(l, .5), np.percentile(l, 99.5), l.max())); at, d = AIM[k]; at = np.array(at)
        for e in ((1.6, -1.9, .35), (-1.2, 2.2, .7)) if k not in ("fist", "wrist bent", "forearm roll 110", "elbow 125") else ((1.9, -.9, .3), (-1.6, -1.2, .3)): ims.append(fv.frame(fv.Cam(at + norm(np.array(e)) * d * 2.2, at, 27, 400, 400), O, T, COL)); lab.append(k)
    print(fv.strip(ims, 6, sys.argv[1], lab))
