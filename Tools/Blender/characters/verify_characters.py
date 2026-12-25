"""Re-imports every FBX named in meshes_characters.json with bpy and checks it against the manifest and the project rules.
Checks: file present, scale (armature/mesh height in cm, no scale on nodes), bone names + parents, weights (max 4, sum 1, no unweighted
vertex), slots, UVs, triangle count; per clip: length, fps, bone tracks, still root, loop closure (pose and velocity), floor penetration and stance slide
of the skinned mesh, compared with the declared ground speed. Exit code 1 on any failure. usage: verify_characters.py [name filter]"""
import sys, json, re
from chlib import *
ART = os.environ.get("BS_CHAR_ART", os.path.join(REPO, "SourceArt")); MANP = os.environ.get("BS_CHAR_MAN", MAN_OUT)
M = json.load(open(MANP + "/meshes_characters.json")); flt = sys.argv[1] if len(sys.argv) > 1 else ""
CORE = ["root", "pelvis"] + ["spine_0%d" % i for i in range(1, 6)] + ["neck_01", "neck_02", "head"] + [b + s for s in ("_l", "_r") for b in ["clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball"] + ["%s_0%d" % (f, i) for f in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2, 3)]]
bad = []; 
def check(name, ok, what):
    if not ok: bad.append((name, what)); print("  FAIL", what)
    return ok
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.scale_length = .01
    bpy.ops.import_scene.fbx(filepath=path, use_anim=True, ignore_leaf_bones=False, automatic_bone_orientation=False)
    O = bpy.context.scene.objects; return next((o for o in O if o.type == "ARMATURE"), None), [o for o in O if o.type == "MESH"]
def arr(o, attr, seq, k): a = np.zeros(len(seq) * k); seq.foreach_get(attr, a); return a.reshape(-1, k)
def world_verts(o): M_ = np.array(o.matrix_world); return arr(o, "co", o.data.vertices, 3) @ M_[:3, :3].T + M_[:3, 3]

def raw_scales(path):
    """Lcl Scaling and UnitScaleFactor straight from the binary, before any importer tidies them up"""
    from io_scene_fbx import parse_fbx
    root, _ = parse_fbx.parse(path); out = []; unit = None
    for e in root.elems:
        if e.id == b"GlobalSettings":
            for p in [x for x in e.elems if x.id == b"Properties70"][0].elems:
                if p.props[0] == b"UnitScaleFactor": unit = p.props[4]
        if e.id == b"Objects":
            for m in e.elems:
                if m.id == b"Model":
                    for q in m.elems:
                        if q.id == b"Properties70":
                            for p in q.elems:
                                if p.props[0] == b"Lcl Scaling": out.append((m.props[1].split(b"\0")[0].decode(), p.props[4:7]))
    return unit, [s for s in out if max(abs(v - 1) for v in s[1]) > 1e-3]

SK = {}; FACE = {}
for name, e in M.items():
    if "file" not in e: check(name, False, "no file in manifest"); continue
    p = os.path.join(ART, e["file"])
    if not check(name, os.path.exists(p), "file missing " + e["file"]): continue
    if flt not in name and not any(flt in a for a in e.get("animations", {})): continue
    print(name); u, sc = raw_scales(p); check(name, u is not None and abs(u - 1) < 1e-6, "UnitScaleFactor %s (want 1 = cm)" % u); check(name, not sc, "scaled nodes %s" % sc[:3])
    ao, ms = load(p)
    if not check(name, len(ms) == 1, "%d mesh objects in the file" % len(ms)): continue
    o = ms[0]; V = world_verts(o); o.data.calc_loop_triangles(); nt = len(o.data.loop_triangles); size = V.max(0) - V.min(0)
    # importer may express cm as metres: normalise with the unit factor it applied
    k = 1. if size.max() > 5 else 100.; V = V * k; size = size * k
    check(name, nt == e["triangles"], "triangles %d, manifest %d" % (nt, e["triangles"])); check(name, np.abs(np.sort(size) - np.sort(e["bounds_cm"])).max() < 1, "bounds %s vs %s" % (size.round(1), e["bounds_cm"]))
    check(name, bool(o.data.uv_layers), "no UVs"); slots = [re.sub(r"\.\d+$", "", m.name) for m in o.data.materials]; check(name, slots == e["slots"], "slots %s" % slots); check(name, not np.isnan(V).any(), "NaN positions")
    ar = arr(o, "area", o.data.polygons, 1)[:, 0]; print("  tris", nt, "size cm", size.round(1), "z min", V[:, 2].min().round(2), "slots", slots, "zero-area", int((ar <= 0).sum()))
    if e.get("type") != "skeletal": continue
    if not check(name, ao is not None, "no armature"): continue
    B = {b.name: (b.parent.name if b.parent else None) for b in ao.data.bones}; miss = [b for b in CORE if b not in B]
    check(name, not miss, "missing bones %s" % miss); check(name, [b for b, q in B.items() if q is None] == ["root"], "roots %s" % [b for b, q in B.items() if q is None]); check(name, not [b for b in B if b.endswith("_end")], "leaf bones")
    gn = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(gn))); cnt = np.zeros(len(W), int)
    for i, v in enumerate(o.data.vertices):
        for g in v.groups:
            if g.weight > 0: W[i, g.group] = g.weight; cnt[i] += 1
    check(name, cnt.max() <= 4, "max influences %d" % cnt.max()); check(name, cnt.min() > 0, "%d unweighted vertices" % (cnt == 0).sum()); check(name, abs(W.sum(1) - 1).max() < 2e-3, "weight sum error %.4f" % abs(W.sum(1) - 1).max()); check(name, all(g in B for g in gn), "groups without bones")
    print("  bones", len(B), "max influences", cnt.max(), "weight sum err %.5f" % abs(W.sum(1) - 1).max())
    AW = np.array(ao.matrix_world); H = {b.name: np.array(ao.data.bones[b.name].matrix_local) for b in ao.data.bones}; SK[name] = (V, W, gn, {b: AW @ m for b, m in H.items()}, k, B)
    # facing is measured on the feet; FBX -Y becomes +Y in the UE component space (importer negates Y), which the C++ expects
    X_ = SK[name][3]; face = sum(X_["ball_" + c][:3, 3] - X_["foot_" + c][:3, 3] for c in "lr"); face[2] = 0; face /= np.linalg.norm(face); FACE[name] = face
    check(name, face[1] < -.95, "faces %s in the file, expected -Y" % face.round(2)); check(name, X_["hand_l"][0, 3] > 0 > X_["hand_r"][0, 3], "left hand is not on +X"); print("  toes point to", face.round(2), "(UE: +Y)")

owner = lambda n, e: e.get("skeleton") if e.get("skeleton") in SK else n
for name, e in M.items():
    o0 = SK.get(owner(name, e))
    if name in SK and o0: check(name, all(b in o0[5] and o0[5][b] == q for b, q in SK[name][5].items()), "bones are not a subset of the shared skeleton"); check(name, all(np.abs(SK[name][3][b][:3, 3] - o0[3][b][:3, 3]).max() * o0[4] < .05 for b in SK[name][3] if b in o0[3]), "rest pose differs from the shared skeleton")
    for a, i in e.get("animations", {}).items():
        if flt not in name and flt not in a: continue
        p = os.path.join(ART, i["file"])
        if not check(a, os.path.exists(p), "file missing") or name not in SK: continue
        u, sc = raw_scales(p); ao, ms = load(p); V, W, gn, R, k, B = SK[name]
        if not check(a, ao is not None and ao.animation_data and ao.animation_data.action, "no action"): continue
        check(a, not sc, "scaled nodes"); s = bpy.context.scene; f0, f1 = ao.animation_data.action.frame_range; fps = s.render.fps / s.render.fps_base; secs = (f1 - f0) / fps
        check(a, abs(secs - i["seconds"]) < .002, "length %.3f s, manifest %.3f" % (secs, i["seconds"])); check(a, set(b.name for b in ao.data.bones) == set(B), "bone set differs from the mesh")
        n = int(round(f1 - f0)) + 1; VH = np.concatenate([V / k, np.ones((len(V), 1))], 1); inv = {b: np.linalg.inv(R[b]) for b in gn}; foot = [c for c, g in enumerate(gn) if g[:-2] in ("foot", "ball")]; fw = W[:, foot].sum(1) > .5; other = {}
        zmin = 9e9; Q = []; root = []; soles = {c: [] for c in "lr"}; sel = {c: np.nonzero((V[:, 2] < 1.2) & (W[:, [j for j, g in enumerate(gn) if g == "ball_" + c]].sum(1) > .5))[0] for c in "lr"}
        for f in range(n):
            s.frame_set(int(round(f0)) + f); PB = {b.name: np.array(ao.matrix_world @ b.matrix) for b in ao.pose.bones}; root.append(PB["root"][:3, 3] * k); O = np.zeros((len(V), 3))
            for j, g in enumerate(gn):
                m = W[:, j] > 0
                if m.any(): O[m] += W[m, j:j + 1] * (VH[m] @ (PB[g] @ inv[g]).T)[:, :3]
            O *= k; zmin = min(zmin, O[:, 2].min()); Q.append(O[::7]); [soles[c].append(O[sel[c]]) for c in "lr"]
        Q = np.array(Q); root = np.array(root); check(a, np.abs(root - root[0]).max() < .01, "root moves %.2f cm" % np.abs(root - root[0]).max()); check(a, zmin > -.6, "goes %.2f cm below the floor" % -zmin); msg = "z min %.2f" % zmin
        step = np.linalg.norm(np.diff(Q, axis=0), axis=2); check(a, step.max() > .05, "nothing moves")
        if i["loop"]:
            gap = np.linalg.norm(Q[-1] - Q[0], axis=1).max(); acc = np.linalg.norm(np.diff(Q, 2, axis=0), axis=2).max(1); seam = np.linalg.norm((Q[1] - Q[0]) - (Q[-1] - Q[-2]), axis=1).max()
            check(a, gap < .05, "loop gap %.3f cm" % gap); check(a, seam <= max(.3, acc.max() * 1.05), "velocity jump at the seam %.2f cm/frame (max inside %.2f)" % (seam, acc.max())); msg += ", loop gap %.3f, seam jerk %.2f/%.2f" % (gap, seam, acc.max())
        v = i.get("speed_cm_s", 0)
        if len(sel["l"]):
            err = []
            for c in "lr":
                S = np.array(soles[c]); d = np.diff(S, axis=0) * fps; on = (S[:-1, :, 2] < .8) & (S[1:, :, 2] < .8); flat = on.sum(1) > .25 * on.sum(1).max() if on.any() else np.zeros(len(on), bool)
                for f in np.nonzero(flat)[0]: vv = d[f][on[f]].mean(0); err.append(np.linalg.norm(vv[:2] + FACE[name][:2] / np.linalg.norm([0, FACE[name][1]]) * [0, v]))        # planted feet travel backwards relative to the measured facing
            err = np.array(err)
            if len(err): msg += ", stance slide mean %.1f max %.1f cm/s" % (err.mean(), err.max()); (check(a, err.mean() < max(6, .06 * v), "feet slide %.1f cm/s against %s" % (err.mean(), v)) if i["loop"] else None)
        print(" ", a, "%d frames %.2f s @%g" % (n, secs, fps), msg)
print("FAILURES: %d" % len(bad)); [print("  ", *b) for b in bad]; sys.exit(bool(bad))
