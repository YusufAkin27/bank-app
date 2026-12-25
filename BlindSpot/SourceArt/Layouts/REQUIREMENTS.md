# Layout requirements of the demo director, creature, horror director and audio

Owner: AI / Horror / Story / Audio module. Read by whoever writes `L_Forest.json`, `L_Hospital.json`, `L_Test_Corridor.json`
and by the Unreal map builder. ART_DIRECTION.md decides how things look; this file only decides what must exist and how it is named.

## 0. Rules for the map builder (important)
1. The runtime finds actors through **Actor Tags**. For every entry of `meshes`, `lights`, `decals`, `actors`, `volumes` add to `AActor::Tags`:
   its `id`, every string in its `tags`, and, if `variant` is set, `Variant.<variant>`.
2. `id` is unique per map. Actors with `variant` = `Ward_After` start inactive, `Ward_Before` start active.
3. Actors that a horror event moves, hides or swaps must be `Movable` (marked **M** below).
4. **Markers** (named points) are `class: "BSPatrolPoint"`, `props: {"Route":"Marker","Order":0}`. They render nothing. `loc` is on the floor;
   `rot` yaw is the direction the figure faces. Real patrol points use any other Route name.
5. Anything tagged/id'd with an `HT_` prefix is an optional horror target. `HT_Phone` and `HT_Phone_01` both match the target `HT_Phone`.
   When a target is missing, the event reports CanRun=false; nothing breaks, the game only has fewer events.
6. REQUIRED entries that are missing do not soft-lock the demo (each step has a fallback), but a warning is logged and the scene is weaker.

## 1. Sizes the Witness needs (2.25 m tall, stoops through doors)
- Nav agent: radius 34, height 196, max step 35, max slope 44. Clear door opening at least 95 x 205 cm; corridor side clearance at least 110 cm past props.
- `volumes` type `nav` must cover every walkable floor (forest path and yard included).
- Wherever the Witness stands (markers) the ceiling must be at least 235 cm; window markers need floor or a ledge exactly at the marker.

## 2. L_Forest (scenes 1-4)
| id | class | props / placement |
|---|---|---|
| `DemoDirector` | BSDemoDirector | `Section:"Forest"` |
| `CP_Road` | BSPlayerStart | `StartTag:"CP_Road"`, beside the driver door of the stopped car |
| `CP_Gate` | BSPlayerStart | `StartTag:"CP_Gate"`, on the path 4 m before the open gate |
| `CPV_Gate` | BSCheckpoint | `CheckpointId:"CP_Gate"`, spans the path at the gate, Extent about [150,400,200] |
| `Car` | BSVehicleActor | `bDriveIn:true`, final stop position, about 7 m before the tree |
| `Tree_Fallen` | mesh | fallen spruce, blocks the whole road (REF2) |
| `Pickup_Flashlight` | BSPickupActor | `ItemId:"Flashlight"`, `SetFlag:"Demo.HasFlashlight"`, inside the trunk of the stopped car |
| `Weather` | BSWeatherController | outdoor rain; there must be exactly one |
| `Trig_PathStart` | BSStoryTrigger | start of the narrow path right of the road, `SetFlag:"Demo.PathStarted"` |
| `Trig_PathSteps` | BSStoryTrigger | 30-40 % along the path, `SetFlag:"Demo.PathSteps"`; after it at least 25 m of path |
| `Trig_PathFigure` | BSStoryTrigger | 65-75 % along the path, `SetFlag:"Demo.PathFigure"` |
| `Mark_ForestFigure` | marker | between trees, 22-30 m in front of `Trig_PathFigure`, 15-30 degrees off the walking direction, clear line of sight |
| `Mark_ForestFigure_2` | marker | second choice, other side of the path |
| `Trig_Gate` | BSStoryTrigger | in the open gate, `SetFlag:"Demo.GateReached"` |
| `Door_Booth` | BSDoorActor | guard booth door, unlocked |
| `Doc_GuardLog` | BSReadableActor | `DocumentId:"Doc_GuardLog"`, on the booth desk |
| `Pickup_BoothKey` | BSPickupActor | `ItemId:"BoothKey"`, `SetFlag:"Demo.BoothSearched"`, in the booth, visible from the booth door |
| `Mark_UpperWindow` | marker **see note** | behind the lit window: 4th bay from the right, top floor; Witness stands between lamp and curtain, facing the yard |
| `Light_UpperWindow` | light | warm light of that room (tag it, the director switches it off after the figure is seen) |
| `Door_MainEntrance` | BSDoorActor | lit main entrance, `bLocked:true`, `RequiredKey:"None"` (never opens) |
| `Door_SideEntrance` | BSDoorActor | `bLocked:true`, `RequiredKey:"BoothKey"`; readable from the yard, small lamp above it |
| `Trig_EnterHospital` | BSStoryTrigger | directly **behind** `Door_SideEntrance` (vestibule at least 2 m deep, dark), `SetFlag:"Demo.UsedSideEntrance"`; starts the travel to L_Hospital |
| `Witness` | BSCreatureCharacter | `bStartHidden:true`, `Route:"None"`, anywhere below the terrain or out of view |

Areas (`volumes` type `area`): `Road`, `ForestPath`, `Yard`, `GuardBooth`. Emitters: `Amb_CarInterior` is driven by code, do not place it.
Note: `Mark_UpperWindow` must be seen from the area between the booth and the main entrance; 30-60 m distance.
Walking time targets: road 3 min, path 3 min, yard and booth 4 min.

## 3. L_Hospital (scenes 5-8)
Topology: side entrance -> **Lobby** -> **SecurityRoom** (off the lobby) and **WardCorridor** (REF1 corridor, 30 m or more).
The electrical room is at the **near** (lobby) end of the ward corridor or off its first 6 m. **Room 207** is off the corridor 8-14 m from the
electrical room door. The corridor's far end (red lamp) is at least 24 m from the electrical room door.

| id | class | props / placement |
|---|---|---|
| `DemoDirector` | BSDemoDirector | `Section:"Hospital"` |
| `CP_Lobby` | BSPlayerStart | 1.5 m inside the side entrance, facing the lobby |
| `CP_Security` | BSPlayerStart | in the security room, facing the REF3 desk |
| `CP_PowerBack` | BSPlayerStart | in the electrical room, facing the fuse panel |
| `CP_AfterHide` | BSPlayerStart | in room 207 in front of the wardrobe, facing the corridor door |
| `CPV_Security` | BSCheckpoint | `CheckpointId:"CP_Security"`, inside the security room door |
| `Door_SideEntrance` | BSDoorActor | `bStartOpen:true`, behind `CP_Lobby`; slams and locks |
| `Trig_LobbyIn` | BSStoryTrigger | 3.5 m in from that door, `SetFlag:"Demo.LobbyIn"` |
| `Doc_PatientRegister` | BSReadableActor | `DocumentId:"Doc_PatientRegister"`, `SetFlag:"Demo.RegisterRead"`, reception counter |
| `Door_Security` | BSDoorActor | unlocked, closed |
| `Door_Ward` | BSDoorActor | lobby -> ward corridor, unlocked (director locks it only while cameras are unread) |
| `Monitor_Main` | BSSecurityMonitor | REF3 CRT, `CameraIds:["Cam_1","Cam_2","Cam_3","Cam_4"]`, `bRevealMonitor:true` |
| `Cam_1` | BSSecurityCamera | `CameraId:"Cam_1"`: **the security room itself**, high rear corner, sees the desk, the player's back and 2 m behind him |
| `Cam_2`..`Cam_4` | BSSecurityCamera | `Cam_2` lobby, `Cam_3` ward corridor from the lobby end, `Cam_4` electrical room |
| `Mark_BehindPlayer` | marker | 110-140 cm behind the standing spot at the desk, faces the desk, visible for `Cam_1`, not reachable by furniture |
| `Pickup_Fuse10A` | BSPickupActor | `ItemId:"Fuse10A"`, nurse trolley or drawer in the ward corridor, 10-18 m from the lobby door |
| `Pickup_Fuse16A` | BSPickupActor | decoy, electrical room shelf |
| `Doc_FuseDiagram` | BSReadableActor | `DocumentId:"Doc_FuseDiagram"`, beside the panel |
| `Door_Electrical` | BSDoorActor | unlocked |
| `Puzzle_FusePanel` | BSFusePanelPuzzle | `PuzzleId:"Puzzle_FusePanel"`, `Circuit:"Ward"`, `RequiredFuses:["Fuse10A"]`, `SetFlag:"Demo.PowerRestored"` |
| `Mark_CorridorEnd` | marker | far end of the corridor under the red lamp, faces the electrical room; at least 24 m away |
| `Mark_CorridorEnd_2` | marker | side room or bend near the far end, not visible from the electrical room door (used when the player is looking) |
| `Mark_Retreat_1`, `Mark_Retreat_2` | marker | places the Witness leaves to: around a corner or in a closed-off side room, navigable |
| `Door_207` | BSDoorActor | `DoorId:"207"`, `bStartOpen:true`, `MaxAngle:108`; closing it must fully hide the corridor from inside 207 |
| `Hide_207_Wardrobe` | BSHidingSpot | `HidingType:"Locker"`; the dark two-door wooden **wardrobe** of REF11, corner at the foot of the bed near the corridor door. The gap between its doors must show bed, window light on the floor and the room door; 100 x 100 cm free nav space in front (inspect point). `DoorMesh` = the leaf that moves |
| `Hide_207_Bed` | BSHidingSpot | `HidingType:"UnderBed"`, under the REF11 bed, second choice in the same room |
| `Hide_*` | BSHidingSpot | at least one more hiding spot in another patient room |
| `Mark_207_Search_1..3` | marker | points the Witness walks to while searching 207: 1 beside the bed; 2 between the window and its light pool on the floor (**its shadow must fall into the pool**, so the window light casts dynamic shadows); 3 in front of the wardrobe (80 cm away) |
| `Photo_Child` | BSInspectableActor | `variant:"Ward_After"`, `ItemId:"ChildPhoto"`, `SetFlag:"Demo.PhotoFound"`, on the corridor wall 8-14 m from door 207, lit by the only working lamp |
| `Speaker_Ward` | mesh or BSAmbientEmitter | loudspeaker in the corridor near the photo (announcement comes from here) |
| `Speaker_Lobby` | mesh | loudspeaker in the lobby, below the gallery |
| `HT_Phone_Lobby` | mesh | cream dial telephone on the reception desk (REF15) |
| `HT_Clock_Lobby` | mesh | giant wall clock above the stair landing (REF15); plus one `BSAmbientEmitter` `CueId:"Clock_Tick"`, `Radius:1800` at the same place |
| `HT_Elevator_Lobby` | BSElevatorActor or mesh | scissor-gate elevator, right side of the lobby |
| `HT_GalleryFigure` | marker | on the gallery behind the railing, in a dark spot opposite the reception; faces the lobby; visible from the lobby floor; may also carry the tag `HT_Figure_Gallery` |
| `Witness` | BSCreatureCharacter | `bStartHidden:true`, `Route:"Ward"`, at `Mark_Retreat_1` |
| `PP_Ward_1..6` | BSPatrolPoint | `Route:"Ward"`, Order 1..6, along the corridor and into two rooms |

Areas: `Lobby`, `SecurityRoom`, `WardCorridor`, `PatientRoom` (one volume per patient room, 207 included), `ElectricalRoom`. Volumes must not overlap by more than 20 cm at doors.
Circuits: lights carry `Circuit` `Lobby`, `Security`, `Ward`. Emergency lights use the same circuit names and light up when it fails. The red lamp at the corridor end is an emergency light that is always on.
Variants: `Ward_Before` / `Ward_After` are swapped while the player sits in 207 with the door shut. `Ward_After` needs: different door order or bricked doors,
windows with bars or no windows, one single lit lamp, `Photo_Child`, a clearly shorter or longer end wall. **Do not put floors, 207 or anything the player can stand on into a variant.**
Optional extra variants: `Area_Changed` (small differences in the lobby: chairs turned, another poster, missing plant), `Ward_Stretch` (end wall 12 m further, used while the player walks away from it), `Ward_Repeat` (a second copy of a seen room).

## 4. Optional horror targets (both maps)
| tag | what | used for |
|---|---|---|
| `HT_Phone` | telephone (mesh or actor), 1 or more | rings, stops when picked up or approached |
| `HT_TV` | television | static, bluish light |
| `HT_Radio` | radio | static / voices |
| `HT_Typewriter` | typewriter | types alone |
| `HT_Clock` | wall clock | ticks, then all clocks stop |
| `HT_Elevator` | elevator door | bell and light |
| `HT_Window` | marker behind a window (outside or dark room) | silhouette on lightning |
| `HT_FaceWindow` | marker right behind a door window or low window, 40-60 cm behind the glass | face at the glass |
| `HT_Figure` | marker 12-30 m away in a dark spot | figure that is gone on the second look |
| `HT_GalleryFigure` | marker on the lobby gallery | figure above him, gone on the second look |
| `HT_ElifBack` | marker 8-20 m away, floor yaw = away from the player | Elif seen from behind (needs `SK_Elif` and `A_Elif_StandBack`) |
| `HT_ArmShadow` | marker 150-250 cm from a wall lamp or window light, outside the light itself, **so that only the raised arm crosses the light** and falls on the wall or floor the player looks at. The body is never drawn. The lamp must cast dynamic shadows | arm shadow of the Witness (needs `SK_Witness`) |
| `HT_Locker` | marker beside lockers | Witness stands at the lockers |
| `HT_Vent` | vent grille | air rush, whisper |
| `HT_Wall` | point on a wall between two rooms | wall taps |
| `HT_Dust` | point on the ceiling | dust fall |
| `HT_WritingOld_NN` / `HT_WritingNew_NN` | decal pair at the same wall spot | writing changes while unseen; `New` is hidden at start by code (**M**) |
| `HT_PhotoOld_NN` / `HT_PhotoNew_NN` | framed photo pair | photo changes while unseen (**M**) |
| `HT_Wheelchair` | BSPropAnimator, `Motion:"Roll"` | rolls by itself (REF1 wheelchair) |
| `HT_Chair` | BSPropAnimator, `Motion:"Nudge"` | scrapes |
| `HT_Swing` | BSPropAnimator, `Motion:"Swing"` or `"Rock"` | hanging lamp, rocking bed, door flap |
| `HT_Mirror` | BSMirrorActor | delayed reflection, figure in the mirror |
Wanted minimum in L_Hospital: 1 phone, 1 TV, 1 clock, 1 typewriter, 2 `HT_Figure`, 1 `HT_FaceWindow`, 1 `HT_Window`, 2 `HT_Wall`, 1 `HT_ArmShadow` (room 207 or corridor), 1 `HT_ElifBack` (corridor), 1 writing pair, 1 photo pair, wheelchair, chair, mirror.
Wanted minimum in L_Forest: 2 `HT_Figure` near the path, 1 `HT_Phone` in the guard booth, 1 `HT_Radio` in the booth.

## 5. Ambient emitters (`BSAmbientEmitter`, props `CueId`, `Radius`)
Area beds (rain, wind, hospital tone) are chosen by code from the area. Place only local sources: `Amb_Drip` at leaks, `Amb_Electric` at panels and the CRT desk,
`Amb_Vent` at vents, `Amb_PipeGroan` at pipes, `Amb_MetalSway` at the gate, `Amb_GlassRattle` at the corridor windows, `Clock_Tick` at `HT_Clock`. Radius 400-1500.

## 6. L_Test_Corridor
`CP_Lobby`, `Witness` with `Route:"Ward"`, 4 patrol points, 2 hiding spots, 1 door, nav volume. No demo director.
