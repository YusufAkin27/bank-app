// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "UObject/Object.h"
class UDeveloperSettings : public UObject { UE_STUB_CLASS(UDeveloperSettings, UObject) virtual FName GetContainerName() const; virtual FName GetCategoryName() const; virtual FName GetSectionName() const;
#if WITH_EDITOR
	virtual FText GetSectionText() const; virtual FText GetSectionDescription() const; virtual bool SupportsAutoRegistration() const { return true; }
#endif
protected: FName CategoryName; FName SectionName; };
