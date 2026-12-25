# C++ findings

From `python3 Tools/check_cpp.py`, which uses hand-written mocks. No file has been compiled against Unreal yet.
State of the last full run: 0 errors, 0 warnings.

## Proven bugs, fixed

| Module | Where | Problem |
|---|---|---|
| Player | BSPlayerController.cpp (6 functions) | local `Player` hid `APlayerController::Player` (C4458) |
| Player | BSPlayerCharacter.cpp (5 places) | `Mesh` and `Owner` hid engine members (C4458) |
| Player | BSFlashlightComponent.cpp | `Bounds` hid `USceneComponent::Bounds`; `GameFramework/Actor.h` missing |
| Environment | BSWaterVolume.h, BSRippleSubsystem.h, BSElevatorActor.cpp | `UStaticMesh` undeclared; `Engine/TimerHandle.h` and `Engine/StaticMesh.h` missing |
| Environment | BSSecurityMonitor.cpp | loaded `M_Emissive`, which is never created; now `Materials/M_Screen` |
| Interaction, Audio | BSSwitchActor.cpp, BSAudioSubsystem.cpp | `GameFramework/Pawn.h` missing |
| Save | BSSaveSubsystem.cpp | `HAL/PlatformTime.h` missing |
| AI | BSCreatureAIController.cpp | `Perception/AISense.h` only came in indirectly |
| Environment | BSEmergencyLight.cpp | a lamp on the circuit `Emergency` was dark in normal use and lit in the blackout |
| Environment | BSLightingStateSubsystem.cpp (new) | nothing read the tags `Circuit.*`, so plain lights of a layout stayed lit in a power cut |

Replaced to lower the risk: `GRHISupportsRayTracing` by `GRHIGlobals.RayTracing.Supported` (UI), `RequestRedraw` by `RequestRenderUpdate` (Puzzles).
Added: `ABSWaterVolume::SetDepth`, used by `BSValvePuzzle`.

## Likely API errors

None known. Everything below is uncertain, not known to be wrong.

## Uncertain: may not compile

- **AI** `FAnimExtractContext` arguments (Core/BSAnimClips.cpp); `BlendTwoPosesTogether` (BSCreatureAnimInstance.cpp); BSCreatureCharacter.cpp:154-156 `SetVisibleInSceneCaptureOnly`, `SetCastHiddenShadow`
- **UI** BSSettingsSubsystem.cpp:280 `AddMasterSubmixEffect`; :226 `GRHIGlobals.RayTracing.Supported`; BSMenuPage.cpp:34, 213 `SetIsFocusable`; BSGamePages.cpp:541 and BSHUDWidget.cpp:58 `MakeLines` with `FVector2f`
- **Save** BSSaveSubsystem.cpp:501-516 `OnScreenshotCaptured`, `RequestScreenshot(bool)`, `FImageUtils::ImageResize`
- **Player** BSPlayerCharacter.cpp:103-106 first-person camera fields; :218 `ShowMaterialSection`; BSPlayerAnimInstance.cpp `HasRootNode`, `GetProxyOnGameThread` in `NativePostEvaluateAnimation`, `FTransform::Blend`, `ForEachBoneIndex`
- **Interaction** BSDoorActor.cpp:76-77 `bDynamicObstacle`, `SetAreaClassOverride`
- **Puzzles** BSPuzzleBase.cpp:265-272 `SetTickMode`, `SetBlendMode`

## Uncertain: compiles, but behaviour needs a look in the engine

- **AI, Player** native animation proxies evaluate without a root node: if wrong, the creature or the player stands in the reference pose
- **AI** Open_Door: distance to the leaf when it stops (`GDoorReach`), and the leaf following the hand; the clip is made for a leaf hinged on its left
- **AI** turn clips: the feet slide when the root keys in Core/Logic/ActionMotion.h no longer match Tools/Blender/anim/clips.py
- **AI** crawling: the capsule stays upright (`BodyHeight`), so sight tests and doors treat it as standing
- **Player** torch in the bone `prop_r`: needs `A_Ply_Flashlight_Hold` whose first frame points the torch straight ahead; if the beam does not leave the lens, look at `BSHoldTorch`
- **Player** `DoesSocketExist("prop_l")` must be true for a plain bone, else held things stay invisible
- **Environment** `BSLighting Blackout` in the console: Emergency and Ward dark, moon at 6 %, `BSLighting Lightning` still flashes
- **Environment** BSMirrorActor.cpp:175 off-centre projection: if wrong, the mirror picture is skewed, empty or clipped
- **UI** BSInspectStage.cpp:55 colour of the capture (`SCS_FinalColorLDR` into `RTF_RGBA8`)
- **Puzzles** BSPuzzleBase.cpp:272 screen widgets created at runtime
- **Environment** BSExposureSubsystem.cpp: look for the log line `Exposure EV100 ...`; without it, or with x1.0 in the hospital, the post process volume was not found
- **Puzzles** BSPuzzleBase.cpp: `SetTintColorAndOpacity` with values above 1 has to brighten the unlit widget
- **Player** BSFlashlightComponent.cpp: `FlashlightIES` is not set in the config, so two spot lights are used. With a profile the engine applies its own multiplier, so the beam strength has to be tuned again
- **Audio** BSAudioSubsystem.cpp:872 reverb effects created at runtime
- **UI** DLSS, FSR and XeSS console variable names depend on the plugin release; a missing one is skipped without an error

## Content paths without an asset (`python3 Tools/Editor/bs_setup.py --dry-run`)

- Config: `Maps/MainMenu/L_MainMenu` (the start map), `Maps/Forest/L_Forest`, `SK_PlayerArms`, `SK_PlayerBody`, `SK_PlayerHead`
- Horror/BSApparition.cpp:11-12: `SK_Elif`, `A_Elif_StandBack`
- UI/BSUIStyle.cpp:29-32, 160: four fonts and `T_UI_Paper`
- `DT_Items.csv`: 18 item meshes do not exist; `SM_Prop_Wheelchair` simulates physics but has complex collision only
