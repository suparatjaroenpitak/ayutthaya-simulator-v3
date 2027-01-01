// Reads the model packs of the web game (public/assets/*.pack, unpacked). Plain C++, no engine headers; tested by tests/unreal/core.cpp.
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

namespace Ayu
{
struct FRange { uint32_t Vertex = 0, Vertices = 0, Index = 0, Indices = 0; };
/** One line of Setup/models.txt: name kind pack, numbers of points and triangles corners in that pack, then a range for every level of detail. */
struct FModel { std::string Name, Kind, Pack; uint32_t PackVertices = 0, PackIndices = 0; std::vector<FRange> Levels; };

inline std::vector<FModel> ReadModels(const std::string& Text)
{
	std::vector<FModel> L;
	size_t P = 0;
	while (P < Text.size())
	{
		size_t E = Text.find('\n', P);
		if (E == std::string::npos) E = Text.size();
		const std::string Line = Text.substr(P, E - P);
		P = E + 1;
		std::vector<std::string> W;
		for (size_t A = 0; A < Line.size();)
		{
			size_t B = Line.find(' ', A);
			if (B == std::string::npos) B = Line.size();
			if (B > A) W.push_back(Line.substr(A, B - A));
			A = B + 1;
		}
		while (!W.empty() && !W.back().empty() && W.back().back() == '\r') W.back().pop_back();
		if (W.size() < 9 || W[0][0] == '#') continue;
		const auto Num = [&W](size_t i) { return static_cast<uint32_t>(std::strtoul(W[i].c_str(), nullptr, 10)); };
		FModel M{W[0], W[1], W[2], Num(3), Num(4), {}};
		for (size_t i = 5; i + 3 < W.size(); i += 4) M.Levels.push_back({Num(i), Num(i + 1), Num(i + 2), Num(i + 3)});
		L.push_back(M);
	}
	return L;
}

struct FVertex { float P[3], N[3], UV[2]; uint8_t Color[3]; float Ao; uint8_t Layer, Flag, Slot; uint8_t Bone[4]; float Weight[4]; };

/** A pack in memory: 32 bytes for every point, then the corners (relative to the range), then 8 bytes of bones for people. */
struct FPack
{
	const uint8_t* D = nullptr;
	size_t Size = 0;
	uint32_t Vertices = 0, Indices = 0;
	bool Skinned = false;

	bool Valid() const { return D && uint64_t(Vertices) * (Skinned ? 40 : 32) + uint64_t(Indices) * 4 <= Size; }
	bool Holds(const FRange& R) const { return uint64_t(R.Vertex) + R.Vertices <= Vertices && uint64_t(R.Index) + R.Indices <= Indices; }

	FVertex Vertex(uint32_t i) const
	{
		FVertex V;
		const uint8_t* B = D + size_t(i) * 32;
		std::memcpy(V.P, B, 12);
		std::memcpy(V.UV, B + 12, 8);
		const int8_t* S = reinterpret_cast<const int8_t*>(B + 20);
		for (int k = 0; k < 3; k++) { V.N[k] = S[k] / 127.f; if (V.N[k] < -1.f) V.N[k] = -1.f; V.Color[k] = B[24 + k]; }
		V.Ao = S[3] / 127.f;
		V.Layer = B[28]; V.Flag = B[29]; V.Slot = B[30];
		std::memset(V.Bone, 0, 4);
		V.Weight[0] = 1.f; V.Weight[1] = V.Weight[2] = V.Weight[3] = 0.f;
		if (Skinned)
		{
			const uint8_t* W = D + size_t(Vertices) * 32 + size_t(Indices) * 4 + size_t(i) * 8;
			std::memcpy(V.Bone, W, 4);
			for (int k = 0; k < 4; k++) V.Weight[k] = W[4 + k] / 255.f;
		}
		return V;
	}

	uint32_t Corner(const FRange& R, uint32_t i) const
	{
		uint32_t v;
		std::memcpy(&v, D + size_t(Vertices) * 32 + (size_t(R.Index) + i) * 4, 4);
		return v;
	}
};
}
