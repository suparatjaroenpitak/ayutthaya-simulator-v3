// in Uv2 Glow3 GlowA1
// out 3
// A ring of light on the ground that fades upwards
return Glow * GlowA * pow(saturate(1. - Uv.y), 1.6) * 2.5;
