#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "AyuGameMode.generated.h"

/** Puts AAyuStage into the empty level. The rules of the game itself are in the page (src/ of the web game). */
UCLASS()
class AYUTTHAYA_API AAyuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AAyuGameMode();
	virtual void StartPlay() override;
};
