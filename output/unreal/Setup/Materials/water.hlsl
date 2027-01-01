// in Rel3 Eye3 GameTime1 Rain1
// out 3 Rough1 Nor3
#noise
float2 p = (Rel / 100. + Eye).xy, e = float2(.18, 0.);
float T = GameTime, dd = 1. - smoothstep(8., 420., length(Rel) / 100.), h[3];
for (int i = 0; i < 3; i++) { float2 q = p + (i == 1 ? e.xy : i == 2 ? e.yx : e.yy); h[i] = N.n(q * .22 + T * float2(.10, .22)) * 1.4 + N.n(q * .7 - T * float2(.31, .18)) * .55 + N.n(q * 2.1 + T * .7) * (.16 + .5 * Rain); }
Nor = normalize(float3((h[0] - h[1]) * .55 * dd, (h[0] - h[2]) * .55 * dd, 1.));
Rough = .06 + .1 * Rain;
return lerp(float3(.12, .1, .055), float3(.03, .05, .038), .6) * (.8 + .4 * N.n(p * .02));
