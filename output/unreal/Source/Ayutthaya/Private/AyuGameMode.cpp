#include "AyuGameMode.h"
#include "AyuStage.h"
#include "Engine/World.h"

AAyuGameMode::AAyuGameMode() { DefaultPawnClass = nullptr; }

void AAyuGameMode::StartPlay()
{
	Super::StartPlay();
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	GetWorld()->SpawnActor<AAyuStage>(AAyuStage::StaticClass(), FTransform::Identity, P);
}
