#include "AyuAssets.h"
#include "AyuConvert.h"
#include "AyuPack.h"
#include <algorithm>
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/Texture2DArray.h"
#include "HAL/FileManager.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "Misc/Compression.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Misc/ScopedSlowTask.h"
#include "Misc/SecureHash.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshResources.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"

DEFINE_LOG_CATEGORY_STATIC(LogAyuAssets, Log, All);

namespace AyuAssets
{
/** Goes up when this file makes the same pack into something else. */
static const TCHAR* const Code = TEXT("1");

FString Setup() { return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Setup")); }
static FString Content() { return FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir() / TEXT("Ayutthaya")); }

UPackage* Package(const FString& Folder, const FString& Name)
{
	UPackage* P = CreatePackage(*FString::Printf(TEXT("/Game/Ayutthaya/%s/%s"), *Folder, *Name));
	P->FullyLoad();
	return P;
}

bool Save(UObject* Asset)
{
	UPackage* P = Asset->GetPackage();
	FAssetRegistryModule::AssetCreated(Asset);
	P->MarkPackageDirty();
	FSavePackageArgs Args;
	Args.TopLevelFlags = RF_Public | RF_Standalone;
	const bool bOk = UPackage::SavePackage(P, Asset, *FPackageName::LongPackageNameToFilename(P->GetName(), FPackageName::GetAssetPackageExtension()), Args);
	if (!bOk) UE_LOG(LogAyuAssets, Error, TEXT("Cannot save %s"), *P->GetName());
	return bOk;
}

static TArray<FString> Lines(const FString& Name)
{
	TArray<FString> L;
	FFileHelper::LoadFileToStringArray(L, *(Setup() / Name));
	return L;
}

/** What an asset was made from, asset by asset, so that a second run only makes what changed. */
struct FStamps
{
	TMap<FString, FString> Was, Source;
	FString File;

	FStamps() : File(Content() / TEXT("built.txt"))
	{
		Read(File, Was);
		Read(Setup() / TEXT("version.txt"), Source);
		TArray<FString> Found;
		IFileManager::Get().FindFiles(Found, *(Setup() / TEXT("Materials/*.hlsl")), true, false);
		Found.Sort();
		FString All;
		for (const FString& F : Found) { FString T; FFileHelper::LoadFileToString(T, *(Setup() / TEXT("Materials") / F)); All += F + T; }
		Source.Add(TEXT("materials"), FMD5::HashAnsiString(*All));
	}
	static void Read(const FString& Path, TMap<FString, FString>& To)
	{
		TArray<FString> L;
		FFileHelper::LoadFileToStringArray(L, *Path);
		for (const FString& S : L) { FString A, B; if (S.Split(TEXT(" "), &A, &B)) To.Add(A, B); }
	}
	FString Now(const FString& From) const { const FString* S = Source.Find(From); return S ? *S + TEXT("-") + Code : FString(); }
	bool Fresh(const FString& Asset, const FString& From) const { const FString* S = Was.Find(Asset); return S && *S == Now(From) && IFileManager::Get().FileExists(*(Content() / Asset + TEXT(".uasset"))); }
	void Done(const FString& Asset, const FString& From)
	{
		Was.Add(Asset, Now(From));
		FString All;
		for (const TPair<FString, FString>& P : Was) All += P.Key + TEXT(" ") + P.Value + TEXT("\n");
		FFileHelper::SaveStringToFile(All, *File);
	}
};

static std::vector<Ayu::FModel> Models()
{
	FString T;
	FFileHelper::LoadFileToString(T, *(Setup() / TEXT("models.txt")));
	return Ayu::ReadModels(TCHAR_TO_UTF8(*T));
}

/** farmer~1 and farmer~2 are two levels of one person: the game chooses them itself, so they stay two meshes. */
static FString MeshName(const Ayu::FModel& M) { return FString(TEXT("SM_")) + UTF8_TO_TCHAR(M.Name.c_str()); }

int32 Stale()
{
	FStamps S;
	int32 N = 0;
	for (const TCHAR* T : {TEXT("T_Colour"), TEXT("T_Slope"), TEXT("T_People"), TEXT("T_Bones")}) N += !S.Fresh(FString(TEXT("Textures/")) + T, TEXT("textures"));
	N += !S.Fresh(TEXT("Materials/M_City"), TEXT("materials"));
	for (const Ayu::FModel& M : Models()) N += !S.Fresh(TEXT("Meshes/") + MeshName(M), UTF8_TO_TCHAR(M.Pack.c_str()));
	return N;
}

// ---- pictures ----

static bool Picture(const FString& Name, ERGBFormat Format, int32& W, int32& H, TArray64<uint8>& Out)
{
	TArray<uint8> File;
	if (!FFileHelper::LoadFileToArray(File, *(Setup() / TEXT("Textures") / Name), FILEREAD_Silent)) return false;
	TSharedPtr<IImageWrapper> J = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper")).CreateImageWrapper(EImageFormat::JPEG);
	if (!J.IsValid() || !J->SetCompressed(File.GetData(), File.Num()) || !J->GetRaw(Format, 8, Out)) { UE_LOG(LogAyuAssets, Error, TEXT("Cannot read the picture %s"), *Name); return false; }
	W = J->GetWidth(); H = J->GetHeight();
	return true;
}

/** One stack of pictures. Alpha comes from a grey picture of its own (holes of leaves, relief of clothes), white when there is none. */
static bool Stack(const FString& Name, const TArray<FString>& Colour, const TArray<FString>& Alpha, bool bColour)
{
	TArray64<uint8> All;
	int32 W = 0, H = 0;
	for (int32 i = 0; i < Colour.Num(); i++)
	{
		int32 w = 0, h = 0, aw = 0, ah = 0;
		TArray64<uint8> C, A;
		if (!Picture(Colour[i], ERGBFormat::BGRA, w, h, C)) { UE_LOG(LogAyuAssets, Error, TEXT("%s is missing, run npm run unreal"), *Colour[i]); return false; }
		if (!i) { W = w; H = h; }
		if (w != W || h != H) { UE_LOG(LogAyuAssets, Error, TEXT("%s has another size than the rest"), *Colour[i]); return false; }
		if (!Alpha[i].IsEmpty() && Picture(Alpha[i], ERGBFormat::Gray, aw, ah, A) && aw == W && ah == H) for (int64 k = 0; k < int64(W) * H; k++) C[k * 4 + 3] = A[k];
		All.Append(C);
	}
	UPackage* P = Package(TEXT("Textures"), Name);
	UTexture2DArray* T = FindObject<UTexture2DArray>(P, *Name);
	if (!T) T = NewObject<UTexture2DArray>(P, *Name, RF_Public | RF_Standalone);
	T->PreEditChange(nullptr);
	T->Source.Init(W, H, Colour.Num(), 1, TSF_BGRA8, All.GetData());
	T->SRGB = bColour;
	T->CompressionSettings = TC_BC7;
	T->MipGenSettings = TMGS_FromTextureGroup;
	T->Filter = TF_Trilinear;
	T->AddressX = T->AddressY = TA_Wrap;
	T->PostEditChange();
	return Save(T);
}

static bool Textures()
{
	TArray<FString> C, A, N, P, H, None;
	for (const FString& L : Lines(TEXT("layers.txt")))
	{
		FString Name, Rest;
		if (!L.Split(TEXT(" "), &Name, &Rest)) continue;
		C.Add(Name + TEXT("_c.jpg")); N.Add(Name + TEXT("_n.jpg")); None.Add(FString());
		const FString Holes = Name + TEXT("_a.jpg");
		A.Add(FPaths::FileExists(Setup() / TEXT("Textures") / Holes) ? Holes : FString());
	}
	for (const FString& L : Lines(TEXT("people.txt"))) if (!L.TrimStartAndEnd().IsEmpty()) { P.Add(TEXT("p_") + L.TrimStartAndEnd() + TEXT("_c.jpg")); H.Add(TEXT("p_") + L.TrimStartAndEnd() + TEXT("_h.jpg")); }
	if (!Stack(TEXT("T_Colour"), C, A, true) || !Stack(TEXT("T_Slope"), N, None, false) || !Stack(TEXT("T_People"), P, H, true)) return false;

	// stands in for the bones until the game sends them
	UPackage* Pk = Package(TEXT("Textures"), TEXT("T_Bones"));
	UTexture2D* T = FindObject<UTexture2D>(Pk, TEXT("T_Bones"));
	if (!T) T = NewObject<UTexture2D>(Pk, TEXT("T_Bones"), RF_Public | RF_Standalone);
	TArray<float> Zero;
	Zero.Init(0.f, 4 * 4 * 4);
	T->PreEditChange(nullptr);
	T->Source.Init(4, 4, 1, 1, TSF_RGBA32F, reinterpret_cast<const uint8*>(Zero.GetData()));
	T->SRGB = false; T->CompressionSettings = TC_HDR_F32; T->MipGenSettings = TMGS_NoMipmaps; T->Filter = TF_Nearest; T->NeverStream = true;
	T->PostEditChange();
	return Save(T);
}

// ---- meshes ----

struct FPackFile { FString Name; TArray<uint8> Bytes; };

static bool Load(FPackFile& F, const Ayu::FModel& M, Ayu::FPack& Out)
{
	const FString Name = UTF8_TO_TCHAR(M.Pack.c_str());
	if (F.Name != Name)
	{
		F.Name = FString(); F.Bytes.Empty();
		TArray<uint8> Z;
		if (!FFileHelper::LoadFileToArray(Z, *(FPaths::ProjectDir() / TEXT("Web/assets") / Name + TEXT(".pack"))) || Z.Num() < 18) return false;
		if (Z[0] == 0x1f && Z[1] == 0x8b)
		{
			const uint8* E = Z.GetData() + Z.Num() - 4;                       // gzip ends with the size of what is in it
			const uint32 N = E[0] | E[1] << 8 | E[2] << 16 | uint32(E[3]) << 24;
			if (N > uint32(MAX_int32)) return false;
			F.Bytes.SetNumUninitialized(N);
			if (!FCompression::UncompressMemory(NAME_Gzip, F.Bytes.GetData(), N, Z.GetData(), Z.Num())) return false;
		}
		else F.Bytes = MoveTemp(Z);
		F.Name = Name;
	}
	Out.D = F.Bytes.GetData(); Out.Size = F.Bytes.Num(); Out.Vertices = M.PackVertices; Out.Indices = M.PackIndices; Out.Skinned = M.Kind == "person";
	return Out.Valid();
}

/** A direction in one number that a float holds exactly: two times 11 bits. */
static float PackDirection(const FVector3f& N)
{
	const float S = FMath::Abs(N.X) + FMath::Abs(N.Y) + FMath::Abs(N.Z);
	FVector2f E(N.X / S, N.Y / S);
	if (N.Z < 0.f) E = FVector2f((1.f - FMath::Abs(N.Y / S)) * (N.X >= 0.f ? 1.f : -1.f), (1.f - FMath::Abs(N.X / S)) * (N.Y >= 0.f ? 1.f : -1.f));
	const int32 A = FMath::Clamp(FMath::RoundToInt((E.X + 1.f) * 1023.5f), 0, 2047), B = FMath::Clamp(FMath::RoundToInt((E.Y + 1.f) * 1023.5f), 0, 2047);
	return static_cast<float>(A + B * 2048);
}

static bool IsLeaf(int32 Layer) { return Layer == 18 || Layer == 19 || Layer == 20 || Layer == 29 || Layer == 33; }

static void Describe(FMeshDescription& Mesh, const Ayu::FPack& Pack, const Ayu::FModel& Model)
{
	FStaticMeshAttributes At(Mesh);
	At.Register();
	const bool bPerson = Model.Kind == "person", bGlass = Model.Kind == "glass";
	TVertexInstanceAttributesRef<FVector2f> Uv = At.GetVertexInstanceUVs();
	Uv.SetNumChannels(bPerson ? 8 : 2);
	TVertexAttributesRef<FVector3f> Place = At.GetVertexPositions();
	TVertexInstanceAttributesRef<FVector3f> Normal = At.GetVertexInstanceNormals();
	TVertexInstanceAttributesRef<FVector4f> Colour = At.GetVertexInstanceColors();

	TMap<FName, FPolygonGroupID> Groups;
	const auto Group = [&](FName Name) { if (const FPolygonGroupID* G = Groups.Find(Name)) return *G; const FPolygonGroupID G = Mesh.CreatePolygonGroup(); At.GetPolygonGroupMaterialSlotNames()[G] = Name; Groups.Add(Name, G); return G; };

	for (const Ayu::FRange& R : Model.Levels)
	{
		if (!Pack.Holds(R)) continue;
		TArray<FVertexInstanceID> Id;
		TArray<uint8> Layer;
		Id.Reserve(R.Vertices); Layer.Reserve(R.Vertices);
		Mesh.ReserveNewVertices(R.Vertices); Mesh.ReserveNewVertexInstances(R.Vertices); Mesh.ReserveNewTriangles(R.Indices / 3);
		for (uint32 i = 0; i < R.Vertices; i++)
		{
			const Ayu::FVertex V = Pack.Vertex(R.Vertex + i);
			double P[3], N[3];
			Ayu::Place(V.P, P); Ayu::Direction(V.N, N);
			const FVertexID Point = Mesh.CreateVertex();
			Place[Point] = FVector3f(P[0], P[1], P[2]);
			const FVertexInstanceID I = Mesh.CreateVertexInstance(Point);
			const FVector3f Dir = FVector3f(N[0], N[1], N[2]).GetSafeNormal(1e-8f, FVector3f::UpVector);
			Normal[I] = Dir;
			Colour[I] = FVector4f(FLinearColor(FColor(V.Color[0], V.Color[1], V.Color[2], static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(V.Ao * 255.f), 0, 255)))));      // the engine turns it back into the same bytes
			const float K = bPerson ? 1.f : Ayu::UvScale(V.Layer);
			Uv.Set(I, 0, FVector2f(V.UV[0] * K, V.UV[1] * K));
			Uv.Set(I, 1, FVector2f(V.Layer, V.Flag));
			if (bPerson)
			{
				// what UV 2..7 hold: see pose.hlsl and body.hlsl
				Uv.Set(I, 2, FVector2f(V.Slot, V.Slot == 1 || V.Slot == 2 ? FMath::Max(V.Color[2] / 255.f, .01f) : 1.f));
				Uv.Set(I, 3, FVector2f(V.Bone[0] + V.Bone[1] * 256.f, V.Bone[2] + V.Bone[3] * 256.f));
				Uv.Set(I, 4, FVector2f(V.Weight[0], V.Weight[1]));
				Uv.Set(I, 5, FVector2f(V.Weight[2], V.Weight[3]));
				Uv.Set(I, 6, FVector2f(P[0], P[1]));
				Uv.Set(I, 7, FVector2f(P[2], PackDirection(Dir)));
			}
			Id.Add(I); Layer.Add(V.Layer);
		}
		for (uint32 i = 0; i + 2 < R.Indices; i += 3)
		{
			const uint32 a = Pack.Corner(R, i), b = Pack.Corner(R, i + 1), c = Pack.Corner(R, i + 2);
			if (a >= R.Vertices || b >= R.Vertices || c >= R.Vertices || a == b || b == c || a == c) continue;
			const FVertexInstanceID T[3] = {Id[a], Id[b], Id[c]};
			Mesh.CreateTriangle(Group(bPerson ? TEXT("M_Person") : bGlass ? TEXT("M_Glass") : IsLeaf(Layer[a]) ? TEXT("M_Leaf") : TEXT("M_City")), MakeArrayView(T, 3));
		}
	}
}

static bool Mesh(const Ayu::FModel& Model, const Ayu::FPack& Pack)
{
	const FString Name = MeshName(Model);
	const bool bPerson = Model.Kind == "person", bSolid = Model.Kind == "solid";
	UPackage* P = Package(TEXT("Meshes"), Name);
	UStaticMesh* M = FindObject<UStaticMesh>(P, *Name);
	if (!M) M = NewObject<UStaticMesh>(P, *Name, RF_Public | RF_Standalone);
	M->SetNumSourceModels(1);
	FMeshDescription* D = M->CreateMeshDescription(0);
	if (!D) return false;
	Describe(*D, Pack, Model);
	if (!D->Triangles().Num()) { UE_LOG(LogAyuAssets, Error, TEXT("%s has no triangles"), *Name); return false; }

	TArray<FStaticMaterial> Slots;
	FStaticMeshAttributes At(*D);
	for (const FPolygonGroupID G : D->PolygonGroups().GetElementIDs())
	{
		const FName Slot = At.GetPolygonGroupMaterialSlotNames()[G];
		Slots.Add(FStaticMaterial(LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Ayutthaya/Materials/%s.%s"), *Slot.ToString(), *Slot.ToString())), Slot, Slot));
	}
	M->SetStaticMaterials(Slots);
	M->CommitMeshDescription(0);

	FMeshBuildSettings& B = M->GetSourceModel(0).BuildSettings;
	B.bRecomputeNormals = false;
	B.bRecomputeTangents = true;
	B.bUseMikkTSpace = true;
	B.bRemoveDegenerates = true;
	B.bGenerateLightmapUVs = false;
	B.bUseFullPrecisionUVs = true;
	B.bUseHighPrecisionTangentBasis = false;

	FMeshNaniteSettings N = M->GetNaniteSettings();
	N.bEnabled = bSolid;                        // glass is see-through and people are bent by their material
	M->SetNaniteSettings(N);
	M->bGenerateMeshDistanceField = bSolid;
	if (bPerson) { M->SetPositiveBoundsExtension(FVector(90., 90., 60.)); M->SetNegativeBoundsExtension(FVector(90., 90., 60.)); }      // arms and steps reach further than the standing person
	M->SetLightingGuid();
	M->CreateBodySetup();
	if (UBodySetup* Body = M->GetBodySetup()) Body->bNeverNeedsCookedCollisionData = true;      // rapier in the page does the collisions
	M->Build(true);
	return Save(M);
}

bool Build(bool bAll)
{
	FStamps S;
	const std::vector<Ayu::FModel> List = Models();
	if (List.empty()) { UE_LOG(LogAyuAssets, Error, TEXT("Setup/models.txt is missing: npm run unreal in the folder of the web game")); return false; }
	FScopedSlowTask Work(static_cast<float>(List.size()) + 40.f, FText::FromString(TEXT("Ayutthaya: building the assets")));
	Work.MakeDialog(true);

	Work.EnterProgressFrame(25.f, FText::FromString(TEXT("Pictures")));
	bool bPictures = true;
	for (const TCHAR* T : {TEXT("Textures/T_Colour"), TEXT("Textures/T_Slope"), TEXT("Textures/T_People"), TEXT("Textures/T_Bones")}) bPictures &= S.Fresh(T, TEXT("textures"));
	if (bAll || !bPictures)
	{
		if (!Textures()) return false;
		for (const TCHAR* T : {TEXT("Textures/T_Colour"), TEXT("Textures/T_Slope"), TEXT("Textures/T_People"), TEXT("Textures/T_Bones")}) S.Done(T, TEXT("textures"));
	}
	Work.EnterProgressFrame(15.f, FText::FromString(TEXT("Materials")));
	if (bAll || !S.Fresh(TEXT("Materials/M_City"), TEXT("materials")))
	{
		if (!BuildMaterials()) return false;
		S.Done(TEXT("Materials/M_City"), TEXT("materials"));
	}

	FPackFile File;
	int32 Made = 0, Bad = 0;
	// pack by pack, so that each is unpacked once
	std::vector<const Ayu::FModel*> Order;
	for (const Ayu::FModel& M : List) Order.push_back(&M);
	std::stable_sort(Order.begin(), Order.end(), [](const Ayu::FModel* A, const Ayu::FModel* B) { return A->Pack < B->Pack; });
	for (const Ayu::FModel* M : Order)
	{
		const FString Asset = TEXT("Meshes/") + MeshName(*M), From = UTF8_TO_TCHAR(M->Pack.c_str());
		Work.EnterProgressFrame(1.f, FText::FromString(Asset));
		if (Work.ShouldCancel()) { UE_LOG(LogAyuAssets, Warning, TEXT("Stopped after %d meshes; the next time goes on from here"), Made); return false; }
		if (!bAll && S.Fresh(Asset, From)) continue;
		Ayu::FPack Pack;
		if (!Load(File, *M, Pack) || !Mesh(*M, Pack)) { Bad++; UE_LOG(LogAyuAssets, Error, TEXT("Cannot make %s from %s"), *Asset, *From); continue; }
		S.Done(Asset, From);
		if (++Made % 40 == 0) CollectGarbage(GARBAGE_COLLECTION_KEEPFLAGS);
	}
	UE_LOG(LogAyuAssets, Display, TEXT("Ayutthaya: %d meshes made, %d failed, %d in all"), Made, Bad, static_cast<int32>(List.size()));
	return !Bad;
}
}
