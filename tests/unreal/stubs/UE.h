// Just enough shapes of the engine's classes for clang to read our C++ (tests/unreal_cpp.py). Written from memory of the public API, it finds our own slips, not differences to the real engine.
#pragma once
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <functional>
#include <initializer_list>
#include <map>
#include <memory>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>
using int32 = int32_t; using uint32 = uint32_t; using int64 = int64_t; using uint8 = uint8_t; using TCHAR = wchar_t;
#define TEXT(x) L##x
#define UCLASS(...)
#define UPROPERTY(...)
#define GENERATED_BODY() public: static UClass* StaticClass(); using Super = AyuSuper;
#define AYUTTHAYA_API
#define DEFINE_LOG_CATEGORY_STATIC(a, b, c) struct FLog_##a {} a
#define UE_LOG(c, v, f, ...) do { (void)c; (void)std::initializer_list<int>{(static_cast<void>(f), 0)}; Ayu_Log(f, ##__VA_ARGS__); } while (0)
template <class... A> void Ayu_Log(const TCHAR*, A...) {}
#define IMPLEMENT_MODULE(a, b) a Mod_##b;
#define IMPLEMENT_PRIMARY_GAME_MODULE(a, b, c) a Mod_##b
#define PLATFORM_SOCKETSUBSYSTEM 0
#define UE_TWO_PI 6.2831853f
#define MAX_int32 0x7fffffff
struct UClass {};
struct FVTableHelper {};
template <class T> T&& MoveTemp(T& x) { return static_cast<T&&>(x); }
struct FName;
struct FString
{
	FString() {} FString(const TCHAR*) {}
	const TCHAR* operator*() const; FString operator/(const TCHAR*) const; FString operator/(const FString&) const; FString& operator+=(const FString&);
	static FString Printf(const TCHAR*, ...); static FString SanitizeFloat(double);
	bool IsEmpty() const; bool Contains(const TCHAR*) const; bool StartsWith(const TCHAR*) const; bool EndsWith(const TCHAR*) const; int32 Len() const;
	bool Split(const FString&, FString*, FString*) const; FString TrimStartAndEnd() const; FString LeftChop(int32) const; FString Replace(const TCHAR*, const TCHAR*) const; TCHAR operator[](int32) const;
	template <class A> int32 ParseIntoArrayWS(A&) const; template <class A> int32 ParseIntoArrayLines(A&) const;
	bool operator==(const FString&) const; bool operator!=(const FString&) const; bool operator<(const FString&) const;
};
FString operator+(const FString&, const FString&); inline FString operator+(const FString& a, const TCHAR* b) { return a + FString(b); } inline FString operator+(const TCHAR* a, const FString& b) { return FString(a) + b; }
struct FCString { static float Atof(const TCHAR*); };
struct FName { FName() {} FName(const TCHAR*) {} FName(const char*) {} FString ToString() const; bool operator==(const FName&) const; bool operator<(const FName&) const; };
struct FText { static FText FromString(const FString&); };
const char* TCHAR_TO_UTF8(const TCHAR*); const TCHAR* UTF8_TO_TCHAR(const char*);
template <class T, class S = int32> struct TArr
{
	TArr() {} TArr(std::initializer_list<T>) {}
	S Num() const; S Add(const T&); S Add(T&&); T& AddDefaulted_GetRef(); void Append(const T*, S); void Append(std::initializer_list<T>); void Append(const TArr&);
	void Reserve(S); void Reset(); void Empty(); void Init(const T&, S); void SetNumUninitialized(S); void Sort(); T* GetData(); const T* GetData() const; bool IsEmpty() const;
	T& operator[](S); const T& operator[](S) const; bool operator!=(const TArr&) const; T* begin(); T* end(); const T* begin() const; const T* end() const;
};
template <class T> using TArray = TArr<T>; template <class T> using TArray64 = TArr<T, int64>;
template <class K, class V> struct TPair { K Key; V Value; TPair(); TPair(K, V); };
template <class K, class V> struct TMap { TMap() {} TMap(std::initializer_list<TPair<K, V>>) {} V* Find(const K&); const V* Find(const K&) const; V& Add(const K&, const V&); V& Add(const K&); V& FindOrAdd(const K&); V FindRef(const K&) const; int32 Remove(const K&); void Empty(); TPair<K, V>* begin(); TPair<K, V>* end(); const TPair<K, V>* begin() const; const TPair<K, V>* end() const; };
template <class T> struct TSet { TSet() {} TSet(std::initializer_list<T>) {} void Add(const T&); bool Contains(const T&) const; int32 Num() const; };
template <class T> struct TObjectPtr { T* P = nullptr; TObjectPtr() {} TObjectPtr(T* p) : P(p) {} TObjectPtr(decltype(nullptr)) {} operator T*() const { return P; } T* operator->() const { return P; } T* Get() const { return P; } };
template <class T> struct TSharedRef; template <class T> struct TSharedPtr { TSharedPtr() {} template <class U> TSharedPtr(const TSharedPtr<U>&) {} template <class U> TSharedPtr(const TSharedRef<U>&) {} T* operator->() const; bool IsValid() const; void Reset(); TSharedRef<T> ToSharedRef() const; };
template <class T> struct TSharedRef { TSharedRef() {} T* operator->() const; T& operator*() const; };
template <class T> struct TUniquePtr : std::unique_ptr<T> { using std::unique_ptr<T>::unique_ptr; using std::unique_ptr<T>::operator=; bool IsValid() const; void Reset() { this->reset(); } };
template <class T, class... A> TUniquePtr<T> MakeUnique(A&&...);
template <class T> struct TArrayView { TArrayView(T*, int32); }; template <class T> TArrayView<T> MakeArrayView(T*, int32);
struct FMemory { static void* Malloc(size_t); static void Free(void*); static void Memcpy(void*, const void*, size_t); };
struct FMath { template <class T> static T Abs(T); static int32 RoundToInt(double); template <class T> static T Clamp(T, T, T); template <class T> static T Max(T, T); static double Tan(double); static double Atan(double); static float Cos(float); static float Sin(float); static double DegreesToRadians(double); static double RadiansToDegrees(double); };
template <class T> struct TVec { T X, Y, Z; TVec(); TVec(T, T, T); template <class U> explicit TVec(const TVec<U>&); static const TVec ZeroVector, UpVector, ForwardVector, RightVector; TVec operator+(const TVec&) const; TVec operator-(const TVec&) const; TVec operator-() const; TVec operator*(double) const; TVec operator/(double) const; TVec operator^(const TVec&) const; T operator|(const TVec&) const; TVec& operator+=(const TVec&); TVec GetSafeNormal(T = T(1e-8), const TVec& = ZeroVector) const; bool Normalize(); void FindBestAxisVectors(TVec&, TVec&) const; struct FRotator Rotation() const; };
using FVector = TVec<double>; using FVector3f = TVec<float>;
template <class T> struct TVec2 { T X, Y; TVec2(); TVec2(T, T); TVec2 operator-(const TVec2&) const; }; using FVector2D = TVec2<double>; using FVector2f = TVec2<float>;
struct FQuat {}; struct FRotator {}; struct FPlane { FPlane(double, double, double, double); }; struct FMatrix { FMatrix(const FPlane&, const FPlane&, const FPlane&, const FPlane&); FQuat ToQuat() const; }; struct FRotationMatrix { static FMatrix MakeFromXZ(const FVector&, const FVector&); };
struct FTransform { explicit FTransform(const FMatrix&); static const FTransform Identity; };
struct FColor { uint8 R, G, B, A; FColor(uint8, uint8, uint8, uint8 = 255); static const FColor Red, Yellow; }; struct FLinearColor { float R, G, B, A; FLinearColor(); FLinearColor(float, float, float, float = 1.f); FLinearColor(const FColor&); FLinearColor operator*(float) const; };
struct FVector4f { FVector4f(); FVector4f(const FLinearColor&); };
struct FRandomStream { FRandomStream(int32); float FRandRange(float, float); };
enum EObjectFlags { RF_NoFlags = 0, RF_Public = 1, RF_Standalone = 2 }; inline EObjectFlags operator|(EObjectFlags a, EObjectFlags b) { return EObjectFlags(int(a) | int(b)); }
struct UPackage; struct FPropertyChangedEvent {};
struct UObject { UPackage* GetPackage() const; FString GetName() const; virtual void PreEditChange(void*); virtual void PostEditChange(); bool MarkPackageDirty() const; };
struct FSavePackageArgs { EObjectFlags TopLevelFlags; }; struct UPackage : UObject { void FullyLoad(); static bool SavePackage(UPackage*, UObject*, const TCHAR*, const FSavePackageArgs&); };
UPackage* CreatePackage(const TCHAR*); template <class T> T* NewObject(UObject*, FName = FName(), EObjectFlags = RF_NoFlags); template <class T> T* FindObject(UObject*, const TCHAR*); template <class T> T* LoadObject(UObject*, const TCHAR*); template <class T, class F> T* Cast(F*); template <class T, class F> T* CastChecked(F*);
#define GARBAGE_COLLECTION_KEEPFLAGS RF_NoFlags
void CollectGarbage(EObjectFlags); bool IsRunningCommandlet();
template <class T> struct TSubclassOf { TSubclassOf() {} TSubclassOf(UClass*) {} TSubclassOf(decltype(nullptr)) {} };
// files
struct FPaths { static FString ProjectDir(); static FString ProjectContentDir(); static FString ConvertRelativePathToFull(const FString&); static bool FileExists(const FString&); template <class... A> static FString Combine(const A&...); };
enum { FILEREAD_Silent = 2 }; struct FFileHelper { static bool LoadFileToArray(TArray<uint8>&, const TCHAR*, uint32 = 0); static bool LoadFileToString(FString&, const TCHAR*); static bool LoadFileToStringArray(TArray<FString>&, const TCHAR*); static bool SaveStringToFile(const FString&, const TCHAR*); };
struct IFileManager { static IFileManager& Get(); void FindFiles(TArray<FString>&, const TCHAR*, bool, bool); bool FileExists(const TCHAR*); };
struct FPackageName { static FString LongPackageNameToFilename(const FString&, const FString& = FString()); static const FString& GetAssetPackageExtension(); }; struct FMD5 { static FString HashAnsiString(const TCHAR*); }; struct FParse { static bool Param(const TCHAR*, const TCHAR*); };
extern const FName NAME_Gzip, NAME_Stream; struct FCompression { static bool UncompressMemory(FName, void*, int64, const void*, int64); };
struct FScopedSlowTask { FScopedSlowTask(float, const FText&); void MakeDialog(bool); void EnterProgressFrame(float, const FText&); bool ShouldCancel() const; };
// threads, sockets
struct FRunnable { virtual ~FRunnable() {} virtual uint32 Run() = 0; virtual void Stop() {} }; enum EThreadPriority { TPri_AboveNormal }; class FRunnableThread { public: static FRunnableThread* Create(FRunnable*, const TCHAR*, uint32, EThreadPriority); void WaitForCompletion(); }; struct FPlatformProcess { static void Sleep(float); };
struct FInternetAddr { void SetIp(const TCHAR*, bool&); void SetPort(int32); }; class FSocket { public: bool HasPendingConnection(bool&); FSocket* Accept(const FString&); bool SetNonBlocking(bool = true); bool SetNoDelay(bool = true); bool Recv(uint8*, int32, int32&); bool Send(const uint8*, int32, int32&); bool Close(); bool Bind(const FInternetAddr&); bool Listen(int32); };
enum ESocketErrors { SE_EWOULDBLOCK }; struct ISocketSubsystem { static ISocketSubsystem* Get(int); ESocketErrors GetLastErrorCode(); void DestroySocket(FSocket*); FSocket* CreateSocket(const FName&, const FString&, bool); TSharedRef<FInternetAddr> CreateInternetAddr(); };
// world
struct FTickFunction { bool bCanEverTick; int TickGroup; }; enum { TG_PrePhysics }; struct EEndPlayReason { enum Type { Quit }; }; struct EComponentMobility { enum Type { Movable }; }; struct ECollisionEnabled { enum Type { NoCollision }; }; enum class ELightUnits { Candelas };
struct UMaterialInterface : UObject { UMaterialInterface* GetBaseMaterial2(); struct UMaterial* GetBaseMaterial(); }; struct UMaterial;
struct UTexture; class UMaterialInstanceDynamic : public UMaterialInterface { public: static UMaterialInstanceDynamic* Create(UMaterialInterface*, UObject*); void SetTextureParameterValue(FName, UTexture*); void SetScalarParameterValue(FName, float); void SetVectorParameterValue(FName, FLinearColor); };
struct USceneComponent : UObject { void SetupAttachment(USceneComponent*); void SetMobility(EComponentMobility::Type); void SetVisibility(bool, bool = false); void SetWorldLocation(FVector); void SetWorldRotation(FRotator); void SetWorldLocationAndRotation(FVector, FRotator); void SetWorldLocationAndRotation(FVector, const FQuat&); void SetWorldTransform(const FTransform&); void RegisterComponent(); void DestroyComponent(bool = false); };
struct UPrimitiveComponent : USceneComponent { void SetCastShadow(bool); void SetCollisionEnabled(ECollisionEnabled::Type); void SetCanEverAffectNavigation(bool); void SetMaterial(int32, UMaterialInterface*); UMaterialInterface* GetMaterial(int32) const; void SetBoundsScale(float); void SetAffectDistanceFieldLighting(bool); };
struct ULightComponent : USceneComponent { void SetIntensity(float); void SetLightColor(FLinearColor, bool = true); void SetCastShadows(bool); }; class UPointLightComponent : public ULightComponent { public: void SetIntensityUnits(ELightUnits); void SetAttenuationRadius(float); void SetSourceRadius(float); }; class USpotLightComponent : public UPointLightComponent { public: void SetOuterConeAngle(float); void SetInnerConeAngle(float); };
class UDirectionalLightComponent : public ULightComponent { public: uint32 bAtmosphereSunLight : 1, bCastCloudShadows : 1; float LightSourceAngle; void SetAtmosphereSunLight(bool); }; class USkyLightComponent : public USceneComponent { public: bool bRealTimeCapture; void SetIntensity(float); }; class USkyAtmosphereComponent : public USceneComponent {}; class UVolumetricCloudComponent : public USceneComponent {};
class UExponentialHeightFogComponent : public USceneComponent { public: void SetFogDensity(float); void SetFogHeightFalloff(float); void SetFogInscatteringColor(FLinearColor); void SetVolumetricFog(bool); }; class UCameraComponent : public USceneComponent { public: uint32 bConstrainAspectRatio : 1; void SetFieldOfView(float); };
enum EAutoExposureMethod { AEM_Manual }; struct EDynamicGlobalIlluminationMethod { enum Type { Lumen }; }; struct EReflectionMethod { enum Type { Lumen }; };
struct FPostProcessSettings { uint32 bOverride_AutoExposureMethod : 1, bOverride_AutoExposureApplyPhysicalCameraExposure : 1, AutoExposureApplyPhysicalCameraExposure : 1, bOverride_AutoExposureBias : 1, bOverride_DynamicGlobalIlluminationMethod : 1, bOverride_ReflectionMethod : 1, bOverride_LumenSceneDetail : 1, bOverride_LumenFinalGatherQuality : 1, bOverride_bMegaLights : 1, bMegaLights : 1, bOverride_BloomIntensity : 1, bOverride_VignetteIntensity : 1, bOverride_MotionBlurAmount : 1; EAutoExposureMethod AutoExposureMethod; float AutoExposureBias, LumenSceneDetail, LumenFinalGatherQuality, BloomIntensity, VignetteIntensity, MotionBlurAmount; EDynamicGlobalIlluminationMethod::Type DynamicGlobalIlluminationMethod; EReflectionMethod::Type ReflectionMethod; };
class UPostProcessComponent : public USceneComponent { public: uint32 bUnbound : 1; FPostProcessSettings Settings; };
struct FStaticMaterial { FStaticMaterial(UMaterialInterface*, FName, FName); FName MaterialSlotName; };
class UInstancedStaticMeshComponent : public UPrimitiveComponent { public: bool SetStaticMesh(class UStaticMesh*); void SetNumCustomDataFloats(int32); void SetEvaluateWorldPositionOffset(bool); int32 GetInstanceCount() const; void ClearInstances(); void PreAllocateInstancesMemory(int32); TArray<int32> AddInstances(const TArray<FTransform>&, bool, bool = false, bool = true); bool BatchUpdateInstancesTransforms(int32, const TArray<FTransform>&, bool = false, bool = false, bool = false); bool SetCustomDataValue(int32, int32, float, bool = false); void MarkRenderInstancesDirty(); };
struct FProcMeshTangent { FProcMeshTangent(float, float, float); FProcMeshTangent(FVector, bool); }; class UProceduralMeshComponent : public UPrimitiveComponent { public: void CreateMeshSection_LinearColor(int32, const TArray<FVector>&, const TArray<int32>&, const TArray<FVector>&, const TArray<FVector2D>&, const TArray<FVector2D>&, const TArray<FVector2D>&, const TArray<FVector2D>&, const TArray<FLinearColor>&, const TArray<FProcMeshTangent>&, bool, bool = true); void ClearAllMeshSections(); };
enum EViewTarget {}; enum class ESpawnActorCollisionHandlingMethod { AlwaysSpawn }; struct FActorSpawnParameters { ESpawnActorCollisionHandlingMethod SpawnCollisionHandlingOverride; };
class AActor : public UObject { public: using AyuSuper = AActor; AActor() {} AActor(FVTableHelper&) {} virtual ~AActor() {} FTickFunction PrimaryActorTick; USceneComponent* RootComponent; bool SetRootComponent(USceneComponent*); USceneComponent* GetRootComponent() const; virtual void BeginPlay(); virtual void EndPlay(const EEndPlayReason::Type); virtual void Tick(float); struct UWorld* GetWorld() const; template <class T> T* CreateDefaultSubobject(FName); };
class AGameModeBase : public AActor { public: using AyuSuper = AGameModeBase; TSubclassOf<AActor> DefaultPawnClass; virtual void StartPlay(); };
struct FKey { bool operator<(const FKey&) const; }; struct EKeys { static const FKey A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z, One, Two, Three, Four, Five, Six, Seven, Eight, Nine, Zero, SpaceBar, Enter, Tab, Escape, LeftShift, RightShift, LeftControl, LeftAlt, Up, Down, Left, Right, LeftMouseButton, RightMouseButton, MouseScrollUp, MouseScrollDown; };
struct FInputModeDataBase {}; struct SWidget { virtual ~SWidget() {} void SetVisibility(struct EVisibility); }; struct FInputModeGameOnly : FInputModeDataBase {}; struct FInputModeUIOnly : FInputModeDataBase { FInputModeUIOnly& SetWidgetToFocus(TSharedPtr<SWidget>); };
class APlayerController : public AActor { public: void SetViewTarget(AActor*); AActor* GetViewTarget() const; void SetShowMouseCursor(bool); void SetInputMode(const FInputModeDataBase&); void FlushPressedKeys(); void GetInputMouseDelta(double&, double&) const; bool WasInputKeyJustPressed(FKey) const; bool WasInputKeyJustReleased(FKey) const; };
struct UGameViewportClient : UObject { void AddViewportWidgetContent(TSharedRef<SWidget>, int32 = 0); void RemoveViewportWidgetContent(TSharedRef<SWidget>); void GetViewportSize(FVector2D&) const; }; struct UWorld : UObject { UGameViewportClient* GetGameViewport() const; APlayerController* GetFirstPlayerController() const; template <class T> T* SpawnActor(UClass*, const FTransform&, const FActorSpawnParameters&); };
struct EWindowMode { enum Type { Fullscreen, WindowedFullscreen, Windowed }; }; struct UGameUserSettings { void SetFullscreenMode(EWindowMode::Type); EWindowMode::Type GetFullscreenMode() const; void ApplyResolutionSettings(bool); }; struct UEngine { UGameUserSettings* GetGameUserSettings(); void AddOnScreenDebugMessage(int32, float, FColor, const FString&); }; extern UEngine* GEngine;
struct FSlateApplication { static FSlateApplication& Get(); void SetAllUserFocusToGameViewport(); }; struct EVisibility { static const EVisibility Visible, HitTestInvisible; };
template <class W> struct TDecl { typename W::FArguments A; W* operator<<=(const typename W::FArguments&) const; };
template <class W> struct TMade { TSharedRef<W> operator<<=(const typename W::FArguments&) const; }; template <class W> struct TMadeTo { TSharedPtr<W>& P; TSharedRef<W> operator<<=(const typename W::FArguments&) const; };
#define SNew(W) TMade<W>() <<= W::FArguments()
#define SAssignNew(V, W) TMadeTo<W>{V} <<= W::FArguments()
struct SWebBrowser : SWidget { struct FArguments { FArguments& InitialURL(FString); FArguments& ShowControls(bool); FArguments& ShowAddressBar(bool); FArguments& ShowErrorMessage(bool); FArguments& SupportsTransparency(bool); FArguments& BackgroundColor(FColor); FArguments& BrowserFrameRate(int32); }; }; struct SWeakWidget : SWidget { struct FArguments { FArguments& PossiblyNullContent(TSharedPtr<SWidget>); }; };
// textures, meshes
enum { PF_A32B32G32R32F, TF_Nearest, TF_Trilinear, TC_HDR, TC_HDR_F32, TC_BC7, TMGS_FromTextureGroup, TMGS_NoMipmaps, TSF_BGRA8, TSF_RGBA32F }; enum TextureAddress { TA_Wrap, TA_Clamp };
struct FTextureSource { void Init(int32, int32, int32, int32, int, const uint8* = nullptr); }; struct UTexture : UObject { FTextureSource Source; bool SRGB, NeverStream; int Filter, CompressionSettings, MipGenSettings; void UpdateResource(); };
struct FUpdateTextureRegion2D { FUpdateTextureRegion2D(uint32, uint32, int32, int32, uint32, uint32); }; class UTexture2D : public UTexture { public: TextureAddress AddressX, AddressY; static UTexture2D* CreateTransient(int32, int32, int); int32 GetSizeX() const; int32 GetSizeY() const; void UpdateTextureRegions(int32, uint32, const FUpdateTextureRegion2D*, uint32, uint32, uint8*, std::function<void(uint8*, const FUpdateTextureRegion2D*)>); }; struct UTexture2DArray : UTexture { TextureAddress AddressX, AddressY; };
enum class ERGBFormat { BGRA, Gray }; enum class EImageFormat { JPEG }; struct IImageWrapper { bool SetCompressed(const void*, int64); bool GetRaw(ERGBFormat, int32, TArray64<uint8>&); int64 GetWidth() const; int64 GetHeight() const; }; struct IModuleInterface { virtual ~IModuleInterface() {} virtual void StartupModule() {} virtual void ShutdownModule() {} }; struct FDefaultGameModuleImpl : IModuleInterface {}; struct IImageWrapperModule : IModuleInterface { TSharedPtr<IImageWrapper> CreateImageWrapper(EImageFormat); }; struct FModuleManager { template <class T> static T& LoadModuleChecked(FName); };
struct FAssetRegistryModule { static void AssetCreated(UObject*); };
struct FVertexID { int32 V; }; struct FVertexInstanceID { int32 V; }; struct FPolygonGroupID { int32 V; }; struct FTriangleID { int32 V; }; template <class I> struct TElements { int32 Num() const; TArray<I> GetElementIDs() const; };
struct FMeshDescription { FVertexID CreateVertex(); FVertexInstanceID CreateVertexInstance(FVertexID); FPolygonGroupID CreatePolygonGroup(); FTriangleID CreateTriangle(FPolygonGroupID, TArrayView<const FVertexInstanceID>); void ReserveNewVertices(int32); void ReserveNewVertexInstances(int32); void ReserveNewTriangles(int32); const TElements<FTriangleID>& Triangles() const; const TElements<FPolygonGroupID>& PolygonGroups() const; };
template <class T> struct TVertexAttributesRef { T& operator[](FVertexID); }; template <class T> struct TVertexInstanceAttributesRef { T& operator[](FVertexInstanceID); void Set(FVertexInstanceID, int32, const T&); void SetNumChannels(int32); }; template <class T> struct TPolygonGroupAttributesRef { T& operator[](FPolygonGroupID); };
struct FStaticMeshAttributes { FStaticMeshAttributes(FMeshDescription&); void Register(); TVertexAttributesRef<FVector3f> GetVertexPositions(); TVertexInstanceAttributesRef<FVector2f> GetVertexInstanceUVs(); TVertexInstanceAttributesRef<FVector3f> GetVertexInstanceNormals(); TVertexInstanceAttributesRef<FVector4f> GetVertexInstanceColors(); TPolygonGroupAttributesRef<FName> GetPolygonGroupMaterialSlotNames(); };
struct FMeshBuildSettings { uint8 bRecomputeNormals : 1, bRecomputeTangents : 1, bUseMikkTSpace : 1, bRemoveDegenerates : 1, bGenerateLightmapUVs : 1, bUseFullPrecisionUVs : 1, bUseHighPrecisionTangentBasis : 1; }; struct FStaticMeshSourceModel { FMeshBuildSettings BuildSettings; }; struct FMeshNaniteSettings { uint8 bEnabled : 1; }; struct UBodySetup { bool bNeverNeedsCookedCollisionData; };
class UStaticMesh : public UObject { public: bool bGenerateMeshDistanceField; void SetNumSourceModels(int32); FMeshDescription* CreateMeshDescription(int32); void CommitMeshDescription(int32); void SetStaticMaterials(const TArray<FStaticMaterial>&); const TArray<FStaticMaterial>& GetStaticMaterials() const; FStaticMeshSourceModel& GetSourceModel(int32); FMeshNaniteSettings GetNaniteSettings() const; void SetNaniteSettings(const FMeshNaniteSettings&); void SetPositiveBoundsExtension(FVector); void SetNegativeBoundsExtension(FVector); void SetLightingGuid(); void CreateBodySetup(); UBodySetup* GetBodySetup() const; void Build(bool); };
// materials
enum EBlendMode { BLEND_Opaque, BLEND_Masked, BLEND_Translucent, BLEND_Additive }; enum EMaterialShadingModel { MSM_Unlit, MSM_DefaultLit, MSM_TwoSidedFoliage }; enum ETranslucencyLightingMode { TLM_SurfacePerPixelLighting }; enum EMaterialProperty { MP_BaseColor, MP_Metallic, MP_Specular, MP_Roughness, MP_Normal, MP_EmissiveColor, MP_Opacity, MP_OpacityMask, MP_AmbientOcclusion, MP_SubsurfaceColor, MP_WorldPositionOffset }; enum ECustomMaterialOutputType { CMOT_Float1, CMOT_Float2, CMOT_Float3, CMOT_Float4 }; enum { SAMPLERTYPE_Color, SAMPLERTYPE_LinearColor, SSM_Wrap_WorldGroupSettings, TMVM_MipLevel, WPT_CameraRelativeNoOffsets, TRANSFORMSOURCE_Instance, TRANSFORM_World };
struct FExpressionOutput { FExpressionOutput(FName = FName()); }; struct UMaterialExpression : UObject { TArray<FExpressionOutput> Outputs; uint32 bShowOutputNameOnPin : 1; static UClass* StaticClass(); }; struct FExpressionInput { void Connect(int32, UMaterialExpression*); };
struct UMaterialEditorOnlyData { FExpressionInput BaseColor, Metallic, Specular, Roughness, Normal, EmissiveColor, Opacity, OpacityMask, AmbientOcclusion, SubsurfaceColor, WorldPositionOffset; }; struct UMaterial : UMaterialInterface { int BlendMode; uint32 TwoSided : 1, bUsedWithInstancedStaticMeshes : 1, bUsedWithNanite : 1, bTangentSpaceNormal : 1; float OpacityMaskClipValue; int TranslucencyLightingMode; void SetShadingModel(EMaterialShadingModel); UMaterialEditorOnlyData* GetEditorOnlyData(); };
struct UMaterialEditingLibrary { static void DeleteAllMaterialExpressions(UMaterial*); static UMaterialExpression* CreateMaterialExpression(UMaterial*, TSubclassOf<UMaterialExpression>, int32 = 0, int32 = 0); static void RecompileMaterial(UMaterial*); };
#define EX(N, ...) struct UMaterialExpression##N : UMaterialExpression { __VA_ARGS__ }
EX(TextureCoordinate, int32 CoordinateIndex;); EX(ScalarParameter, FName ParameterName; float DefaultValue;); EX(VectorParameter, FName ParameterName; FLinearColor DefaultValue;); EX(VertexColor, ); EX(WorldPosition, int WorldPositionShaderOffset;); EX(VertexNormalWS, ); EX(CameraVectorWS, ); EX(TextureObjectParameter, FName ParameterName; TObjectPtr<UTexture> Texture; int SamplerType;); EX(PerInstanceCustomData3Vector, uint32 DataIndex; FLinearColor ConstDefaultValue;); EX(PerInstanceCustomData, uint32 DataIndex; float ConstDefaultValue;); EX(VertexInterpolator, FExpressionInput Input;); EX(TextureSample, TObjectPtr<UTexture> Texture; int SamplerType, SamplerSource, MipValueMode; int32 ConstMipValue; FExpressionInput Coordinates;); EX(Constant, float R;); EX(Transform, FExpressionInput Input; int TransformSourceType, TransformType;); EX(DDX, FExpressionInput Value;); EX(DDY, FExpressionInput Value;);
struct FCustomInput { FName InputName; FExpressionInput Input; }; struct FCustomOutput { FName OutputName; ECustomMaterialOutputType OutputType; }; EX(Custom, FString Code, Description; ECustomMaterialOutputType OutputType; TArray<FCustomInput> Inputs; TArray<FCustomOutput> AdditionalOutputs;);
// editor
struct UCommandlet : UObject { using AyuSuper = UCommandlet; virtual int32 Main(const FString&); }; enum class EAppMsgType { YesNo }; struct EAppReturnType { enum Type { Yes, No }; }; struct FMessageDialog { static EAppReturnType::Type Open(EAppMsgType, const FText&); };
struct FSimpleDelegate { template <class O, class M> static FSimpleDelegate CreateRaw(O*, M); }; struct FSimpleMulticastDelegate { using FDelegate = FSimpleDelegate; }; struct FExecuteAction { template <class F> static FExecuteAction CreateLambda(F); }; struct FUIAction { FUIAction(FExecuteAction); }; struct FSlateIcon {}; struct FToolMenuSection { FText Label; void AddMenuEntry(FName, FText, FText, FSlateIcon, FUIAction); }; struct UToolMenu { FToolMenuSection& FindOrAddSection(FName); }; struct UToolMenus { static UToolMenus* Get(); static void RegisterStartupCallback(const FSimpleDelegate&); static void UnRegisterStartupCallback(const void*); static void UnregisterOwner(void*); UToolMenu* ExtendMenu(FName); }; struct FToolMenuOwnerScoped { FToolMenuOwnerScoped(void*); ~FToolMenuOwnerScoped() {} }; struct FTickerDelegate { template <class F> static FTickerDelegate CreateLambda(F); }; struct FTSTicker { static FTSTicker& GetCoreTicker(); void AddTicker(const FTickerDelegate&, float); };
