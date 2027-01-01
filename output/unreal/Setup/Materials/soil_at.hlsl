// in Rel3 Eye3 Col3 ColA1
// out 3 AtBig3 AtDirt3 AtField3 AtStone3 AtSlope3
#noise
float2 q = (Rel / 100. + Eye).xy;
AtBig = float3(q / 23., 24.);
AtDirt = float3(q / 3.3, 25.);
AtField = float3((N.h(floor(q / 74.)) > .5 ? q.yx : q) / 5., 26.);
AtStone = float3(q / 2.4, 28.);
AtSlope = ColA > .5 ? AtStone : Col.y > .5 ? AtDirt : float3(q / 2.9, 24.);
return float3(q / 2.9, 24.);
