"""Reads and cross-checks everything the editor steps consume. Pure Python: this is the --dry-run.

C++ headers are parsed (UPROPERTY names and types) so that a layout prop that no class has is found here, not in the editor."""
import csv
import json
import re
from fnmatch import fnmatch
from functools import cached_property

from bs_common import ART, ROOT, SURFACES, char_folder, is_lfs_pointer, map_path, mesh_folder
from bs_masters import MASTERS, SPECIAL_SCALARS

TABLES = ROOT / "Content" / "BlindSpot" / "Data" / "Tables"
TEXTURE_SUFFIX = ("BC", "N", "ORM", "H", "E", "M")
LAYOUT_CLASS_ALIASES = {"BSPlayerStart": "PlayerStart"}
ENGINE_PROPS = {"PlayerStart": {"PlayerStartTag": "FName"}}
PROP_ALIASES = {("PlayerStart", "StartTag"): "PlayerStartTag"}
EXTRA_SCALARS = {"Roughness", "Metallic"}  # harmless on masters that take them from a texture

SECTIONS = ("meshes", "lights", "decals", "actors", "volumes", "cameras")
# "Wanted minimum" of section 4 in REQUIREMENTS.md
HORROR_MINIMUM = {
    "L_Hospital": {"HT_Phone": 1, "HT_TV": 1, "HT_Clock": 1, "HT_Typewriter": 1, "HT_Figure": 2, "HT_FaceWindow": 1, "HT_Window": 1, "HT_Wall": 2, "HT_ArmShadow": 1, "HT_ElifBack": 1,
                   "HT_WritingOld": 1, "HT_WritingNew": 1, "HT_PhotoOld": 1, "HT_PhotoNew": 1, "HT_Wheelchair": 1, "HT_Chair": 1, "HT_Mirror": 1},
    "L_Forest": {"HT_Figure": 2, "HT_Phone": 1, "HT_Radio": 1},
}
FRAGMENT_TARGETS = {"corridor": ("L_Hospital", "L_Test_Corridor"), "hospital": ("L_Hospital",), "forest": ("L_Forest",)}
# V05_BRIEF sections 15 and 14: every clip is A_Wit_<name> or A_Ply_<name>
ANIMATIONS = {
    "A_Wit_": "Idle_Normal Idle_Breathing Idle_Twitch Idle_HeadTilt Walk_Slow Walk_Stalk Walk_Investigate Run_Chase Turn_Left Turn_Right Turn_180 Look_Up Look_Down Listen Reach "
              "Open_Door Inspect_Locker Search_Under_Bed Crouch Crawl Stand_Up Attack Grab Retreat Disappear".split(),
    "A_Ply_": "Idle Walk Run Flashlight_Hold Flashlight_Toggle Battery_Change Door_Grip Door_Push Drawer_Open Key_Use Pickup Photo_Inspect Document_Read Locker_Hide Recoil".split(),
}
# Names BSCreatureAnimInstance.cpp loads -> V05 clip that is imported under this name too when no file of that name exists
ANIMATION_ALIASES = {"A_Wit_Idle": "A_Wit_Idle_Normal", "A_Wit_Walk": "A_Wit_Walk_Stalk", "A_Wit_Run": "A_Wit_Run_Chase", "A_Wit_Search": "A_Wit_Walk_Investigate",
                     "A_Wit_Observe": "A_Wit_Idle_HeadTilt", "A_Wit_InspectLocker": "A_Wit_Inspect_Locker"}
BUILTIN_MATERIALS = {"MI_FX_Dust": {"master": "M_Dust", "surface": "Default", "status": "final"}}  # used by bs_maps


class Source:
    def __init__(self):
        self.errors, self.warnings, self._textures, self._full = [], [], None, True

    def err(self, m):
        self.errors.append(m)

    def warn(self, m):
        self.warnings.append(m)

    def _json(self, p):
        try:
            return json.loads(p.read_text("utf-8"))
        except Exception as e:
            self.err(f"{p.relative_to(ROOT)}: {e}")
            return {}

    # ------------------------------------------------------------ inputs
    @cached_property
    def _manifests(self):
        d = ART / "Manifests"
        # *_hero files come last and replace entries of the same name.
        return {p.stem: self._json(p) for p in sorted(d.glob("*.json"), key=lambda p: (p.stem.endswith("_hero"), p.name))} if d.exists() else {}

    @cached_property
    def materials(self):
        out = {k: dict(v) for k, v in BUILTIN_MATERIALS.items()}
        for stem, m in self._manifests.items():
            if stem.startswith("materials"):
                for k, v in m.items():
                    if k in out and out[k] != v and not stem.endswith("_hero") and k not in BUILTIN_MATERIALS:
                        self.warn(f"{k}: defined twice, {stem} wins")
                    out[k] = v
        # Decal materials do not render on free-standing geometry: rain cards get the rain shader.
        on_mesh = {s for i in self.meshes.values() for s in i.get("slots", [])}
        for k in on_mesh & set(out):
            if out[k].get("master") == "M_Decal" and "Rain" in k:
                keep = {x: v for x, v in out[k].get("scalars", {}).items() if x == "EmissiveStrength"}
                out[k] = {**out[k], "master": "M_Rain", "textures": {}, "scalars": keep}
        return out

    @cached_property
    def meshes(self):
        """name -> info for every entry with a file; `kind` is static, skeletal or animation."""
        out = {}
        for stem, m in self._manifests.items():
            if not stem.startswith("meshes"):
                continue
            for k, v in m.items():
                if not isinstance(v, dict) or "file" not in v:
                    continue
                kind = v.get("type") or v.get("kind") or ("skeletal" if k.startswith("SK_") else "animation" if k.startswith(("AS_", "A_", "AN_")) else "static")
                if k in out and not stem.endswith("_hero"):
                    self.warn(f"{k}: defined twice, {stem} wins")
                out[k] = {**v, "kind": kind, "manifest": stem}
                anims = v.get("animations") or {}
                if isinstance(anims, list):
                    anims = {(a if isinstance(a, str) else a["name"]): ({} if isinstance(a, str) else a) for a in anims}
                for a, info in anims.items():
                    if isinstance(info, dict) and info.get("file"):
                        out[a] = {"folder": v.get("folder"), **info, "kind": "animation", "mesh": k, "manifest": stem}
        for old, new in ANIMATION_ALIASES.items():
            if old not in out and new in out:
                out[old] = {**out[new], "alias_of": new}
        return out

    @cached_property
    def audio(self):
        return self._manifests.get("audio", {})

    @cached_property
    def layouts(self):
        d = ART / "Layouts"
        out = {p.stem: self._json(p) for p in sorted(d.glob("*.json"))} if d.exists() else {}
        for p in sorted((d / "fragments").glob("*.json")):
            self._merge(p.stem, self._json(p), out)
        return out

    def _merge(self, stem, frag, layouts):
        """Adds SourceArt/Layouts/fragments/<stem>.json to its layouts: `layouts` in the file, else by the name prefix.
        `replaces` lists mesh assets the fragment supersedes. Entries whose id is already there are left out."""
        if not any(isinstance(frag.get(s), list) for s in SECTIONS):
            return  # a data file, not a fragment
        targets = frag.get("layouts") or [t for k, v in FRAGMENT_TARGETS.items() if stem.startswith(k) for t in v]
        if not targets:
            self.warn(f"fragment {stem}: no `layouts` list, not used")
        for t in targets:
            L = layouts.get(t)
            if not L:
                continue
            gone, own = set(frag.get("replaces", [])), {x.get("id") for x in frag.get("meshes", [])}
            L["meshes"] = [m for m in L.get("meshes", []) if m.get("asset") not in gone or m.get("id") in own]
            have = {e.get("id") for s in SECTIONS for e in L.get(s, [])}
            for s in SECTIONS:
                if isinstance(frag.get(s), list):
                    L[s] = L.get(s, []) + [e for e in frag[s] if e.get("id") not in have]
            for k in ("fog", "post", "dust"):
                if k in frag:
                    L.setdefault(k, frag[k])

    def restrict(self, names):
        """Keep only these layouts and the assets they use (corridor preview)."""
        self._full = False
        for n in [n for n in self.layouts if n not in names]:
            del self.layouts[n]
        words = set()

        def walk(v):
            if isinstance(v, str):
                words.add(v)
            elif isinstance(v, (list, dict)):
                for x in v.values() if isinstance(v, dict) else v:
                    walk(x)

        walk(self.layouts)
        words |= {q["asset"] for k in words & set(self.meshes) for q in self.meshes[k].get("assembly", [])}
        meshes = {k: v for k, v in self.meshes.items() if k in words and v["kind"] == "static"}
        mats = {k: v for k, v in self.materials.items() if k in words or k in BUILTIN_MATERIALS or any(k in m.get("slots", []) for m in meshes.values())}
        tex = {t for m in mats.values() for t in m.get("textures", {}).values()}
        self._textures = {k: v for k, v in self.texture_files().items() if k in tex}
        self.__dict__.update(meshes=meshes, materials=mats, audio={}, tables={})

    @cached_property
    def tables(self):
        out = {}
        for p in sorted(TABLES.glob("DT_*.csv")) if TABLES.exists() else []:
            with p.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f))
            out[p.stem] = {"path": p, "header": rows[0] if rows else [], "rows": rows[1:]}
        return out

    # ------------------------------------------------------------ C++
    @cached_property
    def cpp(self):
        """classes: name (no prefix) -> {props, base}; structs likewise; enums -> values."""
        classes, structs, enums = {}, {}, {}
        for h in (ROOT / "Source").rglob("*.h"):
            t = re.sub(r"/\*.*?\*/", "", h.read_text("utf-8", errors="replace"), flags=re.S)
            t = re.sub(r"//[^\n]*", "", t)
            for m in re.finditer(r"enum class E(\w+)\s*:\s*\w+\s*\{([^}]*)\}", t):
                enums[m[1]] = [re.split(r"[\s=(]", v.strip())[0] for v in m[2].split(",") if v.strip()]
            heads = [(m.start(), m) for m in re.finditer(r"\b(class|struct)\s+(?:\w+_API\s+)?([AUF])(\w+)(?:\s+final)?\s*(?::\s*public\s+(\w+))?[^;{(]*\{", t)]
            for i, (pos, m) in enumerate(heads):
                part = t[pos:heads[i + 1][0] if i + 1 < len(heads) else len(t)]
                props = {}
                for q in re.finditer(r"UPROPERTY\(((?:[^()]|\([^()]*(?:\([^()]*\)[^()]*)*\))*)\)\s*([\w:]+(?:<[^;=]*?>)?\s*\*?)\s+(\w+)", part):
                    props[q[3]] = {"type": q[2].strip(), "edit": "Edit" in q[1] and "EditDefaultsOnly" not in q[1]}
                (structs if m[1] == "struct" else classes)[m[3]] = {"props": props, "base": (m[4] or "")[1:]}
        return {"classes": classes, "structs": structs, "enums": enums}

    def class_props(self, name):
        out = dict(ENGINE_PROPS.get(name, {}))
        out = {k: {"type": v, "edit": True} for k, v in out.items()}
        while name in self.cpp["classes"]:
            c = self.cpp["classes"][name]
            out = {**c["props"], **out}
            name = c["base"]
        return out

    def row_struct(self, table):
        """Row struct (no prefix) whose fields match the CSV header best."""
        head = set(self.tables[table]["header"][1:])
        best = max(((len(head & set(s["props"])) - .01 * len(set(s["props"]) - head), n) for n, s in self.cpp["structs"].items() if s["base"] == "TableRowBase"), default=(0, None))
        return best[1] if best[0] > 0 else None

    # ------------------------------------------------------------ checks
    def texture_files(self):
        if self._textures is None:
            self._textures = {p.stem: p for p in sorted((ART / "Textures").rglob("T_*.png"))} if (ART / "Textures").exists() else {}
        return self._textures

    def asset_path(self, name):
        """/Game path of a mesh, material, texture or character by its short name; None when unknown."""
        if name.startswith("/"):
            return name
        if name in self.meshes:
            i = self.meshes[name]
            return f"{mesh_folder(name, i) if i['kind'] == 'static' else char_folder(name, i)}/{name}"
        if name in self.materials:
            return f"/Game/BlindSpot/Materials/Instances/{name}"
        if name in self.texture_files():
            return f"/Game/BlindSpot/Textures/{name}"
        return None

    @cached_property
    def required(self):
        """map -> {"ids": {pattern: class or marker}, "areas": [...]} from the tables of SourceArt/Layouts/REQUIREMENTS.md."""
        p = ART / "Layouts" / "REQUIREMENTS.md"
        out = {}
        for part in re.split(r"^## ", p.read_text("utf-8"), flags=re.M) if p.exists() else []:
            m = re.match(r"[\d.]+\s*(L_\w+)", part)
            if not m:
                continue
            ids = {}
            for cell, cls in re.findall(r"^\|\s*(`[^|]*)\|([^|]*)\|", part, re.M):
                span = re.fullmatch(r"\s*`(\w+?)(\d+)`\.\.`\1(\d+)`\s*", cell)
                names = [f"{span[1]}{i}" for i in range(int(span[2]), int(span[3]) + 1)] if span else []
                for t in [] if span else re.findall(r"`([^`]+)`", cell):
                    q = re.fullmatch(r"(\w+?)(\d+)\.\.(\d+)", t)
                    names += [f"{q[1]}{i}" for i in range(int(q[2]), int(q[3]) + 1)] if q else [t]
                ids.update({n: cls.strip() for n in names})
            a = re.search(r"^Areas[^:\n]*: ([^\n]*?)(?:\. |\.$)", part, re.M)
            out[m[1]] = {"ids": ids, "areas": re.findall(r"`(\w+)`", a[1]) if a else []}
        return out

    def missing(self, name, have=None):
        """Required ids and areas a layout (or the tags found in the built map) does not have."""
        want = self.required.get(name)
        if not want:
            return []
        L = self.layouts[name]
        entries = [e for s in SECTIONS for e in L.get(s, [])]
        have = have if have is not None else {t for e in entries for t in (e.get("id"), *e.get("tags", []))}
        lost = [f"{i} ({c.split(' or ')[0]})" for i, c in want["ids"].items() if not any(fnmatch(str(h), i) for h in have)]
        areas = {v.get("props", {}).get("AreaId") for v in L.get("volumes", []) if v.get("type") == "area"}
        lost += [f"area {a}" for a in want["areas"] if a not in areas]
        for tag, n in HORROR_MINIMUM.get(name, {}).items():
            got = sum(str(h).startswith(tag) for h in have)
            if got < n:
                lost.append(f"{tag} x{n - got}")
        return lost

    def check(self):
        self.check_materials()
        self.check_meshes()
        self.check_audio()
        self.check_tables()
        for n in self.layouts:
            self.check_layout(n)
        self.check_ini()
        if self._full:
            self.check_code_paths()
        return self

    def check_code_paths(self):
        """Every /Game/BlindSpot path in Source/ and Config/ must be something this pipeline creates."""
        made = {self.asset_path(n) for n in [*self.meshes, *self.materials, *self.texture_files()]}
        made |= {f"/Game/BlindSpot/Materials/{'' if 'folder' in m else 'Master/'}{n}" for n, m in MASTERS.items()}
        made |= {"/Game/BlindSpot/Materials/MPC_Weather", "/Game/BlindSpot/Materials/MPC_BlindSpot", "/Game/BlindSpot/Data/IES_Flashlight"}
        made |= {f"/Game/BlindSpot/Data/{t}" for t in self.tables} | {map_path(m) for m in self.layouts}
        made |= {f"/Game/BlindSpot/{f[:-4]}" for a in self.audio.values() for f in a["files"]}
        lost = {}
        for p in [*(ROOT / "Source").rglob("*.cpp"), *(ROOT / "Source").rglob("*.h"), *(ROOT / "Config").glob("*.ini")]:
            for ref in re.findall(r"(/Game/BlindSpot/[\w/]+)(?=[.\"'),])", p.read_text("utf-8", errors="replace")):
                if ref not in made and not ref.endswith("/") and "_" in ref.rsplit("/", 1)[-1]:
                    lost.setdefault(ref, p.name)
        for ref, f in sorted(lost.items()):
            self.warn(f"{f} expects {ref}, which is not produced (yet)")

    def check_materials(self):
        tex = self.texture_files()
        for p in tex.values():
            if is_lfs_pointer(p):
                self.err("textures are Git LFS pointers: run 'git lfs pull'")
                break
        used = set()
        for k, m in self.materials.items():
            spec = MASTERS.get(m.get("master"))
            if not spec:
                self.err(f"{k}: unknown master {m.get('master')}")
                continue
            for key, t in m.get("textures", {}).items():
                used.add(t)
                if t not in tex and not (ROOT / "Tools/Editor/DefaultTextures" / f"{t}.png").exists():
                    self.err(f"{k}: texture {t} has no file")
                if key not in spec["textures"]:
                    self.warn(f"{k}: {m['master']} ignores texture slot {key}")
            for s in m.get("scalars", {}):
                if s not in spec["scalars"] and s not in SPECIAL_SCALARS and s not in EXTRA_SCALARS:
                    self.warn(f"{k}: {m['master']} has no scalar {s}")
            for v in m.get("vectors", {}):
                if v not in spec["vectors"]:
                    self.warn(f"{k}: {m['master']} has no vector {v}")
            if m.get("surface", "Default") not in SURFACES:
                self.err(f"{k}: surface {m['surface']} is not in EBSSurface")
        for t in sorted(set(tex) - used):
            if t.rsplit("_", 1)[-1] not in ("H", "M"):
                self.warn(f"texture {t} is not used by any material")

    def check_meshes(self):
        for k, m in self.meshes.items():
            p = ART / m["file"]
            if not p.exists():
                self.err(f"{k}: {m['file']} is missing")
            elif is_lfs_pointer(p):
                self.err("meshes are Git LFS pointers: run 'git lfs pull'")
            for s in m.get("slots", []):
                if s not in self.materials:
                    self.err(f"{k}: material {s} is not in any materials_*.json")
            if any(self.materials.get(x, {}).get("master") == "M_Decal" for x in m.get("slots", [])):
                self.warn(f"{k}: M_Decal on a mesh only shows on top of opaque surfaces behind it")
            if m["kind"] == "static":
                if len(m.get("bounds_cm", [])) != 3:
                    self.err(f"{k}: bounds_cm missing")
                if m.get("collision") not in ("box", "complex", "none", "convex"):
                    self.err(f"{k}: collision {m.get('collision')!r}")
                if m.get("physics") and m.get("collision") in ("complex", "none"):
                    self.err(f"{k}: a physics mesh needs simple collision, not {m['collision']!r}")
            elif m["kind"] == "animation" and m.get("mesh") and m["mesh"] not in self.meshes:
                self.err(f"{k}: skeletal mesh {m['mesh']} is unknown")
            if m.get("assembly"):
                self.check_assembly(k, m)
            for f in m.get("lods", []):
                if isinstance(f, str) and not (ART / f).exists():
                    self.err(f"{k}: {f} is missing")
        if self._full:
            self.check_animations()

    def check_assembly(self, name, m):
        """Moving parts: known assets, pivot on the axis, and together as big as the complete mesh."""
        lo, hi, seen, whole = [1e9] * 3, [-1e9] * 3, set(), True
        for n, q in enumerate(m["assembly"]):
            p = self.meshes.get(q.get("asset"))
            who = f"{name}, part {q.get('name', n)}"
            if not p:
                self.err(f"{who}: mesh {q.get('asset')} is not in any manifest")
                whole = False
                continue
            if n and q.get("parent") and q["parent"] not in seen:
                self.err(f"{who}: parent {q['parent']} must come earlier in the list")
            seen.add(q.get("name", q["asset"]))
            axis = q.get("axis")
            if axis is not None and axis not in ("X", "Y", "Z"):
                self.err(f"{who}: axis must be X, Y or Z")
            if n and axis is None:
                self.warn(f"{who}: no axis given")
            if "min_cm" not in p or "max_cm" not in p or any(q.get("rot") or []):
                whole = False
                continue
            for i in range(3):
                a, b = p["min_cm"][i], p["max_cm"][i]
                if q.get("spin") and axis in ("X", "Y", "Z") and i != "XYZ".index(axis) and abs(a + b) / 2 > max(.03 * (b - a), .3):
                    self.err(f"{who}: turns around {axis} but its pivot is {abs(a + b) / 2:.1f} cm off centre in {'XYZ'[i]}")
                lo[i], hi[i] = min(lo[i], a + q.get("loc", (0, 0, 0))[i]), max(hi[i], b + q.get("loc", (0, 0, 0))[i])
        if whole and any(abs(h - l - w) > max(.02 * w, .5) for l, h, w in zip(lo, hi, m.get("bounds_cm", [0] * 3))):
            self.err(f"{name}: its parts together measure {[round(h - l, 1) for l, h in zip(lo, hi)]} cm, the complete mesh {m.get('bounds_cm')}")

    def check_animations(self):
        have = {k for k, m in self.meshes.items() if m["kind"] == "animation"}
        for pre, names in ANIMATIONS.items():
            lost = [n for n in names if pre + n not in have]
            if lost:
                self.warn(f"{len(names) - len(lost)} of {len(names)} {pre}* clips of the V05 brief exist; missing: {', '.join(lost)}")
        for p in (ROOT / "Source").rglob("*.cpp"):
            for n in set(re.findall(r'TEXT\("(A_[A-Z][a-z]+_\w+)"\)', p.read_text("utf-8", errors="replace"))):
                if n not in have:
                    self.err(f"{p.name} plays {n}, which no manifest has")
        for k in sorted(have):
            if "seconds" not in self.meshes[k] or "loop" not in self.meshes[k]:
                self.warn(f"{k}: `seconds` and `loop` should be in the manifest")

    def check_audio(self):
        for k, a in self.audio.items():
            for f in a["files"]:
                if not (ART / f).exists():
                    self.err(f"audio {k}: {f} is missing")

    def check_tables(self):
        for t, d in self.tables.items():
            s = self.row_struct(t)
            if not s:
                self.err(f"{t}: no FTableRowBase struct in Source/ fits its header {d['header']}")
                continue
            fields = self.cpp["structs"][s]["props"]
            for c in d["header"][1:]:
                if c not in fields:
                    self.err(f"{t}: column {c} is not a field of F{s}")
            names = [r[0] for r in d["rows"] if r]
            for n in sorted({n for n in names if names.count(n) > 1}):
                self.err(f"{t}: row {n} appears twice")
            for r in d["rows"]:
                if len(r) != len(d["header"]):
                    self.err(f"{t}: row {r[:1]} has {len(r)} cells instead of {len(d['header'])}")
                for cell in r:
                    for ref in re.findall(r"/Game/BlindSpot/[\w/]+", cell):
                        self._check_ref(f"{t}.{r[0]}", ref)
        cues = {r[0]: dict(zip(self.tables["DT_AudioCues"]["header"], r)) for r in self.tables.get("DT_AudioCues", {}).get("rows", []) if r}
        for c, r in cues.items():
            if c in self.audio and (r.get("bLoop", "").lower() == "true") != self.audio[c]["loop"]:
                self.warn(f"DT_AudioCues {c}: bLoop={r.get('bLoop')} but audio.json says loop={self.audio[c]['loop']}")

    def _check_ref(self, who, ref):
        name = ref.rsplit("/", 1)[-1]
        if ref.startswith("/Game/BlindSpot/Audio/"):
            files = {f"/Game/BlindSpot/{f[:-4]}" for a in self.audio.values() for f in a["files"]}
            if ref not in files:
                self.err(f"{who}: no sound {ref}")
        elif name.startswith(("SM_", "SK_", "MI_", "T_")):
            p = self.asset_path(name)
            if p is None:
                self.err(f"{who}: unknown asset {ref}")
            elif p != ref:
                self.err(f"{who}: {ref} should be {p}")

    def _check_value(self, where, typ, v):
        if isinstance(v, str) and v.startswith(("SM_", "SK_", "MI_", "T_")) and ("Ptr<" in typ or "ObjectPtr" in typ or typ.endswith("*")):
            if self.asset_path(v) is None:
                self.err(f"{where}: unknown asset {v}")
        m = re.fullmatch(r"(?:TEnumAsByte<)?E(\w+)>?", typ)
        if m and m[1] in self.cpp["enums"] and v not in self.cpp["enums"][m[1]]:
            self.err(f"{where}: {v!r} is not a value of E{m[1]}")
        if typ == "bool" and not isinstance(v, bool):
            self.err(f"{where}: expected true/false, got {v!r}")
        if typ in ("float", "double", "int32") and (isinstance(v, bool) or not isinstance(v, (int, float))):
            self.err(f"{where}: expected a number, got {v!r}")
        if typ.startswith("TArray") and not isinstance(v, list):
            self.err(f"{where}: expected a list")

    def check_layout(self, name):
        L = self.layouts[name]
        if not L:
            return
        if L.get("map") != name:
            self.err(f"{name}: \"map\" is {L.get('map')!r}")
        ids = {}
        for sec in ("meshes", "lights", "decals", "actors", "volumes", "cameras"):
            for e in L.get(sec, []):
                i = e.get("id")
                if not i:
                    self.err(f"{name}.{sec}: entry without id ({e.get('asset') or e.get('class') or e.get('type')})")
                elif i in ids:
                    self.err(f"{name}: id {i} is used in {ids[i]} and {sec}")
                ids[i] = sec
                for k, n in (("loc", 3), ("rot", 3), ("scale", 3), ("size", 3)):
                    if k in e and e[k] != [] and len(e[k]) != n:
                        self.err(f"{name}.{i}: {k} needs {n} numbers")
                if "loc" not in e and sec != "lights":
                    self.err(f"{name}.{i}: loc missing")
        for e in L.get("meshes", []):
            m = self.meshes.get(e.get("asset"))
            if not m:
                self.err(f"{name}.{e.get('id')}: mesh {e.get('asset')} is not in any manifest")
            elif e.get("physics") and m.get("collision") in ("complex", "none"):
                self.err(f"{name}.{e['id']}: physics needs simple collision on {e['asset']}")
        for e in L.get("decals", []):
            m = self.materials.get(e.get("material"))
            if not m:
                self.err(f"{name}.{e.get('id')}: decal material {e.get('material')} is unknown")
            elif m["master"] != "M_Decal":
                self.err(f"{name}.{e['id']}: {e['material']} uses {m['master']}, not M_Decal")
        for e in L.get("lights", []):
            if e.get("type") not in ("spot", "point", "rect", "directional", "sky"):
                self.err(f"{name}.{e.get('id')}: light type {e.get('type')}")
            if e.get("unit", "lm") not in ("lm", "cd", "lux"):
                self.err(f"{name}.{e.get('id')}: light unit {e.get('unit')}")
            if (e.get("type") == "directional") != (e.get("unit") == "lux") and e.get("type") != "sky":
                self.warn(f"{name}.{e.get('id')}: {e.get('type')} light with unit {e.get('unit')}")
        for e in L.get("actors", []):
            c = LAYOUT_CLASS_ALIASES.get(e.get("class"), e.get("class"))
            if c not in self.cpp["classes"] and c not in ENGINE_PROPS:
                self.err(f"{name}.{e.get('id')}: class {c} is not in Source/")
                continue
            props = self.class_props(c)
            for k, v in e.get("props", {}).items():
                k2 = PROP_ALIASES.get((c, k), k)
                if k2 not in props:
                    self.err(f"{name}.{e.get('id')}: {c} has no property {k}")
                elif not props[k2]["edit"]:
                    self.err(f"{name}.{e.get('id')}: {c}.{k} is not editable")
                else:
                    self._check_value(f"{name}.{e.get('id')}.{k}", props[k2]["type"], v)
                if k in ("CueId", "CreakCue", "DripCue") and v not in ("None", "") and self.audio and v not in self.audio:
                    self.err(f"{name}.{e.get('id')}: cue {v} is unknown")
        for v in L.get("volumes", []):
            if v.get("type") not in ("area", "reverb", "nav", "blocking", "post"):
                self.err(f"{name}.{v.get('id')}: volume type {v.get('type')}")
            if len(v.get("extent", [])) != 3 or min(v.get("extent") or [0]) <= 0:
                self.err(f"{name}.{v.get('id')}: extent needs three positive half sizes")
        for lost in [self.missing(name)] if self._full else []:
            if lost:
                self.warn(f"{name}: {len(lost)} entries of REQUIREMENTS.md are missing: {', '.join(lost)}")
        by_id = {e.get("id"): e for s in SECTIONS for e in L.get(s, [])}
        for i, c in self.required.get(name, {}).get("ids", {}).items():
            e = by_id.get(i)
            c = "BSPatrolPoint" if c.startswith("marker") else c
            if e and c.startswith("BS") and " or " not in c and e.get("class") != c:
                self.err(f"{name}.{i}: must be a {c}, is {e.get('class') or 'a mesh or light'}")
        if not any(a.get("class") == "BSPlayerStart" for a in L.get("actors", [])) and name != "L_MainMenu":
            self.warn(f"{name}: no BSPlayerStart")
        if not any(v.get("type") == "nav" for v in L.get("volumes", [])) and name != "L_MainMenu":
            self.warn(f"{name}: no nav volume")
        if name != "L_Test_Corridor" and not L.get("cameras"):
            self.warn(f"{name}: no cameras, so no comparison screenshots")

    def check_ini(self):
        """Settings that only work from Config/DefaultEngine.ini. See WANTED_CVARS."""
        p = ROOT / "Config" / "DefaultEngine.ini"
        if not p.exists():
            self.warn("Config/DefaultEngine.ini does not exist yet")
            return
        have = dict(re.findall(r"^\s*([\w.]+)\s*=\s*(\S+)", p.read_text("utf-8", errors="replace"), re.M))
        sc = ROOT / "Config" / "DefaultScalability.ini"
        for k, v in re.findall(r"^\s*(r\.[\w.]+)\s*=\s*(\S+)", sc.read_text("utf-8", errors="replace") if sc.exists() else "", re.M):
            have.setdefault(k, v)
            if WANTED_CVARS.get(k, (None,))[0] == v:
                have[k] = v  # set by the higher quality levels
        for k, (v, why) in WANTED_CVARS.items():
            if k not in have:
                self.warn(f"DefaultEngine.ini: {k}={v} missing ({why})")
            elif have[k].lower() not in (v.lower(), {"1": "true", "0": "false"}.get(v, v)):
                self.warn(f"DefaultEngine.ini: {k}={have[k]}, recommended {v} ({why})")
        for i, s in enumerate(SURFACES[1:], 1):
            if not re.search(rf"Type=SurfaceType{i}\b[^)]*Name=\"{s}\"", p.read_text("utf-8", errors="replace")):
                self.warn(f"DefaultEngine.ini: PhysicalSurfaces needs SurfaceType{i} = {s}")

    def summary(self):
        L = self.layouts
        lines = [f"materials {len(self.materials)}, textures {len(self.texture_files())}, meshes {sum(m['kind'] == 'static' for m in self.meshes.values())} static / "
                 f"{sum(m['kind'] == 'skeletal' for m in self.meshes.values())} skeletal / {sum(m['kind'] == 'animation' for m in self.meshes.values())} animations, "
                 f"cues {len(self.audio)}, tables {len(self.tables)}, C++ classes {len(self.cpp['classes'])}"]
        for n, d in L.items():
            lines.append(f"{map_path(n)}: " + ", ".join(f"{len(d.get(s, []))} {s}" for s in ("meshes", "lights", "decals", "actors", "volumes", "cameras")))
        ph = [k for k, m in {**self.meshes, **self.audio}.items() if m.get("status") == "placeholder"]
        lines.append(f"placeholders: {len(ph)}" + (f" ({', '.join(ph[:12])}{' ...' if len(ph) > 12 else ''})" if ph else ""))
        return lines


# Project-wide settings the automation relies on. Quality-dependent values (shadow page pool, texture pool, moon shadow
# resolution) live in Config/DefaultScalability.ini and are not repeated here.
WANTED_CVARS = {
    "r.DynamicGlobalIlluminationMethod": ("1", "Lumen GI"),
    "r.ReflectionMethod": ("1", "Lumen reflections"),
    "r.Shadow.Virtual.Enable": ("1", "Virtual Shadow Maps"),
    "r.VirtualTextures": ("0", "sampler types of the master materials assume regular streaming"),
    "r.AllowStaticLighting": ("0", "no baked lighting"),
    "r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange": ("1", "exposure_min/max in the layouts are EV100"),
}
