// TANIK / the Witness: body, presence and voice. Decisions live in ABSCreatureAIController.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Core/BSTypes.h"
#include "BSCreatureCharacter.generated.h"

class ABSCreatureAIController;
class UAudioComponent;
class USkeletalMesh;
class UStaticMeshComponent;

/** How the body exists in the scene. */
UENUM(BlueprintType)
enum class EBSCreaturePresence : uint8
{
	/** Not there: no rendering, no collision, no sound. */
	Hidden,
	Present,
	/** Seen only by scene captures (security camera, mirror). The room itself stays empty. */
	CaptureOnly,
	/** Only its shadow is drawn. */
	ShadowOnly
};

UENUM(BlueprintType)
enum class EBSCreatureGait : uint8 { Slow, Walk, Fast, Run };

/** Animation override for scripted poses. Auto = follow speed and state. */
UENUM(BlueprintType)
enum class EBSCreatureAnim : uint8 { Auto, Idle, Walk, Run, Search, Observe, Attack, InspectLocker, Retreat };

UCLASS()
class BLINDSPOT_API ABSCreatureCharacter : public ACharacter
{
	GENERATED_BODY()
public:
	ABSCreatureCharacter();

	/** Standing height in cm, used for visibility tests; the capsule is lower so it can stoop through doors. */
	static constexpr float BodyHeight = 225.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") bool bStartHidden = true;
	/** Patrol route name; None = does not patrol. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") FName Route = NAME_None;
	/** Yaw between the imported mesh and the actor's forward axis. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") float MeshYawOffset = -90.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BlindSpot") TSoftObjectPtr<USkeletalMesh> BodyMesh;

	/** Full presence on/off. Turning it off also ends a scripted pose. */
	UFUNCTION(BlueprintCallable, Category = "BlindSpot") void SetPresence(bool bVisible);
	void SetPresenceMode(EBSCreaturePresence Mode);
	EBSCreaturePresence GetPresenceMode() const { return Presence; }
	bool IsPresent() const { return Presence == EBSCreaturePresence::Present; }
	/** False while the placeholder is shown. */
	bool HasBody() const { return bHasBody; }

	UFUNCTION(BlueprintPure, Category = "BlindSpot") EBSCreatureState GetState() const;
	/** Inside the player's view and not occluded. False unless the presence is Present. */
	UFUNCTION(BlueprintPure, Category = "BlindSpot") bool IsVisibleToPlayer() const;

	/**
	 * Freezes the AI and stands the body at a floor transform. The caller is responsible for choosing an unseen place or moment.
	 * Used by apparitions, monitors and mirrors.
	 */
	void SetPosed(const FTransform& Floor, EBSCreatureAnim Anim, EBSCreaturePresence Mode);
	/** Ends the pose; the body becomes Hidden and the AI goes to Disappear. */
	void ClearPose();
	bool IsPosed() const { return bPosed; }
	/** Moves a posed body (delayed shadow). */
	void MovePosed(const FTransform& Floor);

	/** Places a hidden body on the floor and makes it Present. Fails when the place is in the player's view. */
	bool Emerge(const FTransform& Floor);

	void SetGait(EBSCreatureGait InGait);
	EBSCreatureGait GetGait() const { return Gait; }

	void SetAnimOverride(EBSCreatureAnim Anim) { AnimOverride = Anim; }
	EBSCreatureAnim GetAnimOverride() const { return AnimOverride; }

	/** The faceless head turns toward what it hears. */
	void SetHeadLook(const FVector& WorldTarget) { HeadTarget = WorldTarget; bHeadLook = true; }
	void ClearHeadLook() { bHeadLook = false; }
	bool GetHeadLook(FVector& OutTarget) const { OutTarget = HeadTarget; return bHeadLook; }

	ABSCreatureAIController* GetCreatureController() const;
	FVector GetFeetLocation() const;

	/** Alert, attack, whisper... attached to the head. */
	void PlayVoice(FName Cue);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION() void HandleMoved(float DeltaSeconds, FVector OldLocation, FVector OldVelocity);
	void HandleJointTimer();
	void StartLoops();
	void StopLoops(float FadeSeconds);
	void LoadBody();

	/** Shown only when SK_Witness is missing, so that a chase is never invisible. */
	UPROPERTY(VisibleAnywhere, Category = "BlindSpot") TObjectPtr<UStaticMeshComponent> Fallback;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> BreathLoop;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> RumbleLoop;

	EBSCreaturePresence Presence = EBSCreaturePresence::Hidden;
	EBSCreatureGait Gait = EBSCreatureGait::Walk;
	EBSCreatureAnim AnimOverride = EBSCreatureAnim::Auto;
	FVector HeadTarget = FVector::ZeroVector;
	bool bHeadLook = false;
	bool bPosed = false;
	bool bHasBody = false;
	float StrideDistance = 0.f;
	FTimerHandle JointTimer;
};
