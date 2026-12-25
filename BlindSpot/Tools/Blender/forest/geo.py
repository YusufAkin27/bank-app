"""Fast numpy mesh accumulator for organic assets (bslib.MB is used for hard-surface parts)."""
import math
import os
import sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bpy
import bslib as bs

SP = os.environ.get("BS_SCRATCH", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache"))


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def frame(d, up=(0, 0, 1)):
    """Right-handed frame whose X is d and Z is as close to up as possible. Returns 3x3 (columns)."""
    d = unit(d); up = np.asarray(up, float)
    if abs(np.dot(d, up)) > .98:
        up = np.array([1., 0, 0])
    y = unit(np.cross(up, d)); z = np.cross(d, y)
    return np.stack([d, y, z], 1)


class Geo:
    def __init__(self):
        self.v, self.q, self.uv, self.m, self.nr, self.col = [], [], [], [], [], []
        self.mats, self.n = [], 0

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, v, q, uv, mat, normals=None, col=None):
        """v (n,3), q (m,4) quads (repeat last index for triangles), uv (n,2) per vertex."""
        v = np.asarray(v, np.float32); q = np.asarray(q, np.int64)
        self.v.append(v); self.q.append(q + self.n); self.uv.append(np.asarray(uv, np.float32))
        self.m.append(np.full(len(q), self.slot(mat), np.int32))
        self.nr.append(np.zeros((len(v), 3), np.float32) if normals is None else np.asarray(normals, np.float32))
        self.col.append(np.ones((len(v), 3), np.float32) if col is None else np.broadcast_to(np.asarray(col, np.float32), (len(v), 3)))
        self.n += len(v)

    def grid(self, P, uv, mat, normals=None, flip=False, col=None):
        """P (nu, nv, 3), uv (nu, nv, 2)."""
        a, b = P.shape[:2]
        i = np.arange(a * b).reshape(a, b)
        q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        self.add(P.reshape(-1, 3), q[:, ::-1] if flip else q, uv.reshape(-1, 2), mat, None if normals is None else normals.reshape(-1, 3), col)

    def tube(self, P, R, mat, seg=8, uvs=(1.0, 1.0), rnd=None, cap=None, col=None, squash=None, uoff=0.0):
        """Tube along polyline P with radii R; UV in metres, circumference rounded to whole tiles of uvs[0].
        rnd(theta (seg,), s) -> radius factor. cap = material for an end disc."""
        P = np.asarray(P, float); n = len(P); R = np.broadcast_to(np.asarray(R, float), (n,))
        T = unit(np.gradient(P, axis=0))
        N = np.zeros_like(P); N[0] = frame(T[0])[:, 1]
        for i in range(1, n):
            N[i] = unit(N[i - 1] - T[i] * np.dot(N[i - 1], T[i]))
        B = np.cross(T, N)
        th = np.linspace(0, 2 * np.pi, seg + 1)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        r = R[:, None] * np.ones(seg + 1)
        if rnd is not None:
            r = r * np.stack([rnd(th, k) for k in s])
        r[:, -1] = r[:, 0]
        Q = P[:, None] + r[..., None] * (np.cos(th)[None, :, None] * N[:, None] + np.sin(th)[None, :, None] * B[:, None])
        tiles = max(1, round(2 * np.pi * R.max() / uvs[0]))
        uv = np.stack(np.broadcast_arrays(uoff + th[None] / (2 * np.pi) * tiles * uvs[0], s[:, None]), -1)
        self.grid(Q, uv, mat, col=col, flip=True)
        if cap:
            for ring, c, fl in ((Q[-1, :-1], P[-1], False), (Q[0, :-1], P[0], True)):
                k = len(ring); v = np.vstack([ring, c])
                q = np.array([[k, j, (j + 1) % k, (j + 1) % k] for j in range(k)])
                e = frame(T[-1]); w = (v - c) @ e[:, 1:] / (2.1 * R.max()) + .5
                self.add(v, q[:, [0, 2, 1, 1]] if fl else q, w, cap)
        return Q

    def merge(self, o, M=None):
        """Append another Geo, optionally transformed by a 4x4."""
        for v, q, uv, m, nr, c in zip(o.v, o.q, o.uv, o.m, o.nr, o.col):
            if M is not None:
                v = v @ M[:3, :3].T + M[:3, 3]; nr = nr @ np.linalg.inv(M[:3, :3])
            i0 = q.min() if len(q) else 0
            mat = o.mats[m[0]]
            base = self._base(o, q, v)
            self.add(v, q - base, uv, mat, nr, c)

    @staticmethod
    def _base(o, q, v):
        acc = 0
        for a, b in zip(o.v, o.q):
            if b is q:
                return acc
            acc += len(a)
        return 0

    def finish(self, name, smooth_angle=None, custom=False):
        v = np.concatenate(self.v); q = np.concatenate(self.q); uv = np.concatenate(self.uv)
        m = np.concatenate(self.m); nr = np.concatenate(self.nr); col = np.concatenate(self.col)
        tri = (q[:, 3] == q[:, 2])
        cnt = np.where(tri, 3, 4)
        mask = np.ones((len(q), 4), bool); mask[tri, 3] = False
        loops = q[mask]
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
        me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops.astype(np.int32))
        me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", (np.r_[0, np.cumsum(cnt)[:-1]]).astype(np.int32))
        me.polygons.foreach_set("material_index", m)
        me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
        u = me.uv_layers.new(name="UV0"); u.data.foreach_set("uv", uv[loops].ravel())
        for s in self.mats:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        me.update(calc_edges=True); me.validate(clean_customdata=False)
        if self.has_col:
            a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", np.c_[col, np.ones(len(col))].astype(np.float32).ravel())
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
        if smooth_angle:
            bs.shade(o, smooth_angle, False)
        elif custom:
            me.update()
            vn = np.zeros((len(v), 3), np.float32); me.vertices.foreach_get("normal", vn.ravel()) if False else None
            vn = np.array([x.vector[:] for x in me.vertex_normals], np.float32)
            has = np.linalg.norm(nr, axis=1) > .5
            vn[has] = unit(nr[has])
            me.normals_split_custom_set_from_vertices(vn.tolist())
        return o

    has_col = False

    def tris(self):
        q = np.concatenate(self.q)
        return int((np.where(q[:, 3] == q[:, 2], 1, 2)).sum())


def export(o, category, collision="complex", **kw):
    """bs.export_mesh with a view-layer sync first (right after reset() bslib would otherwise write an empty FBX) and a size check."""
    bpy.context.view_layer.update(); o.select_set(True)
    e = bs.export_mesh(o, category, "meshes_forest", collision=collision, **kw)
    p = os.path.join(bs.ART, e["file"])
    if os.path.getsize(p) < 6000:
        raise RuntimeError("empty FBX " + p)
    print(o.name, e["triangles"], "tris", [round(x) for x in e["bounds_cm"]], "%.0f kB" % (os.path.getsize(p) / 1e3), flush=True)
    return e
