#!/usr/bin/env python3
"""Checks the C++ of BLIND SPOT without Unreal: mock headers + a small UHT + clang.

    python3 Tools/check_cpp.py                  everything
    python3 Tools/check_cpp.py UI Core/BSTypes  only files whose path contains one of the words
    options: --no-cache  --jobs N (max 3)  --fast (skip the unity/link and header passes)  --warnings

A clean run is NOT an Unreal compile. The mocks cover only what the project uses and were written from
knowledge of the public API, so a wrong assumption in a mock hides the same mistake in the code.
"""
import argparse
import configparser
import csv
import hashlib
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "Source" / "BlindSpot"
STUBS = ROOT / "Tools" / "UEStubs"
CACHE = STUBS / ".cache"
sys.path.insert(0, str(STUBS))
sys.dont_write_bytecode = True
import mini_uht  # noqa: E402

CLANG = "clang++"
BASE = ["-std=c++20", "-fshort-wchar", "-fms-extensions", "-ferror-limit=60", "-DBLINDSPOT_API=", "-DUE_STUB=1", f"-I{SRC}", f"-I{STUBS / 'include'}", f"-I{CACHE / 'gen'}",
        "-Wno-everything", "-Wreturn-type", "-Wuninitialized", "-Wsometimes-uninitialized", "-Winconsistent-missing-override", "-Woverloaded-virtual",
        "-Wdeprecated-declarations", "-Wc++11-narrowing", "-Wreorder-ctor", "-Wself-assign", "-Wtautological-compare", "-Wparentheses", "-Wdangling", "-Wunused-value", "-Wstring-compare",
        "-Wswitch", "-Wfloat-conversion-overflow", "-Wimplicit-fallthrough"]
GCC = ["g++", "-std=c++20", "-fshort-wchar", "-fms-extensions", "-fmax-errors=30", "-fsyntax-only", "-Wshadow", "-DBLINDSPOT_API=", *[b for b in BASE if b.startswith("-I")]]
FATAL_WARN = ("-Wshadow", "-Wreturn-type", "-Wuninitialized", "-Wsometimes-uninitialized", "-Wc++11-narrowing", "-Winconsistent-missing-override")
# header prefix (real location) -> module that must be in BlindSpot.Build.cs
MODULE_OF = [("NiagaraCo", "Niagara"), ("NiagaraFunc", "Niagara"), ("NiagaraSys", "Niagara"), ("EnhancedInput", "EnhancedInput"), ("InputAction", "EnhancedInput"), ("InputMapping", "EnhancedInput"),
             ("InputModif", "EnhancedInput"), ("InputTrig", "EnhancedInput"), ("InputCoreTypes", "InputCore"), ("GameplayTag", "GameplayTags"), ("NativeGameplayTags", "GameplayTags"), ("AIController", "AIModule"),
             ("Perception/", "AIModule"), ("Navigation/PathF", "AIModule"), ("NavigationSystem", "NavigationSystem"), ("NavigationPath", "NavigationSystem"), ("NavAreas/", "NavigationSystem"),
             ("NavFilters/", "NavigationSystem"), ("Blueprint/", "UMG"), ("Components/TextBlock", "UMG"), ("Components/Image", "UMG"), ("Components/Widget", "UMG"), ("Widgets/", "SlateCore"), ("Framework/", "Slate"),
             ("Fonts/", "SlateCore"), ("Styling/", "SlateCore"), ("Rendering/", "SlateCore"), ("PhysicalMaterials/", "PhysicsCore"), ("Engine/DeveloperSettings", "DeveloperSettings"), ("RHI.h", "RHI"),
             ("AudioMixer", "AudioMixer"), ("SubmixEffects/", "AudioMixer"), ("IImageWrapper", "ImageWrapper"), ("Dom/Json", "Json"), ("Serialization/Json", "Json"), ("LevelSequence", "LevelSequence"),
             ("MoviePlayer", "MoviePlayer"), ("Metasound", "MetasoundEngine"), ("ProceduralMesh", "ProceduralMeshComponent"), ("Chaos/", "Chaos"), ("HttpModule", "HTTP")]


class Report:
    def __init__(self):
        self.rows, self.seen = [], set()

    def add(self, sev, file, line, rule, msg):
        try:
            file = str(Path(file).resolve().relative_to(ROOT))
        except ValueError:
            file = str(file)
        key = (file, line, rule, msg)
        if key not in self.seen:
            self.seen.add(key)
            self.rows.append((sev, file, int(line), rule, msg))


def digest(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p if isinstance(p, bytes) else str(p).encode())
    return h.hexdigest()


def gcc_shadow(out, rep):
    """GCC reports locals that hide inherited members (MSVC C4458); clang does not."""
    for l in out.splitlines():
        m = re.match(r"(.*?):(\d+):\d+: (fatal error|error|warning): (.*)$", l)
        if not m or not m.group(1).startswith(str(SRC)):
            continue
        if m.group(3) != "warning":
            rep.add("error", m.group(1), m.group(2), "compile (gcc)", m.group(4))
            continue
        name = re.search(r"declaration of .(?:\w[^ ]* )*?.?(\w+). shadows", m.group(4))
        src = Path(m.group(1)).read_text(encoding="utf-8").splitlines()[int(m.group(2)) - 1]
        # [Action = MoveTemp(Action)] is accepted by MSVC and common in the engine.
        if name and re.search(r"\b%s\s*=\s*(MoveTemp|Forward)\w*\(" % name.group(1), src):
            continue
        rep.add("error", m.group(1), m.group(2), "C4456/C4457/C4458 shadow", re.sub(r"[\u2018\u2019]", "'", m.group(4)).replace(" [-Wshadow]", ""))


def clang(args, tu, stub_key, use_cache):
    """Runs clang on one file; cached by the content of every header it read."""
    slot = CACHE / "tu" / (digest(*args, tu) + ".json")
    if use_cache and slot.exists():
        old = json.loads(slot.read_text())
        if old["stub"] == stub_key and all(Path(f).exists() and digest(Path(f).read_bytes()) == d for f, d in old["deps"].items()):
            return old["out"]
    dep = slot.with_suffix(".d")
    run = subprocess.run([*(GCC if args == ["gcc"] else [CLANG, *BASE, *args]), "-MD", "-MF", str(dep), "-MT", "x", str(tu)], capture_output=True, text=True)
    deps = {}
    if dep.exists():
        for f in dep.read_text().replace("\\\n", " ").split()[1:]:
            if f.startswith(str(ROOT)) and "/UEStubs/include/" not in f:
                deps[f] = digest(Path(f).read_bytes())
        dep.unlink()
        slot.write_text(json.dumps(dict(stub=stub_key, deps=deps, out=run.stderr)))
    return run.stderr


def collect(rep, out, fallback, tag=""):
    lines = out.splitlines()
    for i, l in enumerate(lines):
        m = re.match(r"(.*?):(\d+):\d+: (fatal error|error|warning): (.*)$", l)
        if not m:
            continue
        flag = re.search(r"\[(-W[^\],]+)", m.group(4))
        flag = flag.group(1) if flag else ""
        sev = "error" if "error" in m.group(3) or flag.startswith(FATAL_WARN) else "warning"
        rule = {"-Wshadow": "C4456/C4458 shadow", "-Wshadow-field": "C4458 shadow", "-Wshadow-field-in-constructor": "C4458 shadow", "-Wshadow-uncaptured-local": "C4456 shadow"}.get(flag, flag or "compile")
        file, msg = m.group(1), m.group(4)
        if "/UEStubs/include/" in file or "/.cache/" in file:
            # An error inside a mock: point at the project line that caused it.
            for k in range(max(0, i - 12), min(len(lines), i + 14)):
                n = re.match(r"(?:In file included from )?(%s/[^:]+):(\d+)" % re.escape(str(SRC)), lines[k])
                if n:
                    file, line = n.group(1), n.group(2)
                    msg = f"{msg}  (in mock {Path(m.group(1)).name}:{m.group(2)})"
                    break
            else:
                line, msg = 0, f"{msg}  (mock {m.group(1)}:{m.group(2)})"
                file = fallback
            rep.add(sev, file, line, rule, msg + tag)
        else:
            rep.add(sev, file, m.group(2), rule, msg + tag)


# ---------------------------------------------------------------- text checks

def outer_bodies(text):
    for m in re.finditer(r"\b(class|struct)\s+(?:\w+_API\s+)?(\w+)\s*(?:final)?\s*(?::[^{;]*)?\{", text):
        end = mini_uht.match(text, m.end() - 1, "{", "}")
        yield m.group(2), m.end(), text[m.end():end]


def check_definitions(rep, uht, texts):
    everything = "\n".join(texts.values())
    defined = set(re.findall(r"\b(\w+)::(~?\w+)\s*\(", everything))
    defined |= {(a, "~" + b) for a, b in re.findall(r"\b(\w+)::~(\w+)\s*\(", everything)}
    for path, text in texts.items():
        if path.suffix != ".h":
            continue
        for name, start, body in outer_bodies(text):
            t = uht.types.get(name)
            events = {m.name for m in t.members if m.kind == "func" and mini_uht.spec_has(m.spec, "BlueprintNativeEvent", "BlueprintImplementableEvent")} if t else set()
            # Drop nested braces (inline bodies, nested types).
            flat, depth = [], 0
            for c in body:
                if c == "{":
                    depth += 1
                    if depth == 1:
                        flat.append("{}")
                    continue
                if c == "}":
                    depth -= 1
                    continue
                flat.append(c if depth == 0 or c == "\n" else "")
            flat = "".join(flat)
            flat = re.sub(r"^[ \t]*#.*$", "", flat, flags=re.M)
            for m in re.finditer(r"(~?\b\w+)\s*\(([^;{}]*)\)([^;{}()]*);", flat):
                fn = m.group(1)
                head = re.split(r"[;{}]|\b(?:public|protected|private)\s*:", flat[:m.start()])[-1]
                head = re.sub(r"\b(?:UFUNCTION|UPROPERTY|GENERATED_BODY)\s*\((?:[^()]|\([^()]*\))*\)", "", head).strip()
                if "=" in m.group(3) or "=" in head or fn in ("UFUNCTION", "UPROPERTY", "GENERATED_BODY") or fn.isupper() or fn.startswith(("DECLARE_", "SLATE_", "UE_", "UPARAM")):
                    continue
                if fn in events or (not head and fn not in (name, "~" + name)) or re.search(r"\b(using|typedef|friend|TFunction|TFunctionRef|return)\b", head):
                    continue
                if (name, fn) not in defined:
                    line = text.count("\n", 0, start) + 1 + flat[:m.start()].count("\n")
                    rep.add("error", path, line, "undefined", f"{name}::{fn} is declared but never defined")


def check_bindings(rep, uht, texts):
    for path, text in texts.items():
        for m in re.finditer(r"\b(?:AddDynamic|AddUniqueDynamic|RemoveDynamic|BindDynamic|IsAlreadyBound)\s*\(\s*[^,]+,\s*&\s*(\w+)::(\w+)\s*\)", text):
            cls, fn = m.groups()
            cls = path.stem if cls == "ThisClass" else cls
            line = text.count("\n", 0, m.start()) + 1
            if cls not in uht.types:
                rep.add("warning", path, line, "dynamic", f"cannot find class {cls}")
                continue
            if not any(mm.kind == "func" and mm.name == fn for c in uht.chain(cls) if c in uht.types for mm in uht.types[c].members):
                rep.add("error", path, line, "dynamic", f"{cls}::{fn} is bound to a dynamic delegate but is not a UFUNCTION (fails at runtime)")
        # Interface events called directly hit check(0) in the engine.
        for t in uht.types.values():
            if t.kind != "INTERFACE":
                continue
            for mm in t.members:
                for u in re.finditer(r"Cast<\s*%s\s*>\s*\([^()]*\)\s*->\s*%s\s*\(" % (t.name, mm.name), text):
                    rep.add("error", path, text.count("\n", 0, u.start()) + 1, "interface", f"{mm.name} called directly; use {t.name}::Execute_{mm.name}")


def check_encoding(rep, files):
    for f in files:
        raw = f.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            rep.add("error", f, raw.count(b"\n", 0, e.start) + 1, "encoding", "not valid UTF-8")
            continue
        if raw.startswith(b"\xff\xfe"):
            rep.add("error", f, 1, "encoding", "UTF-16")
        clean = mini_uht.strip_comments(text)
        for i, line in enumerate(clean.splitlines(), 1):
            if any(ord(c) > 127 for c in line):
                if not re.search(r'"[^"]*[^\x00-\x7f]', line) and "'" not in line:
                    rep.add("error", f, i, "encoding", "non-ASCII character outside a literal")
                elif re.search(r'(?<!TEXT\()(?<![LRu8])"[^"]*[^\x00-\x7f][^"]*"', line):
                    rep.add("warning", f, i, "encoding", "non-ASCII narrow string literal (UE passes /utf-8, so bytes are UTF-8; must be read as UTF-8)")
        for m in re.finditer(r'"((?:[^"\\\n]|\\.)*)"', clean):
            if len(m.group(1)) > 15000:
                rep.add("error", f, clean.count("\n", 0, m.start()) + 1, "C2026", "string literal too long for MSVC")
        if re.search(r"\bstd::(cout|cerr|filesystem|thread|mutex)\b", clean) and "Logic" not in str(f):
            rep.add("warning", f, 1, "std", "standard library facility discouraged in UE code")


def check_modules(rep, texts):
    build = SRC / "BlindSpot.Build.cs"
    deps = set(re.findall(r'"(\w+)"', build.read_text()))
    for path, text in texts.items():
        for m in re.finditer(r'^\s*#\s*include\s*"([^"]+)"', text, re.M):
            inc = m.group(1)
            if (SRC / inc).exists():
                continue
            if (path.parent / inc).exists():
                rep.add("warning", path, text.count("\n", 0, m.start(1)) + 1, "include", f"{inc} resolves only relative to the file; use the module path")
            for prefix, mod in MODULE_OF:
                if inc.startswith(prefix) and mod not in deps:
                    rep.add("error", path, text.count("\n", 0, m.start(1)) + 1, "module", f"{inc} needs module {mod} in BlindSpot.Build.cs")


def check_direct_includes(rep, texts):
    """Engine classes used as complete types should be included by the file, its own header or a project header, not reached through another mock."""
    where = {}
    for h in (STUBS / "include").rglob("*.h"):
        for c in re.findall(r"^\s*(?:class|struct) (\w+)\b[^;{]*\{", h.read_text(), re.M):
            where.setdefault(c, set()).add(str(h.relative_to(STUBS / "include")))
    inc = {p: set(re.findall(r'^\s*#\s*include\s*"([^"]+)"', t, re.M)) for p, t in texts.items()}
    by_rel = {str(p.relative_to(SRC)): p for p in texts}

    def closure(p, seen):
        for i in inc.get(p, ()):
            if i not in seen:
                seen.add(i)
                if i in by_rel:
                    closure(by_rel[i], seen)
        return seen
    known_reach = {"Components/ActorComponent.h", "Components/SceneComponent.h", "Components/PrimitiveComponent.h", "Engine/World.h", "GameFramework/Controller.h", "GameFramework/Pawn.h", "UObject/Object.h", "UObject/Class.h", "GameFramework/Actor.h"}
    for p, t in texts.items():
        if p.suffix != ".cpp" or "Logic" in str(p):
            continue
        reach = closure(p, set())
        for m in re.finditer(r"\b(?:Cast|CastChecked|NewObject|CreateDefaultSubobject|FindComponentByClass|ConstructWidget|TActorIterator|SpawnActor|GetSubsystem|LoadObject)<\s*(\w+)\s*>|\b([UA][A-Z]\w+)::(?!StaticClass\b)", t):
            c = m.group(1) or m.group(2)
            if c in where and not (where[c] & reach) and not (where[c] & known_reach):
                rep.add("warning", p, t.count("\n", 0, m.start()) + 1, "include", f"{c} is used but {sorted(where[c])[0]} is not included by the file or a project header")


def check_tables(rep, uht):
    known = {"DT_Items": "FBSItemRow", "DT_Documents": "FBSDocumentRow", "DT_AudioCues": "FBSAudioCueRow", "DT_HorrorEvents": "FBSHorrorEventRow", "DT_Objectives": "FBSObjectiveRow", "DT_LightingStates": "FBSLightingStateRow"}
    count = 0
    for f in sorted(ROOT.rglob("DT_*.csv")):
        text = f.read_text(encoding="utf-8-sig")
        rows = list(csv.reader(text.splitlines()))
        if not rows:
            rep.add("error", f, 1, "csv", "empty table"); continue
        name = known.get(f.stem) or next((t for t in uht.types if t.startswith("FBS") and t.endswith("Row") and f.stem[3:].rstrip("s").lower() in t.lower()), None)
        if name not in uht.types:
            rep.add("warning", f, 1, "csv", f"no row struct known for {f.stem}"); continue
        count += 1
        props = {}
        for c in uht.chain(name):
            if c in uht.types:
                props.update({m.name: m for m in uht.types[c].members if m.kind == "prop"})
        cols = rows[0][1:]
        for c in cols:
            if c not in props:
                rep.add("error", f, 1, "csv", f"column {c} is not a property of {name}")
        for p in props:
            if p not in cols:
                rep.add("warning", f, 1, "csv", f"{name}::{p} has no column (keeps its default)")
        seen = set()
        for i, r in enumerate(rows[1:], 2):
            if len(r) != len(rows[0]):
                rep.add("error", f, i, "csv", f"{len(r)} cells, header has {len(rows[0])}"); continue
            if r[0] in seen:
                rep.add("error", f, i, "csv", f"duplicate row {r[0]}")
            seen.add(r[0])
            for c, v in zip(cols, r[1:]):
                p = props.get(c)
                if not p or v == "":
                    continue
                e = uht.types.get(p.type)
                if e and e.kind == "UENUM" and v not in e.enumerators:
                    rep.add("error", f, i, "csv", f"{c}: '{v}' is not in {p.type}")
                elif p.type in ("float", "double", "int32", "uint8"):
                    try:
                        (float if p.type in ("float", "double") else int)(v)
                    except ValueError:
                        rep.add("error", f, i, "csv", f"{c}: '{v}' is not {p.type}")
                elif p.type == "bool" and v.lower() not in ("true", "false", "0", "1"):
                    rep.add("error", f, i, "csv", f"{c}: '{v}' is not bool")
    return count


def check_ini(rep, uht):
    for f in sorted((ROOT / "Config").glob("*.ini")):
        section = ""
        for i, line in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
            s = line.strip()
            if s.startswith("["):
                section = s.strip("[]")
                m = re.match(r"/Script/BlindSpot\.(\w+)$", section)
                if m and not any(n + m.group(1) in uht.types for n in "UAF"):
                    rep.add("error", f, i, "ini", f"section for unknown class {m.group(1)}")
                continue
            for m in re.finditer(r"/Script/BlindSpot\.(\w+)", s):
                if not any(n + m.group(1) in uht.types for n in "UAFE"):
                    rep.add("error", f, i, "ini", f"unknown class {m.group(1)}")
            m = re.match(r"/Script/BlindSpot\.(\w+)$", section)
            k = re.match(r"[+\-!.]?(\w+)\s*=", s)
            if m and k:
                cls = next((n + m.group(1) for n in "UA" if n + m.group(1) in uht.types), None)
                if cls and not any(x.kind == "prop" and x.name == k.group(1) and mini_uht.spec_has(x.spec, "Config", "GlobalConfig") for c in uht.chain(cls) if c in uht.types for x in uht.types[c].members):
                    rep.add("error", f, i, "ini", f"{k.group(1)} is not a Config property of {cls}")


def check_link(rep, obj):
    nm = subprocess.run(["nm", "-C", "-u", str(obj)], capture_output=True, text=True).stdout
    for l in nm.splitlines():
        s = l.strip().split(" ", 1)[-1].strip()
        if re.search(r"\b[UAFISE]?BS\w*::|\bBS\w*::|\bIInteractable|BlindSpot", s.split("(")[0]) and not s.startswith("typeinfo"):
            rep.add("error", SRC, 0, "link", f"undefined symbol {s}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("only", nargs="*")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--warnings", action="store_true", help="list warnings too")
    a = ap.parse_args()
    t0 = time.time()
    rep = Report()
    (CACHE / "tu").mkdir(parents=True, exist_ok=True)
    (CACHE / "self").mkdir(exist_ok=True)
    (STUBS / ".gitignore").write_text(".cache/\n")
    files = sorted(p for p in SRC.rglob("*") if p.suffix in (".h", ".cpp"))
    uht = mini_uht.Uht()
    uht.load_engine(STUBS / "include")
    for f in files:
        if f.suffix == ".h":
            try:
                uht.parse(f)
            except Exception as e:  # noqa: BLE001 - report and go on with the other headers
                rep.add("error", f, 1, "mini-uht", f"parser failed: {e!r}")
    names = {}
    for f in files:
        if f.suffix == ".h" and f.name.lower() in names:
            rep.add("error", f, 1, "duplicate", f"header name also used by {names[f.name.lower()]}")
        names[f.name.lower()] = f if f.suffix == ".h" else names.get(f.name.lower(), f)
    uht.check()
    gen_cpp = ["// generated definitions, stands in for *.gen.cpp"]
    live = set()
    for f in files:
        if f.suffix == ".h" and ".generated.h" in uht.files.get(f, ""):
            gen_cpp += uht.generate(f, CACHE / "gen")
            live.add(f.stem + ".generated.h")
    for g in (CACHE / "gen").glob("*.h"):
        if g.name not in live:
            g.unlink()
    for i in uht.issues:
        rep.add(i[0], i[1], i[2], "UHT " + i[3], i[4])

    stub_key = digest(*(p.read_bytes() for p in sorted((STUBS / "include").rglob("*.h"))))
    want = lambda p: not a.only or any(w in str(p) for w in a.only)
    jobs = [(["-fsyntax-only"], f, f, "") for f in files if f.suffix == ".cpp" and want(f)]
    jobs += [(["gcc"], f, f, "gcc") for f in files if f.suffix == ".cpp" and want(f)]
    if not a.fast:
        for f in files:
            if f.suffix == ".h" and want(f):
                tu = CACHE / "self" / (str(f.relative_to(SRC)).replace("/", "__") + ".cpp")
                body = f'#include "{f.relative_to(SRC)}"\n'
                if not tu.exists() or tu.read_text() != body:
                    tu.write_text(body)
                jobs.append((["-fsyntax-only"], tu, f, "  [header alone]"))
        if not a.only:
            jobs.append((["-fsyntax-only", "-DWITH_EDITOR=0", "-DUE_STUB_SHIPPING=1"], None, None, "  [Shipping, no editor]"))
            jobs.append((["-c", "-O0", "-o", str(CACHE / "unity.o")], None, None, "  [unity]"))
            unity = CACHE / "unity.cpp"
            body = "".join(f'#include "{f.relative_to(SRC)}"\n' for f in files if f.suffix == ".cpp") + "\n".join(gen_cpp) + "\n"
            if not unity.exists() or unity.read_text() != body:
                unity.write_text(body)
            jobs = [(j[0], j[1] or unity, j[2] or unity, j[3]) for j in jobs]
    with ThreadPoolExecutor(max(1, min(3, a.jobs))) as pool:
        futs = [(pool.submit(clang, j[0], j[1], stub_key, not a.no_cache), j) for j in jobs]
        per_file = set()
        for fu, j in futs:
            if j[3] == "gcc":
                gcc_shadow(fu.result(), rep)
                continue
            before = len(rep.rows)
            collect(rep, fu.result(), j[2], "")
            if j[3]:
                for k in range(before, len(rep.rows)):
                    r = rep.rows[k]
                    if (r[1], r[2], r[3], r[4]) not in per_file:
                        rep.rows[k] = (*r[:4], r[4] + j[3])
            per_file |= {(r[1], r[2], r[3], r[4]) for r in rep.rows[before:]}
    if not a.fast and not a.only and (CACHE / "unity.o").exists():
        check_link(rep, CACHE / "unity.o")

    texts = {f: mini_uht.strip_comments(f.read_text(encoding="utf-8")) for f in files}
    check_definitions(rep, uht, texts)
    check_bindings(rep, uht, texts)
    check_encoding(rep, files)
    check_modules(rep, texts)
    check_direct_includes(rep, texts)
    tables = check_tables(rep, uht)
    check_ini(rep, uht)

    rows = [r for r in rep.rows if want(r[1]) and (r[0] == "error" or a.warnings)]
    group = None
    for r in sorted(rows, key=lambda r: (r[1].split("/")[2] if r[1].startswith("Source/BlindSpot/") else r[1], r[1], r[2])):
        g = r[1].split("/")[2] if r[1].startswith("Source/BlindSpot/") else r[1].split("/")[0]
        if g != group:
            group = g
            print(f"\n== {g}")
        print(f"{r[0]:9} {r[1]}:{r[2]}: [{r[3]}] {r[4]}")
    ne, nw = sum(r[0] == "error" for r in rep.rows), sum(r[0] != "error" for r in rep.rows)
    print(f"\n{len(jobs)} translation units, {len(uht.types)} reflected types, {tables} tables, {ne} errors, {nw} warnings, {time.time() - t0:.0f} s")
    print("This is a mock check, not an Unreal Engine compile.")
    return 1 if ne else 0


if __name__ == "__main__":
    sys.exit(main())
