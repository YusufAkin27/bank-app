"""ARAS hands, step 1: donor -> anatomical sculpt (0.3 mm mesh) + game mesh + UVs. -> cache hand.npz (right hand, H space)
UV: back and palm side as two charts per hand, equal texel density; nails are separate thin plates."""
from handgeo import *
LV = 3
H = Hand(); D = donor(); V0, F0, m0 = D["V"], D["F"], D["m"]
fc = V0[F0].mean(1); F0 = F0[fc[:, 1] > -.066]; V0, F0, u = compact(V0, F0); m0 = m0[u]
# ---- chart labels on the cage: 1 back, 0 palm
N0 = vnormals(V0, F0); fn = norm(np.cross(V0[F0[:, 2]] - V0[F0[:, 0]], V0[F0[:, 3]] - V0[F0[:, 1]])); fc = V0[F0].mean(1); s = fn[:, 2] + .25 * (fc[:, 2] + .002) / .02; fm = m0[F0].mean(1)
for k, f in enumerate(FINGERS):
    t, a, b, d = H.coord(f, fc); w = smooth(.3, .8, fm[:, k]); s = s * (1 - w) + w * b / np.hypot(a, b)
nF = len(F0); E = np.sort(edges_of(F0), 1); key = E[:, 0] * 10**6 + E[:, 1]; uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); inv = inv.reshape(4, nF) if False else inv.reshape(nF, 4)
o = np.argsort(inv.ravel(), kind="stable"); fo = np.repeat(np.arange(nF), 4)[o]; so = inv.ravel()[o]; p = np.nonzero(so[1:] == so[:-1])[0]; adj = np.stack([fo[p], fo[p + 1]], 1)
for _ in range(3):
    q = np.zeros(nF); c = np.zeros(nF); np.add.at(q, adj[:, 0], s[adj[:, 1]]); np.add.at(q, adj[:, 1], s[adj[:, 0]]); np.add.at(c, adj.ravel(), 1); s = .5 * s + .5 * q / c
lab = (s > 0).astype(int)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for it in range(12):
    same = lab[adj[:, 0]] == lab[adj[:, 1]]; n, cc = connected_components(coo_matrix((np.ones(same.sum()), (adj[same, 0], adj[same, 1])), (nF, nF)), directed=False); sz = np.bincount(cc)
    if n == 2: break
    big = [np.argmax(sz * (np.array([lab[cc == i][0] for i in range(n)]) == L)) for L in (0, 1)]; flip = ~np.isin(cc, big); lab[flip] = 1 - lab[flip]
# smooth the chart border: a face with three neighbours of the other label changes sides
for _ in range(6):
    q = np.zeros(nF); np.add.at(q, adj[:, 0], lab[adj[:, 1]]); np.add.at(q, adj[:, 1], lab[adj[:, 0]]); lab = np.where(q >= 3, 1, np.where(q <= 1, 0, lab))
print("charts", np.bincount(lab), "components", n)
# ---- sculpt
V, F, m, L = V0, F0, m0, np.repeat(lab[:, None], 4, 1); Vl = {}; Fl = {0: F0}; labs = {0: lab}
for i in range(LV):
    V, F, _, (m,), _ = catmull_clark(V, F, attrs=(m,)); labs[i + 1] = np.repeat(labs[i], 4) if False else None; Fl[i + 1] = F
V = reshape(H, V, F, m); N = vnormals(V, F); V = V + N * forms(H, V, N, m)[:, None]; V = laplace(V, F, 2, .4)
F1 = Fl[1]; n1 = F1.max() + 1; lab1 = np.repeat(lab, 4)          # catmull_clark keeps old vertices first and writes 4 children per face in order
# ---- unwrap the game mesh (level 1) chart by chart
V1 = V[:n1]; bpy.ops.wm.read_factory_settings(use_empty=True); UV1 = np.zeros((len(F1), 4, 2))
for L_ in (0, 1):
    f = F1[lab1 == L_]; v, g_, us = compact(V1, f); o = mobj("c", v, g_); bpy.context.view_layer.objects.active = o; o.select_set(True); o.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.minimize_stretch(iterations=200); bpy.ops.object.mode_set(mode="OBJECT")
    q = np.zeros(len(g_) * 8); o.data.uv_layers[0].data.foreach_get("uv", q); q = q.reshape(-1, 4, 2)
    A3 = np.linalg.norm(np.cross(v[g_[:, 2]] - v[g_[:, 0]], v[g_[:, 3]] - v[g_[:, 1]]), axis=1).sum() / 2; cr = lambda a, b: a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]; A2 = np.abs(cr(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])).sum() / 2; q *= np.sqrt(A3 / A2)
    if cr(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]).sum() < 0: q[..., 0] *= -1
    # fingers up: align the wrist -> middle finger direction with +V
    c = v[g_].mean(1); X_ = np.c_[c[:, 1], np.ones(len(c))]; d_ = np.linalg.lstsq(np.c_[q.mean(1), np.ones(len(c))], c[:, 1], rcond=None)[0][:2]; d_ = norm(d_); Rm = np.array([[d_[1], -d_[0]], [d_[0], d_[1]]]); q = q @ Rm.T; q -= q.reshape(-1, 2).min(0)
    e = np.linalg.norm(q - np.roll(q, -1, 1), axis=2) / np.linalg.norm(v[g_] - np.roll(v[g_], -1, 1), axis=2); print("chart", L_, "size m", q.reshape(-1, 2).max(0).round(4), "stretch p5 p50 p95", np.percentile(e, [5, 50, 95]).round(2))
    UV1[lab1 == L_] = q; bpy.data.objects.remove(o)
np.savez(cache("hand_uvraw.npz"), UV=UV1, lab=lab1)
# ---- UV for the sculpt level by linear subdivision
U = UV1.copy(); Ff = F1; lf = lab1
for i in range(1, LV):
    me = (U + np.roll(U, -1, 1)) / 2; c = U.mean(1); U = np.stack([np.stack([U[:, k], me[:, k], c, me[:, k - 1]], 1) for k in range(4)], 1).reshape(-1, 4, 2); lf = np.repeat(lf, 4)
np.savez(cache("hand.npz"), V=V, F=F, m=m, UVh=U, labh=lf, F1=F1, n1=n1, UV1=UV1, lab1=lab1)
print("game quads", len(F1), "sculpt quads", len(F), "hand length mm", ((V[:, 1].max()) * 1e3).round(1))
from PIL import Image, ImageDraw
im = Image.new("RGB", (1500, 1300)); dr = ImageDraw.Draw(im)
for L_ in (0, 1):
    for q in UV1[lab1 == L_]: dr.polygon([(20 + L_ * 740 + p[0] * 4500, 1280 - p[1] * 4500) for p in q], outline=(180, 180, 180))
im.save(WORK + "/uv1.png")
