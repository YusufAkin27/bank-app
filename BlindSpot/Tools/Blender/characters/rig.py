"""Numpy rig: hierarchy, FK, two-bone IK, linear blend skinning, and the FBX side (armature, actions, export).

Poses are built from component-space edits, exactly like BSPlayerAnimInstance does it in the game.
Rest frames: every bone's local axes are the armature axes in the numpy rig (rotation = identity at rest), so all
rotations below are plain world-axis rotations around the joint. Blender/UE bone roll does not matter for that.
"""
import bpy
from mathutils import Matrix, Quaternion, Vector
from chlib import *


EXTRA_PARENT = {}      # helper bones of the V05 Witness rig, filled by Tools/Blender/anim/wrig.py

def parent_map(bones):
    p = {}
    ch = ["root", "pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"]
    for a, b in zip(ch[:-1], ch[1:]): p[b] = a
    p["root"] = None; p["jaw"] = "head"
    for c in ("_l", "_r"):
        for a, b in (("clavicle", "spine_05"), ("thigh", "pelvis")): p[a + c] = b
        for a, b in (("upperarm", "clavicle"), ("lowerarm", "upperarm"), ("hand", "lowerarm"), ("calf", "thigh"), ("foot", "calf"), ("ball", "foot")): p[a + c] = b + c
        for f in ("thumb", "index", "middle", "ring", "pinky"):
            p["%s_01%s" % (f, c)] = "hand" + c; p["%s_02%s" % (f, c)] = "%s_01%s" % (f, c); p["%s_03%s" % (f, c)] = "%s_02%s" % (f, c)
    for b in bones:
        if b.startswith("tunic_"): p[b] = "pelvis" if b.endswith("_01") else b[:-1] + "1"
        elif b in EXTRA_PARENT: p[b] = EXTRA_PARENT[b]
        elif b not in p: raise KeyError(b)
    return {b: p[b] for b in p if b in bones}


class Rig:
    def __init__(self, bones, jh, jt):
        self.bones = list(bones); self.h = {b: np.array(jh[i], float) for i, b in enumerate(bones)}; self.t = {b: np.array(jt[i], float) for i, b in enumerate(bones)}
        self.p = parent_map(self.bones); self.order = []
        def add(b):
            if b not in self.order:
                if self.p[b]: add(self.p[b])
                self.order.append(b)
        for b in self.bones: add(b)
        self.kids = {b: [c for c in self.order if self.p[c] == b] for b in self.order}

    def pose(self): return Pose(self)

    def skin(self, P, V, W, wb):
        """LBS. wb: bone name per weight column"""
        H = np.concatenate([V, np.ones((len(V), 1))], 1); O = np.zeros_like(V)
        for j, b in enumerate(wb):
            w = W[:, j]; m = w > 0
            if m.any(): O[m] += w[m, None] * (H[m] @ P.skinmat(b).T)[:, :3]
        return O


class Pose:
    """component rotation R[b] and joint position X[b]; edits rotate a bone and everything below it"""
    def __init__(self, rig):
        self.g = rig; self.R = {b: np.eye(3) for b in rig.order}; self.X = {b: rig.h[b].copy() for b in rig.order}

    def _sub(self, b):
        st = [b]; out = []
        while st: x = st.pop(); out.append(x); st += self.g.kids[x]
        return out

    def turn(self, b, axis, deg=None):
        """rotate b (and children) about its joint by a world axis/angle or a matrix"""
        M = axis if deg is None else axis_rot(axis, deg); o = self.X[b].copy()
        for c in self._sub(b): self.R[c] = M @ self.R[c]; self.X[c] = o + M @ (self.X[c] - o)
        return self

    def move(self, b, d):
        for c in self._sub(b): self.X[c] = self.X[c] + d
        return self

    def tip(self, b): return self.X[b] + self.R[b] @ (self.g.t[b] - self.g.h[b])

    def aim(self, b, child, direction):
        cur = self.X[child] - self.X[b]
        return self.turn(b, rot_between(cur, direction))

    def limb(self, up, lo, end, goal, pole, stretch=.998):
        a, b, c = self.X[up], self.X[lo], self.X[end]; U, L = np.linalg.norm(b - a), np.linalg.norm(c - b)
        to = np.asarray(goal, float) - a; D = np.linalg.norm(to); d = to / max(D, 1e-9); r = np.clip(D, abs(U - L) + 1e-3, (U + L) * stretch)
        s = np.asarray(pole, float) - d * (pole @ d); s = norm(s); al = (U * U - L * L + r * r) / (2 * r); h = np.sqrt(max(0, U * U - al * al))
        J = a + d * al + s * h; self.aim(up, lo, J - a); self.aim(lo, end, a + d * r - self.X[lo]); return self

    def set_rot(self, b, M): return self.turn(b, M @ self.R[b].T)

    def skinmat(self, b):
        M = np.eye(4); M[:3, :3] = self.R[b]; M[:3, 3] = self.X[b] - self.R[b] @ self.g.h[b]; return M


# -------------------------------------------------------------------------------- Blender / FBX side
# Scene is authored in centimetres (unit scale 0.01) with identity node transforms, so nothing carries a 100x scale.
CM = 100.0

def build_armature(rig, name="Armature"):
    sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = .01
    ad = bpy.data.armatures.new(name); ao = bpy.data.objects.new(name, ad); bpy.context.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; ao.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
    for b in rig.order:
        e = ad.edit_bones.new(b); h, t = rig.h[b] * CM, rig.t[b] * CM
        if np.linalg.norm(t - h) < .5: t = h + np.array([0, 0, 1.])
        e.head = h; e.tail = t
        # hinge-friendly roll: Z of every bone points to the character's front where possible
        d = norm(t - h); f = np.array([0, -1., 0]) if abs(d[1]) < .8 else np.array([0, 0, 1.]); e.align_roll(Vector(f))
        if rig.p[b]: e.parent = ad.edit_bones[rig.p[b]]
    bpy.ops.object.mode_set(mode="OBJECT"); return ao

def make_mesh(name, V, T, U, mat, mats, W, wb, ao, normals=None):
    me = bpy.data.meshes.new(name); me.from_pydata((V * CM).tolist(), [], T.tolist())
    for m in mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set("material_index", np.asarray(mat, np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", U.ravel()); me.validate(); me.update()
    if normals is not None: me.normals_split_custom_set_from_vertices(normals.tolist())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for j, b in enumerate(wb):
        ix = np.nonzero(W[:, j] > 0)[0]
        if len(ix):
            g = o.vertex_groups.new(name=b)
            for i in ix: g.add([int(i)], float(W[i, j]), "REPLACE")
    o.parent = ao; m = o.modifiers.new("Armature", "ARMATURE"); m.object = ao; return o

def fbx(path, objs, anim=False):
    bpy.context.view_layer.update()        # newly linked objects are missing from view_layer.objects until this runs
    for o in bpy.context.view_layer.objects: o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    if {o.name for o in bpy.context.selected_objects} != {o.name for o in objs}: raise RuntimeError("FBX selection incomplete: " + path)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", axis_forward="Y", axis_up="Z",
        object_types={"ARMATURE", "MESH"}, use_mesh_modifiers=False, mesh_smooth_type="FACE", use_tspace=False, add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
        use_armature_deform_only=False, bake_anim=anim, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
        bake_anim_step=1.0, bake_anim_simplify_factor=0.0, path_mode="STRIP", embed_textures=False)

def key_action(ao, rig, name, frames, fps=30):
    """frames: list of Pose. Writes one action, first frame = 0."""
    sc = bpy.context.scene; sc.render.fps = fps; sc.render.fps_base = 1.0; sc.frame_start = 0; sc.frame_end = len(frames) - 1
    if ao.animation_data and ao.animation_data.action: ao.animation_data.action = None
    ad = ao.animation_data_create(); act = bpy.data.actions.new(name); ad.action = act
    rest = {b: ao.data.bones[b].matrix_local.copy() for b in rig.order}; last = {}
    Qs = {b: np.zeros((len(frames), 4)) for b in rig.order}; Ls = {b: np.zeros((len(frames), 3)) for b in rig.order}
    for f, P in enumerate(frames):
        S = {}
        for b in rig.order:
            M = Matrix(P.skinmat(b).tolist()); M.translation = M.translation * CM; S[b] = M @ rest[b]
            p = rig.p[b]; loc = (rest[p].inverted() @ rest[b]).inverted() @ (S[p].inverted() @ S[b]) if p else rest[b].inverted() @ S[b]
            l_, q, _ = loc.decompose();
            if b in last and q.dot(last[b]) < 0: q = -q
            last[b] = q.copy(); Qs[b][f] = q[:]; Ls[b][f] = l_[:]
    for b in rig.order:
        pb = ao.pose.bones[b]; pb.rotation_mode = "QUATERNION"
        pb.keyframe_insert("rotation_quaternion", frame=0, group=b); pb.keyframe_insert("location", frame=0, group=b)
    fcs = {}
    for lay in act.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves: fcs[(fc.data_path, fc.array_index)] = fc
    n = len(frames)
    for b in rig.order:
        for path, A in (('pose.bones["%s"].rotation_quaternion' % b, Qs[b]), ('pose.bones["%s"].location' % b, Ls[b])):
            for k in range(A.shape[1]):
                fc = fcs[(path, k)]; fc.keyframe_points.add(n - 1); co = np.zeros(n * 2); co[::2] = np.arange(n); co[1::2] = A[:, k]
                fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", np.ones(n, np.int32)); fc.update()
    return act
