#!/usr/bin/env python3
"""Generate all BLIND SPOT cues: python3 Tools/Audio/generate_audio.py [--only Cue ...] [--jobs 2]
Deterministic: each cue has its own fixed random seed. Needs numpy + scipy; Vo_* and Wit_Whisper also need espeak-ng."""
import argparse
import json
import os
import sys
import time
import traceback
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsp import SR, loudness, master, true_peak  # noqa: E402
from registry import CUES, rng_for  # noqa: E402
for mod in ("cues_ambience", "cues_effects", "cues_foley", "cues_voice", "cues_music"):
    if (Path(__file__).parent / f"{mod}.py").exists():
        __import__(mod)

OUT = ROOT / "SourceArt" / "Audio"
MANIFEST = ROOT / "SourceArt" / "Manifests" / "audio.json"


def write_wav(path, x, rng):
    path.parent.mkdir(parents=True, exist_ok=True)
    x = x[:, None] if x.ndim == 1 else x
    d = (rng.random(x.shape) - rng.random(x.shape))  # TPDF dither
    if x.shape[0]:
        d[0] = d[-1] = 0
    q = np.clip(np.round(x * 32767 + d), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.tobytes())


def render(job):
    name, v = job
    c = CUES[name]
    t0 = time.time()
    try:
        fn = c["fn"]
        rng = rng_for(name, v)
        x = fn(rng, v) if c["count"] > 1 else fn(rng)
        x = master(x, c["loop"], c["lufs"], c["peak"])
        rel = f"Audio/{c['bus']}/{name}_{v:02d}.wav"
        write_wav(ROOT / "SourceArt" / rel, x, rng)
        integ, mom = loudness(x)
        db = lambda a: round(20 * float(np.log10(max(a, 1e-9))), 2)
        info = dict(file=rel, seconds=round(x.shape[0] / SR, 3), peak_db=db(np.abs(x).max()), true_peak_db=db(true_peak(x)),
                    rms_db=db(np.sqrt(np.mean(x ** 2))), lufs_integrated=round(integ, 1), lufs_momentary_max=round(mom, 1),
                    channels=1 if x.ndim == 1 else x.shape[1])
        return name, v, info, time.time() - t0, None
    except Exception:
        return name, v, None, time.time() - t0, traceback.format_exc()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="cue names; a trailing * matches a prefix")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    names = [n for n in CUES if not a.only or any(n == p or (p.endswith("*") and n.startswith(p[:-1])) for p in a.only)]
    jobs = [(n, v) for n in names for v in range(1, CUES[n]["count"] + 1)]
    man = json.loads(MANIFEST.read_text("utf-8")) if MANIFEST.exists() else {}
    man = {k: v for k, v in man.items() if k in CUES}
    res, failed = {}, 0
    with ProcessPoolExecutor(a.jobs) as ex:
        for name, v, info, dt, err in ex.map(render, jobs):
            if err:
                failed += 1
                print(f"FAIL {name}_{v:02d}\n{err}")
                continue
            res.setdefault(name, []).append(info)
            print(f"{name}_{v:02d} {info['seconds']:7.2f}s ch{info['channels']} tp {info['true_peak_db']:6.1f} "
                  f"I {info['lufs_integrated']:6.1f} M {info['lufs_momentary_max']:6.1f}  ({dt:.1f}s)", flush=True)
    for n, infos in res.items():
        c = CUES[n]
        i0 = infos[0]
        man[n] = dict(bus=c["bus"], files=[i["file"] for i in infos], loop=c["loop"], channels=i0["channels"], sample_rate=SR,
                      seconds=max(i["seconds"] for i in infos), peak=max(i["true_peak_db"] for i in infos),
                      rms=round(float(np.mean([i["rms_db"] for i in infos])), 2), lufs_target=c["lufs"],
                      status=c["status"], listened=False, source="Tools/Audio (procedural)", variations=infos)
        if c["note"]:
            man[n]["note"] = c["note"]
        if c["text"]:
            man[n]["text"] = c["text"]
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(sorted(man.items())), ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(jobs) - failed} rendered, {failed} failed, manifest has {len(man)} cues")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
