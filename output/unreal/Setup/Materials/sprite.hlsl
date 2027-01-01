// in Uv2 Col3 ColA1
// out 3 Seen1
#noise
float r = length(Uv);
Seen = ColA * (1. - smoothstep(.35, 1., r + .25 * (N.n(Uv * 3. + Col.xy * 40.) - .5)));
return Col;
