"""Cue registry: every generator registers name, bus and delivery properties here."""
import zlib
import numpy as np

CUES = {}

# Loudness targets in LUFS: integrated for loops and music, maximum momentary (400 ms) for one-shots.
# Relative levels between cues of one bus are part of the design; final balance is DT_AudioCues.Volume.


def cue(name, bus, lufs, loop=False, peak=-1.5, status="final", count=1, note="", text=""):
    def deco(fn):
        assert name not in CUES, name
        CUES[name] = dict(name=name, bus=bus, lufs=lufs, loop=loop, peak=peak, status=status, count=count,
                          note=note, text=text, fn=fn)
        return fn
    return deco


def rng_for(name, variation=1):
    return np.random.default_rng(zlib.crc32(f"BlindSpot/{name}/{variation}".encode()))
