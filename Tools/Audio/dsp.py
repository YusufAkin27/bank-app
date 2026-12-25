"""DSP building blocks for the BLIND SPOT sound generator (numpy/scipy only).

Loops are built circularly: noise is shaped in the FFT domain, events wrap around the buffer end and filters
and reverbs are applied by circular convolution. The seam is therefore an ordinary sample, not a crossfade.
"""
import numpy as np
from scipy import signal
from scipy.ndimage import minimum_filter1d

SR = 48000
C_AIR = 343.0


def secs(t):
    return int(round(t * SR))


def tl(n):
    return np.arange(n) / SR


def db(x):
    return 10.0 ** (np.asarray(x) / 20.0)


# ---------------------------------------------------------------- noise / control signals
def shaped(n, rng, curve):
    """Periodic Gaussian noise with a spectrum given as [(Hz, dB), ...], log-frequency interpolated. RMS = 1."""
    f = np.fft.rfftfreq(n, 1 / SR)
    fx, gx = np.array(curve, float).T
    g = np.interp(np.log10(np.maximum(f, 1.0)), np.log10(fx), gx, left=-90, right=-90)
    spec = (rng.standard_normal(f.size) + 1j * rng.standard_normal(f.size)) * db(g)
    spec[0] = 0
    x = np.fft.irfft(spec, n)
    return x / (np.sqrt(np.mean(x * x)) + 1e-12)


def lfo(n, rng, fmax, lo=0.0, hi=1.0, power=1.0):
    """Periodic smooth random curve between lo and hi, no faster than about fmax Hz."""
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = (rng.standard_normal(f.size) + 1j * rng.standard_normal(f.size)) * np.exp(-(f / fmax) ** 2)
    spec[0] = 0
    x = np.fft.irfft(spec, n)
    a, b = np.percentile(x, [2, 98])
    return lo + (hi - lo) * np.clip((x - a) / (b - a + 1e-15), 0, 1.15) ** power


def curve(n, pts):
    """Piecewise linear envelope from [(seconds, value), ...]."""
    p = np.array(pts, float)
    return np.interp(tl(n), p[:, 0], p[:, 1])


def smooth(x, ms):
    k = max(3, secs(ms / 1000))
    w = np.hanning(k + 2)[1:-1]
    return signal.fftconvolve(x, w / w.sum(), mode="same")


def phase(freq, n, wrap=False):
    """Integrated phase. With wrap the total is rounded to whole cycles so the oscillator loops."""
    fr = np.broadcast_to(np.asarray(freq, float), (n,))
    p = np.cumsum(fr) / SR
    if wrap:
        p = p * (max(1.0, np.round(p[-1])) / p[-1])
    return 2 * np.pi * p


def tone_noise(n, rng, freq, bw):
    """Narrow-band noise that follows a frequency curve (aeolian tones, whistles). Periodic if freq is."""
    f = np.fft.fftfreq(n, 1 / SR)
    z = np.fft.ifft((rng.standard_normal(n) + 1j * rng.standard_normal(n)) * np.exp(-(f / bw) ** 2))
    z /= np.sqrt(np.mean(np.abs(z) ** 2)) + 1e-12
    return np.real(z * np.exp(1j * phase(freq, n, wrap=True)))


# ---------------------------------------------------------------- filters
def filt(x, kind, fc, order=2, loop=False):
    s = signal.butter(order, np.asarray(fc) / (SR / 2), kind, output="sos")
    if not loop:
        return signal.sosfilt(s, x, axis=0)
    n = x.shape[0]
    _, h = signal.sosfreqz(s, worN=np.fft.rfftfreq(n, 1 / SR), fs=SR)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * (h if x.ndim == 1 else h[:, None]), n, axis=0)


def lp(x, fc, order=2, loop=False):
    return filt(x, "low", fc, order, loop)


def hp(x, fc, order=2, loop=False):
    return filt(x, "high", fc, order, loop)


def bp(x, lo, hi, order=2, loop=False):
    return filt(x, "band", [lo, hi], order, loop)


def resonate(x, freqs, bws, gains, loop=False):
    """Parallel two-pole resonators with unity gain at the centre: formants, ducts, horns."""
    n = x.shape[0]
    out = np.zeros(n)
    X = np.fft.rfft(x) if loop else None
    w = np.fft.rfftfreq(n, 1 / SR)
    for f, bw, g in zip(freqs, bws, gains):
        r = np.exp(-np.pi * bw / SR)
        a = [1, -2 * r * np.cos(2 * np.pi * f / SR), r * r]
        b = [(1 - r * r) / 2, 0, -(1 - r * r) / 2]
        if loop:
            _, h = signal.freqz(b, a, worN=w, fs=SR)
            out += g * np.fft.irfft(X * h, n)
        else:
            out += g * signal.lfilter(b, a, x)
    return out


def formants(src, tracks, block=256):
    """Time-varying parallel formants. tracks = [(freq, bandwidth, gain), ...], freq/gain scalar or curve."""
    n = src.size
    win, nfft = block * 2, 4096
    w = np.sin(np.pi * (np.arange(win) + 0.5) / win) ** 2
    f = np.fft.rfftfreq(nfft, 1 / SR)
    z = np.exp(-2j * np.pi * f / SR)
    pad = np.concatenate([np.zeros(block), src, np.zeros(win)])
    out = np.zeros(pad.size + nfft)
    for s in range(0, n + block, block):
        i = min(max(s - block // 2, 0), n - 1)
        h = np.zeros(f.size, complex)
        for fc, bw, g in tracks:
            c = fc[i] if np.ndim(fc) else fc
            gg = g[i] if np.ndim(g) else g
            r = np.exp(-np.pi * bw / SR)
            h += gg * (1 - r * r) / 2 * (1 - z * z) / (1 - 2 * r * np.cos(2 * np.pi * c / SR) * z + r * r * z * z)
        out[s:s + nfft] += np.fft.irfft(np.fft.rfft(pad[s:s + win] * w, nfft) * h, nfft)
    return out[block:block + n]


# ---------------------------------------------------------------- modal synthesis
BAR = np.array([1.0, 2.756, 5.404, 8.933, 13.345, 18.638])  # free-free bar


def plate(f0, count, aspect=1.4, rng=None, spread=0.02):
    """Mode frequencies of a simply supported rectangular plate, f ~ m^2 + (n/aspect)^2."""
    m, k = np.meshgrid(np.arange(1, 24), np.arange(1, 24))
    r = np.sort((m ** 2 + (k / aspect) ** 2).ravel())[:count]
    r = r / r[0]
    if rng is not None:
        r = r * (1 + spread * rng.standard_normal(count))
        r[0] = 1.0
    return f0 * r


def modes(freqs, t60, amps, dur, rng=None):
    """Impulse response of a modal bank. t60 and amps may be scalar or per mode."""
    n = secs(dur)
    t = tl(n)
    freqs = np.asarray(freqs, float)
    t60 = np.broadcast_to(np.asarray(t60, float), freqs.shape)
    amps = np.broadcast_to(np.asarray(amps, float), freqs.shape)
    out = np.zeros(n)
    for f, d, a in zip(freqs, t60, amps):
        if 20 < f < 20000:
            m = min(n, secs(d * 1.3) + 1)
            ph = 0.0 if rng is None else rng.uniform(0, 0.6)
            out[:m] += a * np.exp(-6.91 * t[:m] / d) * np.sin(2 * np.pi * f * t[:m] + ph)
    return out


def body(freqs, dur, rng, t60=0.4, damp=0.6, tilt=0.5):
    """Modal bank with frequency-dependent damping (t60 ~ f^-damp), gain tilt (~ f^-tilt) and random gains."""
    freqs = np.asarray(freqs, float)
    r = freqs / freqs[0]
    x = modes(freqs, t60 * r ** -damp, r ** -tilt * rng.uniform(0.4, 1.0, r.size), dur, rng)
    return hp(x, max(22.0, 0.5 * freqs[0]), 1)  # radiation falls off below the lowest mode


def pulse(ms, rng=None, noise=0.0):
    """Contact force pulse: raised cosine; shorter means harder contact."""
    k = max(3, secs(ms / 1000))
    w = np.hanning(k + 2)[1:-1]
    if noise and rng is not None:
        w = w * (1 + noise * rng.standard_normal(k))
    return w / np.sum(np.abs(w)) * 12


def strike(ir, ms, rng, noise=0.4):
    return signal.fftconvolve(ir, pulse(ms, rng, noise))[:ir.size]


def burst(dur, rng, attack_ms, t60, spec):
    """Noise burst with a decaying envelope."""
    n = secs(dur)
    t = tl(n)
    return shaped(max(n, 4096), rng, spec)[:n] * np.minimum(1.0, t / (attack_ms / 1000)) * np.exp(-6.91 * t / t60)


def bubble(f0, t60, rise=3.0):
    """Air bubble entrained by a water drop: a damped sine whose pitch rises (van den Doel 2005)."""
    n = secs(min(t60 * 1.2, 0.4))
    t = tl(n)
    return np.exp(-6.91 * t / t60) * np.minimum(1, t / 0.0006) * np.sin(2 * np.pi * f0 * (t + rise * t * t))


# ---------------------------------------------------------------- event placement
def put(buf, at, x, gain=1.0, loop=False):
    """Add x into buf at time `at` (seconds); wraps around when loop."""
    i, n = secs(at), buf.shape[0]
    if loop:
        np.add.at(buf, (i + np.arange(x.shape[0])) % n, x * gain)
    elif 0 <= i < n:
        m = min(n - i, x.shape[0])
        buf[i:i + m] += x[:m] * gain
    return buf


def cconv(x, h):
    """Circular convolution."""
    n = x.shape[0]
    if h.shape[0] > n:
        h = np.concatenate([h, np.zeros((-h.shape[0]) % n)]).reshape(-1, n).sum(0)
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(h, n), n)


def drops(n, rng, rate, snippets, sigma=0.8, channels=1, dens=None, loop=True):
    """Poisson process of events with log-normal strength, each exciting one of the snippets. Implemented as
    impulse trains convolved per snippet class, so tens of thousands of events stay cheap."""
    out = np.zeros((n, channels))
    total = rng.poisson(rate * n / SR)
    cls, pos = rng.integers(0, len(snippets), total), rng.integers(0, n, total)
    if dens is not None:
        keep = rng.random(total) < dens[pos] / (np.max(dens) + 1e-12)
        cls, pos = cls[keep], pos[keep]
    amp = np.exp(sigma * np.clip(rng.standard_normal(pos.size), -3, 2.2)) * rng.choice([-1, 1], pos.size)
    pan = rng.uniform(0, np.pi / 2, pos.size)
    for k, s in enumerate(snippets):
        m = cls == k
        for c in range(channels):
            tr = np.zeros(n)
            np.add.at(tr, pos[m], amp[m] * (1.0 if channels == 1 else np.cos(pan[m]) if c == 0 else np.sin(pan[m])))
            out[:, c] += cconv(tr, s) if loop else signal.fftconvolve(tr, s)[:n]
    return out[:, 0] if channels == 1 else out


def stick_slip(n, rng, rate, jitter=0.25, amp=None, skip=0.05):
    """Friction as a train of slip impulses at an instantaneous rate (Hz), with random timing and strength."""
    j = smooth(rng.standard_normal(n), 6)
    r = np.broadcast_to(np.asarray(rate, float), (n,)) * np.clip(1 + jitter * j / (j.std() + 1e-12), 0.2, 3)
    idx = np.nonzero(np.diff(np.floor(np.cumsum(np.maximum(r, 0)) / SR)) > 0)[0]
    out = np.zeros(n)
    a = np.clip(1 + 0.35 * rng.standard_normal(idx.size), 0.1, 2) * (rng.random(idx.size) > skip)
    out[idx] = a / np.sqrt(np.maximum(r[idx], 5) / 50)  # a faster sweep stores less energy per slip
    return out if amp is None else out * amp


# ---------------------------------------------------------------- reverb
ROOMS = {  # size in metres, T60 at low / high frequencies
    "small": ((3.2, 4.0, 2.7), (0.45, 0.30)),
    "ward": ((5.0, 6.5, 3.2), (1.1, 0.7)),
    "corridor": ((3.6, 32.0, 3.1), (2.4, 1.2)),
    "hall": ((14.0, 18.0, 7.0), (3.4, 1.5)),
    "outdoor": ((45.0, 60.0, 30.0), (1.6, 0.35)),
    "car": ((1.4, 2.2, 1.1), (0.10, 0.06)),
    "void": ((22.0, 31.0, 16.0), (7.5, 2.4)),
}
_ir_cache = {}


def fdn_ir(room, seed=11):
    """Stereo impulse response: image-source early reflections plus a 16-line feedback delay network."""
    if room in _ir_cache:
        return _ir_cache[room]
    rng = np.random.default_rng(seed)
    size, (t_lo, t_hi) = np.array(ROOMS[room][0]), ROOMS[room][1]
    n = secs(t_lo * 1.15 + 0.05)
    early = np.zeros((n, 2))
    src, rec = size * [0.37, 0.31, 0.45], size * [0.55, 0.62, 0.55]
    d0 = np.linalg.norm(src - rec)
    absorb = np.exp(-6.91 * np.min(size) / C_AIR / t_lo) * 0.93
    for ix in range(-3, 4):
        for iy in range(-3, 4):
            for iz in range(-2, 3):
                k = np.array([ix, iy, iz])
                if k.any():
                    img = np.where(k % 2 == 0, src + k * size, (k + 1) * size - src)
                    order = np.abs(k).sum()
                    for c, off in enumerate((-0.09, 0.09)):
                        d = np.linalg.norm(img - rec - [off, 0, 0])
                        i = secs(max(0, d - d0) / C_AIR)
                        if i < min(n, secs(0.12)):
                            early[i, c] += absorb ** order * 0.6 / max(d / d0, 1) * (-1) ** order
    # Late part, processed in blocks no longer than the shortest delay so the feedback loop vectorises.
    mfp = 4 * np.prod(size) / (2 * (size[0] * size[1] + size[0] * size[2] + size[1] * size[2]))
    base = np.clip(mfp / C_AIR, 0.006, 0.075)
    lens = np.unique((base * SR * np.linspace(0.62, 1.9, 16) + rng.integers(0, 60, 16)).astype(int) | 1)
    k = lens.size
    H = (np.eye(k) - 2.0 / k)[rng.permutation(k)]
    g_lo, g_hi = 10 ** (-3 * lens / SR / t_lo), 10 ** (-3 * lens / SR / t_hi)
    a1 = (g_lo - g_hi) / (g_lo + g_hi)  # one-pole damping: DC gain g_lo, Nyquist gain g_hi
    b0 = g_lo * (1 - a1)
    B = int(lens.min())
    lines = np.zeros((k, n + lens.max() + B))
    lines[:, 0] = rng.choice([-1.0, 1.0], k)
    zi = np.zeros((k, 1))
    taps = rng.choice([-1.0, 1.0], (2, k)) / np.sqrt(k)
    late = np.zeros((n, 2))
    for s in range(0, n, B):
        rd = np.zeros((k, B))
        for j in range(k):
            i0 = s - lens[j]
            if i0 + B > 0:
                rd[j, max(-i0, 0):] = lines[j, max(i0, 0):i0 + B]
            rd[j], zi[j] = signal.lfilter([b0[j]], [1, -a1[j]], rd[j], zi=zi[j])
        lines[:, s:s + B] += H @ rd
        late[s:s + B] += (taps @ rd).T[:n - s]
    late *= 0.8 / np.sqrt(np.sum(late ** 2) / 2)
    out = (early * 0.6 / (np.sqrt(np.sum(early ** 2) / 2) + 1e-9) + late) * np.minimum(1.0, (n - np.arange(n)) / secs(0.05))[:, None]
    out = lp(out, 11000, 1)
    _ir_cache[room] = out / np.sqrt(np.sum(out ** 2) / 2)
    return _ir_cache[room]


def reverb(x, room, wet=0.3, stereo=False, loop=False, tail=None, dry=1.0):
    """Convolve with a room. Mono in gives mono or stereo out. Non-loops get longer by the tail."""
    ir = fdn_ir(room)
    stereo = stereo or x.ndim == 2
    ch = [x[:, 0], x[:, 1]] if x.ndim == 2 else [x, x]
    outs = []
    for c in range(2 if stereo else 1):
        if loop:
            outs.append(dry * ch[c] + wet * cconv(ch[c], ir[:, c]))
        else:
            w = wet * signal.fftconvolve(ch[c], ir[:, c])
            y = w[:ch[c].size + (secs(tail) if tail else ir.shape[0])]
            y[:ch[c].size] += dry * ch[c]
            outs.append(y)
    return np.stack(outs, 1) if stereo else outs[0]


def widen(x, rng, amount=0.5, loop=False):
    """Decorrelated stereo from mono with a short velvet-noise FIR per channel."""
    out = []
    for _ in range(2):
        h = np.zeros(secs(0.018))
        i = rng.integers(1, h.size, 40)
        h[i] = rng.choice([-1, 1], 40) * amount / np.sqrt(40) * np.exp(-3 * i / h.size) * 1.6
        h[0] = 1 - amount * 0.6
        out.append(cconv(x, h) if loop else signal.fftconvolve(x, h)[:x.size])
    return np.stack(out, 1)


def drive(x, amt):
    """Soft saturation with unity small-signal gain."""
    return np.tanh(x * amt) / amt


# ---------------------------------------------------------------- measurement and mastering
def loudness(x):
    """ITU-R BS.1770-4: (integrated gated LUFS, max momentary LUFS). Mono counts as played by both speakers."""
    x = x[:, None] if x.ndim == 1 else x
    if x.shape[0] < secs(0.4):
        x = np.concatenate([x, np.zeros((secs(0.4) - x.shape[0], x.shape[1]))])
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    y = signal.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y, axis=0) ** 2
    c = np.concatenate([np.zeros((1, y.shape[1])), np.cumsum(y, 0)])
    w = secs(0.4)
    i = np.arange(0, y.shape[0] - w + 1, secs(0.1))
    p = ((c[i + w] - c[i]) / w).sum(1) * (2 if x.shape[1] == 1 else 1) + 1e-15
    l = -0.691 + 10 * np.log10(p)
    g = p[l > -70]
    if g.size == 0:
        return -120.0, float(l.max())
    g = p[l > max(-0.691 + 10 * np.log10(g.mean()) - 10, -70)]
    return float(-0.691 + 10 * np.log10(g.mean())), float(l.max())


def true_peak(x):
    return float(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max())


def limit(x, ceiling, loop=False):
    """Look-ahead limiter: 3 ms attack, about 80 ms release, channels linked."""
    a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    need = np.minimum(1, ceiling / np.maximum(a, 1e-9))
    pad = secs(0.3)
    g = np.log(minimum_filter1d(np.pad(need, pad, mode="wrap" if loop else "edge"), 2 * secs(0.003) + 1))
    b = 32
    m = g.size // b
    blk = g[:m * b].reshape(m, b).min(1)
    r, s, st = np.exp(-b / (0.08 * SR)), 0.0, np.empty(m)
    for i in range(m):
        s = min(blk[i], s * r)
        st[i] = s
    st = minimum_filter1d(st, 3)
    g = np.exp(smooth(np.interp(np.arange(g.size), np.arange(m) * b + b / 2, st), 3))[pad:-pad]
    g = np.minimum(g, 1.0)
    return x * (g if x.ndim == 1 else g[:, None])


def master(x, loop, lufs, ceiling_db=-1.5):
    """Remove DC, trim, hit the loudness target (integrated for loops, momentary for one-shots), limit true peak."""
    x = np.asarray(x, float)
    assert np.isfinite(x).all(), "non-finite samples"
    if loop:
        x = hp(x, 18, 2, loop=True)
    else:
        x = hp(np.concatenate([np.zeros((secs(0.002),) + x.shape[1:]), x]), 18, 2)
        env = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
        x = x[:min(x.shape[0], np.nonzero(env > env.max() * db(-66))[0][-1] + secs(0.04))]
        w = np.ones(x.shape[0])
        k = min(secs(0.05), w.size // 6)
        w[-k:] = np.cos(np.linspace(0, np.pi / 2, k)) ** 2
        w[:secs(0.0015)] = np.linspace(0, 1, secs(0.0015))
        w = w if x.ndim == 1 else w[:, None]
        x = x * w
        x = x - x.mean(0) * w / w.mean()
    integ, mom = loudness(x)
    x = x * db(lufs - (integ if loop else mom))
    c = float(db(ceiling_db))
    if true_peak(x) > c:
        x = limit(x, c * 0.94, loop)
        if not loop:
            x = x - x.mean(0) * w / w.mean()
        x = x * min(1.0, c / true_peak(x))
    return x
