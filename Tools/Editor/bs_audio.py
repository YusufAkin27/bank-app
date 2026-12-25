"""Sound waves, sound classes, mix, concurrency and reverb effects."""
from bs_common import ART, P_AUDIO, Progress, create_asset, eal, enum, file_hash, get_prop, guard, import_file, load, mark, save, set_prop, unreal, up_to_date

SETTINGS = 3
BUSES = ("Music", "Dialogue", "Ambience", "Effects", "UI")
P_MIX = f"{P_AUDIO}/Mix"
# decay s, density, diffusion, gain, gain_hf, decay_hf_ratio, late_delay s; close to the rooms of Tools/Audio/dsp.py
REVERBS = {"Small": (.5, .9, .9, .28, .7, .7, .006), "Medium": (1.1, .95, .9, .30, .6, .65, .011), "Corridor": (2.3, 1.0, .75, .34, .5, .55, .018),
           "Large": (3.4, 1.0, 1.0, .32, .42, .45, .03), "Outdoor": (1.6, .3, .35, .10, .3, .3, .06)}


def classes(rep):
    out = {}
    for b in ("Master",) + BUSES:
        with guard(rep, f"SC_{b}"):
            c = create_asset(f"SC_{b}", P_MIX, unreal.SoundClass, unreal.SoundClassFactory())
            p = get_prop(c, "Properties")
            set_prop(p, b == "UI", "bIsUISound", "is_ui_sound", rep=rep)
            set_prop(p, b == "Music", "bIsMusic", rep=rep)
            set_prop(p, b in ("Effects", "Ambience", "Dialogue"), "bReverb", rep=rep)
            set_prop(c, p, "Properties", rep=rep)
            out[b] = c
    with guard(rep, "SC_Master children"):
        set_prop(out["Master"], [out[b] for b in BUSES], "ChildClasses", rep=rep)
    for c in out.values():
        save(c)
    rep.count("sound classes", len(out))
    with guard(rep, "MIX_BlindSpot"):
        mix = create_asset("MIX_BlindSpot", P_MIX, unreal.SoundMix, unreal.SoundMixFactory())
        adj = []
        for b in BUSES:
            a = unreal.SoundClassAdjuster()
            set_prop(a, out[b], "SoundClassObject", rep=rep)
            adj.append(a)
        set_prop(mix, adj, "SoundClassEffects", rep=rep)
        save(mix)
    return out


def reverbs(rep):
    keys = (("DecayTime",), ("Density",), ("Diffusion",), ("Gain",), ("GainHF", "gain_hf"), ("DecayHFRatio", "decay_hf_ratio"), ("LateDelay",))
    for n, v in REVERBS.items():
        with guard(rep, f"RV_{n}"):
            r = create_asset(f"RV_{n}", P_MIX, unreal.ReverbEffect, unreal.ReverbEffectFactory())
            for k, x in zip(keys, v):
                set_prop(r, x, *k, rep=rep)
            save(r)
            rep.count("reverbs")


def run(src, rep):
    sc = classes(rep)
    reverbs(rep)
    con = None
    with guard(rep, "CON_Steps"):
        con = create_asset("CON_Steps", P_MIX, unreal.SoundConcurrency, unreal.SoundConcurrencyFactory())
        s = get_prop(con, "Concurrency")
        set_prop(s, 4, "MaxCount", rep=rep)
        set_prop(con, s, "Concurrency", rep=rep)
        save(con)
    for cue, rel in Progress([(c, f) for c, i in src.audio.items() for f in i["files"]], "Sounds"):
        with guard(rep, rel):
            info, p = src.audio[cue], ART / rel
            folder, name = f"{P_AUDIO}/{info['bus']}", p.stem
            if info["status"] == "placeholder":
                rep.count("placeholders")
            h = file_hash(p, f"wav{SETTINGS}{info['loop']}")
            if up_to_date(f"{folder}/{name}", h):
                rep.count("unchanged")
                continue
            import_file(p, folder, name)
            w = eal().load_asset(f"{folder}/{name}")
            if not isinstance(w, unreal.SoundWave):
                raise RuntimeError(f"imported as {type(w).__name__}")
            set_prop(w, bool(info["loop"]), "bLooping", rep=rep)
            if info["bus"] in sc:
                set_prop(w, sc[info["bus"]], "SoundClassObject", rep=rep)
            # ADPCM decodes cheaper for the many short steps and impacts; Bink for everything long.
            short = info["seconds"] < 1.2 and not info["loop"]
            with guard(rep, "compression"):
                set_prop(w, enum("SoundAssetCompressionType", "ADPCM" if short else "BINK_AUDIO"), "SoundAssetCompressionType", rep=rep)
            if info["loop"] and info["bus"] in ("Ambience", "Music"):
                with guard(rep, "virtualization"):  # beds keep their position while inaudible
                    set_prop(w, enum("VirtualizationMode", "PLAY_WHEN_SILENT"), "VirtualizationMode", rep=rep)
            if con and cue.startswith("Step_"):
                set_prop(w, {con}, "ConcurrencySet", rep=rep)
            d = w.get_editor_property("duration")
            if abs(d - max(v["seconds"] for v in info["variations"] if v["file"] == rel)) > .1:
                rep.warn(f"{name}: duration {d:.2f} s differs from audio.json")
            mark(w, h)
            save(w)
            rep.count("imported")
    if not load(f"{P_MIX}/SC_Master"):
        rep.error("SC_Master is missing")
