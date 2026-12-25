#include "Interaction/BSPickupActor.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Interaction/BSWorldHelpers.h"
#include "Inventory/BSInventoryComponent.h"
#include "Player/BSFlashlightComponent.h"
#include "Player/BSPlayerCharacter.h"
#include "TimerManager.h"

ABSItemActorBase::ABSItemActorBase()
{
	MeshComponent = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	MeshComponent->SetMobility(EComponentMobility::Movable);
	MeshComponent->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	MeshComponent->SetCanEverAffectNavigation(false);
	SetRootComponent(MeshComponent);

	QueryBox = CreateDefaultSubobject<UBoxComponent>(TEXT("QueryBox"));
	QueryBox->SetupAttachment(MeshComponent);
	QueryBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	QueryBox->SetCollisionObjectType(ECC_WorldDynamic);
	QueryBox->SetCollisionResponseToAllChannels(ECR_Ignore);
	QueryBox->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	QueryBox->SetGenerateOverlapEvents(false);
	QueryBox->SetCanEverAffectNavigation(false);
}

void ABSItemActorBase::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BSWorld::ApplyMesh(MeshComponent, Mesh);
	if (const UStaticMesh* Loaded = MeshComponent->GetStaticMesh())
	{
		const FBoxSphereBounds Local = Loaded->GetBounds();
		QueryBox->SetRelativeLocation(Local.Origin);
		QueryBox->SetBoxExtent(Local.BoxExtent.ComponentMax(FVector(2.0)) + FVector(1.0));
	}
	else
	{
		QueryBox->SetRelativeLocation(FVector::ZeroVector);
		QueryBox->SetBoxExtent(FVector(6.0));
	}
}

void ABSItemActorBase::SetFocused_Implementation(bool bFocused)
{
	// Read by the outline post process, if the map has one.
	MeshComponent->SetRenderCustomDepth(bFocused);
	MeshComponent->SetCustomDepthStencilValue(1);
}

bool ABSItemActorBase::GetHandTarget_Implementation(FTransform& OutTransform) const
{
	OutTransform = FTransform(GetActorRotation(), MeshComponent->Bounds.Origin);
	return true;
}

void ABSItemActorBase::CaptureState_Implementation(FBSActorState& OutState) const
{
	BSState::SetBool(OutState, TEXT("Used"), bUsed);
}

void ABSItemActorBase::RestoreState_Implementation(const FBSActorState& State)
{
	bUsed = BSState::GetBool(State, TEXT("Used"), bUsed);
	if (bUsed) { OnUsedRestored(); }
}

void ABSItemActorBase::RaiseToEyes(APawn* User, EBSPlayerAnim Anim)
{
	FTimerManager& Timers = GetWorldTimerManager();
	if (Timers.IsTimerActive(RaiseTimer)) { return; }
	constexpr float RaiseSeconds = 0.8f;
	constexpr float LargestHeldRadius = 24.f;
	// Binders and ledgers are read where they lie.
	const bool bLiftable = MeshComponent->GetStaticMesh() && MeshComponent->Bounds.SphereRadius < LargestHeldRadius;
	ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(User);
	const float Seconds = Player && bLiftable ? Player->PlayHands(Anim, MeshComponent->GetStaticMesh(), this) : 0.f;
	if (Seconds <= 0.f)
	{
		OnRaised();
		return;
	}
	Reader = User;
	RaiseAnim = Anim;
	MeshComponent->SetVisibility(false);
	Timers.SetTimer(RaiseTimer, this, &ABSItemActorBase::FinishRaise, FMath::Min(RaiseSeconds, Seconds), false);
	Timers.SetTimer(PutBackTimer, this, &ABSItemActorBase::PutBack, Seconds, false);
}

void ABSItemActorBase::FinishRaise()
{
	// Hit, or doing something else by now: not read.
	const ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(Reader.Get());
	if (Player && Player->GetHandAction() == RaiseAnim) { OnRaised(); }
}

void ABSItemActorBase::PutBack()
{
	MeshComponent->SetVisibility(true);
}

bool ABSPickupActor::CanInteract_Implementation(APawn* InstigatorPawn) const
{
	return !bUsed && !ItemId.IsNone() && Super::CanInteract_Implementation(InstigatorPawn);
}

FName ABSPickupActor::ResolvePromptKey(const APawn* InstigatorPawn) const
{
	return TEXT("Prompt_Take");
}

void ABSPickupActor::BeginInteract_Implementation(APawn* InstigatorPawn, const FHitResult& Hit)
{
	UBSInventoryComponent* Inventory = InventoryOf(InstigatorPawn);
	if (bUsed || !Inventory) { return; }
	if (!Inventory->AddItem(ItemId, Count))
	{
		BSWorld::Subtitle(this, TEXT("Msg_InventoryFull"));
		return;
	}
	bUsed = true;
	ABSPlayerCharacter* Player = Cast<ABSPlayerCharacter>(InstigatorPawn);
	if (Player) { Player->PlayHands(EBSPlayerAnim::Pickup, MeshComponent->GetStaticMesh(), this); }
	if (ItemId == TEXT("Flashlight") && Player && Player->GetFlashlight()) { Player->GetFlashlight()->SetOwned(true); }
	BSWorld::PlayCueAt(this, TEXT("Pickup"), GetActorLocation());
	HidePickup();
	BSWorld::SetStoryFlag(this, SetFlag);
}

void ABSPickupActor::SetActorHiddenInGame(bool bNewHidden)
{
	Super::SetActorHiddenInGame(bNewHidden || bUsed);
}

void ABSPickupActor::HidePickup()
{
	// Kept in the world so that the save file can still name it.
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
}

void ABSPickupActor::OnUsedRestored()
{
	HidePickup();
}
