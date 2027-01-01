// in Uv2 Lay2 Col3
// out 3 AtCloth3 AtMean3
// Picture of the person; the threads of the cloth lie on top in their own size
float L = floor(Lay.x + .5);
AtCloth = float3(Uv * Col.xy * 24., L);
AtMean = float3(.5, .5, L);
return float3(Uv, fmod(floor(Lay.y + .5), 16.));
