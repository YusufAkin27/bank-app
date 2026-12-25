# Handover, characters (V05)

Written 2026-12-25. Two jobs leave the character agent here:

| Files | New owner |
|---|---|
| `rig.py`, `wit_anim.py`, `step06_wit_export.py anims`, `A_Wit_*.fbx`, `animations` map in the manifest | animation agent (V05 brief, section 15) |
| `step10`–`step14`, `texbake.py`, `preview_player.py`, `T_Ply_*`, `SK_Player*`, `MI_Ply_*` | player agent (section 14) |
| `step00`–`step05`, `step06 mesh` / `silhouette`, `chlib.py`, `uvpack.py`, `clothsim.py`, `look.py`, `preview.py`, `T_Wit_*`, `MI_Wit_*` | character agent (sections 11–13) |

`chlib.py`, `look.py`, `preview.py`, `clothsim.py` are imported by everybody: copy a function instead of changing it.
`step13` imports `manifest, bounds, fresh, OUT` from `step06_wit_export`. `manifest()` merges by key but does not lock: do not run two exports at once.

## Conventions
- Work space: metres, Z up, character faces -Y, left side = +X. FBX is authored in centimetres (scene scale 0.01, identity node transforms, armature object `Armature`), so no 100x root scale. In UE the mesh faces +Y in component space; the C++ uses mesh yaw -90.
- Numpy rig: at rest every bone rotation is the identity, so all rotations are world-axis rotations around the joint. Bone roll only matters inside `build_armature`.
- Intermediate files: `/tmp/bs_char_cache` (env `BS_CHAR_CACHE`). It is not in git; everything can be regenerated.
- Heavy jobs: `Tools/slot.sh python3 stepXX.py`.

## Rebuild
```
cd Tools/Blender/characters
python3 step00_fetch_base.py          # only if data/mh_base.npz is missing (CC0 base, see data/MPFB2_LICENSE_CC0.md)
sh run_witness_shape.sh               # steps 01-04 -> wit_low.npz (about 5 min on a busy machine; step 03 is the cloth solve)
python3 step05_wit_textures.py 2048   # T_Wit_*
python3 step06_wit_export.py mesh|silhouette|anims|all
python3 step10_ply_body.py; python3 step11_ply_cloth.py; python3 step12_ply_build.py
python3 step13_ply_export.py tex 2048 [jacket lower gear hands]; python3 step13_ply_export.py mesh
python3 step14_ply_head.py 2048       # never run so far
python3 verify_characters.py [name filter]
```

## Witness skeleton (69 bones, stable: names and rest pose will not change)
`root, pelvis, spine_01..05, neck_01, neck_02, head, jaw`, and per side `_l/_r`:
`clavicle, upperarm, lowerarm, hand, thumb|index|middle|ring|pinky _01.._03, thigh, calf, foot, ball`,
plus skirt chains `tunic_{fl,fr,sl,sr,bl,br}_01 -> _02` (children of pelvis).
`wit_low.npz` holds `V T U mat W bones jh jt` (67 bones; `load_rig()` adds `root` and `jaw`, which has no weights: there is no mouth).
When the mesh changes, the character agent re-binds weights, re-exports `SK_Witness.fbx` and tells the animation agent. Clips hold bones only, so they stay valid.

## rig.py (working)
`Rig`, `Pose` (`turn`, `aim`, `limb` = two-bone IK with a pole, `set_rot`, `skinmat`), `Rig.skin` (LBS preview), `build_armature`, `make_mesh`, `fbx`, `key_action`.
No control rig exists: no IK or pole-target bones in Blender, IK is solved in numpy and baked to FK keys. `fbx()` must keep its `view_layer.update()`; without it the mesh was silently dropped from the file.

## wit_anim.py (working, quality first pass)
`Wit.build(params)` turns a parameter dictionary into a pose, `CLIPS` maps clip name to function, loop flag and speed; `bake_tunic` runs a small verlet chain for the skirt bones.
Clips exported 17:03 from the current parameters: A_Wit_Idle 6.0 s, Walk 1.6 s (105 cm/s), Run 0.8 s (385), Search 6.0 s, Observe 8.0 s, Attack 1.2 s, InspectLocker 3.2 s, Retreat 1.4 s (105).
Verifier on those files: 0 failures (loop gap 0.000, lowest point 0, stance slide at most 0.9 cm/s in loops, Attack steps 16 cm/s mean).
The C++ relies on: Attack wind-up 0.6 s, InspectLocker look at 1.7 s, WalkClipSpeed 105, RunClipSpeed 385, Retreat uses the walk speed.
Known problems
- Run arm swing and the InspectLocker hand target were changed just before the last export and have NOT been looked at since. `character_witness_anim_sheet.png` shows the older version and the older body.
- Motion was judged from still sheets only, never from a video.
- Clip names differ from the 25 names of the V05 brief; the C++ and `Tools/Editor/bs_characters.py` expect the `A_Wit_*` names.
- Run leg reach is 1.012 of the leg length on the longest frame (IK clamps it): a slight knee snap is possible.
- Fingers have no delay against the hand, breathing is regular, scapulae do not slide.
- Weights are the donor's weights re-proportioned and smoothed; no corrective shapes at elbow, shoulder or wrist.

## Player, steps 10-14 (unfinished)
- step10 body (1.80 m, relaxed A pose), step11 cloth solve for jacket, jeans and sweater, step12 parts and atlas UVs, step13 textures and FBX, step14 head.
- Edited at 17:25 for the leather feedback: jacket noise displacement removed, sleeves smoothed, fewer and larger folds, double-stitched cuff, sparse rain beads, less orange hands, dirtier nails. step12 was rebuilt with it. `T_Ply_Jacket_{BC,N,ORM}` are baked at 2K from it, but nobody has looked at them on the model yet. The hand bake was stopped before it wrote anything.
- `character_player_arms_fp.png` is the OLD version the feedback was about.
- `preview_player.py` has a new `grip()` and `torch()` (right hand closed round a torch, preview prop only). Never run.
- Not in the repository yet: `T_Ply_Lower/Gear/Hands/Head/Hair/Eye`, `SK_PlayerBody/Arms/Head.fbx`, any `A_Arms_*` / `A_Body_*` clip.
- Known problems: a dark slit at the left cuff return (cuff smoothing may have fixed it, unchecked); the brief allows rebuilding the arms from scratch.
- The game expects `/Game/BlindSpot/Characters/Player/SK_PlayerBody, SK_PlayerHead, SK_PlayerArms` on one shared skeleton (`"skeleton": "SK_PlayerBody"`), same origin between the feet. The bone set is the Witness list without `tunic_*`.
- `T_Ply_Jacket` and the FBX must come from the same step12 build, otherwise UVs do not match.

SK_Elif was requested earlier and has not been started.
