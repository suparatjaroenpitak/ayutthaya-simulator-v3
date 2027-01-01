// in Uv2 Lay2 Col3 Ao1 Inst3 Rel3 Eye3 Tex3 TexA1 Nrm3
// out 3 Hole1 Rough1 Dirt1 Through3
#noise
int L = (int)floor(Lay.x + .5), F = (int)floor(Lay.y + .5);
float3 P = Rel / 100. + Eye;
float3 Base = Tex * Col * (fmod(floor(F / 8.), 2.) > .5 ? 4. : 1.) * (fmod((float)F, 2.) > .5 ? Inst : float3(1., 1., 1.));
if (L == 33) Base *= lerp(float3(1.22, 1.02, .66), float3(.72, .84, .66), N.n(P.xy * .06)) * (.82 + .3 * N.n(P.xy * .7));
else if (L != 20) Base *= lerp(float3(.8, .9, .78), float3(1.16, 1.07, .84), N.n(P.xy * .08)) * (.62 + .42 * N.n(P.xy * .9 + P.z * 1.7) + .3 * N.n(P.yz * 2.3 + 5.));      // no two trees alike, clumps of leaves in the crown
Hole = TexA;
Rough = clamp(Nrm.z, .35, 1.);
Dirt = lerp(.35, 1., saturate(Ao));
Through = saturate(Base * float3(1.1, 1.25, .5)) * .6;
return saturate(Base);
