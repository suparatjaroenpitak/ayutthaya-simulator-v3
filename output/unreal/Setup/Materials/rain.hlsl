// in Uv2 ColA1 Rain1
// out 3 Seen1
Seen = Rain * ColA * .22 * sin(3.14159 * saturate(Uv.y)) * (1. - abs(Uv.x * 2. - 1.));
return float3(.62, .68, .74) * .35;
