// Hand-written mock, not engine code. See Tools/UEStubs/README.md.
#pragma once
#include "CoreMinimal.h"
class IModuleInterface { public: virtual ~IModuleInterface() {} virtual void StartupModule() {} virtual void ShutdownModule() {} virtual bool IsGameModule() const { return false; } };
class FDefaultModuleImpl : public IModuleInterface {}; class FDefaultGameModuleImpl : public FDefaultModuleImpl {};
#define IMPLEMENT_PRIMARY_GAME_MODULE(ModuleImplClass, ModuleName, DEPRECATED_GameName) ModuleImplClass GStubModule##ModuleName;
#define IMPLEMENT_MODULE(ModuleImplClass, ModuleName) ModuleImplClass GStubModule##ModuleName;
