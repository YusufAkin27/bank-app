// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
#include "Engine/EngineTypes.h"
#include "Engine/EngineBaseTypes.h"
class UActorComponent : public UObject
{
	UE_STUB_CLASS(UActorComponent, UObject)
	FActorComponentTickFunction PrimaryComponentTick; TArray<FName> ComponentTags;
	uint8 bAutoActivate : 1; uint8 bWantsInitializeComponent : 1; uint8 bEditableWhenInherited : 1; uint8 bIsEditorOnly : 1;
	AActor* GetOwner() const; template<class T> T* GetOwner() const { return Cast<T>(GetOwner()); } virtual UWorld* GetWorld() const override; bool ComponentHasTag(FName) const; class ULevel* GetComponentLevel() const;
	virtual void BeginPlay(); virtual void EndPlay(const EEndPlayReason::Type); virtual void InitializeComponent(); virtual void UninitializeComponent(); virtual void OnComponentCreated(); virtual void OnComponentDestroyed(bool); virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction); virtual void SetComponentTickEnabled(bool); virtual bool IsComponentTickEnabled() const; void SetComponentTickInterval(float); void SetTickGroup(ETickingGroup); void SetTickableWhenPaused(bool);
	virtual void Activate(bool bReset = false); virtual void Deactivate(); virtual void SetActive(bool, bool = false); bool IsActive() const; void SetAutoActivate(bool); void ToggleActive();
	void RegisterComponent(); void RegisterComponentWithWorld(UWorld*); void UnregisterComponent(); virtual void DestroyComponent(bool bPromoteChildren = false); void ReregisterComponent(); bool IsRegistered() const; bool HasBegunPlay() const; bool IsBeingDestroyed() const; void MarkRenderStateDirty(); void MarkRenderTransformDirty(); void MarkRenderDynamicDataDirty(); bool IsRenderStateCreated() const;
	void AddTickPrerequisiteActor(AActor*); void AddTickPrerequisiteComponent(UActorComponent*); void RemoveTickPrerequisiteActor(AActor*); void RemoveTickPrerequisiteComponent(UActorComponent*); void SetCanEverAffectNavigation(bool); bool CanEverAffectNavigation() const; void SetIsReplicated(bool);
protected: virtual void OnRegister(); virtual void OnUnregister(); virtual void SendRenderDynamicData_Concurrent();
};
