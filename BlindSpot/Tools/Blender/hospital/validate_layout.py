"""Checks a layout JSON without Unreal. validate_layout.py [L_Hospital ...]
Reports: missing meshes/materials/files, unknown classes and props, duplicate ids, props floating over or sunk into the floor, overlapping
props, blocked or too narrow walkways (player needs 90 cm) and rooms that cannot be reached from the player start or REF1 camera.
Exit code 1 when there are errors. Boxes come from the manifest bounds, so chairs and beds count as solid blocks."""
import glob, json, os, re, sys
import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs

CELL, WALK = 5, 90
STAND = ("SM_Prop_", "SM_Item_")                       # things that must stand on something
WALLED = ("NoticeBoard", "Curtain", "Clock", "Sign", "Poster", "Phone")
IGNORE = ("SM_Ext_", "SM_For_", "SM_Env_", "SM_Sign", "Previs")


def classes():
    """class name -> property names, with inheritance, read from the C++ headers."""
    own, base = {}, {}
    for f in glob.glob(os.path.join(bs.ROOT, "Source", "**", "*.h"), recursive=True):
        s = open(f, encoding="utf-8", errors="ignore").read()
        parts = re.split(r"class\s+(?:\w+_API\s+)?[AU](\w+)\s*(?:final)?\s*:\s*public\s+[AU](\w+)", s)
        for i in range(1, len(parts) - 2, 3):
            base[parts[i]] = parts[i + 1]
            own[parts[i]] = set(re.findall(r"UPROPERTY\([^;]*?\)\s*[\w:<>,\s\*]*?[\s\*>](\w+)\s*(?:=[^;]*|\{[^;]*\})?;", parts[i + 2], re.S))
    def props(c):
        return own.get(c, set()) | (props(base[c]) if c in base else set())
    return {c: props(c) for c in own}


def boxes(e, asset, man, extra=None):
    """World box (lo, hi) of an entry."""
    m = man[asset]
    lo, hi = m.get("min_cm"), m.get("max_cm")
    if not lo:
        return None
    P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) / 100
    M = np.array(bs.ue_matrix(e["loc"], e.get("rot", (0, 0, 0)), e.get("scale", (1, 1, 1))))
    Q = (np.c_[P[:, 0], -P[:, 1], P[:, 2], np.ones(8)] @ M.T)[:, :3] * [100, -100, 100]
    return Q.min(0), Q.max(0)


def check(name, man, mats, cls):
    d = json.load(open(os.path.join(bs.LAY, name + ".json"), encoding="utf-8"))
    err, warn = [], []
    ids, solid, stand = {}, [], []
    items = [(e, e["asset"]) for e in d["meshes"]] + [(e, e["props"][k]) for e in d["actors"] for k in ("Mesh", "BodyMesh") if e.get("props", {}).get(k)]
    for sec in ("meshes", "actors", "lights", "decals", "volumes"):
        for e in d.get(sec, []):
            if e.get("id") in ids:
                err.append(f"duplicate id {e['id']}")
            ids[e.get("id")] = 1
    for e in d["actors"]:
        c, p = e["class"], e.get("props", {})
        if c not in cls and c != "BSPlayerStart":
            err.append(f"{e['id']}: unknown class {c}")
        elif c in cls:
            for k in p:
                if k not in cls[c] and "b" + k not in cls[c]:
                    warn.append(f"{e['id']}: {c} has no property {k}")
        for k, v in p.items():
            if isinstance(v, str) and v.startswith("SM_") and v not in man:
                err.append(f"{e['id']}: missing mesh {v}")
    for e in d.get("decals", []):
        if e["material"] not in mats:
            err.append(f"{e['id']}: missing material {e['material']}")
    for e, a in items:
        if a not in man:
            err.append(f"{e['id']}: missing mesh {a}")
            continue
        if not os.path.exists(os.path.join(bs.ART, man[a]["file"])):
            err.append(f"{a}: file missing {man[a]['file']}")
        for s in man[a].get("slots", []):
            if s not in mats:
                err.append(f"{a}: material {s} has no entry")
        if e.get("variant") == "Previs" or any(k in a for k in IGNORE):
            continue
        b = boxes(e, a, man)
        if b is None:
            continue
        flat = b[1][2] - b[0][2] < 3
        if not flat and b[0][2] < 180 and b[1][2] > 12:
            solid.append((e["id"], a, *b))
        if a.startswith(STAND) and not any(w in a for w in WALLED):
            stand.append((e["id"], a, *b))
    for i, a, lo, hi in stand:
        under = [0.0] + [h[2] for j, _, l, h in solid if j != i and l[0] < (lo[0] + hi[0]) / 2 < h[0] and l[1] < (lo[1] + hi[1]) / 2 < h[1] and h[2] < lo[2] + 8]
        gap = min((lo[2] - u for u in under), key=abs)
        if gap > 1.0:
            err.append(f"{i} ({a}) floats {gap:.1f} cm")
        elif gap < -2.0:
            err.append(f"{i} ({a}) is sunk {-gap:.1f} cm")
    for n, (i, a, lo, hi) in enumerate(stand):
        for j, b, l, h in stand[n + 1:]:
            o = np.minimum(hi, h) - np.maximum(lo, l)
            if (o > 4).all():
                warn.append(f"{i} and {j} overlap by {o.round().tolist()} cm")
    # walkable space: floor meshes minus solid boxes (door leaves are ignored: they move)
    fl = [boxes(e, a, man) for e, a in items if "Floor" in a and a in man]
    fl = [b for b in fl if b]
    if fl:
        lo, hi = np.min([b[0] for b in fl], 0)[:2], np.max([b[1] for b in fl], 0)[:2]
        nx, ny = ((hi - lo) / CELL).astype(int) + 1
        free = np.zeros((nx, ny), bool)
        rng = lambda b: tuple(slice(max(0, int((b[0][k] - lo[k]) / CELL)), max(0, int(np.ceil((b[1][k] - lo[k]) / CELL)))) for k in (0, 1))
        for b in fl:
            free[rng(b)] = True
        doors = [e for e in d["actors"] if e["class"] == "BSDoorActor"]
        for i, a, l, h in solid:
            if "WallDoor" in a:                       # leave the opening free (x 40..160 of the module)
                e = next(e for e, _ in items if e["id"] == i)
                m = dict(man[a])
                for x0, x1 in ((0, 45), (155, 200)):
                    man["_t"] = {"min_cm": [x0, m["min_cm"][1], 0], "max_cm": [x1, m["max_cm"][1], 300]}
                    free[rng(boxes(e, "_t", man))] = False
                man.pop("_t", None)
            else:
                free[rng((l, h))] = False
        dist = ndi.distance_transform_edt(np.pad(free, 1))[1:-1, 1:-1] * CELL
        ok = dist * 2 >= WALK - CELL
        lab, n = ndi.label(ok)
        st = next((e["loc"] for e in d["actors"] if e["class"] == "BSPlayerStart"), None) or (d["cameras"][0]["loc"] if d["cameras"] else [*lo, 0])
        i, j = (int((st[k] - lo[k]) / CELL) for k in (0, 1))
        near = ndi.distance_transform_edt(~ok, return_indices=True)[1][:, min(max(i, 0), nx - 1), min(max(j, 0), ny - 1)] if ok.any() else (0, 0)
        home = lab[tuple(near)]
        reach = ndi.binary_dilation(lab == home, iterations=int(WALK / 2 / CELL)) & free
        area = lambda m: m.sum() * CELL * CELL / 1e4
        print(f"  free floor {area(free):.1f} m2, reachable {area(reach):.1f} m2")
        parts, k = ndi.label(free & ~reach)
        for q in range(1, k + 1):
            m = parts == q
            if area(m) > 2.0:
                c = np.argwhere(m).mean(0) * CELL + lo
                err.append(f"unreachable area of {area(m):.1f} m2 around ({c[0]:.0f}, {c[1]:.0f})")
        for e in doors:
            if e["props"].get("bLocked"):
                continue
            c = np.array(bs.ue_matrix(e["loc"], e["rot"]) @ bs.Vector((.52, 0, 0))) * [100, -100, 100]
            i, j = (int((c[k] - lo[k]) / CELL) for k in (0, 1))
            if 0 <= i < nx and 0 <= j < ny and not reach[max(0, i - 6):i + 7, max(0, j - 6):j + 7].any():
                err.append(f"{e['id']}: opening is not reachable")
    print(f"{name}: {len(err)} errors, {len(warn)} warnings")
    for x in sorted(set(err)):
        print("  ERROR", x)
    for x in sorted(set(warn)):
        print("  warn ", x)
    return len(err)


if __name__ == "__main__":
    man, mats = bs.load_manifests()
    cls = classes()
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or ["L_Hospital", "L_Test_Corridor"]
    sys.exit(1 if sum(check(n, man, mats, cls) for n in names) else 0)
