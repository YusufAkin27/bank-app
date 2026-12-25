"""Real paint flakes: thin curled shells along the loss edges of the wall textures, built from the masks tex_wall.py leaves in .cache."""
import os
import numpy as np
from PIL import Image
from mathutils import Vector
from hos import HW, WU, CACHE, WALLS

_M = {}


def mask(mat):
    if mat not in _M:
        tag = mat[len("MI_Hos_"):]
        a = Image.open(os.path.join(CACHE, f"wall_{tag}_top.png")).resize((2048, 1024), Image.BILINEAR)      # about 2 mm x 3 mm per pixel
        _M[mat] = np.asarray(a, "f4") / 255
    return _M[mat]


def add_flakes(b, mat, uo, x0, x1, z0=.13, z1=2.4, y=0.0, per_m2=7.0, seed=0):
    """Metres, wall axes as in hos.slab (front face at y, room side = -Y in Blender)."""
    M = mask(mat)
    h, w = M.shape
    r = np.random.default_rng(int(uo * 1000) * 7919 + int(x0 * 100) * 31 + WALLS.index(mat) + seed)
    X = lambda x: ((x / WU + uo) % 1) * w
    Z = lambda z: (1 - z / HW) * h
    at = lambda x, z: M[min(h - 1, max(0, int(Z(z)))), int(X(x)) % w]
    gy, gx = np.gradient(M)
    gx, gz = gx * w / WU, -gy * h / HW
    want, done, tries = int((x1 - x0) * (z1 - z0) * per_m2), [], 0
    while len(done) < want and tries < want * 400:
        tries += 1
        x, z = r.uniform(x0 + .04, x1 - .04), z0 + (z1 - z0) * r.random() ** 1.5
        i, j = int(Z(z)), int(X(x)) % w
        if not .3 < M[i, j] < .7:
            continue
        n = np.array([-gx[i, j], -gz[i, j]])                       # towards the bare side
        l = np.hypot(*n)
        if l < 20 or any((x - a) ** 2 + (z - c) ** 2 < .03 ** 2 for a, c in done):
            continue
        n /= l
        t = np.array([-n[1], n[0]])
        L, D, H = r.uniform(.018, .075), r.uniform(.008, .026), r.uniform(.0025, .0085)
        if r.random() < .15:
            L, D, H = L * 1.6, D * 1.9, H * 1.7                     # a few big sheets hanging off the wall
        ns, nt = 8, 4
        rows, ok = [], True
        k0 = r.uniform(0, 6)
        for a in range(ns + 1):
            s = (a / ns - .5) * L
            p = np.array([x, z]) + t * s
            # march along the normal to the real paint edge
            q = next((p + n * d for d in np.arange(-.014, .0141, .001) if at(*(p + n * (d + .0015))) < .5), None)
            if q is None or not (x0 + .005 < q[0] < x1 - .005 and z0 < q[1] < z1):
                ok = False
                break
            taper = np.sin(np.pi * (a + .35) / (ns + .7)) ** .6
            row = []
            for c in range(nt + 1):
                f = c / nt                                          # 0 at the free edge, 1 where the paint still sticks
                e = q - n * D * f
                if c and at(*e) < .5:
                    ok = False
                lift = H * taper * (1 - f) ** 1.8 * (1 + .35 * np.sin(k0 + a * 1.1)) + .0004
                e2 = e - n * lift * .45 * (1 - f)                   # curls back over itself
                row.append((Vector((e2[0], -(y + lift), e2[1])), (e[0] / WU + uo, e[1] / HW)))
            rows.append(row)
        if not ok:
            continue
        done.append((x, z))
        flip = (rows[1][0][0] - rows[0][0][0]).cross(rows[0][1][0] - rows[0][0][0]).y > 0
        for a in range(ns):
            for c in range(nt):
                q = [rows[a][c], rows[a + 1][c], rows[a + 1][c + 1], rows[a][c + 1]]
                if flip:
                    q = q[::-1]
                b.quad([v[0] for v in q], mat, uv=[v[1] for v in q])
                if c < 2:
                    q = q[::-1]                                     # pale underside of the lifted edge
                    b.quad([v[0] + Vector((0, .0006, 0)) for v in q], "MI_Hos_FlakeBack", uv=[(v[0].x, v[0].z) for v in q])
    return len(done)
