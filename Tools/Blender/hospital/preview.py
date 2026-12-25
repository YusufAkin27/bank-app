"""Render previews from layout cameras. preview.py <Map> <CamId> <out.png> [samples] [--ref REF.png cmp.png] [--exp N] [--fog D]"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
import bslib as bs

bs.PHOTO = .02          # physical light scale, see bslib.light_energy


def shot(mp, cam, out, samples=32, exposure=0, fog=0.0, res=(960, 540), variants=("Ward_Before", "Previs"), world=(.006, .008, .012), ws=1.0, **kw):
    bs.reset()
    bs.TEX_LIMIT = 4096
    d = bs.load_layout(mp, variants=variants, **kw)
    c = next(c for c in d["cameras"] if c["id"] == cam)
    bs.camera_ue(c["loc"], c["rot"], fov=c["fov"])
    bs.world(world, ws)
    if fog:
        bs.fog_box((1, 1, 1), (4316, 359, 309), fog, (.9, .9, .9), .45)       # whole corridor: thin haze, forward scattering
    return bs.render(out, res, samples, exposure, bounces=8, threads=int(os.environ.get("BS_THREADS", 2)), clamp=6, noise=float(os.environ.get("BS_NOISE", .03)))


if __name__ == "__main__":
    a = sys.argv[1:]
    g = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    shot(a[0], a[1], a[2], int(a[3]) if len(a) > 3 and a[3].isdigit() else 32, g("--exp", 0.0), g("--fog", 0.0), res=(g("--w", 960), g("--w", 960) * 9 // 16))
    if "--ref" in a:
        i = a.index("--ref")
        bs.compare(os.path.join(bs.ART, "References", a[i + 1]), a[2], a[i + 2])
