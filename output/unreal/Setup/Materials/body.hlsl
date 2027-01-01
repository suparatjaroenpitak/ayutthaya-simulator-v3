// in Pa2 Pb2
// out 3 Nl3
// Place and direction of a point of a person before the bones move it (kept in spare texture coordinates: 32 bits, and no engine change can move them)
float2 e = float2(fmod(Pb.y, 2048.), floor(Pb.y / 2048.)) / 1023.5 - 1.;
float3 n = float3(e, 1. - abs(e.x) - abs(e.y));
if (n.z < 0.) n.xy = (1. - abs(n.yx)) * float2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.);
Nl = normalize(n);
return float3(Pa, Pb.x);
