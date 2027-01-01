"""The pictures of the ultra set for Unreal Engine, which cannot read WebP: public/assets/texu/*.webp -> output/unreal/Setup/Textures/*.jpg.
Run by tools/unreal.mjs when a picture has changed. Needs Pillow.

  <Layer>_c.jpg  colour        <Layer>_n.jpg  slope (r, g) and roughness (b)        <Layer>_a.jpg  holes of the leaves
  p_<who>_c.jpg  people        p_<who>_h.jpg  relief, or how dense the hair is
The tiled ones are stored upside down (row 0 is v = 0) like the game loads them; those of the people are not."""
import hashlib, json, sys
from pathlib import Path
from PIL import Image, ImageFile

ImageFile.MAXBLOCK = 1 << 24                                     # room for a whole picture, the packer of Pillow needs it

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / 'public/assets/texu', ROOT / 'output/unreal/Setup/Textures'
LEAVES = ('Leaf', 'Palm', 'Grass', 'Flower', 'Blade')


def main():
    DST.mkdir(parents=True, exist_ok=True)
    layers = [l['name'] for l in json.loads((ROOT / 'public/assets/layers.json').read_text())]
    people = list(json.loads((ROOT / 'public/assets/people.json').read_text())['models'])
    want = {}
    for n in layers:
        want[n + '_c'] = want[n + '_n'] = True
        if n in LEAVES: want[n + '_a'] = True
    for p in people: want[f'p_{p}_c'] = want[f'p_{p}_h'] = False
    for name, flip in want.items():
        kind = name[-1]
        im = Image.open(SRC / ((name[:-1] + 'c' if kind == 'a' else name) + '.webp'))
        if kind == 'a': im = im.convert('RGBA').getchannel('A')
        elif kind == 'h': im = im.convert('L')
        else:
            if im.mode == 'RGBA' and kind == 'c':                     # clear texels get the average colour of the leaves, or leaves get dark rims
                rgb, a = im.convert('RGB'), im.getchannel('A')
                one = Image.composite(rgb, Image.new('RGB', im.size), a.point(lambda v: 255 if v > 200 else 0)).resize((1, 1), Image.BOX).getpixel((0, 0))
                k = max(1, a.point(lambda v: 255 if v > 200 else 0).resize((1, 1), Image.BOX).getpixel((0, 0))) / 255
                im = Image.composite(rgb, Image.new('RGB', im.size, tuple(min(255, int(c / k)) for c in one)), a.point(lambda v: 255 if v > 40 else 0))
            im = im.convert('RGB')
        if im.size != (1024, 1024): im = im.resize((1024, 1024), Image.LANCZOS)
        if flip: im = im.transpose(Image.FLIP_TOP_BOTTOM)
        im.save(DST / (name + '.jpg'), quality=90, subsampling=0 if kind == 'n' else 2, optimize=True)
    for f in DST.glob('*.jpg'):
        if f.stem not in want: f.unlink()
    print(len(want), 'pictures')


if __name__ == '__main__': main()
