"""Music: sparse, slow, dark. Bowed metal, felt piano and a low pulse; all material around D with a flat second."""
import numpy as np
from dsp import *
from registry import cue


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def piano(rng, midi, dur, g=1.0):
    """Felt piano: stiff-string partials, two slightly detuned strings, double decay, soft hammer."""
    f0 = hz(midi)
    B = 2.2e-4 * 2 ** ((midi - 48) / 14)
    k = np.arange(1, 15)
    f = f0 * k * np.sqrt(1 + B * k * k)
    n = secs(dur)
    t60 = 9.0 * 2 ** (-(midi - 40) / 17) / (1 + .22 * (k - 1))
    a = np.abs(np.sin(np.pi * k * .12)) * np.exp(-k * (.34 + max(midi - 60, 0) * .012))
    x = np.zeros(n)
    for d in (-.35, .55):
        x += modes(f * 2 ** (d / 1200), t60 * rng.uniform(.8, 1.2), a * .5, dur, rng) + modes(f * 2 ** (d / 1200), t60 * .28, a * .7, dur, rng)
    x = strike(x, 4.5, rng, .1)
    kn = strike(body([92, 171, 260], .15, rng, .07), 5, rng)
    x /= np.abs(x).max()
    x[:kn.size] += .07 * kn / np.abs(kn).max()
    return g * x * np.minimum(1, (n - np.arange(n)) / secs(.4))


def bowed(rng, n, f0, partials=9, bright=.8, rough=.004):
    """Loopable bowed string/cymbal pad: narrow noise bands on harmonics with slow independent swells."""
    x = np.zeros((n, 2))
    for k in range(1, partials + 1):
        w = tone_noise(n, rng, np.full(n, f0 * k * (1 + .0006 * k * k)), .35 + f0 * k * rough) * lfo(n, rng, .11, .15, 1) / k ** (1.7 - bright)
        p = rng.uniform(.2, 1.37)
        x += np.stack([w * np.cos(p), w * np.sin(p)], 1)
    return x


def place(buf, t, x, pan, g=1.0, loop=True):
    put(buf, t, np.stack([x * np.cos(pan), x * np.sin(pan)], 1), g, loop)


@cue("Mus_Menu", "Music", status="placeholder", lufs=-24, loop=True)
def mus_menu(rng):
    n = secs(64)
    x = .10 * bowed(rng, n, hz(26), 8, .7) + .05 * bowed(rng, n, hz(50), 6, .5) * lfo(n, rng, .06, .1, 1)[:, None]
    x += .018 * bowed(rng, n, hz(75), 4, .4, .002) * lfo(n, rng, .05, 0, 1, 2)[:, None]
    p = np.zeros((n, 2))
    # one falling figure that never resolves; the last bar is left empty
    for t, m, g in ((2, 62, .8), (5.5, 65, .55), (9, 63, .7), (14, 57, .75), (14.03, 38, .5), (21, 62, .7), (24.5, 69, .45), (28, 68, .6),
                    (33, 63, .7), (33.04, 39, .5), (41, 62, .6), (44.5, 65, .5), (47, 63, .55), (51, 50, .7), (51.05, 57, .35)):
        place(p, t + rng.uniform(-.04, .04), piano(rng, m, 9, g), rng.uniform(.55, 1.0), .75)
    x += reverb(p, "void", .42, loop=True, dry=.55)
    return reverb(x, "hall", .2, loop=True)


@cue("Mus_Dread", "Music", status="placeholder", lufs=-26, loop=True)
def mus_dread(rng):
    n = secs(60)
    x = .20 * bowed(rng, n, hz(24.5), 7, .6) + .14 * bowed(rng, n, hz(25.6), 7, .6)  # about a semitone apart: slow beating
    clus = sum(bowed(rng, n, hz(m), 3, .3, .002) * lfo(n, rng, .07, 0, 1, 2.2)[:, None] for m in (74.0, 74.9, 76.1, 81.4))
    x += .022 * clus
    sc = np.zeros(n)
    for t in (9, 26.5, 45):  # bowed metal, far away
        m = secs(5.5)
        ex = stick_slip(m, rng, curve(m, [(0, 55), (2.6, 88), (5.5, 60)]), .10, np.hanning(m) ** 1.5)
        y = resonate(ex, plate(147, 16, 1.9, rng), np.full(16, 1.6), np.linspace(1, .2, 16) * rng.uniform(.3, 1, 16))
        put(sc, t, y / np.abs(y).max(), loop=True)
    x += reverb(.09 * sc, "void", 1.0, stereo=True, loop=True, dry=.1)
    for t in (4, 19.5, 34, 52.5):  # felt drum, irregular
        d = strike(modes([33, 51, 74, 101], [1.6, .9, .5, .3], [1, .6, .3, .15], 2), 16, rng, .1)
        place(x, t, d / np.abs(d).max(), .785, .5)
    return x


@cue("Mus_Chase", "Music", status="placeholder", lufs=-17, loop=True, peak=-1)
def mus_chase(rng):
    bpm = 132
    b = 60 / bpm
    bars = 16
    n = secs(bars * 4 * b)
    x = np.zeros((n, 2))
    low = strike(modes([41, 62, 90, 133], [.45, .3, .18, .1], [1, .7, .4, .2], .6), 7, rng, .2)
    low = drive(low / np.abs(low).max(), 2)
    rim = strike(body([310, 720, 1340, 2300], .12, rng, .05), 1.0, rng)
    met = strike(body(plate(170, 26, 1.8, rng), 1.0, rng, .6, .45, .2), .7, rng)
    for bar in range(bars):
        grow = .7 + .3 * (bar % 8) / 7
        for s, g in ((0, 1), (.75, .55), (1.5, .8), (2, .95), (2.75, .5), (3.25, .6), (3.5, .7)):
            place(x, (bar * 4 + s) * b, low, .785, 1.25 * g * grow)
        for s in np.arange(0, 4, .5):
            if rng.random() < .75:
                place(x, (bar * 4 + s + .25) * b, rim, rng.uniform(.4, 1.2), .16 * rng.uniform(.4, 1) * grow)
        if bar % 4 == 3:
            place(x, (bar * 4 + 3) * b, met / np.abs(met).max(), rng.uniform(.4, 1.1), .4)
    # tremolo string cluster climbing by quarter tones over eight bars, twice
    t = tl(n)
    half = n / SR / 2
    ramp = (t % half) / half
    trem = .55 + .45 * np.abs(np.sin(np.pi * t / (b / 4)))
    for m, a in ((50, .20), (51, .18), (57, .12), (62.5, .10), (63.5, .10)):
        saw = np.zeros(n)
        ph = phase(hz(m + 1.0 * ramp) * (1 + .003 * lfo(n, rng, 5, -1, 1)), n, True)
        for k in range(1, 13):
            saw += np.sin(k * ph + k) / k
        y = bp(saw, 180, 3400, 1, loop=True) * trem * (.35 + .65 * ramp) * np.clip((1 - ramp) * 60, 0, 1) * np.clip(ramp * 150, 0, 1)
        p = rng.uniform(.3, 1.27)
        x += a * .5 * np.stack([y * np.cos(p), y * np.sin(p)], 1)
    x += .07 * bowed(rng, n, hz(26), 6, .9)
    return drive(reverb(x, "hall", .22, loop=True), 1.3)


@cue("Mus_End", "Music", status="placeholder", lufs=-23)
def mus_end(rng):
    n = secs(62)
    env = curve(n, [(0, 0), (6, 1), (44, .8), (60, 0), (62, 0)])[:, None]
    x = env * (.08 * bowed(rng, n, hz(38), 8, .7) + .06 * bowed(rng, n, hz(45), 6, .6) + .035 * bowed(rng, n, hz(53), 5, .5))
    p = np.zeros((n, 2))
    for t, m, g in ((3, 62, .8), (6, 65, .6), (9, 69, .6), (13, 67, .7), (16, 65, .55), (19, 62, .7), (19.03, 46, .5), (25, 58, .6), (28, 62, .6),
                    (31, 65, .6), (35, 63, .75), (35.04, 39, .5), (41, 62, .7), (44, 57, .55), (48, 50, .7), (48.05, 38, .5)):
        place(p, t + rng.uniform(-.03, .03), piano(rng, m, 9.5, g), rng.uniform(.6, .95), .8, loop=False)
    return x + reverb(p, "void", .38, dry=.6)[:n]
