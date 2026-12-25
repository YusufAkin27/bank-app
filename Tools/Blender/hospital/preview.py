"""Render previews from layout cameras. preview.py <Map> <CamId> <out.png> [samples] [--ref REF.png cmp.png] [--exp N] [--fog D] [--w W] [--flash]
Threads and noise level through BS_THREADS and BS_NOISE. --flash adds the player's flashlight at the camera."""
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, "..", "common"), os.path.join(H, "..", "forest")]
import bslib as bs

bs.PHOTO = .02          # physical light scale, see bslib.light_energy
FOGCOL = (.86, .92, 1.0)


def scene(mp, cam, fog=0.0, variants=("Ward_Before", "Previs"), world=(.006, .008, .012), flash=False, **kw):
    """Assemble a map as seen by one of its cameras."""
    bs.reset()
    bs.TEX_LIMIT = 4096
    d = bs.load_layout(mp, variants=variants, **kw)
    try:                                    # exterior by the forest agent: preview shaders and sampling hints
        import render_util as ru
        ru.exterior_nodes()
        ru.foliage_nodes(("MI_Ext_LeafWet", "MI_Ext_PlantsNight"))
    except Exception as ex:
        print("exterior helpers:", ex)
    c = next(c for c in d["cameras"] if c["id"] == cam)
    bs.camera_ue(c["loc"], c["rot"], fov=c["fov"])
    bs.world(world, 1)
    if flash:                               # as BSFlashlight: held low on the right, warm-white bulb, hot core and soft spill
        M = bs.ue_matrix(c["loc"], c["rot"]) @ bs.ue_matrix((22, 17, -20), (3, -3, 0))
        bs.add_light("spot", M, 9000, bs.kelvin(5200), "Flash_Core", inner=2, outer=11, radius=.012, unit="cd")
        bs.add_light("spot", M, 1100, bs.kelvin(5000), "Flash_Spill", inner=8, outer=30, radius=.012, unit="cd")
    if fog:
        # thin haze everywhere, thicker towards the far end (in Unreal: height fog with a start distance does the same)
        bs.fog_box((1, 1, 1), (2700, 359, 309), fog, FOGCOL, .45)
        bs.fog_box((2700, 1, 1), (4316, 359, 309), fog * 9, FOGCOL, .3)
    return d


def shot(mp, cam, out, samples=32, exposure=0, fog=0.0, res=(960, 540), **kw):
    scene(mp, cam, fog, **kw)
    return bs.render(out, res, samples, exposure, bounces=8, threads=int(os.environ.get("BS_THREADS", 2)), clamp=6, noise=float(os.environ.get("BS_NOISE", .03)), transparent=64)


if __name__ == "__main__":
    a = sys.argv[1:]
    g = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
    shot(a[0], a[1], a[2], int(a[3]) if len(a) > 3 and a[3].isdigit() else 32, g("--exp", 0.0), g("--fog", 0.0), res=(g("--w", 960), round(g("--w", 960) * .5625)), flash="--flash" in a)
    if "--ref" in a:
        i = a.index("--ref")
        bs.compare(os.path.join(bs.ART, "References", a[i + 1]), a[2], a[i + 2])
