#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AyuStage.generated.h"

class UCameraComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UPostProcessComponent;
class UProceduralMeshComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class USpotLightComponent;
class UStaticMesh;
class UTexture2D;
class UVolumetricCloudComponent;

/** The whole picture: takes what the page sends (AyuProtocol.h) and keeps lists of copies, ground, sky, lamps and the camera in step with it. */
UCLASS(Config = Game)
class AYUTTHAYA_API AAyuStage : public AActor
{
	GENERATED_BODY()

public:
	AAyuStage();
	AAyuStage(FVTableHelper& Helper);                  // both needed because FImpl is only known in the .cpp
	virtual ~AAyuStage() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(Config) int32 Port = 5377;
	UPROPERTY(Config) float SunLux = 2.2f;
	UPROPERTY(Config) float SkyPower = 1.f;
	UPROPERTY(Config) float Exposure = 0.f;
	UPROPERTY(Config) float NightExposure = 2.2f;
	UPROPERTY(Config) float RoomExposure = 1.f;
	UPROPERTY(Config) float LampCandela = 45.f;

private:
	friend struct FAyuVisitor;

	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<USkyLightComponent> Sky;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Air;
	UPROPERTY() TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Post;
	UPROPERTY() TObjectPtr<USpotLightComponent> HeadLamp;
	UPROPERTY() TObjectPtr<UPointLightComponent> Flash;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Sprites;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Rain;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps;
	UPROPERTY() TMap<int32, TObjectPtr<UInstancedStaticMeshComponent>> Lists;       // copies of a model
	UPROPERTY() TMap<int32, TObjectPtr<UProceduralMeshComponent>> Shapes;          // ground, roads, broken buildings
	UPROPERTY() TMap<FName, TObjectPtr<UMaterialInstanceDynamic>> Materials;
	UPROPERTY() TMap<FString, TObjectPtr<UStaticMesh>> Meshes;
	UPROPERTY() TObjectPtr<UTexture2D> Bones;

	struct FImpl;
	TUniquePtr<FImpl> Impl;

	UMaterialInstanceDynamic* Material(FName Name);
	UStaticMesh* Mesh(const FString& Name);
	void Browser();
	void Input(bool bGrabbed);
	void Everywhere(FName Name, float Value);
	void MakeRain();
};
