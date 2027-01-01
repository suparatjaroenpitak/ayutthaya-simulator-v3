// The materials. What they do is written in Setup/Materials/*.hlsl; this file only joins the pieces: every .hlsl says in its first lines what goes in and what comes out.
#include "AyuAssets.h"
#include "Engine/Texture2D.h"
#include "Engine/Texture2DArray.h"
#include "MaterialEditingLibrary.h"
#include "Materials/Material.h"
#include "Materials/MaterialExpressionCameraVectorWS.h"
#include "Materials/MaterialExpressionConstant.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionDDX.h"
#include "Materials/MaterialExpressionDDY.h"
#include "Materials/MaterialExpressionPerInstanceCustomData.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionTextureObjectParameter.h"
#include "Materials/MaterialExpressionTextureSample.h"
#include "Materials/MaterialExpressionTransform.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "Materials/MaterialExpressionVertexInterpolator.h"
#include "Materials/MaterialExpressionVertexNormalWS.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Misc/FileHelper.h"

DEFINE_LOG_CATEGORY_STATIC(LogAyuMaterials, Log, All);

namespace AyuAssets
{
struct FGraph
{
	struct FWire { UMaterialExpression* From = nullptr; int32 Output = 0; };

	UMaterial* M = nullptr;
	TMap<FString, FWire> Wires;
	FString Metal, Tile;
	int32 Made = 0;
	bool bOk = true;

	FGraph(const FString& Name, EBlendMode Blend, EMaterialShadingModel Model, bool bTwoSided)
	{
		UPackage* P = Package(TEXT("Materials"), Name);
		M = FindObject<UMaterial>(P, *Name);
		if (M) UMaterialEditingLibrary::DeleteAllMaterialExpressions(M);
		else M = NewObject<UMaterial>(P, *Name, RF_Public | RF_Standalone);
		M->BlendMode = Blend;
		M->SetShadingModel(Model);
		M->TwoSided = bTwoSided;
		M->OpacityMaskClipValue = .4f;
		M->bUsedWithInstancedStaticMeshes = true;
		M->bUsedWithNanite = Blend == BLEND_Opaque || Blend == BLEND_Masked;

		TArray<FString> L;
		FFileHelper::LoadFileToStringArray(L, *(Setup() / TEXT("layers.txt")));
		for (const FString& S : L)
		{
			TArray<FString> W;
			if (S.ParseIntoArrayWS(W) < 3) continue;
			Tile += (Tile.IsEmpty() ? TEXT("") : TEXT(", ")) + FString::SanitizeFloat(FCString::Atof(*W[1]));
			Metal += (Metal.IsEmpty() ? TEXT("") : TEXT(", ")) + FString::SanitizeFloat(FCString::Atof(*W[2]));
		}
	}

	template <class T> T* Add() { Made++; return CastChecked<T>(UMaterialEditingLibrary::CreateMaterialExpression(M, T::StaticClass(), -300 * (Made % 8 + 1), 220 * (Made / 8))); }
	void Set(const FString& Name, UMaterialExpression* E, int32 Output = 0) { Wires.Add(Name, {E, Output}); }

	/** The things that come from the mesh and from the game, made when first asked for. */
	FWire Get(const FString& Name)
	{
		if (const FWire* W = Wires.Find(Name)) return *W;
		static const TMap<FString, int32> Coordinates = {{TEXT("Uv"), 0}, {TEXT("Lay"), 1}, {TEXT("Slt"), 2}, {TEXT("Bi"), 3}, {TEXT("Wa"), 4}, {TEXT("Wb"), 5}, {TEXT("Pa"), 6}, {TEXT("Pb"), 7}};
		static const TSet<FString> Numbers = {TEXT("Night"), TEXT("In"), TEXT("Wet"), TEXT("Rain"), TEXT("GameTime")};
		if (const int32* I = Coordinates.Find(Name)) { auto* E = Add<UMaterialExpressionTextureCoordinate>(); E->CoordinateIndex = *I; Set(Name, E); }
		else if (Numbers.Contains(Name)) { auto* E = Add<UMaterialExpressionScalarParameter>(); E->ParameterName = *Name; E->DefaultValue = 0.f; Set(Name, E); }
		else if (Name == TEXT("Eye")) { auto* E = Add<UMaterialExpressionVectorParameter>(); E->ParameterName = TEXT("Eye"); E->DefaultValue = FLinearColor(0.f, 0.f, 0.f, 0.f); Set(Name, E); }
		else if (Name == TEXT("Glow") || Name == TEXT("GlowA")) { auto* E = Add<UMaterialExpressionVectorParameter>(); E->ParameterName = TEXT("Glow"); E->DefaultValue = FLinearColor(1.f, .8f, .2f, 1.f); Set(TEXT("Glow"), E); Set(TEXT("GlowA"), E, 4); }
		else if (Name == TEXT("Col") || Name == TEXT("Ao") || Name == TEXT("ColA")) { auto* E = Add<UMaterialExpressionVertexColor>(); Set(TEXT("Col"), E); Set(TEXT("Ao"), E, 4); Set(TEXT("ColA"), E, 4); }
		else if (Name == TEXT("Rel")) { auto* E = Add<UMaterialExpressionWorldPosition>(); E->WorldPositionShaderOffset = WPT_CameraRelativeNoOffsets; Set(Name, E); }
		else if (Name == TEXT("Nw")) Set(Name, Add<UMaterialExpressionVertexNormalWS>());
		else if (Name == TEXT("See")) Set(Name, Add<UMaterialExpressionCameraVectorWS>());
		else if (Name == TEXT("Bones")) { auto* E = Add<UMaterialExpressionTextureObjectParameter>(); E->ParameterName = TEXT("Bones"); E->Texture = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Ayutthaya/Textures/T_Bones.T_Bones")); E->SamplerType = SAMPLERTYPE_LinearColor; Set(Name, E); }
		else if (Name == TEXT("Inst")) { Set(TEXT("InstV"), Data3(0, 1.f)); Flat(TEXT("InstV"), TEXT("Inst")); }
		else { UE_LOG(LogAyuMaterials, Error, TEXT("%s: nothing is called %s"), *M->GetName(), *Name); bOk = false; }
		return Wires.FindRef(Name);
	}

	/** Three, or one, of the numbers that come with each copy. */
	UMaterialExpression* Data3(int32 First, float Default) { auto* E = Add<UMaterialExpressionPerInstanceCustomData3Vector>(); E->DataIndex = First; E->ConstDefaultValue = FLinearColor(Default, Default, Default); return E; }
	UMaterialExpression* Data1(int32 First) { auto* E = Add<UMaterialExpressionPerInstanceCustomData>(); E->DataIndex = First; E->ConstDefaultValue = 0.f; return E; }

	/** Worked out at the corners, handed to the pixels. */
	void Flat(const FString& From, const FString& To) { const FWire W = Get(From); auto* E = Add<UMaterialExpressionVertexInterpolator>(); E->Input.Connect(W.Output, W.From); Set(To, E); }

	/** Setup/Materials/<File>.hlsl as a node; what it returns is called As, the rest by the names in the file. */
	void Code(const TCHAR* File, const FString& As)
	{
		FString Text, Noise;
		if (!FFileHelper::LoadFileToString(Text, *(Setup() / TEXT("Materials") / File + TEXT(".hlsl")))) { UE_LOG(LogAyuMaterials, Error, TEXT("%s.hlsl is missing"), File); bOk = false; return; }
		FFileHelper::LoadFileToString(Noise, *(Setup() / TEXT("Materials/noise.hlsl")));
		auto* E = Add<UMaterialExpressionCustom>();
		E->Description = File;
		E->Inputs.Reset(); E->AdditionalOutputs.Reset(); E->Outputs.Reset();
		const auto Type = [](TCHAR C) { return C == '1' ? CMOT_Float1 : C == '2' ? CMOT_Float2 : C == '4' ? CMOT_Float4 : CMOT_Float3; };
		TArray<FString> L;
		Text.ParseIntoArrayLines(L);
		TArray<FString> W;
		L[0].ParseIntoArrayWS(W);                                                 // "// in Uv2 Lay2"
		for (int32 i = 2; i < W.Num(); i++)
		{
			const FString Name = W[i].LeftChop(1);
			const FWire From = Get(Name);
			FCustomInput& In = E->Inputs.AddDefaulted_GetRef();
			In.InputName = *Name;
			if (From.From) In.Input.Connect(From.Output, From.From);
		}
		L[1].ParseIntoArrayWS(W);                                                 // "// out 3 Rough1"
		E->OutputType = Type(W[2][0]);
		E->Outputs.Add(FExpressionOutput(W.Num() > 3 ? FName(TEXT("return")) : FName()));
		E->bShowOutputNameOnPin = W.Num() > 3;
		Set(As, E, 0);
		for (int32 i = 3; i < W.Num(); i++)
		{
			const FString Name = W[i].LeftChop(1);
			FCustomOutput& Out = E->AdditionalOutputs.AddDefaulted_GetRef();
			Out.OutputName = *Name; Out.OutputType = Type(W[i][W[i].Len() - 1]);
			E->Outputs.Add(FExpressionOutput(*Name));
			Set(Name, E, i - 2);
		}
		E->Code = Text.Replace(TEXT("#noise"), *Noise).Replace(TEXT("{METAL}"), *(TEXT("{") + Metal + TEXT("}"))).Replace(TEXT("{TILE}"), *(TEXT("{") + Tile + TEXT("}")));
	}

	/** A look into one of the stacks; gives As and, with A behind the name, its alpha. */
	void Look(const TCHAR* Stack, const FString& At, const FString& As, bool bColour)
	{
		auto* E = Add<UMaterialExpressionTextureSample>();
		E->Texture = LoadObject<UTexture2DArray>(nullptr, *FString::Printf(TEXT("/Game/Ayutthaya/Textures/%s.%s"), Stack, Stack));
		if (!E->Texture) { UE_LOG(LogAyuMaterials, Error, TEXT("%s is missing"), Stack); bOk = false; }
		E->SamplerType = bColour ? SAMPLERTYPE_Color : SAMPLERTYPE_LinearColor;
		E->SamplerSource = SSM_Wrap_WorldGroupSettings;
		const FWire W = Get(At);
		E->Coordinates.Connect(W.Output, W.From);
		Set(As, E, 0); Set(As + TEXT("A"), E, 4);
	}

	/** How much something changes from one pixel to the next. Nodes, because rays have no neighbours and the engine knows what to do then. */
	void Change(const FString& Of, const FString& X, const FString& Y)
	{
		const FWire W = Get(Of);
		auto* A = Add<UMaterialExpressionDDX>(); A->Value.Connect(W.Output, W.From); Set(X, A);
		auto* B = Add<UMaterialExpressionDDY>(); B->Value.Connect(W.Output, W.From); Set(Y, B);
	}

	void Value(const FString& Name, float V) { auto* E = Add<UMaterialExpressionConstant>(); E->R = V; Set(Name, E); }

	bool Finish(std::initializer_list<TPair<EMaterialProperty, const TCHAR*>> Ends)
	{
		UMaterialEditorOnlyData* D = M->GetEditorOnlyData();
		for (const TPair<EMaterialProperty, const TCHAR*>& E : Ends)
		{
			const FWire W = Get(E.Value);
			FExpressionInput* To = nullptr;
			switch (E.Key)
			{
			case MP_BaseColor: To = &D->BaseColor; break;
			case MP_Metallic: To = &D->Metallic; break;
			case MP_Specular: To = &D->Specular; break;
			case MP_Roughness: To = &D->Roughness; break;
			case MP_Normal: To = &D->Normal; break;
			case MP_EmissiveColor: To = &D->EmissiveColor; break;
			case MP_Opacity: To = &D->Opacity; break;
			case MP_OpacityMask: To = &D->OpacityMask; break;
			case MP_AmbientOcclusion: To = &D->AmbientOcclusion; break;
			case MP_SubsurfaceColor: To = &D->SubsurfaceColor; break;
			case MP_WorldPositionOffset: To = &D->WorldPositionOffset; break;
			default: break;
			}
			if (To && W.From) To->Connect(W.Output, W.From); else bOk = false;
		}
		UMaterialEditingLibrary::RecompileMaterial(M);
		UE_LOG(LogAyuMaterials, Display, TEXT("%s %s"), *M->GetName(), bOk ? TEXT("made") : TEXT("has faults"));
		return Save(M) && bOk;
	}
};

bool BuildMaterials()
{
	bool bOk = true;
	{
		FGraph G(TEXT("M_City"), BLEND_Opaque, MSM_DefaultLit, true);
		G.Code(TEXT("at"), TEXT("At"));
		G.Look(TEXT("T_Colour"), TEXT("At"), TEXT("Tex"), true);
		G.Look(TEXT("T_Slope"), TEXT("At"), TEXT("Nrm"), false);
		G.Code(TEXT("city"), TEXT("Base"));
		bOk &= G.Finish({{MP_BaseColor, TEXT("Base")}, {MP_Roughness, TEXT("Rough")}, {MP_Metallic, TEXT("Metal")}, {MP_AmbientOcclusion, TEXT("Dirt")}, {MP_Normal, TEXT("Nor")}, {MP_EmissiveColor, TEXT("Glow")}});
	}
	{
		FGraph G(TEXT("M_Leaf"), BLEND_Masked, MSM_TwoSidedFoliage, true);
		G.Code(TEXT("at"), TEXT("At"));
		G.Look(TEXT("T_Colour"), TEXT("At"), TEXT("Tex"), true);
		G.Look(TEXT("T_Slope"), TEXT("At"), TEXT("Nrm"), false);
		G.Code(TEXT("leaf"), TEXT("Base"));
		G.Code(TEXT("wind"), TEXT("Move"));
		bOk &= G.Finish({{MP_BaseColor, TEXT("Base")}, {MP_Roughness, TEXT("Rough")}, {MP_AmbientOcclusion, TEXT("Dirt")}, {MP_OpacityMask, TEXT("Hole")}, {MP_SubsurfaceColor, TEXT("Through")}, {MP_WorldPositionOffset, TEXT("Move")}});
	}
	{
		// numbers of a person: 0-2 colour of the shirt, 3-6 pose (line, next line, how far, wounds), 7-9 colours of trousers, skin, hair
		FGraph G(TEXT("M_Person"), BLEND_Masked, MSM_DefaultLit, true);
		G.M->bTangentSpaceNormal = false;
		G.Set(TEXT("Shirt"), G.Data3(0, 1.f)); G.Set(TEXT("Pose"), G.Data3(3, 0.f)); G.Set(TEXT("WoundV"), G.Data1(6)); G.Set(TEXT("Packed"), G.Data3(7, 16777215.f));
		G.Code(TEXT("body"), TEXT("Pos"));
		G.Code(TEXT("pose"), TEXT("Shift"));
		G.Code(TEXT("clothes"), TEXT("TintV"));
		const auto ToWorld = [&G](const TCHAR* From, const TCHAR* To)
		{
			const FGraph::FWire W = G.Get(From);
			auto* E = G.Add<UMaterialExpressionTransform>();
			E->TransformSourceType = TRANSFORMSOURCE_Instance; E->TransformType = TRANSFORM_World;
			E->Input.Connect(W.Output, W.From);
			G.Set(To, E);
		};
		ToWorld(TEXT("Shift"), TEXT("Move"));
		ToWorld(TEXT("Turned"), TEXT("FaceV"));
		G.Flat(TEXT("FaceV"), TEXT("Face")); G.Flat(TEXT("Pos"), TEXT("BodyP")); G.Flat(TEXT("TintV"), TEXT("Tint")); G.Flat(TEXT("WoundV"), TEXT("Wound"));
		G.Code(TEXT("person_at"), TEXT("At"));
		G.Look(TEXT("T_People"), TEXT("At"), TEXT("Pic"), true);
		G.Look(TEXT("T_Colour"), TEXT("AtCloth"), TEXT("Cloth"), true);
		G.Look(TEXT("T_Slope"), TEXT("AtCloth"), TEXT("ClothN"), false);
		G.Look(TEXT("T_Colour"), TEXT("AtMean"), TEXT("Mean"), true);
		Cast<UMaterialExpressionTextureSample>(G.Get(TEXT("Mean")).From)->MipValueMode = TMVM_MipLevel;      // the smallest picture = the mean colour
		Cast<UMaterialExpressionTextureSample>(G.Get(TEXT("Mean")).From)->ConstMipValue = 10;
		G.Change(TEXT("Rel"), TEXT("RelX"), TEXT("RelY")); G.Change(TEXT("PicA"), TEXT("HighX"), TEXT("HighY"));
		G.Code(TEXT("person"), TEXT("Base"));
		bOk &= G.Finish({{MP_BaseColor, TEXT("Base")}, {MP_Roughness, TEXT("Rough")}, {MP_AmbientOcclusion, TEXT("Dirt")}, {MP_OpacityMask, TEXT("Hole")}, {MP_Normal, TEXT("Nor")}, {MP_WorldPositionOffset, TEXT("Move")}});
	}
	{
		FGraph G(TEXT("M_Soil"), BLEND_Opaque, MSM_DefaultLit, true);
		G.M->bTangentSpaceNormal = false;
		G.Code(TEXT("soil_at"), TEXT("AtGrass"));
		G.Look(TEXT("T_Colour"), TEXT("AtGrass"), TEXT("Grass"), true);
		G.Look(TEXT("T_Colour"), TEXT("AtBig"), TEXT("Big"), true);
		G.Look(TEXT("T_Colour"), TEXT("AtDirt"), TEXT("Earth"), true);
		G.Look(TEXT("T_Colour"), TEXT("AtField"), TEXT("Field"), true);
		G.Look(TEXT("T_Colour"), TEXT("AtStone"), TEXT("Stone"), true);
		G.Look(TEXT("T_Slope"), TEXT("AtSlope"), TEXT("Slope"), false);
		G.Code(TEXT("soil"), TEXT("Base"));
		bOk &= G.Finish({{MP_BaseColor, TEXT("Base")}, {MP_Roughness, TEXT("Rough")}, {MP_Normal, TEXT("Nor")}});
	}
	{
		FGraph G(TEXT("M_Water"), BLEND_Opaque, MSM_DefaultLit, true);
		G.M->bTangentSpaceNormal = false;
		G.Code(TEXT("water"), TEXT("Base"));
		bOk &= G.Finish({{MP_BaseColor, TEXT("Base")}, {MP_Roughness, TEXT("Rough")}, {MP_Normal, TEXT("Nor")}});
	}
	{
		FGraph G(TEXT("M_Glass"), BLEND_Translucent, MSM_DefaultLit, true);
		G.M->TranslucencyLightingMode = TLM_SurfacePerPixelLighting;
		G.Code(TEXT("glass"), TEXT("Base"));
		G.Value(TEXT("Smooth"), .05f);
		bOk &= G.Finish({{MP_BaseColor, TEXT("Base")}, {MP_Roughness, TEXT("Smooth")}, {MP_Opacity, TEXT("Seen")}});
	}
	{
		FGraph G(TEXT("M_Glow"), BLEND_Additive, MSM_Unlit, true);
		G.Code(TEXT("glow"), TEXT("Light"));
		bOk &= G.Finish({{MP_EmissiveColor, TEXT("Light")}});
	}
	{
		FGraph G(TEXT("M_Sprite"), BLEND_Translucent, MSM_Unlit, true);
		G.Code(TEXT("sprite"), TEXT("Light"));
		bOk &= G.Finish({{MP_EmissiveColor, TEXT("Light")}, {MP_Opacity, TEXT("Seen")}});
	}
	{
		FGraph G(TEXT("M_Rain"), BLEND_Translucent, MSM_Unlit, true);
		G.Code(TEXT("rain_fall"), TEXT("Move"));
		G.Code(TEXT("rain"), TEXT("Light"));
		bOk &= G.Finish({{MP_EmissiveColor, TEXT("Light")}, {MP_Opacity, TEXT("Seen")}, {MP_WorldPositionOffset, TEXT("Move")}});
	}
	return bOk;
}
}
