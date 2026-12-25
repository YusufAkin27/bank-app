"""Ambience bus: beds (stereo loops), local sources (mono loops) and distant one-shots."""
import numpy as np
from dsp import *
from scipy import signal
from registry import cue

GUST = 0.13  # Hz, typical gust bandwidth


def rain_bed(n, rng, density, surface, ch=2):
    """Rain = diffuse far field (noise) + near drops hitting `surface` + bubbles in puddles."""
    far = np.stack([shaped(n, rng, [(30, -34), (200, -20), (900, -9), (3000, -2), (7000, 0), (12000, -5), (20000, -16)]) for _ in range(ch)], 1)
    breathe = lfo(n, rng, 0.25, 0.75, 1.0)[:, None]
    hits = []
    for _ in range(14):  # drops of different size: a short click with a surface-dependent centre frequency
        d = rng.uniform(0.6, 1.0)
        if surface == "leaves":
            hits.append(burst(0.02, rng, 0.2, rng.uniform(0.006, 0.016), [(300, -30), (1500, -6), (4000 * d, 0), (12000, -14)]))
        else:
            hits.append(burst(0.03, rng, 0.15, rng.uniform(0.004, 0.012), [(200, -20), (900, -4), (2600 * d, 0), (9000, -8), (16000, -20)]))
    near = drops(n, rng, density, hits, 0.9, ch)
    near /= near.std() + 1e-9
    pud = drops(n, rng, density * 0.05, [bubble(rng.uniform(900, 5200), rng.uniform(0.008, 0.035), rng.uniform(4, 25)) for _ in range(20)], 0.8, ch)
    pud /= pud.std() + 1e-9
    return far * breathe, near, pud


@cue("Amb_Rain", "Ambience", -21, loop=True)
def amb_rain(rng):
    n = secs(26)
    far, near, pud = rain_bed(n, rng, 900, "leaves")
    low = np.stack([shaped(n, rng, [(25, -8), (70, 0), (200, -8), (600, -30)]) for _ in range(2)], 1) * lfo(n, rng, GUST, 0.3, 1)[:, None]
    return far * 0.8 + near * 0.55 + pud * 0.16 + low * 0.16


@cue("Amb_RainInterior", "Ambience", -27, loop=True)
def amb_rain_interior(rng):
    n = secs(24)
    far, near, _ = rain_bed(n, rng, 260, "stone")
    outside = lp(far * 0.9 + near * 0.35, 620, 2, loop=True)            # through walls and old glass
    leak = bp(far, 1800, 5200, 1, loop=True) * 0.05                       # through the broken panes
    panes = np.stack([resonate(near[:, c], [178, 263, 402, 655], [14, 18, 30, 45], [1, .8, .6, .35], loop=True) for c in range(2)], 1)
    sill = drops(n, rng, 3.2, [strike(body(plate(f, 9, 1.8, rng), 0.12, rng, 0.05, 0.4), 0.5, rng) for f in (420, 610, 880, 1240)], 0.6, 2)
    sill = reverb(sill / (sill.std() + 1e-9), "corridor", 0.5, loop=True)
    x = outside + leak + 0.10 * panes / panes.std() + 0.05 * sill
    return reverb(x, "corridor", 0.25, loop=True)


@cue("Amb_Wind", "Ambience", -23, loop=True)
def amb_wind(rng):
    n = secs(28)
    gust = lfo(n, rng, GUST, 0.08, 1.0, 1.4)
    out = np.zeros((n, 2))
    for c in range(2):
        g = 0.65 * gust + 0.35 * lfo(n, rng, 0.22, 0.05, 1.0, 1.4)
        for lo, hi, a, p in ((35, 110, 1.0, 0.6), (110, 260, 0.9, 1.0), (260, 600, 0.6, 1.5), (600, 1400, 0.33, 2.2), (1400, 4200, 0.14, 3.0)):
            band = bp(shaped(n, rng, [(20, 0), (20000, -6)]), lo, hi, 2, loop=True)
            out[:, c] += a * band / band.std() * g ** p  # stronger wind shifts energy upwards
    for f0, a in ((310, 0.10), (455, 0.07), (690, 0.04)):  # aeolian tones of wires and window gaps
        w = tone_noise(n, rng, f0 * (0.72 + 0.5 * gust), 5) * gust ** 3 * a
        p = rng.uniform(0.3, 1.2)
        out += np.stack([w * np.cos(p), w * np.sin(p)], 1)
    return out


@cue("Amb_Forest", "Ambience", -25, loop=True)
def amb_forest(rng):
    n = secs(30)
    gust = lfo(n, rng, GUST, 0.1, 1.0, 1.3)
    out = np.zeros((n, 2))
    for c in range(2):
        g = 0.6 * gust + 0.4 * lfo(n, rng, 0.3, 0.1, 1)
        needles = shaped(n, rng, [(200, -30), (700, -12), (1800, -3), (3800, 0), (7000, -7), (14000, -24)])
        out[:, c] = needles * g ** 1.8 * (0.8 + 0.2 * lfo(n, rng, 6, 0, 1)) * 0.7
        out[:, c] += shaped(n, rng, [(25, -6), (60, 0), (160, -8), (500, -30)]) * g * 0.45
    dr = drops(n, rng, 16, [burst(0.02, rng, 0.2, rng.uniform(.008, .02), [(300, -14), (1100, 0), (4000, -8), (12000, -22)]) for _ in range(12)], 0.8, 2)
    out += 0.10 * dr / dr.std()
    trunks = np.zeros(n)
    for t in (4.1, 13.7, 22.9):  # tree trunks creaking far away
        m = secs(rng.uniform(1.2, 2.0))
        ex = stick_slip(m, rng, curve(m, [(0, 16), (m / SR * .6, 34), (m / SR, 12)]), 0.3, np.hanning(m))
        put(trunks, t, resonate(ex, [210, 390, 640, 1050], [30, 45, 70, 100], [1, .8, .5, .3]), 1, loop=True)
    trunks = lp(trunks / np.abs(trunks).max(), 1500, 2, loop=True) * 0.5
    return out + reverb(trunks, "outdoor", 1.4, stereo=True, loop=True, dry=0.25) * 0.5


@cue("Amb_HospitalTone", "Ambience", -32, loop=True)
def amb_hospital(rng):
    n = secs(30)
    out = np.zeros((n, 2))
    for c in range(2):
        out[:, c] = shaped(n, rng, [(20, -9), (45, 0), (90, -5), (180, -13), (500, -24), (2000, -36), (9000, -46)]) * lfo(n, rng, 0.15, 0.7, 1)
    for f, a in ((50, .10), (100, .13), (150, .035), (200, .05), (300, .02)):  # mains hum in the pipes, whole cycles in 30 s
        ph = 2 * np.pi * f * tl(n)
        w = lfo(n, rng, 0.1, 0.5, 1)
        out += a * w[:, None] * np.stack([np.sin(ph), np.sin(ph + 0.9)], 1)
    for f in (57.5, 86.0, 111.3):  # standing waves of the long corridor excited by draughts
        w = tone_noise(n, rng, np.full(n, f), 0.6) * lfo(n, rng, 0.12, 0, 1, 2) * 0.22
        out += np.stack([w, np.roll(w, 700)], 1)
    air = np.stack([shaped(n, rng, [(200, -30), (700, -6), (1400, 0), (3000, -10), (9000, -30)]) for _ in range(2)], 1)
    return out + air * lfo(n, rng, 0.12, 0.01, 0.045)[:, None]


@cue("Amb_Electric", "Ambience", -28, loop=True)
def amb_electric(rng):
    n = secs(12)
    t = tl(n)
    hum = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in
              ((50, .25, 0), (100, 1, .4), (200, .42, 1.1), (300, .3, 2.0), (400, .16, .2), (600, .1, 1.7), (800, .05, .9), (1100, .03, 2.2)))
    hum *= 0.88 + 0.12 * lfo(n, rng, 1.2, 0, 1)
    corona = shaped(n, rng, [(1000, -30), (3000, -6), (7000, 0), (14000, -6)]) * np.abs(np.sin(2 * np.pi * 50 * t)) ** 6
    act = (lfo(n, rng, 2.5, 0, 1) > 0.80).astype(float)
    sn = drops(n, rng, 90, [burst(0.006, rng, .05, .003, [(800, -10), (4000, 0), (15000, -4)]) for _ in range(6)], 0.7, dens=act + 1e-4)
    return hum + corona * lfo(n, rng, 1.5, 0.05, 0.3) + 0.25 * sn


@cue("Amb_Drip", "Ambience", -30, loop=True, peak=-6)
def amb_drip(rng):
    n = secs(18)
    x = np.zeros(n)
    t = 0.4
    while t < 17.2:  # leak with slightly irregular period, now and then a double drop
        f = rng.choice([1150, 1420, 1900]) * rng.uniform(0.95, 1.05)
        hit = burst(0.02, rng, 0.2, 0.006, [(500, -12), (3000, 0), (12000, -12)]) * 0.35
        d = np.zeros(secs(0.3))
        put(d, 0, hit)
        put(d, rng.uniform(.006, .014), bubble(f, rng.uniform(.03, .07), rng.uniform(5, 12)))
        if rng.random() < 0.45:
            put(d, rng.uniform(.05, .11), bubble(f * rng.uniform(1.3, 2.1), .025, 14), 0.4)
        put(x, t, d, rng.uniform(0.5, 1), loop=True)
        t += 1.45 * rng.uniform(0.82, 1.25) if rng.random() > 0.12 else 0.21
    return reverb(x, "corridor", 0.55, loop=True)


@cue("Amb_CarInterior", "Ambience", -20, loop=True)
def amb_car(rng):
    n = secs(20)
    rpm = 2050 * (1 + 0.02 * lfo(n, rng, 0.3, -1, 1))
    ph = phase(rpm / 60, n, wrap=True)  # crank angle; a four-cylinder engine fires twice per turn
    eng = sum(a * np.sin(k * ph + p) for k, a, p in ((1, .22, 0), (2, 1, .3), (3, .16, 1), (4, .5, 2), (6, .3, .5), (8, .13, 1.2), (10, .06, .1)))
    eng = eng * (1 + 0.06 * shaped(n, rng, [(20, 0), (60, -20)]))
    out = np.zeros((n, 2))
    for c in range(2):
        road = shaped(n, rng, [(25, -4), (60, 0), (150, -4), (400, -14), (1200, -26), (6000, -42)])
        wet = shaped(n, rng, [(400, -26), (1500, -8), (3500, 0), (8000, -10), (15000, -26)])
        out[:, c] = 0.7 * road * lfo(n, rng, 1.0, 0.7, 1) + 0.05 * wet
    bumps = drops(n, rng, 0.6, [lp(burst(.25, rng, 4, .12, [(25, 0), (90, -3), (400, -22), (3000, -45)]), 300)], 0.5)
    roof = drops(n, rng, 420, [strike(body(plate(f, 10, 1.5, rng), .05, rng, .022, .3, .3), .35, rng) for f in (310, 420, 560, 700, 950)], .9, 2)
    roof = lp(roof / roof.std(), 5000, 1, loop=True)
    return out + 0.42 * eng[:, None] + 0.4 * bumps[:, None] + 0.16 * roof


@cue("Amb_Vent", "Ambience", -30, loop=True)
def amb_vent(rng):
    n = secs(16)
    air = shaped(n, rng, [(30, -16), (90, -4), (220, 0), (700, -9), (2500, -22), (9000, -40)])
    duct = resonate(air, [118, 236, 355, 590], [9, 14, 20, 40], [1.6, 1.1, .8, .4], loop=True)
    blade = 1 + 0.18 * np.sin(phase(np.full(n, 22.5), n, True)) + 0.05 * np.sin(phase(np.full(n, 7.5), n, True))
    tick = np.zeros(n)
    for k in range(0, 120):  # bent fan blade touching its cage, once per revolution, not every time
        if rng.random() < 0.55:
            put(tick, k / 7.5, strike(body(plate(780, 8, 1.7, rng, 0), .07, rng, .04), .5, rng), rng.uniform(.2, 1), loop=True)
    return (air * 0.7 + duct) * blade * lfo(n, rng, .2, .85, 1) + 0.16 * tick / np.abs(tick).max()


def pipe_groan(rng, dur, f0):
    m = secs(dur)
    ex = stick_slip(m, rng, curve(m, [(0, 9), (dur * .3, 26), (dur * .62, 17), (dur * .8, 38), (dur, 11)]) * rng.uniform(.8, 1.3), .35,
                    np.hanning(m) ** .7 * lfo(m, rng, 3, .2, 1))
    ex = signal.fftconvolve(ex, pulse(2.4))[:m]
    fr = f0 * np.array([1, 2.02, 2.74, 3.9, 5.3, 6.8, 9.1, 12.2]) * (1 + .01 * rng.standard_normal(8))
    return resonate(ex, fr, 1.1 + fr * .006, [1, .9, .7, .8, .5, .4, .25, .12])


@cue("Amb_PipeGroan", "Ambience", -26, loop=True, peak=-4, note="sparse loop (20 s) for BSAmbientEmitter")
def amb_pipe(rng):
    n = secs(20)
    x = np.zeros(n)
    for t, d, f in ((1.2, 2.6, 74), (8.4, 1.7, 98), (13.9, 3.1, 66)):
        g = pipe_groan(rng, d, f)
        put(x, t, g / np.abs(g).max(), rng.uniform(.6, 1), loop=True)
    for t in (4.6, 5.02, 11.7, 17.9, 18.25, 18.5):  # thermal ticks travelling through the pipe
        put(x, t, strike(body(410 * BAR, .8, rng, .5, .7), .8, rng), rng.uniform(.04, .12), loop=True)
    return reverb(x, "corridor", .9, loop=True, dry=.55)


@cue("Amb_MetalSway", "Ambience", -28, loop=True, peak=-4, note="sparse loop (18 s) for BSAmbientEmitter")
def amb_metal(rng):
    n = secs(18)
    x = np.zeros(n)
    for k, t in enumerate((0.8, 3.7, 6.9, 9.6, 12.9, 15.5)):  # rusty gate leaf swinging on its hinge
        d = rng.uniform(.9, 1.7)
        m = secs(d)
        up = k % 2 == 0
        ex = stick_slip(m, rng, curve(m, [(0, 45 if up else 90), (d, 120 if up else 38)]), .3, np.hanning(m) * lfo(m, rng, 6, .15, 1))
        fr = np.array([233, 418, 702, 1130, 1690, 2480, 3300]) * (1.0 if up else 1.07)
        put(x, t, resonate(ex, fr, 3 + fr * .008, [.7, 1, .9, .7, .45, .3, .15]), rng.uniform(.4, 1), loop=True)
    x /= np.abs(x).max()
    for t in (5.6, 12.1, 17.3):
        put(x, t, strike(body(96 * np.array([1, 2.3, 3.9, 5.8, 7.7, 11.4, 16.2]), 1.6, rng, 1.2, .55), 3, rng), .06, loop=True)
    return reverb(x, "outdoor", .5, loop=True)


@cue("Amb_WoodCreak", "Ambience", -21, peak=-4)
def amb_wood(rng):
    m = secs(1.9)
    ex = stick_slip(m, rng, curve(m, [(0, 14), (.5, 48), (.9, 30), (1.4, 62), (1.9, 20)]), .35, np.hanning(m) ** .8 * lfo(m, rng, 5, .1, 1))
    ex = signal.fftconvolve(ex, pulse(.9))[:m]
    x = resonate(ex, [175, 312, 508, 790, 1210, 1890], [22, 30, 42, 60, 90, 150], [.8, 1, .8, .6, .4, .2])
    return reverb(x, "ward", .45)


@cue("Amb_BuildingSettle", "Ambience", -20, peak=-3)
def amb_settle(rng):
    x = np.zeros(secs(3.2))
    put(x, 0.02, strike(body([41, 63, 88, 121, 170, 240], 1.4, rng, .9, .5, .5), 9, rng), 1)
    put(x, 0.31, strike(body([52, 77, 108, 160, 236], 1.1, rng, .6, .5, .5), 7, rng), .5)
    m = secs(1.1)
    ex = stick_slip(m, rng, curve(m, [(0, 11), (1.1, 25)]), .4, np.hanning(m))
    cr = resonate(ex, [95, 160, 280, 460, 740], [12, 18, 30, 50, 80], [1, .9, .7, .4, .2])
    put(x, .5, cr / np.abs(cr).max(), .55)
    g = drops(secs(1.6), rng, 60, [burst(.012, rng, .1, .006, [(400, -12), (2500, 0), (9000, -14)]) for _ in range(8)], .8, loop=False,
              dens=curve(secs(1.6), [(0, 1), (1.6, 0)]))
    put(x, .35, g / (np.abs(g).max() + 1e-9), .06)
    return reverb(x, "hall", .5, tail=2.6)


@cue("Amb_GlassRattle", "Ambience", -29, loop=True, peak=-6, note="sparse loop (16 s) for BSAmbientEmitter")
def amb_glass(rng):
    n = secs(16)
    gust = np.clip(lfo(n, rng, .35, -.6, 1), 0, 1)
    pane = [strike(body(plate(f, 14, 1.3, rng), .16, rng, .09, .5, .25), .7, rng) for f in (330, 372, 418)]
    ph = np.floor(np.cumsum(17 + 9 * gust) / SR)
    idx = np.nonzero(np.diff(ph) > 0)[0]  # loose pane buzzing against its putty at the gust-driven bending mode
    x = np.zeros(n)
    for i in idx:
        if gust[i] > .12:
            put(x, i / SR + rng.uniform(0, .012), pane[rng.integers(3)], gust[i] ** 1.5 * rng.uniform(.3, 1), loop=True)
    air = bp(shaped(n, rng, [(20, 0), (20000, -8)]), 180, 900, 1, loop=True) * gust ** 2
    return reverb(x / np.abs(x).max() + .02 * air / air.std(), "corridor", .22, loop=True)


@cue("Amb_DistantDoor", "Ambience", -22, peak=-3)
def amb_door(rng):
    x = np.zeros(secs(1.0))
    put(x, 0, strike(body(plate(58, 22, 2.1, rng), .9, rng, .55, .5, .45), 5, rng), 1)
    put(x, .07, strike(body(plate(190, 16, 1.8, rng), .5, rng, .3), 1.5, rng), .25)
    put(x, .34, strike(body(plate(61, 18, 2.1, rng), .6, rng, .4, .5, .5), 6, rng), .25)
    return lp(reverb(x, "corridor", 1.2, dry=.12), 900, 1)
