// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "Components/InputComponent.h"
#include "InputAction.h"
#include "InputTriggers.h"
struct FEnhancedInputActionEventBinding { uint32 GetHandle() const; };
class UEnhancedInputComponent : public UInputComponent { UE_STUB_CLASS(UEnhancedInputComponent, UInputComponent)
	template<class U, class B, class... V> requires std::is_base_of_v<B, U> FEnhancedInputActionEventBinding& BindAction(const UInputAction* Action, ETriggerEvent TriggerEvent, U* Object, void (B::*Func)(V...), std::type_identity_t<V>... Vars) { static_assert(UEStub::CUObject<U>); return *(FEnhancedInputActionEventBinding*)nullptr; }
	template<class U, class B, class... V> requires std::is_base_of_v<B, U> FEnhancedInputActionEventBinding& BindAction(const UInputAction* Action, ETriggerEvent TriggerEvent, U* Object, void (B::*Func)(const FInputActionValue&, V...), std::type_identity_t<V>... Vars) { return *(FEnhancedInputActionEventBinding*)nullptr; }
	template<class U, class B, class... V> requires std::is_base_of_v<B, U> FEnhancedInputActionEventBinding& BindAction(const UInputAction* Action, ETriggerEvent TriggerEvent, U* Object, void (B::*Func)(const FInputActionInstance&, V...), std::type_identity_t<V>... Vars) { return *(FEnhancedInputActionEventBinding*)nullptr; }
	FEnhancedInputActionEventBinding& BindAction(const UInputAction* Action, ETriggerEvent TriggerEvent, UObject* Object, FName FunctionName); };
