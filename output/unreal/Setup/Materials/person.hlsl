// in Lay2 Slt2 Ao1 Rel3 Face3 BodyP3 Tint3 Wound1 Pic3 PicA1 Cloth3 Mean3 ClothN3 RelX3 RelY3 HighX1 HighY1
// out 3 Hole1 Rough1 Dirt1 Nor3
#noise
bool bHair = Lay.y > 47.5;
int S = (int)floor(Slt.x + .5);
float pl = dot(Pic, float3(.3, .6, .1)), weave = Cloth.g / max(.03, Mean.g);
float3 Base = Pic * lerp(1., clamp(weave, .5, 1.6), bHair ? 0. : .45);
if (min(Tint.r, min(Tint.g, Tint.b)) < .995) Base = S > 2 ? Base * Tint : Tint * lerp(float3(pl, pl, pl), Base, .18) / max(Slt.y, .01);
float3 b = BodyP / 100.;      // metres, z up
if (!bHair && S < 3)
{
	float cl = dot(Base, float3(.3, .6, .1)), du = N.n(b.xz * 9. + b.y * 5.) * .6 + N.n(b.yz * 31. + b.x * 17.) * .4, lo = 1. - smoothstep(.02, .62, b.z);
	Base = lerp(float3(cl, cl, cl) * float3(1.06, 1., .9), Base, .8) * (.9 + .24 * du);
	Base = lerp(Base, float3(.24, .17, .105), smoothstep(.42, .86, du * .75 + lo * .42) * (.14 + .36 * lo));
}
if (Wound > .02)
{
	float bn = N.n(b.xz * 11. + b.y * 6.) + .3 * (1. - min(1., abs(b.z - 1.2) * 1.8 + abs(b.x) * 1.4)), bk = 1.06 - .5 * Wound;
	Base = lerp(Base, float3(.15, .005, .004), .92 * smoothstep(bk, bk + .07, bn));
}
Hole = bHair ? PicA : 1.;
Rough = bHair ? .5 : clamp(ClothN.z, .3, 1.);
Dirt = lerp(.4, 1., saturate(Ao));
// seams, folds and wrinkles: the relief of the picture turns the surface
float3 n = normalize(Face), q0 = RelX / 100., q1 = RelY / 100.;
float dd = dot(q0, cross(q1, n));
float2 dh = bHair ? float2(0., 0.) : float2(HighX, HighY) * .013 * (1. - smoothstep(800., 1400., length(Rel)));
Nor = normalize(abs(dd) * n - sign(dd) * (dh.x * cross(q1, n) + dh.y * cross(n, q0)) + n * .0000001);
return saturate(Base);
