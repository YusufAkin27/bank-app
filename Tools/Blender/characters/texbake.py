"""Shared texture baking: per-texel 3D patterns, tangent-space normals (MikkTSpace of the exported mesh, DirectX green) and AO."""
from chlib import *
from scipy.ndimage import map_coordinates
from mathutils.bvhtree import BVHTree
def volume(kind, n=128, cells=16):
    p = cache("vol_%s_%d.npy" % (kind, n))
    if os.path.exists(p): return np.load(p)
    G = np.random.RandomState(5).rand(cells, cells, cells, 3).astype(np.float32); g = np.stack(np.meshgrid(*[np.arange(n)] * 3, indexing="ij"), -1).reshape(-1, 3).astype(np.float32) * cells / n
    I = np.floor(g).astype(int); f = g - I; f1 = np.full(len(g), 9., np.float32); f2 = f1.copy()
    for o in np.stack(np.meshgrid(*[(-1, 0, 1)] * 3, indexing="ij"), -1).reshape(-1, 3): c = (I + o) % cells; d = np.linalg.norm(G[c[:, 0], c[:, 1], c[:, 2]] + o - f, axis=1); f2 = np.where(d < f1, f1, np.minimum(f2, d)); f1 = np.minimum(f1, d)
    v = (f2 - f1 if kind == "crack" else f1).reshape(n, n, n).astype(np.float32); np.save(p, v); return v
def cell(P, freq, kind="crack"): return map_coordinates(volume(kind), ((np.asarray(P) * freq / 16 * 128) % 128).T, order=1, mode="grid-wrap", prefilter=False)
mix = lambda a, b, t: a + (np.asarray(b) - a) * np.clip(t, 0, 1)[:, None]
def corner(A, t, b): a = A[t]; return a[:, 0] * b[:, :1] + a[:, 1] * b[:, 1:2] + a[:, 2] * b[:, 2:3]

class Atlas:
    """texels of one material on the game mesh. V,T,U: game mesh faces of this material; nrm: optional smooth/hi normals per vertex"""
    def __init__(s, V, T, U, RES, ao_mesh=None, rays=20, ao_dist=.25):
        s.RES = RES; me = bpy.data.meshes.new("t"); me.from_pydata(V.tolist(), [], T.tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(T), bool)); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", U.ravel()); me.update(); me.calc_tangents(uvmap="UVMap"); n = len(me.loops)
        t, nn, sg = np.zeros(n * 3), np.zeros(n * 3), np.zeros(n); me.loops.foreach_get("tangent", t); me.loops.foreach_get("normal", nn); me.loops.foreach_get("bitangent_sign", sg); t, nn, sg = t.reshape(-1, 3, 3), nn.reshape(-1, 3, 3), sg.reshape(-1, 3)
        tid, bar = raster(U, RES); s.mask = tid >= 0; s.t, s.b = tid[s.mask], bar[s.mask]; s.V, s.T = V, T; s.P = interp(V, T, s.t, s.b); s.N0 = corner(nn, s.t, s.b); s.N = norm(s.N0); TT = corner(t, s.t, s.b); s.TT = TT; s.BB = np.cross(s.N0, TT) * np.sign((sg[s.t] * s.b).sum(1))[:, None]
        Vq, Nq = V, vnormals(V, T); av, at = ao_mesh or (V, T); tr = BVHTree.FromPolygons(av.tolist(), at.tolist()); D = norm(np.random.RandomState(1).normal(size=(rays, 3))); ao = np.ones(len(Vq))
        for i in np.unique(T):
            o = (Vq[i] + Nq[i] * .002).tolist(); h = 0.
            for q in norm(D + Nq[i] * 1.02):
                r = tr.ray_cast(o, q.tolist(), ao_dist)
                if r[3] is not None: h += 1 - .5 * r[3] / ao_dist
            ao[i] = 1 - h / rays
        s.ao = interp(ao, T, s.t, s.b); print("atlas coverage", round(s.mask.mean(), 3))
    def at(s, A): return interp(A, s.T, s.t, s.b)
    def img(s, x): q = np.zeros((s.RES ** 2, x.shape[1])); q[s.mask] = x; return dilate(q.reshape(s.RES, s.RES, -1), s.mask.reshape(s.RES, s.RES), 10)
    def write(s, name, bc, rough, micro, hiN=None, metal=None, ao_mul=None, eps=.0006):
        N = s.N if hiN is None else hiN; a = norm(np.cross(N, [.31, .52, .79])); b = np.cross(N, a); h0 = micro(s.P); ga = (micro(s.P + a * eps) - h0) / eps; gb = (micro(s.P + b * eps) - h0) / eps
        n = norm(N - np.clip(ga, -1.3, 1.3)[:, None] * a - np.clip(gb, -1.3, 1.3)[:, None] * b); M = np.stack([s.TT, s.BB, s.N0], 2); good = np.abs(np.linalg.det(M)) > 1e-3; ts = np.zeros_like(n); ts[:, 2] = 1; ts[good] = np.linalg.solve(M[good], n[good][..., None])[..., 0]
        ts = norm(ts); ts[:, 2] = np.maximum(ts[:, 2], .05); ts = norm(ts); ts[:, 1] *= -1; filled = s.img(np.ones((s.mask.sum(), 1)))[..., 0] > 0; nm = s.img(ts * .5 + .5); nm[~filled] = (.5, .5, 1); im = s.img(np.clip(bc, 0, 1)); im[~filled] = bc.mean(0); ao = np.clip(s.ao if ao_mul is None else s.ao * ao_mul, 0, 1)
        save_png("%s/%s_N.png" % (TEX_OUT, name), nm); save_png("%s/%s_BC.png" % (TEX_OUT, name), im); save_png("%s/%s_ORM.png" % (TEX_OUT, name), s.img(np.stack([ao, np.clip(rough, .04, 1), 0 * ao if metal is None else metal], 1))); print(name, "BC", bc.mean(0).round(3), "rough", float(rough.mean().round(3)))
