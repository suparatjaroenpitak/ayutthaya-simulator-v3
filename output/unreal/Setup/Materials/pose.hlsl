// in Pos3 Nl3 Bi2 Wa2 Wb2 Pose3 Bones#
// out 3 Turned3
// People are bent here: every bone is three rows of a matrix in the picture "Bones", one line for each moment of a movement. Game: metres, y up; here centimetres, z up.
float4 W = float4(Wa, Wb);
float4 B = float4(fmod(Bi.x, 256.), floor(Bi.x / 256.), fmod(Bi.y, 256.), floor(Bi.y / 256.));
float3 p = Pos.xzy / 100., n = Nl.xzy, q = float3(0., 0., 0.), m = float3(0., 0., 0.);
for (int k = 0; k < 2; k++)
{
	float part = k == 0 ? 1. - Pose.z : Pose.z;
	if (part < .001) continue;
	int y = (int)floor((k == 0 ? Pose.x : Pose.y) + .5);
	for (int i = 0; i < 4; i++)
	{
		if (W[i] <= 0.) continue;
		int x = (int)floor(B[i] + .5) * 3;
		float4 r0 = Bones.Load(int3(x, y, 0)), r1 = Bones.Load(int3(x + 1, y, 0)), r2 = Bones.Load(int3(x + 2, y, 0));
		float w = W[i] * part;
		q += w * float3(dot(r0, float4(p, 1.)), dot(r1, float4(p, 1.)), dot(r2, float4(p, 1.)));
		m += w * float3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
	}
}
Turned = normalize(m.xzy + float3(0., 0., .00001));
return q.xzy * 100. - Pos;
