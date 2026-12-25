"""Numeric camera solve for REF1 (1672 x 941): pixel picks <-> corridor geometry (UE cm). Prints pose, FOV and reprojection error."""
import numpy as np
from scipy.optimize import least_squares

W, H = 1672, 941
J = 1440.0      # x of the pier joint seen at px 497-547; the kit repeats every 360 cm, so this only fixes the origin
PTS = [  # name, pixel, (x, y, z)
    ("sill end at pier 1", (497, 461), (J - 36, 14, 95)), ("pier 1 far edge / dado", (547, 391), (J + 36, 14, 125)),
    ("window 1 far jamb / sill", (447, 455), (J - 50, -20, 98)), ("window 1 rail 1", (447, 304), (J - 52, -20, 152)),
    ("window 1 rail 2", (447, 128), (J - 52, -20, 220)),
    ("window 2 near jamb / head", (547, 88), (J + 50, -20, 286)), ("window 2 far jamb / head", (627, 165), (J + 310, -20, 286)),
    ("window 2 far jamb / sill", (626, 424), (J + 310, -20, 98)), ("pier 2 near edge / dado", (650, 391), (J + 324, 14, 125)),
    ("window 3 near jamb / head", (667, 206), (J + 410, -20, 286)), ("window 3 far jamb / sill", (707, 418), (J + 670, -20, 98)),
]
LINES = [  # points on wall lines whose x is unknown and solved: name, pixel, y, z
    ("skirting foot right, far", (1120, 560), 360, 0), ("skirting foot right, door", (1270, 662), 360, 0),
    ("skirting foot right, front", (1600, 871), 360, 0), ("skirting foot right, edge", (1671, 926), 360, 0),
    ("dado right, far", (1122, 391), 360, 125), ("dado right, edge", (1665, 394), 360, 125), ("ceiling corner right", (1262, 2), 360, 310),
    ("skirting foot left at pier", (465, 712), 14, 0),
]


def project(p, X):
    cx, cy, cz, pitch, yaw, f, sh = p
    a, b = np.radians(pitch), np.radians(yaw)
    F = np.array([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)])
    R = np.array([-np.sin(b), np.cos(b), 0])
    U = np.array([-np.sin(a) * np.cos(b), -np.sin(a) * np.sin(b), np.cos(a)])
    d = np.asarray(X, float) - [cx, cy, cz]
    return np.array([W / 2 + f * (d @ R) / (d @ F), H / 2 - f * (d @ U) / (d @ F) + sh])


def errors(q, shift):
    p = np.append(q[:6], q[6] if shift else 0)
    out = [(n, project(p, X) - px) for n, px, X in PTS]
    out += [(n, project(p, (x, y, z)) - px) for (n, px, y, z), x in zip(LINES, q[7:])]
    return out


if __name__ == "__main__":
    for shift in (False, True):
        x0 = [900, 171, 125, -4.1, -1.5, 1109, 0] + [1720, 1410, 1185, 1160, 1720, 1160, 1430, 1390]
        s = least_squares(lambda q: np.concatenate([e for _, e in errors(q, shift)]) / 4, x0, loss="soft_l1", x_scale=np.maximum(np.abs(x0), 1), max_nfev=3000)
        q, rows = s.x, errors(s.x, shift)
        e = np.array([np.hypot(*v) for _, v in rows])
        print(f"\n{'WITH' if shift else 'NO'} lens shift: loc ({q[0]:.1f}, {q[1]:.1f}, {q[2]:.1f}) pitch {q[3]:.2f} yaw {q[4]:.2f} fov {np.degrees(2 * np.arctan(W / 2 / q[5])):.2f} shift {q[6] if shift else 0:.1f}px"
              f" | RMS {np.sqrt((e ** 2).mean()):.1f}px max {e.max():.1f}px")
        print("  " + "; ".join(f"{n} {a:.0f}" for (n, _), a in zip(rows, e)))
