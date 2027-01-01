// in Slt2 Shirt3 Packed3
// out 3
// Colours of shirt, trousers, skin and hair of this one person; white = as painted
int S = (int)floor(Slt.x + .5);
if (S < 1) return float3(1., 1., 1.);
if (S == 1) return Shirt;
float c = S == 2 ? Packed.x : S == 3 ? Packed.y : Packed.z;
float3 q = floor(fmod(float3(floor(c / 65536.), floor(c / 256.), c), 256.)) / 255.;
return q * q;
