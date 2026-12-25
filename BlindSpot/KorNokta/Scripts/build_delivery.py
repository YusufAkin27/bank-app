"""Fill the generated folders of KorNokta, check the .blend files, write the manifest and the ZIP of the V05 renders.
python3 KorNokta/Scripts/build_delivery.py [--steps copy,blend,manifest,zip] [--dry-run]
SourceArt/ stays the only source: KorNokta/Textures and KorNokta/Unreal_Export are copies made here (in .gitignore), never edit them.
The .blend check needs the bpy module or Blender (variable BS_BLENDER = path of the program)."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KN = os.path.dirname(HERE)
ROOT = os.path.dirname(KN)
ART = os.path.join(ROOT, "SourceArt")
MANIFEST = os.path.join(KN, "Documentation", "delivery_manifest.json")
ZIP = os.path.join(KN, "KorNokta_V05_Renders.zip")
GENERATED = ("Textures", "Unreal_Export")
RENDERS = ("V05_Corridor", "V05_Props", "V05_Characters", "V05_Animations", "Comparisons", "4K")
problems = []


def problem(level, text):
    problems.append({"level": level, "text": text})
    print(f"  {level}: {text}")


def rel(p):
    return os.path.relpath(p, KN).replace(os.sep, "/")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def is_pointer(p):
    with open(p, "rb") as f:
        return f.read(40).startswith(b"version https://git-lfs")


def load(prefix):
    """Merged manifests, *_hero last (they override, as in Tools/Editor/bs_source.py)."""
    d, folder = {}, os.path.join(ART, "Manifests")
    for f in sorted((f for f in os.listdir(folder) if f.startswith(prefix) and f.endswith(".json")), key=lambda f: (f.endswith("_hero.json"), f)):
        with open(os.path.join(folder, f), encoding="utf-8") as h:
            d.update(json.load(h))
    return d


def texture_folder(name):
    if name.startswith(("T_Wit_", "T_Ply_", "T_Chr_")):
        return "Characters"
    if name.startswith("T_Hero_"):
        return "Baked"                          # unique atlases baked for one hero asset
    return "Props" if name.startswith(("T_Prop_", "T_Item_", "T_Veh_")) else "Environment"


def plan():
    """{destination below KorNokta: source}"""
    out = {}
    tex = os.path.join(ART, "Textures")
    pictures = {os.path.splitext(f)[0]: os.path.join(tex, f) for f in sorted(os.listdir(tex)) if f.lower().endswith((".png", ".exr", ".tga"))}
    for n, p in pictures.items():
        out[f"Textures/{texture_folder(n)}/{os.path.basename(p)}"] = p
    for m, v in load("materials_").items():
        for t in v.get("textures", {}).values():
            if t in pictures:
                out[f"Unreal_Export/Textures/{os.path.basename(pictures[t])}"] = pictures[t]
            elif not os.path.isfile(os.path.join(ROOT, "Tools", "Editor", "DefaultTextures", t + ".png")):
                problem("error", f"{m}: texture {t} does not exist")

    def add(folder, file, owner):
        p = os.path.join(ART, *file.split("/"))
        if not os.path.isfile(p):
            problem("error", f"{owner}: {file} does not exist")
        elif is_pointer(p):
            problem("error", f"{owner}: {file} is a Git LFS pointer")
        else:
            out[f"Unreal_Export/{folder}/{os.path.basename(p)}"] = p

    for n, v in load("meshes_").items():
        kind = v.get("type", "skeletal" if n.startswith("SK_") else "static")
        if v.get("file"):
            add({"skeletal": "SkeletalMeshes", "animation": "Animations"}.get(kind, "StaticMeshes"), v["file"], n)
        for a, b in v.get("animations", {}).items() if isinstance(v.get("animations"), dict) else ((a.get("name", n), a) for a in v.get("animations", ())):
            add("Animations", b["file"] if isinstance(b, dict) else b, a)
        for f in v.get("lods", ()):
            add("SkeletalMeshes" if kind == "skeletal" else "StaticMeshes", f["file"] if isinstance(f, dict) else f, n)
        for k, folder in (("collision_file", "Collisions"), ("cloth_mask", "SkeletalMeshes")):
            if v.get(k):
                add(folder, v[k], n)
    return out


def copy(dry):
    todo = plan()
    size = sum(os.path.getsize(s) for s in todo.values())
    print(f"{len(todo)} files, {size / 1e6:.0f} MB")
    if dry:
        return
    if size > shutil.disk_usage(KN).free - 1e9:
        problem("error", "not enough disk space for the copies")
        return
    new = 0
    for d, s in todo.items():
        t = os.path.join(KN, d)
        a = os.stat(s)
        if os.path.isfile(t) and os.path.getsize(t) == a.st_size and abs(os.path.getmtime(t) - a.st_mtime) < 2:
            continue
        os.makedirs(os.path.dirname(t), exist_ok=True)
        shutil.copy2(s, t)
        new += 1
    old = 0
    for g in GENERATED:                         # everything below these folders is generated: remove what has no source any more
        for r, _, fs in os.walk(os.path.join(KN, g)):
            for f in fs:
                p = os.path.join(r, f)
                if rel(p) not in todo:
                    os.remove(p)
                    old += 1
    print(f"{new} copied, {len(todo) - new} already there, {old} old copies removed")


def blend_files():
    return sorted(os.path.join(r, f) for r, _, fs in os.walk(os.path.join(KN, "Blender")) for f in fs if f.endswith(".blend") and ".cache" not in r)


def check_blends():
    script, exe = os.path.join(HERE, "blend_shots.py"), os.environ.get("BS_BLENDER")
    r, outputs = {}, {}
    for f in blend_files():
        cmd = [exe, "-b", "--factory-startup", "--python", script, "--", "--json", f] if exe else [sys.executable, script, "--json", f]
        p = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
        m = re.search(r"^@@JSON(.*)$", p.stdout, re.M)
        n = rel(f)
        if not m:
            tail = (p.stderr or p.stdout).strip().splitlines()[-1:]
            problem("error", f"{n} does not open: {tail[0] if tail else p.returncode}")
            r[n] = {"opens": False}
            continue
        d = json.loads(m.group(1))
        r[n] = {"opens": True, **d}
        print(f"{n}: opens, {d['objects']} objects, {d['images']} pictures, {len(d['shots'])} shots, {len(d['actions'])} actions, {os.path.getsize(f) / 1e6:.1f} MB")
        for level, t in d["problems"]:
            problem(level, f"{n}: {t}")
        for s in d["shots"]:
            if s["output"] in outputs:
                problem("error", f"{s['output']} is in {outputs[s['output']]} and in {n}")
            outputs[s["output"]] = n
        if os.path.getsize(f) > 95e6:
            problem("error", f"{n} is {os.path.getsize(f) / 1e6:.0f} MB, GitHub refuses more than 100 MB")
    if not r:
        problem("warning", "no .blend files yet")
    return r


def renders():
    return sorted(os.path.join(r, f) for d in RENDERS for r, _, fs in os.walk(os.path.join(KN, "Renders", d)) for f in fs
                  if f.lower().endswith((".png", ".jpg", ".mp4", ".webm", ".gif", ".json")) and not f.endswith(".part.png"))


def expected():
    """Numbered pictures of the brief, 01-49 (50 only when both engines really ran)."""
    with open(os.path.join(HERE, "blend_shots.py"), encoding="utf-8") as f:
        names = re.search(r'enumerate\("""(.*?)"""', f.read(), re.S).group(1).split()
    return [f"V05_{i:02d}_{n}" for i, n in enumerate(names + ["ReferenceV05", "V01toV05"], 1)]


def write_manifest(blends):
    files = {}
    for r, ds, fs in os.walk(KN):
        ds[:] = [d for d in ds if d not in ("__pycache__", ".cache")]
        for f in sorted(fs):
            p = os.path.join(r, f)
            if p not in (MANIFEST, ZIP) and not f.endswith((".blend1", ".part.png", ".part")):
                files[rel(p)] = {"bytes": os.path.getsize(p), "sha256": sha(p), **({"generated": True} if rel(p).split("/")[0] in GENERATED else {})}
    have = {os.path.splitext(os.path.basename(p))[0] for p in renders()}
    missing = [n for n in expected() if n not in have]
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump({"written_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": files, "bytes": sum(v["bytes"] for v in files.values()),
                   "blend_check": blends, "missing_renders": missing, "problems": problems}, f, indent=1, ensure_ascii=False)
    print(f"{rel(MANIFEST)}: {len(files)} files, {sum(v['bytes'] for v in files.values()) / 1e6:.0f} MB; {len(missing)} of {len(expected())} numbered pictures missing")
    if missing:
        print("  missing: " + " ".join(missing))


def make_zip():
    fs = [p for p in renders() if not p.endswith("render_log.json")]
    if not fs:
        problem("warning", "no V05 renders yet, no ZIP")
        return
    with zipfile.ZipFile(ZIP + ".part", "w", zipfile.ZIP_STORED) as z:     # pictures are compressed already
        for p in fs:
            z.write(p, "KorNokta_V05/" + rel(p)[len("Renders/"):])
    os.replace(ZIP + ".part", ZIP)
    with zipfile.ZipFile(ZIP) as z:
        bad = z.testzip()
    if bad:
        problem("error", f"ZIP is damaged at {bad}")
    print(f"{rel(ZIP)}: {len(fs)} pictures, {os.path.getsize(ZIP) / 1e6:.0f} MB")


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--steps", default="copy,blend,manifest,zip")
    a.add_argument("--dry-run", action="store_true")
    o = a.parse_args()
    steps, blends = o.steps.split(","), {}
    if "copy" in steps:
        copy(o.dry_run)
    if "blend" in steps:
        blends = check_blends()
    if "zip" in steps and not o.dry_run:
        make_zip()
    if "manifest" in steps and not o.dry_run:
        write_manifest(blends)
    n = sum(p["level"] == "error" for p in problems)
    print(f"{n} errors, {len(problems) - n} warnings")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
