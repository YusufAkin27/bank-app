"""Small DSL for layout JSON files (UE cm, yaw degrees)."""
import json, os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs


class Layout:
    def __init__(self, name, fog=None, post=None):
        self.n = {}
        self.d = {"map": name, "units": "cm", "meshes": [], "lights": [], "decals": [], "actors": [], "volumes": [], "cameras": [],
                  "fog": fog or {"density": .02, "height_falloff": .2, "volumetric": True, "color": [.40, .47, .55]},
                  "post": post or {"exposure_min": -1, "exposure_max": 2, "vignette": .4, "grain": .2, "saturation": .82, "tint_shadows": [.92, 1.0, 1.06]}}

    def _id(self, base):
        base = base.replace("SM_", "").replace("MI_", "")
        self.n[base] = self.n.get(base, 0) + 1
        return f"{base}_{self.n[base]:02d}"

    def mesh(self, asset, x, y, z=0, yaw=0, id=None, rot=None, scale=(1, 1, 1), variant="", tags=(), **kw):
        e = {"id": id or self._id(asset), "asset": asset, "loc": [round(v, 2) for v in (x, y, z)], "rot": list(rot or [0, yaw, 0]), "scale": list(scale),
             "movable": False, "physics": False, "variant": variant, "tags": list(tags)}
        e.update(kw)
        self.d["meshes"].append(e)
        return e

    def actor(self, cls, x, y, z=0, yaw=0, id=None, rot=None, variant="", tags=(), **props):
        e = {"id": id or self._id(cls), "class": cls, "loc": [round(v, 2) for v in (x, y, z)], "rot": list(rot or [0, yaw, 0]), "scale": [1, 1, 1],
             "props": props, "variant": variant, "tags": list(tags)}
        self.d["actors"].append(e)
        return e

    def light(self, type, x, y, z, rot=(0, 0, 0), id=None, variant="", **kw):
        e = {"id": id or self._id("Light"), "type": type, "loc": [x, y, z], "rot": list(rot), "intensity": 0, "unit": "lm", "temperature": 4000, "color": [1, 1, 1],
             "radius": 800, "shadows": True, "volumetric": 1.0, "variant": variant}
        e.update(kw)
        self.d["lights"].append(e)
        return e

    def decal(self, mat, x, y, z, rot, w, h, depth=12, id=None, variant="", tags=(), **kw):
        self.d["decals"].append({"id": id or self._id(mat), "material": mat, "loc": [round(v, 2) for v in (x, y, z)], "rot": list(rot), "size": [depth, w, h], "variant": variant, "tags": list(tags), **kw})

    def volume(self, type, lo, hi, id=None, **props):
        c, e = [(a + b) / 2 for a, b in zip(lo, hi)], [(b - a) / 2 for a, b in zip(lo, hi)]
        self.d["volumes"].append({"id": id or self._id(type.title()), "type": type, "loc": c, "extent": e, "props": props})

    def camera(self, id, loc, rot, fov=74):
        self.d["cameras"].append({"id": id, "loc": list(loc), "rot": list(rot), "fov": fov})

    def door(self, id, x, y, yaw, leaf="SM_Hos_DoorLeaf", frame="SM_Hos_DoorFrame", handle="SM_Hos_DoorHandle", width=105, **p):
        props = dict(FrameMesh=frame, LeafMesh=leaf, HandleMesh=handle, bLocked=False, RequiredKey="None", bStartOpen=False, MaxAngle=100, LeafWidth=width, DoorId=id.replace("Door_", ""), Surface="Metal")
        props.update(p)
        return self.actor("BSDoorActor", x, y, 0, yaw, id=id, **props)

    def save(self):
        ids = [e["id"] for k in ("meshes", "lights", "decals", "actors", "volumes") for e in self.d[k]]
        dup = {i for i in ids if ids.count(i) > 1}
        assert not dup, dup
        D = os.environ.get("BS_LAY_DIR", bs.LAY)          # work-in-progress versions can go elsewhere
        os.makedirs(D, exist_ok=True)
        with open(os.path.join(D, self.d["map"] + ".json"), "w", encoding="utf-8") as f:
            f.write("{\n" + ",\n".join(f" {json.dumps(k)}: " + ("[\n  " + ",\n  ".join(json.dumps(e, ensure_ascii=False) for e in v) + "\n ]" if isinstance(v, list) and v else json.dumps(v, ensure_ascii=False)) for k, v in self.d.items()) + "\n}\n")
        print(self.d["map"], {k: len(v) for k, v in self.d.items() if isinstance(v, list)})
