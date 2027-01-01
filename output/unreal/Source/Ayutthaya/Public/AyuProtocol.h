// What the game (src/unreal.js) tells Unreal in every picture. Plain C++, no engine headers: tests/unreal/core.cpp runs the same code against the real game.
// A message is: 'AYU1', number of the picture, then blocks of (kind, bytes that follow, ...), everything in 4-byte little-endian words.
// Lengths are metres, y is up, x/y/z right-handed, like in the game. AyuConvert.h turns them into Unreal's centimetres with z up.
#pragma once
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace Ayu
{
constexpr uint32_t Version = 1, Magic = 0x31555941;
enum class EBlock : uint32_t { View = 1, Geometry = 2, Drop = 3, Set = 4, Gone = 5, Bones = 6, Sprites = 7 };
/** What something is made of; same numbers as KIND in src/unreal.js. */
enum class EKind : uint32_t { Model = 0, Skin = 1, City = 2, Glass = 3, Soil = 4, Water = 5, Glow = 6, Wire = 7 };

struct FView
{
	float Eye[3], Dir[3], Up[3], Fov, Sun[3], SunColor[3], SunPower, Hour, Night, Rain, Wet, Indoors, FogDensity, FogColor[3], Time, Hall, Grabbed, ShowFps;
	float HeadOn, Head[3], HeadAt[3], Flash, FlashAt[3];
};
constexpr int ViewFloats = sizeof(FView) / 4;

/** 16 numbers for each point: place 3, normal 3, uv 2, colour 3 and dirt in the corners 1 (or the mix of four soils), layer, flags, slot, spare. */
struct FGeometry { uint32_t Id, Vertices, Indices; const float* V; const uint32_t* I; };
constexpr int VertexFloats = 16;

/** Copies of one shape. Each: 3x3 axes (x, y, z), place, colour; people also pose (two frames, how much of the second, wounds) and three packed colours. */
struct FSet { uint32_t Id; EKind Kind; uint32_t Geometry, Count, Stride; std::string Model; const float* D; const float* Tint; };
struct FBones { uint32_t Width, Height, Row, Rows; const float* D; };
/** 9 numbers each: place, size, colour and density, 0 = in the air, 1 = on the ground. */
struct FSprites { uint32_t Count; const float* D; };
constexpr int SpriteFloats = 9;

/** Reads a message and hands every block to the visitor: View, Lamps, Geometry, Drop, Set, Gone, Bones, Sprites. false = not a message of this version. */
template <class TVisitor> bool Read(const uint8_t* Data, size_t Size, TVisitor& To)
{
	if (Size < 8 || Size % 4) return false;
	const uint32_t* U = reinterpret_cast<const uint32_t*>(Data);
	const float* F = reinterpret_cast<const float*>(Data);
	const size_t N = Size / 4;
	if (U[0] != Magic) return false;
	size_t P = 2;
	while (P + 2 <= N)
	{
		const EBlock Kind = static_cast<EBlock>(U[P]);
		const size_t Len = U[P + 1] / 4, B = P + 2;
		if (U[P + 1] % 4 || Len > N - B) return false;
		const auto Has = [Len](uint64_t Words) { return Words <= Len; };
		switch (Kind)
		{
		case EBlock::View:
		{
			if (!Has(ViewFloats + 1)) return false;
			FView V;
			std::memcpy(&V, F + B, sizeof V);
			To.View(V);
			const uint32_t Lamps = U[B + ViewFloats];
			if (!Has(uint64_t(ViewFloats) + 1 + uint64_t(Lamps) * 4)) return false;
			To.Lamps(Lamps, F + B + ViewFloats + 1);
			break;
		}
		case EBlock::Geometry:
		{
			if (!Has(3)) return false;
			FGeometry G{U[B], U[B + 1], U[B + 2], F + B + 3, nullptr};
			if (!Has(3 + uint64_t(G.Vertices) * VertexFloats + G.Indices)) return false;
			G.I = U + B + 3 + size_t(G.Vertices) * VertexFloats;
			for (uint32_t i = 0; i < G.Indices; i++) if (G.I[i] >= G.Vertices) return false;
			To.Geometry(G);
			break;
		}
		case EBlock::Drop:
		case EBlock::Gone:
			if (!Has(1) || !Has(1 + uint64_t(U[B]))) return false;
			for (uint32_t i = 0; i < U[B]; i++) { if (Kind == EBlock::Drop) To.Drop(U[B + 1 + i]); else To.Gone(U[B + 1 + i]); }
			break;
		case EBlock::Set:
		{
			if (!Has(6)) return false;
			FSet S{U[B], static_cast<EKind>(U[B + 1]), U[B + 2], U[B + 3], U[B + 4], {}, nullptr, nullptr};
			const uint32_t Letters = U[B + 5], Words = (Letters + 3) / 4;
			if (S.Stride < 15 || !Has(6 + uint64_t(Words) + uint64_t(S.Count) * S.Stride + 5)) return false;
			S.Model.assign(reinterpret_cast<const char*>(U + B + 6), Letters);
			S.D = F + B + 6 + Words;
			S.Tint = S.D + size_t(S.Count) * S.Stride;
			To.Set(S);
			break;
		}
		case EBlock::Bones:
		{
			if (!Has(4)) return false;
			FBones R{U[B], U[B + 1], U[B + 2], U[B + 3], F + B + 4};
			if (!Has(4 + uint64_t(R.Width) * R.Rows * 4) || uint64_t(R.Row) + R.Rows > R.Height) return false;
			To.Bones(R);
			break;
		}
		case EBlock::Sprites:
		{
			if (!Has(1) || !Has(1 + uint64_t(U[B]) * SpriteFloats)) return false;
			FSprites S{U[B], F + B + 1};
			To.Sprites(S);
			break;
		}
		default: break; // something newer: skip it
		}
		P = B + Len;
	}
	return P == N;
}
}
