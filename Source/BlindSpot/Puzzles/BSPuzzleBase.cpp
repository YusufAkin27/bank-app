#include "Puzzles/BSPuzzleBase.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Environment/BSExposureSubsystem.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Interaction/BSWorldHelpers.h"
#include "Puzzles/BSPuzzleScreen.h"
#include "UI/BSLocalization.h"

namespace
{
	const FName SolvedKey(TEXT("Solved"));
	const FName ModelKey(TEXT("Model"));
	const FName FailuresKey(TEXT("Failures"));
	constexpr float AimReach = 300.f;
}

ABSPuzzleBase::ABSPuzzleBase()
{
	PrimaryActorTick.bCanEverTick = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionProfileName(TEXT("BlockAll"));
}

void ABSPuzzleBase::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(Body, Mesh);
}

void ABSPuzzleBase::BeginPlay()
{
	Super::BeginPlay();
	EnsureBuilt();
}

void ABSPuzzleBase::EnsureBuilt()
{
	if (bBuilt) { return; }
	bBuilt = true;
	if (!Body->GetStaticMesh()) { BSWorld::ApplyMesh(Body, Mesh); }
	BuildPuzzle();
	RefreshVisuals();
}

// ---- Parts ----------------------------------------------------------------------------------------------------

FBSPuzzlePart& ABSPuzzleBase::AddPart(FName Id, int32 Index, const FVector& Offset, const FVector& HalfExtent, const TSoftObjectPtr<UStaticMesh>& VisualMesh, EBSInteractionType Type, float HoldSeconds)
{
	UBoxComponent* Box = NewObject<UBoxComponent>(this, NAME_None, RF_Transient);
	Box->SetupAttachment(Root);
	Box->SetRelativeLocation(Offset);
	Box->SetBoxExtent(HalfExtent, false);
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Box->SetCanEverAffectNavigation(false);
	Box->RegisterComponent();

	FBSPuzzlePart& Part = Parts.AddDefaulted_GetRef();
	Part.Box = Box;
	Part.Id = Id;
	Part.Index = Index;
	Part.Type = Type;
	Part.HoldSeconds = HoldSeconds;
	if (!VisualMesh.IsNull())
	{
		UStaticMeshComponent* Visual = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		Visual->SetMobility(EComponentMobility::Movable);
		Visual->SetupAttachment(Root);
		Visual->SetRelativeLocation(Offset);
		Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BSWorld::ApplyMesh(Visual, VisualMesh);
		Visual->RegisterComponent();
		Part.Visual = Visual;
	}
	return Part;
}

FVector ABSPuzzleBase::SocketOr(const TCHAR* Prefix, int32 Index, const FVector& Fallback) const
{
	const FName Socket(*FString::Printf(TEXT("%s_%d"), Prefix, Index));
	return Body->DoesSocketExist(Socket) ? Body->GetSocketTransform(Socket, RTS_Component).GetLocation() : Fallback;
}

const FBSPuzzlePart* ABSPuzzleBase::FindPart(FName Id, int32 Index) const
{
	return Parts.FindByPredicate([Id, Index](const FBSPuzzlePart& Part) { return Part.Id == Id && Part.Index == Index; });
}

int32 ABSPuzzleBase::TraceAimedPart() const
{
	FVector Eye;
	FRotator View;
	if (!BSWorld::GetPlayerView(this, Eye, View)) { return INDEX_NONE; }
	const FVector Forward = View.Vector();
	const FVector End = Eye + Forward * AimReach;

	int32 Best = INDEX_NONE;
	double BestDistance = TNumericLimits<double>::Max();
	FHitResult Hit;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(BSPuzzleAim), false);
	for (int32 I = 0; I < Parts.Num(); ++I)
	{
		if (Parts[I].Box && Parts[I].Box->LineTraceComponent(Hit, Eye, End, Params) && Hit.Distance < BestDistance)
		{
			Best = I;
			BestDistance = Hit.Distance;
		}
	}
	if (Best != INDEX_NONE) { return Best; }

	// Aim assist: the part closest to the crosshair, so small knobs work with a gamepad.
	double BestDot = 0.985;
	for (int32 I = 0; I < Parts.Num(); ++I)
	{
		if (!Parts[I].Box) { continue; }
		const FVector To = Parts[I].Box->GetComponentLocation() - Eye;
		const double Dot = FVector::DotProduct(To.GetSafeNormal(), Forward);
		if (To.Size() < AimReach && Dot > BestDot)
		{
			Best = I;
			BestDot = Dot;
		}
	}
	return Best;
}

const FBSPuzzlePart* ABSPuzzleBase::GetAimedPart() const
{
	const int32 Index = ActivePart != INDEX_NONE ? ActivePart : TraceAimedPart();
	return Parts.IsValidIndex(Index) ? &Parts[Index] : nullptr;
}

// ---- Interaction ----------------------------------------------------------------------------------------------

bool ABSPuzzleBase::CanInteract_Implementation(APawn*) const
{
	if (bSolved && !IsUsableWhenSolved()) { return false; }
	return RequiredFlag.IsNone() || BSWorld::HasStoryFlag(this, RequiredFlag);
}

FText ABSPuzzleBase::GetInteractionText_Implementation(APawn* InstigatorPawn) const
{
	const FBSPuzzlePart* Part = GetAimedPart();
	return Part ? GetPartText(*Part, InstigatorPawn) : FText::GetEmpty();
}

FText ABSPuzzleBase::GetPartText(const FBSPuzzlePart& Part, const APawn*) const
{
	return BSLoc::Text(FName(*(TEXT("Puz_") + Part.Id.ToString())));
}

EBSInteractionType ABSPuzzleBase::GetInteractionType_Implementation() const
{
	const FBSPuzzlePart* Part = GetAimedPart();
	return Part ? Part->Type : EBSInteractionType::Press;
}

float ABSPuzzleBase::GetHoldDuration_Implementation() const
{
	const FBSPuzzlePart* Part = GetAimedPart();
	return Part ? Part->HoldSeconds : 0.f;
}

void ABSPuzzleBase::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult&)
{
	EnsureBuilt();
	ActivePart = TraceAimedPart();
	if (!Parts.IsValidIndex(ActivePart)) { return; }
	const FBSPuzzlePart Part = Parts[ActivePart]; // Copy: a subclass may add parts while it reacts.
	OnPartUsed(Part, InstigatorPawn);
}

void ABSPuzzleBase::DragInteract_Implementation(APawn*, FVector2D LookDelta, float DeltaTime)
{
	if (!Parts.IsValidIndex(ActivePart)) { return; }
	const FBSPuzzlePart Part = Parts[ActivePart];
	OnPartDragged(Part, LookDelta, DeltaTime);
}

void ABSPuzzleBase::EndInteract_Implementation(APawn*)
{
	if (Parts.IsValidIndex(ActivePart))
	{
		const FBSPuzzlePart Part = Parts[ActivePart];
		ActivePart = INDEX_NONE;
		OnPartReleased(Part);
	}
	ActivePart = INDEX_NONE;
}

bool ABSPuzzleBase::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	const FBSPuzzlePart* Part = GetAimedPart();
	if (!Part || !Part->Box) { return false; }
	OutTransform = Part->Box->GetComponentTransform();
	return true;
}

// ---- Solution -------------------------------------------------------------------------------------------------

void ABSPuzzleBase::Solve()
{
	EnsureBuilt();
	if (bSolved) { return; }
	bSolved = true;
	RefreshVisuals();
	OnPuzzleSolved(false);
	BSWorld::SetStoryFlag(this, SetFlag);
	OnSolved.Broadcast(PuzzleId);
}

void ABSPuzzleBase::ReportFailure()
{
	++Failures;
	if (!HintKey.IsNone() && Failures >= HintAfterFailures)
	{
		Failures = 0; // Repeats later instead of on every further mistake.
		Say(HintKey, 5.f);
	}
}

// ---- Saving ---------------------------------------------------------------------------------------------------

FName ABSPuzzleBase::GetSaveId_Implementation() const { return PersistentId.IsNone() ? PuzzleId : PersistentId; }

void ABSPuzzleBase::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetBool(OutState, SolvedKey, bSolved);
	BSState::SetInt(OutState, FailuresKey, Failures);
	OutState.Values.Add(ModelKey, SaveModel());
}

void ABSPuzzleBase::RestoreState_Implementation(const FBSActorState& State)
{
	EnsureBuilt();
	Failures = BSState::GetInt(State, FailuresKey, 0);
	if (const FString* Model = State.Values.Find(ModelKey)) { LoadModel(*Model); }
	bSolved = BSState::GetBool(State, SolvedKey, false);
	RefreshVisuals();
	if (bSolved) { OnPuzzleSolved(true); } // The story flag comes back through the story module.
}

// ---- Presentation ---------------------------------------------------------------------------------------------

UWidgetComponent* ABSPuzzleBase::AddScreen(const FVector& Offset, FVector2D SizeCm, FIntPoint Pixels, bool bTransparent)
{
	UWidgetComponent* Screen = NewObject<UWidgetComponent>(this, NAME_None, RF_Transient);
	Screen->SetupAttachment(Root);
	Screen->SetRelativeLocationAndRotation(Offset, FRotator(0.0, 90.0, 0.0)); // Widgets face +X, bodies +Y.
	Screen->SetWidgetSpace(EWidgetSpace::World);
	Screen->SetDrawSize(FVector2D(Pixels));
	Screen->SetRelativeScale3D(FVector(1.0, SizeCm.X / Pixels.X, SizeCm.Y / Pixels.Y));
	Screen->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Screen->SetWidgetClass(UBSPuzzleScreen::StaticClass());
	Screen->SetTickMode(ETickMode::Automatic);
	// Unlit: the widget's colours are luminances.
	const float Bright = UBSExposureSubsystem::LitScale(this);
	Screen->SetTintColorAndOpacity(FLinearColor(Bright, Bright, Bright, 1.f));
	if (bTransparent)
	{
		Screen->SetBlendMode(EWidgetBlendMode::Transparent); // VERIFY-UE58
		Screen->SetBackgroundColor(FLinearColor::Transparent);
	}
	Screen->RegisterComponent();
	Screen->InitWidget(); // VERIFY-UE58: component created at runtime
	if (UBSPuzzleScreen* Widget = Cast<UBSPuzzleScreen>(Screen->GetUserWidgetObject())) { Widget->SetTransparent(bTransparent); }
	return Screen;
}

void ABSPuzzleBase::SetScreenText(UWidgetComponent* Screen, const FText& Text, const FLinearColor& Color, float FontSize, bool bMirrored) const
{
	UBSPuzzleScreen* Widget = Screen ? Cast<UBSPuzzleScreen>(Screen->GetUserWidgetObject()) : nullptr;
	if (Widget)
	{
		Widget->SetContent(Text, Color, FontSize, bMirrored);
		Screen->RequestRenderUpdate();
	}
}

void ABSPuzzleBase::PlayCue(FName Cue, float Loudness) const
{
	BSWorld::PlayCueAt(this, Cue, GetActorLocation());
	if (Loudness > 0.f) { BSWorld::MakeNoise(this, GetActorLocation(), Loudness, EBSNoiseType::Machine, const_cast<ABSPuzzleBase*>(this)); }
}

void ABSPuzzleBase::Say(FName SubtitleKey, float Seconds) const { BSWorld::Subtitle(this, SubtitleKey, Seconds); }
