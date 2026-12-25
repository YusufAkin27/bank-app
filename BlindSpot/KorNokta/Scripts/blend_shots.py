"""bs_shots / bs_states in .blend files: helper for the agents that save them and library for the 4K renderer and the delivery check.
Format: KorNokta/Documentation/BLEND_FORMAT.md. Needs bpy (Blender, or the bpy module).
Check a file: python3 blend_shots.py file.blend [file.blend ...]      or      blender -b --python blend_shots.py -- file.blend"""
import fnmatch, json, os, re, sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
KN = os.path.dirname(HERE)
ROOT = os.path.dirname(KN)
BLEND = os.path.join(KN, "Blender")
SHOTS, STATES = "bs_shots", "bs_states"
STATE_NAMES = ("Normal", "FlashlightOn", "FlashlightOff", "PowerCut", "Lightning", "WitnessFar", "WitnessNear", "Cutaway")
NAMES = dict(enumerate("""RefCamera FromFarEnd Middle WindowClose FloorClose WallPaint Ceiling FlashlightOn FlashlightOff PowerCut Lightning
WitnessFar WitnessNear Cutaway Wheelchair WheelMechanism Radiator WindowRain Door207 DoorHandle Fluorescent ForestOutside
WitnessFront WitnessBack WitnessRight WitnessLeft WitnessTop WitnessBottom WitnessHead WitnessNeck WitnessHands WitnessFeet WitnessCloth
WitnessWire WitnessClay WitnessRig WitnessWalk WitnessRun WitnessAttack WitnessSilhouette
PlayerHandRight PlayerHandLeft PlayerJacket PlayerFlashlightGrip PlayerDoorOpen PlayerInspect PlayerFPS""".split(), 1))
KEYS = {"output": str, "camera": str, "state": str, "folder": str, "frame": int, "action": str, "exposure": (int, float), "samples": int,
        "res": list, "override": str, "frames": list}
TYPES = {"Object": "objects", "Light": "lights", "Material": "materials", "World": "worlds", "Collection": "collections", "Camera": "cameras", "Scene": "scenes"}


# ---------------------------------------------------------------- read and write
def read(name, default):
    """Text block first, scene property second."""
    t = bpy.data.texts.get(name)
    raw = t.as_string() if t else bpy.context.scene.get(name)
    if raw is None:
        return default
    v = raw if not isinstance(raw, str) else json.loads(raw)
    if type(v) is not type(default):
        raise ValueError(f"{name} must be a {type(default).__name__}")
    return v


def _write(name, v):
    t = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    t.clear()
    t.write(json.dumps(v, indent=1, ensure_ascii=False))
    t.use_fake_user = True


def shot(output, camera, state="Normal", **kw):
    """Add or replace one shot (key = output)."""
    _write(SHOTS, [s for s in read(SHOTS, []) if s.get("output") != output] + [{"output": output, "camera": camera, "state": state, **kw}])


def state(name, show=(), hide=(), set=()):
    """Add or replace one state."""
    d = read(STATES, {})
    d[name] = {"show": list(show), "hide": list(hide), "set": [list(x) for x in set]}
    _write(STATES, d)


def number(output):
    m = re.match(r"V05_(\d\d)_", output)
    return int(m.group(1)) if m else 0


def folder(s):
    if s.get("folder"):
        return s["folder"]
    n = number(s["output"])
    return "V05_Corridor" if 1 <= n <= 14 else "V05_Props" if 15 <= n <= 22 else "V05_Animations" if 37 <= n <= 39 else "V05_Characters" if 23 <= n <= 47 else ""


# ---------------------------------------------------------------- states
def _matches(pattern):
    if pattern.startswith("C:"):
        return [c for c in bpy.data.collections if fnmatch.fnmatchcase(c.name, pattern[2:])]
    return [o for o in bpy.context.scene.objects if fnmatch.fnmatchcase(o.name, pattern)]


def _target(e):
    """[Type:Name, path, value] -> (owner, key or index, is_item)"""
    kind, _, name = e[0].partition(":")
    if kind not in TYPES:
        raise ValueError(f"unknown type in {e[0]!r}")
    id_ = bpy.context.scene if kind == "Scene" and not name else getattr(bpy.data, TYPES[kind]).get(name)
    if id_ is None:
        raise ValueError(f"{e[0]} does not exist")
    m = re.fullmatch(r"(.*)\[\s*(?:\"((?:[^\"\\]|\\.)*)\"|'([^']*)'|(\d+))\s*\]", e[1], re.S)
    if m:                               # custom property or array element
        key = int(m.group(4)) if m.group(4) is not None else (m.group(2) if m.group(2) is not None else m.group(3))
        return (id_.path_resolve(m.group(1)) if m.group(1) else id_), key, True
    pre, _, attr = e[1].rpartition(".")
    owner = id_.path_resolve(pre) if pre else id_
    if not hasattr(owner, attr):
        raise ValueError(f"{e[0]} has no {e[1]}")
    return owner, attr, False


def _plain(v):
    return tuple(v) if hasattr(v, "__len__") and not isinstance(v, (str, bytes)) else v


def apply_state(name):
    """Apply a state; returns a function that restores the old values."""
    if name == "Normal":
        d = read(STATES, {}).get(name, {})
    else:
        d = read(STATES, {})[name]
    undo = []

    def restore():
        for f in reversed(undo):
            f()
        bpy.context.view_layer.update()
    try:
        for key, val in (("hide", True), ("show", False)):
            for pat in d.get(key, ()):
                hit = _matches(pat)
                if not hit:
                    raise ValueError(f"state {name}: nothing is called {pat!r}")
                for o in hit:
                    undo.append(lambda o=o, v=o.hide_render: setattr(o, "hide_render", v))
                    o.hide_render = val
        for e in d.get("set", ()):
            owner, key, item = _target(e)
            if item:
                undo.append(lambda o=owner, k=key, v=_plain(owner[key]): o.__setitem__(k, v))
                owner[key] = e[2]
            else:
                undo.append(lambda o=owner, k=key, v=_plain(getattr(owner, key)): setattr(o, k, v))
                setattr(owner, key, e[2])
        for o in bpy.context.scene.objects:     # drivers read custom properties only after a tag
            if any(x[0] == "Object:" + o.name for x in d.get("set", ())):
                o.update_tag()
    except Exception:
        restore()
        raise
    bpy.context.view_layer.update()
    return restore


# ---------------------------------------------------------------- check
def images():
    return [i for i in bpy.data.images if i.source in ("FILE", "SEQUENCE", "MOVIE", "TILED") and i.filepath]


def missing_files():
    """External files the open .blend needs and cannot find: [(kind, path)]"""
    out = []
    for i in images():
        p = bpy.path.abspath(i.filepath_raw, library=i.library)
        p1 = p.replace("<UDIM>", "1001").replace("<UVTILE>", "u1_v1")
        if not i.packed_file and not (i.source == "TILED" and len(i.packed_files)) and not os.path.isfile(p1):
            out.append(("image", i.filepath_raw))
    out += [("library", l.filepath) for l in bpy.data.libraries if not os.path.isfile(bpy.path.abspath(l.filepath))]
    out += [("cache", c.filepath) for c in bpy.data.cache_files if not os.path.isfile(bpy.path.abspath(c.filepath))]
    out += [("volume", v.filepath) for v in bpy.data.volumes if v.filepath and not v.packed_file and not os.path.isfile(bpy.path.abspath(v.filepath))]
    return out


def relink():
    """Point missing pictures at a file of the same name in the project (in memory only). Returns the names."""
    done, index = [], {}
    for d in (os.path.join(ROOT, "SourceArt", "Textures"), os.path.join(KN, "Textures")):
        for base, _, fs in os.walk(d):
            for f in fs:
                index.setdefault(f, os.path.join(base, f))
    for kind, p in missing_files():
        q = index.get(os.path.basename(p.replace("\\", "/")))
        for i in images() if kind == "image" and q else ():
            if i.filepath_raw == p and i.source == "FILE":
                i.filepath = q
                i.reload()
                done.append(os.path.basename(q))
    return done


def check(need_shots=True):
    """Problems of the open file as (level, text)."""
    r = []
    E = lambda t: r.append(("error", t))
    W = lambda t: r.append(("warning", t))
    for kind, p in missing_files():
        E(f"missing {kind}: {p}")
    if bpy.data.libraries:
        W("linked libraries: " + ", ".join(l.filepath for l in bpy.data.libraries) + " (append instead)")
    for i in images():
        if i.packed_file:
            continue
        if not i.filepath_raw.startswith("//"):
            E(f"absolute path: {i.filepath_raw}")
        elif "KorNokta/Textures" in bpy.path.abspath(i.filepath_raw).replace("\\", "/"):
            E(f"points at the generated copy KorNokta/Textures: {i.filepath_raw}")
        m = re.search(r"_(BC|E|N|ORM|M|H|AO)(\.\d+)?\.\w+$", os.path.basename(i.filepath_raw.replace("\\", "/")))
        if m:
            data = m.group(1) in ("N", "ORM", "M", "H", "AO")
            cs = i.colorspace_settings.name
            if data and cs in ("sRGB", "AgX Base sRGB", "Filmic sRGB") or not data and cs in ("Non-Color", "Raw"):
                W(f"colour space {cs} is wrong for {i.name}")
    sc = bpy.context.scene
    if sc.view_settings.view_transform != "AgX":
        W(f"view transform is {sc.view_settings.view_transform}, not AgX")
    try:
        shots, states = read(SHOTS, []), read(STATES, {})
    except ValueError as ex:
        E(str(ex))
        return r
    if need_shots and not shots:
        W("no bs_shots: the 4K script skips this file")
    seen = set()
    for s in shots:
        n = s.get("output", "?") if isinstance(s, dict) else "?"
        if not isinstance(s, dict) or not all(isinstance(s.get(k), str) and s[k] for k in ("output", "camera", "state")):
            E(f"shot {n}: output, camera and state are required")
            continue
        for k, v in s.items():
            if k not in KEYS:
                W(f"shot {n}: unknown key {k}")
            elif not isinstance(v, KEYS[k]) or isinstance(v, bool):
                E(f"shot {n}: {k} has the wrong type")
        if n in seen:
            E(f"shot {n} is there twice")
        seen.add(n)
        if not re.fullmatch(r"V05_(\d\d|X)_[A-Za-z0-9_]+", n):
            E(f"shot {n}: bad output name")
        elif number(n) and NAMES.get(number(n)) != n[7:]:
            W(f"shot {n}: BLEND_FORMAT.md calls this number V05_{number(n):02d}_{NAMES.get(number(n), '?')}")
        if not folder(s):
            E(f"shot {n}: needs a folder")
        elif not re.fullmatch(r"[A-Za-z0-9_]+", folder(s)):
            E(f"shot {n}: bad folder")
        o = bpy.data.objects.get(s["camera"])
        if not o or o.type != "CAMERA":
            E(f"shot {n}: no camera {s['camera']!r}")
        if s["state"] != "Normal" and s["state"] not in states:
            E(f"shot {n}: state {s['state']!r} is not in bs_states")
        if s.get("override") not in (None, "clay", "wire"):
            E(f"shot {n}: override must be clay or wire")
        for k in ("res", "frames"):
            if k in s and not (isinstance(s[k], list) and len(s[k]) == 2 and all(isinstance(x, int) for x in s[k])):
                E(f"shot {n}: {k} needs two whole numbers")
        if s.get("action"):
            a, _, b = str(s["action"]).partition(":")
            if a not in bpy.data.objects or b not in bpy.data.actions:
                E(f"shot {n}: action {s['action']!r} not found")
    for n in states:
        try:
            apply_state(n)()
        except Exception as ex:
            E(f"state {n}: {ex}")
    return r


def save(path):
    """Relative texture paths, save under KorNokta/Blender/, print and return the problems. path may be relative to that folder."""
    path = os.path.join(BLEND, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc = bpy.context.scene
    sc.view_settings.view_transform = "AgX"
    bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False, compress=True, relative_remap=True)
    for i in images():
        if not i.packed_file and not i.library and not i.filepath_raw.startswith("//"):
            i.filepath_raw = bpy.path.relpath(bpy.path.abspath(i.filepath_raw), start=os.path.dirname(path)).replace("\\", "/")
    bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False, compress=True, relative_remap=False)
    r = check(need_shots=False)
    if os.path.getsize(path) > 95e6:
        r.append(("error", f"{os.path.getsize(path) / 1e6:.0f} MB: GitHub refuses files over 100 MB"))
    for l, t in r:
        print(f"{l}: {os.path.basename(path)}: {t}")
    return r


def main(files):
    bad = 0
    if files[:1] == ["--json"]:                     # for build_delivery.py
        f = files[1]
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(f), load_ui=False)
        print("@@JSON" + json.dumps({"problems": check(), "shots": [dict(s, folder=folder(s)) for s in read(SHOTS, []) if isinstance(s, dict) and s.get("output")],
                                     "states": sorted(read(STATES, {})), "images": len(images()), "objects": len(bpy.data.objects),
                                     "actions": sorted(a.name for a in bpy.data.actions), "saved_with": ".".join(map(str, bpy.data.version))}))
        return 0
    for f in files:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(f), load_ui=False)
        r = check()
        bad += sum(l == "error" for l, _ in r)
        print(f"{f}: {len(read(SHOTS, []))} shots, {len(read(STATES, {}))} states, {len(images())} images, {len(r)} remarks")
        for l, t in r:
            print(f"  {l}: {t}")
    return bad


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    sys.exit(1 if main(a) else 0)
