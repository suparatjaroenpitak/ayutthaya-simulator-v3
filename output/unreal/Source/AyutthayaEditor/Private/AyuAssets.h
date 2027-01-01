#pragma once
#include "CoreMinimal.h"

/** Makes /Game/Ayutthaya out of the files of the web game: pictures, materials, meshes. Only what changed since the last time. */
namespace AyuAssets
{
	/** How many assets are missing or older than the game. */
	int32 Stale();
	/** -> true when everything is there afterwards. */
	bool Build(bool bAll);

	FString Setup();
	bool Save(UObject* Asset);
	UPackage* Package(const FString& Folder, const FString& Name);
	bool BuildMaterials();
}
