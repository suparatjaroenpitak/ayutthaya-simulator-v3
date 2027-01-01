#include "AyuStage.h"
#include "AyuConvert.h"
#include "AyuHost.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "SWebBrowser.h"
#include "Widgets/SWeakWidget.h"

DEFINE_LOG_CATEGORY_STATIC(LogAyutthaya, Log, All);

static const TCHAR* const Folder = TEXT("/Game/Ayutthaya");

/** The keys of Unreal by the names that a web page knows. */
static const TArray<TPair<FKey, const TCHAR*>>& Keys()
{
	static const TArray<TPair<FKey, const TCHAR*>> L = {
		{EKeys::W, TEXT("KeyW")}, {EKeys::A, TEXT("KeyA")}, {EKeys::S, TEXT("KeyS")}, {EKeys::D, TEXT("KeyD")}, {EKeys::Q, TEXT("KeyQ")}, {EKeys::E, TEXT("KeyE")}, {EKeys::R, TEXT("KeyR")}, {EKeys::F, TEXT("KeyF")},
		{EKeys::G, TEXT("KeyG")}, {EKeys::H, TEXT("KeyH")}, {EKeys::C, TEXT("KeyC")}, {EKeys::V, TEXT("KeyV")}, {EKeys::B, TEXT("KeyB")}, {EKeys::X, TEXT("KeyX")}, {EKeys::Z, TEXT("KeyZ")}, {EKeys::N, TEXT("KeyN")},
		{EKeys::M, TEXT("KeyM")}, {EKeys::P, TEXT("KeyP")}, {EKeys::T, TEXT("KeyT")}, {EKeys::I, TEXT("KeyI")}, {EKeys::J, TEXT("KeyJ")}, {EKeys::K, TEXT("KeyK")}, {EKeys::L, TEXT("KeyL")}, {EKeys::O, TEXT("KeyO")}, {EKeys::U, TEXT("KeyU")}, {EKeys::Y, TEXT("KeyY")},
		{EKeys::One, TEXT("Digit1")}, {EKeys::Two, TEXT("Digit2")}, {EKeys::Three, TEXT("Digit3")}, {EKeys::Four, TEXT("Digit4")}, {EKeys::Five, TEXT("Digit5")}, {EKeys::Six, TEXT("Digit6")}, {EKeys::Seven, TEXT("Digit7")}, {EKeys::Eight, TEXT("Digit8")}, {EKeys::Nine, TEXT("Digit9")}, {EKeys::Zero, TEXT("Digit0")},
		{EKeys::SpaceBar, TEXT("Space")}, {EKeys::Enter, TEXT("Enter")}, {EKeys::Tab, TEXT("Tab")}, {EKeys::Escape, TEXT("Escape")}, {EKeys::LeftShift, TEXT("ShiftLeft")}, {EKeys::RightShift, TEXT("ShiftRight")}, {EKeys::LeftControl, TEXT("ControlLeft")}, {EKeys::LeftAlt, TEXT("AltLeft")},
		{EKeys::Up, TEXT("ArrowUp")}, {EKeys::Down, TEXT("ArrowDown")}, {EKeys::Left, TEXT("ArrowLeft")}, {EKeys::Right, TEXT("ArrowRight")},
	};
	return L;
}

struct AAyuStage::FImpl
{
	struct FGeo { TArray<float> V; TArray<int32> I; };
	struct FList { TArray<float> Custom; int32 Stride = 0; };

	TUniquePtr<FAyuHost> Host;
	TSharedPtr<SWebBrowser> Page;
	TSharedPtr<SWidget> Layer;
	TMap<uint32, FGeo> Geometry;
	TMap<int32, FList> ListOf;
	TMap<int32, uint32> ShapeGeometry;      // what a shape component was made from
	TSet<FString> Missing;
	Ayu::FView View{};
	TArray<float> LampData;
	int32 NumSprites = 0;
	bool bView = false, bGrabbed = false;
};

static FVector ToPlace(const float* P) { double O[3]; Ayu::Place(P, O); return FVector(O[0], O[1], O[2]); }
static FVector ToDirection(const float* P) { double O[3]; Ayu::Direction(P, O); return FVector(O[0], O[1], O[2]); }
static FTransform ToTransform(const float* M)
{
	double X[3], Y[3], Z[3], O[3];
	Ayu::Axes(M, X, Y, Z, O);
	return FTransform(FMatrix(FPlane(X[0], X[1], X[2], 0.), FPlane(Y[0], Y[1], Y[2], 0.), FPlane(Z[0], Z[1], Z[2], 0.), FPlane(O[0], O[1], O[2], 1.)));
}

AAyuStage::AAyuStage() : Impl(MakeUnique<FImpl>())
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	RootComponent->SetMobility(EComponentMobility::Movable);

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);
	Camera->bConstrainAspectRatio = false;

	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(RootComponent);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->bAtmosphereSunLight = true;
	Sun->bCastCloudShadows = true;
	Sun->LightSourceAngle = .5357f;

	Air = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Air"));
	Air->SetupAttachment(RootComponent);
	Clouds = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Clouds"));
	Clouds->SetupAttachment(RootComponent);

	Sky = CreateDefaultSubobject<USkyLightComponent>(TEXT("Sky"));
	Sky->SetupAttachment(RootComponent);
	Sky->SetMobility(EComponentMobility::Movable);
	Sky->bRealTimeCapture = true;

	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"));
	Fog->SetupAttachment(RootComponent);

	Post = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Post"));
	Post->SetupAttachment(RootComponent);
	Post->bUnbound = true;
	FPostProcessSettings& S = Post->Settings;
	S.bOverride_AutoExposureMethod = true; S.AutoExposureMethod = AEM_Manual;      // the game decides how bright a picture is, as on the web
	S.bOverride_AutoExposureApplyPhysicalCameraExposure = true; S.AutoExposureApplyPhysicalCameraExposure = false;
	S.bOverride_AutoExposureBias = true;
	S.bOverride_DynamicGlobalIlluminationMethod = true; S.DynamicGlobalIlluminationMethod = EDynamicGlobalIlluminationMethod::Lumen;
	S.bOverride_ReflectionMethod = true; S.ReflectionMethod = EReflectionMethod::Lumen;
	S.bOverride_LumenSceneDetail = true; S.LumenSceneDetail = 2.f;
	S.bOverride_LumenFinalGatherQuality = true; S.LumenFinalGatherQuality = 1.5f;
	S.bOverride_bMegaLights = true; S.bMegaLights = true;
	S.bOverride_BloomIntensity = true; S.BloomIntensity = .4f;
	S.bOverride_VignetteIntensity = true; S.VignetteIntensity = .25f;
	S.bOverride_MotionBlurAmount = true; S.MotionBlurAmount = 0.f;

	HeadLamp = CreateDefaultSubobject<USpotLightComponent>(TEXT("HeadLamp"));
	HeadLamp->SetupAttachment(RootComponent);
	HeadLamp->SetMobility(EComponentMobility::Movable);
	HeadLamp->SetIntensityUnits(ELightUnits::Candelas);
	HeadLamp->SetIntensity(260.f);
	HeadLamp->SetAttenuationRadius(6000.f);
	HeadLamp->SetOuterConeAngle(31.5f);
	HeadLamp->SetInnerConeAngle(14.f);
	HeadLamp->SetLightColor(FLinearColor(1.f, .87f, .62f));
	HeadLamp->SetVisibility(false);

	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(RootComponent);
	Flash->SetMobility(EComponentMobility::Movable);
	Flash->SetIntensityUnits(ELightUnits::Candelas);
	Flash->SetAttenuationRadius(4000.f);
	Flash->SetLightColor(FLinearColor(1.f, .6f, .25f));
	Flash->SetCastShadows(false);
	Flash->SetVisibility(false);

	Sprites = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Sprites"));
	Rain = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Rain"));
	for (UProceduralMeshComponent* C : {Sprites.Get(), Rain.Get()})
	{
		C->SetupAttachment(RootComponent);
		C->SetCastShadow(false);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Rain->SetVisibility(false);
	Rain->SetBoundsScale(400.f);      // the material carries it along with the camera

	for (int32 i = 0; i < 49; i++)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Lamp%d"), i));
		L->SetupAttachment(RootComponent);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetAttenuationRadius(2800.f);
		L->SetSourceRadius(8.f);
		L->SetLightColor(FLinearColor(1.f, .74f, .44f));
		L->SetVisibility(false);
		Lamps.Add(L);
	}
}

AAyuStage::AAyuStage(FVTableHelper& Helper) : Super(Helper) {}
AAyuStage::~AAyuStage() = default;

void AAyuStage::BeginPlay()
{
	Super::BeginPlay();
	const FString Web = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectDir(), TEXT("Web")));
	Impl->Host = MakeUnique<FAyuHost>(Web);
	const FString Url = Impl->Host->Open(Port);
	if (Url.IsEmpty() || !FPaths::FileExists(Web / TEXT("index.html")))
	{
		UE_LOG(LogAyutthaya, Error, TEXT("The game cannot start: %s"), Url.IsEmpty() ? TEXT("no free port") : *FString::Printf(TEXT("nothing in %s, run npm run unreal"), *Web));
		if (GEngine) GEngine->AddOnScreenDebugMessage(-1, 60.f, FColor::Red, Url.IsEmpty() ? TEXT("No free port for the game") : TEXT("Folder Web/ is empty: npm run unreal"));
		return;
	}
	UE_LOG(LogAyutthaya, Display, TEXT("The game runs at %s"), *Url);
	MakeRain();

	if (!GetWorld()->GetGameViewport()) return;
	SAssignNew(Impl->Page, SWebBrowser)
		.InitialURL(Url)
		.ShowControls(false)
		.ShowAddressBar(false)
		.ShowErrorMessage(false)
		.SupportsTransparency(true)
		.BackgroundColor(FColor(0, 0, 0, 0))
		.BrowserFrameRate(60);
	Impl->Layer = SNew(SWeakWidget).PossiblyNullContent(Impl->Page);
	GetWorld()->GetGameViewport()->AddViewportWidgetContent(Impl->Layer.ToSharedRef(), 10);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) PC->SetViewTarget(this);
	Input(false);
}

void AAyuStage::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Impl->Layer.IsValid() && GetWorld() && GetWorld()->GetGameViewport()) GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Impl->Layer.ToSharedRef());
	Impl->Layer.Reset();
	Impl->Page.Reset();
	Impl->Host.Reset();
	Super::EndPlay(Reason);
}

UMaterialInstanceDynamic* AAyuStage::Material(FName Name)
{
	if (const TObjectPtr<UMaterialInstanceDynamic>* Found = Materials.Find(Name)) return *Found;
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("%s/Materials/%s.%s"), Folder, *Name.ToString(), *Name.ToString()));
	UMaterialInstanceDynamic* M = Base ? UMaterialInstanceDynamic::Create(Base, this) : nullptr;
	Materials.Add(Name, M);
	if (M && Bones) M->SetTextureParameterValue(TEXT("Bones"), Bones);
	return M;
}

UStaticMesh* AAyuStage::Mesh(const FString& Name)
{
	if (const TObjectPtr<UStaticMesh>* Found = Meshes.Find(Name)) return *Found;
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s/Meshes/SM_%s.SM_%s"), Folder, *Name, *Name));
	Meshes.Add(Name, M);
	if (!M)
	{
		Impl->Missing.Add(Name);
		UE_LOG(LogAyutthaya, Warning, TEXT("No mesh SM_%s. In the editor: Tools > Ayutthaya > Build assets"), *Name);
		if (GEngine) GEngine->AddOnScreenDebugMessage(5377, 20.f, FColor::Yellow, FString::Printf(TEXT("%d meshes are not built yet: Tools > Ayutthaya > Build assets"), Impl->Missing.Num()));
	}
	return M;
}

void AAyuStage::Everywhere(FName Name, float Value)
{
	for (const TPair<FName, TObjectPtr<UMaterialInstanceDynamic>>& M : Materials) if (M.Value) M.Value->SetScalarParameterValue(Name, Value);
}

/** Puts what the page tells into components. */
struct FAyuVisitor
{
	AAyuStage& S;
	AAyuStage::FImpl& I;

	void View(const Ayu::FView& V) { I.View = V; I.bView = true; }
	void Lamps(uint32 N, const float* D) { I.LampData.Reset(); I.LampData.Append(D, N * 4); }
	void Geometry(const Ayu::FGeometry& G)
	{
		AAyuStage::FImpl::FGeo& Q = I.Geometry.Add(G.Id);
		Q.V.Append(G.V, G.Vertices * Ayu::VertexFloats);
		Q.I.Append(reinterpret_cast<const int32*>(G.I), G.Indices);
	}
	void Drop(uint32 Id) { I.Geometry.Remove(Id); }

	void Gone(uint32 Id)
	{
		const int32 K = static_cast<int32>(Id);
		if (TObjectPtr<UInstancedStaticMeshComponent>* L = S.Lists.Find(K)) { if (*L) (*L)->ClearInstances(); if (AAyuStage::FImpl::FList* Q = I.ListOf.Find(K)) Q->Custom.Reset(); }      // the same list comes back soon
		if (TObjectPtr<UProceduralMeshComponent>* P = S.Shapes.Find(K)) { if (*P) (*P)->DestroyComponent(); S.Shapes.Remove(K); I.ShapeGeometry.Remove(K); }
	}

	void Set(const Ayu::FSet& Q) { if (Q.Kind == Ayu::EKind::Model || Q.Kind == Ayu::EKind::Skin) List(Q); else Shape(Q); }

	void List(const Ayu::FSet& Q)
	{
		const int32 K = static_cast<int32>(Q.Id), N = static_cast<int32>(Q.Count), C = Ayu::CustomFloats(Q);
		TObjectPtr<UInstancedStaticMeshComponent>& L = S.Lists.FindOrAdd(K);
		AAyuStage::FImpl::FList& Was = I.ListOf.FindOrAdd(K);
		if (!L)
		{
			const FString Name = UTF8_TO_TCHAR(Q.Model.c_str());
			UStaticMesh* Mesh = S.Mesh(Name);
			if (!Mesh) return;
			L = NewObject<UInstancedStaticMeshComponent>(&S);
			L->SetMobility(EComponentMobility::Movable);
			L->SetupAttachment(S.GetRootComponent());
			L->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			L->SetCanEverAffectNavigation(false);
			L->SetStaticMesh(Mesh);
			const TArray<FStaticMaterial>& Slots = Mesh->GetStaticMaterials();
			for (int32 i = 0; i < Slots.Num(); i++) if (UMaterialInstanceDynamic* M = S.Material(Slots[i].MaterialSlotName)) L->SetMaterial(i, M);
			const bool bGrass = Name.StartsWith(TEXT("grass")) || Name == TEXT("lawn"), bGlass = Name.EndsWith(TEXT("__pane"));
			L->SetCastShadow(!bGrass && !bGlass);
			if (Q.Kind == Ayu::EKind::Skin) { L->SetAffectDistanceFieldLighting(false); L->SetEvaluateWorldPositionOffset(true); }
			L->SetNumCustomDataFloats(C);
			L->RegisterComponent();
		}
		TArray<FTransform> T;
		T.Reserve(N);
		for (int32 i = 0; i < N; i++) T.Add(ToTransform(Q.D + i * Q.Stride));
		const bool bSame = L->GetInstanceCount() == N;
		if (bSame) L->BatchUpdateInstancesTransforms(0, T, true, false, false);
		else { L->ClearInstances(); L->PreAllocateInstancesMemory(N); L->AddInstances(T, false, true, false); }
		TArray<float> Custom;
		Custom.Reserve(N * C);
		for (int32 i = 0; i < N; i++) Custom.Append(Q.D + i * Q.Stride + 12, C);
		if (!bSame || Custom != Was.Custom) for (int32 i = 0; i < N; i++) for (int32 k = 0; k < C; k++) if (!bSame || Custom[i * C + k] != Was.Custom[i * C + k]) L->SetCustomDataValue(i, k, Custom[i * C + k], false);
		Was.Custom = MoveTemp(Custom);
		L->MarkRenderInstancesDirty();
	}

	void Shape(const Ayu::FSet& Q)
	{
		const int32 K = static_cast<int32>(Q.Id);
		const AAyuStage::FImpl::FGeo* G = I.Geometry.Find(Q.Geometry);
		if (!G || !Q.Count) return;
		TObjectPtr<UProceduralMeshComponent>& P = S.Shapes.FindOrAdd(K);
		if (!P)
		{
			P = NewObject<UProceduralMeshComponent>(&S);
			P->SetMobility(EComponentMobility::Movable);
			P->SetupAttachment(S.GetRootComponent());
			P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			P->SetCanEverAffectNavigation(false);
			P->SetCastShadow(Q.Kind == Ayu::EKind::City || Q.Kind == Ayu::EKind::Soil);
			P->RegisterComponent();
		}
		const uint32* Made = I.ShapeGeometry.Find(K);
		if (!Made || *Made != Q.Geometry) { Build(P, *G, Q.Kind); I.ShapeGeometry.Add(K, Q.Geometry); }
		P->SetWorldTransform(ToTransform(Q.D));
		if (Q.Kind == Ayu::EKind::Glow)
			if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(P->GetMaterial(0))) M->SetVectorParameterValue(TEXT("Glow"), FLinearColor(Q.Tint[0], Q.Tint[1], Q.Tint[2], Q.Tint[3]));
	}

	void Build(UProceduralMeshComponent* P, const AAyuStage::FImpl::FGeo& G, Ayu::EKind Kind)
	{
		const int32 N = G.V.Num() / Ayu::VertexFloats;
		TArray<FVector> V, Nr;
		TArray<FVector2D> Uv, Lay, None;
		TArray<FLinearColor> C;
		TArray<FProcMeshTangent> T;
		V.Reserve(N); Nr.Reserve(N); Uv.Reserve(N); Lay.Reserve(N); C.Reserve(N);
		TArray<FVector> Tan, Bin;                                         // directions in which u and v grow
		Tan.Init(FVector::ZeroVector, N); Bin.Init(FVector::ZeroVector, N);
		for (int32 i = 0; i < N; i++)
		{
			const float* D = G.V.GetData() + i * Ayu::VertexFloats;
			const float U = Ayu::UvScale(FMath::RoundToInt(D[12]));
			V.Add(ToPlace(D)); Nr.Add(ToDirection(D + 3).GetSafeNormal(1e-8, FVector::UpVector)); Uv.Add(FVector2D(D[6] * U, D[7] * U));
			Lay.Add(FVector2D(D[12], D[13])); C.Add(FLinearColor(D[8], D[9], D[10], D[11]));
		}
		// two materials: what has holes in it (leaves), and the rest
		TArray<int32> Solid, Leaf;
		for (int32 i = 0; i + 2 < G.I.Num(); i += 3)
		{
			const int32 a = G.I[i], b = G.I[i + 1], c = G.I[i + 2], L = FMath::RoundToInt(Lay[a].X);
			TArray<int32>& To = Kind == Ayu::EKind::City && (L == 18 || L == 19 || L == 20 || L == 29 || L == 33) ? Leaf : Solid;
			To.Add(a); To.Add(b); To.Add(c);
			const FVector E = V[b] - V[a], F = V[c] - V[a];
			const FVector2D Q = Uv[b] - Uv[a], R = Uv[c] - Uv[a];
			const double Area = Q.X * R.Y - R.X * Q.Y;
			if (FMath::Abs(Area) > 1e-12) { const FVector X = (E * R.Y - F * Q.Y) / Area, Y = (F * Q.X - E * R.X) / Area; for (const int32 k : {a, b, c}) { Tan[k] += X; Bin[k] += Y; } }
		}
		T.Reserve(N);
		for (int32 i = 0; i < N; i++)
		{
			FVector X = Tan[i] - Nr[i] * (Tan[i] | Nr[i]);
			if (!X.Normalize()) { FVector Y; Nr[i].FindBestAxisVectors(X, Y); }
			T.Add(FProcMeshTangent(X, ((Nr[i] ^ X) | Bin[i]) < 0.));
		}
		P->ClearAllMeshSections();
		const TCHAR* Name = Kind == Ayu::EKind::Glass ? TEXT("M_Glass") : Kind == Ayu::EKind::Soil ? TEXT("M_Soil") : Kind == Ayu::EKind::Water ? TEXT("M_Water") : Kind == Ayu::EKind::Glow ? TEXT("M_Glow") : TEXT("M_City");
		if (Solid.Num())
		{
			P->CreateMeshSection_LinearColor(0, V, Solid, Nr, Uv, Lay, None, None, C, T, false, false);
			UMaterialInstanceDynamic* M = S.Material(Name);
			if (M && Kind == Ayu::EKind::Glow) M = UMaterialInstanceDynamic::Create(M->GetBaseMaterial(), &S);      // every ring has its own colour
			P->SetMaterial(0, M);
		}
		if (Leaf.Num()) { P->CreateMeshSection_LinearColor(1, V, Leaf, Nr, Uv, Lay, None, None, C, T, false, false); P->SetMaterial(1, S.Material(TEXT("M_Leaf"))); }
	}

	void Bones(const Ayu::FBones& B)
	{
		const int32 W = static_cast<int32>(B.Width), H = static_cast<int32>(B.Height);
		if (!S.Bones || S.Bones->GetSizeX() != W || S.Bones->GetSizeY() != H)
		{
			UTexture2D* T = UTexture2D::CreateTransient(W, H, PF_A32B32G32R32F);
			T->SRGB = false; T->Filter = TF_Nearest; T->CompressionSettings = TC_HDR; T->NeverStream = true; T->AddressX = T->AddressY = TA_Clamp;
			T->UpdateResource();
			S.Bones = T;
			for (const TPair<FName, TObjectPtr<UMaterialInstanceDynamic>>& M : S.Materials) if (M.Value) M.Value->SetTextureParameterValue(TEXT("Bones"), T);
		}
		const uint32 Pitch = W * 16, Size = Pitch * B.Rows;
		uint8* Copy = static_cast<uint8*>(FMemory::Malloc(Size));
		FMemory::Memcpy(Copy, B.D, Size);
		FUpdateTextureRegion2D* R = new FUpdateTextureRegion2D(0, B.Row, 0, 0, W, B.Rows);
		S.Bones->UpdateTextureRegions(0, 1, R, Pitch, 16, Copy, [](uint8* D, const FUpdateTextureRegion2D* Q) { FMemory::Free(D); delete Q; });
	}

	/** Squares that look at the camera, and stains that lie on the ground. */
	void Sprites(const Ayu::FSprites& Q)
	{
		if (!Q.Count) { if (I.NumSprites) S.Sprites->ClearAllMeshSections(); I.NumSprites = 0; return; }
		const FVector Ahead = ToDirection(I.View.Dir), Up0 = ToDirection(I.View.Up), Right = (Up0 ^ Ahead).GetSafeNormal(), Up = (Ahead ^ Right).GetSafeNormal();
		TArray<FVector> V, N;
		TArray<FVector2D> Uv, None;
		TArray<FLinearColor> C;
		TArray<FProcMeshTangent> T;
		TArray<int32> Ix;
		for (uint32 i = 0; i < Q.Count; i++)
		{
			const float* D = Q.D + i * Ayu::SpriteFloats;
			const bool bFlat = D[8] > .5f;
			const FVector P = ToPlace(D), X = (bFlat ? FVector::ForwardVector : Right) * D[3] * 50., Y = (bFlat ? FVector::RightVector : Up) * D[3] * 50.;
			const int32 B = V.Num();
			for (int32 k = 0; k < 4; k++)
			{
				const double a = k & 1 ? 1. : -1., b = k & 2 ? 1. : -1.;
				V.Add(P + X * a + Y * b); N.Add(bFlat ? FVector::UpVector : -Ahead); Uv.Add(FVector2D(a, b)); C.Add(FLinearColor(D[4], D[5], D[6], D[7])); T.Add(FProcMeshTangent(1.f, 0.f, 0.f));
			}
			Ix.Append({B, B + 1, B + 2, B + 2, B + 1, B + 3});
		}
		S.Sprites->CreateMeshSection_LinearColor(0, V, Ix, N, Uv, None, None, None, C, T, false, false);
		if (!I.NumSprites) S.Sprites->SetMaterial(0, S.Material(TEXT("M_Sprite")));
		I.NumSprites = static_cast<int32>(Q.Count);
	}
};

/** Streaks in a box of 30 m; the material lets them fall and keeps the box round the camera. */
void AAyuStage::MakeRain()
{
	TArray<FVector> V, N;
	TArray<FVector2D> Uv, None;
	TArray<FLinearColor> C;
	TArray<FProcMeshTangent> T;
	TArray<int32> Ix;
	FRandomStream R(7);
	for (int32 i = 0; i < 9000; i++)
	{
		const FVector P(R.FRandRange(0.f, 3000.f), R.FRandRange(0.f, 3000.f), R.FRandRange(0.f, 3000.f));
		const float A = R.FRandRange(0.f, UE_TWO_PI), Fade = R.FRandRange(.4f, 1.f);
		const FVector X(FMath::Cos(A) * .35, FMath::Sin(A) * .35, 0.);
		const int32 B = V.Num();
		for (int32 k = 0; k < 4; k++)
		{
			V.Add(P + X * (k & 1 ? 1. : -1.) + FVector(0., 0., k & 2 ? 42. : 0.)); N.Add(FVector::UpVector);
			Uv.Add(FVector2D(k & 1 ? 1. : 0., k & 2 ? 1. : 0.)); C.Add(FLinearColor(P.X / 3000.f, P.Y / 3000.f, P.Z / 3000.f, Fade)); T.Add(FProcMeshTangent(1.f, 0.f, 0.f));
		}
		Ix.Append({B, B + 1, B + 2, B + 2, B + 1, B + 3});
	}
	Rain->CreateMeshSection_LinearColor(0, V, Ix, N, Uv, None, None, None, C, T, false, false);
	Rain->SetMaterial(0, Material(TEXT("M_Rain")));
}

void AAyuStage::Input(bool bGrabbed)
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !Impl->Page.IsValid()) return;
	Impl->bGrabbed = bGrabbed;
	Impl->Page->SetVisibility(bGrabbed ? EVisibility::HitTestInvisible : EVisibility::Visible);
	PC->SetShowMouseCursor(!bGrabbed);
	if (bGrabbed) { PC->SetInputMode(FInputModeGameOnly()); PC->FlushPressedKeys(); FSlateApplication::Get().SetAllUserFocusToGameViewport(); }
	else { FInputModeUIOnly Mode; Mode.SetWidgetToFocus(Impl->Page); PC->SetInputMode(Mode); }
}

void AAyuStage::Browser()
{
	Ayu::TServer<FAyuNet>& Server = Impl->Host->Server;
	std::string Text;
	while (Server.NextText(Text))
	{
		const FString Said = UTF8_TO_TCHAR(Text.c_str());
		if (Said.Contains(TEXT("hello")))                                 // the page was loaded (anew): it tells everything once more
		{
			for (TPair<int32, TObjectPtr<UInstancedStaticMeshComponent>>& L : Lists) if (L.Value) L.Value->DestroyComponent();
			for (TPair<int32, TObjectPtr<UProceduralMeshComponent>>& P : Shapes) if (P.Value) P.Value->DestroyComponent();
			Lists.Empty(); Shapes.Empty(); Impl->Geometry.Empty(); Impl->ListOf.Empty(); Impl->ShapeGeometry.Empty();
		}
		if (Said.Contains(TEXT("full")))
			if (UGameUserSettings* U = GEngine->GetGameUserSettings()) { U->SetFullscreenMode(U->GetFullscreenMode() == EWindowMode::Windowed ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed); U->ApplyResolutionSettings(false); }
	}

	std::vector<uint8_t> Message;
	FAyuVisitor Visitor{*this, *Impl};
	while (Server.Next(Message)) if (!Ayu::Read(Message.data(), Message.size(), Visitor)) UE_LOG(LogAyutthaya, Error, TEXT("A picture of %d bytes cannot be read: Web/ and the C++ code are of different versions"), static_cast<int32>(Message.size()));

	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !Impl->bGrabbed) return;
	const auto Tell = [&Server](const FString& Json) { Server.Tell(TCHAR_TO_UTF8(*Json)); };
	double X = 0., Y = 0.;
	PC->GetInputMouseDelta(X, Y);
	if (X != 0. || Y != 0.) Tell(FString::Printf(TEXT("{\"k\":\"look\",\"x\":%.3f,\"y\":%.3f}"), X, -Y));
	for (const TPair<FKey, const TCHAR*>& K : Keys())
	{
		if (PC->WasInputKeyJustPressed(K.Key)) Tell(FString::Printf(TEXT("{\"k\":\"key\",\"code\":\"%s\",\"down\":true}"), K.Value));
		if (PC->WasInputKeyJustReleased(K.Key)) Tell(FString::Printf(TEXT("{\"k\":\"key\",\"code\":\"%s\",\"down\":false}"), K.Value));
	}
	const TPair<FKey, int32> Buttons[] = {{EKeys::LeftMouseButton, 0}, {EKeys::RightMouseButton, 2}};
	for (const TPair<FKey, int32>& B : Buttons)
	{
		if (PC->WasInputKeyJustPressed(B.Key)) Tell(FString::Printf(TEXT("{\"k\":\"btn\",\"b\":%d,\"down\":true}"), B.Value));
		if (PC->WasInputKeyJustReleased(B.Key)) Tell(FString::Printf(TEXT("{\"k\":\"btn\",\"b\":%d,\"down\":false}"), B.Value));
	}
	if (PC->WasInputKeyJustPressed(EKeys::MouseScrollUp)) Tell(TEXT("{\"k\":\"wheel\",\"d\":-1}"));
	if (PC->WasInputKeyJustPressed(EKeys::MouseScrollDown)) Tell(TEXT("{\"k\":\"wheel\",\"d\":1}"));
}

void AAyuStage::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Impl->Host.IsValid() || !Impl->Page.IsValid()) return;
	Browser();
	if (!Impl->bView) return;
	const Ayu::FView& V = Impl->View;
	if ((V.Grabbed > .5f) != Impl->bGrabbed) Input(V.Grabbed > .5f);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) if (PC->GetViewTarget() != this) PC->SetViewTarget(this);

	// the camera: the angle of the game is measured from top to bottom, Unreal's from left to right
	FVector2D Size(1280., 720.);
	if (UGameViewportClient* C = GetWorld()->GetGameViewport()) C->GetViewportSize(Size);
	const double Aspect = Size.Y > 1. ? Size.X / Size.Y : 16. / 9.;
	Camera->SetWorldLocationAndRotation(ToPlace(V.Eye), FRotationMatrix::MakeFromXZ(ToDirection(V.Dir), ToDirection(V.Up)).ToQuat());
	Camera->SetFieldOfView(static_cast<float>(FMath::RadiansToDegrees(2. * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(V.Fov * .5)) * Aspect))));

	// sun by day, moon by night
	const bool bMoon = V.Hour < 5.85f || V.Hour > 18.15f;
	Sun->SetWorldRotation((-ToDirection(V.Sun)).Rotation());
	Sun->SetLightColor(bMoon ? FLinearColor(.55f, .68f, 1.f) : FLinearColor(1.f, .96f, .9f));      // the air itself turns a low sun red
	Sun->SetIntensity(bMoon ? .06f : V.SunPower * SunLux);
	Sun->SetAtmosphereSunLight(!bMoon);
	Sky->SetIntensity(SkyPower * (bMoon ? .35f : 1.f));
	Clouds->SetVisibility(!bMoon || V.Rain > .1f);
	Fog->SetFogDensity(V.FogDensity * 9.f);
	Fog->SetFogHeightFalloff(.12f);
	Fog->SetFogInscatteringColor(FLinearColor(V.FogColor[0], V.FogColor[1], V.FogColor[2]) * (bMoon ? .05f : .25f));
	Fog->SetVolumetricFog(true);
	Post->Settings.AutoExposureBias = Exposure + NightExposure * V.Night + RoomExposure * V.Indoors * (1.f - .5f * V.Night);

	const int32 N = Impl->LampData.Num() / 4;
	for (int32 i = 0; i < Lamps.Num(); i++)
	{
		UPointLightComponent* L = Lamps[i];
		L->SetVisibility(i < N);
		if (i >= N) continue;
		const float* D = Impl->LampData.GetData() + i * 4;
		L->SetWorldLocation(ToPlace(D));
		const bool bRoom = D[3] < 0.f;
		L->SetIntensity(LampCandela * (bRoom ? -D[3] : D[3] * FMath::Max(.2f, V.Night)));
		L->SetCastShadows(bRoom || i < 16);
	}
	HeadLamp->SetVisibility(V.HeadOn > .5f);
	if (V.HeadOn > .5f) { const FVector A = ToPlace(V.Head), B = ToPlace(V.HeadAt); HeadLamp->SetWorldLocationAndRotation(A, (B - A).Rotation()); }
	Flash->SetVisibility(V.Flash > .05f);
	if (V.Flash > .05f) { Flash->SetWorldLocation(ToPlace(V.FlashAt)); Flash->SetIntensity(V.Flash); }

	Rain->SetVisibility(V.Rain > .01f && V.Hall < .5f);
	Everywhere(TEXT("Night"), V.Night); Everywhere(TEXT("In"), V.Indoors); Everywhere(TEXT("Wet"), V.Wet); Everywhere(TEXT("Rain"), V.Rain); Everywhere(TEXT("GameTime"), V.Time);
	const FLinearColor Eye(V.Eye[0], V.Eye[2], V.Eye[1], 0.f);                // metres, z up
	for (const TPair<FName, TObjectPtr<UMaterialInstanceDynamic>>& M : Materials) if (M.Value) M.Value->SetVectorParameterValue(TEXT("Eye"), Eye);
}
