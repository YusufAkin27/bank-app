"""Footsteps. Every step has a heel phase, a roll with grit or fluid between sole and floor, and a toe phase."""
import numpy as np
from dsp import *
from registry import cue


def grit(rng, dur, rate, spec, env, sigma=1.0, t=(.002, .009)):
    n = secs(dur)
    e = curve(n, env)
    x = drops(n, rng, rate, [burst(.014, rng, .08, rng.uniform(*t), spec) for _ in range(10)], sigma, loop=False, dens=e + 1e-4)
    return x / (np.abs(x).max() + 1e-9)


def step(rng, dur, heel, toe, gap, heel_g=1.0, toe_g=.45, extras=(), room=None, wet=.12):
    x = np.zeros(secs(dur))
    t = .012
    gap *= rng.uniform(.85, 1.2)
    h, o = heel(), toe()
    put(x, t, h / np.abs(h).max(), heel_g * rng.uniform(.85, 1.1))
    put(x, t + gap, o / np.abs(o).max(), toe_g * rng.uniform(.7, 1.2))
    for at, y, g in extras:
        put(x, t + at, y, g * rng.uniform(.75, 1.2))
    return reverb(x, room, wet, tail=.35) if room else x


def var(rng, a=.07):
    return rng.uniform(1 - a, 1 + a)


HARD = [(300, -14), (1500, -3), (4000, 0), (9000, -6), (16000, -18)]
ROLL = [(0, .2), (.03, 1), (.11, .6), (.2, .15), (.28, 0)]


@cue("Step_Concrete", "Effects", -24, count=5, peak=-3)
def s_concrete(rng, v):
    k = var(rng)
    heel = lambda: strike(body(k * np.array([72, 128, 215, 390, 760, 1500]), .12, rng, .055, .35, .55), 3.2, rng)
    toe = lambda: strike(body(k * np.array([105, 190, 420, 900]), .09, rng, .04, .3, .4), 4.5, rng)
    return step(rng, .42, heel, toe, .115, extras=((0, burst(.03, rng, .3, .014, HARD), .32), (.01, grit(rng, .3, 420, HARD, ROLL), .42)), room="small", wet=.10)


@cue("Step_Tile", "Effects", -24, count=5, peak=-3)
def s_tile(rng, v):
    k = var(rng)
    heel = lambda: strike(body(k * np.array([118, 260, 690, 1340, 2350, 3700]), .10, rng, .045, .3, .3), 1.3, rng)
    toe = lambda: strike(body(k * np.array([160, 420, 980, 2100]), .08, rng, .03, .3, .3), 2.4, rng)
    ex = [(0, burst(.02, rng, .15, .007, [(600, -12), (2600, 0), (8000, -6)]), .28), (.01, grit(rng, .28, 260, HARD, ROLL), .26)]
    if v in (2, 5):  # wet sole letting go of the terrazzo
        m = secs(.05)
        q = resonate(stick_slip(m, rng, curve(m, [(0, 700), (.05, 1100)]), .06, np.hanning(m)), [1500, 2500], [90, 140], [1, .4])
        ex.append((.17, q / np.abs(q).max(), .16))
    return step(rng, .42, heel, toe, .105, extras=ex, room="corridor", wet=.10)


@cue("Step_Wood", "Effects", -23, count=5, peak=-3)
def s_wood(rng, v):
    k = var(rng, .12)
    heel = lambda: strike(body(k * np.array([84, 143, 221, 335, 520, 880, 1450]), .26, rng, .13, .5, .45), 3, rng)
    toe = lambda: strike(body(k * np.array([98, 170, 290, 460, 810]), .2, rng, .1, .5, .4), 4, rng)
    ex = [(.01, grit(rng, .25, 160, [(300, -8), (1600, 0), (5000, -12)], ROLL), .06)]
    if v in (1, 4):
        m = secs(.26)
        c = resonate(stick_slip(m, rng, curve(m, [(0, 45), (.15, 95), (.26, 60)]), .3, np.hanning(m)), [330, 610, 1080], [28, 45, 80], [1, .7, .4])
        ex.append((.09, c / np.abs(c).max(), .22))
    return step(rng, .5, heel, toe, .12, extras=ex, room="small", wet=.10)


@cue("Step_Metal", "Effects", -22, count=5, peak=-3)
def s_metal(rng, v):
    k = var(rng, .05)
    ir = body(plate(66 * k, 30, 2.4, rng, .03), .8, rng, .55, .4, .22)
    heel = lambda: strike(ir, 1.8, rng)
    toe = lambda: strike(ir, 3.2, rng)
    rat = strike(body(k * np.array([640, 1390, 2280, 3500]), .1, rng, .06), .5, rng)
    return step(rng, .9, heel, toe, .12, toe_g=.5, extras=((.02, rat, .16), (.05, rat, .08), (.01, grit(rng, .25, 160, HARD, ROLL), .07)), room="small", wet=.08)


def bubbles(rng, dur, count, f, env_t):
    x = np.zeros(secs(dur))
    for _ in range(count):
        put(x, min(rng.exponential(env_t), dur * .85), bubble(f * np.exp(rng.normal(0, .5)), rng.uniform(.012, .05), rng.uniform(3, 14)), rng.uniform(.1, 1) ** 1.5)
    return x / (np.abs(x).max() + 1e-9)


@cue("Step_Water", "Effects", -22, count=5, peak=-3)
def s_water(rng, v):
    slap = lambda: burst(.16, rng, 1.5, .11, [(120, -10), (450, -2), (1500, 0), (5000, -7), (13000, -20)])
    pull = lambda: burst(.18, rng, 40, .2, [(300, -12), (1400, 0), (5000, -5), (13000, -18)])
    low = strike(body(var(rng) * np.array([88, 150, 260]), .12, rng, .07), 6, rng)
    return step(rng, .65, slap, pull, .17, toe_g=.4, extras=((0, low / np.abs(low).max(), .5), (.03, bubbles(rng, .4, 34, 760, .09), .55),
                (.16, bubbles(rng, .4, 26, 1500, .12), .3)), room="corridor", wet=.08)


@cue("Step_Mud", "Effects", -24, count=5, peak=-3)
def s_mud(rng, v):
    n = secs(.24)
    press = lambda: lp(burst(.2, rng, 9, .15, [(50, -2), (140, 0), (500, -7), (1600, -16), (6000, -36)]), 1800)
    def suck():  # cavity opening under the sole: resonance rises while air breaks in
        f = curve(n, [(0, 260), (.24, 980 * var(rng, .2))])
        ex = grit(rng, .24, 600, [(100, 0), (900, -3), (5000, -18)], [(0, .2), (.14, 1), (.24, 0)], .9, (.004, .014))
        return formants(ex, [(f, 90, 1.0), (f * 2.3, 200, .4)])
    return step(rng, .6, press, suck, .19, toe_g=.65, extras=((.04, bubbles(rng, .3, 14, 420, .08), .25),))


@cue("Step_Glass", "Effects", -22, count=5, peak=-2)
def s_glass(rng, v):
    x = s_tile(rng, 1)
    y = np.zeros(secs(.7))
    put(y, 0, x[:secs(.45)] / np.abs(x).max(), .45)
    e = curve(secs(.4), [(0, .4), (.04, 1), (.13, .8), (.22, .3), (.4, 0)])
    for _ in range(46):  # splinters cracking under load, then sliding
        t = rng.uniform(0, .4)
        if rng.random() < e[min(secs(t), e.size - 1)]:
            f = rng.uniform(1700, 6400)
            put(y, .012 + t, strike(body(f * np.array([1, 1.57, 2.2, 2.9]), .12, rng, rng.uniform(.02, .10), .4, .2), .15, rng), rng.uniform(.1, .5) ** 1.3)
    put(y, .01, grit(rng, .35, 700, [(900, -10), (4000, -1), (9000, 0), (17000, -6)], ROLL), .22)
    return y


@cue("Step_Fabric", "Effects", -30, count=5, peak=-6)
def s_fabric(rng, v):
    k = var(rng, .1)
    heel = lambda: strike(body(k * np.array([62, 98, 160, 260]), .12, rng, .06, .4, .7), 9, rng)
    toe = lambda: strike(body(k * np.array([80, 140, 230]), .1, rng, .05, .4, .7), 11, rng)
    brush = grit(rng, .3, 900, [(200, -10), (900, 0), (2800, -8), (8000, -26)], ROLL, .7)
    return step(rng, .42, heel, toe, .12, extras=((0, brush, .16),))


@cue("Step_Dirt", "Effects", -25, count=5, peak=-3)
def s_dirt(rng, v):
    k = var(rng, .1)
    heel = lambda: strike(body(k * np.array([58, 92, 150, 240]), .1, rng, .05, .4, .6), 7, rng)
    toe = lambda: strike(body(k * np.array([75, 130, 220]), .09, rng, .04, .4, .6), 8, rng)
    ex = [(0, grit(rng, .34, 900, [(250, -8), (1100, 0), (3500, -4), (10000, -16)], [(0, .5), (.03, 1), (.1, .4), (.16, .8), (.3, .1), (.34, 0)]), .5)]
    if v in (3, 5):  # needles and a twig
        ex.append((rng.uniform(.03, .1), strike(body(rng.uniform(900, 1700) * np.array([1, 1.9, 3.1]), .06, rng, .02), .2, rng), .5))
    return step(rng, .5, heel, toe, .13, extras=ex)
