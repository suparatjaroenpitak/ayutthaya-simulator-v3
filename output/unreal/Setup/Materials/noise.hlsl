struct FNoise
{
	float h(float2 p) { p = frac(p * float2(123.34, 345.45)); p += dot(p, p + 34.345); return frac(p.x * p.y); }
	float n(float2 p) { float2 i = floor(p), f = p - i; f = f * f * (3. - 2. * f); return lerp(lerp(h(i), h(i + float2(1., 0.)), f.x), lerp(h(i + float2(0., 1.)), h(i + 1.), f.x), f.y); }
};
FNoise N;
