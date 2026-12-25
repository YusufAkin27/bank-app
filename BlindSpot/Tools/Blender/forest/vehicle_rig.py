"""World matrices (Blender) of every vehicle part from .cache/vehicle_parts.json. Used by previews and make_layout.py."""
import json
import math
import os
from mathutils import Matrix, Vector

PJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "vehicle_parts.json")


def parts(speed=0, wiper=0, steer=0, doors=None, trunk=0):
    """[(tag, asset, local 4x4)]. doors: {tag: degrees}; trunk: degrees of lid opening; wiper: sweep degrees."""
    out = []
    for tag, p in json.load(open(PJ)).items():
        M = Matrix.Translation(Vector(p["pivot"]))
        if tag == "SteeringWheel":
            M = M @ Matrix.Rotation(math.radians(24), 4, "Y") @ Matrix.Rotation(math.radians(steer), 4, "X")
        elif tag == "SpeedNeedle":
            M = M @ Matrix.Rotation(math.radians(speed), 4, "X")
        elif tag in ("FuelNeedle", "TempNeedle"):
            M = M @ Matrix.Rotation(math.radians(38 if tag == "FuelNeedle" else 74), 4, "X")
        elif tag.startswith("Wiper"):
            s = math.radians(p["slope"]); n = Vector((math.sin(s), 0, math.cos(s))); x = Vector((0, -1, 0)); y = n.cross(x)
            M = M @ Matrix((x, y, n)).transposed().to_4x4() @ Matrix.Rotation(math.radians(-wiper - 2), 4, "Z")
        elif "yaw_blender" in p:
            M = M @ Matrix.Rotation(math.radians(p["yaw_blender"]), 4, "Z")
        elif tag.startswith("Door"):
            a = (doors or {}).get(tag, 0); M = M @ Matrix.Rotation(math.radians(a if tag.endswith("L") else -a) * -1, 4, "Z")
        elif tag == "TrunkLid":
            M = M @ Matrix.Rotation(math.radians(trunk), 4, "Y")
        out.append((tag, p["asset"], M))
    return out


def ue_rot(M):
    """Blender rotation -> UE [pitch, yaw, roll]."""
    F = Matrix.Diagonal((1, -1, 1)); R = F @ M.to_3x3().normalized() @ F; X, Y, Z = R.col[0], R.col[1], R.col[2]
    p = math.asin(max(-1, min(1, X.z))); y = math.atan2(X.y, X.x)
    sy = Vector((-math.sin(y), math.cos(y), 0)); r = math.atan2(-Y.z, Z.z) if abs(X.z) < .9999 else 0
    if abs(X.z) >= .9999:
        r = math.atan2(-Z.y, -Z.x) if False else 0
    return [round(math.degrees(a), 3) for a in (p, y, r)]
