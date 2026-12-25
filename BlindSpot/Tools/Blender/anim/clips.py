"""The 25 Witness actions. Every clip: motion capture or keyed poses -> creature posture -> contact lock -> clearance -> overlap springs -> skirt.
Speeds in m/s. R(x) etc. are rotation vectors in the character frame: +X pitches forward, +Z turns to the left, +Y rolls to the right side (left shoulder up)."""
from kit import *
from skirt import bake
NAMES, INFO = {}, {}
def clip(name, loop, speed=0., src="keyed", alias=None):
    def d(fn): NAMES[name] = fn; INFO[name] = dict(loop=loop, speed=speed, src=src, alias=alias); return fn
    return d
def deg(*v): return np.array(v, float) * D2R
def rot_add(C, k, dv):
    """turn a rotation control in world space by rotation vectors dv (n,3) or (3,)"""
    dv = np.broadcast_to(dv, C[k].shape); C[k] = unwrap((Rn.from_rotvec(dv) * Rn.from_rotvec(C[k])).as_rotvec()); return C
def scale_rot(C, k, g, mean=None):
    """gain on the motion round the mean"""
    m = C[k][:-1 if C.loop else None].mean(0); C[k] = (m if mean is None else mean) + (C[k] - m) * g; return C
def fingers(C, l=(6, 12, 16, 20, 26), r=(10, 22, 28, 30, 34), sl=5, sr=2): C.add("fing_l", np.array(l, float)); C.add("fing_r", np.array(r, float)); C.add("spr_l", sl); C.add("spr_r", sr)
def finger_life(C, seed, amp=3.):
    for i, s in enumerate("lr"): C["fing_" + s] = C["fing_" + s] + np.stack([wob(C.n, amp * a, .25, 1.4, seed + 10 * i + j, C.loop) for j, a in enumerate((.5, 1, .8, .9, 1.2))], 1)

def spread(C, s, out=0., wide=0.):
    """arm away from the body (hanging part) and away from the other hand (reaching part), degrees"""
    return rot_add(C, "arm_" + s, deg(0, -SIDE[s] * out, SIDE[s] * wide))
def merge(A, B, w, keys_=None):
    """blend two loops of the same length that both start with the left foot landing; the contacts stay those of A"""
    o = A.copy()
    for k in A.c:
        if k[:7] != "contact" and k != "root_y" and (keys_ is None or k in keys_): o.c[k] = A.c[k] * (1 - w) + B.c[k] * w
    return o
def relock(C, speed, secs):
    d = C["root_y"][:, 0]
    for q in ("pel_p", "ft_l", "ft_r"): C.c[q][:, 1] -= d
    lock_loop(C, speed * secs)
    for q in ("pel_p", "ft_l", "ft_r"): C.c[q][:, 1] += d
    return C
def gait(src, a, b, secs, speed, k=10, warp=0., wphase=0.):
    """loop a..b of a take (two full cycles) as an in-place clip at the wanted speed. warp: seconds of uneven tempo inside each step pair"""
    m = 24; R = retarget(src, max(0, a - m), b + m); i = a - max(0, a - m); L = make_loop(R, i, i + b - a, k)
    if warp:
        u = np.linspace(0, 1, int(round(secs * FPS)) + 1); g = lambda x: np.sin(2 * np.pi * (2 * x + wphase)); L = L.at((u + warp / secs * (g(u) - g(0))) * (L.n - 1)); L.loop = True; L.adv = L["pel_p"][-1, 1] - L["pel_p"][0, 1]
    T = treadmill(L, speed, secs); T.note = R.note; return T
def start_left(C):
    """rotate the loop so that frame 0 is the left foot landing: all gaits share the phase, the engine fades them foot on foot"""
    on = C["contact_l"][:-1, 0] > .5; f = [i for i in range(len(on)) if on[i] and not on[i - 1]]; f0 = f[0] if f else 0; idx = (np.arange(C.n) + f0) % (C.n - 1); o = C.take(idx); o.loop = True; o["root_y"] = C["root_y"]; o.first = f0; return o
def finish(C, clear=True, limit=.975):
    reach(C, limit); swing_soft(C)
    if clear: clear_arms(C)
    return C

def posture(C, hunch=14, neck=0, head=(4, 0, 0), headgain=.25, drop=(-9, 5), clav_fwd=6, tilt=0.):
    """the body language of the Witness over any human motion"""
    C.add("sp2", deg(hunch, 0, 0)); C.add("clav_r", deg(drop[0], clav_fwd + 4)); C.add("clav_l", deg(drop[1], clav_fwd)); C.add("neck", deg(neck, 0, 0))
    m = C["head"].mean(0) * 0 + deg(*head); C["head"] = m + (low(C["head"], 2.5, C.loop) - C["head"].mean(0)) * headgain; C["head"] = C["head"] + deg(0, tilt, 0); return C

@clip("Walk_Slow", True, 1.05, "CMU 136_01 + 139_20", "A_Wit_Walk")
def walk_slow():
    """heavy and wrong: long slow steps, the right leg is dragged and set down late, the body tips over the left one; the head hangs still over it"""
    C = start_left(gait("136_01", 125, 199, 3.2, 1.05, 12, .05, .1)); B = start_left(gait("139_20", 79, 159, 3.2, 1.05, 14)); C = merge(C, B, .30); C["fz_r"] = C["fz_r"] * .45; relock(C, 1.05, 3.2)
    posture(C, 12, -6, (5, 5, 0), .18, (-10, 5)); n = C.n
    for s in "lr": scale_rot(C, "arm_" + s, .9)
    spread(C, "l", 3); spread(C, "r", 2); fingers(C); finger_life(C, 3); C["breath"] = breathing(n, 1.7, 5, True)
    C["head"] = C["head"] + np.stack([wob(n, .03, .3, .9, 7, True), wob(n, .05, .3, .9, 8, True), wob(n, .06, .3, .7, 9, True)], 1); overlap(C); return finish(C)

@clip("Walk_Stalk", True, .62, "CMU 77_29")
def walk_stalk():
    """low, silent, feet placed and tested before the weight follows; hands half raised"""
    C = gait("77_29", 122, 218, 3.4, .62, 12); posture(C, 20, -10, (2, -4, 0), .10, (-6, 3), 12); n = C.n; C.add("pel_p", [0, 0, -.05])
    for s in "lr": scale_rot(C, "arm_" + s, .8); C.add("fore_" + s, HINGE[s] * 12 * D2R)
    fingers(C, (4, 10, 14, 20, 24), (4, 12, 18, 16, 28), 10, 8); finger_life(C, 13, 5.); C["breath"] = breathing(n, 3.4, 15, True, .8, .6); overlap(C, inertia=.6); C = start_left(C); return finish(C)

@clip("Walk_Investigate", True, .80, "CMU 77_15")
def walk_investigate():
    """walks while the head sweeps from side to side, faster and slower than the feet, and stops on something twice"""
    C = gait("77_15", 187, 256, 3.2, .80, 12); posture(C, 18, -4, (8, 0, 0), .12, (-9, 4)); n = C.n; t = np.arange(n) / (n - 1)
    P = [(0, 5), (.28, 34), (.78, 41), (.95, 37), (1.35, -8), (1.62, -39), (2.22, -44), (2.50, -30), (2.85, 2), (3.2, 5)]; y = keys(n, P)[:, 0]; y = spring(y, 1.6, .6, True); C["head"] = C["head"] + np.stack([.10 * np.abs(np.sin(np.pi * t * 2)), -.20 * y * D2R * 1., y * D2R], 1)
    C["sp2"] = C["sp2"] + np.outer(spring(y, .8, .8, True) * D2R * .28, Z); fingers(C); finger_life(C, 23, 4.); C["breath"] = breathing(n, 1.6, 25, True, .5); overlap(C, head=(3.5, 1.)); C = start_left(C); return finish(C)

@clip("Run_Chase", True, 3.85, "CMU 16_35", "A_Wit_Run")
def run_chase():
    """falls forward and catches itself; the long arms reach ahead one after the other"""
    R = retarget("16_35", vt=1.3, zt=.05); L = make_loop(R, 7, 31, 6); L2 = L.take(np.concatenate([np.arange(L.n - 1), np.arange(L.n)])); L2.loop = True; adv = L.adv
    for q in ("pel_p", "ft_l", "ft_r"): L2.c[q][L.n - 1:, 1] += adv
    L2.adv = 2 * adv; C = treadmill(L2, 3.85, 1.7333333); C.note = R.note; n = C.n; posture(C, 20, -16, (6, 0, 0), .12, (-6, 4), 10); C["sp"] = C["sp"] + deg(16, 0, 0); C["pel_r"] = C["pel_r"] + deg(8, 0, 0); C.add("pel_p", [0, 0, -.05])
    for s in "lr": scale_rot(C, "arm_" + s, 1.15); rot_add(C, "arm_" + s, deg(-22, 0, 0)); C["fore_" + s] = C["fore_" + s] * .62; scale_rot(C, "hand_" + s, .5); spread(C, s, 9, 17)
    C["head"] = C["head"] + deg(0, 0, 0) + np.stack([wob(n, .05, .6, 2.5, 31, True), wob(n, .09, .6, 1.8, 32, True), wob(n, .05, .6, 2, 33, True)], 1); fingers(C, (4, 8, 12, 14, 20), (4, 14, 18, 20, 24), 13, 11); finger_life(C, 33, 7.); C["breath"] = breathing(n, .58, 35, True, 0., 1.)
    overlap(C, arm=(2.6, .55), fore=(3.4, .5), hand=(4, .5), inertia=.25, fing=(5, .5)); C = start_left(C); return finish(C)

@clip("Retreat", True, 1.05, "CMU 136_09", "A_Wit_Retreat")
def retreat():
    """goes away bent low and hurried, the head stays turned back over the left shoulder"""
    C = gait("136_09", 143, 219, 2.8, 1.05, 12); posture(C, 14, 0, (4, -14, 58), .10, (-9, 6)); n = C.n; C["sp2"] = C["sp2"] + deg(0, 0, 18); C["neck"] = C["neck"] + deg(0, 0, 22); y = wob(n, 9, .3, .8, 41, True); C["head"] = C["head"] + np.outer(y, Z) * D2R
    fingers(C); finger_life(C, 43, 4.); C["breath"] = breathing(n, 1.2, 45, True, .1); overlap(C); C = start_left(C); return finish(C)

def make(name):
    """-> Clip, list of poses with skirt"""
    np.random.seed(0); C = NAMES[name](); PP = [solve(C, f) for f in range(C.n)]
    if C.loop:
        for k, v in C.c.items(): 
            if k != "root_y": v[-1] = v[0]
        PP[-1] = solve(C, 0)
    bake(PP, C); return C, PP
