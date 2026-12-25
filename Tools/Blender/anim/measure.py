"""numbers for a clip: foot slide in contact, foot height, penetration, loop closure, speed"""
from kit import *
SOLE = {}
def sole_pts(P, s): F = FOOT[s]; k = "_" + s; A = P.X["foot" + k]; r = lambda q: A + P.R["foot" + k] @ (q - F["ank"]); b = P.X["ball" + k]; return np.stack([r(F["heel"]), b + P.R["ball" + k] @ (F["ball"] - H["ball" + k]), b + P.R["ball" + k] @ (F["toe"] - H["ball" + k])])
def measure(C, PP, name=""):
    y = C["root_y"][:, 0]; o = {}; S = {s: np.array([sole_pts(P, s) for P in PP]) for s in "lr"}; sl = []; per = []
    for s in "lr":
        W_ = S[s].copy(); W_[:, :, 1] -= y[:, None]             # world: travel along -Y
        # the point that carries the foot is on the floor in two consecutive frames; its horizontal path is the slide
        on = (W_[:-1, :, 2] < .004) & (W_[1:, :, 2] < .004); d = np.linalg.norm(np.diff(W_[:, :, :2], axis=0), axis=2); ct = C["contact_" + s][:-1, 0] * C["contact_" + s][1:, 0] > .5; ok = on.any(1) & ct; step = np.where(on, d, 0).max(1) * ok; sl.append(step[ok])
        for a, b in runs(ok): per.append(step[a:b].sum())
    a = np.concatenate(sl) if len(sl) else np.zeros(1); o["slide_cm_per_contact"] = round(float(max(per) * 100), 2) if per else 0.; o["slide_cm_s"] = round(float(a.mean() * 100 * FPS), 2) if len(a) else 0.; o["contact_share"] = [round(float((S[s][:, :, 2].min(1) < .004).mean()), 2) for s in "lr"]
    o["lowest_cm"] = round(float(min(S[s][..., 2].min() for s in "lr") * 100), 2); pen = [penetration(P) for P in PP]; w = [(l[0] * 100, l[3], s, f) for f, p in enumerate(pen) for s in "lr" for l in p[s]]; o["arm_penetration_cm"] = round(max([a[0] for a in w], default=0), 2); o["pen_where"] = max(w, default=None) and max(w)[1:]
    o["leg_reach"] = round(max(P.over for P in PP), 3); Xs = np.array([[P.X[b] for b in G.order] for P in PP]); sp = np.linalg.norm(np.diff(Xs, axis=0), axis=2) * FPS; o["max_joint_speed"] = (round(float(sp.max()), 2), G.order[int(sp.max(0).argmax())])
    acc = np.linalg.norm(np.diff(Xs, 2, axis=0), axis=2)
    if C.loop: Xs = Xs[:, [i for i, b in enumerate(G.order) if "tunic" not in b]]; o["loop_gap_cm"] = round(float(np.linalg.norm(Xs[-1] - Xs[0], axis=1).max() * 100), 3); o["seam_cm_f2"] = round(float(np.linalg.norm((Xs[1] - Xs[0]) - (Xs[-1] - Xs[-2]), axis=1).max() * 100), 2); 
    o["max_acc_cm_f2"] = (round(float(acc.max() * 100), 2), G.order[int(acc.max(0).argmax())], int(acc.max(1).argmax()) + 1); return o
