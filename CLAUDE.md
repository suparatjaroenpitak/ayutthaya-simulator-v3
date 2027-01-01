# Ayutthaya simulator

One game, two places: the web (`main` deploys to https://ayutthaya-simulator-v3.vercel.app) and the Unreal project in `output/unreal`.

## Every update goes to both (asked for by the owner)

Whenever the game changes (src, assets, text, tests aside), in the same commit:

1. `npm run unreal` builds the web page and brings `output/unreal` up to it.
2. `npm run test:unreal` must pass (it fails when `output/unreal` is behind).
3. `npm test` must pass before `main` is pushed: pushing `main` is the release.

When something new is *drawn* in a new way, a copy is not enough:

- new kind of thing in the scene: `src/unreal.js` (sender), `Source/Ayutthaya/Public/AyuProtocol.h` (format), `AyuStage.cpp` (receiver), `tests/unreal/core.cpp`
- new or changed rule in `cityMaterial` or the other shaders of `src/assets.js`: the same in `output/unreal/Setup/Materials/*.hlsl`
- new layer of the texture stack with holes (leaves): `IsLeaf` in `AyuAssets.cpp` and the list in `AyuStage.cpp`
- new asset group: the list of packs in `tools/unreal.mjs`

Never edit `output/unreal/Web` or the generated files in `output/unreal/Setup` (`*.txt`, `Textures/`) by hand.

The Unreal project has not been compiled with a real engine yet. Say so until someone has done it.

## Rest

- Answer the owner in Thai. Assets are made by the scripts in `tools/`, no downloaded models. No Buddha statues. Phones must stay at 30 fps.
