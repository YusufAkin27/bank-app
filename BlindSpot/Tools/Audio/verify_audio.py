#!/usr/bin/env python3
"""Check SourceArt/Audio against TECHNICAL_DESIGN.md section 5. Measures files only; it does not judge how they sound.
Exit code 1 when anything is wrong."""
import csv
import hashlib
import json
import re
import sys
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsp import loudness, true_peak  # noqa: E402

AUDIO = ROOT / "SourceArt" / "Audio"
MAX_TOTAL_MB = 150


def contract():
    """Cue -> bus, parsed from the contract so the check cannot drift from it."""
    txt = (ROOT / "TECHNICAL_DESIGN.md").read_text("utf-8")
    sec = txt[txt.index("- Ses ipuçları"):txt.index("## 6.")]
    out = {}
    for line in sec.splitlines():
        parts = re.split(r"\b(Ambience|Effects|Dialogue|Music|UI)(?:/ayak)?:", line) if not line.startswith("- Ses") else ["", ""]
        if len(parts) == 1 and "Yaratık:" in line:
            parts = ["", "Effects", line]
        for bus, body in zip(parts[1::2], parts[2::2]):
            for block in re.findall(r"`([^`]+)`", body):
                for m in re.finditer(r"([A-Z]\w*?_?)\{([^}]+)\}|([A-Z]\w+)", block):
                    names = [m[1] + s.strip() for s in m[2].split(",")] if m[2] else [m[3]]
                    out.update({n: bus for n in names})
    return out


def main():
    man = json.loads((ROOT / "SourceArt/Manifests/audio.json").read_text("utf-8"))
    want = contract()
    bad, warn, hashes, total, nfiles = [], [], {}, 0, 0
    for c in sorted(set(want) - set(man)):
        bad.append(f"{c}: in the contract but not in audio.json")
    for c in sorted(set(man) - set(want)):
        warn.append(f"{c}: generated but not in the contract")
    listed = set()
    for name, info in man.items():
        if want.get(name, info["bus"]) != info["bus"]:
            bad.append(f"{name}: bus {info['bus']}, contract says {want[name]}")
        if len(info["files"]) != (5 if name.startswith("Step_") else 1):
            bad.append(f"{name}: {len(info['files'])} variations")
        for rel in info["files"]:
            p = ROOT / "SourceArt" / rel
            listed.add(p)
            if not p.exists():
                bad.append(f"{rel}: missing")
                continue
            nfiles += 1
            total += p.stat().st_size
            with wave.open(str(p)) as w:
                fmt = (w.getframerate(), w.getsampwidth(), w.getnchannels())
                x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, fmt[2]) / 32768
            if fmt[:2] != (48000, 2) or fmt[2] != info["channels"]:
                bad.append(f"{rel}: format {fmt}")
            h = hashlib.sha256(x.tobytes()).hexdigest()
            if h in hashes:
                bad.append(f"{rel}: identical to {hashes[h]}")
            hashes[h] = rel
            pk, tp, rms = np.abs(x).max(), true_peak(x), np.sqrt(np.mean(x ** 2))
            if pk >= 0.9999 or tp > 1.0:
                bad.append(f"{rel}: clipping, true peak {20 * np.log10(tp):.2f} dBTP")
            if pk < 0.03 or rms < 3e-4:
                bad.append(f"{rel}: nearly silent (peak {pk:.4f})")
            if np.abs(x.mean(0)).max() > 1e-3:
                bad.append(f"{rel}: DC offset {x.mean(0)}")
            run = np.diff(np.flatnonzero(np.r_[True, np.abs(x).max(1) > 4e-5, True])).max() / 48000
            if run > (6 if info["loop"] else 1.0):
                bad.append(f"{rel}: {run:.1f} s of digital silence")
            if info["loop"]:
                # The step across the seam and the change of slope must look like any other sample pair near it.
                y = np.concatenate([x[-4800:], x[:4800]])
                d1, d2 = np.abs(np.diff(y, axis=0)).max(1), np.abs(np.diff(y, 2, axis=0)).max(1)
                seam1, seam2 = d1[4799], d2[4798:4800].max()
                lim = 1.5 / 32768 * 2
                if seam1 > max(1.2 * np.percentile(d1, 99.9), lim) or seam2 > max(1.2 * np.percentile(d2, 99.9), 2 * lim):
                    bad.append(f"{rel}: loop seam step {seam1:.4f} / {seam2:.4f}")
                a, b = (20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-6) for s in (x[-4800:], x[:4800]))
                if abs(a - b) > 9 and max(a, b) > -45 and info["bus"] in ("Ambience", "Music") and info["channels"] == 2:
                    warn.append(f"{rel}: level changes {abs(a - b):.0f} dB across the seam")
            else:
                if np.abs(x[0]).max() > 2e-3 or np.abs(x[-1]).max() > 2e-3:
                    bad.append(f"{rel}: does not start/end at zero")
            v = next(q for q in info["variations"] if q["file"] == rel)
            if abs(v["seconds"] - x.shape[0] / 48000) > .01 or abs(v["lufs_momentary_max"] - loudness(x)[1]) > .3:
                bad.append(f"{rel}: audio.json does not describe this file, run generate_audio.py")
    for p in AUDIO.rglob("*.wav"):
        if p not in listed:
            bad.append(f"{p.relative_to(ROOT)}: not listed in audio.json")
    if total > MAX_TOTAL_MB * 1e6:
        bad.append(f"total size {total / 1e6:.0f} MB > {MAX_TOTAL_MB} MB")
    table = ROOT / "Content/BlindSpot/Data/Tables/DT_AudioCues.csv"
    if table.exists():
        rows = {next(iter(r.values())): r for r in csv.DictReader(table.open(encoding="utf-8-sig"))}
        warn += [f"DT_AudioCues has no row {c}" for c in sorted(set(want) - set(rows))]
        for c, r in rows.items():
            if c in man and (r.get("bLoop", "").lower() == "true") != man[c]["loop"]:
                warn.append(f"DT_AudioCues {c}: bLoop={r.get('bLoop')}, audio.json loop={man[c]['loop']}")
    for w_ in warn:
        print("WARN ", w_)
    for b in bad:
        print("ERROR", b)
    ph = [n for n, i in man.items() if i["status"] == "placeholder"]
    print(f"{len(want)} contract cues, {len(man)} in manifest, {nfiles} files, {total / 1e6:.1f} MB, {len(bad)} errors, {len(warn)} warnings")
    print(f"{len(ph)} placeholders: {', '.join(ph)}")
    print("Nobody has listened to these files; all checks are numerical.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
