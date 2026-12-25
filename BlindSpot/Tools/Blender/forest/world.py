"""Single source of truth for the L_Forest terrain. Pure numpy; Blender metres (x ahead, y LEFT, z up).

road   : straight and level for the drive-in (x -60..14, y 0), then bends left and drops into the valley behind the tree
path   : leaves the road on the right between rocks, ~140 m, S-bends up to the gate
yard   : plateau z = YARD_Z, gate at x = GATE_X, facade plane at x = FACADE_X, symmetric about y = AXIS_Y
"""
import os
import numpy as np
from scipy.interpolate import CubicSpline, RBFInterpolator
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
X0, X1, Y0, Y1, RES = -130.0, 230.0, -130.0, 100.0, 0.25

YARD_Z, GATE_X, FACADE_X, AXIS_Y = 17.0, 84.0, 130.0, -12.0
YARD = (GATE_X, FACADE_X, -46.0, 22.0)            # x0 x1 y0 y1
BUILDING = (FACADE_X, FACADE_X + 15.0, -37.0, 13.0)
GATE_W = 5.4
TREE_X = 9.6                                      # trunk axis where it crosses the road centre
ROAD_W, PATH_W = 6.0, 1.7
BOOTH = (90.4, -17.6)                             # centre of the guard booth
AMBULANCE = (101.0, -4.2)

ROAD_P = np.array([(-128, 16, -6), (-105, 8, -3.5), (-82, 2, -1.2), (-62, 0, 0), (-40, 0, 0), (-15, 0, 0), (8, 0, 0), (17, .8, -.2),
                   (26, 5, -1.2), (33, 14, -3), (36, 27, -5.5), (34, 42, -8), (26, 58, -11), (12, 74, -14), (-6, 90, -17)], float)
PATH_P = np.array([(3.6, -2.7, 0), (8, -4.6, .35), (15, -6.7, 1.6), (24, -10.6, 3.6), (33, -20, 6.0), (38, -33, 8.4), (46, -45, 10.6),
                   (59, -50, 12.7), (70, -44, 14.4), (73.5, -32, 15.6), (69.5, -21.5, 16.4), (73.5, -13.6, 16.85), (84, -12, 17.0), (90, -12, 17.0)], float)
# water surfaces (x, y, radius, depth): dips are carved into the ground, flat water planes fill them
PUDDLES = [(87.5, -11.0, 1.9, .07), (91.5, -13.2, 2.3, .08), (95.5, -9.6, 2.1, .07), (98.5, -13.6, 2.6, .08), (104, -10.6, 3.0, .09), (110.5, -14.5, 2.7, .08),
           (114, -9.0, 2.5, .08), (119, -12.6, 2.9, .08), (106, -24, 2.4, .08), (116, -29, 2.6, .08), (97, 6, 2.4, .08), (112, 9, 2.7, .08),
           (6.2, -1.5, 1.3, .07), (5.6, 1.4, 1.5, .07), (-4, 1.6, 1.6, .07), (-14, -1.4, 1.5, .07), (-27, 1.0, 1.7, .07),
           (28.6, -14.8, .75, .09), (39.8, -36.6, .8, .10), (52.5, -48.4, .85, .10), (72.9, -36, .75, .09), (71.2, -16.6, .9, .09)]


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Curve:
    def __init__(self, P, step=.1):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
        cs = CubicSpline(d, P, bc_type="natural")
        q = cs(np.linspace(0, d[-1], int(d[-1] / step)))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]
        self.len = s[-1]
        self.s = np.linspace(0, self.len, int(self.len / step))
        self.p = np.stack([np.interp(self.s, s, q[:, k]) for k in range(3)], 1)
        self.p[:, 2] = np.interp(self.s, s, q[:, 2])
        t = np.gradient(self.p[:, :2], self.s, axis=0)
        self.t = t / np.linalg.norm(t, axis=1, keepdims=True)
        self.n = np.stack([-self.t[:, 1], self.t[:, 0]], 1)      # left
        self.tree = cKDTree(self.p[:, :2])

    def at(self, s):
        """(point xyz, tangent xy, left normal xy) at arc length s."""
        s = np.asarray(s, float)
        f = lambda a: np.stack([np.interp(s, self.s, a[:, k]) for k in range(a.shape[1])], -1)
        t = f(self.t); t = t / np.linalg.norm(t, axis=-1, keepdims=True)
        return f(self.p), t, np.stack([-t[..., 1], t[..., 0]], -1)

    def dist(self, xy):
        """(unsigned distance, signed lateral (+left), arc length)."""
        d, i = self.tree.query(xy)
        q = xy - self.p[i, :2]
        return d, (q * self.n[i]).sum(-1), self.s[i]


road, path = Curve(ROAD_P), Curve(PATH_P)
PATH_LEN = float(path.s[np.argmin(np.abs(path.p[:, 0] - GATE_X) + (path.s < 60) * 99)])


def _noise(seed, wl, shape):
    rng = np.random.default_rng(seed)
    n = gaussian_filter(rng.standard_normal(shape).astype(np.float32), wl / RES / 2.5, mode="wrap")
    return n / n.std()


def _build():
    nx, ny = int((X1 - X0) / RES) + 1, int((Y1 - Y0) / RES) + 1
    C = []
    for s in np.arange(0, road.len, 9):
        p, t, n = road.at(s)
        C.append(p)
        if s < road.s[np.argmin(np.abs(road.p[:, 0] - 0) + (road.p[:, 1] > 20) * 99)]:
            C += [(*(p[:2] + n * 12), p[2] - 5), (*(p[:2] - n * 11), p[2] + 5.5), (*(p[:2] + n * 34), p[2] - 17), (*(p[:2] - n * 30), p[2] + 15)]
        elif p[1] > 6:
            C += [(*(p[:2] + n * 14), p[2] - 5 if p[1] < 30 else p[2] - 6)]
    for s in np.arange(6, PATH_LEN - 14, 7):
        p, t, n = path.at(s)
        C.append(p)
        lo = 3.2 if s < 95 else (1.2 if s < 112 else 3.0)
        C += [(*(p[:2] - n * 7), p[2] + 3.6 * ss(150, 90, s) + .4), (*(p[:2] + n * 8), p[2] - lo)]
    for x in np.arange(GATE_X - 6, 152, 9):
        for y in np.arange(-50, 27, 9):
            C.append((x, y, YARD_Z))
    C += [(50, 4, -7), (56, 20, -4), (50, -8, 0), (62, 2, 5), (64, 24, 4), (70, 40, 6), (90, 45, 10), (120, 48, 14), (60, 55, -6), (90, 80, 2),
          (20, -45, 21), (10, -70, 32), (40, -75, 28), (70, -75, 25), (100, -72, 25), (130, -75, 28), (0, -110, 45), (80, -120, 42), (160, -110, 42),
          (165, -60, 25), (172, -12, 27), (165, 40, 22), (195, -12, 47), (195, -70, 50), (195, 50, 42), (225, -12, 72), (225, 90, 60), (225, -120, 70),
          (-60, -80, 38), (-120, -60, 25), (-120, -120, 45), (-40, 60, -26), (-100, 60, -24), (-60, 95, -36), (30, 95, -22), (-125, 95, -34), (150, 95, 12)]
    C = np.array(C, float)
    _, keep = np.unique(np.round(C[:, :2] / 2.5), axis=0, return_index=True)
    C = C[keep]
    rb = RBFInterpolator(C[:, :2], C[:, 2], kernel="thin_plate_spline", smoothing=2.0, neighbors=60)
    gx, gy = np.meshgrid(np.linspace(X0, X1, nx // 8 + 1), np.linspace(Y0, Y1, ny // 8 + 1), indexing="ij")
    b = gaussian_filter(rb(np.stack([gx.ravel(), gy.ravel()], 1)).reshape(gx.shape), 1.0)
    X, Y = np.meshgrid(np.linspace(X0, X1, nx), np.linspace(Y0, Y1, ny), indexing="ij")
    H = map_coordinates(b, [(X - X0) / (X1 - X0) * (gx.shape[0] - 1), (Y - Y0) / (Y1 - Y0) * (gx.shape[1] - 1)], order=3, mode="nearest")
    xy = np.stack([X.ravel(), Y.ravel()], 1)
    n1, n2, n3 = _noise(1, 9, X.shape), _noise(2, 2.6, X.shape), _noise(3, .9, X.shape)
    rough = .34 * n1 + .085 * n2 + .018 * n3
    dr, _, sr = (a.reshape(X.shape) for a in road.dist(xy))
    dp, lp, sp = (a.reshape(X.shape) for a in path.dist(xy))
    dy = np.hypot(np.maximum(np.maximum(YARD[0] - X, X - 148), 0), np.maximum(np.maximum(YARD[2] - Y, Y - YARD[3]), 0))
    quiet = ss(3.4, 9, dr) * (.12 + .88 * ss(.9, 5, dp)) * ss(0, 6, dy)
    H = H + rough * quiet
    # yard plateau: gently uneven paving that falls towards the drains
    yz = YARD_Z + .035 * _noise(4, 14, X.shape) + .006 * n3
    H = H * ss(0, 9, dy) + yz * (1 - ss(0, 9, dy))
    rz = np.interp(sr, road.s, road.p[:, 2])
    crown = .05 * (1 - np.clip(dr / 3, 0, 1) ** 2) - .16 * np.exp(-((dr - 4.2) / .55) ** 2)
    w = 1 - ss(3.3, 8.5, dr)
    H = H * (1 - w) + (rz + crown + .012 * n2) * w
    pz = np.interp(sp, path.s, path.p[:, 2])
    fade = ss(.5, 4.5, sp) * (1 - ss(PATH_LEN - 4, PATH_LEN, sp))
    prof = -.10 * np.exp(-(dp / .75) ** 2) + .05 * np.exp(-((dp - 1.35) / .45) ** 2) + .022 * n3 * np.exp(-(dp / 1.2) ** 2)
    w = (1 - ss(.9, 4.2, dp)) * fade * ss(2.6, 4.5, dr)
    H = H * (1 - w) + (pz + prof + .05 * n2 * ss(.3, 1.6, dp)) * w
    for x, y, r, d in PUDDLES:
        q = np.hypot(X - x, (Y - y) * 1.25) / r * (1 + .16 * n2)
        H -= d * (1 - ss(.35, 1.15, q))
    os.makedirs(CACHE, exist_ok=True)
    np.save(os.path.join(CACHE, "height.npy"), H.astype(np.float32))
    return H.astype(np.float32)


_H = None


def grid():
    global _H
    if _H is None:
        p = os.path.join(CACHE, "height.npy")
        me = max(os.path.getmtime(os.path.join(HERE, "world.py")), 0)
        _H = np.load(p) if os.path.exists(p) and os.path.getmtime(p) > me else _build()
    return _H


def height(x, y):
    g = grid()
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    c = [((x - X0) / RES).ravel(), ((y - Y0) / RES).ravel()]
    r = map_coordinates(g, c, order=1, mode="nearest").reshape(x.shape)
    return float(r) if r.ndim == 0 else r


def ground_normal(x, y, e=.4):
    n = np.stack([height(x - e, y) - height(x + e, y), height(x, y - e) - height(x, y + e), np.full(np.shape(x), 2 * e)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def path_xy(s):
    return path.at(s)


if __name__ == "__main__":
    from PIL import Image
    H = _build()
    print("path length", PATH_LEN, "road", road.len, "z", H.min(), H.max())
    ps = np.arange(0, PATH_LEN, 5); p = path.at(ps)[0]; z = height(p[:, 0], p[:, 1])
    print("max grade %.2f" % np.abs(np.diff(z) / 5).max())
    g = np.gradient(gaussian_filter(H, 2), RES); sh = np.clip(.5 + (-g[0] * .5 + g[1] * .5) * .6, 0, 1) * (.4 + .6 * (H - H.min()) / np.ptp(H))
    im = np.stack([sh] * 3, -1)
    X, Y = np.meshgrid(np.linspace(X0, X1, H.shape[0]), np.linspace(Y0, Y1, H.shape[1]), indexing="ij"); xy = np.stack([X.ravel(), Y.ravel()], 1)
    im[(road.dist(xy)[0] < 3).reshape(X.shape)] *= (.6, .6, 1); im[(path.dist(xy)[0] < 1).reshape(X.shape)] = (.9, .6, .2)
    c = np.abs((H % 5) - 0) < .15; im[c] *= .6
    im[(X > BUILDING[0]) & (X < BUILDING[1]) & (Y > BUILDING[2]) & (Y < BUILDING[3])] = (.8, .3, .3)
    Image.fromarray((np.clip(im, 0, 1) * 255).astype("u1")).transpose(Image.ROTATE_90).save(os.path.join(CACHE, "map.png"))
