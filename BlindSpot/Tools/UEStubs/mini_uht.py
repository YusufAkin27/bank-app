"""Small stand-in for UnrealHeaderTool: parses reflected headers, enforces common UHT rules, writes X.generated.h.

It is an approximation written from knowledge of UHT's behaviour, not a port. Used by Tools/check_cpp.py.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

MACROS = ("UPROPERTY", "UFUNCTION", "UCLASS", "USTRUCT", "UENUM", "UINTERFACE", "UDELEGATE")
BP_BAD = {"uint32", "int8", "uint16", "int16", "uint64", "uint", "char", "TCHAR", "ANSICHAR"}
UNREFLECTABLE = ("TSharedPtr", "TSharedRef", "TWeakPtr", "TUniquePtr", "TFunction", "TFunctionRef", "TArrayView", "TConstArrayView",
                 "FStringView", "TTuple", "TPair", "TVariant", "FDelegateHandle", "TOptional", "TDelegate", "TMulticastDelegate", "TQueue", "FCriticalSection",
                 "FSimpleDelegate", "FSimpleMulticastDelegate", "FReply", "FGraphEventRef")
ENGINE_STRUCTS = set("""FVector FVector2D FVector4 FRotator FQuat FTransform FLinearColor FColor FName FString FText FIntPoint FIntVector FBox FMatrix FGuid FDateTime FTimespan
FHitResult FKey FTimerHandle FGameplayTag FGameplayTagContainer FSoftObjectPath FSoftClassPath FSlateFontInfo FSlateBrush FMargin FAIStimulus FInputActionValue FPostProcessSettings
FBodyInstance FTableRowBase FSoundAttenuationSettings FRandomStream FVector2f FVector3f FSlateColor FGeometry FPointerEvent FKeyEvent FDataTableRowHandle FFloatInterval FInt32Interval FDirectoryPath FFilePath""".split())
SCALARS = {"bool", "int32", "int64", "uint8", "float", "double", "int", "uint32", "int8", "uint16", "int16", "uint64", "void"}


@dataclass
class Member:
    kind: str
    name: str
    type: str = ""
    spec: str = ""
    params: list = field(default_factory=list)
    const: bool = False
    static: bool = False
    virtual: bool = False
    access: str = "public"
    line: int = 0
    default: str = ""
    file: object = None


@dataclass
class Type:
    kind: str
    name: str
    base: str
    spec: str
    file: Path
    line: int
    body: str = ""
    body_line: int = 0
    genline: int = 0
    members: list = field(default_factory=list)
    enumerators: list = field(default_factory=list)
    underlying: str = ""
    interfaces: list = field(default_factory=list)
    has_ctor: bool = False
    api: bool = False


def strip_comments(text):
    """Blanks comments, keeps line numbers and string literals."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i); j = n if j < 0 else j
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2); j = n if j < 0 else j + 2
            out.append("\n" * text.count("\n", i, j) or " "); i = j
        elif c == '"' or (c == "'" and not (i and text[i - 1].isalnum() and i + 1 < n and text[i + 1].isalnum())):
            j = i + 1
            while j < n and text[j] != c and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1]); i = j + 1
        else:
            out.append(c); i += 1
    return "".join(out)


def match(text, i, op, cl):
    depth, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c == op:
            depth += 1
        elif c == cl:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def split_args(s):
    out, depth, cur, i = [], 0, "", 0
    while i < len(s):
        c = s[i]
        if c == '"':
            j = i + 1
            while j < len(s) and s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            cur += s[i:j + 1]; i = j + 1; continue
        if c in "(<{[":
            depth += 1
        elif c in ")>}]":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur.strip()); cur = ""
        else:
            cur += c
        i += 1
    if cur.strip():
        out.append(cur.strip())
    return out


def parse_param(p):
    p = re.sub(r"UPARAM\([^)]*\)\s*", "", p).strip()
    default = ""
    m = re.match(r"([^=]*?)\s*=\s*(.*)$", p, re.S)
    if m:
        p, default = m.group(1).strip(), m.group(2).strip()
    m = re.match(r"(.*?[\s\*&>])([A-Za-z_]\w*)$", p, re.S)
    if not m or m.group(2) in ("const",):
        return (norm(p), "", default)
    return (norm(m.group(1)), m.group(2), default)


def norm(t):
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\b(class|struct|enum)\s+", "", t)
    return re.sub(r"\s*([\*&<>,])\s*", r"\1", t).replace(",", ", ").strip()


def spec_has(spec, *names):
    flat = re.sub(r'"[^"]*"', '""', spec)
    return any(re.search(r"\b%s\b" % n, flat) for n in names)


class Uht:
    def __init__(self):
        self.types, self.delegates, self.issues, self.files = {}, {}, [], {}
        self.engine_props, self.engine_bases = {}, {}

    def issue(self, sev, file, line, rule, msg):
        self.issues.append((sev, str(file), line, rule, msg))

    # ---- engine mock members, for shadowing rules ----
    def load_engine(self, root):
        for h in Path(root).rglob("*.h"):
            text = strip_comments(h.read_text(encoding="utf-8"))
            for m in re.finditer(r"\bclass (\w+)\s*:\s*public (\w+)[^{;]*\{", text):
                end = match(text, m.end() - 1, "{", "}")
                body, props, depth, stmt = text[m.end():end], set(), 0, ""
                for c in body:
                    if c in "{(":
                        depth += 1
                    elif c in "})":
                        depth -= 1
                        if c == "}" and depth == 0:
                            stmt = ""
                            continue
                    if depth == 0 and c == ";":
                        s = re.sub(r"^(\s*(public|protected|private):)+|UE_STUB_\w+\([^)]*\)|#\w+[^\n]*", "", stmt).strip()
                        if "(" not in s and not re.match(r"(static|using|typedef|friend|class|struct|enum|DECLARE)", s):
                            for part in s.split(","):
                                q = re.search(r"(\w+)\s*(:\s*\d+)?\s*(=.*)?$", part.strip())
                                if q and q.group(1) != "Rate":
                                    props.add(q.group(1))
                        stmt = ""
                    else:
                        stmt += c
                self.engine_props[m.group(1)], self.engine_bases[m.group(1)] = props, m.group(2)

    # ---- parsing ----
    def parse(self, path):
        raw = path.read_text(encoding="utf-8")
        text = strip_comments(raw)
        self.files[path] = text
        line_at = lambda pos: text.count("\n", 0, pos) + 1
        incs = [(m.start(), m.group(1)) for m in re.finditer(r'^\s*#\s*include\s*[<"]([^">]+)[">]', text, re.M)]
        gen = [i for i in incs if i[1].endswith(".generated.h")]
        reflected = re.search(r"^\s*(UCLASS|USTRUCT|UENUM|UINTERFACE|DECLARE_DYNAMIC\w*)\s*\(", text, re.M)
        if gen:
            if gen[0][1] != path.stem + ".generated.h":
                self.issue("error", path, line_at(gen[0][0]) + 0, "generated-h", f"includes {gen[0][1]}, expected {path.stem}.generated.h")
            if incs[-1] != gen[0] or len(gen) > 1:
                self.issue("error", path, line_at(gen[0][0]), "generated-h", "the .generated.h include must be the last include")
            if not reflected:
                self.issue("error", path, 1, "generated-h", "includes a .generated.h but has no reflected type (UHT writes none)")
        elif reflected:
            self.issue("error", path, line_at(reflected.start()), "generated-h", "reflected types but no .generated.h include")
        for m in re.finditer(r"\bDECLARE_DYNAMIC_(MULTICAST_)?(SPARSE_)?DELEGATE(_RetVal)?(?:_(\w+?)Params?)?\s*\(", text):
            end = match(text, m.end() - 1, "(", ")")
            args = split_args(text[m.end():end])
            ret = args.pop(0) if m.group(3) else "void"
            name, params = args[0], args[1:]
            count = {None: 0, "One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5, "Six": 6, "Seven": 7, "Eight": 8}.get(m.group(4), -1)
            ln = line_at(m.start())
            if len(params) != 2 * count:
                self.issue("error", path, ln, "delegate", f"{name}: {len(params)} arguments for {count} parameters (type, name pairs)")
            if not name.startswith("F"):
                self.issue("error", path, ln, "delegate", f"{name}: dynamic delegate names must start with F")
            if name in self.delegates:
                self.issue("error", path, ln, "duplicate", f"delegate {name} also declared in {self.delegates[name]['file'].name}")
            self.delegates[name] = dict(multicast=bool(m.group(1)), params=[(norm(params[i]), params[i + 1]) for i in range(0, len(params) - 1, 2)], ret=ret, file=path, line=ln)
        for m in re.finditer(r"^[ \t]*(UCLASS|USTRUCT|UENUM|UINTERFACE)\s*\(", text, re.M):
            end = match(text, m.end() - 1, "(", ")")
            self.parse_type(path, text, m.group(1), text[m.end():end], end + 1, line_at)
        # Second half of interfaces.
        for m in re.finditer(r"\bclass\s+(?:\w+_API\s+)?(I\w+)\s*(?::[^{;]*)?\{", text):
            if "U" + m.group(1)[1:] in self.types and self.types["U" + m.group(1)[1:]].kind == "UINTERFACE":
                t = Type("INTERFACE", m.group(1), "", "", path, line_at(m.start()))
                self.fill_body(t, text, m.end() - 1, line_at)
                self.types[t.name] = t

    def parse_type(self, path, text, kind, spec, pos, line_at):
        m = re.compile(r"\s*(?:enum\s+class|enum|class|struct)\b\s*(?:alignas\([^)]*\)\s*)?(\w+_API\s+)?(\w+)\s*(final)?\s*(:[^{;]*)?\{").match(text, pos)
        if kind == "UENUM":
            m2 = re.compile(r"\s*(enum\s+class|namespace|enum)\s+(\w+)\s*(:\s*(\w+))?\s*\{").match(text, pos)
            if not m2:
                self.issue("error", path, line_at(pos), "enum", "cannot parse UENUM"); return
            t = Type(kind, m2.group(2), "", spec, path, line_at(m2.start(2)), underlying=m2.group(4) or ("" if m2.group(1) == "enum class" else "legacy"))
            end = match(text, m2.end() - 1, "{", "}")
            t.enumerators = [re.match(r"(\w+)", re.sub(r"UMETA\([^)]*\)", "", e)).group(1) for e in split_args(text[m2.end():end]) if re.match(r"\w+", e)]
            if m2.group(1) == "enum class" and spec_has(spec, "BlueprintType") and m2.group(4) != "uint8":
                self.issue("error", path, t.line, "enum", f"{t.name}: BlueprintType enums must be uint8")
        else:
            if not m:
                self.issue("error", path, line_at(pos), "class", f"cannot parse the declaration after {kind}"); return
            bases = [re.sub(r"\b(public|protected|private|virtual)\b", "", b).strip() for b in split_args((m.group(4) or ":")[1:])]
            t = Type(kind, m.group(2), bases[0] if bases else "", spec, path, line_at(m.start(2)), interfaces=bases[1:], api=bool(m.group(1)))
            if (m.group(4) or "") and "public" not in m.group(4) and kind != "USTRUCT":
                self.issue("error", path, t.line, "class", f"{t.name}: base class must be public")
            self.fill_body(t, text, m.end() - 1, line_at)
            want = {"USTRUCT": "F"}.get(kind, "AU")
            if t.name[0] not in want:
                self.issue("error", path, t.line, "prefix", f"{t.name}: wrong prefix")
        key = t.name[1:].lower() if kind in ("UCLASS", "UINTERFACE", "USTRUCT") else t.name.lower()
        for other in self.types.values():
            ok = other.name[1:].lower() if other.kind in ("UCLASS", "UINTERFACE", "USTRUCT") else other.name.lower()
            if ok == key and other.kind != "INTERFACE":
                self.issue("error", path, t.line, "duplicate", f"{t.name} clashes with {other.name} in {other.file.name} (reflected names ignore prefix and case)")
        self.types[t.name] = t

    def fill_body(self, t, text, brace, line_at):
        end = match(text, brace, "{", "}")
        t.body, t.body_line = text[brace + 1:end], line_at(brace + 1)
        t.body_start = brace + 1
        access = "public" if t.kind == "USTRUCT" else "private"
        i, body, stack = 0, t.body, []
        tok = re.compile(r'"(?:\\.|[^"\\])*"|^[ \t]*#[ \t]*(if\w*|el\w*|endif)([^\n]*)|\b(public|protected|private)\s*:(?!:)|\b(UPROPERTY|UFUNCTION|GENERATED_BODY|GENERATED_UCLASS_BODY|GENERATED_USTRUCT_BODY)\s*\(|[{(]|\b(%s)\s*\(' % re.escape(t.name), re.M)
        while True:
            m = tok.search(body, i)
            if not m:
                break
            i = m.end()
            ln = line_at(brace + 1 + m.start())
            if m.group(1):
                d = m.group(1)
                if d.startswith("if"):
                    stack.append(m.group(2).strip())
                elif d == "endif" and stack:
                    stack.pop()
                elif stack:
                    stack[-1] = "else of " + stack[-1]
            elif m.group(3):
                access = m.group(3)
            elif m.group(5):
                if body[max(0, m.start() - 1)] != "~":
                    t.has_ctor = True
                i = match(body, m.end() - 1, "(", ")") + 1
                q = re.compile(r"[^;{]*\{").match(body, i)
                if q and ";" not in q.group(0):
                    i = match(body, q.end() - 1, "{", "}") + 1
            elif m.group(4):
                close = match(body, m.end() - 1, "(", ")")
                if m.group(4).startswith("GENERATED"):
                    t.genline = ln
                    access = "public" if t.kind == "USTRUCT" else "private"
                    i = close + 1
                    continue
                spec = body[m.end():close]
                j = close + 1
                stop = re.compile(r"[;{]").search(body, j) if m.group(4) == "UFUNCTION" else re.compile(r";").search(body, j)
                decl = body[j:stop.start()].strip()
                # Default member initialisers may contain braces; a property always ends at ';'.
                self.member(t, m.group(4), spec, decl, access, ln, [s for s in stack])
                i = stop.start() if body[stop.start()] == "{" else stop.end()
            elif m.group(0) == "{":
                i = match(body, m.end() - 1, "{", "}") + 1
            elif m.group(0) == "(":
                i = match(body, m.end() - 1, "(", ")") + 1
        if not t.genline:
            self.issue("error", t.file, t.line, "generated-body", f"{t.name}: GENERATED_BODY() missing")

    def member(self, t, kind, spec, decl, access, line, conds):
        for c in conds:
            if kind == "UPROPERTY" and c != "WITH_EDITORONLY_DATA" or kind == "UFUNCTION" and c not in ("WITH_EDITOR", "WITH_EDITORONLY_DATA"):
                self.issue("error", t.file, line, "preprocessor", f"{t.name}: {kind} inside #if {c}")
        decl = re.sub(r"\s+", " ", decl)
        if kind == "UPROPERTY":
            d = re.sub(r"\s*(=.*|\{.*\})$", "", decl).strip()
            bits = re.search(r"\s*:\s*(\d+)$", d)
            if bits:
                d = d[:bits.start()]
            arr = re.search(r"\[[^\]]*\]$", d)
            if arr:
                d = d[:arr.start()]
            m = re.match(r"(.*[\s\*&>])(\w+)$", d)
            if not m:
                self.issue("error", t.file, line, "property", f"cannot parse property '{decl}'"); return
            if "," in re.sub(r"<.*>", "", d):
                self.issue("error", t.file, line, "property", f"{t.name}: one variable per UPROPERTY")
            mem = Member("prop", m.group(2), norm(m.group(1)), spec, access=access, line=line, default=decl, file=t.file)
            mem.bits, mem.array = bool(bits), bool(arr)
            if bits and mem.type not in ("uint8", "uint32", "uint16", "uint64", "bool"):
                self.issue("error", t.file, line, "bitfield", f"{t.name}::{mem.name}: bitfield type {mem.type}")
            if bits and "=" in decl and False:
                pass
            t.members.append(mem)
        else:
            q = decl.find("(")
            head = decl[:q].strip()
            end = match(decl, q, "(", ")")
            tail = decl[end + 1:]
            virt, stat = "virtual " in head + " ", "static " in head + " "
            head = re.sub(r"\b(virtual|static|inline|FORCEINLINE|explicit|constexpr|\w+_API|\[\[nodiscard\]\])\s+", "", head)
            m = re.match(r"(.*[\s\*&>])(\w+)$", head)
            if not m:
                self.issue("error", t.file, line, "function", f"cannot parse function '{decl}'"); return
            params = [parse_param(p) for p in split_args(decl[q + 1:end])]
            t.members.append(Member("func", m.group(2), norm(m.group(1)), spec, params, bool(re.match(r"\s*const\b", tail)), stat, virt, access, line, file=t.file))

    # ---- lookups ----
    def chain(self, name):
        while name:
            yield name
            if name in self.types:
                name = self.types[name].base
            else:
                name = self.engine_bases.get(name)

    def is_object(self, base):
        return bool(re.match(r"[UA][A-Z]\w*$", base))

    # ---- rules ----
    def check_type(self, t, ty, where, line, bp, is_prop):
        core = re.sub(r"\bconst\b", "", ty).replace("&", "").strip()
        bad = lambda rule, msg: self.issue("error", t.file, line, rule, f"{where}: {msg}")
        for u in UNREFLECTABLE:
            if re.match(r"%s\b" % u, core):
                bad("type", f"{ty} is not a reflected type"); return
        if "std::" in core or "BSLogic::" in core:
            bad("type", f"{ty} is not a reflected type"); return
        m = re.match(r"(TArray|TMap|TSet)<(.*)>$", core)
        if m:
            args = split_args(m.group(2))
            for a in args:
                if re.match(r"(TArray|TMap|TSet)<", a.strip()):
                    bad("nesting", f"nested container {ty}"); return
                self.check_type(t, a.strip(), where, line, bp, is_prop)
            return
        m = re.match(r"(TObjectPtr|TWeakObjectPtr|TSoftObjectPtr|TSubclassOf|TSoftClassPtr|TScriptInterface|TLazyObjectPtr|TEnumAsByte)<(.*)>$", core)
        if m:
            if m.group(1) == "TObjectPtr" and not is_prop:
                bad("type", "TObjectPtr is not allowed for UFUNCTION parameters or return values; use a raw pointer")
            inner = m.group(2).replace("const", "").strip()
            if m.group(1) not in ("TEnumAsByte", "TScriptInterface") and not self.is_object(inner):
                bad("type", f"{ty}: not a UObject class")
            return
        if core.endswith("*"):
            base = core.rstrip("*").strip()
            if core.endswith("**") or not self.is_object(base):
                bad("type", f"pointer to {base} cannot be reflected")
            elif is_prop:
                self.issue("warning", t.file, line, "raw-pointer", f"{where}: raw UObject pointer property; engine style is TObjectPtr")
            return
        if core in SCALARS:
            if bp and core in BP_BAD:
                bad("blueprint-type", f"type {core} is not supported by blueprint")
            return
        if self.is_object(core):
            bad("type", f"UObject {core} by value"); return
        if core in self.delegates:
            if not is_prop and self.delegates[core]["multicast"]:
                bad("type", f"multicast delegate {core} as parameter")
            return
        if core in self.types:
            o = self.types[core]
            if bp and not spec_has(o.spec, "BlueprintType"):
                bad("blueprint-type", f"{core} is not a BlueprintType")
            return
        if core in ENGINE_STRUCTS or re.match(r"E[A-Z]\w*(::Type)?$", core):
            if "::Type" in core:
                bad("type", f"{ty}: namespaced enum needs TEnumAsByte")
            return
        bad("type", f"{ty} is not a USTRUCT, UENUM or known engine type")

    def check(self):
        for t in list(self.types.values()):
            if t.kind == "UENUM":
                continue
            names = {}
            supers = list(self.chain(t.base)) if t.kind != "INTERFACE" else []
            parent_props = {}
            parent_funcs = {}
            for s in supers:
                if s in self.types:
                    for mm in self.types[s].members:
                        (parent_props if mm.kind == "prop" else parent_funcs).setdefault(mm.name.lower(), (s, mm.name))
                else:
                    for p in self.engine_props.get(s, ()):
                        parent_props.setdefault(p.lower(), (s, p))
            own = {m.name.lower(): m for m in t.members if m.kind == "prop"}
            if t.kind == "UCLASS" and t.base in self.types and self.types[t.base].kind == "UINTERFACE":
                self.issue("error", t.file, t.line, "class", "derives from a UInterface")
            for m in t.members:
                where = f"{t.name}::{m.name}"
                err = lambda rule, msg: self.issue("error", t.file, m.line, rule, f"{where}: {msg}")
                key = m.name.lower()
                if key in names:
                    err("duplicate", "reflected name used twice (UFUNCTIONs cannot be overloaded; names ignore case)")
                names[key] = m
                if m.kind == "prop":
                    bp = spec_has(m.spec, "BlueprintReadOnly", "BlueprintReadWrite")
                    if bp and m.access == "private" and "AllowPrivateAccess" not in m.spec:
                        err("private", "BlueprintReadOnly/ReadWrite on a private member without AllowPrivateAccess")
                    if spec_has(m.spec, "BlueprintReadOnly") and spec_has(m.spec, "BlueprintReadWrite"):
                        err("specifier", "both BlueprintReadOnly and BlueprintReadWrite")
                    if len([1 for s in ("EditAnywhere", "EditDefaultsOnly", "EditInstanceOnly", "VisibleAnywhere", "VisibleDefaultsOnly", "VisibleInstanceOnly") if spec_has(m.spec, s)]) > 1:
                        err("specifier", "more than one Edit/Visible specifier")
                    if t.kind == "USTRUCT" and spec_has(m.spec, "Instanced"):
                        self.issue("warning", t.file, m.line, "specifier", f"{where}: Instanced in a struct")
                    if spec_has(m.spec, "BlueprintAssignable", "BlueprintCallable", "BlueprintAuthorityOnly") and not self.delegates.get(m.type, {}).get("multicast"):
                        err("specifier", "BlueprintAssignable needs a dynamic multicast delegate")
                    if bp and m.type in self.delegates and self.delegates[m.type]["multicast"]:
                        err("specifier", "multicast delegate property cannot be BlueprintReadOnly/ReadWrite")
                    if bp and getattr(m, "array", False):
                        err("blueprint-type", "static arrays are not supported by blueprint")
                    if bp and t.kind == "USTRUCT" and not spec_has(t.spec, "BlueprintType"):
                        self.issue("warning", t.file, m.line, "blueprint-type", f"{where}: Blueprint access in a struct that is not BlueprintType")
                    if m.type.startswith("const "):
                        if not re.match(r"const \w+\*$", m.type):
                            err("type", "const property")
                    if m.type.endswith("&"):
                        err("type", "reference property")
                    self.check_type(t, m.type, where, m.line, bp, True)
                    if key in parent_props:
                        err("shadow", f"hides property {parent_props[key][1]} of {parent_props[key][0]}")
                    if m.name.startswith("b") and False:
                        pass
                    if spec_has(m.spec, "Category") and not re.search(r'Category\s*=\s*("[^"]+"|\w+)', m.spec):
                        err("specifier", "malformed Category")
                else:
                    ev = spec_has(m.spec, "BlueprintNativeEvent"); imp = spec_has(m.spec, "BlueprintImplementableEvent")
                    call = spec_has(m.spec, "BlueprintCallable", "BlueprintPure"); bp = call or ev or imp
                    if ev and m.virtual or imp and m.virtual:
                        err("event", "Blueprint events must not be virtual; the _Implementation is")
                    if ev and m.static or imp and m.static:
                        err("event", "Blueprint events must not be static")
                    if (ev or imp) and m.access == "private":
                        err("event", "Blueprint events must not be private")
                    if call and m.access == "private" and "AllowPrivateAccess" not in m.spec:
                        self.issue("uncertain", t.file, m.line, "private", f"{where}: BlueprintCallable on a private function")
                    outs = [p for p in m.params if p[0].endswith("&") and not p[0].startswith("const ")]
                    if spec_has(m.spec, "BlueprintPure") and m.type == "void" and not outs:
                        err("specifier", "BlueprintPure without return value or output parameter")
                    if spec_has(m.spec, "Server", "Client", "NetMulticast") and m.type != "void":
                        err("specifier", "RPC with return value")
                    if t.kind == "INTERFACE" and call and not (ev or imp) and "CannotImplementInterfaceInBlueprint" not in t.spec:
                        err("interface", "BlueprintCallable interface function must be an event, or the interface CannotImplementInterfaceInBlueprint")
                    for ty, pn, dv in m.params:
                        if not pn:
                            err("function", f"parameter '{ty}' has no name"); continue
                        self.check_type(t, ty, f"{where}({pn})", m.line, bp, False)
                        hit = own.get(pn.lower())
                        if hit:
                            err("shadow", f"parameter {pn} hides property {hit.name}")
                        elif pn.lower() in parent_props:
                            err("shadow", f"parameter {pn} hides property {parent_props[pn.lower()][1]} of {parent_props[pn.lower()][0]}")
                        if dv and (re.match(r"\{", dv) or re.search(r"\bstatic_cast|\bTEXT\(\"[^\"]*\"\)\s*\+|::StaticClass|BSLogic", dv)):
                            err("default", f"default value '{dv}' of {pn} cannot be parsed by UHT")
                        elif dv and re.match(r"(TArray|TMap|TSet)", ty):
                            err("default", f"container default value for {pn}")
                    if m.type.endswith("&") and not m.type.startswith("const "):
                        err("type", "returns a mutable reference")
                    if m.type != "void":
                        self.check_type(t, m.type, where, m.line, bp, False)
                    if key in parent_funcs:
                        err("function", f"UFUNCTION {m.name} redeclared; already in {parent_funcs[key][0]} (override without UFUNCTION)")
                    if key in own:
                        err("duplicate", "function and property share a name")
        # Dynamic bindings are checked by check_cpp.py, which has the .cpp files.

    # ---- output ----
    def user_declares(self, t, fn):
        return re.search(r"\b%s\s*\(" % re.escape(fn), t.body) is not None

    def sig(self, m, names=True, defaults=False):
        return ", ".join(f"{p[0]} {p[1]}" if names else p[0] for p in m.params)

    def generate(self, path, out):
        fid = "FID_" + path.stem
        lines = ["// Written by Tools/UEStubs/mini_uht.py.", "#pragma once", '#include "UObject/UE_GeneratedStub.h"', "#undef CURRENT_FILE_ID", f"#define CURRENT_FILE_ID {fid}"]
        gen_cpp = []
        for t in self.types.values():
            if t.file != path:
                continue
            if t.kind == "UENUM":
                gen_cpp.append(f"template<> UEnum* StaticEnum<{t.name}>() {{ return nullptr; }}")
                kw = "enum class" if t.underlying != "legacy" else None
                if kw:
                    lines.append(f"{kw} {t.name}{' : ' + t.underlying if t.underlying else ''};")
                    lines.append(f"template<> UEnum* StaticEnum<{t.name}>();")
                continue
            if not t.genline:
                continue
            b = []
            if t.kind == "USTRUCT":
                b.append("public: static UScriptStruct* StaticStruct();")
                if t.base:
                    b.append(f"using Super = {t.base};")
                gen_cpp.append(f"UScriptStruct* {t.name}::StaticStruct() {{ return nullptr; }}")
            elif t.kind == "INTERFACE":
                u = "U" + t.name[1:]
                b.append(f"protected: virtual ~{t.name}() {{}} public: using UClassType = {u}; using ThisClass = {t.name}; virtual UObject* _getUObject() const {{ return nullptr; }}")
                for m in [m for m in t.members if m.kind == "func" and spec_has(m.spec, "BlueprintNativeEvent", "BlueprintImplementableEvent")]:
                    c = " const" if m.const else ""
                    if spec_has(m.spec, "BlueprintNativeEvent") and not self.user_declares(t, m.name + "_Implementation"):
                        b.append(f"virtual {m.type} {m.name}_Implementation({self.sig(m)}){c} {{ {'return {};' if m.type != 'void' else ''} }}")
                    sep = ", " if m.params else ""
                    b.append(f"static {m.type} Execute_{m.name}({'const ' if m.const else ''}UObject* O{sep}{self.sig(m)});")
                    ret = "" if m.type == "void" else "return {};"
                    gen_cpp.append(f"{m.type} {t.name}::Execute_{m.name}({'const ' if m.const else ''}UObject*{sep}{self.sig(m, False)}) {{ {ret} }}")
                    gen_cpp.append(f"{m.type} {t.name}::{m.name}({self.sig(m, False)}){c} {{ {ret} }}")
            else:
                b.append(f"public: using Super = {t.base}; using ThisClass = {t.name}; static UClass* StaticClass(); {t.name}({t.name}&&) = delete; {t.name}(const {t.name}&) = delete; {t.name}& operator=(const {t.name}&) = delete;")
                gen_cpp.append(f"UClass* {t.name}::StaticClass() {{ return nullptr; }}")
                if t.kind == "UINTERFACE" or not t.has_ctor:
                    # Like UHT: chain FObjectInitializer only when the parent has such a constructor.
                    parent = self.types.get(t.base)
                    while parent and not parent.has_ctor and parent.base in self.types:
                        parent = self.types[parent.base]
                    if parent and parent.has_ctor and not re.search(r"\b%s\s*\(\s*const\s+FObjectInitializer" % parent.name, parent.body):
                        b.append(f"{t.name}() {{}}")
                    else:
                        b.append(f"{t.name}(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get()) : Super(ObjectInitializer) {{}}")
                for m in [m for m in t.members if m.kind == "func"]:
                    c = " const" if m.const else ""
                    ret = "" if m.type == "void" else "return {};"
                    if spec_has(m.spec, "BlueprintNativeEvent") and not self.user_declares(t, m.name + "_Implementation"):
                        b.append(f"virtual {m.type} {m.name}_Implementation({self.sig(m)}){c};")
                    if spec_has(m.spec, "BlueprintNativeEvent", "BlueprintImplementableEvent"):
                        gen_cpp.append(f"{m.type} {t.name}::{m.name}({self.sig(m, False)}){c} {{ {ret} }}")
                    if spec_has(m.spec, "WithValidation"):
                        b.append(f"bool {m.name}_Validate({self.sig(m)});")
                b.append("private:")
            lines.append(f"#define {fid}_{t.genline}_GENERATED_BODY " + " ".join(b))
        out.mkdir(parents=True, exist_ok=True)
        f = out / f"{path.stem}.generated.h"
        data = "\n".join(lines) + "\n"
        if not f.exists() or f.read_text(encoding="utf-8") != data:
            f.write_text(data, encoding="utf-8")
        return gen_cpp
