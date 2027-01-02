// in Uv2 Lay2 Col3 Ao1 Inst3 Rel3 Eye3 Nw3 Tex3 Nrm3 Night1 In1 Wet1
// out 3 Rough1 Metal1 Dirt1 Nor3 Glow3
// The one material of the town: same rules as cityMaterial in src/assets.js. Lengths in metres, z up.
#noise
const float Metal_[36] = {METAL};
const float Tile_[36] = {TILE};
int L = clamp((int)floor(Lay.x + .5), 0, 34), F = (int)floor(Lay.y + .5);
bool bTint = fmod((float)F, 2.) > .5, bLamp = fmod(floor(F / 2.), 2.) > .5, bGloss = fmod(floor(F / 4.), 2.) > .5, bBright = fmod(floor(F / 8.), 2.) > .5, bOld = F > 15;
float3 P = Rel / 100. + Eye;
float Far = length(Rel) / 100.;
float3 Base = (bGloss ? float3(.88, .88, .88) : Tex) * Col * (bBright ? 4. : 1.) * (bTint ? Inst : float3(1., 1., 1.));
bool bWindow = L == 23, bPane = bWindow && dot(Tex, float3(.33, .33, .33)) < .22;
bool bWall = L == 1 || L == 0 || L == 14 || L == 3 || L == 13;
float Side = 1. - smoothstep(.35, .7, abs(Nw.z)), Out = (1. - In) * (1. - smoothstep(90., 160., Far));
if (bWall)
{
	float al = dot(P.xy, normalize(float2(-Nw.y, Nw.x) + .0001)), gy = P.z - 2.2;
	float n1 = N.n(float2(al, P.z) * .31), n2 = N.n(float2(al * 1.7, P.z * .16 + 7.)) * (.45 + .75 * N.n(float2(al * .37 + 11., P.z * .09))), n3 = N.n(float2(al, P.z) * 1.9 + 3.);
	if (L == 13) { float g = dot(Base, float3(.3, .6, .1)); Base = lerp(float3(g, g, g), Base, .7) * float3(1.1, 1.03, .94); Base = lerp(Base, float3(.1, .105, .06), .45 * Out * smoothstep(.5, .85, N.n(P.xy * .5 + P.z * .9))); }
	Base *= lerp(1., .8 + .36 * n1, Side * Out);
	float damp = Side * Out * smoothstep(0., 1., saturate(1. - gy / (.35 + 1.5 * n1))) * (.55 + .45 * n3), run = Side * Out * smoothstep(.42, .8, n2 * .85 + n3 * .22);
	Base = lerp(Base, Base * float3(.62, .55, .43), damp * .75);
	Base = lerp(Base, Base * float3(.74, .66, .53), run * .5);
	Base = lerp(Base, float3(.27, .24, .18), smoothstep(.75, .95, Nw.z) * Out * n1 * .4);
}
else if (L == 27)
{
	float2 r = Uv * 4.;
	float near_ = 1. - smoothstep(35., 70., Far), lane = (frac(abs(r.x) / 3.3) - .5) * 3.3, track = exp(-pow(abs((abs(lane) - .78) / .3), 2.));
	Base *= 1. - .3 * near_ * track * (.45 + .8 * N.n(r * float2(.9, .12)));
	float crack = abs(N.n(r * .85 + 3.) - .5) + .3 * abs(N.n(r * 3.7) - .5);
	Base *= 1. - .68 * (1. - smoothstep(.012, .04, crack)) * smoothstep(.38, .56, N.n(r * .21 + 17.)) * (1. - smoothstep(14., 26., Far));
	float n1 = N.n(P.xy * .13);
	Base *= 1.22 + .75 * n1 * n1 + .22 * (N.n(P.xy * .9 + 5.) - .5);
	Base = lerp(Base, float3(.21, .185, .15), .28 * smoothstep(.5, .9, n1));
}
else if (L == 28) Base *= lerp(1., .74 + .42 * N.n(P.xy * .55), Out);
float Rgh = bGloss ? .13 : Nrm.z;
if (bOld && !bPane)
{
	// used things: grime in the corners, rust, grain, along the surface so that it stays on things that move
	float2 w = Uv * Tile_[L] + 4.;
	float near_ = 1. - smoothstep(30., 60., Far), close_ = 1. - smoothstep(5., 14., Far), w0 = N.n(w * .9), w1 = N.n(w * 5.3 + 7.), w2 = lerp(.5, N.n(w * 41.), close_), hole = 1. - smoothstep(.45, 1., Ao), lum = dot(Base, float3(.3, .6, .1));
	bool bMetal = L == 6 || L == 7 || L == 15, bWood = L == 4 || L == 5 || L == 22, bRoof = L == 2 || L == 32 || L == 15;
	Base = lerp(Base, float3(lum, lum, lum), .03 + .07 * w0) * lerp(1., .74 + .3 * w0 + .24 * w1, near_);
	if (bWood) { float gr = N.n(w * float2(46., 2.1)), g2 = N.n(w * float2(13., .7) + 3.); Base *= 1. + near_ * (.2 * (g2 - .5) + .26 * (gr - .5) * close_); Base = lerp(Base, float3(.26, .215, .165), near_ * .5 * smoothstep(.66, .84, g2 * .6 + w1 * .3 + .12 * gr)); }
	if (bRoof) { float st = N.n(w * float2(7., .8) + 5.); Base *= 1. + near_ * .55 * (st - .5); Base = lerp(Base, float3(.085, .08, .055), near_ * .45 * smoothstep(.55, .85, w0 * .6 + st * .45)); }
	Base = lerp(Base, Base * float3(.42, .36, .29) + float3(.012, .009, .006), near_ * clamp(.75 * hole + .55 * smoothstep(.56, .86, w1 * .55 + w0 * .35 + w2 * .1), 0., .85));
	if (bMetal) { float ch = smoothstep(.7, .76, N.n(w * 15. + 3.) * .44 + w2 * .38 + .1 * hole); Base = lerp(Base, lerp(float3(.115, .042, .018), float3(.3, .135, .055), w2), ch * near_); Rgh = lerp(Rgh, .78, ch * near_); }
}
float Puddle = smoothstep(.5, .82, .62 * N.n(P.xy * .23 + 9.) + .3 * N.n(P.xy * .9) + .16 * N.n(P.xy * 3.1) + .3 * (.5 - Nrm.z));
float WetK = Wet * smoothstep(.55, .95, Nw.z) * Ao * (1. - In);
Base *= 1. - .42 * WetK;
if (bPane) Base = lerp(Base, float3(.1, .12, .14), .8);
Rough = clamp(lerp(bPane ? .07 : Rgh, lerp(.38, .05, Puddle), WetK * .95), .05, 1.);
Metal = bPane ? .2 : Metal_[L];
Dirt = lerp(.35, 1., saturate(Ao));
float2 Slope = (Nrm.xy * 2. - 1.) * (bGloss ? .06 : 1.25) * (1. - WetK * lerp(.55, .97, Puddle));
Nor = normalize(float3(Slope, sqrt(max(.05, 1. - dot(Slope, Slope)))));
Glow = float3(0., 0., 0.);
if (bLamp)
{
	float on_ = bWindow ? step(.52, N.h(floor(P.xy * .4 + 2.1) + floor(P.z / 3.2) * 3.1)) * .55 : 1.;
	float3 warm = bWindow ? float3(1., .72, .38) * (.25 + Tex) : Base;
	Glow = warm * max(on_ * Night, bWindow ? 0. : In * .8) * 1.2;
}
return saturate(Base);
