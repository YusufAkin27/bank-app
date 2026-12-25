#include "Save/BSSaveSubsystem.h"

#include "AI/BSCreatureAIController.h"
#include "AI/BSCreatureCharacter.h"
#include "BlindSpot.h"
#include "Core/BSGameInstance.h"
#include "Core/BSInterfaces.h"
#include "Core/BSProjectSettings.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/BSPowerSubsystem.h"
#include "Environment/BSVariantSubsystem.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/PlatformTime.h"
#include "Horror/BSHorrorDirector.h"
#include "Horror/BSRealityComponent.h"
#include "ImageUtils.h"
#include "Inventory/BSInventoryComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "Player/BSPlayerController.h"
#include "Save/BSSaveGame.h"
#include "Story/BSCheckpoint.h"
#include "Story/BSObjectiveSubsystem.h"
#include "TimerManager.h"
#include "UI/BSUIStyle.h"
#include "UI/BSUISubsystem.h"
#include "UnrealClient.h"

namespace
{
	const FName GraceReason(TEXT("LoadGrace"));
	const TCHAR* const ProfileSlot = TEXT("BlindSpot_Profile");
	constexpr int32 ThumbWidth = 320;
	constexpr int32 ThumbHeight = 180;

	const FName SavedCircuits[] = { TEXT("Lobby"), TEXT("Ward"), TEXT("Security"), TEXT("Exterior"), TEXT("Emergency") };
	const FName SavedVariants[] = { TEXT("Ward_Before"), TEXT("Ward_After") };

	const FBSChapterDef Chapters[] = {
		{ 1, TEXT("Chapter_1"), TEXT("L_Forest"), TEXT("CP_Road"), true },
		{ 2, TEXT("Chapter_2"), TEXT("L_Hospital"), TEXT("CP_Lobby"), true },
		{ 3, TEXT("Chapter_3"), NAME_None, NAME_None, false },
		{ 4, TEXT("Chapter_4"), NAME_None, NAME_None, false },
		{ 5, TEXT("Chapter_5"), NAME_None, NAME_None, false },
		{ 6, TEXT("Chapter_6"), NAME_None, NAME_None, false },
		{ 7, TEXT("Chapter_7"), NAME_None, NAME_None, false },
		{ 8, TEXT("Chapter_8"), NAME_None, NAME_None, false },
	};

	FName MapIdOf(const UWorld* World) { return FName(*UGameplayStatics::GetCurrentLevelName(World, true)); }

	bool MapExists(FName Map)
	{
		const FString Path = UBSProjectSettings::GetMapPath(Map);
		return !Path.IsEmpty() && FPackageName::DoesPackageExist(Path);
	}

	bool WriteChecked(const FString& Slot, const TArray<uint8>& Payload)
	{
		const auto Header = BSLogic::MakeSaveHeader(Payload.GetData(), static_cast<std::size_t>(Payload.Num()));
		TArray<uint8> File;
		File.Reserve(Payload.Num() + static_cast<int32>(Header.size()));
		File.Append(Header.data(), static_cast<int32>(Header.size()));
		File.Append(Payload);
		return UGameplayStatics::SaveDataToSlot(File, Slot, 0);
	}
}

void UBSSaveSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Session = NewObject<UBSSaveGame>(this);
	LoadProfile();
	PlayStartedAt = FPlatformTime::Seconds();
	PreLoadHandle = FCoreUObjectDelegates::PreLoadMap.AddUObject(this, &UBSSaveSubsystem::HandlePreLoadMap);
}

void UBSSaveSubsystem::Deinitialize()
{
	FCoreUObjectDelegates::PreLoadMap.Remove(PreLoadHandle);
	UGameViewportClient::OnScreenshotCaptured().Remove(ScreenshotHandle);
	Super::Deinitialize();
}

ABSPlayerCharacter* UBSSaveSubsystem::FindPlayer() const
{
	return Cast<ABSPlayerCharacter>(UGameplayStatics::GetPlayerPawn(GetGameInstance(), 0));
}

// ---- Files ----------------------------------------------------------------------------------------------------

FString UBSSaveSubsystem::SlotName(int32 Slot, const TCHAR* Suffix)
{
	return FString::Printf(TEXT("BlindSpot_%d%s"), Slot, Suffix);
}

BSLogic::SaveVerdict UBSSaveSubsystem::ReadFile(const FString& Name, TArray<uint8>& OutBytes)
{
	OutBytes.Reset();
	if (!UGameplayStatics::DoesSaveGameExist(Name, 0)) { return BSLogic::SaveVerdict::Missing; }
	if (!UGameplayStatics::LoadDataFromSlot(OutBytes, Name, 0)) { return BSLogic::SaveVerdict::Truncated; }
	return BSLogic::InspectSave(OutBytes.GetData(), static_cast<std::size_t>(OutBytes.Num()));
}

UBSSaveGame* UBSSaveSubsystem::ReadSlot(int32 Slot, bool& bOutDamaged) const
{
	const auto Decode = [](const TArray<uint8>& File) -> UBSSaveGame*
	{
		const uint32 Version = BSLogic::ReadU32(File.GetData() + 4);
		const TArray<uint8> Payload(File.GetData() + BSLogic::SaveHeaderSize, File.Num() - static_cast<int32>(BSLogic::SaveHeaderSize));
		UBSSaveGame* Data = Cast<UBSSaveGame>(UGameplayStatics::LoadGameFromMemory(Payload));
		return Data && Migrate(Data, Version) ? Data : nullptr;
	};

	TArray<uint8> Main;
	TArray<uint8> Backup;
	const BSLogic::SaveVerdict MainVerdict = ReadFile(SlotName(Slot), Main);
	const BSLogic::SaveVerdict BackupVerdict = ReadFile(SlotName(Slot, TEXT("_bak")), Backup);
	bOutDamaged = false;

	UBSSaveGame* Data = nullptr;
	const BSLogic::SaveSource Source = BSLogic::ChooseSource(MainVerdict, BackupVerdict);
	if (Source == BSLogic::SaveSource::Main) { Data = Decode(Main); }
	if (!Data && BackupVerdict == BSLogic::SaveVerdict::Ok)
	{
		Data = Decode(Backup);
		if (Data) { UE_LOG(LogBlindSpot, Warning, TEXT("Save slot %d is damaged; using its backup."), Slot); }
	}
	bOutDamaged = !Data && (MainVerdict != BSLogic::SaveVerdict::Missing || BackupVerdict != BSLogic::SaveVerdict::Missing);
	return Data;
}

bool UBSSaveSubsystem::Migrate(UBSSaveGame* Data, uint32 FromVersion)
{
	// Each step raises the data by exactly one version. Version 1 is the first released format, so there is none yet.
	using FStep = void (*)(UBSSaveGame&);
	static const TMap<uint32, FStep> Steps;
	for (const std::uint32_t Version : BSLogic::MigrationPath(FromVersion, BSLogic::CurrentSaveVersion))
	{
		const FStep* Step = Steps.Find(Version);
		if (!Step)
		{
			UE_LOG(LogBlindSpot, Error, TEXT("No migration step from save version %u."), Version);
			return false;
		}
		(*Step)(*Data);
	}
	Data->Version = static_cast<int32>(BSLogic::CurrentSaveVersion);
	return true;
}

bool UBSSaveSubsystem::WriteSlot(int32 Slot, UBSSaveGame* Data) const
{
	TArray<uint8> Payload;
	if (!UGameplayStatics::SaveGameToMemory(Data, Payload)) { return false; }

	TArray<uint8> Previous;
	if (BSLogic::ShouldRotateBackup(ReadFile(SlotName(Slot), Previous)))
	{
		UGameplayStatics::SaveDataToSlot(Previous, SlotName(Slot, TEXT("_bak")), 0);
	}
	if (!WriteChecked(SlotName(Slot), Payload)) { return false; }

	TArray<uint8> Check;
	return ReadFile(SlotName(Slot), Check) == BSLogic::SaveVerdict::Ok;
}

// ---- Capture --------------------------------------------------------------------------------------------------

void UBSSaveSubsystem::CapturePlayer(UBSSaveGame* Data) const
{
	const ABSPlayerCharacter* Player = FindPlayer();
	if (!Player) { return; }
	Data->bHasTransform = !Player->IsHidden_BS() && !Player->IsSeated();
	Data->PlayerTransform = Player->GetActorTransform();
	Data->ViewRotation = Player->GetControlRotation();
	Data->Inventory = Player->GetInventory()->GetEntries();
	Data->Health = Player->GetHealth();
	Data->bFlashlightOwned = Player->GetFlashlight()->IsOwned();
	Data->bFlashlightOn = Player->GetFlashlight()->IsOn();
	Data->FlashlightBattery = Player->GetFlashlight()->GetBattery01();
	Data->Stability = Player->GetReality()->GetStability();
}

void UBSSaveSubsystem::CaptureWorld(UBSSaveGame* Data, UWorld* World) const
{
	FBSMapState& State = Data->Maps.FindOrAdd(MapIdOf(World));
	State = FBSMapState();
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (!It->Implements<UBSSaveable>()) { continue; }
		const FName Id = IBSSaveable::Execute_GetSaveId(*It);
		if (Id.IsNone()) { continue; }
		if (State.Actors.Contains(Id))
		{
			UE_LOG(LogBlindSpot, Warning, TEXT("Save id '%s' is used twice (%s); only the first is saved."), *Id.ToString(), *It->GetName());
			continue;
		}
		IBSSaveable::Execute_CaptureState(*It, State.Actors.Add(Id));
	}
	if (const UBSPowerSubsystem* Power = World->GetSubsystem<UBSPowerSubsystem>())
	{
		for (const FName& Circuit : SavedCircuits) { State.Circuits.Add(Circuit, Power->IsCircuitPowered(Circuit)); }
	}
	if (const UBSVariantSubsystem* VariantSystem = World->GetSubsystem<UBSVariantSubsystem>())
	{
		for (const FName& Variant : SavedVariants) { State.Variants.Add(Variant, VariantSystem->IsVariantActive(Variant)); }
	}
	if (UBSHorrorDirector* Director = World->GetSubsystem<UBSHorrorDirector>()) { Director->CaptureHistory(Data->HorrorHistory); }
}

UBSSaveGame* UBSSaveSubsystem::Capture(FName Checkpoint)
{
	UWorld* World = GetGameInstance()->GetWorld();
	if (!World || !FindPlayer()) { return nullptr; }

	Session->Version = static_cast<int32>(BSLogic::CurrentSaveVersion);
	Session->SavedAt = FDateTime::Now();
	Session->PlaySeconds = GetPlaySeconds();
	Session->Map = MapIdOf(World);
	Session->Chapter = ChapterForMap(Session->Map);
	Session->Checkpoint = Checkpoint;
	CapturePlayer(Session);
	CaptureWorld(Session, World);
	if (UBSObjectiveSubsystem* Story = GetGameInstance()->GetSubsystem<UBSObjectiveSubsystem>()) { Story->CaptureTo(Session); }
	return Session;
}

void UBSSaveSubsystem::HandlePreLoadMap(const FString&)
{
	UWorld* World = GetGameInstance()->GetWorld();
	const ABSPlayerCharacter* Player = FindPlayer();
	// A pending load replaces the session anyway; a dead player's world must not be kept.
	if (World && Player && Player->GetHealth() > 0.f && !Pending) { CaptureWorld(Session, World); }
}

// ---- Saving ---------------------------------------------------------------------------------------------------

bool UBSSaveSubsystem::IsBeingHunted(UWorld* World) const
{
	for (TActorIterator<ABSCreatureCharacter> It(World); It; ++It)
	{
		const ABSCreatureAIController* Controller = Cast<ABSCreatureAIController>(It->GetController());
		if (It->IsPresent() && Controller && Controller->IsHunting()) { return true; }
	}
	return false;
}

bool UBSSaveSubsystem::IsInSafeZone(const ABSPlayerCharacter* Player, FName& OutCheckpoint) const
{
	for (TActorIterator<ABSCheckpoint> It(Player->GetWorld()); It; ++It)
	{
		if (It->bSafeZone && It->GetComponentsBoundingBox(true).IsInsideOrOn(Player->GetActorLocation()))
		{
			OutCheckpoint = It->CheckpointId;
			return true;
		}
	}
	return false;
}

bool UBSSaveSubsystem::CanSaveManually(FName& OutReasonKey) const
{
	OutReasonKey = NAME_None;
	const ABSPlayerCharacter* Player = FindPlayer();
	if (!Player)
	{
		OutReasonKey = TEXT("Save_NotNow");
		return false;
	}
	FName Checkpoint;
	BSLogic::ManualSaveFacts Facts;
	Facts.bInSafeZone = IsInSafeZone(Player, Checkpoint);
	Facts.bBeingHunted = IsBeingHunted(Player->GetWorld());
	Facts.bHidden = Player->IsHidden_BS() || Player->IsSeated();
	Facts.bDead = Player->GetHealth() <= 0.f;
	// An open menu locks input too; only a cinematic lock counts.
	const ABSPlayerController* Controller = Cast<ABSPlayerController>(Player->GetController());
	Facts.bInputLocked = Player->IsInputLocked() && !(Controller && Controller->IsUIMode());
	if (BSLogic::CanManualSave(Facts)) { return true; }
	OutReasonKey = Facts.bBeingHunted ? TEXT("Save_Hunted") : Facts.bInSafeZone ? TEXT("Save_NotNow") : TEXT("Save_NoSafeZone");
	return false;
}

bool UBSSaveSubsystem::SaveToSlot(int32 Slot, FName Checkpoint)
{
	if (Slot < 0 || Slot >= NumSlots) { return false; }
	FName Reason;
	if (Slot != AutoSlot)
	{
		if (!CanSaveManually(Reason)) { return false; }
		if (Checkpoint.IsNone()) { IsInSafeZone(FindPlayer(), Checkpoint); }
	}
	if (Checkpoint.IsNone()) { Checkpoint = LastCheckpoint; }

	UBSSaveGame* Data = Capture(Checkpoint);
	const bool bOk = Data && WriteSlot(Slot, Data);
	if (!bOk)
	{
		UE_LOG(LogBlindSpot, Error, TEXT("Saving to slot %d failed."), Slot);
		return false;
	}
	LastCheckpoint = Checkpoint;
	if (!Profile->UnlockedChapters.Contains(Data->Chapter))
	{
		Profile->UnlockedChapters.Add(Data->Chapter);
		SaveProfile();
	}
	RequestThumbnail(Slot);
	OnSaved.Broadcast(Slot);
	return true;
}

void UBSSaveSubsystem::AutoSave(FName Checkpoint)
{
	if (SaveToSlot(AutoSlot, Checkpoint))
	{
		if (UBSUISubsystem* UI = GetGameInstance()->GetSubsystem<UBSUISubsystem>()) { UI->ShowNotice(TEXT("Save_Autosaved")); }
	}
}

void UBSSaveSubsystem::DeleteSlot(int32 Slot)
{
	for (const TCHAR* Suffix : { TEXT(""), TEXT("_bak"), TEXT("_thumb") })
	{
		if (UGameplayStatics::DoesSaveGameExist(SlotName(Slot, Suffix), 0)) { UGameplayStatics::DeleteGameInSlot(SlotName(Slot, Suffix), 0); }
	}
}

// ---- Loading --------------------------------------------------------------------------------------------------

bool UBSSaveSubsystem::LoadSlot(int32 Slot)
{
	UBSGameInstance* Game = Cast<UBSGameInstance>(GetGameInstance());
	if (!Game || Game->IsTravelling()) { return false; }

	bool bDamaged = false;
	UBSSaveGame* Data = ReadSlot(Slot, bDamaged);
	if (!Data || !MapExists(Data->Map))
	{
		UE_LOG(LogBlindSpot, Error, TEXT("Slot %d cannot be loaded."), Slot);
		return false;
	}
	Pending = Data;
	Game->TravelToMap(Data->Map, Data->Checkpoint);
	return true;
}

void UBSSaveSubsystem::ApplyPendingLoadToWorld(UWorld* World)
{
	if (!World) { return; }
	UBSSaveGame* Loaded = Pending;
	Pending = nullptr;

	if (Loaded && Loaded->Map == MapIdOf(World))
	{
		Session = Loaded;
		PlaySecondsBase = Loaded->PlaySeconds;
		PlayStartedAt = FPlatformTime::Seconds();
		LastCheckpoint = Loaded->Checkpoint;
		// Story first: other actors read flags while they restore.
		if (UBSObjectiveSubsystem* Story = GetGameInstance()->GetSubsystem<UBSObjectiveSubsystem>()) { Story->RestoreFrom(Loaded); }
		RestoreWorld(Loaded, World);
		RestorePlayer(Loaded, World);
		return;
	}
	RestoreWorld(Session, World);
}

void UBSSaveSubsystem::RestoreWorld(const UBSSaveGame* Data, UWorld* World) const
{
	if (UBSHorrorDirector* Director = World->GetSubsystem<UBSHorrorDirector>()) { Director->RestoreHistory(Data->HorrorHistory); }
	const FBSMapState* State = Data->Maps.Find(MapIdOf(World));
	if (!State) { return; }

	if (UBSPowerSubsystem* Power = World->GetSubsystem<UBSPowerSubsystem>())
	{
		for (const TPair<FName, bool>& Pair : State->Circuits)
		{
			if (Power->IsCircuitPowered(Pair.Key) != Pair.Value) { Power->SetCircuitPowered(Pair.Key, Pair.Value); }
		}
	}
	if (UBSVariantSubsystem* VariantSystem = World->GetSubsystem<UBSVariantSubsystem>())
	{
		for (const TPair<FName, bool>& Pair : State->Variants) { VariantSystem->SetVariantActive(Pair.Key, Pair.Value); }
	}

	// Collected first: restoring may spawn or destroy actors.
	TArray<AActor*> Saveables;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (It->Implements<UBSSaveable>()) { Saveables.Add(*It); }
	}
	for (AActor* Actor : Saveables)
	{
		if (!IsValid(Actor)) { continue; }
		const FName Id = IBSSaveable::Execute_GetSaveId(Actor);
		if (const FBSActorState* ActorState = Id.IsNone() ? nullptr : State->Actors.Find(Id)) { IBSSaveable::Execute_RestoreState(Actor, *ActorState); }
	}
}

void UBSSaveSubsystem::RestorePlayer(const UBSSaveGame* Data, UWorld* World)
{
	ABSPlayerCharacter* Player = FindPlayer();
	if (!Player) { return; }

	Player->GetInventory()->SetEntries(Data->Inventory);
	Player->RestoreHealth(FMath::Max(Data->Health, 1.f));
	Player->GetReality()->SetStability(Data->Stability);
	UBSFlashlightComponent* Flashlight = Player->GetFlashlight();
	Flashlight->SetOwned(Data->bFlashlightOwned);
	Flashlight->SetBattery01(Data->FlashlightBattery);
	Flashlight->SetOn(Data->bFlashlightOn);

	// The game mode has already placed the player at the checkpoint's start.
	const FVector Saved = Data->PlayerTransform.GetLocation();
	BSLogic::SpawnFacts Facts;
	FVector Adjusted = Saved;
	Facts.bSavedSpotFree = Data->bHasTransform && World->FindTeleportSpot(Player, Adjusted, Data->PlayerTransform.Rotator()) && FVector::Dist(Adjusted, Saved) < 60.0;
	for (TActorIterator<APlayerStart> It(World); It; ++It) { Facts.bHasCheckpointStart |= It->PlayerStartTag == Data->Checkpoint; }

	BSLogic::SpawnPlan Plan = BSLogic::PlanSpawn(Facts);
	if (!Plan.bUseCheckpointStart && Data->bHasTransform)
	{
		Player->TeleportTo(Adjusted, FRotator(0.0, Data->ViewRotation.Yaw, 0.0), false, true);
		if (AController* Controller = Player->GetController()) { Controller->SetControlRotation(Data->ViewRotation); }
	}

	for (TActorIterator<ABSCreatureCharacter> It(World); It; ++It)
	{
		Facts.bCreaturePresent = It->IsPresent();
		Facts.CreatureDistanceCm = static_cast<float>(FVector::Dist(It->GetActorLocation(), Player->GetActorLocation()));
		const BSLogic::SpawnPlan ForThis = BSLogic::PlanSpawn(Facts);
		Plan.GraceSeconds = FMath::Max(Plan.GraceSeconds, ForThis.GraceSeconds);
		ABSCreatureAIController* Controller = Cast<ABSCreatureAIController>(It->GetController());
		if (ForThis.bDismissCreature && Controller) { Controller->ForceDisappear(); }
	}
	BeginGrace(World, Plan.GraceSeconds);
}

void UBSSaveSubsystem::BeginGrace(UWorld* World, float Seconds)
{
	if (UBSHorrorDirector* Director = World->GetSubsystem<UBSHorrorDirector>())
	{
		Director->SetSuspended(true, GraceReason);
		World->GetTimerManager().SetTimer(GraceTimer, this, &UBSSaveSubsystem::EndGrace, Seconds, false);
	}
}

void UBSSaveSubsystem::EndGrace()
{
	const UWorld* World = GetGameInstance()->GetWorld();
	if (UBSHorrorDirector* Director = World ? World->GetSubsystem<UBSHorrorDirector>() : nullptr) { Director->SetSuspended(false, GraceReason); }
}

// ---- Slots ----------------------------------------------------------------------------------------------------

bool UBSSaveSubsystem::HasAnySave() const { return GetLatestSlot() != INDEX_NONE; }

int32 UBSSaveSubsystem::GetLatestSlot() const
{
	std::vector<BSLogic::SlotStamp> Stamps;
	for (int32 Slot = 0; Slot < NumSlots; ++Slot)
	{
		bool bDamaged = false;
		if (const UBSSaveGame* Data = ReadSlot(Slot, bDamaged)) { Stamps.push_back({ Slot, Data->SavedAt.GetTicks() }); }
	}
	return BSLogic::LatestSlot(Stamps);
}

TArray<FBSSlotInfo> UBSSaveSubsystem::ListSlots()
{
	TArray<FBSSlotInfo> Out;
	for (int32 Slot = 0; Slot < NumSlots; ++Slot)
	{
		FBSSlotInfo& Info = Out.AddDefaulted_GetRef();
		Info.Slot = Slot;
		if (const UBSSaveGame* Data = ReadSlot(Slot, Info.bDamaged))
		{
			Info.bExists = true;
			Info.SavedAt = Data->SavedAt;
			Info.PlaySeconds = Data->PlaySeconds;
			Info.Chapter = Data->Chapter;
			Info.Checkpoint = Data->Checkpoint;
			Info.Thumbnail = LoadThumbnail(Slot);
		}
	}
	return Out;
}

void UBSSaveSubsystem::RequestThumbnail(int32 Slot)
{
	ThumbnailSlot = Slot;
	if (!ScreenshotHandle.IsValid())
	{
		ScreenshotHandle = UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &UBSSaveSubsystem::HandleScreenshot); // VERIFY-UE58
	}
	FScreenshotRequest::RequestScreenshot(false); // Without UI: the pause menu does not show up in the picture.
}

void UBSSaveSubsystem::HandleScreenshot(int32 Width, int32 Height, const TArray<FColor>& Pixels)
{
	// Unbound again, otherwise ordinary screenshots would never reach the disk.
	UGameViewportClient::OnScreenshotCaptured().Remove(ScreenshotHandle);
	ScreenshotHandle.Reset();
	const int32 Slot = ThumbnailSlot;
	ThumbnailSlot = INDEX_NONE;
	if (Slot == INDEX_NONE || Width <= 0 || Height <= 0 || Pixels.Num() != Width * Height) { return; }

	TArray<FColor> Small;
	FImageUtils::ImageResize(Width, Height, Pixels, ThumbWidth, ThumbHeight, Small, false);
	if (Small.Num() != ThumbWidth * ThumbHeight) { return; }
	const TArray<uint8> Bytes(reinterpret_cast<const uint8*>(Small.GetData()), Small.Num() * static_cast<int32>(sizeof(FColor)));
	WriteChecked(SlotName(Slot, TEXT("_thumb")), Bytes);
}

UTexture2D* UBSSaveSubsystem::LoadThumbnail(int32 Slot) const
{
	TArray<uint8> File;
	constexpr int32 PixelBytes = ThumbWidth * ThumbHeight * static_cast<int32>(sizeof(FColor));
	if (ReadFile(SlotName(Slot, TEXT("_thumb")), File) != BSLogic::SaveVerdict::Ok || File.Num() != PixelBytes + static_cast<int32>(BSLogic::SaveHeaderSize))
	{
		return nullptr;
	}
	TArray<FColor> Pixels;
	Pixels.SetNumUninitialized(ThumbWidth * ThumbHeight);
	FMemory::Memcpy(Pixels.GetData(), File.GetData() + BSLogic::SaveHeaderSize, PixelBytes);
	for (FColor& Pixel : Pixels) { Pixel.A = 255; }
	return BSUI::MakeTexture(ThumbWidth, ThumbHeight, Pixels);
}

// ---- Session and chapters -------------------------------------------------------------------------------------

float UBSSaveSubsystem::GetPlaySeconds() const
{
	return PlaySecondsBase + static_cast<float>(FPlatformTime::Seconds() - PlayStartedAt);
}

void UBSSaveSubsystem::BeginNewGame(int32 Chapter)
{
	Session = NewObject<UBSSaveGame>(this);
	Session->Chapter = Chapter;
	Pending = nullptr;
	LastCheckpoint = NAME_None;
	PlaySecondsBase = 0.f;
	PlayStartedAt = FPlatformTime::Seconds();
}

TConstArrayView<FBSChapterDef> UBSSaveSubsystem::GetChapters() { return MakeArrayView(Chapters); }

int32 UBSSaveSubsystem::ChapterForMap(FName Map)
{
	for (const FBSChapterDef& Chapter : Chapters) { if (Chapter.Map == Map) { return Chapter.Number; } }
	return 1;
}

bool UBSSaveSubsystem::IsChapterUnlocked(int32 Chapter) const
{
	const FBSChapterDef* Def = GetChapters().FindByPredicate([Chapter](const FBSChapterDef& C) { return C.Number == Chapter; });
	return Def && Def->bInDemo && Profile->UnlockedChapters.Contains(Chapter) && MapExists(Def->Map);
}

bool UBSSaveSubsystem::StartChapter(int32 Chapter)
{
	UBSGameInstance* Game = Cast<UBSGameInstance>(GetGameInstance());
	if (!Game || Game->IsTravelling() || !IsChapterUnlocked(Chapter)) { return false; }
	BeginNewGame(Chapter);
	if (Chapter == 1)
	{
		Game->StartNewGame();
		return true;
	}
	// A later chapter starts with the facts of the earlier ones; the game instance hands out the flashlight itself.
	if (UBSObjectiveSubsystem* Story = GetGameInstance()->GetSubsystem<UBSObjectiveSubsystem>())
	{
		Story->ResetAll();
		for (const FName& Flag : { BSFlags::CarStopped, BSFlags::LeftCar, BSFlags::HasFlashlight, BSFlags::GateReached, BSFlags::BoothSearched }) { Story->SetFlag(Flag); }
	}
	const FBSChapterDef& Def = Chapters[Chapter - 1];
	Game->TravelToMap(Def.Map, Def.StartTag);
	return true;
}

// ---- Profile --------------------------------------------------------------------------------------------------

void UBSSaveSubsystem::LoadProfile()
{
	TArray<uint8> File;
	if (ReadFile(ProfileSlot, File) == BSLogic::SaveVerdict::Ok)
	{
		const TArray<uint8> Payload(File.GetData() + BSLogic::SaveHeaderSize, File.Num() - static_cast<int32>(BSLogic::SaveHeaderSize));
		Profile = Cast<UBSProfileSave>(UGameplayStatics::LoadGameFromMemory(Payload));
	}
	if (!Profile) { Profile = NewObject<UBSProfileSave>(this); }
	Profile->UnlockedChapters.AddUnique(1);
}

void UBSSaveSubsystem::SaveProfile() const
{
	TArray<uint8> Payload;
	if (UGameplayStatics::SaveGameToMemory(Profile, Payload)) { WriteChecked(ProfileSlot, Payload); }
}

void UBSSaveSubsystem::RecordDocument(FName DocId)
{
	if (DocId.IsNone() || Profile->SeenDocuments.Contains(DocId)) { return; }
	Profile->SeenDocuments.Add(DocId);
	SaveProfile();
}

void UBSSaveSubsystem::RecordEnding(EBSEnding Ending)
{
	if (Ending == EBSEnding::None || Profile->SeenEndings.Contains(Ending)) { return; }
	Profile->SeenEndings.Add(Ending);
	SaveProfile();
}

void UBSSaveSubsystem::RecordDemoCompleted()
{
	if (Profile->bDemoCompleted) { return; }
	Profile->bDemoCompleted = true;
	SaveProfile();
}
