"""Foliage atlases rendered from real needle / leaf geometry (Cycles, orthographic, emission passes).
Usage: python3 make_cards.py [spruce|beech|plants|litter] ... ; every quadrant is a card.
Layout (u right, v up), quadrants: 0 = top-left, 1 = top-right, 2 = bottom-left, 3 = bottom-right."""
import math
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from geo import *
from tex_core import TEX, save, fbm

rng = np.random.default_rng(7)


def quads_strip(n):
    return np.arange(4 * n).reshape(n, 4)


def needles(g, P, D, L, W, col, droop=.0):
    """Batch of needle quads. P base, D dir, L length, W width."""
    n = len(P)
    side = unit(np.cross(D, rng.normal(size=(n, 3)) * .35 + np.array([0, 0, 1.])))
    tip = P + D * L[:, None] + np.array([0, 0, -1.]) * droop * L[:, None]
    v = np.stack([P - side * W[:, None] * .5, P + side * W[:, None] * .5, tip + side * W[:, None] * .22, tip - side * W[:, None] * .22], 1).reshape(-1, 3)
    c = np.repeat(col, 4, 0).copy(); c[2::4] *= 1.25; c[3::4] *= 1.25
    g.add(v, quads_strip(n), np.zeros((4 * n, 2)), "MI_X", col=c)


def spruce_twig(g, a, d, L, dens=900, nl=.017, green=(.055, .085, .03), depth=0, kids=True, droop=.35, brown=0.):
    """Curved shoot with needles all round and two-ranked side shoots. Card plane is XY, viewer at +Z."""
    n = max(4, int(L / .04)); t = np.linspace(0, 1, n)
    d = unit(d)
    P = a + d[None] * (t * L)[:, None] + np.array([0, -1., 0])[None] * (droop * L * t ** 2 * .5)[:, None] + np.cumsum(rng.normal(0, .0022, (n, 3)), 0)
    g.tube(P, np.linspace(.0042 if depth else .010, .0013, n) * 1.0, "MI_X", seg=5, col=(.085, .055, .035))
    m = int(L * dens)
    if m > 0:
        u = rng.random(m) ** .9; q = np.stack([np.interp(u, t, P[:, k]) for k in range(3)], 1)
        T = unit(np.stack([np.interp(u, t, np.gradient(P[:, k])) for k in range(3)], 1))
        r = rng.normal(size=(m, 3)); r[:, 2] = np.abs(r[:, 2]) * .8 - .1; r = unit(r - T * (r * T).sum(1, keepdims=True))
        D = unit(T * rng.uniform(.55, 1.1, m)[:, None] + r)
        base = np.array(green) * rng.uniform(.55, 1.45, m)[:, None] * (.75 + .6 * u)[:, None]
        yl = rng.random(m) < .06 + brown
        base[yl] = np.array([.13, .085, .035]) * rng.uniform(.5, 1.2, yl.sum())[:, None]
        needles(g, q, D, rng.uniform(.65, 1.15, m) * nl, rng.uniform(.0022, .0036, m), base)
    if kids and depth < 2 and L > .10:
        step = .034 if depth == 0 else .036
        s0 = .10 if depth == 0 else .2
        for k, u in enumerate(np.arange(s0, .97, step / L)):
            sgn = 1 if k % 2 else -1
            i = int(u * (n - 1)); T = unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
            S = np.array([-T[1], T[0], 0]) * sgn
            ang = rng.uniform(.75, 1.0)
            kl = L * (.46 if depth == 0 else .36) * (1 - u) ** .75 * rng.uniform(.65, 1.15) + .03
            dd = T * math.cos(ang) + S * math.sin(ang) + np.array([0, 0, rng.normal(0, .10)])
            spruce_twig(g, P[i], dd, kl, dens, nl, green, depth + 1, kids, droop * .8, brown)


def hanging(g, w, L, n, green):
    """Weeping secondary shoots hanging from a horizontal branch: the oriental spruce curtain."""
    x = np.linspace(-w / 2, w / 2, 24); P = np.stack([x, .02 * np.sin(x * 7) + L / 2 - .03, 0 * x], 1)
    g.tube(P, np.linspace(.011, .004, 24), "MI_X", seg=6, col=(.085, .055, .035))
    for i in range(n):
        u = (i + rng.uniform(.1, .9)) / n; p = np.array([np.interp(u, np.linspace(0, 1, 24), P[:, k]) for k in range(3)]); p[2] += rng.normal(0, .02)
        l = L * rng.uniform(.45, .97) * (1 - .45 * u)
        spruce_twig(g, p, np.array([rng.normal(.18, .22), -1, rng.normal(0, .12)]), l, 900, .030, green, 1, True, .1)


def leaf(g, a, d, L, W, nrm, col, cup=.25, curl=.2, serr=0., nu=7, vein=.8, stem=0.):
    """Leaf blade: nu x 5 grid folded along the midrib, darker rib side, colour ramp to the margin."""
    F = frame(d, nrm); u = np.linspace(0, 1, nu); s = np.array([-1, -.5, 0, .5, 1.])
    wid = W * np.sin(np.pi * np.clip(u, 0.01, .995) ** .8) ** .8
    if serr:
        wid = wid * (1 + serr * np.sign(np.sin(u * 40)))
    x = (stem + u * L)[:, None] * np.ones(5); y = wid[:, None] * s * .5
    z = np.abs(y) * cup - curl * L * u[:, None] ** 2 + .01 * L * np.sin(u * 26)[:, None] * np.abs(s)
    Q = a + x[..., None] * F[:, 0] + y[..., None] * F[:, 1] + z[..., None] * F[:, 2]
    c = np.broadcast_to(np.asarray(col, float), (nu, 5, 3)).copy(); c[:, 2] = c[:, 2] * vein + .02
    c *= (1 + .18 * np.sin(u * 30)[:, None, None] * np.abs(s)[None, :, None]) * (1 - .25 * np.abs(s)[None, :, None] ** 3)
    g.grid(Q, np.zeros((nu, 5, 2)), "MI_X", col=c.reshape(-1, 3))
    if stem:
        g.tube(np.stack([a, a + F[:, 0] * stem]), .0012, "MI_X", seg=4, col=(.09, .06, .035))


AUT = [(.26, .115, .03), (.20, .085, .025), (.30, .16, .04), (.15, .075, .03), (.13, .12, .03), (.10, .055, .025), (.22, .13, .035)]


def twig(g, a, d, L, depth, leaves, cols, bend=.15, th=.006, spread=.75, ll=.075):
    n = max(4, int(L / .05)); t = np.linspace(0, 1, n); zz = np.cumsum(rng.normal(0, .007, (n, 3)), 0); zz[:, 2] *= .5
    P = a + unit(d)[None] * (t * L)[:, None] + zz + np.array([0, -1., 0])[None] * (bend * L * t ** 2)[:, None]
    g.tube(P, np.linspace(th, th * .3, n), "MI_X", seg=5, col=(.115, .095, .078))
    if depth > 0:
        for k, u in enumerate(np.arange(.16, .95, .125 / L)):
            i = int(u * (n - 1)); T = unit(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); S = np.array([-T[1], T[0], 0]) * (1 if k % 2 else -1)
            twig(g, P[i], T * math.cos(spread) + S * math.sin(spread) + [0, 0, rng.normal(0, .15)], L * .48 * (1 - u * .7) * rng.uniform(.7, 1.2), depth - 1, leaves, cols, bend, th * .55, spread, ll)
    if leaves > 0:
        for k, u in enumerate(np.arange(.08, 1.0, .038 / L)):
            if rng.random() > leaves:
                continue
            i = min(int(u * (n - 1)), n - 2); T = unit(P[i + 1] - P[i]); S = np.array([-T[1], T[0], 0]) * (1 if k % 2 else -1)
            dd = T * .6 + S * rng.uniform(.6, 1.1) + np.array([0, -.35, rng.normal(.1, .3)])
            leaf(g, P[i], dd, ll * rng.uniform(.65, 1.15), ll * rng.uniform(.42, .58), [rng.normal(0, .35), rng.normal(0, .35), 1],
                 np.array(cols[rng.integers(len(cols))]) * rng.uniform(.7, 1.15), cup=rng.uniform(.1, .5), curl=rng.uniform(0, .35), stem=.012)


def fern(g, L=.92):
    n = 40; t = np.linspace(0, 1, n); P = np.stack([.06 * np.sin(t * 2.2), -L / 2 + t * L, .10 * np.sin(t * np.pi)], 1)
    g.tube(P, np.linspace(.0055, .001, n), "MI_X", seg=5, col=(.12, .10, .035))
    for i in range(3, n):
        u = t[i]; T = unit(P[i] - P[i - 1]); w = .30 * np.sin(np.pi * min(1, (u * .93 + .10))) ** .7 * (1 - u ** 3 * .55)
        for sg in (-1, 1):
            S = unit(np.array([-T[1], T[0], 0]) * sg + T * .35); m = int(w / .0125); c = np.array([.055, .105, .022]) * rng.uniform(.75, 1.25)
            if rng.random() < .08:
                c = np.array([.17, .11, .035])
            for k in range(m):
                q = P[i] + S * (k + .8) / m * w + np.array([0, 0, -.12]) * (k / m) ** 2 * w; ln = .021 * (1 - (k / m) ** 1.6 * .8)
                for s2 in (-1, 1):
                    leaf(g, q, unit(np.cross([0, 0, 1], S)) * s2 + S * .45, ln, ln * .62, [rng.normal(0, .2), 0, 1], c * rng.uniform(.8, 1.2), nu=4, cup=.2)
            g.tube(np.stack([P[i], P[i] + S * w]), .0011, "MI_X", seg=3, col=(.10, .10, .03))


def grass(g, n=150, w=.8, h=.92, seeds=True):
    for i in range(n):
        x = rng.normal(0, w * .13); l = h * rng.uniform(.35, .98) * math.exp(-(x / w * 1.6) ** 2); lean = x * 1.1 + rng.normal(0, .14); m = 9; t = np.linspace(0, 1, m)
        P = np.stack([x + lean * l * t ** 1.7, -h / 2 + l * t - .16 * l * np.abs(lean) * t ** 3 * 2, rng.normal(0, .05) + .10 * t * rng.normal()], 1)
        W = rng.uniform(.0035, .0075) * (1 - t ** 2.2) + .0008; dry = rng.random()
        c = np.array([.075, .115, .03]) if dry < .45 else (np.array([.20, .165, .07]) if dry < .8 else np.array([.13, .085, .04])); c = c * rng.uniform(.6, 1.25)
        a = rng.uniform(-.6, .6); S = np.array([math.cos(a), 0, math.sin(a)])
        Q = np.stack([P - S * W[:, None], P + np.array([0, 0, 1]) * W[:, None] * .4, P + S * W[:, None]], 1)
        cc = np.repeat((c[None] * (.4 + .8 * t)[:, None])[:, None], 3, 1)
        g.grid(Q, np.zeros((m, 3, 2)), "MI_X", col=cc.reshape(-1, 3))
        if seeds and rng.random() < .16 and l > .5:
            for k in range(26):
                p = P[-1] + np.array([rng.normal(0, .006), -k * .005, rng.normal(0, .006)])
                leaf(g, p, [rng.normal(0, .5), 1, rng.normal(0, .4)], .010, .003, [0, 0, 1], np.array([.24, .18, .09]) * rng.uniform(.7, 1.2), nu=4)


def ivy(g):
    P = [np.array([0., .47, 0])]; d = np.array([0., -1, 0])
    for i in range(70):
        d = unit(d + [rng.normal(0, .16) - P[-1][0] * .5, -.05, 0]); P.append(P[-1] + d * .0135)
    P = np.array(P); g.tube(P, np.linspace(.004, .0015, len(P)), "MI_X", seg=5, col=(.08, .055, .035))
    for i in range(2, len(P), 2):
        for _ in range(3):
            a = rng.uniform(0, 2 * np.pi); off = np.array([math.cos(a) * rng.uniform(.02, .20) * (1 - .3 * i / len(P)), -abs(math.sin(a)) * .06, rng.uniform(.0, .06)])
            p = P[i] + off; c = np.array([.035, .070, .022]) * rng.uniform(.6, 1.5) if rng.random() < .75 else np.array([.16, .10, .03]) * rng.uniform(.6, 1.1)
            g.tube(np.stack([P[i], (P[i] + p) / 2 + [0, .01, .01], p]), .0011, "MI_X", seg=3, col=(.09, .07, .035)); s = rng.uniform(.035, .062); base = rng.normal(-np.pi / 2, .5); nn = [rng.normal(0, .3), rng.normal(0, .3), 1]
            for da, k in ((0, 1.0), (.85, .72), (-.85, .72)):
                leaf(g, p, [math.cos(base + da), math.sin(base + da), 0], s * k * 1.2, s * k * .95, nn, c, cup=.18, curl=.12, nu=6, vein=1.35)


def herb(g):
    """Broad-leaved evergreen sprig (cherry laurel / rhododendron)."""
    for a, l in ((0, .52), (.55, .42), (-.6, .44), (.15, .30)):
        d = np.array([math.sin(a), math.cos(a), 0]); n = 14; t = np.linspace(0, 1, n); P = np.array([0, -.46, 0]) + d[None] * (t * l * 1.3)[:, None] + np.array([0, 0, .1])[None] * (t ** 2)[:, None]
        g.tube(P, np.linspace(.0055, .002, n), "MI_X", seg=5, col=(.075, .065, .035))
        for i in range(3, n):
            for k in range(1 if i < n - 2 else 5):
                b = rng.uniform(0, 2 * np.pi) if i >= n - 2 else a + (1 if i % 2 else -1) * rng.uniform(.7, 1.2)
                c = np.array([.030, .062, .020]) * rng.uniform(.7, 1.5) if rng.random() < .9 else np.array([.15, .115, .03])
                leaf(g, P[i], [math.sin(b), math.cos(b), rng.uniform(-.1, .3)], rng.uniform(.10, .17), rng.uniform(.040, .058), [rng.normal(0, .3), rng.normal(0, .3), 1], c, cup=.22, curl=.22, nu=9, vein=1.7, stem=.012)


def shoot(g, size, res, tmp):
    """Two emission renders: colour x soft AO, and view normals. Returns bc, alpha, n(DX)."""
    g.has_col = True
    o = g.finish("card"); m = bpy.data.materials["MI_X"]; m.use_nodes = True; nt = m.node_tree
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = 16; s.cycles.use_denoising = False; s.cycles.max_bounces = 0; s.cycles.transparent_max_bounces = 2
    s.render.threads_mode = "FIXED"; s.render.threads = 2; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = res; s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.color_depth = "8"
    cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.ortho_scale = size; c = bpy.data.objects.new("c", cd); c.location = (0, 0, 5); s.collection.objects.link(c); s.camera = c
    out = []
    for mode in ("col", "nrm"):
        nt.nodes.clear(); N, L = nt.nodes, nt.links; em = N.new("ShaderNodeEmission"); oo = N.new("ShaderNodeOutputMaterial"); L.new(em.outputs[0], oo.inputs[0])
        if mode == "col":
            at = N.new("ShaderNodeAttribute"); at.attribute_name = "Col"; ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = size * .05; ao.samples = 4
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = .75
            L.new(at.outputs[0], mx.inputs[6]); L.new(ao.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], em.inputs[0]); s.view_settings.view_transform = "Standard"
        else:
            ge = N.new("ShaderNodeNewGeometry"); vm = N.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"; vm.inputs[1].default_value = (.5, -.5, .5); vm.inputs[2].default_value = (.5, .5, .5)
            L.new(ge.outputs["Normal"], vm.inputs[0]); L.new(vm.outputs[0], em.inputs[0]); s.view_settings.view_transform = "Raw"
        s.render.filepath = tmp + mode + ".png"; bpy.ops.render.render(write_still=True); out.append(np.asarray(Image.open(tmp + mode + ".png").convert("RGBA")).astype(np.float32) / 255)
    return out[0][..., :3], out[0][..., 3], out[1][..., :3]


def dilate(rgb, a, thr=.5):
    i = ndi.distance_transform_edt(a < thr, return_distances=False, return_indices=True)
    r = rgb[tuple(i)]
    return np.where((a < thr)[..., None], r, rgb)


def atlas(name, makers, res, rough, sharpen=1.6, gain=1.0):
    B, A, N = [], [], []
    for k, (fn, size) in enumerate(makers):
        global rng
        rng = np.random.default_rng(100 + k); bs.reset(); g = Geo(); fn(g); bc, a, n = shoot(g, size, res, os.path.join(SP, f"card_{name}_{k}_"))
        n = n * 2 - 1; n[..., 2] = np.abs(n[..., 2]) + .35; n /= np.linalg.norm(n, axis=-1, keepdims=True); n = n * .5 + .5
        B.append(dilate(bc, a)); N.append(dilate(n, a)); A.append(np.clip((a - .5) * sharpen + .5, 0, 1) * (a > .02)); print(name, k, "cover %.2f" % a.mean(), flush=True)
    f = lambda L: np.concatenate([np.concatenate(L[:2], 1), np.concatenate(L[2:], 1)], 0)
    b, a, n = f(B), f(A), f(N); b = np.clip(b * gain ** (1 / 2.2), 0, 1); lum = b.mean(-1)
    save(name, b, n, (np.clip(.55 + lum * 1.6, 0, 1), np.clip(rough + .25 * (lum - .3), .15, 1), 0), alpha=a)


SETS = {
    "spruce": lambda: atlas("T_For_Spruce", [
        (lambda g: spruce_twig(g, np.array([0., -.78, 0]), np.array([.02, 1., 0]), 1.52, 1000, .034, droop=-.02), 1.62),
        (lambda g: spruce_twig(g, np.array([.05, -.78, 0]), np.array([-.05, 1., 0]), 1.50, 620, .031, (.05, .075, .03), droop=.04, brown=.12), 1.62),
        (lambda g: hanging(g, 1.55, 1.5, 15, (.05, .08, .03)), 1.62),
        (lambda g: spruce_twig(g, np.array([0, -.78, 0]), np.array([.05, 1., 0]), 1.45, 60, .026, (.10, .06, .03), droop=.10, brown=.9), 1.62)], 1024, .48, gain=2.1),
    "beech": lambda: atlas("T_For_Beech", [
        (lambda g: twig(g, np.array([0., -.48, 0]), np.array([.05, 1., 0]), .88, 2, .9, AUT, ll=.092), 1.0),
        (lambda g: twig(g, np.array([0., -.48, 0]), np.array([-.05, 1., 0]), .88, 2, .34, AUT, ll=.085), 1.0),
        (lambda g: twig(g, np.array([0., -.98, 0]), np.array([.03, 1., 0]), 1.85, 3, 0, AUT, .05, .012, .62), 2.0),
        (lambda g: twig(g, np.array([0., -.98, 0]), np.array([-.03, 1., 0]), 1.85, 3, 0, AUT, .16, .012, .8), 2.0)], 512, .42),
    "plants": lambda: atlas("T_For_Plants", [(fern, .98), (grass, .98), (ivy, .98), (herb, .98)], 1024, .36),
}

if __name__ == "__main__":
    for s in sys.argv[1:] or SETS:
        SETS[s]()
