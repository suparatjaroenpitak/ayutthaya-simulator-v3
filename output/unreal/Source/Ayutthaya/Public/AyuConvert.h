// From the space of the game (metres, y up, right-handed) to Unreal's (centimetres, z up, left-handed): (x, y, z) -> (x, z, y) * 100.
// The change of hand turns the order of the corners as well, and Unreal wants it turned: triangles keep their order.
#pragma once
#include "AyuProtocol.h"

namespace Ayu
{
inline void Place(const float* P, double* O) { O[0] = P[0] * 100.; O[1] = P[2] * 100.; O[2] = P[1] * 100.; }
inline void Direction(const float* P, double* O) { O[0] = P[0]; O[1] = P[2]; O[2] = P[1]; }

/** Axes of a copy in Unreal: rows X, Y, Z of the matrix, then the place. The model's own y and z change places too. */
inline void Axes(const float* M, double* X, double* Y, double* Z, double* O) { Direction(M, X); Direction(M + 6, Y); Direction(M + 3, Z); Place(M + 9, O); }

/** Numbers that go with each copy to its material: colour, and for people pose, wounds and the colours of trousers, skin and hair. */
inline int CustomFloats(const FSet& S) { return static_cast<int>(S.Stride) - 12; }

/** The grain of the wood is three times finer than its layer says (WOODK in src/assets.js). */
constexpr int WoodLayer = 4;
inline float UvScale(int Layer) { return Layer == WoodLayer ? 3.f : 1.f; }
}
