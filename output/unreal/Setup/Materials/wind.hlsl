// in Rel3 Eye3 GameTime1
// out 3
// Leaves move more the higher they are. Centimetres.
float3 P = Rel / 100. + Eye;
float Ph = GameTime * 1.6 + (floor(P.x / 9.) + floor(P.y / 9.)) * 1.7 + P.x * .5 + P.z * .3;
return float3(sin(Ph), cos(Ph * .8), .3 * sin(Ph * 1.7)) * 1.8 * clamp(P.z - 2.2, 0., 9.) * (.6 + .4 * sin(GameTime * .31 + P.y * .02));
