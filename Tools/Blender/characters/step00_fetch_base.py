"""Builds data/mh_base.npz: the CC0 MakeHuman/MPFB2 base mesh + the few morph combinations we use.

Source: PyPI wheel `anny` 0.6.2, folder anny/data/mpfb2 (assets are CC0 1.0, see data/MPFB2_LICENSE_CC0.md).
Only data files are read out of the archive; nothing from the package is executed.
Usage: python3 step00_fetch_base.py [path/to/anny-0.6.2-py3-none-any.whl]
"""
import sys, os, json, gzip, zipfile, subprocess, tempfile, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
R = "anny/data/mpfb2/"

def main():
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1:
        whl = sys.argv[1]
    else:
        d = tempfile.mkdtemp()
        subprocess.check_call([sys.executable, "-m", "pip", "download", "--no-deps", "--only-binary", ":all:", "-d", d, "anny==0.6.2"])
        whl = glob.glob(d + "/*.whl")[0]
    z = zipfile.ZipFile(whl)
    V, VT, F, FT, G = [], [], [], [], []
    names, cur = [], None
    for l in z.read(R + "3dobjs/base.obj").decode().splitlines():
        t = l.split()
        if not t: continue
        if t[0] == "v": V.append([float(x) for x in t[1:4]])
        elif t[0] == "vt": VT.append([float(x) for x in t[1:3]])
        elif t[0] == "g":
            cur = " ".join(t[1:])
            if cur not in names: names.append(cur)
        elif t[0] == "f" and not cur.startswith("joint"):
            a = [x.split("/") for x in t[1:]]
            a = (a + [a[-1]])[:4]
            F.append([int(x[0]) - 1 for x in a]); FT.append([int(x[1]) - 1 for x in a]); G.append(names.index(cur))
    V = np.array(V, np.float64)

    def target(path):
        D = np.zeros_like(V)
        for l in gzip.decompress(z.read(R + "targets/" + path + ".target.gz")).decode().splitlines():
            t = l.split()
            if len(t) == 4 and t[0][0] != "#": D[int(t[0])] += [float(x) for x in t[1:]]
        return D

    def morph(combo):
        W = V.copy()
        for p, w in combo.items(): W += w * target(p)
        return W

    M = "macrodetails/"
    # Aras, 32, average build
    ply = morph({M + "caucasian-male-young": .86, M + "caucasian-male-old": .14,
                 M + "universal-male-young-averagemuscle-averageweight": .86,
                 M + "universal-male-old-averagemuscle-averageweight": .14})
    # Emaciated donor anatomy for the Witness (later re-proportioned and sculpted)
    wit = morph({M + "caucasian-male-young": .4, M + "caucasian-male-old": .6,
                 M + "universal-male-young-minmuscle-minweight": .4,
                 M + "universal-male-old-minmuscle-minweight": .6,
                 "hands/l-hand-fingers-diameter-decr": .6, "hands/r-hand-fingers-diameter-decr": .6,
                 "hands/l-hand-fingers-distance-incr": .5, "hands/r-hand-fingers-distance-incr": .5})
    # decimetre, Y up, facing +Z  ->  metre, Z up, facing -Y
    conv = lambda A: np.stack([A[:, 0], -A[:, 2], A[:, 1]], 1) * .1

    rig = json.loads(z.read(R + "rigs/standard/rig.game_engine.json"))
    rig = rig.get("bones", rig)
    vg = json.loads(z.read(R + "mesh_metadata/basemesh_vertex_groups.json"))
    cube = {k: np.concatenate([np.arange(a, b + 1) for a, b in v]) for k, v in vg.items() if k.startswith("joint")}
    W = json.loads(z.read(R + "rigs/standard/weights.game_engine.json"))["weights"]
    bones = [b for b in W if W[b]]
    WM = np.zeros((len(V), len(bones)), np.float32)
    for j, b in enumerate(bones):
        for vi, w in W[b]: WM[int(vi), j] = w
    WM /= np.maximum(WM.sum(1, keepdims=True), 1e-9)
    jn = sorted(cube)
    J = lambda A: np.array([A[cube[k]].mean(0) for k in jn])
    vi, bi = np.nonzero(WM)
    np.savez_compressed(os.path.join(OUT, "mh_base.npz"),
        ply=conv(ply).astype(np.float32), wit=conv(wit).astype(np.float32),
        F=np.array(F, np.int32), FT=np.array(FT, np.int32), G=np.array(G, np.int16), gnames=np.array(names[:]),
        VT=np.array(VT, np.float32), bones=np.array(bones), w_v=vi.astype(np.int32), w_b=bi.astype(np.int16), w_w=WM[vi, bi],
        jnames=np.array(jn), jply=conv(J(ply)).astype(np.float32), jwit=conv(J(wit)).astype(np.float32),
        rig=json.dumps(rig))
    open(os.path.join(OUT, "MPFB2_LICENSE_CC0.md"), "wb").write(z.read(R + "LICENSE.md"))
    for k, A in (("ply", ply), ("wit", wit)):
        A = conv(A)[:13380]; print(k, A.min(0), A.max(0))
main()
