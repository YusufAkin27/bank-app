"""Render every bs_shots entry of the .blend files in KorNokta/Blender at 3840x2160 with Cycles on the best device.
RENDER_4K.bat starts it as:  blender -b --factory-startup --python render_4k.py -- [options]
Driver: one Blender process per .blend and attempt, so a graphics memory crash only costs one picture. OptiX, then CUDA, then CPU.
Options: --only 01,19,Door207   --files Door207.blend   --samples 512   --device auto|OPTIX|CUDA|CPU   --scale 50   --force   --sequences   --list"""
import argparse, hashlib, json, os, re, subprocess, sys, time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blend_shots as bsh

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except (AttributeError, ValueError):
        pass

DATA_ERROR, OUT_OF_MEMORY, NO_DEVICE = 11, 13, 14           # exit codes of a render process; anything else that is not 0 = crash
# (texture size limit, tile size): what an 8 GB card gets when the full quality does not fit
LEVELS = [("OFF", 2048), ("4096", 1024), ("2048", 1024), ("1024", 512)]
LOG = "render_log.json"


def options():
    a = argparse.ArgumentParser(prog="RENDER_4K.bat")
    a.add_argument("--only", default="", help="numaralar ya da adlar, virgülle: 01,19,Door207")
    a.add_argument("--files", default="", help="yalnızca bu .blend dosyaları, virgülle")
    a.add_argument("--samples", type=int, default=0, help="örnek sayısı (varsayılan: dosyadaki değer ya da 512)")
    a.add_argument("--device", default="auto", type=lambda s: s if s == "auto" else s.upper(), choices=["auto", "OPTIX", "CUDA", "CPU"])
    a.add_argument("--scale", type=int, default=100, help="çözünürlük yüzdesi; hızlı deneme için 25")
    a.add_argument("--force", action="store_true", help="bitmiş görselleri de yeniden üret")
    a.add_argument("--sequences", action="store_true", help="animasyon karelerini de üret (1920x1080)")
    a.add_argument("--list", action="store_true", help="yalnızca listele")
    a.add_argument("--blend-dir", default=bsh.BLEND)
    a.add_argument("--out", default=os.path.join(bsh.KN, "Renders", "4K"))
    a.add_argument("--child", default="", help=argparse.SUPPRESS)
    a.add_argument("--since", type=float, default=0, help=argparse.SUPPRESS)
    a.add_argument("--level", type=int, default=0, help=argparse.SUPPRESS)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    return a.parse_args(argv)


def say(*t):
    print("@@", *t, flush=True)


def load_log(out):
    try:
        with open(os.path.join(out, LOG), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_log(out, d):
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, LOG)
    with open(p + ".part", "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False, sort_keys=True)
    os.replace(p + ".part", p)


def png_size(p):
    try:
        with open(p, "rb") as f:
            h = f.read(24)
            f.seek(-8, 2)
            if h[:8] == b"\x89PNG\r\n\x1a\n" and f.read(4) == b"IEND":
                return int.from_bytes(h[16:20], "big"), int.from_bytes(h[20:24], "big")
    except OSError:
        pass
    return None


# ---------------------------------------------------------------- render process
def set_device(kind):
    c = bpy.context.scene.cycles
    if kind == "CPU":
        c.device = "CPU"
        return "CPU"
    if "cycles" not in bpy.context.preferences.addons:
        bpy.ops.preferences.addon_enable(module="cycles")
    p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = kind
    except TypeError:                               # this Blender or computer has no such device type
        return None
    (p.refresh_devices if hasattr(p, "refresh_devices") else p.get_devices)()
    names = []
    for d in p.devices:
        d.use = d.type == kind                      # the CPU stays off: it slows OptiX down
        if d.use:
            names.append(d.name)
    c.device = "GPU"
    return ", ".join(names) or None


def fingerprint(path):
    """Content of the .blend plus name and size of its external pictures."""
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    for i in sorted(bsh.images(), key=lambda i: i.name):
        p = bpy.path.abspath(i.filepath_raw)
        h.update(f"{os.path.basename(p)}:{os.path.getsize(p) if os.path.isfile(p) else -1}".encode())
    return h.hexdigest()


def override(kind):
    m = bpy.data.materials.new("BS_Override_" + kind)
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (.42, .41, .40, 1)
    b.inputs["Roughness"].default_value = .6
    if kind == "wire":
        w = t.nodes.new("ShaderNodeWireframe")
        w.use_pixel_size = True
        w.inputs[0].default_value = 1.3
        mix = t.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        a, c = [s for s in mix.inputs if s.type == "RGBA"]
        a.default_value, c.default_value = (.55, .55, .54, 1), (.01, .02, .03, 1)
        t.links.new(w.outputs[0], next(s for s in mix.inputs if s.type == "VALUE"))
        t.links.new(next(s for s in mix.outputs if s.type == "RGBA"), b.inputs["Base Color"])
    return m


def settings(o, level, kind):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    limit, tile = LEVELS[min(level, len(LEVELS) - 1)]
    s.render.use_file_extension = True
    s.render.use_overwrite = True
    s.render.use_placeholder = False
    s.render.use_border = False
    s.render.use_persistent_data = level == 0
    s.render.threads_mode = "FIXED" if os.environ.get("BS_THREADS") else "AUTO"
    if os.environ.get("BS_THREADS"):
        s.render.threads = int(os.environ["BS_THREADS"])
    f = s.render.image_settings
    if hasattr(f, "media_type"):
        f.media_type = "IMAGE"
    f.file_format, f.color_mode, f.color_depth, f.compression = "PNG", "RGB", "8", 30
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .01
    c.adaptive_min_samples = 0
    c.time_limit = 0
    c.use_auto_tile = True
    c.tile_size = tile
    c.use_denoising = True
    for d in ("OPENIMAGEDENOISE", "OPTIX"):
        try:
            c.denoiser = d
            break
        except TypeError:
            pass
    for k, v in (("denoising_input_passes", "RGB_ALBEDO_NORMAL"), ("denoising_prefilter", "ACCURATE"), ("denoising_quality", "HIGH"),
                 ("denoising_use_gpu", kind != "CPU" and level < 2)):
        try:
            setattr(c, k, v)
        except (AttributeError, TypeError) as ex:
            print("setting", k, ex)
    if limit != "OFF":
        old = c.texture_limit_render
        if old == "OFF" or not s.render.use_simplify or int(old) > int(limit):
            if not s.render.use_simplify:           # switch on the texture limit only, nothing else
                s.render.use_simplify = True
                s.render.simplify_subdivision_render = 99
                s.render.simplify_child_particles_render = 1
            c.texture_limit_render = limit


def progress():
    """Blender 5 prints no render statistics in the background: pass them to the driver, every two seconds."""
    last = [0.0]

    def f(stats, *_):
        if isinstance(stats, str) and ("Sample" in stats or "Loading" in stats) and time.time() - last[0] > 2:
            last[0] = time.time()
            print("%%", stats, flush=True)
    bpy.app.handlers.render_stats.append(f)


def child(o):
    """Render the shots of one .blend. Exit code tells the driver what to do next."""
    path = os.path.abspath(o.child)
    try:
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
        shots = bsh.read(bsh.SHOTS, [])
    except Exception as ex:
        say("HATA dosya açılamadı:", ex)
        return DATA_ERROR
    shots = [s for s in shots if wanted(o, s) and ("frames" not in s or o.sequences or o.list)]
    if not shots:
        say("Bu dosyada istenen görsel yok.")
        return 0
    if o.list:
        for s in shots:
            say(f"  {s['output']:34} kamera {s['camera']:18} durum {s.get('state', 'Normal')}" + ("  (animasyon)" if "frames" in s else ""))
        return 0
    fp, log, sc = fingerprint(path), load_log(o.out), bpy.context.scene
    dev = set_device(o.device)
    if not dev:
        return NO_DEVICE
    found = bsh.relink()
    if found:
        say(f"{len(found)} doku ada göre yeniden bağlandı")
    miss = bsh.missing_files()
    for kind, p in miss[:20]:
        say(f"UYARI eksik dosya ({kind}): {p}")
    settings(o, o.level, o.device)
    progress()
    say(f"Aygıt: {o.device} ({dev}), doku sınırı {LEVELS[o.level][0]}, karo {LEVELS[o.level][1]}")
    base = (sc.view_settings.exposure, sc.frame_current)
    bad = 0
    for n, s in enumerate(shots, 1):
        name = s.get("output", "?")
        cam = bpy.data.objects.get(s.get("camera", ""))
        if not cam or cam.type != "CAMERA" or not bsh.folder(s):
            say(f"HATA {name}: kamera ya da klasör adı geçersiz ({s.get('camera')})")
            bad += 1
            continue
        seq = s.get("frames")
        res = s.get("res") or ([1920, 1080] if seq else [3840, 2160])
        res = [max(16, r * o.scale // 100) for r in res]
        samples = o.samples or (256 if seq else min(1024, max(256, s.get("samples", 512))))
        if o.device == "CPU" and not o.samples:
            samples = 256
        d = os.path.join(o.out, bsh.folder(s))
        stem = os.path.join(d, name)
        jobs = [(f, os.path.join(stem, f"{f:04d}.png")) for f in range(seq[0], seq[1] + 1)] if seq else [(s.get("frame"), stem + ".png")]
        key = f"{fp}:{json.dumps(s, sort_keys=True)}:{o.samples}"
        old = log.get(name, {})
        fresh = old.get("key") == key and old.get("time", 0) >= o.since
        todo = [j for j in jobs if not fresh or png_size(j[1]) != tuple(res)]
        if not todo:
            say(f"[{n}/{len(shots)}] {name}: zaten hazır")
            continue
        if seq and not fresh:                       # frames of an older version of the scene; the entry lets a restart keep the new ones
            for _, p in jobs:
                if os.path.isfile(p):
                    os.remove(p)
            log[name] = {"key": key, "time": time.time(), "texture_limit": LEVELS[o.level][0], "unfinished": True}
            save_log(o.out, log)
        restore, over, act = None, None, None
        vl = bpy.context.view_layer
        try:
            if s.get("action"):
                a, _, b = s["action"].partition(":")
                ob = bpy.data.objects[a]
                ad = ob.animation_data or ob.animation_data_create()
                act = (ad, ad.action, getattr(ad, "action_slot", None))
                ad.action = bpy.data.actions[b]
                if hasattr(ad, "action_slot") and not ad.action_slot and len(ad.action_suitable_slots):
                    ad.action_slot = ad.action_suitable_slots[0]
            restore = bsh.apply_state(s.get("state", "Normal"))
            if s.get("override"):
                over = vl.material_override
                vl.material_override = bpy.data.materials.get("BS_Override_" + s["override"]) or override(s["override"])
            sc.camera = cam
            sc.view_settings.exposure += s.get("exposure", 0)
            sc.render.resolution_x, sc.render.resolution_y = res
            sc.render.resolution_percentage = 100
            sc.cycles.samples = samples
            t0 = time.time()
            for f, p in todo:
                if f is not None:
                    sc.frame_set(f)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                part = p[:-4] + ".part.png"
                say(f"[{n}/{len(shots)}] {name}" + (f" kare {f}" if seq else "") + f": {res[0]}x{res[1]}, en çok {samples} örnek ...")
                sc.render.filepath = part
                bpy.ops.render.render(write_still=True)
                if png_size(part) != tuple(res):
                    raise RuntimeError("the picture was not written completely")
                os.replace(part, p)
            dt = time.time() - t0
            log = load_log(o.out)
            log[name] = {"key": key, "time": time.time(), "file": os.path.relpath(p if not seq else stem, o.out).replace("\\", "/"), "blend": os.path.basename(path), "state": s.get("state", "Normal"),
                         "camera": s["camera"], "resolution": res, "samples": samples, "device": f"{o.device} ({dev})", "texture_limit": LEVELS[o.level][0],
                         "missing_files": len(miss), "seconds": round(dt, 1), "blender": bpy.app.version_string}
            save_log(o.out, log)
            say(f"TAMAM {name}: {dt / 60:.1f} dakika")
        except Exception as ex:
            t = str(ex).strip()
            if re.search(r"out of (GPU |device |host )?memory|OUT_OF_MEMORY|ALLOC_FAILED|failed to allocate|Failed to create .*(buffer|texture|array)", t, re.I):
                say(f"Ekran kartı belleği yetmedi: {name}")
                return OUT_OF_MEMORY
            if o.device != "CPU" and re.search(r"optix|cuda|kernel|driver", t, re.I):
                say(f"{o.device} hatası: {t[-300:]}")
                return NO_DEVICE
            say(f"HATA {name}: {t[-400:]}")
            bad += 1
        finally:
            if restore:
                restore()
            if s.get("override"):
                vl.material_override = over
            if act:
                act[0].action = act[1]
                if act[1] and act[2]:
                    act[0].action_slot = act[2]
            sc.view_settings.exposure = base[0]
            if sc.frame_current != base[1]:
                sc.frame_set(base[1])
    return DATA_ERROR if bad else 0


def wanted(o, s):
    n = str(s.get("output", ""))
    if not o.only:
        return True
    return any(w.lower() in n.lower() if not w.isdigit() else bsh.number(n) == int(w) for w in re.split(r"[,\s]+", o.only) if w)


# ---------------------------------------------------------------- driver
def command(args):
    exe = bpy.app.binary_path
    if exe:
        return [exe, "-b", "--factory-startup", "--python-exit-code", "15", "--python", os.path.abspath(__file__), "--"] + args
    return [sys.executable, os.path.abspath(__file__)] + args   # bpy as a Python module


def private(text):
    """The log may be sent to others: no user name in it."""
    home = os.path.expanduser("~")
    for h in {home, home.replace("\\", "/")} if len(home) > 3 else ():
        text = re.sub(re.escape(h), "~", text, flags=re.I)
    return text


def run(args, logfile):
    """Start one render process, show its messages and one progress line."""
    p = subprocess.Popen(command(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    oom, dirty = False, False
    try:
        with open(logfile, "a", encoding="utf-8") as lf:
            lf.write(private(f"\n==== {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(args)}\n"))
            for line in p.stdout:
                line = line.rstrip()
                if line.startswith("@@"):
                    print((" " * 78 + "\r" if dirty else "") + "   " + line[2:], flush=True)
                    dirty = False
                    lf.write(private(line) + "\n")
                    continue
                if line.startswith("%%"):
                    m = re.search(r"Sample (\d+)/(\d+)", line)
                    r = re.search(r"Remaining:\s*([\d:]+)", line)
                    dirty = True
                    t = f"örnek {m.group(1)}/{m.group(2)}" + (f", kalan {r.group(1)}" if r else "") if m else "hazırlanıyor (ekran kartında ilk seferde birkaç dakika sürebilir)"
                    print(f"      {t:<70}", end="\r", flush=True)
                    continue
                lf.write(private(line) + "\n")
                oom |= bool(re.search(r"out of (GPU |device )?memory|OUT_OF_MEMORY|ALLOC_FAILED", line, re.I))
        code = p.wait()
    except BaseException:
        p.kill()
        p.wait()
        raise
    return OUT_OF_MEMORY if oom and code not in (0, NO_DEVICE) else code


def keep_awake(on):
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x1 if on else 0))


def main():
    o = options()
    if o.child:
        return child(o)
    files = sorted(os.path.join(r, f) for r, _, fs in os.walk(o.blend_dir) for f in fs if f.lower().endswith(".blend") and "V04_Backup" not in r)
    if o.files:
        w = [x.strip().lower() for x in o.files.split(",") if x.strip()]
        files = [f for f in files if any(x in os.path.basename(f).lower() for x in w)]
    if not files:
        print("Hiç .blend dosyası bulunamadı:", o.blend_dir)
        return 1
    os.makedirs(o.out, exist_ok=True)
    logfile = os.path.join(o.out, "render_log.txt")
    print(f"Blender {bpy.app.version_string}, {len(files)} dosya. Çıktı: {o.out}")
    ladder = [("OPTIX", i) for i in range(4)] + [("CUDA", i) for i in range(4)] + [("CPU", 0)]
    if o.device != "auto":
        ladder = [x for x in ladder if x[0] == o.device]
    dead, failed = set(), []
    keep_awake(True)
    try:
        for n, f in enumerate(files, 1):
            print(f"\n[{n}/{len(files)}] {os.path.relpath(f, o.blend_dir)}")
            base = ["--child", f, "--out", o.out, "--only", o.only, "--samples", str(o.samples), "--scale", str(o.scale)] + (["--since", str(time.time())] if o.force else []) + [x for x, on in (("--sequences", o.sequences), ("--list", o.list)) if on]
            code, first, reached = 1, True, -1
            for kind, level in ladder:
                if kind in dead or kind == "CUDA" and level < min(reached, 3):
                    continue
                if not first:
                    print(f"   Yeniden deneniyor: {kind}" + (f", doku sınırı {LEVELS[level][0]}" if level else ""))
                    if kind == "CPU":
                        print("   Ekran kartı kullanılamadı; işlemciyle devam ediliyor. Bu çok daha yavaştır.")
                t0 = time.time()
                code = run(base + ["--device", kind, "--level", str(level)], logfile)
                first = False
                if code in (0, DATA_ERROR):
                    break
                if code == NO_DEVICE:
                    dead.add(kind)
                    print(f"   {kind} bu bilgisayarda kullanılamıyor.")
                    continue
                reached = max(reached, level)
                if code != OUT_OF_MEMORY:
                    print(f"   Blender beklenmedik şekilde kapandı (kod {code}, {time.time() - t0:.0f} saniye). Ayrıntı: {logfile}")
            if code:
                failed.append(os.path.basename(f))
    except KeyboardInterrupt:
        print("\nDurduruldu. Aynı dosyayı yeniden çalıştırınca bitmiş görseller atlanır.")
        return 1
    finally:
        keep_awake(False)
    if o.list:
        return 0
    log = load_log(o.out)
    print(f"\nToplam {sum(not v.get('unfinished') for v in log.values())} görsel hazır: {o.out}")
    low = sorted(k for k, v in log.items() if v["texture_limit"] != "OFF")
    if low:
        print("Bellek yetmediği için dokuları küçültülerek üretilenler: " + ", ".join(low))
    if failed:
        print("Tamamlanamayan dosyalar: " + ", ".join(failed) + f"\nAyrıntı: {logfile}")
    return 1 if failed else 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    if bpy.app.binary_path or code:
        os._exit(code)                              # skips Blender's own shutdown, which can crash after a graphics memory error
