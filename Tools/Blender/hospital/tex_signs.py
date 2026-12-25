"""Signs, printed matter, screens, glass, sky and other unique sheets. Liberation fonts (SIL OFL 1.1).
Usage: tex_signs.py [names] [--force]"""
import sys
from texcore import *

REG = {}


def tex(f):
    REG[f.__name__] = f
    return f


def canvas(w, h, bg=255):
    im = Image.new("L", (w, h), bg)
    return im, ImageDraw.Draw(im)


def text(d, xy, s, f, fill=0, anchor="mm", sp=0):
    if sp:
        L = sum(d.textlength(c, font=f) + sp for c in s) - sp
        x = xy[0] - (L / 2 if anchor[0] == "m" else 0)
        for c in s:
            d.text((x, xy[1]), c, font=f, fill=fill, anchor="l" + anchor[1])
            x += d.textlength(c, font=f) + sp
    else:
        d.text(xy, s, font=f, fill=fill, anchor=anchor)


def plate(name, ink, bg="#b3a98c", fg="#1b1a18", rust=.28, px=2000, rough=.34, seed=""):
    """Enamelled metal plate: ink = L image (0 = paint). Chipped edges, rust, wear through the print."""
    S = (ink.size[1], ink.size[0])
    n = lambda s, **k: fbm(S, name + seed + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=6), n("m", lo=4, hi=70, beta=1.5), n("f", lo=50, beta=.8)
    y, x = np.mgrid[0:S[0], 0:S[1]]
    e = np.minimum(np.minimum(x, S[1] - 1 - x), np.minimum(y, S[0] - 1 - y)) / px
    f = lowf * .3 + mid * .5 + fine * .2 + .42 * np.exp(-e / .0035)
    p = 1 - ss(f - (1 - rust), -.01, .01)
    col = lerp(srgb(bg), srgb(bg) * .72, np.clip(lowf * .6 + mid * .4, 0, 1)) * (.94 + .1 * fine)[..., None]
    k = 1 - np.asarray(ink, "f4") / 255
    k = k * (1 - ss(mid * .5 + fine * .5, .62, .72) * .75)
    col = lerp(col, srgb(fg), k * .93)
    rc = lerp(srgb("#6b3d20"), srgb("#2f1d13"), fine)
    halo = np.clip(blur(1 - p, 5) * 1.6, 0, 1)
    col = lerp(col, srgb("#6f4a28"), halo * .5)
    run = drips((1 - p) * (fine > .5), 40, .8) * 1.6
    col = lerp(col, srgb("#6f4a28"), np.clip(run, 0, .6) * p)
    col = lerp(rc, col, p)
    save_bc("T_" + name, col)
    save_n("T_" + name, p * .15 + (fine - .5) * (1 - p) * .3 + k * .02 + (lowf - .5) * .6, px, 1)
    save_orm("T_" + name, np.ones(S, "f4"), np.clip(rough + (1 - p) * .45 + mid * .15, .1, 1))


@tex
def Hos_SignRoom207():
    im, d = canvas(512, 384)
    text(d, (256, 186), "207", font(FONT, 208), sp=8)
    plate("Hos_SignRoom207", im, px=2560, rust=.30)


ROOMS = ["201", "202", "203", "204", "205", "206", "207", "208", "209", "210", "211", "212", "KİLER", "PERSONEL", "ELEKTRİK", "GÜVENLİK"]


@tex
def Hos_SignRooms():
    """4 x 4 atlas of small lintel plates."""
    im, d = canvas(1024, 768)
    for i, r in enumerate(ROOMS):
        x, y = (i % 4) * 256, (i // 4) * 192
        text(d, (x + 128, y + 94), r, font(FONT, 92 if len(r) == 3 else 42 if len(r) > 5 else 60), sp=3)
        d.rectangle([x + 12, y + 12, x + 243, y + 179], outline=60, width=3)
        d.rectangle([x, y, x + 255, y + 191], outline=150, width=2)
    plate("Hos_SignRooms", im, px=1700, rust=.25)


@tex
def Hos_GlassWet():
    """1 m of dirty window glass with rain beads and runs. BC alpha = film opacity."""
    S, px, N = (1024, 1024), 1024, "Hos_GlassWet"
    n = lambda s, **k: fbm(S, N + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=6), n("m", lo=4, hi=70), n("f", lo=60, beta=.6)
    r = rng(N)
    H = np.zeros(S, "f4")
    for k, (cnt, rad) in enumerate(((5200, 1.3), (1500, 2.4), (330, 4.2))):
        im = Image.new("L", (1024, 1024), 0)
        d = ImageDraw.Draw(im)
        for _ in range(cnt):
            x, y, q = r.random() * 1024, r.random() * 1024, rad * (.7 + .7 * r.random())
            d.ellipse([x - q, y - q * 1.25, x + q, y + q * 1.25], fill=255)
        H = np.maximum(H, ndi.gaussian_filter(np.asarray(im, "f4") / 255, rad * .45, mode="wrap") * (.4 + .3 * k))
    im = Image.new("L", (1024, 1024), 0)
    d = ImageDraw.Draw(im)
    for _ in range(46):
        x, y, L = r.random() * 1024, r.random() * 1024, 120 + r.exponential(300)
        pts = [(x, y)]
        while L > 0:
            s = 8 + r.random() * 26
            x += r.normal() * 1.8
            y += s
            L -= s
            pts.append((x, y))
        for oy in (0, -1024):
            d.line([(a, b + oy) for a, b in pts], fill=int(110 + 120 * r.random()), width=int(2 + r.random() * 2.4))
            a, b = pts[-1]
            d.ellipse([a - 3.4, b + oy - 4, a + 3.4, b + oy + 5], fill=255)
    runs = ndi.gaussian_filter(np.asarray(im, "f4") / 255, 1.0, mode="wrap")
    W_ = np.clip(np.maximum(H, runs), 0, 1)
    dirt = ss(lowf * .5 + mid * .5, .35, .9)
    al = np.clip(.035 + dirt * .10 + W_ * .10, 0, 1)
    save_bc("T_" + N, lerp(srgb("#5c5a50"), srgb("#8b98a3"), W_), al)
    save_n("T_" + N, W_ * .9 + (mid - .5) * .05, px, 1.4)
    save_orm("T_" + N, np.ones(S, "f4"), np.clip(.07 + dirt * .25, .03, 1) * (1 - W_ * .8))
    save_e("T_" + N, W_[..., None] * srgb("#7f97b5") * (.35 + .65 * fine)[..., None])


@tex
def Hos_GlassWired():
    """0.25 m obscured wired glass; diamond mesh."""
    S, px, N = (512, 512), 2048, "Hos_GlassWired"
    y, x = np.mgrid[0:512, 0:512].astype("f4")
    n = lambda s, **k: fbm(S, N + s, **k)
    m = n("m", lo=10, hi=60, beta=1)
    T = 512 / 10
    u, v = (x + y + (m - .5) * 3) % T, (x - y + (m - .5) * 3) % T
    w = 1 - ss(np.minimum(np.minimum(u, T - u), np.minimum(v, T - v)), .9, 2.2)
    dirt = ss(n("d", lo=1, hi=30), .3, .9)
    save_bc("T_" + N, lerp(lerp(srgb("#a49a7c"), srgb("#6e6348"), dirt), srgb("#25221d"), w), np.clip(.42 + dirt * .2 + w, 0, 1))
    save_n("T_" + N, (m - .5) * 1.5 + w * .3, px, 1)
    save_orm("T_" + N, np.ones(S, "f4"), .30 + dirt * .3)


@tex
def Hos_NightSky():
    """Night sky matte for windows: broken cloud lit from behind the moon. 2:1 sheet, moon at u=.5, v=.62."""
    h, w, N = 1024, 2048, "Hos_NightSky"
    n = lambda s, **k: fbm((h, w), N + s, ay=2, **k)
    y, x = np.mgrid[0:h, 0:w].astype("f4")
    X, Y = (x - w * .5) / h, (y - h * .38) / h
    r = np.hypot(X, Y)
    c = n("a", lo=1, hi=14, ax=2.2, beta=1.7) * .62 + n("b", lo=8, hi=200, ax=1.8, beta=1.5) * .38
    cl = ss(c, .34, .74)
    glow = np.exp(-r / .07) * .34 + np.exp(-r / .30) * .20
    edge = np.exp(-((c - .45) / .10) ** 2)
    L = .030 + cl * .045 + glow * (.28 + .75 * edge) * (1 - cl * .45)
    L = L * (1 - .55 * ss(y / h, .45, 1.0))
    col = L[..., None] * lerp(srgb("#5d80b4"), srgb("#b9cbe2"), np.clip(glow * 2, 0, 1)) * .55
    R = .024
    m = 1 - ss(r, R - .0012, R + .0012)
    mare = fbm((h, w), N + "mm", lo=20, hi=110, ay=2, beta=1.6)
    col = lerp(col, srgb("#eef1ee") * (.72 + .28 * ss(mare, .35, .7))[..., None], m * (1 - .10 * cl))
    save_e("T_" + N, np.clip(col, 0, 1))


@tex
def Hos_RainCard():
    """Falling rain card, alpha streaks."""
    S, N = (1024, 1024), "Hos_RainCard"
    r = rng(N)
    im = Image.new("L", S, 0)
    d = ImageDraw.Draw(im)
    for _ in range(620):
        x, y, L, a = r.random() * 1024, r.random() * 1024, 40 + r.random() * 120, int(50 + 180 * r.random() ** 2)
        for oy in (0, -1024):
            d.line([(x, y + oy), (x - L * .03, y + L + oy)], fill=a, width=1 if r.random() < .8 else 2)
    a = ndi.gaussian_filter1d(np.asarray(im, "f4") / 255, 5, axis=0, mode="wrap")
    save_bc("T_" + N, np.broadcast_to(srgb("#a9bfd8"), (*S, 3)), a)


def handwriting(d, box, lines, seed, size=20, fill=90):
    """Illegible cursive scribble, line by line (background papers only)."""
    r = rng(seed)
    x0, y0, x1, y1 = box
    for i in range(lines):
        y = y0 + (y1 - y0) * (i + .7) / lines
        x = x0 + r.random() * 6
        end = x1 - r.random() * (x1 - x0) * (.5 if r.random() < .25 else .12)
        while x < end:
            wl = size * (1 + 2.6 * r.random())
            pts, xx = [], x
            while xx < min(x + wl, end):
                pts.append((xx, y - abs(r.normal()) * size * .28 + size * .1 * r.random()))
                xx += size * .16
            if len(pts) > 1:
                d.line(pts, fill=int(fill + 50 * r.random()), width=2)
            x += wl + size * .45


def aged(name, ink, base="#b8aa86", px=2400, seed="", fgcol="#262420", alpha=None, stain=.6, torn=False, colorink=None):
    S = (ink.size[1], ink.size[0])
    n = lambda s, **k: fbm(S, name + seed + s, **k)
    lowf, mid, fine = n("l", lo=1, hi=5), n("m", lo=4, hi=80, beta=1.5), n("f", lo=70, beta=.4)
    y, x = np.mgrid[0:S[0], 0:S[1]]
    e = np.minimum(np.minimum(x, S[1] - 1 - x), np.minimum(y, S[0] - 1 - y)) / px
    col = lerp(srgb(base), srgb(base) * np.array([.72, .64, .52], "f4"), np.clip(lowf * .5 + mid * .4 + np.exp(-e / .01) * .5, 0, 1)) * (.95 + .1 * fine)[..., None]
    t = lowf * .6 + mid * .4
    col = lerp(col, srgb("#6b4d2a"), (ss(t, .58, .74) * .35 + np.exp(-((t - .60) / .010) ** 2) * .35) * stain)
    k = 1 - np.asarray(ink, "f4") / 255
    col = lerp(col, srgb(fgcol), k * (.80 + .15 * mid))
    if colorink is not None:
        ci, ca = colorink
        col = lerp(col, ci, ca)
    if torn:
        alpha = ss(e - (mid - .35) * .010, .0, .0006)
    save_bc("T_" + name, col, alpha)
    save_n("T_" + name, (lowf - .5) * 2.5 + (mid - .5) * .5 + fine * .03, px, .7)
    save_orm("T_" + name, np.ones(S, "f4"), np.clip(.80 + (fine - .5) * .1, 0, 1))


def emblem(d, cx, cy, r, fill=0, w=6):
    """Original KUZEYTEPE mark: a ring, three pines and a hill line. Not a state or Red Crescent emblem."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fill, width=w)
    d.arc([cx - r * 1.1, cy + r * .25, cx + r * 1.1, cy + r * 1.7], 215, 325, fill=fill, width=w)
    for dx, s in ((-.42, .62), (0, 1), (.42, .62)):
        x, b, h = cx + dx * r, cy + r * .42, r * .95 * s
        d.polygon([(x, b - h), (x - h * .30, b), (x + h * .30, b)], fill=fill)


@tex
def Prop_Notices():
    """4 x 2 atlas of old notices for boards and walls."""
    W_, H_ = 2048, 1448
    im, d = canvas(W_, H_)
    c, r = W_ // 4, H_ // 2
    heads = [("NÖBET LİSTESİ", 1), ("DUYURU", 0), ("ZİYARET SAATLERİ", 2), ("YANGIN TALİMATI", 0), ("İLAÇ ÇİZELGESİ", 1), ("SESSİZ OLUNUZ", 3), ("VARDİYA DEĞİŞİMİ", 1), ("HASTA HAKLARI", 0)]
    for i, (hd, kind) in enumerate(heads):
        x, y = (i % 4) * c, (i // 4) * r
        emblem(d, x + 60, y + 64, 26, 40, 3)
        text(d, (x + c / 2 + 26, y + 52), "KUZEYTEPE", font(FONT, 26), 40)
        text(d, (x + c / 2 + 26, y + 80), "NÖROLOJİK ARAŞTIRMA HASTANESİ", font(FONT_R, 15), 60)
        text(d, (x + c / 2, y + 132), hd, font(FONT, 34 if len(hd) < 14 else 28), 15)
        bx = (x + 44, y + 170, x + c - 44, y + r - 60)
        if kind == 1:
            for k in range(13):
                yy = bx[1] + (bx[3] - bx[1]) * k / 12
                d.line([(bx[0], yy), (bx[2], yy)], fill=110, width=2)
            for k in (0, .16, .55, .78, 1):
                xx = bx[0] + (bx[2] - bx[0]) * k
                d.line([(xx, bx[1]), (xx, bx[3])], fill=110, width=2)
            handwriting(d, (bx[0] + 78, bx[1] + 34, bx[2] - 8, bx[3]), 11, hd, 16, 70)
        elif kind == 2:
            for k, s in enumerate(("Hafta içi   14.00 - 16.00", "Cumartesi   13.00 - 17.00", "Pazar        13.00 - 17.00", "", "Yoğun bakım katına", "ziyaretçi alınmaz.", "", "1998 / Başhekimlik")):
                text(d, (x + c / 2, bx[1] + 40 + k * 50), s, font(FONT_S, 27), 40)
        elif kind == 3:
            text(d, (x + c / 2, y + r * .55), "!", font(FONT, 240), 20)
        else:
            rr = rng(hd)
            for k in range(17):
                yy = bx[1] + 12 + k * 26
                d.line([(bx[0], yy), (bx[2] - (rr.random() ** 2) * 180, yy)], fill=120, width=5)
        d.rectangle([x, y, x + c - 1, y + r - 1], outline=200, width=2)
    aged("Prop_Notices", im, px=2440)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    for k, f in REG.items():
        if a and k not in a:
            continue
        if not a and "--force" not in sys.argv and (os.path.exists(os.path.join(TEX, f"T_{k}_BC.png")) or os.path.exists(os.path.join(TEX, f"T_{k}_E.png"))):
            continue
        print(k)
        f()
