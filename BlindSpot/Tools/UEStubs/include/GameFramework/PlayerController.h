// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "GameFramework/Controller.h"
#include "Camera/PlayerCameraManager.h"
#include "InputCoreTypes.h"
#include "GenericPlatform/ICursor.h"
#include "Engine/EngineBaseTypes.h"
class ULocalPlayer; class UPlayer; class UPlayerInput; class UCheatManager; class SWidget; class AHUD;
struct FInputModeDataBase { virtual ~FInputModeDataBase() {} };
struct FInputModeUIOnly : FInputModeDataBase { FInputModeUIOnly& SetWidgetToFocus(TSharedPtr<SWidget>); FInputModeUIOnly& SetLockMouseToViewportBehavior(EMouseLockMode); };
struct FInputModeGameAndUI : FInputModeDataBase { FInputModeGameAndUI& SetWidgetToFocus(TSharedPtr<SWidget>); FInputModeGameAndUI& SetLockMouseToViewportBehavior(EMouseLockMode); FInputModeGameAndUI& SetHideCursorDuringCapture(bool); };
struct FInputModeGameOnly : FInputModeDataBase { FInputModeGameOnly& SetConsumeCaptureMouseDown(bool); };
struct FViewTargetTransitionParams { float BlendTime; };
enum EViewTargetBlendFunction : int { VTBlend_Linear, VTBlend_Cubic, VTBlend_EaseIn, VTBlend_EaseOut, VTBlend_EaseInOut, VTBlend_PreBlended, VTBlend_MAX };
class APlayerController : public AController
{
	UE_STUB_CLASS(APlayerController, AController)
	TObjectPtr<UPlayer> Player; TObjectPtr<APlayerCameraManager> PlayerCameraManager; TSubclassOf<APlayerCameraManager> PlayerCameraManagerClass; TObjectPtr<UCheatManager> CheatManager; TSubclassOf<UCheatManager> CheatClass; TObjectPtr<UPlayerInput> PlayerInput; uint32 bShowMouseCursor : 1; uint32 bEnableClickEvents : 1; uint32 bEnableMouseOverEvents : 1; uint8 bForceFeedbackEnabled : 1; TEnumAsByte<EMouseCursor::Type> DefaultMouseCursor; TObjectPtr<AHUD> MyHUD; bool bAutoManageActiveCameraTarget; TArray<TObjectPtr<AActor>> HiddenActors;
	ULocalPlayer* GetLocalPlayer() const; virtual void SetInputMode(const FInputModeDataBase&); virtual void SetViewTarget(AActor* NewViewTarget, FViewTargetTransitionParams = FViewTargetTransitionParams()); virtual void SetViewTargetWithBlend(AActor* NewViewTarget, float BlendTime = 0, EViewTargetBlendFunction = VTBlend_Linear, float BlendExp = 0, bool bLockOutgoing = false); virtual AActor* GetViewTarget() const override; virtual void GetPlayerViewPoint(FVector&, FRotator&) const override; void GetViewportSize(int32&, int32&) const; bool GetMousePosition(float&, float&) const; void SetMouseLocation(const int, const int); bool IsInputKeyDown(const FKey) const; bool WasInputKeyJustPressed(FKey) const; bool WasInputKeyJustReleased(FKey) const; float GetInputAnalogKeyState(const FKey) const; void GetInputMouseDelta(float&, float&) const; bool IsPaused() const; void SetShowMouseCursor(bool); virtual void AddPitchInput(float); virtual void AddYawInput(float); virtual void AddRollInput(float); void FlushPressedKeys(); virtual void PlayerTick(float); bool ProjectWorldLocationToScreen(FVector, FVector2D&, bool = false) const; bool DeprojectScreenPositionToWorld(float, float, FVector&, FVector&) const; virtual FString ConsoleCommand(const FString&, bool = true); void EnableCheats(); virtual void AddCheats(bool = false); virtual void SetupInputComponent(); virtual void UpdateRotation(float); virtual void SpawnPlayerCameraManager(); virtual void PostProcessInput(const float, const bool); virtual void PreProcessInput(const float, const bool);
};
