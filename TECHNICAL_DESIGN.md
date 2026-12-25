# BLIND SPOT – Teknik Tasarım ve Modül Sözleşmesi

Motor: Unreal Engine 5.8, C++20, Windows x64. Bu belge modüller arası **sözleşmedir**: buradaki sınıf adları,
imzalar ve kimlikler bağlayıcıdır. Bir modül başka bir modülün yalnızca burada yazan üyelerini kullanır.

## 1. İlkeler
- Saf oyun mantığı `Source/BlindSpot/Core/Logic/*.h` içinde, namespace `BSLogic`, yalnızca C++ standart kütüphanesi, UE tipi yok.
  Böylece motor olmadan derlenip test edilir (`Tools/Tests`). UE sınıfları bu modelleri sarar; mantığı kopyalamaz.
- Olay güdümlü. `Tick` yalnızca kamera, fener, sürüklenen kapı, titreyen ışık gibi kare bazlı işlerde; diğerleri zamanlayıcı/delegate.
- Referanslar: `TObjectPtr` + `UPROPERTY`; varlıklar `TSoftObjectPtr`. Eksik varlık çökme değil, tek seferlik uyarı üretir.
- Arayüz C++ UMG ile kurulur (`UUserWidget`, ağaç `RebuildWidget` içinde), widget .uasset gerekmez.
- Input: `UBSInputConfig` IA/IMC nesnelerini çalışma anında kurar; tuş değiştirme kayıtlı profille yapılır.
- Metinler anahtardır: `BSLoc::Text(FName)` (`UI/BSLocalization.h`), kaynak `Content/BlindSpot/Localization/BS_tr.csv`, `BS_en.csv` (`Key,SourceString`).
- Include yolları modül köküne göredir: `#include "Player/BSPlayerCharacter.h"`.
- UE 5.8'de kullanımdan kalkmış API kullanma. Emin olmadığın API'yi `// VERIFY-UE58:` ile işaretle ve raporla.

## 2. Koordinat ve varlık kuralları
- UE: cm, X ileri, Y sağ, Z yukarı, sol el. Blender: metre. Dönüşüm: `ue = (100*bx, -100*by, 100*bz)`, `yaw_ue = -rotz_blender`.
- Mesh: `SM_*`, FBX, dosya `SourceArt/Meshes/<Kategori>/SM_X.fbx`. Pivot: mobilya/prop zemin merkezinde; duvar modülü sol alt köşede, duvar +X boyunca, **oda tarafı +Y (UE)**; kapı kanadı menteşede, kanat +X boyunca; tavan lambası tavan bağlantısında; anahtar/küçük eşya merkezde.
- Her mesh, malzeme yuvası adı = `MI_*` adı. UV0 döşeme/benzersiz, mümkünse UV1 lightmap gerekmez (Lumen).
- Doku: `SourceArt/Textures/T_<Ad>_{BC,N,ORM}.png`; N DirectX (yeşil aşağı) düzeni; ORM = R:AO G:Roughness B:Metallic. İsteğe bağlı `_H`, `_E`, `_M`.
- Manifestler `SourceArt/Manifests/<ad>.json`:
  - mesh: `{"SM_X":{"file":"Meshes/..fbx","category":"Hospital","bounds_cm":[dx,dy,dz],"nanite":true,"collision":"box|complex|none","slots":["MI_.."],"physics":false,"mass_kg":0,"status":"final|placeholder","triangles":0}}`
  - malzeme (`materials_*.json`): `{"MI_X":{"master":"M_Surface|M_Glass|M_Decal|M_Emissive|M_Water|M_Skin|M_Foliage|M_Cloth","textures":{"BC":"T_X_BC","N":"T_X_N","ORM":"T_X_ORM"},"scalars":{"Tiling":1,"RoughnessScale":1,"NormalStrength":1},"vectors":{"Tint":[1,1,1]},"surface":"Tile"}}`
- Harita kaynağı `SourceArt/Layouts/<Map>.json`; hem Blender önizlemesi hem Unreal kurucusu **aynı** dosyayı okur:
```json
{"map":"L_Hospital","units":"cm",
 "meshes":[{"id":"","asset":"SM_X","loc":[0,0,0],"rot":[0,0,0],"scale":[1,1,1],"movable":false,"physics":false,"variant":"","tags":[]}],
 "lights":[{"id":"","type":"spot|point|rect|directional|sky","loc":[],"rot":[],"intensity":0,"unit":"lm|cd|lux","temperature":4000,"color":[1,1,1],"radius":800,"inner":20,"outer":45,"width":120,"height":10,"shadows":true,"volumetric":1.0,"variant":""}],
 "decals":[{"id":"","material":"MI_Decal_X","loc":[],"rot":[],"size":[10,100,100],"variant":""}],
 "actors":[{"id":"","class":"BSDoorActor","loc":[],"rot":[],"scale":[1,1,1],"props":{},"variant":"","tags":[]}],
 "volumes":[{"id":"","type":"area|reverb|nav|blocking|post","loc":[],"extent":[],"props":{"AreaId":"Lobby","RoomSize":"Large"}}],
 "fog":{"density":0.02,"height_falloff":0.2,"volumetric":true,"color":[0.4,0.45,0.5]},
 "post":{"exposure_min":-1,"exposure_max":2,"vignette":0.4,"grain":0.2,"saturation":0.8,"tint_shadows":[0.9,1.0,1.05]}}
```
  `rot` = `[pitch,yaw,roll]` UE derecesi. `props` anahtarları §4'teki UPROPERTY adlarıdır. Decal +X yönüne yansıtılır.

## 3. C++ sözleşmesi (modüller arası public API)
Ortak tipler `Core/BSTypes.h`, arayüzler `Core/BSInterfaces.h`.

**Core** – `UBSGameInstance : UGameInstance` (`StartNewGame()`, `ContinueGame()`, `TravelToMap(FName Map, FName StartTag)`, `FName PendingStartTag`), `ABSGameMode : AGameModeBase`, `UBSProjectSettings : UDeveloperSettings` (Config=Game; soft ref: `ItemTable, DocumentTable, AudioCueTable, HorrorEventTable, ObjectiveTable, CreatureClass`; static `Get()`), native tag'ler `Core/BSGameplayTags.h`.

**Player**
```cpp
class ABSPlayerCharacter : public ACharacter {
  UBSInteractionComponent* GetInteraction() const; UBSInventoryComponent* GetInventory() const;
  UBSFlashlightComponent* GetFlashlight() const; UBSStaminaComponent* GetStamina() const; UBSRealityComponent* GetReality() const;
  UCameraComponent* GetCamera() const; bool IsHidden_BS() const; bool IsRunning() const; bool IsCrouchedQuiet() const;
  float GetHealth() const; void ApplyCreatureHit(float Damage, AActor* Source);   // <=0 -> OnPlayerDied
  void SetInputLocked(bool bLocked, FName Reason);  void SetSeated(bool bSeated, USceneComponent* Seat);
  void EnterHiding(ABSHidingSpot* Spot); void ExitHiding(); ABSHidingSpot* GetHidingSpot() const;
  float GetSecondsSinceLookBack() const; float GetLookBackRate() const; // dakika başına
  float GetRunFraction() const; bool IsInDarkness() const; float GetDarknessSeconds() const;
  UPROPERTY(BlueprintAssignable) FBSPlayerDied OnPlayerDied; };
class ABSPlayerController : public APlayerController { UBSInputConfig* GetInputConfig() const; void SetUIMode(bool bUI); };
class UBSInputConfig : public UObject { static const TArray<FName>& RemappableActions(); FKey GetKey(FName Action, bool bGamepad) const; bool Rebind(FName Action, FKey Key, bool bGamepad, FText& OutConflict); void ResetToDefaults(); };
```
**Player (bileşenler)** – `UBSFlashlightComponent`: `SetOwned(bool)`, `IsOwned()`, `Toggle()`, `SetOn(bool)`, `IsOn()`, `GetBattery01()`, `ReloadBattery()`, `TriggerMalfunction(float Seconds)`, `FVector GetBeamOrigin()`, `FVector GetBeamDirection()`, `bool IsIlluminating(const AActor*)`, `OnBatteryChanged(float)`. `UBSStaminaComponent`: `GetStamina01()`, `IsExhausted()`, `GetBreathIntensity()`.

**Interaction** – `UBSInteractionComponent` (`AActor* GetFocusedActor()`, `OnFocusChanged(AActor*)`), `ABSDoorActor` (`Open(bool bSlam=false)`, `Close(bool bSlam=false)`, `SetLocked(bool)`, `IsOpen()`, `IsLocked()`, `GetOpenAngle()`, `RattleHandle()`, `OnDoorStateChanged(ABSDoorActor*, bool bOpen)`, AI için `bool AIRequestOpen()`), `ABSDrawerActor`, `ABSPickupActor`, `ABSInspectableActor`, `ABSHidingSpot` (`Enter/Exit(ABSPlayerCharacter*)`, `IsOccupied()`, `GetInspectTransform()`, `EBSHidingType HidingType`), `ABSPhysicsProp` (kaldır/fırlat; çarpışmada yüzeye göre ses + gürültü), `ABSBreakableGlass`, `ABSSwitchActor`, `ABSReadableActor`.

**Inventory** – `UBSInventoryComponent`: `bool AddItem(FName ItemId,int32 Count=1)`, `bool RemoveItem(FName,int32=1)`, `int32 GetCount(FName) const`, `bool HasItem(FName) const`, `const TArray<FBSInventoryEntry>& GetEntries() const` (`FName ItemId; int32 Count;`), `static const FBSItemRow* FindItem(FName)`, `OnInventoryChanged()`, `void SetEntries(const TArray<FBSInventoryEntry>&)`.

**Environment** – `UBSPowerSubsystem : UWorldSubsystem` (`SetCircuitPowered(FName,bool)`, `IsCircuitPowered(FName) const` (bilinmeyen=true), `BeginBlackout(FName Circuit, FVector Origin, float SecondsPerMeter)`, `OnCircuitChanged(FName,bool)`), `ABSFluorescentLight`, `ABSEmergencyLight`, `ABSWeatherController` (`TriggerLightning(float DistanceMeters)`, `OnLightning(float DistanceMeters)`, `SetRainIntensity(float)`), `ABSVehicleActor`, `ABSSecurityMonitor` + `ABSSecurityCamera`, `ABSMirrorActor`, `ABSElevatorActor`, `UBSVariantSubsystem : UWorldSubsystem` (`SetVariantActive(FName Variant,bool)`, `bool IsVariantSafeToSwap(FName) const` – oyuncu görmüyor ve içinde değil), `ABSAreaVolume` (`FName AreaId`; oyuncunun alanı `UBSVariantSubsystem::GetPlayerArea()`), `ABSPropAnimator` (kendiliğinden hareket: `Play(FName Motion)`, Motion: Nudge, Roll, Rock, Swing).

**AI** – `UBSNoiseSystem : UWorldSubsystem` (`ReportNoise(const FBSNoiseEvent&)`, `static void MakeNoise(const UObject* Ctx, FVector Loc, float Loudness, EBSNoiseType, AActor* Src)`, `OnNoise(const FBSNoiseEvent&)`), `ABSCreatureCharacter` (`SetPresence(bool bVisible)`, `GetState()`, `IsVisibleToPlayer()`), `ABSCreatureAIController` (`SetState`, `ForceChase(AActor*)`, `ForceDisappear()`, `NotifyPlayerHid(ABSHidingSpot*)`, `OnStateChanged(EBSCreatureState Old, New)`), `ABSPatrolPoint` (`FName Route; int32 Order`), `UBSCreatureAnimInstance`.

**Horror** – `UBSHorrorDirector : UTickableWorldSubsystem` (4 Hz; `GetTension()`, `GetBand()`, `AddTension(float,FName Reason)`, `SetSuspended(bool,FName Reason)`, `bool TryTriggerEvent(FName EventId,bool bForce)`, `NotifyCreatureEncounter()`, `CaptureHistory(TMap<FName,int32>&)`, `RestoreHistory(...)`, `OnEventFired(FName)`), `UBSHorrorEvent : UObject` (`CanRun`, `Run`, `Finish`), `UBSRealityComponent` (oyuncuda: `GetStability()` 0-100, `ApplyLoss(float,FName)`, `Recover(float,FName)`, `SetStability(float)`, `OnStabilityChanged(float)`).

**Story** – `UBSObjectiveSubsystem : UGameInstanceSubsystem` (`SetObjective(FName)`, `CompleteObjective(FName)`, `GetCurrentObjective()`, `SetFlag(FName,int32 Value=1)`, `GetFlag(FName)`, `HasFlag(FName)`, `MarkDocumentRead(FName)`, `HasReadDocument(FName)`, `GetReadDocuments()`, `EBSEnding EvaluateEnding() const`, `ResetAll()`, `CaptureTo(UBSSaveGame*)`, `RestoreFrom(const UBSSaveGame*)`, `OnFlagChanged(FName,int32)`, `OnObjectiveChanged(FName)`), `ABSStoryTrigger`, `ABSDemoDirector` (8 sahnelik demo akışı), `ABSCheckpoint`.

**Audio** – `UBSAudioSubsystem : UGameInstanceSubsystem` (`PlayCue2D(FName)`, `UAudioComponent* PlayCueAt(FName, FVector, float VolumeScale=1)`, `UAudioComponent* PlayCueAttached(FName, USceneComponent*)`, `PlayFootstep(EBSSurface, FVector, bool bRun, bool bCrouch)`, `PlayImpact(EBSSurface, FVector, float Strength01)`, `StartLoop(FName Cue, float FadeIn)`, `StopLoop(FName Cue, float FadeOut)`, `SetAmbience(FName AreaId)`, `SetBusVolume(EBSSoundBus,float)`, `static EBSSurface SurfaceFromPhysMat(const UPhysicalMaterial*)`).

**Save** – `UBSSaveGame : USaveGame`, `UBSSaveSubsystem : UGameInstanceSubsystem` (`bool SaveToSlot(int32 Slot, FName Checkpoint)`, `bool LoadSlot(int32)`, `AutoSave(FName Checkpoint)`, `bool HasAnySave()`, `int32 GetLatestSlot()`, `TArray<FBSSlotInfo> ListSlots()`, `DeleteSlot(int32)`, `ApplyPendingLoadToWorld(UWorld*)`, `float GetPlaySeconds()`). Slot 0 = otomatik.

**UI** – `UBSUISubsystem : UGameInstanceSubsystem` (`ShowSubtitle(FName Key,float Seconds)`, `ShowObjective(FName Key)`, `ShowPrompt(const FText&)`/`HidePrompt()`, `ShowHoldProgress(float)`, `OpenDocument(FName DocId)`, `OpenInspect(FName ItemId)`, `ToggleInventory()`, `ToggleJournal()`, `ToggleMap()`, `TogglePause()`, `OpenMainMenu()`, `FadeTo(float Alpha,float Seconds)`, `ShowTitleCard(FName TitleKey,FName SubKey,float Seconds)`, `ShowDemoComplete()`, `ShowDeath()`, `bool IsAnyMenuOpen()`, `CloseAll()`), `UBSSettingsSubsystem : UGameInstanceSubsystem` (`const FBSUserSettings& Get()`, `Set(const FBSUserSettings&)`, `Apply()`, `Save()`, `ApplyPreset(EBSQualityPreset)`, `OnSettingsChanged()`). `FBSUserSettings` en az: `HeadBob, CameraShake, bReduceFlashes, bMotionBlur, FilmGrain, ChromaticAberration, bDepthOfField, Fov, Gamma, Brightness, MouseSensitivity, bInvertY, bSubtitles, SubtitleScale, ColorBlindMode, Language, Volumes[]`.

**Puzzles** – `ABSPuzzleBase` (`FName PuzzleId`, `IsSolved()`, `Solve()`, `OnSolved(FName)`), `ABSFusePanelPuzzle`, `ABSGeneratorPuzzle`, `ABSKeypadPuzzle`, `ABSRadioTuningPuzzle`, `ABSTapeOrderPuzzle`, `ABSComputerPuzzle`, `ABSPhotoAssemblyPuzzle`, `ABSValvePuzzle`, `ABSMirrorTextPuzzle`, `ABSSymbolMatchPuzzle`, `ABSCircuitPuzzle`.

## 4. Harita dosyasında kullanılan aktör sınıfları ve `props`
| class | props |
|---|---|
| BSDoorActor | FrameMesh, LeafMesh, HandleMesh, bLocked, RequiredKey, bStartOpen, MaxAngle(100), LeafWidth(100), DoorId, Surface |
| BSDrawerActor | BodyMesh, DrawerMesh, TravelCm |
| BSPickupActor | ItemId, Count, Mesh, SetFlag |
| BSReadableActor | DocumentId, Mesh, SetFlag |
| BSInspectableActor | ItemId, Mesh, SetFlag |
| BSHidingSpot | HidingType, Mesh, DoorMesh |
| BSPhysicsProp | Mesh, MassKg, Surface, bCarryable |
| BSBreakableGlass | Mesh, BreakImpulse |
| BSSwitchActor | Mesh, Circuit, SetFlag |
| BSFluorescentLight | Mesh, Circuit, FlickerMode, Lumens, Temperature, bSwinging |
| BSEmergencyLight | Mesh, Circuit, Lumens |
| BSSecurityCamera | CameraId, Mesh |
| BSSecurityMonitor | Mesh, CameraIds[], bRevealMonitor |
| BSMirrorActor | Mesh, DelaySeconds |
| BSFusePanelPuzzle | Mesh, PuzzleId, Circuit, RequiredFuses[], SetFlag |
| BSVehicleActor | Mesh, bDriveIn |
| BSWeatherController | RainIntensity, WindStrength, MinLightning, MaxLightning |
| BSStoryTrigger | Extent, SetFlag, RequiredFlag, bOnce |
| BSCheckpoint | Extent, CheckpointId, bSafeZone |
| BSPatrolPoint | Route, Order |
| BSCreatureCharacter | bStartHidden, Route |
| BSDemoDirector | Section ("Forest" / "Hospital") |
| BSPropAnimator | Mesh, Motion, PropId |
| BSAmbientEmitter | CueId, Radius |
| BSPlayerStart | StartTag (motorun APlayerStart'ı, `PlayerStartTag`) |
| BSMenuCamera | A, B, Seconds |

## 5. Kimlikler
- Haritalar: `L_MainMenu`, `L_Forest` (sahne 1-4), `L_Hospital` (sahne 5-8), `L_Test_Corridor`. Yol `/Game/BlindSpot/Maps/<MainMenu|Forest|Hospital|Test>/`.
- Alanlar: `Road, ForestPath, Yard, GuardBooth, Lobby, SecurityRoom, WardCorridor, PatientRoom, ElectricalRoom`.
- Devreler: `Lobby, Ward, Security, Exterior`. Varyantlar: `Ward_Before`, `Ward_After`.
- Eşyalar: `Flashlight, Battery, OldPhoto, HospitalKey, Journal, Recorder, BoothKey, Fuse10A, Fuse16A, Pills, PatientFile, Tape, ChildPhoto, MapPiece, Screwdriver, Pliers, KeyCard, Bottle`.
- Belgeler: `Doc_AnonymousNote, Doc_NewsClipping, Doc_GuardLog, Doc_PatientRegister, Doc_NurseNote, Doc_FuseDiagram, Doc_EvacuationOrder, Doc_TrialProtocol, Doc_ElifFile, Doc_ChildDrawing`.
- Hedefler (`Obj_`): `LeaveCar, GetFlashlight, FollowPath, FindWayIn, SearchBooth, EnterHospital, ExploreLobby, ReachSecurity, CheckCameras, FindFuse, RestorePower, Hide, LeaveRoom, FollowPhoto`.
- Kontrol noktaları: `CP_Road, CP_Gate, CP_Lobby, CP_Security, CP_PowerBack, CP_AfterHide`. Aynı adla `BSPlayerStart` bulunur.
- Ses ipuçları (`DT_AudioCues` satırları = `SourceArt/Audio/<Bus>/<Cue>[_NN].wav`):
  Ambience: `Amb_Rain, Amb_RainInterior, Amb_Wind, Amb_Forest, Amb_HospitalTone, Amb_Electric, Amb_Drip, Amb_CarInterior, Amb_Vent, Amb_PipeGroan, Amb_MetalSway, Amb_WoodCreak, Amb_BuildingSettle, Amb_GlassRattle, Amb_DistantDoor`
  Effects: `Thunder_Near, Thunder_Far, Car_Engine, Car_Stop, Car_Door, Car_Trunk, Wiper, Radio_Static, Door_Open, Door_Close, Door_Slam, Door_Locked, Door_Unlock, Handle_Rattle, Gate_Creak, Drawer, Locker_Open, Locker_Close, Flashlight_Click, Battery_Insert, Pickup, Paper, Fuse_Insert, Power_Down, Power_Up, Fluoro_Start, Fluoro_Buzz, Monitor_On, Glass_Break, Impact_{Concrete,Wood,Metal,Glass,Fabric}, Chair_Scrape, Wheelchair_Roll, Phone_Ring, Knock, Tap_Wall, Dust_Fall, Typewriter, Elevator_Arrive, Clock_Tick, Tv_Static, MusicBox, Air_Rush`
  Effects/ayak: `Step_{Concrete,Tile,Wood,Metal,Water,Mud,Glass,Fabric,Dirt}` (5'er varyasyon); `Cloth, Breath_Calm, Breath_Run, Breath_Fear, Heartbeat`
  Yaratık: `Wit_Breath, Wit_Step, Wit_Joint, Wit_WallDrag, Wit_LowRumble, Wit_Whisper, Wit_Alert, Wit_Attack, Child_Laugh`
  Dialogue: `Vo_RadioNews, Vo_Announcement_Aras, Vo_CallName`   Music: `Mus_Menu, Mus_Chase, Mus_Dread, Mus_End`   UI: `Ui_Hover, Ui_Click, Ui_Back`

## 6. Sahiplik
Her modül klasörünün tek sahibi vardır. `Core/BSTypes.h`, `Core/BSInterfaces.h` ve bu belge entegratöre aittir;
değişiklik gerekiyorsa dosyayı değiştirme, raporunda iste.
