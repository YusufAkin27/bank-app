#!/usr/bin/env python3
"""Contact sheet of spectrograms (log frequency 30 Hz-20 kHz, 80 dB range) with the RMS envelope below.
python3 Tools/Audio/inspect_audio.py out.png Cue [Cue ...]   (needs Pillow; a trailing * matches a prefix)"""
import sys
import wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import signal

AUDIO = Path(__file__).resolve().parents[2] / "SourceArt" / "Audio"
W, H, E = 380, 190, 40


def tile(path):
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()) / 32768
    m = x.mean(1)
    if m.size < 4096:
        m = np.pad(m, (0, 4096 - m.size))
    f, t, S = signal.stft(m, 48000, nperseg=2048, noverlap=2048 - max(32, m.size // (W * 2)))
    P = 20 * np.log10(np.abs(S) + 1e-7)
    fy = np.geomspace(20000, 30, H)
    img = P[np.clip(np.searchsorted(f, fy), 0, f.size - 1)][:, np.linspace(0, t.size - 1, W).astype(int)]
    v = np.clip((img - P.max() + 80) / 80, 0, 1)
    rgb = np.stack([np.clip(v * 3 - .7, 0, 1), np.clip(v * 2 - 1, 0, 1), np.clip(np.sin(v * np.pi) * .9, 0, 1)], -1)
    im = Image.new("RGB", (W, H + E + 14))
    im.paste(Image.fromarray((rgb * 255).astype("uint8")), (0, 14))
    d = ImageDraw.Draw(im)
    k = max(1, x.shape[0] // W)
    e = np.sqrt((x[:k * (x.shape[0] // k)] ** 2).mean(1).reshape(-1, k).mean(1))
    for i, a in enumerate(e[:W]):
        d.line([(i, H + E + 14), (i, H + E + 14 - E * np.clip((20 * np.log10(a + 1e-6) + 70) / 70, 0, 1))], fill=(120, 220, 120))
    for fr in (100, 1000, 10000):
        y = 14 + int(np.argmin(np.abs(fy - fr)))
        d.line([(0, y), (6, y)], fill=(255, 255, 255))
    d.text((3, 1), f"{path.stem}  {x.shape[0] / 48000:.2f}s", fill=(255, 255, 255))
    return im


def main():
    files = sorted(p for a in sys.argv[2:] for p in AUDIO.glob(f"*/{a if a.endswith('*') else a + '_0[1-9]'}.wav"))
    cols = min(4, len(files))
    sheet = Image.new("RGB", (cols * (W + 6), -(-len(files) // cols) * (H + E + 20)), (40, 40, 40))
    for i, p in enumerate(files):
        sheet.paste(tile(p), (i % cols * (W + 6), i // cols * (H + E + 20)))
    sheet.save(sys.argv[1])


if __name__ == "__main__":
    main()
