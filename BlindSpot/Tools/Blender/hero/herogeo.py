"""Hero props, part 1: geometry with explicit UV charts and an atlas packer.

Every primitive records its faces in *charts* (islands) whose coordinates are metres, so texel density is uniform and
the texture step (herotex.py) can work in object space. `kind` is a small integer that says what a face is made of; the
painter reads it back per texel. `slot` picks the atlas (= MI_ material). Same-shaped parts may share texels through `dup`.
Axes: Blender metres, Z up, prop front = -Y.
"""
import os, sys, math, random, json
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs
import bpy, bmesh
from mathutils import Matrix, Vector, Euler, noise as mnoise

I4 = Matrix.Identity(4)


def V(*a):
    return Vector(a if len(a) > 1 else a[0])


def T(x=0, y=0, z=0):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def align(p, d, up=(0, 0, 1)):
    """Matrix that puts local +Z along d at p."""
    d = Vector(d).normalized()
    x = Vector(up).cross(d)
    x = x.normalized() if x.length > 1e-4 else d.orthogonal().normalized()
    y = d.cross(x)
    M = Matrix((x, y, d)).transposed().to_4x4()
    M.translation = p
    return M


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def fillet(P, rad, step=9.0):
    """Round the corners of a polyline with true arcs. rad: one radius or one per inner corner."""
    P = [Vector(p) for p in P]
    n = len(P)
    rad = list(rad) if isinstance(rad, (list, tuple)) else [rad] * (n - 2)
    out = [P[0]]
    for i in range(1, n - 1):
        a, b, c, r = P[i - 1], P[i], P[i + 1], rad[i - 1]
        d1, d2 = (a - b).normalized(), (c - b).normalized()
        ang = d1.angle(d2)
        if r <= 0 or ang > math.pi - .01:
            out.append(b)
            continue
        k = r / math.tan(ang / 2)
        lim = min((a - b).length * (.98 if i == 1 else .49), (c - b).length * (.98 if i == n - 2 else .49))
        if k > lim:
            k, r = lim, lim * math.tan(ang / 2)
        ctr = b + (d1 + d2).normalized() * (r / math.sin(ang / 2))
        s, e = b + d1 * k - ctr, b + d2 * k - ctr
        sweep = math.pi - ang
        m = max(2, int(math.ceil(math.degrees(sweep) / step)))
        ax = s.cross(e).normalized()
        for j in range(m + 1):
            out.append(ctr + Matrix.Rotation(sweep * j / m, 3, ax) @ s)
    out.append(P[-1])
    return out


class Hero:
    def __init__(self, name, seed=0):
        self.name, self.rng = name, random.Random(seed or name)
        self.v, self.f, self.fuv, self.fc, self.fk, self.fs, self.fp = [], [], [], [], [], [], []
        self.charts = []            # [slot, scale, dupkey or None]
        self.slots, self.part, self._dup, self._dn = [], 0, None, 0
        self.tile = set()           # slots with tiling textures: UV0 stays in metres, no atlas, no bake
        self.tags = {}              # name -> part ids, for variants that leave parts out
        self.src = {}               # face -> corner UVs in the scanned model's own layout
        self.kind, self.slot, self.scale, self.M = 0, None, 1.0, I4

    # ---- state
    def use(self, kind=None, slot=None, scale=None):
        if kind is not None:
            self.kind = kind
        if slot is not None:
            self.slot = slot
        if scale is not None:
            self.scale = scale
        return self

    def dup(self, key):
        """All charts created until the next dup() share texels with earlier charts made under the same key."""
        self._dup, self._dn = key, 0

    def chart(self, scale=None):
        if self.slot not in self.slots:
            self.slots.append(self.slot)
        k = None
        if self._dup is not None:
            k = (self._dup, self._dn)
            self._dn += 1
        self.charts.append([self.slots.index(self.slot), self.scale * (scale or 1), k])
        return len(self.charts) - 1

    def add(self, verts, faces, uvs, charts, M=None):
        """verts: Vectors; faces: index tuples; uvs: per face list of (u,v) metres; charts: chart id per face."""
        M = self.M @ (M or I4)
        flip = M.determinant() < 0
        o = len(self.v)
        self.v += [tuple(M @ Vector(p)) for p in verts]
        s = self.slots.index(self.slot)
        for f, u, c in zip(faces, uvs, charts):
            if flip:
                f, u = f[::-1], u[::-1]
            self.f.append(tuple(i + o for i in f))
            self.fuv.append(u)
            self.fc.append(c)
            self.fk.append(self.kind)
            self.fs.append(s)
            self.fp.append(self.part)
        self.part += 1

    def tag(self, name, first):
        """Remember parts first..now under a name."""
        self.tags.setdefault(name, []).extend(range(first, self.part))

    # ---- primitives
    def from_bm(self, bm, M=None, flat=False):
        """Any bmesh; charts = dominant axis of the face normal in local space (six sides)."""
        bm.normal_update()
        bm.verts.index_update()
        ch, F, U, C = {}, [], [], []
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            key = (ax, n[ax] >= 0)
            if key not in ch:
                ch[key] = self.chart()
            a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
            s = (1 if n[ax] >= 0 else -1) * (-1 if ax == 1 else 1)
            F.append(tuple(v.index for v in f.verts))
            U.append([(v.co[a] * s, v.co[b]) for v in f.verts])
            C.append(ch[key])
        self.add([v.co.copy() for v in bm.verts], F, U, C, M)
        bm.free()

    def box(self, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=.002, seg=2, M=None, cuts=0, fn=None, taper=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            t = v.co.z > 0
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
            if taper and t:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
        b = min(bevel, min(size) * .48)
        if b > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        if cuts:
            for ax in range(3):
                n = int(size[ax] / cuts)
                for i in range(1, n):
                    p = Vector((0, 0, 0))
                    p[ax] = -size[ax] / 2 + size[ax] * i / n
                    q = Vector((0, 0, 0))
                    q[ax] = 1
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=p, plane_no=q)
        if fn:
            for v in bm.verts:
                v.co = fn(v.co.copy())
        L = Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), None)
        self.from_bm(bm, (M or I4) @ L)

    def poly(self, pts, depth, M=None, bevel=.0008, seg=2, holes=()):
        """Extruded 2D outline (XY, along +Z)."""
        bm = bmesh.new()
        if holes:
            from mathutils.geometry import tessellate_polygon
            loops = [pts] + list(holes)
            tri = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in loops])
            vs = [bm.verts.new((p[0], p[1], 0)) for l in loops for p in l]
            fs = [bm.faces.new([vs[i] for i in t]) for t in tri]
        else:
            fs = [bm.faces.new([bm.verts.new((p[0], p[1], 0)) for p in pts])]
        r = bmesh.ops.extrude_face_region(bm, geom=fs)
        for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z += depth
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bevel > 0:
            es = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > .6 and (abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6)]
            bmesh.ops.bevel(bm, geom=es, offset=min(bevel, depth * .45), segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        big = [f for f in bm.faces if len(f.verts) > 4]
        if big:
            bmesh.ops.triangulate(bm, faces=big)
        self.from_bm(bm, M)

    def _strip(self, rings, us, vs, closed_u, closed_v, M, maxlen=None, flip=False):
        """Quad strip over rings (list of vertex lists). us/vs = arc length coordinates (metres)."""
        n = len(rings[0])
        verts = [p for r in rings for p in r]
        F, U, C = [], [], []
        ch, v0 = self.chart(), vs[0]
        rows = len(rings) if closed_v else len(rings) - 1
        for i in range(rows):
            i2 = (i + 1) % len(rings)
            if maxlen and vs[i] - v0 >= maxlen and vs[-1] - vs[i] > maxlen * .15:
                ch, v0 = self.chart(), vs[i]
            for k in range(n if closed_u else n - 1):
                k2 = (k + 1) % n
                f = (i * n + k, i * n + k2, i2 * n + k2, i2 * n + k)
                u = [(us[k], vs[i]), (us[k + 1], vs[i]), (us[k + 1], vs[i + 1]), (us[k], vs[i + 1])]
                F.append(f[::-1] if flip else f)
                U.append(u[::-1] if flip else u)
                C.append(ch)
        return verts, F, U, C

    def sweep(self, prof, path, closed_prof=True, closed=False, caps=True, M=None, up=None, maxlen=.55, sfun=None, twist=0.0, endround=0.0, pfun=None):
        """Sweep a 2D profile [(a,b)..] (a = side, b = up; counter clockwise seen against the travel direction) along points.
        sfun(t) scales the profile. endround: rounded tip length."""
        P = [Vector(p) for p in path]
        n = len(P)
        L = [0.0]
        for a, b in zip(P, P[1:]):
            L.append(L[-1] + (b - a).length)
        if closed:
            L.append(L[-1] + (P[0] - P[-1]).length)
        tan = []
        for i in range(n):
            if closed:
                a, b = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized()
            else:
                a = (P[i] - P[i - 1]).normalized() if i else (P[1] - P[0]).normalized()
                b = (P[i + 1] - P[i]).normalized() if i < n - 1 else a
            tan.append(((a + b).normalized(), a.angle(b, 0)))
        t0 = tan[0][0]
        N = Vector(up) if up is not None else (Vector((0, 0, 1)) if abs(t0.z) < .9 else Vector((0, -1, 0)))
        rings = []
        for i in range(n):
            t, ang = tan[i]
            N = (N - t * N.dot(t))
            N = N.normalized() if N.length > 1e-6 else t.orthogonal().normalized()
            B = N.cross(t)                      # side
            s = sfun(L[i] / max(L[-1], 1e-9)) if sfun else 1
            m = 1 / max(.3, math.cos(ang / 2))  # mitre
            bend = None
            if ang > .02:
                d1 = (P[i] - P[i - 1]).normalized()
                d2 = (P[(i + 1) % n] - P[i]).normalized()
                bend = (d2 - d1).normalized()
            q = Matrix.Rotation(math.radians(twist) * i / max(1, n - 1), 3, t) if twist else None
            ring = []
            for a, b in (pfun(L[i] / max(L[-1], 1e-9)) if pfun else prof):
                o = (B * a + N * b) * s
                if bend:
                    o = o + bend * (o.dot(bend) * (m - 1))
                if q:
                    o = q @ o
                ring.append(P[i] + o)
            rings.append(ring)
        pu = [0.0]
        cp = list(prof) + ([prof[0]] if closed_prof else [])
        for a, b in zip(cp, cp[1:]):
            pu.append(pu[-1] + math.hypot(a[0] - b[0], a[1] - b[1]))
        verts, F, U, C = self._strip(rings, pu, L, closed_prof, closed, M, maxlen)
        if caps and closed_prof and not closed:
            for ring, rev, i0 in ((0, True, 0), (n - 1, False, (n - 1) * len(prof))):
                ch = self.chart()
                if endround:
                    t = tan[ring][0] * (-1 if rev else 1)
                    base = i0
                    k = len(prof)
                    for st in range(1, 4):
                        a = st / 4 * math.pi / 2
                        cc = P[ring] + t * (endround * math.sin(a))
                        verts += [cc + (p - P[ring]) * math.cos(a) * .999 for p in rings[ring]]
                        nb = len(verts) - k
                        for j in range(k):
                            j2 = (j + 1) % k
                            q = (base + j, base + j2, nb + j2, nb + j)
                            uu = [(prof[x % k][0] * y, prof[x % k][1] * y) for x, y in ((j, 1.4 - .4 * (st - 1)), (j2, 1.4 - .4 * (st - 1)), (j2, 1.4 - .4 * st), (j, 1.4 - .4 * st))]
                            F.append(q[::-1] if rev else q)
                            U.append(uu[::-1] if rev else uu)
                            C.append(ch)
                        base = nb
                    idx, sc = [base + j for j in range(k)], .2
                else:
                    idx, sc = [i0 + j for j in range(len(prof))], 1
                uu = [(p[0] * sc, p[1] * sc) for p in prof]
                F.append(tuple(idx[::-1] if rev else idx))
                U.append(uu[::-1] if rev else uu)
                C.append(ch)
        self.add(verts, F, U, C, M)

    def tube(self, pts, r, rad=0.0, seg=14, closed=False, caps=True, M=None, step=9.0, maxlen=.55, rfun=None, endround=0.0, squash=1.0, up=None):
        P = fillet(pts, rad, step) if rad and not closed else [Vector(p) for p in pts]
        prof = [(r * math.cos(2 * math.pi * k / seg), r * squash * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
        self.sweep(prof, P, closed=closed, caps=caps, M=M, maxlen=maxlen, sfun=rfun, endround=endround, up=up)
        return P

    def lathe(self, prof, M=None, seg=24, arc=360.0, flip=False):
        """Revolve [(r,z)..] around local Z (bottom to top = outward). Steep sections become strips, flat ones planar discs."""
        full = arc >= 360
        n = seg if full else seg + 1
        ang = [math.radians(arc) * i / seg for i in range(n)]
        verts, idx = [], []
        for r, z in prof:
            if r < 1e-6:
                idx.append([len(verts)])
                verts.append(Vector((0, 0, z)))
            else:
                idx.append(list(range(len(verts), len(verts) + n)))
                verts += [Vector((r * math.cos(a), r * math.sin(a), z)) for a in ang]
        F, U, C = [], [], []
        ch, mode, d = None, None, 0
        for k in range(len(prof) - 1):
            (r0, z0), (r1, z1) = prof[k], prof[k + 1]
            m = "p" if abs(z1 - z0) < abs(r1 - r0) * .9 else "s"
            key = m + ("+" if r1 < r0 else "-") if m == "p" else m
            if key != mode:
                ch, mode, d = self.chart(), key, 0
            d2 = d + math.hypot(r1 - r0, z1 - z0)
            A, B = idx[k], idx[k + 1]
            rm = max(r0, r1)
            sg = 1 if r1 < r0 else -1
            for i in range(seg):
                j = (i + 1) % n
                a0, a1 = math.radians(arc) * i / seg, math.radians(arc) * (i + 1) / seg
                if m == "s":
                    q = lambda s, a: (rm * a, d if s == 0 else d2)
                else:
                    q = lambda s, a: ((r0 if s == 0 else r1) * math.cos(a) * sg, (r0 if s == 0 else r1) * math.sin(a))
                if len(A) == 1 and len(B) == 1:
                    continue
                if len(A) == 1:
                    f, u = (A[0], B[j], B[i]), [q(0, a0), q(1, a1), q(1, a0)]
                elif len(B) == 1:
                    f, u = (A[i], A[j], B[0]), [q(0, a0), q(0, a1), q(1, a0)]
                else:
                    f, u = (A[i], A[j], B[j], B[i]), [q(0, a0), q(0, a1), q(1, a1), q(1, a0)]
                if flip:
                    f, u = f[::-1], u[::-1]
                F.append(f)
                U.append(u)
                C.append(ch)
            d = d2
        self.add(verts, F, U, C, M)

    def cyl(self, r, h, M=None, seg=20, bevel=.001, r2=None):
        r2 = r if r2 is None else r2
        b = min(bevel, r * .4, h * .4)
        self.lathe([(0, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (0, h)], M, seg)

    def sheet(self, fn, nu, nv, w, h, thick=0.0, M=None, mask=None, edge=True, back=1.0):
        """Grid surface fn(u,v)->Vector, u,v in 0..1; front = du x dv. thick > 0 closes it into a thin solid.
        mask(u,v) False removes cells (tears)."""
        P = [[fn(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
        keep = [[(mask is None or mask((i + .5) / nu, (j + .5) / nv)) for i in range(nu)] for j in range(nv)]
        S = nu + 1
        verts = [p for r in P for p in r]
        F, U, C = [], [], []
        ch = self.chart()
        for j in range(nv):
            for i in range(nu):
                if keep[j][i]:
                    F.append((j * S + i, j * S + i + 1, (j + 1) * S + i + 1, (j + 1) * S + i))
                    U.append([(w * a / nu, h * b / nv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
                    C.append(ch)
        if thick:
            nrm = []
            for j in range(nv + 1):
                for i in range(nu + 1):
                    a = P[j][min(i + 1, nu)] - P[j][max(i - 1, 0)]
                    b = P[min(j + 1, nv)][i] - P[max(j - 1, 0)][i]
                    c = a.cross(b)
                    nrm.append(c.normalized() if c.length > 1e-12 else Vector((0, 0, 1)))
            o = len(verts)
            verts += [p - n * thick for p, n in zip(verts[:o], nrm)]
            ch = self.chart(back)
            for f, u in list(zip(F, U)):
                F.append(tuple(i + o for i in f[::-1]))
                U.append([(-a, b) for a, b in u[::-1]])
                C.append(ch)
            if edge:
                ch = self.chart()
                run = 0.0
                kp = lambda i, j: 0 <= i < nu and 0 <= j < nv and keep[j][i]
                for j in range(nv + 1):
                    for i in range(nu + 1):
                        for (a, b), inside, outside in (((i, j), (i + 1, j)), kp(i, j), kp(i, j - 1)), (((i, j), (i, j + 1)), kp(i, j), kp(i - 1, j)):
                            if inside == outside or b[0] > nu or b[1] > nv:
                                continue
                            p, q = a[1] * S + a[0], b[1] * S + b[0]
                            horiz = a[1] == b[1]
                            rev = (inside if horiz else not inside)
                            l = (verts[p] - verts[q]).length
                            f = (p, p + o, q + o, q)
                            u = [(0, run), (thick, run), (thick, run + l), (0, run + l)]
                            if not rev:
                                f, u = f[::-1], u[::-1]
                            F.append(f)
                            U.append(u)
                            C.append(ch)
                            run += l
                # the edge chart is one long ribbon: fold it into rows of 20 cm
                rows = 0.2
                for k in range(len(F)):
                    if C[k] == ch:
                        r = math.floor(min(x[1] for x in U[k]) / rows + 1e-6)
                        U[k] = [(x[0] + r * thick * 1.6, x[1] - r * rows) for x in U[k]]
        self.add(verts, F, U, C, M)

    def take(self, me, faces, kinds, M=None, metres=1.0):
        """Faces of a scanned mesh. Its UV islands become charts (uv * metres = size) and are repacked with ours; the original
        UV is kept per corner in `src`, so the painter can still read the scan's own normal / colour maps."""
        uv = np.empty(len(me.loops) * 2, "f4")
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        P = [me.polygons[f] for f in faces]
        q = np.round(uv * 16384).astype(int)
        edge, par = {}, list(range(len(P)))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for i, p in enumerate(P):
            L, W = list(p.loop_indices), list(p.vertices)
            for j in range(len(L)):
                a, b = (W[j], *q[L[j]]), (W[j - 1], *q[L[j - 1]])
                k = (a, b) if a < b else (b, a)
                if k in edge:
                    par[find(i)] = find(edge[k])
                else:
                    edge[k] = i
        ch, verts, remap, F, U, C, S = {}, [], {}, [], [], [], []
        for i, p in enumerate(P):
            r = find(i)
            if r not in ch:
                ch[r] = self.chart()
            f = []
            for v in p.vertices:
                if v not in remap:
                    remap[v] = len(verts)
                    verts.append(me.vertices[v].co.copy())
                f.append(remap[v])
            s = [tuple(uv[l]) for l in p.loop_indices]
            F.append(tuple(f))
            S.append(s)
            U.append([(a * metres, b * metres) for a, b in s])
            C.append(ch[r])
        n0 = len(self.f)
        self.add(verts, F, U, C, M)
        self.fk[n0:] = list(kinds)
        for i, s in enumerate(S):
            self.src[n0 + i] = s

    # ---- hardware
    def screw(self, p, d, r=.004, h=None, style="slot", seg=14, ang=None):
        """Head sitting on the surface at p, axis d."""
        h = h or r * .55
        M = align(p, d) @ R(self.rng.uniform(0, 360) if ang is None else ang, 'Z')
        keep, self._dup, self._dn = (self._dup, self._dn), ("screw", style, round(r, 4), self.kind, self.rng.randrange(3)), 0
        if style == "hex":
            self.lathe([(0, 0), (r * 1.05, 0), (r * 1.05, h), (r * .92, h * 1.18), (0, h * 1.2)], M, 6)
        elif style == "dome":
            self.lathe([(r, -h * .1), (r * .97, h * .35), (r * .75, h * .8), (r * .4, h), (0, h * 1.05)], M, seg)
        else:
            # pan head with a real slot
            bm = bmesh.new()
            g, z0 = r * .13, h * .45
            for s in (-1, 1):
                a0 = math.asin(g / r)
                pts = [(r * math.cos(a), r * math.sin(a)) for a in [a0 + (math.pi - 2 * a0) * i / (seg // 2) for i in range(seg // 2 + 1)]]
                pts = [(x, y * s) for x, y in pts]
                if s < 0:
                    pts = pts[::-1]
                f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts])
                e = bmesh.ops.extrude_face_region(bm, geom=[f])
                for v in [q for q in e["geom"] if isinstance(q, bmesh.types.BMVert)]:
                    v.co = Vector((v.co.x * .9, v.co.y * .9 if abs(v.co.y) > g * 1.2 else v.co.y, h))
                bmesh.ops.delete(bm, geom=[f], context='FACES_ONLY')
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            self.from_bm(bm, M)
            self.lathe([(r, -h * .05), (r * .98, z0), (0, z0)], M, seg)
        self._dup, self._dn = keep

    # ---- finish
    def warp(self, fn):
        self.v = [tuple(fn(Vector(p))) for p in self.v]

    def pack(self, resd, pad=5):
        """Pack the charts of every slot into its own 0..1 square. Returns {slot: texels per metre}."""
        c = len(self.charts)
        lo = np.full((c, 2), 1e9)
        hi = np.full((c, 2), -1e9)
        for u, k in zip(self.fuv, self.fc):
            for a, b in u:
                lo[k] = np.minimum(lo[k], (a, b))
                hi[k] = np.maximum(hi[k], (a, b))
        used = hi[:, 0] > -1e8
        reps, rep_of = {}, {}
        for i, (s, sc, key) in enumerate(self.charts):
            if not used[i]:
                continue
            k = (s, key) if key is not None else (s, "u", i)
            reps.setdefault(k, i)
            rep_of[i] = reps[k]
        out, place = {}, {}
        self.px = {i: resd.get(s, 0) for i, s in enumerate(self.slots)}
        for s, slot in enumerate(self.slots):
            if slot in self.tile:
                continue
            res = resd[slot]
            ids = [i for k, i in reps.items() if k[0] == s]
            size = {}
            for i in ids:
                w, h = (hi[i] - lo[i]) * self.charts[i][1]
                rot = w > h
                size[i] = (h, w, True) if rot else (w, h, False)
            area = sum(a * b for a, b, _ in size.values())
            order = sorted(ids, key=lambda i: (-size[i][1], -size[i][0]))
            a, b = 0.0, res / math.sqrt(area) * 1.05
            best = None
            for _ in range(13):
                m = (a + b) / 2 if best or a else b * .75
                r = self._try(order, size, m, res, pad)
                if r:
                    a, best = m, r
                else:
                    b = m
                if not best and b < 1:
                    raise RuntimeError("pack failed")
            for i, p in best.items():
                place[i] = (p[0], p[1], size[i][2], a)
            out[slot] = a
            print(f"  pack {slot}: {len(ids)} charts, {a:.0f} px/m, fill {area * a * a / res / res:.2f}")
        self.duv, self.rot = [], []
        for u, k in zip(self.fuv, self.fc):
            if self.slots[self.charts[k][0]] in self.tile:
                self.duv.append(u)
                self.rot.append(0)
                continue
            res = self.px[self.charts[k][0]]
            x, y, rot, d = place[rep_of[k]]
            sc = self.charts[k][1] * d
            q = []
            for a, b in u:
                a, b = (a - lo[k][0]) * sc, (b - lo[k][1]) * sc
                if rot:
                    a, b = (hi[k][1] - lo[k][1]) * sc - b, a
                q.append(((x + a) / res, (y + b) / res))
            self.duv.append(q)
            self.rot.append(int(rot))
        return out

    @staticmethod
    def _try(order, size, m, res, pad):
        sky = [(0, 0, res)]                      # x, y, width
        out = {}
        for i in order:
            w, h = int(math.ceil(size[i][0] * m)) + pad, int(math.ceil(size[i][1] * m)) + pad
            best = None
            for k in range(len(sky)):
                x = sky[k][0]
                if x + w > res:
                    break
                y, left, j = 0, w, k
                while left > 0:
                    y = max(y, sky[j][1])
                    left -= sky[j][2]
                    j += 1
                if y + h <= res and (best is None or (y, x) < best[:2]):
                    best = (y, x, k)
                    if y == sky[k][1] == min(s[1] for s in sky):
                        break
            if best is None:
                return None
            y, x, k = best
            out[i] = (x + pad // 2, y + pad // 2)
            new, left, j = sky[:k] + [(x, y + h, w)], w, k
            while left > 0:
                sx, sy, sw = sky[j]
                if sw <= left:
                    left -= sw
                else:
                    new.append((sx + left, sy, sw - left))
                    left = 0
                j += 1
            new += sky[j:]
            sky = [new[0]]
            for s in new[1:]:
                if s[1] == sky[-1][1]:
                    sky[-1] = (sky[-1][0], s[1], sky[-1][2] + s[2])
                else:
                    sky.append(s)
        return out

    def build(self, angle=38.0, weighted=True):
        """Blender object with UV0, material slots and int face attributes kind / part."""
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        uv = me.uv_layers.new(name="UV0")
        uv.data.foreach_set("uv", np.array([c for q in self.duv for p in q for c in p], "f4"))
        for m in self.slots:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set("material_index", np.array(self.fs, "i4"))
        for n, d in (("kind", self.fk), ("part", self.fp)):
            me.attributes.new(n, 'INT', 'FACE').data.foreach_set("value", np.array(d, "i4"))
        me.attributes.new("rot", 'INT', 'FACE').data.foreach_set("value", np.array(self.rot, "i4"))
        if self.src:
            z = [c for i, f in enumerate(self.f) for c in (self.src.get(i) or [(-1, -1)] * len(f))]
            me.attributes.new("src", 'FLOAT2', 'CORNER').data.foreach_set("vector", np.array(z, "f4").ravel())
        me.update()
        if me.validate(verbose=False):
            print("  WARNING: mesh had invalid geometry, repaired")
        o = bpy.data.objects.new(self.name, me)
        o["tile"] = ",".join(sorted(self.tile))
        o["tags"] = json.dumps(self.tags)
        bpy.context.scene.collection.objects.link(o)
        bs.shade(o, angle, weighted)
        return o
