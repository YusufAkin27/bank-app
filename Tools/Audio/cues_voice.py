"""Breath, heart, the Witness and dialogue.

Breaths use source-filter synthesis (turbulence through vocal-tract resonances). Whisper and dialogue start from
espeak-ng's Turkish voice; whispering replaces the voiced source by noise through the frame-wise spectral envelope.
Everything human-like here is a placeholder for recordings."""
import subprocess
import tempfile
import wave
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy import signal
from dsp import *
from registry import cue


# ------------------------------------------------------------------ breath
def breath_phase(rng, dur, inhale, strength, scale=1.0, tremor=0.0, wet=0.0):
    """One inhale or exhale. scale > 1 = longer vocal tract (bigger body)."""
    n = secs(dur)
    t = tl(n) / dur
    env = (np.sin(np.pi * t ** (.75 if inhale else .5)) ** (1.1 if inhale else .9)) * strength
    if tremor:
        env = env * (1 - tremor * (.5 + .5 * np.sin(phase(curve(n, [(0, 8.5), (dur, 6.2)]), n))) * lfo(n, rng, 2, .5, 1))
    src = shaped(max(n, 16384), rng, [(80, -14), (300, -4), (1200, 0), (4000, -4), (10000, -14), (18000, -26)])[:n] * env ** 1.3
    f1 = (curve(n, [(0, 480), (dur, 620)]) if inhale else curve(n, [(0, 700), (dur, 450)])) / scale
    f2 = (curve(n, [(0, 1650), (dur, 1900)]) if inhale else curve(n, [(0, 1350), (dur, 1150)])) / scale
    y = formants(src, [(f1, 160, .7), (f2, 230, 1.0), (2750 / scale, 330, .55 if inhale else .35), (3900 / scale, 500, .4 if inhale else .2), (6200 / scale, 1600, .3 if inhale else .1)])
    if not inhale:
        y += .4 * formants(src, [(230 / scale, 120, 1.0)])
    if wet:  # mucus: irregular small bubbles bursting in the airway
        b = drops(n, rng, 34 * wet, [burst(.02, rng, .3, rng.uniform(.006, .016), [(150, -4), (500, 0), (1800, -12), (6000, -30)]) for _ in range(6)], .8, loop=False, dens=env + 1e-4)
        y += .5 * wet * resonate(b, np.array([380, 820, 1500]) / scale, [80, 130, 200], [1, .7, .4]) * env
    return y


def breathing(rng, total, cycles, scale=1.0, tremor=0, wet=0, jitter=.05):
    n = secs(total)
    x = np.zeros(n)
    for at, dur, inh, g in cycles:
        put(x, at + rng.uniform(-jitter, jitter) * .5, breath_phase(rng, dur * rng.uniform(1 - jitter, 1 + jitter), inh, g * rng.uniform(.88, 1.08), scale, tremor, wet), 1, loop=True)
    return x


@cue("Breath_Calm", "Effects", -30, loop=True, peak=-6, status="placeholder")
def br_calm(rng):
    c = []
    for k in range(3):
        c += [(k * 4 + .1, 1.35, True, .7), (k * 4 + 1.6, 1.75, False, .85)]
    return breathing(rng, 12, c)


@cue("Breath_Run", "Effects", -25, loop=True, peak=-4, status="placeholder")
def br_run(rng):
    c = []
    for k in range(8):
        c += [(k * 1.05 + .03, .40, True, 1), (k * 1.05 + .47, .50, False, 1.25)]
    return breathing(rng, 8.4, c, jitter=.08)


@cue("Breath_Fear", "Effects", -27, loop=True, peak=-6, status="placeholder")
def br_fear(rng):
    c = [(.1, .35, True, .8), (.5, .30, True, .9), (.95, 1.2, False, .7), (2.7, .8, True, .9), (3.75, .9, False, .75), (5.2, .3, True, .7),
         (5.55, .25, True, .8), (5.85, .35, True, 1), (7.1, 1.5, False, .8), (9.1, .9, True, .8), (10.2, 1.1, False, .7)]
    return breathing(rng, 12, c, tremor=.6)


@cue("Heartbeat", "Effects", -24, loop=True, peak=-4, note="4 beats at 72 bpm; raise pitch/tempo in code with fear")
def heart(rng):
    beat = 60 / 72
    n = secs(4 * beat)
    x = np.zeros(n)
    for k in range(4):
        s1 = strike(modes([31, 47, 68, 96], [.20, .17, .12, .08], [1, 1, .6, .3], .3), 14, rng, .1)
        s2 = strike(modes([42, 63, 91, 130], [.12, .11, .08, .06], [.7, 1, .7, .35], .22), 9, rng, .1)
        put(x, .03 + k * beat + rng.uniform(-.006, .006), s1 / np.abs(s1).max(), rng.uniform(.92, 1), loop=True)
        put(x, .03 + k * beat + .30, s2 / np.abs(s2).max(), rng.uniform(.6, .7), loop=True)
    x = drive(x, 1.8)  # harmonics keep it audible on small speakers
    return lp(x, 420, 2, loop=True) + .004 * shaped(n, rng, [(40, 0), (300, -12), (1000, -40)])


# ------------------------------------------------------------------ the Witness
def crack(rng, f=1500, g=1.0):
    """Joint cavitation: very short double click through flesh."""
    x = np.zeros(secs(.09))
    put(x, 0, strike(body(f * rng.uniform(.8, 1.25) * np.array([1, 1.9, 3.3]), .04, rng, .013, .4, .4), .35, rng), g)
    put(x, rng.uniform(.004, .013), strike(body(f * .55 * np.array([1, 2.1]), .05, rng, .02), .7, rng), .7 * g)
    put(x, 0, strike(body([170, 290], .07, rng, .035), 2.5, rng), .35 * g)
    return x


@cue("Wit_Breath", "Effects", -27, loop=True, peak=-5, status="placeholder")
def wit_breath(rng):
    n = secs(14)
    c = [(.2, 2.9, True, .8), (3.9, 2.4, False, 1), (7.4, 2.3, True, .75), (9.3, .5, True, .5), (10.3, 3.1, False, 1)]
    big = breathing(rng, 14, c, scale=1.42, tremor=.25, wet=1.0)
    thin = breathing(rng, 14, [(a + .16, d * .93, i, g * .5) for a, d, i, g in c], scale=.86, tremor=.5)  # second throat, late
    e = smooth(np.abs(np.tile(big, 3)), 90)[n:2 * n]
    rat = resonate(cconv(stick_slip(n, rng, 23 + 9 * lfo(n, rng, .8, 0, 1), .35), pulse(1.2)), [110, 240, 530, 900], [40, 60, 90, 140], [1, .8, .5, .25], loop=True)
    x = big + .6 * thin + 1.1 * rat / rat.std() * e * .45
    for t in (3.55, 9.95):
        put(x, t, crack(rng, 1300), .10, loop=True)
    return reverb(x, "small", .3, loop=True)


@cue("Wit_Step", "Effects", -22, peak=-3, status="placeholder", note="barefoot, heavy, wet")
def wit_step(rng):
    x = np.zeros(secs(.85))
    put(x, .01, strike(body([48, 76, 118, 190, 300], .25, rng, .12, .45, .6), 9, rng), 1.0)
    put(x, .012, burst(.12, rng, 1.2, .06, [(150, -4), (600, 0), (2200, -6), (8000, -22)]), .22)   # wet skin slaps terrazzo
    n = secs(.2)
    peel = formants(drops(n, rng, 420, [burst(.01, rng, .1, .005, [(200, -4), (1200, 0), (6000, -14)]) for _ in range(6)], .8, loop=False) * np.hanning(n),
                    [(curve(n, [(0, 500), (.2, 1300)]), 140, 1), (2600, 300, .3)])
    put(x, .30, peel / np.abs(peel).max(), .16)
    put(x, .16, crack(rng, 1700), .16)
    put(x, .235, crack(rng, 1250), .12)
    return reverb(x, "corridor", .25, tail=1.3)


@cue("Wit_Joint", "Effects", -23, peak=-3)
def wit_joint(rng):
    x = np.zeros(secs(1.7))
    t = .02
    while t < 1.35:
        put(x, t, crack(rng, rng.uniform(900, 2300)), rng.uniform(.25, 1))
        t += rng.choice([.045, .07, .11, .22, .34], p=[.25, .25, .2, .2, .1]) * rng.uniform(.8, 1.2)
    m = secs(1.2)
    ten = resonate(stick_slip(m, rng, curve(m, [(0, 30), (.7, 85), (1.2, 40)]), .4, np.hanning(m)), [190, 420, 780], [40, 70, 120], [1, .8, .4])
    put(x, .1, ten / np.abs(ten).max(), .14)
    return reverb(x, "ward", .2, tail=.8)


@cue("Wit_WallDrag", "Effects", -21, peak=-3)
def wit_drag(rng):
    d = 3.8
    n = secs(d)
    v = curve(n, [(0, 0), (.25, .7), (1.2, 1), (1.7, .35), (2.1, .9), (3.4, .7), (3.8, 0)]) * lfo(n, rng, 2.5, .65, 1)
    x = np.zeros(n)
    for f, dl, g in ((1.0, 0, 1), (1.13, .021, .8), (.91, .047, .7), (1.27, .08, .5)):  # four nails on flaking plaster
        s = stick_slip(n, rng, 40 + 260 * v * f, .3, np.roll(v, secs(dl)) ** .8, .15)
        x += g * resonate(s, np.array([720, 1450, 2600, 4300, 6500]) * f, [160, 240, 380, 600, 900], [.6, 1, .8, .45, .25])
    x /= np.abs(x).max()
    fl = drops(n, rng, 120, [burst(.012, rng, .1, rng.uniform(.003, .008), [(600, -8), (2600, 0), (9000, -6)]) for _ in range(8)], .9, loop=False, dens=np.roll(v, secs(.15)) + 1e-3)
    wall = lp(x, 260, 1)
    return reverb(x + .25 * fl / np.abs(fl).max() + .8 * wall, "corridor", .3, tail=1.4)


@cue("Wit_LowRumble", "Effects", -26, loop=True, peak=-6)
def wit_rumble(rng):
    n = secs(12)
    x = np.zeros(n)
    for f, a in ((36.5, 1), (38.0, .9), (54.75, .5), (57.0, .4), (73.5, .25), (109.0, .12)):  # close pairs beat slowly
        x += a * np.sin(phase(f * (1 + .012 * lfo(n, rng, .25, -1, 1)), n, True) + rng.uniform(0, 6))
    thr = cconv(stick_slip(n, rng, 19 + 5 * lfo(n, rng, .4, 0, 1), .3), pulse(3))
    thr = resonate(thr, [85, 140, 230, 370], [25, 35, 50, 80], [1, .8, .5, .3], loop=True)
    x = drive(.35 * x * lfo(n, rng, .3, .6, 1) + .16 * thr / thr.std() * lfo(n, rng, .5, .3, 1), 1.5)
    return lp(x + .05 * shaped(n, rng, [(25, 0), (90, -4), (300, -20)]), 700, 2, loop=True)


def raw_voice(n, rng, f0, jitter=.03, sub=0.0, breathy=.1):
    """Glottal pulse train with jitter, optional period doubling (roughness) and aspiration."""
    f = np.asarray(f0) * (1 + jitter * lfo(n, rng, 35, -1, 1))
    c = np.cumsum(f) / SR
    p = c % 1
    op = .62
    g = np.where(p < op, .5 - .5 * np.cos(2 * np.pi * p / op * .5), 0) ** 2
    g = g * (1 - sub * (np.floor(c) % 2))
    return np.diff(g, prepend=0) * 30 + breathy * shaped(max(n, 16384), rng, [(200, -10), (2000, 0), (8000, -8)])[:n] * (.4 + g)


@cue("Wit_Alert", "Effects", -13, peak=-1.5, status="placeholder")
def wit_alert(rng):
    d = 1.7
    n = secs(d)
    e = curve(n, [(0, 0), (.22, .35), (.62, 1), (.9, .85), (1.7, 0)])
    f0 = curve(n, [(0, 95), (.5, 340), (.75, 420), (1.7, 180)])
    x = np.zeros(n)
    for k, s in ((1, .75), (1.335, .95), (.503, 1.35)):  # three throats out of tune
        x += formants(raw_voice(n, rng, f0 * k, .07, .5, .5), [(curve(n, [(0, 380), (.7, 980), (d, 500)]) / s, 120, 1), (curve(n, [(0, 1100), (.7, 1750), (d, 1200)]) / s, 170, .9), (2900 / s, 280, .7), (4100 / s, 420, .4)])
    inh = breath_phase(rng, 1.0, True, 1, 1.1, .2, .4)
    x = drive(x / np.abs(x).max() * e, 3)
    put(x, 0, inh / np.abs(inh).max(), .35)
    return reverb(x, "corridor", .5)


@cue("Wit_Attack", "Effects", -9, peak=-1, status="placeholder")
def wit_attack(rng):
    d = 1.6
    n = secs(d)
    e = curve(n, [(0, 0), (.03, 1), (.5, .9), (1.0, .55), (1.6, 0)])
    f0 = curve(n, [(0, 520), (.12, 690), (.5, 560), (1.6, 210)])
    x = np.zeros(n)
    for k, s in ((1, .8), (1.41, .9), (.25, 1.5), (.51, 1.25)):
        x += formants(raw_voice(n, rng, f0 * k, .14, .6, .8), [(1050 / s, 160, 1), (1800 / s, 220, 1), (3000 / s, 320, .9), (4400 / s, 520, .6)])
    x = drive(x / np.abs(x).max() * e, 5)
    sub = lp(burst(.7, rng, 3, .45, [(25, -3), (50, 0), (140, -9), (500, -30)]), 200)
    put(x, 0, sub / np.abs(sub).max(), .5)
    for t in np.sort(rng.uniform(.02, .7, 8)):
        put(x, t, crack(rng, 1500), .2)
    return reverb(x, "corridor", .35)


@cue("Child_Laugh", "Effects", -23, peak=-3, status="placeholder")
def child_laugh(rng):
    x = np.zeros(secs(3.1))
    t = .05
    for k, (dur, f) in enumerate([(.13, 395), (.12, 430), (.12, 452), (.11, 440), (.12, 415), (.13, 390), (.15, 362), (.16, 335), (.20, 312)]):
        n = secs(dur + .07)
        e = curve(n, [(0, 0), (.018, 1), (dur * .7, .7), (dur + .05, 0)]) * (1 - .055 * k)
        f0 = f * curve(n, [(0, .95), (.03, 1.06), (dur, .90), (dur + .07, .86)])
        v = raw_voice(n, rng, f0, .02, 0, .22) * e
        h = shaped(16384, rng, [(400, -8), (2500, 0), (8000, -8)])[:n] * curve(n, [(0, 0), (.02, .5), (.05, .15), (dur, .1), (dur + .06, .4), (dur + .07, 0)])
        y = formants(v + .35 * h, [(720, 110, 1), (2050, 170, .6), (3500, 260, .35), (4900, 400, .2)])
        put(x, t, y, 1)
        t += dur + rng.uniform(.085, .115) + (.17 if k == 4 else 0)
    return lp(reverb(x / np.abs(x).max(), "corridor", .28), 6000, 1)


# ------------------------------------------------------------------ espeak-ng based material
@lru_cache(None)
def speak(text, speed=140, pitch=40, voice="tr", gap=2):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "v.wav"
        subprocess.run(["espeak-ng", "-v", voice, "-s", str(speed), "-p", str(pitch), "-g", str(gap), "-w", str(p), text], check=True)
        with wave.open(str(p)) as w:
            x, r = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768, w.getframerate()
    x = signal.resample_poly(x, SR, r)
    i = np.nonzero(np.abs(x) > .004)[0]
    x = x[i[0]:i[-1]]
    return x / np.abs(x).max()


def whisperize(x, rng, scale=1.0):
    """Keep the cepstral envelope, replace the source by noise. scale > 1 lowers the formants."""
    nper, hop = 1024, 256
    f, _, S = signal.stft(x, SR, nperseg=nper, noverlap=nper - hop)
    c = np.fft.irfft(np.log(np.abs(S) + 1e-5), axis=0)
    c[44:-44] = 0
    env = np.exp(np.fft.rfft(c, axis=0).real)
    env = np.stack([np.interp(f * scale, f, env[:, k]) for k in range(env.shape[1])], 1)
    env *= np.clip(f / 900, .08, 1.6)[:, None]  # whispers have little energy at low frequencies
    N = signal.stft(rng.standard_normal(x.size), SR, nperseg=nper, noverlap=nper - hop)[2][:, :env.shape[1]]
    y = signal.istft(N * env[:, :N.shape[1]], SR, nperseg=nper, noverlap=nper - hop)[1]
    return y / np.abs(y).max()


WHISPER = "Aras... Arkana bakma... Beni gördün... Kör noktadayım..."


@cue("Wit_Whisper", "Effects", -26, peak=-4, status="placeholder", text=WHISPER)
def wit_whisper(rng):
    a = whisperize(speak(WHISPER, 105, 25, gap=6), rng, 1.18)
    b = whisperize(speak(WHISPER, 118, 70, gap=4), rng, .85)
    x = np.zeros(max(a.size, b.size) + secs(.9))
    put(x, 0, a, 1)
    put(x, .11, b, .55)
    put(x, .4, a[::-1], .22)  # reversed layer keeps it from being plainly readable
    return reverb(x, "corridor", .4, tail=1.5)


def horn(x):
    """Re-entrant PA horn: narrow band with strong peaks, driven into breakup."""
    y = bp(x, 420, 3300, 3)
    y = y + .9 * resonate(y, [610, 1180, 1950, 2700], [90, 130, 190, 260], [.7, 1, .8, .5])
    y = drive(y / np.abs(y).max(), 4.5)
    return bp(y, 380, 3800, 2)


ANNOUNCE = "Aras, bu sefer de kaçacağını mı sanıyorsun?"


@cue("Vo_Announcement_Aras", "Dialogue", -17, peak=-1.5, status="placeholder", text=ANNOUNCE)
def vo_announce(rng):
    v = speak(ANNOUNCE, 112, 18, gap=5)
    v = v[(np.minimum(np.arange(secs(v.size / SR * 1.07)) / 1.07, v.size - 1)).astype(int)]  # tired tape: 7 % slower and lower
    n = v.size + secs(2.4)
    x = np.zeros(n)
    put(x, 1.35, v)
    wow = np.arange(n) + 26 * np.sin(2 * np.pi * .7 * tl(n)) + 5 * np.sin(2 * np.pi * 5.3 * tl(n))
    x = np.interp(wow, np.arange(n), x)
    x += .012 * shaped(n, rng, [(200, -6), (2000, 0), (8000, -8)]) + .02 * np.sin(2 * np.pi * 100 * tl(n)) + .012 * np.sin(2 * np.pi * 300 * tl(n))
    for f, t, d in ((587, .12, .5), (440, .52, .8)):  # two-tone chime, slightly flat
        put(x, t, modes([f * .985, f * 2.98], [d, d * .4], [.5, .12], d))
    g = curve(n, [(0, 0), (.02, 1), (n / SR - .06, 1), (n / SR, 0)])
    y = horn(x) * g
    y += .10 * tone_noise(n, rng, np.full(n, 1190.0), 3) * curve(n, [(0, 0), (.9, 0), (1.2, 1), (1.5, 0), (n / SR, 0)])  # onset of feedback
    put(y, 0, burst(.03, rng, .1, .01, [(300, 0), (3000, 0)]), .3)
    put(y, n / SR - .07, burst(.05, rng, .1, .02, [(300, 0), (3000, 0)]), .35)
    near = reverb(y, "corridor", .55)
    far = np.zeros(near.size + secs(.3))
    put(far, 0, near)
    put(far, .083, lp(near, 2100), .4)   # the next speakers down the corridor
    put(far, .171, lp(near, 1300), .22)
    return far


NEWS = ["Kuzeytepe ve çevresinde etkisini artıran fırtına nedeniyle dağ yolları ulaşıma kapatıldı.",
        "Karayolları ekipleri, sürücülerin zorunlu olmadıkça yola çıkmamasını istedi.",
        "Eski hastane yolunda heyelan tehlikesi sürüyor."]


@cue("Vo_RadioNews", "Dialogue", -20, peak=-2, status="placeholder", text=" ... ".join(NEWS))
def vo_news(rng):
    parts = [speak(s, 158, 42) for s in NEWS]
    n = sum(p.size for p in parts) + secs(3.6)
    x = np.zeros(n)
    t = .9
    for p in parts:
        put(x, t, p)
        t += p.size / SR + .75
    am = np.clip(lfo(n, rng, .55, -.15, 1.25), 0, 1) ** .7                                    # reception fades
    keep = np.ones(n)
    for a in rng.uniform(1.5, n / SR - 1.5, 7):                                              # short dropouts, never a whole phrase
        keep[secs(a):secs(a + rng.uniform(.06, .2))] = 0
    v = bp(drive(x, 2.5), 330, 3100, 3) * (.45 + .55 * am) * smooth(keep, 4)
    v = v / np.abs(v).max()
    st = shaped(n, rng, [(200, -20), (700, -3), (1800, 0), (3200, -5), (5500, -30)])
    x = v + st * (.018 + .06 * (1 - am)) + .16 * st * (1 - smooth(keep, 12))
    x += .05 * np.sin(phase(650 + 1500 * lfo(n, rng, .3, 0, 1), n)) * (1 - am)
    cr = drops(n, rng, 9, [burst(.02, rng, .05, .006, [(300, -4), (1800, 0), (4000, -10)]) for _ in range(5)], .8, loop=False)
    x += .12 * cr
    x *= curve(n, [(0, 0), (.25, 1), (n / SR - .5, 1), (n / SR, 0)])
    return bp(x + .5 * resonate(x, [360, 840], [120, 220], [1, .6]), 260, 4200, 2)           # small car loudspeaker


@cue("Vo_CallName", "Dialogue", -21, peak=-2, status="placeholder", text="Aras")
def vo_name(rng):
    v = speak("Aras", 88, 62)
    v = v / np.abs(v).max()
    w = whisperize(v, rng, 1.0)
    x = np.zeros(max(v.size, w.size) + secs(.1))
    put(x, 0, lp(v, 2600), .55)
    put(x, .012, w, .7)
    return reverb(x, "corridor", 1.0, dry=.45)
