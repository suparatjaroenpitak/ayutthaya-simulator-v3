#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "AyuBuildCommandlet.generated.h"

/** UnrealEditor-Cmd Ayutthaya.uproject -run=AyuBuild [-all] : makes the assets without opening the editor. */
UCLASS()
class UAyuBuildCommandlet : public UCommandlet
{
	GENERATED_BODY()

public:
	virtual int32 Main(const FString& Params) override;
};
