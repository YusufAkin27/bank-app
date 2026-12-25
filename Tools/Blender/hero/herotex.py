"""Hero props, part 2: object-space texturing.

bake()      Cycles: ambient occlusion (short / long) and bevel-node edge mask per atlas.
Canvas      rasterises the UV layout to per-texel position, normal, material kind, part id and metres-per-texel, then
            layers of paint / rust / dirt are evaluated in 3D (no seams, gravity-aware) and written as BC / N (DirectX) / ORM.
Scans       CC0 Poly Haven maps (SourceArt/ThirdParty/polyhaven/<id>) are sampled by box projection in object space through
            Canvas.scan(); swap an input by changing the id. Every recipe falls back to pure noise when a scan is missing.
"""
import os, sys, math, zlib, glob, ctypes, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs

PH = os.path.join(bs.ART, "ThirdParty", "polyhaven")
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
os.makedirs(CACHE, exist_ok=True)
if not os.path.exists(os.path.join(CACHE, ".gitignore")):
    open(os.path.join(CACHE, ".gitignore"), "w").write("*\n")


def rng(seed):
    return np.random.default_rng(zlib.crc32(str(seed).encode()))


def ss(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def lin(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype("f4")


def srgb(h):
    return lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], "f4") / 255)


def enc(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def scan_file(id, tag):
    """tag: diff | arm | nor_dx | nor_gl | disp | rough | ao. Highest resolution available wins."""
    f = [p for p in glob.glob(os.path.join(PH, id, "**", f"*_{tag}_?k.*"), recursive=True)]
    if tag == "diff" and not f:
        f = glob.glob(os.path.join(PH, id, "**", "*_albedo_?k.*"), recursive=True)
    return sorted(f, key=lambda p: p[-6])[-1] if f else None


_SC = {}


def scan_img(id, tag):
    if (id, tag) not in _SC:
        p = scan_file(id, tag)
        if not p:
            print("  no scan", id, tag)
        a = None if not p else np.asarray(Image.open(p).convert("RGB"), "f4") / 255
        _SC[id, tag] = lin(a) if a is not None and tag == "diff" else a
    return _SC[id, tag]


# ------------------------------------------------------------------ bake
def bake(obj, res, edge_r=.003, short=.012, long=.10, samples=4, ground=None):
    """Half resolution is enough: the masks are blurred and broken up by noise anyway. Returns {slot: float array (h, w, 4) = short AO, edge, long AO, coverage}, rows top-down."""
    import bpy
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_denoising = False
    s.render.threads_mode, s.render.threads = 'FIXED', 2
    keep, ims = list(obj.data.materials), {}
    for i, m in enumerate(keep):
        mt = bpy.data.materials.new("_bake%d" % i)
        mt.use_nodes = True
        nt = mt.node_tree
        nt.nodes.clear()
        N = nt.nodes.new
        out, em, cc = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission"), N("ShaderNodeCombineColor")
        a1, a2, bv, ge, dt = N("ShaderNodeAmbientOcclusion"), N("ShaderNodeAmbientOcclusion"), N("ShaderNodeBevel"), N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath")
        a1.samples = a2.samples = 6
        a1.inputs["Distance"].default_value, a2.inputs["Distance"].default_value = short, long
        bv.samples = 6
        bv.inputs["Radius"].default_value = edge_r
        dt.operation = 'DOT_PRODUCT'
        nt.links.new(bv.outputs[0], dt.inputs[0])
        nt.links.new(ge.outputs["Normal"], dt.inputs[1])
        nt.links.new(a1.outputs["AO"], cc.inputs[0])
        nt.links.new(dt.outputs["Value"], cc.inputs[1])
        nt.links.new(a2.outputs["AO"], cc.inputs[2])
        nt.links.new(cc.outputs[0], em.inputs[0])
        nt.links.new(em.outputs[0], out.inputs[0])
        im = bpy.data.images.new("_bk%d" % i, res[m.name] // 2, res[m.name] // 2, alpha=True, float_buffer=True)
        im.colorspace_settings.name = 'Non-Color'
        im.generated_color = (0, 0, 0, 0)
        t = N("ShaderNodeTexImage")
        t.image = im
        nt.nodes.active = t
        obj.data.materials[i] = mt
        ims[m.name] = im
    extra = []
    if ground is not None:
        me = bpy.data.meshes.new("_g")
        me.from_pydata([(-4, -4, ground), (4, -4, ground), (4, 4, ground), (-4, 4, ground)], [], [(0, 1, 2, 3)])
        extra.append(bpy.data.objects.new("_g", me))
        s.collection.objects.link(extra[0])
    for o in bpy.context.view_layer.objects:
        o.select_set(o is obj)
    bpy.context.view_layer.objects.active = obj
    s.render.bake.margin = 0
    bpy.ops.object.bake(type='EMIT', use_clear=True, margin=0)
    out = {}
    for i, m in enumerate(keep):
        im = ims[m.name]
        a = np.empty(im.size[0] * im.size[1] * 4, "f4")
        im.pixels.foreach_get(a)
        a = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
        a[..., 1] = 1 - a[..., 1]
        out[m.name] = a
        obj.data.materials[i] = m
        bpy.data.images.remove(im)
    for o in extra:
        bpy.data.objects.remove(o)
    return out


# ------------------------------------------------------------------ raster
def raster(obj, res):
    """{slot: dict(P, N, kind, part, lu, lv, mask)} images, rows top-down."""
    me = obj.data
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    get = lambda c, a, n, t: (lambda b: (c.foreach_get(a, b), b)[1])(np.empty(n, t))
    tl = get(me.loop_triangles, "loops", nt * 3, "i4").reshape(-1, 3)
    tv = get(me.loop_triangles, "vertices", nt * 3, "i4").reshape(-1, 3)
    tp = get(me.loop_triangles, "polygon_index", nt, "i4")
    co = get(me.vertices, "co", len(me.vertices) * 3, "f4").reshape(-1, 3)
    cn = get(me.corner_normals, "vector", len(me.loops) * 3, "f4").reshape(-1, 3)
    uv = get(me.uv_layers[0].data, "uv", len(me.loops) * 2, "f4").reshape(-1, 2).astype("f8")
    mi = get(me.polygons, "material_index", len(me.polygons), "i4")
    kd = get(me.attributes["kind"].data, "value", len(me.polygons), "i4")
    pt = get(me.attributes["part"].data, "value", len(me.polygons), "i4")
    rt = get(me.attributes["rot"].data, "value", len(me.polygons), "i4")
    src = get(me.attributes["src"].data, "vector", len(me.loops) * 2, "f4").reshape(-1, 2) if "src" in me.attributes else None
    out = {}
    for s, mat in enumerate(me.materials):
        r = res[mat.name]
        o = {k: np.zeros((r, r) + sh, t) for k, sh, t in (("P", (3,), "f4"), ("N", (3,), "f4"), ("kind", (), "i4"), ("part", (), "i4"), ("lu", (), "f4"), ("lv", (), "f4"))}
        o["mask"] = np.zeros((r, r), bool)
        o["rot"] = np.zeros((r, r), bool)
        if src is not None:
            o["src"] = np.full((r, r, 2), -1, "f4")
        for t in np.nonzero(mi[tp] == s)[0]:
            q = uv[tl[t]] * r
            q[:, 1] = r - q[:, 1]
            x0, y0 = np.floor(q.min(0) - .5).astype(int)
            x1, y1 = np.ceil(q.max(0) + .5).astype(int)
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, r), min(y1, r)
            a, b, c = q
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-9 or x1 <= x0 or y1 <= y0:
                continue
            X, Y = np.arange(x0, x1) + .5 - a[0], (np.arange(y0, y1) + .5 - a[1])[:, None]
            w1 = (X * (c[1] - a[1]) - Y * (c[0] - a[0])) / det
            w2 = (Y * (b[0] - a[0]) - X * (b[1] - a[1])) / det
            m = (w1 >= -.02) & (w2 >= -.02) & (w1 + w2 <= 1.02)
            if not m.any():
                continue
            iy, ix = np.nonzero(m)
            w1, w2 = w1[m][:, None], w2[m][:, None]
            iy, ix = iy + y0, ix + x0
            p, n = co[tv[t]], cn[tl[t]]
            o["P"][iy, ix] = p[0] + (p[1] - p[0]) * w1 + (p[2] - p[0]) * w2
            o["N"][iy, ix] = n[0] * (1 - w1 - w2) + n[1] * w1 + n[2] * w2
            e1, e2 = p[1] - p[0], p[2] - p[0]
            u1, v1, u2, v2 = b[0] - a[0], a[1] - b[1], c[0] - a[0], a[1] - c[1]
            d = u1 * v2 - u2 * v1
            o["lu"][iy, ix] = max(1e-6, np.linalg.norm(e1 * v2 - e2 * v1) / abs(d))
            o["lv"][iy, ix] = max(1e-6, np.linalg.norm(e2 * u1 - e1 * u2) / abs(d))
            o["kind"][iy, ix], o["part"][iy, ix] = kd[tp[t]], pt[tp[t]]
            o["mask"][iy, ix] = True
            o["rot"][iy, ix] = rt[tp[t]]
            if src is not None:
                q = src[tl[t]]
                o["src"][iy, ix] = q[0] + (q[1] - q[0]) * w1 + (q[2] - q[0]) * w2
        out[mat.name] = o
    return out


_POOL = ThreadPoolExecutor(2)


def _map(img, q, mode="grid-wrap"):
    """Linear lookup in two threads (scipy releases the GIL)."""
    n = q.shape[1]
    o = np.empty(n, "f4")
    st = max(1, n // 8 + 1)
    f = lambda a: ndi.map_coordinates(img, q[:, a:a + st], output=o[a:a + st], order=1, mode=mode, prefilter=False)
    list(_POOL.map(f, range(0, n, st)))
    return o


def _native():
    """Compile heronative.c once; None when no compiler is around."""
    src, lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heronative.c"), os.path.join(CACHE, "heronative.so")
    try:
        if not os.path.exists(lib) or os.path.getmtime(lib) < os.path.getmtime(src):
            subprocess.run(["cc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", src, "-o", lib, "-lm"], check=True, capture_output=True)
        return ctypes.CDLL(lib)
    except Exception as ex:
        print("  numpy fallback:", ex)
        return None


NAT = _native()


def lattice(seed, n=48):
    return rng(("lat", seed)).random((n, n, n)).astype("f4")


_LAT = {}
_ROT = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))[0].astype("f4")


class Canvas:
    def __init__(self, ras, bk):
        self.m = ras["mask"]
        self.shape = self.m.shape
        self.iy, self.ix = np.nonzero(self.m)
        g = lambda k: ras[k][self.iy, self.ix]
        self.P, self.N, self.kind, self.part = g("P"), g("N"), g("kind"), g("part")
        self.N /= np.linalg.norm(self.N, axis=1, keepdims=True) + 1e-9
        self.lu, self.lv = g("lu"), g("lv")
        self.x, self.y, self.z = self.P.T
        self.rot, self.src = g("rot"), g("src") if "src" in ras else None
        n = len(self.iy)
        cov = bk[..., 3] > .5                       # the bake may miss border texels: take the nearest baked one
        idx = ndi.distance_transform_edt(~cov, return_distances=False, return_indices=True)
        bk = bk[idx[0], idx[1]]
        k = bk.shape[0] / self.shape[0]
        q = np.stack([(self.iy + .5) * k - .5, (self.ix + .5) * k - .5])
        b = np.stack([ndi.map_coordinates(bk[..., i], q, order=1, mode="nearest") for i in range(3)], 1)
        self.ao, self.edge, self.aol = b[:, 0], b[:, 1], b[:, 2]
        self.ao, self.aol = self.soft(self.ao, 1.2), self.soft(self.aol, 2)
        self.edge = np.clip(self.soft(self.edge, .8), 0, 1)
        self.fill = ndi.distance_transform_edt(~self.m, return_distances=False, return_indices=True)
        self.inner = ndi.binary_erosion(self.m, iterations=1)
        self.col = np.zeros((n, 3), "f4")
        self.rough, self.metal, self.h = np.full(n, .5, "f4"), np.zeros(n, "f4"), np.zeros(n, "f4")
        self.nx, self.ny = np.zeros(n, "f4"), np.zeros(n, "f4")      # extra slope from scanned normal maps (DirectX)
        self.up = self.N[:, 2]

    # ---- image <-> texel list
    def img(self, a, fill=True):
        o = np.zeros(self.shape + a.shape[1:], "f4")
        o[self.iy, self.ix] = a
        return o[self.fill[0], self.fill[1]] if fill else o

    def soft(self, a, s):
        """Blur that ignores everything outside the charts."""
        o = np.zeros(self.shape, "f4")
        w = o.copy()
        o[self.iy, self.ix], w[self.iy, self.ix] = a, 1
        o, w = ndi.gaussian_filter(o, s), ndi.gaussian_filter(w, s)
        return (o / np.maximum(w, 1e-4))[self.iy, self.ix]

    # ---- fields
    def noise(self, freq, seed, octaves=4, gain=.5, stretch=(1, 1, 1), P=None, ridged=False):
        """Value-noise fBm in object space, about 0..1 with mean .5. freq = features per metre."""
        P = self.P if P is None else P
        ks = [zlib.crc32(f"{seed}{o}".encode()) % 97 for o in range(octaves)]
        for k in ks:
            if k not in _LAT:
                _LAT[k] = lattice(k)
        if NAT:
            fp = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
            P = np.ascontiguousarray(P, "f4")
            L, out = np.stack([_LAT[k] for k in ks]), np.empty(len(P), "f4")
            NAT.fbm(fp(P), ctypes.c_long(len(P)), fp(L), 48, octaves, ctypes.c_float(gain), fp(np.array(stretch, "f4") * np.float32(freq)), fp(np.ascontiguousarray(_ROT)),
                    int(tuple(stretch) == (1, 1, 1)), int(ridged), fp(out))
            return out
        q = P * np.array(stretch, "f4") * freq
        t, amp, tot = 0, 1.0, 0
        for o in range(octaves):
            f = np.floor(q)
            u = q - f
            u = u * u * (3 - 2 * u)
            v = _map(_LAT[ks[o]], (f + u + (3 * o)).T.astype("f4"))
            if ridged:
                v = 1 - np.abs(v * 2 - 1)
            t = t + v * amp
            tot += amp
            amp *= gain
            q = (q @ _ROT if tuple(stretch) == (1, 1, 1) else q) * 2.03
        t = t / tot
        return np.clip((t - .5) * (1 + .28 * octaves) + .5, 0, 1).astype("f4")

    def cells(self, size, seed, warp=0.0, stretch=(1, 1, 1), sel=None):
        """Voronoi on the surface: (distance to the cell border in metres, cell random, distance to the seed)."""
        P = self.P * np.array(stretch, "f4")
        if warp:
            P = P + np.stack([self.noise(1 / size * .7, (seed, i), 2) - .5 for i in range(3)], 1) * warp * size
        sel = np.ones(len(P), bool) if sel is None else sel
        Q = P[sel]
        if not len(Q):
            return np.full(len(P), 9.0, "f4"), np.zeros(len(P), "f4"), np.full(len(P), 9.0, "f4")
        r = rng(("cell", seed))
        area = float((self.lu * self.lv)[sel].sum()) * np.prod(stretch) ** (2 / 3)
        n = int(np.clip(area / size ** 2, 8, 400000))
        S = Q[r.integers(0, len(Q), n * 3)]
        t = cKDTree(S)
        keep = np.ones(len(S), bool)
        for a, b in t.query_pairs(size * .62):      # thin out for even spacing
            if keep[a] and keep[b]:
                keep[b] = False
        S = S[keep]
        d, i = cKDTree(S).query(Q, k=2, workers=2)
        e = np.full(len(P), 9.0, "f4")
        c, f1 = np.zeros(len(P), "f4"), np.full(len(P), 9.0, "f4")
        nb = np.linalg.norm(S[i[:, 0]] - S[i[:, 1]], axis=1) + 1e-9
        e[sel] = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * nb)
        c[sel] = r.random(len(S))[i[:, 0]]
        f1[sel] = d[:, 0]
        return e, c, f1

    def scratches(self, n, seed, lmin, lmax, width=.0002, axis=None, dev=.5):
        """Random scratches drawn in the atlas (metres), 0..1. axis: 0 = along U, 1 = along V, None = any direction."""
        from PIL import ImageDraw
        r = rng(("scr", seed))
        S = 2
        im = Image.new("L", (self.shape[1] * S, self.shape[0] * S), 0)
        d = ImageDraw.Draw(im)
        px = 1 / float(np.median(self.lu)) * S
        for _ in range(n):
            k = r.integers(0, len(self.iy))
            x, y = self.ix[k] * S, self.iy[k] * S
            L = (lmin + r.random() ** 3 * (lmax - lmin)) * px
            a = r.random() * 6.283 if axis is None else (axis * math.pi / 2 + r.normal() * dev)
            c, pts = r.normal() * .5, [(x, y)]
            for j in range(6):
                a += c / 6
                x, y = x + math.cos(a) * L / 6, y + math.sin(a) * L / 6
                pts.append((x, y))
            d.line(pts, fill=int(50 + 205 * r.random()), width=max(1, round(width * px)))
        a = np.asarray(im.resize((self.shape[1], self.shape[0]), Image.BOX), "f4") / 255
        return a[self.iy, self.ix]

    def scan(self, id, tag, tile, off=(0, 0), rot=False, sharp=6):
        """Scanned map, box-projected in object space (tile = metres per repeat); diff comes back linear. None when absent."""
        a = scan_img(id, tag)
        if a is None:
            return None
        w = np.abs(self.N) ** sharp
        w /= w.sum(1, keepdims=True)
        H, W = a.shape[:2]
        o = 0
        for k, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
            if rot:
                i, j = j, i
            c = np.stack([(-self.P[:, j] / tile + off[1] + .31 * k) * H, (self.P[:, i] / tile + off[0] + .17 * k) * W])
            s = np.stack([_map(a[..., ch], c) for ch in range(3)], 1)
            o = o + s * w[:, k:k + 1]
        return o

    def own(self, id, tag):
        """Colour / arm map of a scanned model read through its original UVs (0 where the part is ours)."""
        a = scan_img(id, tag)
        c = np.stack([(1 - self.src[:, 1]) * a.shape[0] - .5, self.src[:, 0] * a.shape[1] - .5])
        o = np.stack([ndi.map_coordinates(a[..., k], c, order=1, mode="nearest") for k in range(3)], 1)
        o[self.src[:, 0] < 0] = 0
        return o

    def own_normal(self, id, amt=1.0):
        """Adds the scan's OpenGL normal map as slope, rotated with the repacked charts and converted to DirectX."""
        n = self.own(id, "nor_gl") * 2 - 1
        ok = self.src[:, 0] >= 0
        z = np.maximum(n[:, 2], .2)
        x, y = n[:, 0] / z, n[:, 1] / z
        x, y = np.where(self.rot, -y, x), np.where(self.rot, x, y)
        self.nx += np.where(ok, x, 0) * amt
        self.ny += np.where(ok, -y, 0) * amt

    # ---- layers
    def lay(self, mask, col=None, rough=None, metal=None, dh=0.0):
        """Blend a layer over the current state. dh in millimetres is added with the mask."""
        m = np.clip(mask, 0, 1).astype("f4")
        if col is not None:
            self.col += (np.asarray(col, "f4") - self.col) * m[:, None]
        if rough is not None:
            self.rough += (rough - self.rough) * m
        if metal is not None:
            self.metal += (metal - self.metal) * m
        self.h += m * dh
        return m

    def tint(self, mask, mul):
        self.col *= 1 + (np.asarray(mul, "f4") - 1) * np.clip(mask, 0, 1)[:, None]

    def save(self, name, ao_mix=.75, nstrength=1.0, alpha=None, ao=None):
        h = self.img(self.h)
        gx = ndi.convolve1d(h, [.5, 0, -.5], axis=1, mode="nearest")
        gy = ndi.convolve1d(h, [.5, 0, -.5], axis=0, mode="nearest")          # downwards
        gx, gy = np.where(self.inner, gx, 0)[self.iy, self.ix], np.where(self.inner, gy, 0)[self.iy, self.ix]
        nx = np.clip(-gx / 1000 / self.lu * nstrength, -1.5, 1.5) + self.nx
        ny = np.clip(-gy / 1000 / self.lv * nstrength, -1.5, 1.5) + self.ny
        l = 1 / np.sqrt(nx * nx + ny * ny + 1)
        n = np.stack([nx * l, ny * l, l], 1) * .5 + .5                         # green down = DirectX
        a0 = np.minimum(self.ao, .25 + .75 * self.aol)
        a0 = a0 if ao is None else a0 * ao
        orm = np.stack([(1 - ao_mix) + ao_mix * a0, np.clip(self.rough, .03, 1), np.clip(self.metal, 0, 1)], 1)
        for tag, a in (("BC", enc(self.col)), ("N", n), ("ORM", orm)):
            im = (np.clip(self.img((np.clip(a, 0, 1) * 255).astype("f4")), 0, 255) + .5).astype("u1")
            if tag == "BC" and alpha is not None:
                im = np.dstack([im, (np.clip(self.img(alpha.astype("f4")), 0, 1) * 255 + .5).astype("u1")])
            p = os.path.join(bs.TEX, f"{name}_{tag}.png")
            Image.fromarray(im).save(p, compress_level=7)
            print(f"  {name}_{tag} {im.shape[0]} {os.path.getsize(p) / 1e6:.1f} MB")


# ------------------------------------------------------------------ shared recipes (k = 0/1 per texel, where the recipe applies)
RUST_D, RUST_M, RUST_L = srgb("#2a160c"), srgb("#5a2f17"), srgb("#784724")


def rust(c, m, seed, f=1.0, dh=.10):
    """Rust as a layer with its own colour variation, blistered relief, matte and non metallic."""
    a, b = c.noise(90 * f, (seed, "ra"), 4), c.noise(420 * f, (seed, "rb"), 3)
    s = c.scan("rusty_metal_04", "diff", .45)
    t = ss(a * .65 + b * .35, .30, .72)[:, None]
    col = RUST_D * (1 - t) + RUST_M * t
    col = col + (RUST_L - col) * (ss(b, .55, .85) * ss(a, .45, .7))[:, None] * .8
    if s is not None:
        l = s.mean(1, keepdims=True) / (s.mean() + 1e-6)
        col = col * (.45 + .55 * l)
    c.h += np.clip(m, 0, 1) * (a * .6 + b * .6 - .3) * dh
    c.lay(m, col, .72 + .22 * b, 0.0, dh * .4)


def chrome(c, k, seed, wear=1.0, warm=.5, base=None):
    """Old nickel-chrome on steel: micro scratches, haze, pin-hole pits, rust in joints and where water sits."""
    n1, n2, n3 = c.noise(7, (seed, 1), 4), c.noise(38, (seed, 2), 4), c.noise(260, (seed, 3), 3)
    b0 = srgb("#d2cdc3") * (1 - warm) + srgb("#b09f86") * warm
    col = b0[None] * (.86 + .24 * n1[:, None])
    if base is not None:
        col = col * base
    haze = ss(n1 * .55 + n2 * .45, .42, .70)
    c.lay(k, col, .10 + .20 * haze + .06 * n3, 1.0)
    film = ss(n2 * .55 + n1 * .35 + (1 - c.aol) * .35 - .10 * (1 - warm), .55, .82)              # brown tarnish film
    c.tint(k * film * .75, (.72, .56, .40))
    c.lay(k * film * .6, rough=.40)
    s1 = c.scratches(int(2600 * wear), (seed, "s"), .004, .06, .0002, axis=0, dev=.5)
    s2 = c.scratches(int(700 * wear), (seed, "t"), .01, .16, .0003, axis=1, dev=.25)
    s = np.clip(s1 + s2, 0, 1) * k
    c.lay(s * .45, rough=.38)
    c.h -= s * .012
    clus = ss(n2 * .5 + n1 * .3 + (1 - c.ao) * .7 + c.edge * .25, .50, .86)
    _, cr, f1 = c.cells(.0032, (seed, "pit"), sel=k > 0)
    r = .00025 + .0011 * cr ** 2 * clus
    on = ss(clus + cr * .35, .45, .75) * k
    c.lay((1 - ss(f1, r * .55, r)) * on * .95, RUST_D * 1.3, .75, .15, -.05)
    c.tint((1 - ss(f1, r, r * 2.6)) * on * .55, (.62, .42, .27))
    bloom = n3 * .20 + n2 * .36 + n1 * .16 + (1 - c.ao) * .75 * wear + (1 - c.aol) * .16 + ss(-c.up, .3, .9) * .05
    m = ss(bloom, .70 - .05 * wear, .82) * k
    c.tint(ss(bloom, .56, .72) * k * .7, (.62, .44, .29))
    c.lay(ss(bloom, .58, .74) * k * .6, rough=.48)
    rust(c, m, seed)
    return m


def dust(c, k, amount, seed, col="#6f6557"):
    """Settled dust on upward faces and in corners."""
    n = c.noise(16, (seed, "d"), 4)
    m = np.clip(ss(c.up, .35, .95) * (.35 + .9 * n) + (1 - c.ao) * .55 * n, 0, 1) * amount * k
    c.lay(m, srgb(col), .85, None)
    c.metal *= 1 - m * .9
    return m


def painted(c, k, seed, top, under, primer="#7a4a38", chips=1.0, edge=1.0, gloss=.38, drip=1.0, metal_under=True, orange=1.0, chip_f=26, bias=-.07):
    """Many-layer brush paint on steel: runs, dirt streaks, chips through an older coat and primer into rust."""
    n1, n2, n3, n4 = c.noise(3.2, (seed, 1), 4), c.noise(chip_f, (seed, 2), 5), c.noise(170, (seed, 3), 3), c.noise(1100, (seed, 4), 2)
    streak = c.noise(34, (seed, 5), 4, stretch=(1, 1, .07))
    top, under = srgb(top), srgb(under)
    col = top[None] * (.80 + .40 * n1[:, None]) * (.90 + .20 * n3[:, None])
    c.lay(k, col, gloss + .16 * n1 + .10 * (n3 - .5), 0.0)
    brush = c.noise(900, (seed, 6), 2, stretch=(1, 1, .03))
    c.h += k * ((n3 - .5) * .05 * orange + (brush - .5) * .022 * orange + (n4 - .5) * .008)
    c.tint(k * ss(streak * .6 + n1 * .4, .48, .72) * .55 * drip, (.60, .58, .50))     # washed-down dirt
    c.lay(k * ss(1 - streak, .55, .85) * ss(n1, .4, .7) * .22 * drip, top * 1.5 + .02, .62)   # chalking
    c.tint(k * ss(1 - c.ao, .12, .65) * .8, (.42, .36, .28))
    c.lay(k * ss(1 - c.ao, .12, .65) * .5, rough=.78)
    c.tint(k * ss(1 - c.aol, .3, .8) * .45, (.60, .56, .48))
    f = n2 * .62 + n3 * .20 + n1 * .18                                      # chips: edges first, then clusters
    v = f + np.clip(c.edge * 2.4 * edge, 0, .34) + (1 - c.ao) * .10 + bias     # bias < 0 keeps open areas intact
    lv = .755 - .055 * chips
    a = ss(v, lv - .012, lv + .004) * k          # old coat shows
    b = ss(v, lv + .030, lv + .045) * k          # primer
    d = ss(v, lv + .055, lv + .085) * k          # bare, rusted
    halo = ss(v, lv - .09, lv) * k
    c.tint(halo * .6, (.70, .56, .42))
    c.lay(halo * .4, rough=.6)
    c.lay(a, under * (.75 + .5 * n3[:, None]), .62, 0, -.07)
    c.lay(b, srgb(primer) * (.7 + .6 * n3[:, None]), .74, 0, -.05)
    if metal_under:
        c.lay(d * ss(c.edge, .10, .3) * ss(n3, .35, .6), srgb("#6f675c"), .42, .85, -.04)
        d = d * (1 - .75 * ss(c.edge, .14, .34) * ss(n3, .40, .62))
    rust(c, d, seed, dh=.12)
    return v, lv, halo


def runs(c, k, src, seed, length=.25, col=None, amount=.7):
    """Stains that run down (-Z) from the texels in src (0..1) along vertical columns of the surface."""
    q = .0022
    sel = (src > .35) & (k > 0)
    if not sel.any():
        return np.zeros(len(src), "f4")
    r = rng((seed, "run"))
    ids = np.nonzero(sel)[0]
    ids = ids[r.random(len(ids)) < min(1, 60000 / len(ids))]
    jit = (c.noise(14, (seed, "w"), 2, stretch=(1, 1, .4)) - .5) * .006
    dom = np.argmax(np.abs(c.N[:, :2]), 1)
    face = dom * 2 + (np.take_along_axis(c.N[:, :2], dom[:, None], 1)[:, 0] > 0)
    kx, ky = np.floor((c.x + jit) / q).astype("i8") + 5000, np.floor((c.y + jit) / q).astype("i8") + 5000
    along, depth = np.where(dom == 0, ky, kx), np.where(dom == 0, kx, ky) // 6
    key = (along * 20000 + depth) * 4 + face
    bz = .004
    zb = np.floor(c.z / bz).astype("i8")
    z0 = zb.min()
    uk, inv = np.unique(key, return_inverse=True)
    H = int(zb.max() - z0 + 2)
    if len(uk) * H > 6e7:
        print("  runs: too many columns", len(uk), H)
        return np.zeros(len(src), "f4")
    g = np.zeros((len(uk), H), "f4")
    np.maximum.at(g, (inv[ids], zb[ids] - z0), src[ids])
    dec = np.exp(-bz / (r.uniform(.3, 1, len(uk)) * length))
    acc = np.zeros(len(uk), "f4")
    for j in range(H - 1, -1, -1):
        acc = np.maximum(acc * dec, g[:, j])
        g[:, j] = acc
    m = g[inv, zb - z0] * (np.abs(c.up) < .75)
    m = c.soft(m.astype("f4"), 1.6) * k
    m = np.clip(m * (.35 + .9 * c.noise(60, (seed, "rb"), 3, stretch=(1, 1, .15))), 0, 1) * amount
    if col is not None:
        c.col *= 1 - m[:, None] * (1 - np.asarray(col, "f4"))
        c.rough += (.68 - c.rough) * m * .5
    return m


def rubber(c, k, seed, base="#1d1b19", dusty="#5b5145", amount=.6):
    n, f = c.noise(14, (seed, 1), 4), c.noise(300, (seed, 2), 3)
    c.lay(k, srgb(base)[None] * (.8 + .5 * f[:, None]), .62 + .2 * f, 0)
    c.lay(k * ss(n * .6 + f * .4 + (1 - c.ao) * .2, .36, .72) * amount, srgb(dusty) * (.7 + .5 * n[:, None]), .88)
    e, _, _ = c.cells(.006, (seed, "c"), .8, sel=k > 0)
    cr = (1 - ss(e, .0001, .00045)) * ss(n, .45, .7) * k
    c.tint(cr * .7, (.35, .33, .3))
    c.h += k * (f - .5) * .03 - cr * .12
