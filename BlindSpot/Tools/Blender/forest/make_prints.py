"""Printed / written atlases (PIL): instrument cluster + radio + plates, signs, papers, windshield rain film. All designs original."""
import math
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from tex_core import *

F = "/usr/share/fonts/truetype/"
SANS, BOLD, NARROW, MONO, SERIF = (F + "liberation/LiberationSans-Regular.ttf", F + "liberation/LiberationSans-Bold.ttf", F + "liberation/LiberationSansNarrow-Bold.ttf",
                                   F + "liberation/LiberationMono-Bold.ttf", F + "liberation/LiberationSerif-Italic.ttf")


def font(p, s):
    try:
        return ImageFont.truetype(p, s)
    except OSError:
        return ImageFont.truetype(BOLD, s)


def text(d, xy, s, f, fill, anchor="mm", spacing=0, fit=0):
    while fit and d.textlength(s, font=f) + spacing * (len(s) - 1) > fit:
        f = font(f.path, f.size - 3)
    if not spacing:
        d.text(xy, s, font=f, fill=fill, anchor=anchor); return
    w = sum(d.textlength(c, font=f) + spacing for c in s) - spacing; x = xy[0] - w / 2
    for c in s:
        d.text((x, xy[1]), c, font=f, fill=fill, anchor="lm"); x += d.textlength(c, font=f) + spacing


def emblem(d, c, r, col, w=None):
    """Fictional hospital emblem: ring, twin peaks, branching nerve."""
    x, y = c; w = w or max(2, int(r * .09)); d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=w)
    d.line([(x - r * .72, y + r * .38), (x - r * .28, y - r * .22), (x, y + r * .12), (x + r * .30, y - r * .40), (x + r * .74, y + r * .38)], fill=col, width=w, joint="curve")
    d.line([(x, y + r * .80), (x, y + r * .12)], fill=col, width=w)
    for a in (-1, 1):
        d.line([(x, y + r * .55), (x + a * r * .30, y + r * .50)], fill=col, width=max(1, w * 2 // 3)); d.ellipse([x + a * r * .30 - w, y + r * .50 - w, x + a * r * .30 + w, y + r * .50 + w], fill=col)


def arr(im):
    return np.asarray(im.convert("RGBA")).astype(np.float32) / 255


def cluster():
    """2048x1024. top 0..512: cluster 0..1400, radio 1400..2048 (y 0..300). bottom: plate, ambulance lettering, emblem (alpha cut-outs)."""
    B = Image.new("RGBA", (2048, 1024), (14, 13, 12, 255)); E = Image.new("RGB", (2048, 1024), (0, 0, 0)); b, e = ImageDraw.Draw(B), ImageDraw.Draw(E); AM = (255, 150, 52)
    b.rectangle([0, 0, 1400, 512], fill=(17, 15, 14, 255))
    for x0, x1 in ((40, 380), (410, 1010), (1040, 1360)):
        b.rounded_rectangle([x0, 26, x1, 486], 18, fill=(24, 19, 15, 255), outline=(52, 44, 36, 255), width=4)

    def tick(c, r0, r1, a, w, col=AM):
        t = math.radians(a); p = [(c[0] + r * math.cos(t), c[1] - r * math.sin(t)) for r in (r0, r1)]
        for q in (b, e):
            q.line(p, fill=col, width=w)

    def lab(p, s, f, col=AM):
        for q in (b, e):
            q.text(p, s, font=f, fill=col, anchor="mm")
    c = (710, 352)
    for k in range(0, 37):
        a = 180 - k * 5; tick(c, 236 if k % 4 else 222, 252, a, 5 if k % 4 == 0 else 3)
        if k % 4 == 0:
            v = k * 5; t = math.radians(a); lab((c[0] + 190 * math.cos(t), c[1] - 190 * math.sin(t) + (4 if v in (0, 180) else 0)), str(v), font(BOLD, 40))
    lab((710, 250), "km/h", font(BOLD, 28))
    b.rectangle([610, 412, 812, 460], fill=(6, 6, 6, 255), outline=(60, 52, 44, 255), width=3)
    for i, ch in enumerate("142763"):
        x = 628 + i * 33; b.rectangle([x - 13, 416, x + 15, 456], fill=(11, 10, 10, 255)); lab((x + 1, 437), ch, font(MONO, 38), (235, 170, 100))
    for cx, l, r, ic in ((210, "E", "F", "fuel"), (1200, "C", "H", "temp")):
        c2 = (cx, 330)
        for k in range(7):
            red = (ic == "fuel" and k == 0) or (ic == "temp" and k == 6); tick(c2, 122, 146 if k % 3 == 0 else 138, 150 - k * 20, 5, (255, 40, 16) if red else AM)
        for q in (b, e):
            q.arc([cx - 148, 182, cx + 148, 478], 210, 330, fill=AM, width=4)
        lab((cx - 118, 318), l, font(BOLD, 44)); lab((cx + 118, 318), r, font(BOLD, 44))
        for q in (b, e):
            if ic == "fuel":
                q.rectangle([cx - 22, 372, cx + 10, 430], outline=AM, width=5); q.rectangle([cx - 14, 380, cx + 2, 396], fill=AM); q.line([(cx + 10, 392), (cx + 24, 400), (cx + 24, 422)], fill=AM, width=4)
            else:
                q.line([(cx, 368), (cx, 412)], fill=AM, width=7); q.ellipse([cx - 9, 404, cx + 9, 422], fill=AM); q.line([(cx, 376), (cx + 14, 376)], fill=AM, width=4); q.line([(cx, 390), (cx + 14, 390)], fill=AM, width=4)
                q.line([(cx - 30, 436), (cx - 15, 430), (cx, 436), (cx + 15, 430), (cx + 30, 436)], fill=AM, width=4)
    # radio cassette
    b.rectangle([1400, 0, 2048, 300], fill=(20, 19, 18, 255)); b.rounded_rectangle([1412, 12, 2036, 288], 8, outline=(48, 45, 40, 255), width=4)
    b.rectangle([1560, 40, 1900, 120], fill=(7, 7, 7, 255), outline=(62, 58, 52, 255), width=3); b.rectangle([1590, 62, 1870, 98], fill=(16, 15, 14, 255))
    b.rectangle([1560, 140, 1900, 200], fill=(26, 17, 9, 255), outline=(62, 58, 52, 255), width=3); e.rectangle([1563, 143, 1897, 197], fill=(60, 26, 6))
    for i, v in enumerate(("88", "92", "96", "100", "104", "108")):
        x = 1590 + i * 56; lab((x, 158), v, font(BOLD, 22), (255, 170, 80)); [q.line([(x, 174), (x, 192)], fill=(255, 170, 80), width=2) for q in (b, e)]
    for q in (b, e):
        q.line([(1748, 143), (1748, 197)], fill=(255, 40, 16), width=4)
    for i in range(6):
        x = 1562 + i * 57; b.rounded_rectangle([x, 218, x + 48, 262], 4, fill=(38, 36, 33, 255), outline=(70, 66, 58, 255), width=2); b.text((x + 24, 240), str(i + 1), font=font(BOLD, 20), fill=(170, 160, 140, 255), anchor="mm")
    b.text((1968, 70), "STEREO", font=font(BOLD, 20), fill=(150, 142, 124, 255), anchor="mm"); b.text((1480, 262), "VOL", font=font(BOLD, 18), fill=(150, 142, 124, 255), anchor="mm"); b.text((1968, 262), "AM/FM", font=font(BOLD, 18), fill=(150, 142, 124, 255), anchor="mm")
    # plate (letters Q/X are never issued in Turkey: cannot match a real vehicle)
    b.rectangle([0, 512, 2048, 1024], fill=(0, 0, 0, 0)); b.rounded_rectangle([20, 540, 620, 676], 10, fill=(212, 208, 192, 255), outline=(18, 18, 18, 255), width=7); text(b, (345, 610), "61 XQ 207", font(BOLD, 100), (16, 16, 16, 255), spacing=4)
    b.rectangle([28, 548, 70, 668], fill=(30, 52, 120, 255))
    red = (150, 26, 18, 255); text(b, (420, 800), "AMBULANS", font(BOLD, 130), red, spacing=10); m = Image.new("RGBA", (800, 170), (0, 0, 0, 0)); text(ImageDraw.Draw(m), (400, 85), "AMBULANS", font(BOLD, 130), red, spacing=10)
    B.paste(m.transpose(Image.FLIP_LEFT_RIGHT), (20, 860)); emblem(b, (1100, 770), 200, red, 26); text(b, (1650, 640), "KUZEYTEPE", font(BOLD, 100), (24, 40, 60, 255), spacing=4); text(b, (1650, 745), "HASTANESİ", font(BOLD, 100), (24, 40, 60, 255), spacing=4); text(b, (1650, 850), "TEL: 207", font(BOLD, 60), (24, 40, 60, 255))
    a = arr(B); n = fbm((1024, 2048), 5, 1.4, 8); wear = ss(.60, .68, n); a[512:, :, 3] *= (1 - wear[512:] * .85); a[..., :3] *= (.85 + .3 * fbm((1024, 2048), 6, 1.8, 3))[..., None]
    save("T_Veh_Cluster", a[..., :3], alpha=a[..., 3], e=np.asarray(E.filter(ImageFilter.GaussianBlur(.8))).astype(np.float32) / 255)


def rain():
    """Windshield film, UV 0..1 over the glass (v up). Wiper arcs are clean, everything else beaded, streaks run down."""
    S = 1024; y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S; X = (x - .5) * 1.42; Y = (1 - y) * .72                 # metres on the glass
    clean = np.zeros((S, S), np.float32); arc = np.zeros((S, S), np.float32)
    for px in WIPER_PX:
        r = np.hypot(X - px, Y + .03); a = np.degrees(np.arctan2(Y + .03, X - px)); q = ss(.17, .19, r) * ss(.545, .53, r) * ss(4, 8, a) * ss(150, 146, a); clean = np.maximum(clean, q)
        arc = np.maximum(arc, np.exp(-((r - .545) / .006) ** 2) * ss(4, 12, a) * ss(152, 140, a))
    H = np.zeros((S, S), np.float32); rng = np.random.default_rng(4)

    def drops(n, r0, r1, keep_clean, el):
        for _ in range(n):
            cx, cy = rng.integers(S, size=2); r = r0 * (r1 / r0) ** (rng.random() ** 2.2)
            if clean[cy, cx] > .5 and rng.random() > keep_clean:
                continue
            k = int(r * 1.6) + 2; yy, xx = np.mgrid[-k:k + 1, -k:k + 1].astype(np.float32); ry = r * rng.uniform(1, el); w = 1 + .25 * yy / ry; q = np.clip(1 - (xx * w / r) ** 2 - (yy / ry) ** 2, 0, 1) ** .5 * min(1, r / 9 + .25)
            ii = np.ix_(np.clip(np.arange(-k, k + 1) + cy, 0, S - 1), np.clip(np.arange(-k, k + 1) + cx, 0, S - 1)); H[ii] = np.maximum(H[ii], q)
    drops(26000, 1.2, 4.5, .05, 1.2); drops(2600, 4, 12, .015, 1.5)
    for _ in range(80):                                                    # runnels with a head drop
        cx, cy = rng.uniform(0, S), rng.uniform(0, S * .8); L = int(rng.uniform(60, 420)); ph = rng.uniform(0, 6)
        for k in range(L):
            xx = int(cx + 5 * math.sin(k * .03 + ph) + 2 * math.sin(k * .11)); yy = int(cy + k)
            if 3 < xx < S - 4 and yy < S - 1 and clean[yy, xx] < .5:
                H[yy, xx - 2:xx + 3] = np.maximum(H[yy, xx - 2:xx + 3] * .35, np.array([.12, .3, .38, .3, .12]) * (.4 + .6 * k / L))
    H = np.maximum(ndi.gaussian_filter(H, .8), arc * .35); film = (1 - clean) * .10 + .02; al = np.clip(film + .30 * ss(.05, .5, H) + arc * .25, 0, 1)
    col = np.full((S, S, 3), .55, np.float32); save("T_Veh_Rain", col, normal(H, 7), (np.ones((S, S), np.float32), .04 + .10 * (1 - clean) * (H < .03), 0), alpha=al)


from scipy import ndimage as ndi
WIPER_PX = (.42, -.12)       # wiper spindles, metres from the glass centre seen from inside (+ = right of image = car's right when viewed from the seat); mirrored in make_vehicle


def signs():
    """2048x2048 enamel / painted signs. Regions in SIGN_UV of make_exterior."""
    W = Image.new("RGBA", (2048, 2048), (90, 88, 82, 255)); d = ImageDraw.Draw(W); K = (24, 26, 28, 255); cream = (205, 198, 176, 255)
    d.rectangle([0, 0, 2047, 767], fill=cream); d.rectangle([24, 24, 2023, 743], outline=(30, 60, 70, 255), width=14); emblem(d, (260, 384), 170, (30, 60, 70, 255), 18)
    text(d, (1220, 170), "KUZEYTEPE", font(BOLD, 210), K, spacing=18); text(d, (1220, 385), "NÖROLOJİK ARAŞTIRMA", font(BOLD, 116), K, spacing=4, fit=1440); text(d, (1220, 565), "HASTANESİ", font(BOLD, 190), K, spacing=18)
    text(d, (1220, 690), "1961", font(BOLD, 60), (30, 60, 70, 255), spacing=30)
    d.rectangle([0, 768, 1023, 1151], fill=(188, 180, 158, 255)); d.rectangle([14, 782, 1009, 1137], outline=K, width=9); text(d, (440, 890), "KUZEYTEPE", font(NARROW, 132), K); text(d, (430, 1035), "HASTANESİ  0,2 km", font(NARROW, 100), K, fit=800)
    d.polygon([(860, 900), (985, 960), (860, 1020), (888, 960)], fill=K)
    d.rectangle([1024, 768, 2047, 1151], fill=(24, 58, 104, 255)); d.rectangle([1038, 782, 2033, 1137], outline=(205, 205, 200, 255), width=9); text(d, (1535, 880), "SİSLİDERE  14", font(NARROW, 118), (214, 214, 206, 255), fit=900); text(d, (1535, 1035), "YAYLALAR  27", font(NARROW, 118), (214, 214, 206, 255), fit=900)
    d.rectangle([0, 1152, 511, 1663], fill=(120, 116, 104, 255)); d.polygon([(256, 1170), (500, 1610), (12, 1610)], fill=(172, 28, 20, 255)); d.polygon([(256, 1262), (428, 1572), (84, 1572)], fill=(214, 206, 180, 255)); d.polygon([(150, 1550), (150, 1420), (225, 1380), (262, 1550)], fill=K)
    for x, y, r in ((292, 1440, 15), (330, 1480, 19), (300, 1520, 16), (352, 1535, 17)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=K)
    d.rectangle([512, 1152, 1023, 1663], fill=(120, 116, 104, 255)); d.ellipse([530, 1170, 1006, 1646], fill=(172, 28, 20, 255)); d.ellipse([594, 1234, 942, 1582], fill=(214, 206, 180, 255)); text(d, (768, 1412), "30", font(BOLD, 250), K)
    d.rectangle([1024, 1152, 2047, 1535], fill=(196, 170, 60, 255)); d.rectangle([1038, 1166, 2033, 1521], outline=K, width=10); text(d, (1535, 1240), "DİKKAT", font(BOLD, 120), (150, 24, 18, 255), spacing=20); text(d, (1535, 1360), "HEYELAN BÖLGESİ", font(NARROW, 100), K, fit=900); text(d, (1535, 1465), "YOL KAPANABİLİR", font(NARROW, 84), K)
    d.rectangle([1024, 1536, 2047, 1791], fill=(30, 74, 62, 255)); d.rectangle([1036, 1548, 2035, 1779], outline=(206, 202, 184, 255), width=7); text(d, (1535, 1664), "PERSONEL GİRİŞİ", font(NARROW, 128), (212, 208, 190, 255), fit=900)
    d.rectangle([1024, 1792, 1535, 2047], fill=(200, 194, 172, 255)); text(d, (1280, 1920), "GÜVENLİK", font(NARROW, 110), K, fit=440)
    d.rectangle([1536, 1792, 2047, 2047], fill=(198, 190, 168, 255)); text(d, (1792, 1850), "GİRMEK", font(NARROW, 84), (150, 24, 18, 255), fit=430); text(d, (1792, 1935), "YASAKTIR", font(NARROW, 84), (150, 24, 18, 255), fit=430); text(d, (1792, 2008), "17.10.1998", font(NARROW, 46), K)
    d.rectangle([0, 1664, 1023, 2047], fill=(186, 182, 164, 255)); text(d, (512, 1730), "ZİYARET SAATLERİ", font(NARROW, 84), K); text(d, (512, 1830), "SALI – PERŞEMBE", font(NARROW, 64), K); text(d, (512, 1910), "13.00 – 14.30", font(NARROW, 72), K); text(d, (512, 1995), "KİMLİK GÖSTERİLMESİ ZORUNLUDUR", font(NARROW, 40), (150, 24, 18, 255))
    a = arr(W)[..., :3]; S = 2048; b = fbm(S, 401, 1.8, 4); f = fbm(S, 402, 1.1, 40); q = b + (f - .5) * .16; rust = ss(.72, .737, q); halo = ss(.61, .725, q); fade = fbm(S, 403, 2.2, 2); st = ss(.5, .8, fbm(S, 404, 1.7, 5, ax=1, ay=.08))
    a = a * .86 + .08 * fade[..., None]; a = mixc(a, (.36, .22, .12), halo * .5); a = mixc(a, (.21, .19, .14), st * .6); a = mixc(a, ramp(b * .5 + f * .5, [(.3, (.17, .085, .05)), (.7, (.40, .21, .11))]), rust)
    save("T_Ext_Signs", a, orm=(np.ones((S, S), np.float32), np.clip(.32 + .25 * st + .5 * rust, 0, 1), rust * .1), size=1536)


def scrawl(d, x, y, w, rng, s=22, words=None, ink=(28, 34, 84, 255)):
    f = font(SERIF, s); W = words or ["Gece", "nöbeti", "sakin", "kapı", "kilitli", "ambulans", "geldi", "saat", "03.10", "ses", "yok", "2. kat", "ışık", "hasta", "sevk", "imza", "devir", "teslim", "Osman", "zil", "kimse", "çıkmadı", "yağmur", "telefon"]
    x0 = x
    while x < x0 + w:
        t = str(rng.choice(W)) + " "; d.text((x, y + rng.normal(0, 1.4)), t, font=f, fill=ink, anchor="ls"); x += d.textlength(t, font=f)


def papers():
    """1024x1024: open log book, roster, calendar, notes, phone list."""
    rng = np.random.default_rng(9); P = Image.new("RGBA", (1024, 1024), (60, 48, 34, 255)); d = ImageDraw.Draw(P); pc = (206, 194, 160, 255); K = (32, 30, 28, 255)
    d.rectangle([8, 8, 632, 448], fill=pc)                                       # log book spread 0..640 x 0..456
    for k in range(14):
        d.line([(14, 62 + k * 28), (626, 62 + k * 28)], fill=(120, 136, 150, 255), width=1)
    for x in (70, 316, 326, 390):
        d.line([(x, 34), (x, 444)], fill=(160, 90, 84, 255), width=1)
    d.text((160, 26), "KAPI KAYIT DEFTERİ", font=font(BOLD, 18), fill=K, anchor="mm"); d.text((480, 26), "EKİM 1998", font=font(BOLD, 18), fill=K, anchor="mm")
    for k in range(13):
        if k < 9 or k % 3:
            d.text((18, 88 + k * 28 - 4), f"{(20 + k // 3) % 24:02d}.{(k * 17) % 60:02d}", font=font(SERIF, 18), fill=(28, 34, 84, 255), anchor="ls"); scrawl(d, 76, 88 + k * 28 - 4, 190, rng, 18)
        if k < 7:
            d.text((334, 88 + k * 28 - 4), f"{(1 + k // 2) % 24:02d}.{(k * 23) % 60:02d}", font=font(SERIF, 18), fill=(28, 34, 84, 255), anchor="ls"); scrawl(d, 396, 88 + k * 28 - 4, 180, rng, 18)
    d.text((400, 330), "KAPIYI AÇMA", font=font(SERIF, 34), fill=(110, 20, 16, 255)); d.rectangle([312, 8, 328, 448], fill=(150, 138, 108, 255))
    d.rectangle([648, 8, 1016, 500], fill=(214, 206, 180, 255)); d.rectangle([648, 8, 1016, 170], fill=(120, 40, 32, 255)); d.text((832, 90), "EKİM", font=font(BOLD, 70), fill=(220, 210, 186, 255), anchor="mm"); d.text((832, 148), "1998", font=font(BOLD, 34), fill=(220, 210, 186, 255), anchor="mm")
    for i in range(31):                                                          # 1 October 1998 was a Thursday
        c = (i + 3) % 7; r = (i + 3) // 7; p = (678 + c * 51, 224 + r * 52); d.text(p, str(i + 1), font=font(BOLD, 26), fill=(150, 30, 24, 255) if c == 6 else K, anchor="mm")
        if i < 16:
            d.line([(p[0] - 14, p[1] - 14), (p[0] + 14, p[1] + 14)], fill=(28, 34, 84, 255), width=3)
        if i == 16:
            d.ellipse([p[0] - 22, p[1] - 22, p[0] + 22, p[1] + 22], outline=(170, 24, 18, 255), width=4)
    d.rectangle([8, 464, 340, 1016], fill=(200, 192, 166, 255)); d.text((174, 500), "NÖBET ÇİZELGESİ", font=font(BOLD, 28), fill=K, anchor="mm")
    for k in range(13):
        d.rectangle([24, 530 + k * 36, 324, 566 + k * 36], outline=(90, 86, 76, 255)); scrawl(d, 32, 558 + k * 36, 180, rng, 20) if k % 4 != 3 else None
        d.line([(230, 530), (230, 998)], fill=(90, 86, 76, 255))
    d.rectangle([356, 520, 700, 760], fill=(210, 198, 140, 255)); [scrawl(d, 372, 560 + k * 36, 250, rng, 26) for k in range(5)]
    d.rectangle([356, 776, 700, 1016], fill=(196, 190, 172, 255)); d.text((528, 806), "DAHİLİ TELEFONLAR", font=font(BOLD, 24), fill=K, anchor="mm")
    for k, (n, t) in enumerate((("Başhekimlik", "101"), ("Danışma", "110"), ("Güvenlik", "124"), ("Elektrik", "140"), ("2. Kat Servis", "207"))):
        d.text((372, 846 + k * 34), n, font=font(SANS, 24), fill=K, anchor="lm"); d.text((686, 846 + k * 34), t, font=font(MONO, 26), fill=K, anchor="rm")
    d.rectangle([716, 520, 1016, 1016], fill=(188, 184, 160, 255)); d.text((866, 552), "ORMAN YOLU KROKİSİ", font=font(BOLD, 22), fill=K, anchor="mm")
    d.line([(740, 960), (800, 900), (820, 800), (900, 770), (930, 700), (870, 640)], fill=(60, 60, 60, 255), width=6, joint="curve"); d.rectangle([830, 590, 910, 625], outline=(130, 24, 18, 255), width=5); [d.ellipse([rng.integers(730, 1000), rng.integers(600, 990)] * 2, outline=K) for _ in range(1)]
    a = arr(P)[..., :3]; b = fbm(1024, 411, 2.0, 3); f = fbm(1024, 412, 1.0, 40); a = a * (.84 + .3 * b + .08 * (f - .5))[..., None]; a = mixc(a, (.40, .29, .16), ss(.58, .75, fbm(1024, 413, 2.2, 3)) * .5); save("T_Ext_Papers", a)


if __name__ == "__main__":
    for n in sys.argv[1:] or ("cluster", "rain", "signs", "papers"):
        globals()[n]()
