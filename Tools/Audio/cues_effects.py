"""Effects bus: weather, vehicle, doors, electrical, objects."""
import numpy as np
from scipy import signal
from dsp import *
from registry import cue

FX = "Effects"


# ------------------------------------------------------------------ thunder
def thunder(rng, distance, seconds, ch=2):
    """Lightning channel as a tortuous 3D random walk; every segment radiates an N-wave that arrives after r/c with 1/r
    spreading, dipole directivity and distance-dependent air absorption (Ribner & Roy 1982)."""
    n = secs(seconds)
    pts, p = [], np.array([distance, 0.0, 0.0])
    dirn = np.array([0.0, 0.0, 1.0])
    heading = np.array([.30, .16])
    for _ in range(2600):
        step = 4.0 + rng.exponential(3.0)
        dirn = dirn * .72 + rng.normal(0, .42, 3) + [0, 0, .11 if p[2] < 3600 else -.02]
        if p[2] > 3600:
            dirn[:2] += heading  # horizontal branch inside the cloud
        dirn /= np.linalg.norm(dirn)
        pts.append((p.copy(), dirn.copy(), step))
        p = p + dirn * step
        p[2] = max(p[2], 2)
    P = np.array([a for a, _, _ in pts])
    D = np.array([b for _, b, _ in pts])
    L = np.array([c for _, _, c in pts])
    out = np.zeros((n, ch))
    r0 = None
    for c in range(ch):
        ear = np.array([0, (-1) ** c * 9.0, 1.7])  # exaggerated spacing gives a wide image
        v = P - ear
        r = np.linalg.norm(v, axis=1)
        r0 = r.min() if r0 is None else r0
        cosd = np.abs(np.sum(v / r[:, None] * D, 1))
        amp = L * np.exp(-(cosd / .55) ** 2) / r  # loudest broadside to the segment
        at = (r - r0) / C_AIR
        bins = np.digitize(r, [400, 800, 1500, 2500, 4000, 6000])
        for b in np.unique(bins):
            m = (bins == b) & (at < seconds - .1) & (at >= 0)
            tr = np.zeros(n)
            np.add.at(tr, (at[m] * SR).astype(int), amp[m] * rng.choice([1, 1, 1, -.6], m.sum()))
            d_km = [.3, .6, 1.1, 2, 3.2, 5, 7][b]
            T = .0045 + .004 * d_km  # the shock lengthens with distance
            k = secs(T)
            nw = np.linspace(1, -1, k)
            y = signal.fftconvolve(tr, nw)[:n]
            y = lp(y, float(np.clip(5200 / d_km ** 1.25, 160, 9000)), 1)
            out[:, c] += y
    return out


@cue("Thunder_Near", FX, -11, peak=-1)
def thunder_near(rng):
    x = thunder(rng, 260, 11)
    x /= np.abs(x).max()
    crack = np.zeros((secs(1.2), 2))
    for t in np.sort(rng.exponential(.12, 26)):  # tearing sound of the nearest branches
        b = burst(.05, rng, .08, rng.uniform(.01, .04), [(100, -8), (900, 0), (4500, -3), (14000, -14)])
        w = rng.uniform(.25, .75)
        put(crack, t, b[:, None] * [[w, 1 - w]], np.exp(-t * 4))
    x[:crack.shape[0]] += .16 * crack
    n = x.shape[0]
    sub = shaped(n, rng, [(20, -4), (38, 0), (80, -8), (200, -30)]) * curve(n, [(0, 0), (.08, .5), (.9, .35), (4, .12), (11, 0)])
    x = drive(x + .3 * sub[:, None], 1.6)
    return reverb(x, "outdoor", .5, tail=1.5) * curve(n + secs(1.5), [(0, 1), (8, 1), (12.5, 0)])[:, None]


@cue("Thunder_Far", FX, -20, peak=-2)
def thunder_far(rng):
    x = thunder(rng, 4200, 14)
    x = x / np.abs(x).max()
    n = x.shape[0]
    roll = np.stack([shaped(n, rng, [(20, -8), (45, 0), (110, -5), (260, -20), (900, -44)]) for _ in range(2)], 1)
    env = smooth(np.abs(x).max(1), 220)
    x = lp(x + 1.1 * roll * env[:, None], 420, 1)
    return reverb(x, "outdoor", .6, tail=1.5) * curve(n + secs(1.5), [(0, 0), (.6, .8), (2, 1), (10, .7), (15.4, 0)])[:, None]


# ------------------------------------------------------------------ vehicle
def engine(n, rng, rpm, wrap=False, load=None):
    """Four-cylinder diesel-ish engine: combustion pulses per firing excite an exhaust pipe, plus valve-train ticks."""
    ph = phase(np.asarray(rpm) / 60, n, wrap) / (2 * np.pi)
    fire = np.nonzero(np.diff(np.floor(ph * 2 + 1e-9)) > 0)[0]
    cyl = np.array([1, .86, .94, .8])
    tr, tk = np.zeros(n), np.zeros(n)
    tr[fire] = cyl[np.arange(fire.size) % 4] * (1 + .10 * rng.standard_normal(fire.size))
    val = np.nonzero(np.diff(np.floor(ph * 4 + .3)) > 0)[0]
    tk[val] = rng.uniform(.3, 1, val.size)
    pul = curve(secs(.009), [(0, 0), (.0008, 1), (.009, 0)])
    conv = (lambda a, b: cconv(a, b)) if wrap else (lambda a, b: signal.fftconvolve(a, b)[:n])
    x = conv(tr, pul)
    ex = resonate(x, [62, 124, 187, 310, 480, 760], [22, 30, 40, 70, 110, 180], [1.4, 1, .7, .5, .28, .14], loop=wrap)
    click = burst(.008, rng, .1, .004, [(600, -14), (2600, 0), (9000, -12)])
    y = ex / ex.std() + .10 * conv(tk, click) / (conv(tk, click).std() + 1e-9)
    y += .10 * shaped(n, rng, [(80, -8), (400, 0), (1500, -8), (6000, -24)]) * (.5 + .5 * np.sin(2 * np.pi * ph * 2) ** 2)
    return y


@cue("Car_Engine", FX, -20, loop=True, note="exterior, near idle")
def car_engine(rng):
    n = secs(8)
    return engine(n, rng, 860 * (1 + .012 * lfo(n, rng, 1.5, -1, 1)), wrap=True)


@cue("Car_Stop", FX, -15)
def car_stop(rng):
    d = 7.2
    n = secs(d)
    rpm = curve(n, [(0, 1900), (1.7, 1050), (2.4, 860), (3.9, 850), (4.0, 780), (4.35, 260), (4.55, 60), (d, 60)])
    x = engine(n, rng, rpm) * curve(n, [(0, .8), (2.3, .6), (3.95, .6), (4.45, .35), (4.6, 0), (d, 0)])
    speed = curve(n, [(0, 1), (2.15, 0), (d, 0)])
    grit = drops(n, rng, 900, [burst(.02, rng, .1, rng.uniform(.004, .012), [(300, -10), (1600, 0), (6000, -6), (14000, -20)]) for _ in range(12)], .9, dens=speed ** 1.3 + 1e-6, loop=False)
    x += .5 * grit / (grit.std() + 1e-9) * np.sqrt(speed)
    m = secs(1.3)
    sq = resonate(stick_slip(m, rng, curve(m, [(0, 900), (1.3, 640)]), .04, np.hanning(m) ** 1.5), [1810, 2740, 4100], [40, 60, 90], [1, .5, .2])
    put(x, .95, sq / np.abs(sq).max(), 1.1)
    put(x, 2.12, lp(burst(.5, rng, 8, .3, [(25, 0), (90, -4), (300, -24), (3000, -50)]), 250), .9)     # body rocks back
    for t in (3.2, 3.32, 3.42, 3.5):                                                                 # hand brake ratchet
        put(x, t, strike(body(1450 * BAR[:4], .1, rng, .05), .4, rng), .6)
    put(x, 4.38, lp(burst(.35, rng, 5, .2, [(25, 0), (70, -3), (300, -26), (2000, -50)]), 200), .8)
    for t in (5.1, 5.55, 6.2, 6.9):                                                                  # cooling exhaust ticks
        put(x, t, strike(body(2350 * BAR[:4] * rng.uniform(.9, 1.1), .12, rng, .07), .3, rng), .5)
    return x


def car_panel(rng, f0, dur, t60, count=26):
    return strike(body(plate(f0, count, 1.3, rng), dur, rng, t60, .7, .55), 5, rng)


@cue("Car_Door", FX, -14)
def car_door(rng):
    x = np.zeros(secs(1.5))
    put(x, 0, strike(body([940, 1720, 2600, 4100], .08, rng, .05), .5, rng), .35)                     # inner handle
    put(x, .05, strike(body([620, 1300, 2200, 3700], .1, rng, .06), .7, rng), .5)                      # latch
    m = secs(.42)
    ex = stick_slip(m, rng, curve(m, [(0, 60), (.42, 110)]), .3, np.hanning(m))
    h = resonate(ex, [410, 820, 1500], [18, 30, 60], [1, .6, .3])
    put(x, .12, h / np.abs(h).max(), .16)
    put(x, .72, car_panel(rng, 74, .45, .22), 1.5)
    put(x, .72, burst(.25, rng, 3, .13, [(40, 0), (160, -2), (700, -18), (5000, -40)]), .4)            # seal and trapped air
    put(x, .735, strike(body([700, 1480, 2650, 4300], .1, rng, .05), .6, rng), .5)
    return reverb(x, "outdoor", .18, tail=.6)


@cue("Car_Trunk", FX, -14)
def car_trunk(rng):
    x = np.zeros(secs(2.0))
    put(x, 0, strike(body([850, 1650, 2900, 4700], .1, rng, .06), .6, rng), .7)
    m = secs(1.0)
    ex = stick_slip(m, rng, curve(m, [(0, 40), (.6, 95), (1, 50)]), .3, np.hanning(m) * lfo(m, rng, 5, .3, 1))
    h = resonate(ex, [260, 530, 910, 1700], [10, 18, 30, 60], [1, .8, .5, .2])
    put(x, .08, h / np.abs(h).max(), .3)
    put(x, .1, burst(.8, rng, 200, .9, [(300, -14), (1100, 0), (4000, -12), (12000, -30)]), .05)       # gas struts
    put(x, 1.02, car_panel(rng, 92, .7, .4), .5)
    return reverb(x, "outdoor", .18, tail=.6)


@cue("Wiper", FX, -27, loop=True, note="one full wipe cycle, 1.5 s; matches a slow wiper")
def wiper(rng):
    n = secs(1.5)
    t = tl(n)
    pos = np.abs(np.sin(2 * np.pi * t / 1.5))
    rub = shaped(n, rng, [(200, -18), (700, -4), (1600, 0), (4000, -10), (10000, -24)]) * pos ** 1.2
    mot = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((96, 1), (192, .5), (290, .25), (578, .12))) * (.7 + .3 * pos)
    x = .28 * rub + .16 * mot
    for at, g in ((.02, 1), (.77, .8)):
        put(x, at, strike(body([120, 210, 340, 610], .14, rng, .08), 3, rng), .35 * g, loop=True)
    m = secs(.34)
    sq = resonate(stick_slip(m, rng, curve(m, [(0, 380), (.34, 520)]), .06, np.hanning(m) ** 1.4), [980, 1530, 2350], [50, 70, 110], [1, .6, .25])
    put(x, .28, sq / np.abs(sq).max(), .13, loop=True)
    return x


@cue("Radio_Static", FX, -25, loop=True)
def radio_static(rng):
    n = secs(9)
    hiss = shaped(n, rng, [(150, -30), (400, -6), (1200, 0), (2600, -2), (3600, -16), (6000, -44)])
    am = lfo(n, rng, 3, .35, 1)
    x = hiss * am
    het = 700 + 1300 * lfo(n, rng, .35, 0, 1)
    x += .55 * np.sin(phase(het, n, True)) * lfo(n, rng, .5, 0, 1, 3)
    cr = drops(n, rng, 26, [burst(.02, rng, .05, rng.uniform(.002, .012), [(300, -8), (1500, 0), (4000, -10)]) for _ in range(8)], .9)
    x += .35 * cr / cr.std() * (lfo(n, rng, .8, 0, 1) + .1)
    x += .10 * np.sin(2 * np.pi * 100 * tl(n)) + .05 * np.sin(2 * np.pi * 200 * tl(n))
    return bp(drive(x, 1.4), 260, 4200, 2, loop=True)


# ------------------------------------------------------------------ doors
def latch(rng, scale=1.0):
    x = np.zeros(secs(.16))
    put(x, 0, strike(body(np.array([780, 1490, 2380, 3650, 5400]) * scale, .11, rng, .07, .4, .3), .45, rng), .7)
    put(x, .028, strike(body(np.array([520, 1130, 1980, 3100]) * scale, .11, rng, .06), .7, rng), 1)
    return x


def hinge(rng, dur, f, rate, res=(285, 540, 905, 1480, 2300)):
    m = secs(dur)
    ex = stick_slip(m, rng, curve(m, [(0, rate[0]), (dur * .45, rate[1]), (dur, rate[2])]), .28, np.hanning(m) ** .7 * lfo(m, rng, 5, .08, 1))
    ex = signal.fftconvolve(ex, pulse(.5))[:m]
    fr = np.array(res) * f
    y = resonate(ex, fr, 6 + fr * .02, [.6, 1, .8, .5, .25])
    return y / (np.abs(y).max() + 1e-9)


def leaf(rng, f0=62, dur=.6, t60=.28, ms=5):
    """A 40 kg sheet-steel hospital door leaf hitting its frame."""
    return strike(body(plate(f0, 30, 2.05, rng), dur, rng, t60, .55, .5), ms, rng)


@cue("Door_Open", FX, -20)
def door_open(rng):
    x = np.zeros(secs(2.3))
    put(x, 0, latch(rng), .8)
    put(x, .10, leaf(rng, 80, .25, .10, 4), .25)
    put(x, .16, hinge(rng, 1.7, 1.0, (26, 78, 34)), .85)
    put(x, .2, burst(1.3, rng, 300, 1.4, [(60, 0), (200, -3), (800, -14), (4000, -34)]), .05)
    return reverb(x, "corridor", .22, tail=1.2)


@cue("Door_Close", FX, -17)
def door_close(rng):
    x = np.zeros(secs(1.6))
    put(x, 0, hinge(rng, .7, 1.12, (30, 70, 90)), .45)
    put(x, .74, leaf(rng, 62, .5, .22, 6), 1)
    put(x, .765, latch(rng, .95), .75)
    put(x, .83, leaf(rng, 70, .3, .12, 5), .2)
    return reverb(x, "corridor", .26, tail=1.4)


@cue("Door_Slam", FX, -9, peak=-1)
def door_slam(rng):
    x = np.zeros(secs(1.5))
    put(x, 0, burst(.16, rng, 90, .3, [(60, 0), (300, -6), (1500, -20), (6000, -36)]), .18)
    put(x, .12, leaf(rng, 51, 1.1, .5, 3), 2.0)
    put(x, .12, lp(burst(.4, rng, 2, .22, [(25, -2), (55, 0), (150, -10), (600, -34)]), 200), 1.4)
    put(x, .121, burst(.05, rng, .2, .02, [(200, -4), (1500, 0), (6000, -6), (14000, -18)]), .7)
    put(x, .13, latch(rng, .9), 1)
    for t, g in ((.19, .4), (.245, .22), (.29, .12)):
        put(x, t, leaf(rng, 58, .4, .16, 4), g)
    pane = strike(body(plate(340, 14, 1.3, rng), .2, rng, .1), .7, rng)
    for k in range(9):
        put(x, .14 + k * .036, pane, .32 * .72 ** k)
    return drive(reverb(x, "corridor", .5), .8)


@cue("Handle_Rattle", FX, -20)
def handle_rattle(rng):
    x = np.zeros(secs(1.5))
    for t, g in ((0, .8), (.13, .6), (.24, 1), (.42, .7), (.53, .9), (.61, .5), (.86, .8), (.97, .6)):
        put(x, t + rng.uniform(-.012, .012), latch(rng, rng.uniform(.93, 1.08)), g)
        put(x, t + .035, leaf(rng, 78, .2, .08, 4), .25 * g)
    return reverb(x, "corridor", .2, tail=1.0)


@cue("Door_Locked", FX, -18)
def door_locked(rng):
    x = np.zeros(secs(1.0))
    for t, g in ((0, .9), (.21, 1.0)):
        put(x, t, latch(rng), .8 * g)
        put(x, t + .06, strike(body([310, 720, 1350, 2500], .14, rng, .07), 1, rng), .8 * g)          # bolt against strike plate
        put(x, t + .062, leaf(rng, 72, .3, .13, 5), .7 * g)
    return reverb(x, "corridor", .2, tail=1.0)


@cue("Door_Unlock", FX, -20)
def door_unlock(rng):
    x = np.zeros(secs(1.5))
    for k in range(6):  # pins riding over the key
        put(x, .03 + k * .034 + rng.uniform(0, .006), strike(body(rng.uniform(2600, 4200) * BAR[:3], .04, rng, .025), .25, rng), rng.uniform(.12, .3))
    put(x, .25, strike(body([1900, 3400, 5200], .05, rng, .03), .4, rng), .35)
    m = secs(.3)
    s = resonate(stick_slip(m, rng, curve(m, [(0, 120), (.3, 220)]), .3, np.hanning(m)), [900, 1900, 3300], [80, 130, 200], [1, .7, .4])
    put(x, .55, s / np.abs(s).max(), .14)
    put(x, .84, strike(body([260, 610, 1180, 2150, 3600], .2, rng, .1, .4, .4), .9, rng), 1.1)
    put(x, .87, leaf(rng, 85, .25, .1, 5), .35)
    return reverb(x, "corridor", .2, tail=1.0)


@cue("Gate_Creak", FX, -16)
def gate_creak(rng):
    x = np.zeros(secs(4.6))
    put(x, 0, strike(body(130 * BAR, .9, rng, .7), 2, rng), .3)
    put(x, .12, hinge(rng, 2.3, .78, (22, 95, 48), (233, 418, 702, 1130, 1690)), .8)
    put(x, 2.1, hinge(rng, 2.0, .86, (60, 130, 26), (233, 418, 702, 1130, 1690)), .6)
    m = secs(3.4)
    drag = drops(m, rng, 260, [burst(.02, rng, .1, .01, [(250, -8), (1300, 0), (5000, -8), (12000, -24)]) for _ in range(8)], .8, loop=False, dens=np.hanning(m) + 1e-3)
    put(x, .5, drag / drag.std(), .03)
    put(x, 4.15, strike(body(84 * np.array([1, 1.9, 3.1, 4.7, 6.6, 9.3]), .9, rng, .6), 3, rng), .45)
    return reverb(x, "outdoor", .4, tail=1.5)


@cue("Drawer", FX, -21)
def drawer(rng):
    x = np.zeros(secs(1.1))
    m = secs(.62)
    v = np.hanning(m) ** .6
    roll = drops(m, rng, 420, [strike(body(f * np.array([1, 1.7, 2.6, 4.1]), .05, rng, .03), .5, rng) for f in (260, 340, 470, 620)], .7, loop=False, dens=v + 1e-3) * v
    put(x, .03, roll / np.abs(roll).max(), .5)
    put(x, 0, strike(body([190, 380, 760, 1500], .15, rng, .08), 1.5, rng), .4)
    put(x, .62, strike(body(plate(118, 18, 1.6, rng), .3, rng, .16), 3, rng), .9)
    for k in range(5):  # contents shift
        put(x, .64 + rng.uniform(0, .13), strike(body(rng.uniform(1500, 4200) * BAR[:3], .08, rng, .05), .4, rng), rng.uniform(.05, .2))
    return reverb(x, "ward", .15, tail=.5)


def sheet(rng, f0=96, dur=.9, t60=.5, ms=2.5):
    """Thin steel locker panel: dense low modes with long ring."""
    return strike(body(plate(f0, 60, 2.6, rng, .03), dur, rng, t60, .5, .28), ms, rng)


@cue("Locker_Open", FX, -19)
def locker_open(rng):
    x = np.zeros(secs(1.5))
    put(x, 0, latch(rng, 1.25), .6)
    put(x, .03, sheet(rng, 105, .6, .3), .7)
    put(x, .08, hinge(rng, .75, 1.7, (60, 150, 80)), .16)
    put(x, .92, sheet(rng, 92, .5, .25, 4), .25)
    return reverb(x, "ward", .2, tail=.9)


@cue("Locker_Close", FX, -20)
def locker_close(rng):
    x = np.zeros(secs(1.2))
    put(x, 0, hinge(rng, .5, 1.8, (90, 130, 60)), .12)
    put(x, .52, sheet(rng, 98, .5, .22, 5), .8)
    put(x, .55, latch(rng, 1.3), .5)
    return reverb(x, "small", .3, tail=.5)


# ------------------------------------------------------------------ small objects
@cue("Flashlight_Click", FX, -25, peak=-4)
def flashlight(rng):
    x = np.zeros(secs(.22))
    put(x, 0, strike(body([1650, 2900, 4600, 7400], .05, rng, .022, .3, .2), .25, rng), .6)
    put(x, .042, strike(body([1250, 2500, 4100, 6900], .06, rng, .028, .3, .2), .25, rng), 1)
    put(x, .042, strike(body([310, 640], .06, rng, .035), 1.2, rng), .3)
    return x


@cue("Battery_Insert", FX, -23, peak=-3)
def battery(rng):
    x = np.zeros(secs(1.25))
    for k in range(9):  # screw cap thread
        put(x, k * .032, burst(.03, rng, 4, .02, [(500, -14), (2200, 0), (6500, -4), (14000, -20)]), .12)
    for t in (.42, .62):
        m = secs(.11)
        put(x, t, shaped(4096 * 2, rng, [(300, -12), (1400, 0), (5000, -8), (12000, -24)])[:m] * np.hanning(m), .10)
        put(x, t + .10, strike(body([520, 1350, 2500, 4300], .08, rng, .045), .6, rng), .7)
        put(x, t + .105, modes([1830, 2790, 3950], .12, [.12, .08, .05], .15), .8)                   # spring
    put(x, 1.0, strike(body([1100, 2100, 3700, 5900], .07, rng, .035), .35, rng), .8)
    return x


def rustle(rng, dur, spec, rate, env):
    """Cloth or paper: dense micro-buckling events over quiet friction noise."""
    n = secs(dur)
    e = curve(n, env)
    s = [burst(.012, rng, .15, rng.uniform(.002, .009), spec) for _ in range(10)]
    ev = drops(n, rng, rate, s, 1.0, loop=False, dens=e + 1e-4)
    fr = shaped(max(n, 8192), rng, spec)[:n] * e
    return ev / (np.abs(ev).max() + 1e-9) + .12 * fr


PAPER = [(300, -22), (1100, -6), (2800, 0), (7000, -3), (15000, -14)]
FABRIC = [(120, -14), (450, -2), (1100, 0), (3200, -9), (9000, -26)]


@cue("Pickup", FX, -24, peak=-4)
def pickup(rng):
    x = rustle(rng, .42, FABRIC, 900, [(0, 0), (.06, .8), (.2, .4), (.3, .7), (.42, 0)]) * .35
    put(x, .03, strike(body([420, 980, 1900], .07, rng, .035), 1.2, rng), .4)
    return x


@cue("Paper", FX, -25, peak=-4)
def paper(rng):
    x = rustle(rng, .85, PAPER, 700, [(0, 0), (.07, 1), (.22, .25), (.36, .7), (.5, .2), (.66, .45), (.85, 0)])
    put(x, .37, resonate(burst(.12, rng, 6, .1, [(80, 0), (400, -4), (2000, -20)]), [170, 330], [60, 90], [1, .7]), .5)
    return x


@cue("Cloth", FX, -27, peak=-6)
def cloth(rng):
    return rustle(rng, .5, FABRIC, 1100, [(0, 0), (.1, 1), (.24, .35), (.33, .6), (.5, 0)])


@cue("Dust_Fall", FX, -28, peak=-6)
def dust(rng):
    n = secs(2.8)
    e = curve(n, [(0, 0), (.08, 1), (.5, .55), (1.4, .2), (2.8, 0)])
    fine = shaped(n, rng, [(700, -24), (2500, -5), (6000, 0), (14000, -8)]) * e * .12
    grit = drops(n, rng, 260, [burst(.015, rng, .08, rng.uniform(.002, .008), [(700, -10), (3000, 0), (10000, -6)]) for _ in range(10)], 1.0, loop=False, dens=e + 1e-4)
    x = fine + .3 * grit
    for t in (.11, .33, .52, .95):
        put(x, t, strike(body(rng.uniform(600, 1300) * np.array([1, 2.1, 3.7]), .05, rng, .025), .5, rng), rng.uniform(.3, .9))
    return reverb(x, "corridor", .2, tail=.8)


@cue("Typewriter", FX, -21, peak=-3)
def typewriter(rng):
    x = np.zeros(secs(3.6))
    ts = np.cumsum(np.r_[.02, rng.choice([.14, .17, .21, .3, .52], 11, p=[.25, .3, .2, .15, .1])])
    for t in ts[ts < 2.6]:
        put(x, t, strike(body([640, 1210, 2300, 3600, 5200], .08, rng, .035, .3, .3), .4, rng), rng.uniform(.7, 1))
        put(x, t + .001, strike(body([140, 230, 410], .09, rng, .05), 2, rng), .6)                      # platen and table
        put(x, t + .055, strike(body([900, 1900, 3100], .05, rng, .025), .5, rng), .28)
    put(x, 2.75, modes(2210 * np.array([1, 2.41, 3.9]), [1.1, .6, .3], [1, .35, .15], 1), .28)           # margin bell
    return reverb(x, "ward", .18, tail=.6)


# ------------------------------------------------------------------ electrical
def contactor(rng, g=1.0):
    x = np.zeros(secs(.5))
    put(x, 0, strike(body(plate(105, 24, 1.4, rng), .45, rng, .22, .5, .4), 2.5, rng), g)
    put(x, .011, strike(body([700, 1600, 2900, 4800], .1, rng, .05), .5, rng), .7 * g)
    return x


@cue("Fuse_Insert", FX, -20)
def fuse(rng):
    x = np.zeros(secs(.9))
    m = secs(.24)
    put(x, 0, resonate(shaped(16384, rng, [(200, 0), (8000, -8)])[:m] * np.hanning(m), [1500, 2850, 4400], [180, 260, 380], [1, .7, .4]), .35)
    put(x, .25, strike(body([840, 1720, 2880, 4650], .12, rng, .06, .4, .3), .5, rng), 1)
    put(x, .262, strike(body([240, 520, 910], .12, rng, .06), 1.5, rng), .7)
    ar = drops(secs(.12), rng, 500, [burst(.005, rng, .04, .003, [(1500, -6), (6000, 0), (16000, -5)]) for _ in range(6)], .8, loop=False)
    put(x, .255, ar / np.abs(ar).max(), .35)
    h = np.sin(2 * np.pi * 100 * tl(secs(.5))) + .5 * np.sin(2 * np.pi * 200 * tl(secs(.5))) + .3 * np.sin(2 * np.pi * 300 * tl(secs(.5)))
    put(x, .28, h * np.exp(-tl(secs(.5)) * 9), .10)
    return x


@cue("Power_Down", FX, -13)
def power_down(rng):
    d = 4.2
    n = secs(d)
    f = curve(n, [(0, 100), (.25, 100), (1.2, 62), (2.6, 30), (d, 22)])
    a = curve(n, [(0, .5), (.25, .5), (.9, .4), (2.5, .16), (d, 0)])
    ph = phase(f, n)
    x = a * sum(g * np.sin(k * ph + k) for k, g in ((1, 1), (2, .5), (3, .3), (4, .2), (6, .1), (9, .05)))
    fan = phase(curve(n, [(0, 410), (.25, 410), (2.8, 90), (d, 50)]), n)
    x += .12 * a * np.sin(fan) + .10 * a * shaped(n, rng, [(80, -6), (400, 0), (1500, -10), (6000, -30)])
    put(x, .24, contactor(rng), 1.3)
    put(x, .24, lp(burst(.7, rng, 3, .5, [(25, -2), (50, 0), (140, -10), (600, -36)]), 180), .9)
    for t, g in ((.55, .5), (.72, .4), (1.05, .3), (1.6, .18)):                                       # breakers dropping further away
        put(x, t, lp(contactor(rng), 2200 * g + 500), g)
    return reverb(x, "corridor", .4)


@cue("Power_Up", FX, -14)
def power_up(rng):
    d = 4.4
    n = secs(d)
    x = np.zeros(n)
    put(x, .02, contactor(rng), 1.5)
    f = curve(n, [(0, 30), (.05, 34), (1.6, 86), (2.4, 100), (d, 100)])
    a = curve(n, [(0, 0), (.05, .3), (1.6, .4), (2.6, .3), (d, .0)])
    ph = phase(f, n)
    x += a * sum(g * np.sin(k * ph + k) for k, g in ((1, 1), (2, .6), (3, .35), (4, .2), (6, .1), (10, .05)))
    x += .1 * a * shaped(n, rng, [(80, -6), (500, 0), (2000, -9), (8000, -30)])
    for t, g in ((.75, .6), (1.18, .45), (1.55, .35), (2.1, .22)):
        put(x, t, lp(contactor(rng), 3500 * g + 600), g)
    for t in np.sort(rng.uniform(1.0, 3.2, 9)):                                                       # tubes striking down the corridor
        put(x, t, strike(body([2900, 4400, 6700], .12, rng, .06, .2, .2), .25, rng), rng.uniform(.04, .16))
    return reverb(x, "corridor", .4)


def tube_buzz(n, rng, wrap):
    t = tl(n)
    e = np.abs(np.sin(2 * np.pi * 50 * t))
    b = sum(a * np.sin(2 * np.pi * 100 * k * t + k * k * .7) for k, a in enumerate((1, .7, .55, .3, .34, .16, .2, .1, .12, .06, .07, .04, .05), 1))
    return b + .12 * shaped(n, rng, [(1200, -20), (4000, 0), (9000, -4), (16000, -20)]) * e ** 4


@cue("Fluoro_Start", FX, -24, peak=-3)
def fluoro_start(rng):
    n = secs(2.4)
    x = np.zeros(n)
    on = np.zeros(n)
    for a, b, g in ((.05, .13, .6), (.38, .44, .5), (.71, .9, .8), (1.08, 1.14, .5), (1.3, 2.4, 1)):  # glow starter attempts
        on[secs(a):secs(b)] = g
        put(x, a, strike(body([2600, 3900, 6100, 8800], .15, rng, .08, .2, .2), .2, rng), .5 * g)
        put(x, a, strike(body([380, 820, 1600], .1, rng, .05), .8, rng), .25 * g)
    b = tube_buzz(n, rng, False)
    x += .13 * b * smooth(on, 5) * curve(n, [(0, 1), (1.3, 1), (1.7, .7), (2.4, 0)])
    return x


@cue("Fluoro_Buzz", FX, -28, loop=True)
def fluoro_buzz(rng):
    n = secs(8)
    b = tube_buzz(n, rng, True)
    flick = 1 - .55 * (lfo(n, rng, 4, 0, 1) > .93)
    return b * smooth(np.tile(flick, 3), 4)[n:2 * n] * lfo(n, rng, .7, .85, 1)


@cue("Monitor_On", FX, -24, peak=-3)
def monitor_on(rng):
    n = secs(2.6)
    t = tl(n)
    x = np.zeros(n)
    put(x, 0, strike(body([480, 1050, 2100, 3800], .1, rng, .05), .6, rng), .7)
    dg = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((50, 1), (100, .7), (150, .5), (250, .3), (350, .16)))
    x += dg * np.exp(-6.91 * np.maximum(t - .05, 0) / .75) * (t > .05) * .8                            # degauss coil
    put(x, .05, strike(body(plate(160, 18, 1.2, rng), .5, rng, .28), 3, rng), .8)                       # shadow mask twang
    x += .03 * np.sin(2 * np.pi * 15625 * t) * curve(n, [(0, 0), (.3, 0), (.6, 1), (2.2, .8), (2.6, 0)])
    x += .07 * shaped(n, rng, [(400, -10), (3000, 0), (12000, -3)]) * curve(n, [(0, 0), (.35, 0), (.5, 1), (1.1, .4), (2.6, 0)])
    for k in np.sort(rng.uniform(.4, 1.8, 14)):
        put(x, k, burst(.005, rng, .03, .003, [(2000, -4), (8000, 0), (16000, -6)]), rng.uniform(.05, .2))
    return x


@cue("Tv_Static", FX, -26, loop=True)
def tv_static(rng):
    n = secs(6)
    t = tl(n)
    line = 1 + .12 * signal.square(2 * np.pi * 50 * t, .08)
    x = shaped(n, rng, [(120, -22), (500, -5), (1800, 0), (5500, -2), (9000, -12), (15000, -30)]) * line * lfo(n, rng, 5, .8, 1)
    return x + .10 * np.sin(2 * np.pi * 50 * t) + .10 * np.sin(2 * np.pi * 100 * t + 1) + .012 * np.sin(2 * np.pi * 15625 * t)


@cue("Phone_Ring", FX, -15, note="one 2 s ring with decay; repeat every 6 s in code")
def phone_ring(rng):
    x = np.zeros(secs(3.6))
    g1 = modes(1130 * np.array([1, 2.02, 2.76, 4.1, 5.43]), [1.5, 1.0, .7, .4, .25], [1, .5, .55, .3, .15], 1.6)
    g2 = modes(1412 * np.array([1, 2.05, 2.71, 4.15, 5.3]), [1.4, .9, .7, .4, .2], [1, .5, .5, .3, .15], 1.6)
    for k in range(int(2.0 * 40)):  # 20 Hz ringer: the clapper alternates between two gongs
        put(x, .01 + k / 40 + rng.uniform(-.001, .001), g1 if k % 2 else g2, .22 * rng.uniform(.75, 1))
        put(x, .01 + k / 40, strike(body([700, 1500, 3000], .03, rng, .015), .4, rng), .10)
    x += .5 * resonate(x, [420, 760, 1180], [80, 120, 160], [1, .8, .5])                                # bakelite case
    return reverb(x, "ward", .22, tail=.9)


# ------------------------------------------------------------------ impacts and movement
@cue("Glass_Break", FX, -10, peak=-1)
def glass_break(rng):
    x = np.zeros(secs(2.6))
    put(x, 0, strike(body(plate(210, 30, 1.3, rng), .3, rng, .10, .4, .2), .6, rng), 1.0)
    put(x, .002, burst(.12, rng, .1, .05, [(300, -10), (2500, 0), (9000, -1), (18000, -8)]), .9)
    def shard():
        size = rng.uniform(.25, 1)
        f = 1500 / size ** 1.2 * rng.uniform(.8, 1.4)
        return strike(body(f * np.array([1, 1.58, 2.24, 2.9, 3.7, 4.9]), .4, rng, .05 + .22 * size * rng.random(), .4, .2), .18, rng, .2), size
    for _ in range(170):  # shards hit the floor, bounce and settle
        s, size = shard()
        t = .03 + abs(rng.normal(.34, .22))
        g = size * rng.uniform(.08, .5)
        for _b in range(rng.integers(1, 4)):
            put(x, t, s, g)
            t += rng.uniform(.03, .12)
            g *= .45
    for _ in range(26):
        s, size = shard()
        put(x, rng.uniform(.9, 2.0), s, .06 * size)
    return reverb(x, "corridor", .22, tail=1.4)


def impact(rng, freqs, dur, t60, ms, damp, tilt, spec, spec_g, spec_t, bounce=0.0, room="ward"):
    x = np.zeros(secs(dur + .35))
    b = strike(body(freqs, dur, rng, t60, damp, tilt), ms, rng)
    put(x, 0, b / np.abs(b).max())
    s = burst(max(spec_t * 1.3, .03), rng, .2, spec_t, spec)
    put(x, 0, s / np.abs(s).max(), spec_g)
    if bounce:
        put(x, .11, b / np.abs(b).max(), bounce)
        put(x, .185, b / np.abs(b).max(), bounce * .45)
    return reverb(x, room, .12, tail=.5)


@cue("Impact_Concrete", FX, -15)
def imp_concrete(rng):
    return impact(rng, [92, 171, 290, 540, 930, 1700], .2, .07, 1.6, .3, .3, [(150, -4), (1200, 0), (4500, -5), (12000, -18)], .75, .05, .18)


@cue("Impact_Wood", FX, -16)
def imp_wood(rng):
    return impact(rng, np.array([168, 312, 455, 690, 1040, 1530, 2250]), .3, .13, 1.4, .55, .35, [(200, -2), (1400, 0), (5000, -14)], .3, .02, .3)


@cue("Impact_Metal", FX, -15)
def imp_metal(rng):
    return impact(rng, plate(245, 34, 1.7, rng, .03), 1.5, 1.0, .5, .45, .15, [(500, -6), (3500, 0), (12000, -6)], .35, .012, .35)


@cue("Impact_Glass", FX, -17)
def imp_glass(rng):
    return impact(rng, 1180 * np.array([1, 1.62, 2.31, 2.87, 3.9, 5.2, 6.8]), .7, .42, .25, .5, .2, [(1000, -8), (6000, 0), (15000, -5)], .25, .008, .4)


@cue("Impact_Fabric", FX, -21, peak=-4)
def imp_fabric(rng):
    return impact(rng, [58, 94, 150, 230], .22, .09, 9, .4, .5, [(80, 0), (350, -4), (1500, -14), (6000, -34)], .6, .09, 0, "small")


@cue("Chair_Scrape", FX, -17)
def chair(rng):
    x = np.zeros(secs(1.7))
    m = secs(1.25)
    e = curve(m, [(0, 0), (.08, 1), (.45, .7), (.6, .15), (.72, .9), (1.1, .6), (1.25, 0)])
    ex = stick_slip(m, rng, 150 + 140 * lfo(m, rng, 4, 0, 1), .22, e)
    y = resonate(ex, [320, 585, 940, 1420, 2150, 3300], [25, 40, 60, 90, 130, 200], [.6, 1, .9, .7, .45, .25])
    y = y / np.abs(y).max() + .05 * shaped(m, rng, [(500, -10), (2500, 0), (8000, -10)]) * e
    put(x, 0, y, .9)
    put(x, 1.28, strike(body([210, 470, 890, 1600], .2, rng, .09), 1.5, rng), .5)
    return reverb(x, "corridor", .3, tail=1.2)


@cue("Wheelchair_Roll", FX, -23, loop=True)
def wheelchair(rng):
    n = secs(5.0)
    roll = shaped(n, rng, [(40, -10), (110, -2), (260, 0), (700, -8), (2200, -20), (8000, -40)]) * lfo(n, rng, 3, .7, 1)
    x = .5 * roll
    grit = drops(n, rng, 70, [burst(.015, rng, .1, .006, [(400, -8), (2200, 0), (9000, -10)]) for _ in range(8)], .8)
    x += .12 * grit
    for k in range(4):  # 1.25 s per wheel turn: dry bearing squeak and a loose spoke
        m = secs(.34)
        sq = resonate(stick_slip(m, rng, curve(m, [(0, 240), (.2, 330), (.34, 260)]), .05, np.hanning(m) ** 1.3), [1180, 1770, 2620, 3500], [18, 28, 45, 70], [1, .7, .35, .2])
        put(x, .2 + k * 1.25, sq / np.abs(sq).max(), 1.7 * rng.uniform(.7, 1), loop=True)
        for h in (.55, .93):
            put(x, h + k * 1.25, strike(body(rng.uniform(1900, 2100) * BAR[:4], .25, rng, .18), .4, rng), rng.uniform(.35, .8), loop=True)
    return reverb(x, "corridor", .25, loop=True)


def knuckle(rng, f0, t60, hard):
    return strike(body(plate(f0, 22, 2.05, rng), .3, rng, t60, .5, .4), hard, rng)


@cue("Knock", FX, -15)
def knock(rng):
    x = np.zeros(secs(1.7))
    for t, g in ((0, .85), (.42, 1), (.86, .9)):
        put(x, t, knuckle(rng, 108, .17, 1.6), g)
        put(x, t + .002, burst(.02, rng, .1, .008, [(400, -4), (1800, 0), (6000, -14)]), .4 * g)
    return reverb(x, "corridor", .18)


@cue("Tap_Wall", FX, -22, peak=-4)
def tap_wall(rng):
    x = np.zeros(secs(2.0))
    for t, g in ((0, .7), (.33, .8), (.66, .75), (1.42, 1)):
        put(x, t, strike(body([128, 214, 345, 560, 900], .15, rng, .07, .5, .5), 3, rng), g)
    return lp(reverb(x, "ward", .3), 1100, 1)


@cue("Elevator_Arrive", FX, -18)
def elevator(rng):
    n = secs(5.4)
    x = np.zeros(n)
    x += .22 * shaped(n, rng, [(25, -4), (48, 0), (110, -6), (300, -18), (2000, -44)]) * curve(n, [(0, 0), (.5, 1), (1.5, .8), (1.9, 0), (5.4, 0)])
    m = phase(curve(n, [(0, 96), (1.2, 96), (1.8, 40), (5.4, 40)]), n)
    x += .14 * (np.sin(m) + .5 * np.sin(2 * m) + .3 * np.sin(3 * m)) * curve(n, [(0, 0), (.4, 1), (1.3, 1), (1.85, 0), (5.4, 0)])
    put(x, 1.85, strike(body(plate(47, 24, 1.5, rng), .7, rng, .4), 5, rng), .7)
    put(x, 2.2, modes(1046 * np.array([1, 2.4, 2.98, 4.5]), [2.6, 1.2, .8, .4], [1, .3, .18, .08], 2.8), .30)       # tired bell, slightly flat
    k = secs(1.7)
    roll = shaped(k, rng, [(60, -8), (180, 0), (600, -6), (2500, -20), (9000, -40)]) * curve(k, [(0, 0), (.15, 1), (1.4, .8), (1.7, 0)])
    put(x, 2.9, roll, .10)
    put(x, 3.1, hinge(rng, 1.2, 1.3, (50, 90, 60)), .14)
    put(x, 4.55, strike(body(plate(70, 26, 2.2, rng), .6, rng, .3), 4, rng), .6)
    return reverb(x, "hall", .25, tail=2.0)


@cue("Clock_Tick", FX, -28, loop=True, peak=-8)
def clock(rng):
    n = secs(4)
    x = np.zeros(n)
    for k in range(4):
        f = 1.0 if k % 2 == 0 else .86
        s = strike(body(np.array([1850, 3150, 4800, 7300]) * f, .06, rng, .025, .3, .25), .22, rng)
        put(x, k + .02, s, 1 if k % 2 == 0 else .8, loop=True)
        put(x, k + .031, s, .3, loop=True)
        put(x, k + .02, strike(body(np.array([290, 510]) * f, .08, rng, .045), 1.2, rng), .5, loop=True)
    return reverb(x, "ward", .12, loop=True)


@cue("MusicBox", FX, -23, peak=-3, note="original 3/4 lullaby, spring running down")
def music_box(rng):
    comb = {k: 440 * 2 ** (s / 12) * 2 ** (rng.normal(0, 9) / 1200) for k, s in
            dict(G4=-2, C5=3, D5=5, Eb5=6, F5=8, G5=10, Ab5=11, Bb5=13, C6=15, D6=17, Eb6=18).items()}
    tune = [("G5", 0), ("Eb5", 1), ("C5", 2), ("D5", 3), ("Eb5", 5), ("F5", 6), ("D5", 7), ("G4", 8), ("C5", 9), ("G4", 11),
            ("Ab5", 12), ("G5", 13), ("Eb5", 14), ("F5", 15), ("Eb5", 17), ("D5", 18), ("Bb5", 19), ("G5", 20), ("C6", 21), ("Eb6", 23), ("D6", 24), ("G5", 26)]
    x = np.zeros(secs(19))
    for k, (nn, beat) in enumerate(tune):
        t = .1 + .47 * beat + .0046 * beat ** 2.0  # the spring slows down
        f = comb[nn]
        tine = modes(f * np.array([1, 6.27, 17.55]), [2.3, .35, .08], [1, .12, .05], 2.6) + modes([f * 1.0021], [1.8], [.35], 2.6)
        put(x, t, tine, .5 * rng.uniform(.75, 1))
        put(x, t - .012, strike(body([2400, 4300, 7100], .03, rng, .014), .2, rng), .05)
    n = x.size
    t_end = 17.2
    ph = phase(curve(n, [(0, 21), (t_end, 9), (19, 4)]), n)
    tick = np.nonzero(np.diff(np.floor(ph / (2 * np.pi))) > 0)[0]
    for i in tick[tick < secs(t_end)]:
        put(x, i / SR, strike(body([1300, 2700], .02, rng, .008), .3, rng), rng.uniform(.006, .016))
    x = x + .5 * resonate(x, [410, 720, 1150], [90, 130, 200], [1, .7, .5])
    return reverb(x, "ward", .22, tail=1.0)


@cue("Air_Rush", FX, -17)
def air_rush(rng):
    d = 2.2
    n = secs(d)
    e = curve(n, [(0, 0), (.35, .25), (.85, 1), (1.1, .75), (2.2, 0)]) ** 1.5
    x = np.zeros(n)
    for lo, hi, a, p in ((40, 120, 1, .8), (120, 350, .9, 1), (350, 900, .7, 1.6), (900, 2400, .4, 2.4), (2400, 7000, .2, 3.2)):
        b = bp(shaped(n, rng, [(20, 0), (20000, -5)]), lo, hi)
        x += a * b / b.std() * e ** p
    x += .5 * tone_noise(n, rng, 230 + 260 * e, 12) * e ** 2
    return reverb(x, "corridor", .3, tail=1.4)


# ------------------------------------------------------------------ UI: dry, quiet, felt more than heard
@cue("Ui_Hover", "UI", -36, peak=-12)
def ui_hover(rng):
    x = np.zeros(secs(.09))
    put(x, 0, strike(body([620, 1180], .06, rng, .03), 1.4, rng, .1))
    return x


@cue("Ui_Click", "UI", -29, peak=-6)
def ui_click(rng):
    x = np.zeros(secs(.16))
    put(x, 0, strike(body([210, 480, 1350, 2600], .1, rng, .05), .9, rng, .1))
    put(x, .035, strike(body([1500, 2900], .05, rng, .02), .4, rng, .1), .4)
    return x


@cue("Ui_Back", "UI", -31, peak=-6)
def ui_back(rng):
    x = np.zeros(secs(.2))
    put(x, 0, strike(body([170, 390, 900], .12, rng, .06), 1.4, rng, .1))
    put(x, .05, strike(body([130, 300], .12, rng, .06), 2.0, rng, .1), .6)
    return x
