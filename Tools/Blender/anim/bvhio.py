"""BVH reader for the CMU motion capture data (free for commercial use, see SOURCES.md). Output: metres, Z up, 30 fps, world rotations and positions."""
import os, urllib.request, numpy as np
from scipy.spatial.transform import Rotation as Rn, Slerp
CACHE = os.environ.get("BS_MOCAP", "/tmp/claude-0/s/906908889259/scratchpad/anim/mocap/bvh"); URL = "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/%03d/%s.bvh"
C = np.array([[1., 0, 0], [0, 0, -1.], [0, 1., 0]])            # BVH Y up, facing +Z  ->  Z up, facing -Y (left stays +X)
INCH = .0254 / .45                                              # CMU length unit is 1/0.45 inch

class Bvh:
    """names, parent, pos (F,J,3), rot (F,J,3,3) relative to the T pose, rest (J,3) T-pose joint positions"""
    def __init__(self, name, fps=30):
        p = os.path.join(CACHE, name + ".bvh")
        if not os.path.exists(p): os.makedirs(CACHE, exist_ok=True); urllib.request.urlretrieve(URL % (int(name.split("_")[0]), name), p)
        L = open(p).read().split("\n"); self.names = []; self.par = []; off = []; ch = []; st = []; i = 0
        while not L[i].strip().startswith("MOTION"):
            t = L[i].split(); i += 1
            if not t: continue
            if t[0] in ("ROOT", "JOINT", "End"): self.names.append(t[1] if t[0] != "End" else self.names[-1] + "_end"); self.par.append(st[-1] if st else -1); st.append(len(self.names) - 1); ch.append([])
            elif t[0] == "OFFSET": off.append([float(x) for x in t[1:4]])
            elif t[0] == "CHANNELS": ch[-1] = t[2:]
            elif t[0] == "}": st.pop()
        n = int(L[i + 1].split()[1]); dt = float(L[i + 2].split()[2]); D = np.array([[float(x) for x in l.split()] for l in L[i + 3:i + 3 + n]]); off = np.array(off); J = len(off)
        tq = np.arange(1, n - 1, 1 / fps / dt); rot = np.zeros((len(tq) + 1, J, 3, 3)); pos = np.zeros((len(tq) + 1, J, 3)); k = 0
        for j in range(J):
            c = ch[j]; o = np.broadcast_to(off[j], (n, 3)); R = Rn.identity(n)
            if c:
                if len(c) == 6: o = D[:, k:k + 3]; k += 3; c = c[3:]
                R = Rn.from_euler("".join(x[0] for x in c), D[:, k:k + 3], degrees=True); k += 3
            lr = np.concatenate([R[:1].as_matrix(), Slerp(np.arange(n), R)(tq).as_matrix()]); lo = np.concatenate([o[:1], np.stack([np.interp(tq, np.arange(n), o[:, a]) for a in range(3)], 1)]); q = self.par[j]
            if q < 0: rot[:, j] = lr; pos[:, j] = lo
            else: rot[:, j] = rot[:, q] @ lr; pos[:, j] = pos[:, q] + np.einsum("fab,fb->fa", rot[:, q], lo)
        self.rest = pos[0] @ C.T * INCH; R0 = rot[0]; self.rot = C @ (rot[1:] @ R0.transpose(0, 2, 1)) @ C.T; self.pos = pos[1:] @ C.T * INCH; self.ix = {b: i for i, b in enumerate(self.names)}; self.n = len(self.pos); self.name = name; self.fps = fps
    def __getitem__(self, b): return self.pos[:, self.ix[b]]
