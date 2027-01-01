// in Col3 ColA1 Rel3 Eye3 GameTime1
// out 3
// A box of 30 m round the eye. A streak that leaves it below comes in again above.
float3 h = Col * 30., s = frac((h - Eye - float3(1.1, .4, 9. + 4. * ColA) * GameTime) / 30.) * 30. - 15.;
return s * 100. - (h - Eye) * 100.;
