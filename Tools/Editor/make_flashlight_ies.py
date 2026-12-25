#!/usr/bin/env python3
"""Writes Tools/Editor/data/flashlight.ies: hot core, faint reflector ring at about 13 degrees, soft spill (original data)."""
import math
from pathlib import Path


def candela(a):
    core = 5200 * math.exp(-(a / 4.6) ** 2)
    ring = 420 * math.exp(-((a - 13.2) / 1.5) ** 2) - 160 * math.exp(-((a - 10.4) / 1.2) ** 2)
    spill = 760 / (1 + math.exp((a - 24) / 2.6)) * (1 - .35 * a / 24) + 55 / (1 + math.exp((a - 38) / 3.5))
    return max(core + ring + spill, 0) if a < 60 else 0


ANG = [i * .5 for i in range(61)] + [31 + i for i in range(30)] + [65, 70, 80, 90]
VAL = [candela(a) for a in ANG]


def wrap(v, fmt):
    return "\n".join(" ".join(fmt % x for x in v[i:i + 12]) for i in range(0, len(v), 12))


lm = sum(2 * math.pi * (VAL[i] + VAL[i + 1]) / 2 * (math.cos(math.radians(ANG[i])) - math.cos(math.radians(ANG[i + 1]))) for i in range(len(ANG) - 1))
text = f"""IESNA:LM-63-2002
[TEST] BLIND SPOT original synthetic profile
[MANUFAC] none
[LUMINAIRE] Handheld flashlight, worn reflector
TILT=NONE
1 {lm:.0f} 1.0 {len(ANG)} 1 1 2 0.045 0.045 0.0
1.0 1.0 5.0
{wrap(ANG, '%.1f')}
0.0
{wrap(VAL, '%.1f')}
"""
out = Path(__file__).resolve().parent / "data" / "flashlight.ies"
out.write_bytes(text.replace("\n", "\r\n").encode("ascii"))
print(out, f"{lm:.0f} lm, peak {max(VAL):.0f} cd, 13 deg {candela(13):.0f}, 10.5 deg {candela(10.5):.0f}, 20 deg {candela(20):.0f}, 40 deg {candela(40):.0f}")
