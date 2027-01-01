// in Nw3 See3 Col3
// out 3 Seen1
float f = pow(1. - saturate(abs(dot(Nw, See))), 3.);
Seen = .07 + .35 * f;
return Col * .25;
