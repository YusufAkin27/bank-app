# KOR NOKTA .blend format (V05)

Binding for every agent that saves a `.blend` under `KorNokta/Blender/`. The owner renders these files with
`KorNokta/Scripts/RENDER_4K.bat`, `build_delivery.py` checks them. Use the helper, it writes everything below:

```python
import sys; sys.path.insert(0, ".../KorNokta/Scripts")
import blend_shots as bsh
bsh.state("PowerCut", hide=["Fluoro_*"], set=[["Object:Lamp_Emergency", "data.energy", 40.0]])
bsh.shot("V05_10_PowerCut", camera="Cam_Main", state="PowerCut")
bsh.save("V05/Koridor_V05.blend")        # relative paths, AgX check, saves; returns a list of problems
```

Check any time: `python3 KorNokta/Scripts/blend_shots.py KorNokta/Blender/V05/X.blend` (opens the file, changes nothing).

## 1. Files
| Folder in `KorNokta/Blender/` | Content |
|---|---|
| `V05/` | assembled corridor scene(s), `Koridor_V05.blend` |
| `Environment/`, `Props/` | one file per hero asset: `Wheelchair.blend`, `Door207.blend`, ... |
| `Characters/` | `Witness.blend`, `Player.blend` (mesh, rig, cloth, controls) |
| `Animations/` | `Witness_Anims.blend`, `Player_Anims.blend`: one Action per clip, name = `A_Wit_<Action>` / `A_Ply_<Action>`, "fake user" on |
| `Materials/` | shared material library |

- Saved with Blender 5.x, compressed. Keep a file under 100 MB (GitHub limit). No linked libraries: append instead.
- Textures: external, **relative**, pointing at `SourceArt/Textures/`. Never point at `KorNokta/Textures` (generated copy) and
  never at a temp folder. Textures that exist nowhere else: save them to `SourceArt/Textures/` first, or pack them.
- 1 unit = 1 m, Z up, metric. Scale and rotation applied. Object names = asset names (`SM_*`, `SK_*`).
- Moving parts are separate objects. Origin on the physical axis, parented to the fixed part, rest pose = closed / straight.
- Normal maps are DirectX (green down) on disk. In Blender flip green in the shader (`bslib.make_material` does). N, ORM, M, H = `Non-Color`; BC, E = `sRGB`.

## 2. Colour and render settings
Scene saved with Cycles, view transform **AgX**, look `AgX - Medium High Contrast` or `None`, and the exposure of the normal state.
The 4K script sets device, samples, denoiser, resolution and output path. It keeps light bounces, clamping, colour and compositor from the file.

## 3. `bs_shots` (what to render)
JSON list in a text block named `bs_shots` (or, equally valid, a string in the scene custom property `bs_shots`):
```json
[{"output":"V05_01_RefCamera", "camera":"Cam_Main", "state":"Normal"},
 {"output":"V05_12_WitnessFar", "camera":"Cam_Main", "state":"WitnessFar", "frame":12, "exposure":0.3, "samples":1024}]
```
| Key | Required | Meaning |
|---|---|---|
| `output` | yes | file name without `.png`, unique in the whole project, see section 5 |
| `camera` | yes | name of a camera object in the file |
| `state` | yes | `Normal` or a name from `bs_states` |
| `folder` | no | folder name; default from the number (section 5) |
| `frame` | no | frame to show (default: current frame of the file) |
| `action` | no | `"Armature:Action"`, assigned to that object before rendering |
| `exposure` | no | added to the exposure of the file (EV) |
| `samples` | no | upper sample limit, 256-1024 (default 512) |
| `res` | no | default `[3840, 2160]` |
| `override` | no | `"clay"` (grey model) or `"wire"` (topology lines): the script replaces the materials |
| `frames` | no | `[first, last]`: image sequence at 1920x1080 for a video; rendered only with `--sequences` |

## 4. `bs_states` (how a state differs from the saved file)
The file is saved in state `Normal`. Every other state is a list of differences; the script applies them, renders, and restores the old values.
```json
{"FlashlightOn": {"show":["Flash_*"], "hide":[], "set":[]},
 "PowerCut":     {"hide":["C:Lights_Mains"], "show":["C:Lights_Emergency"],
                  "set":[["Material:MI_Hero_Tube","node_tree.nodes[\"Emission\"].inputs[\"Strength\"].default_value",0.0],
                         ["Scene:","view_settings.exposure",1.5]]}}
```
- `show` / `hide`: render visibility. Object names, `*` allowed; `C:Name` = collection.
- `set`: `["Type:Name", "data path", value]`. Type: Object, Light, Material, World, Collection, Camera, Scene (`"Scene:"` = active scene).
  The data path is the one Blender shows with right click > Copy Data Path.
- Fixed state names: `Normal, FlashlightOn, FlashlightOff, PowerCut, Lightning, WitnessFar, WitnessNear, Cutaway`. More are allowed.

## 5. Output names (numbers = V05_BRIEF section 19)
`V05_<number>_<Name>`, exactly these (number = V05_BRIEF section 19; 48-50 are made by `compare_v05.py`):

- `V05_Corridor`: 01_RefCamera 02_FromFarEnd 03_Middle 04_WindowClose 05_FloorClose 06_WallPaint 07_Ceiling 08_FlashlightOn 09_FlashlightOff 10_PowerCut 11_Lightning 12_WitnessFar 13_WitnessNear 14_Cutaway
- `V05_Props`: 15_Wheelchair 16_WheelMechanism 17_Radiator 18_WindowRain 19_Door207 20_DoorHandle 21_Fluorescent 22_ForestOutside
- `V05_Characters`: 23_WitnessFront 24_WitnessBack 25_WitnessRight 26_WitnessLeft 27_WitnessTop 28_WitnessBottom 29_WitnessHead 30_WitnessNeck 31_WitnessHands 32_WitnessFeet 33_WitnessCloth 34_WitnessWire 35_WitnessClay 36_WitnessRig 40_WitnessSilhouette 41_PlayerHandRight 42_PlayerHandLeft 43_PlayerJacket 44_PlayerFlashlightGrip 45_PlayerDoorOpen 46_PlayerInspect 47_PlayerFPS
- `V05_Animations`: 37_WitnessWalk 38_WitnessRun 39_WitnessAttack (contact sheet as the still; add a `frames` shot `V05_X_<Clip>` for the video)

Extra views: `V05_X_<Name>` plus a `folder`.

Renders made here: `KorNokta/Renders/<folder>/<output>.png`. The owner's 4K renders go to `KorNokta/Renders/4K/<folder>/<output>.png`.

Armatures, bones and IK targets do not render in Cycles: for rig pictures put small meshes on the bones, or save a sheet as a picture yourself.

## 6. What the Unreal import reads (`SourceArt/Manifests/meshes_*.json`)
- **Moving parts.** `SM_Prop_Wheelchair` stays the complete mesh. Its parts are extra meshes with their own FBX and manifest entry (with `min_cm` / `max_cm`),
  pivot on the axis, listed in the complete mesh. All values in the UE frame of the complete mesh, cm; first entry = fixed body; `spin` = turns all the way round:
  ```json
  "assembly": [{"name":"Body", "asset":"SM_Prop_Wheelchair_Body", "loc":[0,0,0]},
               {"name":"WheelL", "asset":"SM_Prop_Wheelchair_WheelL", "loc":[-10.2,-28.5,30.5], "parent":"Body", "axis":"Y", "spin":true},
               {"name":"FootrestL", "asset":"SM_Prop_Wheelchair_FootrestL", "loc":[22,-15,18], "parent":"Body", "axis":"Y", "limits":[-90,0]}]
  ```
  Doors: `SM_Hos_DoorFrame`, `SM_Hos_DoorLeaf*` (pivot = hinge axis, leaf along +X), `SM_Hos_DoorHandle` (pivot = spindle) as they are now.
- **Animations.** Entries in `"animations"` of the skeletal mesh: `"A_Wit_Idle_Normal":{"file":"Meshes/Characters/A_Wit_Idle_Normal.fbx","fps":30,"loop":true,"seconds":6.0,"root_motion":false}`.
  Witness: `A_Wit_` + the 25 names of brief section 15. Player: `A_Ply_` + `Idle Walk Run Flashlight_Hold Flashlight_Toggle Battery_Change Door_Grip Door_Push Drawer_Open
  Key_Use Pickup Photo_Inspect Document_Read Locker_Hide Recoil`. The old names the C++ code plays (`A_Wit_Idle`, `A_Wit_Walk`, ...) are filled from the new clips when their files are gone.
- **LODs.** `"lods":["Meshes/Characters/SK_Witness_LOD1.fbx", ...]` with the same skeleton. Without the key Unreal reduces the mesh itself; `[]` = no LODs.
- **Cloth.** `"cloth":{"slot":"MI_Wit_Cloth","max_distance_cm":12}` plus the mask in the red vertex colour of the FBX: 0 pinned, 255 free.
- **Collision.** `UCX_<mesh>_NN` hulls inside the FBX, or `"collision_file"`.
- Check: `python3 Tools/Editor/bs_setup.py --dry-run` and `python3 Tools/Editor/check_textures.py T_Wit` (normal direction, ORM order, sizes).
