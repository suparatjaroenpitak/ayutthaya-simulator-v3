// in Rel3 Eye3 Col3 ColA1 Grass3 Big3 Earth3 Field3 Stone3 Slope3 Wet1
// out 3 Rough1 Nor3
#noise
float3 P = Rel / 100. + Eye;
float2 q = P.xy;
float Far = length(Rel) / 100.;
float4 mx = float4(Col, ColA) * (.6 + .8 * float4(N.n(q * .9), N.n(q * .9 + 9.), .5, N.n(q * .5 + 4.)));
mx = pow(max(mx, 0.), float4(1.6, 1.6, 1.6, 1.6));
mx /= max(.001, mx.x + mx.y + mx.z + mx.w);
float3 g = lerp(Grass, Big, .45) * lerp(float3(1.12, 1.08, .9), float3(.82, .95, .8), N.n(q * .012));
float2 cf = abs(frac(q / 74.) - .5);
float hue = N.h(floor(q / 74.));
float3 pd = Field * lerp(float3(.72, .92, .7), float3(1.45, 1.2, .72), smoothstep(.35, .9, hue));
pd = lerp(pd, g * .9, smoothstep(.482, .492, max(cf.x, cf.y)));
float3 c = g * mx.x + Earth * mx.y + pd * mx.z + Stone * mx.w;
c *= .82 + .36 * N.n(q * .05);
if (P.z < 1.) c = lerp(c, float3(.2, .17, .11), (1. - smoothstep(-.4, 1.1, P.z)) * .8);
c = lerp(c, c * float3(1.26, 1.1, .78), mx.x * smoothstep(.42, .8, N.n(q * .031 + 3.)) * .75);
c *= lerp(1., .74 + .5 * N.n(q * .42), (mx.x + mx.y * .5) * (1. - smoothstep(60., 220., Far)));
float pud = Wet * smoothstep(.55, .8, .7 * N.n(q * .23 + 9.) + .3 * N.n(q * .9));
Rough = lerp(.95, .12, pud);
float2 s = (Slope.xy * 2. - 1.) * (mx.x > .5 ? .3 : .75) * (1. - smoothstep(18., 60., Far)) * (1. - pud);
Nor = normalize(float3(s, 1.));
return saturate(c * (1. - .35 * Wet));
