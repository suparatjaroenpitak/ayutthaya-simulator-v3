"""Cuts the recorded sounds of the game from free (CC0) libraries and packs them into public/assets/sfx.pack + sfx.json.
Nothing is synthesised here: recordings are only cut, faded, brought to the same loudness, and loops are joined without a seam.

Sources, both CC0 1.0 (public domain, no credit required; they are listed in docs/SOUNDS.md all the same):
  K  npm package game-sound-effects@0.2.6, folder package/public/sounds   (Kenney, OpenGameArt, Freesound)
  O  https://github.com/zuujis-cc0/opengameart-sound-effect-N             (copies of OpenGameArt entries)
Usage: python3 tools/sounds.py <folder with K unpacked> <folder for downloads>      needs ffmpeg and numpy
"""
import csv, hashlib, io, json, os, subprocess, sys, tempfile, urllib.parse
import numpy as np
K, C = sys.argv[1], sys.argv[2]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RATE = 44100
MORE = json.load(open(os.path.join(C, 'more.json')))
SRC = {}
for f in os.listdir(C):
    if f.startswith('m') and f.endswith('.tsv'):
        for r in csv.DictReader(open(os.path.join(C, f)), delimiter='\t', quoting=csv.QUOTE_NONE): SRC[r['path']] = (f[1:-4], r)
used = {}

def find(s):
    if s.startswith('K:'):
        used[s] = s[2:]; return os.path.join(K, s[2:] + '.mp3')
    n, r = SRC[s]; o = os.path.join(C, 'c', s.replace('/', '__').replace(' ', '_'))
    if not os.path.exists(o):
        os.makedirs(os.path.dirname(o), exist_ok=True)
        subprocess.run(['curl', '-sf', '-o', o, f'https://raw.githubusercontent.com/zuujis-cc0/opengameart-sound-effect{n}/HEAD/' + urllib.parse.quote(s)], check=True)
    assert hashlib.sha256(open(o, 'rb').read()).hexdigest() == r['sha256'], s
    used[s] = 'https://opengameart.org/content/' + s.split('/')[0]
    return o

def read(s): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', find(s), '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').astype('f8')
def level(x, win=.01): k = int(win * RATE); return np.sqrt(np.convolve(x * x, np.ones(k) / k, 'same'))
def onsets(x, gap=.35):
    """Where the shots of a recording begin."""
    e, out, last = level(x, .004), [], -1e9; top = e.max()
    for i in range(0, len(e), 64):
        if e[i] > top * .3 and i - last > gap * RATE and (i < 900 or e[max(0, i - 900):max(1, i - 300)].mean() < e[i] * .35): out.append(max(0, i - int(.004 * RATE))); last = i
    return out
def trim(x, db=-46):
    e = level(x); t = e.max() * 10 ** (db / 20); w = np.nonzero(e > t)[0]
    return x[max(0, w[0] - 80): w[-1] + 1] if len(w) else x
def fade(x, a=.002, b=.03):
    x = x.copy(); n, m = int(a * RATE), min(len(x) // 2, int(b * RATE)); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m) ** 1.5; return x
def loud(x, want=.5):
    """Same loudness for the ear: the loudest 50 ms decide, peaks are rounded."""
    x = x / (level(x, .05).max() + 1e-9) * want * .55; return np.where(abs(x) > .7, np.sign(x) * (.7 + .28 * np.tanh((abs(x) - .7) / .28)), x)
def loop(x, cross=.25):
    """The end flows into the beginning. 60 ms of the other side stand before and after it: mp3 players cut a little there."""
    n = int(cross * RATE); t = np.linspace(0, np.pi / 2, n); y = x[n:].copy(); y[-n:] = y[-n:] * np.cos(t) + x[:n] * np.sin(t)
    y = y / (np.sqrt((y * y).mean()) + 1e-9) * .16; y = np.clip(y, -.95, .95); p = int(.06 * RATE); return np.concatenate([y[-p:], y, y[:p]]), len(y) / RATE
def cut(s, a=0, b=None): x = read(s); return x[int(a * RATE): None if b is None else int(b * RATE)]
def shots(s, n, length, skip=0):
    x = read(s); o = onsets(x); out = []
    for i, a in enumerate(o[skip:]):
        nxt = o[skip + i + 1] if skip + i + 1 < len(o) else len(x)
        if nxt - a > .28 * RATE: out.append(fade(x[a: min(nxt - 400, a + int(length * RATE))], .0005, .16))
    return sorted(out, key=len, reverse=True)[:n]

V, LOOPS = {}, {}
def put(k, *L, want=.5, keep=False, most=None):
    V[k] = [loud(fade(x if keep else trim(x)[: int(most * RATE)] if most else trim(x), .001, .1 if most else .03), want) for x in L]
k = lambda s: read('K:' + s)
ks = lambda s, *n: [k(f'{s}{i}') for i in n]
G = 'gunshot-sounds/sounds/sounds/'
# --- guns: real weapons, shot by shot
put('pistol', *shots(G + 'cz.wav', 4, 1.3), want=.9, keep=True)
put('small', *shots('gunshots/22 Pistol.wav', 3, .9), want=.8, keep=True)
put('revolver', *shots('gunshots/22 Magnum.wav', 3, .9), *shots('gunshots/Black Powder.wav', 2, .7), want=.9, keep=True)
put('rifle', *shots(G + 'sks.wav', 5, 1.1), want=.95, keep=True)
put('bolt', *shots(G + 'mosin.wav', 3, 1.25), want=1, keep=True)
put('shotgun', *shots(G + 'shotty.wav', 1, 1), *shots('gunshots/Unkown.wav', 2, 1), want=1, keep=True)
put('click', *ks('opengameart/reload-', 3), k('opengameart/hammer-4'), want=.3)
put('reload', cut('gun-reload-sounds/assaultriflereload1_0.wav'), cut('gun-reload-sounds/gunreload1.wav'), want=.45)
put('rack', cut('gun-reload-sounds/shotguncock_0.wav'), k('opengameart/reload-4'), want=.5)
put('shell', cut('gun-reload-sound-effects/singlebullet1.wav'), k('opengameart/reload-1'), want=.4)
put('casing', *[fade(x, .001, .08) for x in shots('K:freesound/casing-2', 3, .5) + shots('K:freesound/casing-1', 2, .5)], want=.16, keep=True)
put('ding', k('opengameart/ding-4'), want=.35)
# --- blows, crashes, ruin
put('punch', *ks('impact-sounds/impactPunch_heavy_00', 0, 1, 2, 3), *ks('impact-sounds/impactPunch_medium_00', 0, 1), want=.5)
put('whoosh', *ks('opengameart/whoosh-', 1, 2, 3), want=.25, most=.6)
put('metal', *ks('impact-sounds/impactMetal_heavy_00', 0, 1, 2), *ks('impact-sounds/impactPlate_heavy_00', 0, 1), want=.5)
put('crash', *ks('opengameart/car_crash-', 1, 2), want=.7)
put('stone', *ks('impact-sounds/impactMining_00', 0, 1, 2, 3, 4), want=.6)
put('ruin', cut('various-sound-effects-0/break_stone.wav'), *ks('opengameart/ground_slam-', 1, 2), want=.7)
put('wood', *ks('impact-sounds/impactPlank_medium_00', 0, 1, 2), *ks('impact-sounds/impactWood_heavy_00', 0, 1), want=.5)
put('glass', *ks('impact-sounds/impactGlass_heavy_00', 0, 1, 2), want=.45)
put('boom', cut('war-on-water-sndfx/sndfx/Pirates/boatexplode.ogg'), cut('various-sound-effects-0/dull_explosion.wav'), want=1)
put('launch', k('freesound/firework-1'), want=.6, most=1.2)
# --- doors, tools, farm, food
put('open', *ks('rpg-audio/doorOpen_', 1, 2), want=.35)
put('close', *ks('rpg-audio/doorClose_', 1, 2, 3, 4), want=.4)
put('creak', *ks('rpg-audio/creak', 1, 2, 3), want=.16)
put('shutter', k('freesound/gate-2'), want=.3, most=1.4)
put('dig', k('opengameart/dig-1'), *ks('impact-sounds/footstep_snow_00', 0, 2), want=.45)
put('chop', *ks('opengameart/wood_chop-', 2, 4, 5), want=.5)
put('leaves', *ks('opengameart/leaves-', 1, 3, 5), want=.25)
put('pour', cut('K:opengameart/water_flow-1', 0, 1.3), want=.3)
put('eat', *ks('opengameart/eat-', 2, 4), want=.4)
put('drink', k('opengameart/drink-1'), want=.35)
put('cloth', *ks('rpg-audio/cloth', 1, 2, 3), want=.25)
# --- feet and water
put('step', *ks('impact-sounds/footstep_concrete_00', 0, 1, 2, 3, 4), want=.16)
put('grass', *ks('impact-sounds/footstep_grass_00', 0, 1, 2, 3, 4), want=.16)
put('floor', *ks('impact-sounds/footstep_wood_00', 0, 1, 2, 3, 4), want=.16)
put('land', *ks('impact-sounds/impactSoft_heavy_00', 0, 1), want=.3)
put('splash', *ks('opengameart/splash-', 2, 5), k('opengameart/splash-3'), want=.4)
put('swim', k('opengameart/swim-1'), *shots('various-sound-effects-0/swim_0.wav', 1, 1), want=.22)
# --- money and messages
put('coin', *ks('rpg-audio/handleCoins', '', 2), want=.4)
put('cash', k('opengameart/cash-1'), want=.4)
put('good', k('music-jingles/jingles_STEEL10'), want=.4)
put('bad', k('music-jingles/jingles_HIT14'), want=.4)
put('ui', *ks('ui-audio/click', 1, 2), want=.18)
put('talk', *ks('rpg-audio/bookFlip', 1, 2, 3), want=.16)
put('bell', k('impact-sounds/impactBell_heavy_001'), cut('100-cc0-sfx/100-CC0-SFX_0/gong_01.ogg'), want=.4)
# --- vehicles and people
put('horn', cut('car-sound-effects-pack-low-quality/car_sound_effects_pack/Car_Horn.ogg'), want=.5)
put('start', k('opengameart/car_start-1'), want=.35)
put('cardoor', cut('car-sound-effects-pack-low-quality/car_sound_effects_pack/Car_Door_Close.ogg'), want=.4)
put('skid', *ks('freesound/tire_skid-', 1, 2, 3), want=.3)
put('scream', k('opengameart/scream-1'), cut('war-on-water-sndfx/sndfx/Pirates/scream1.ogg'), cut('war-on-water-sndfx/sndfx/Pirates/scream3.ogg'), want=.35)
put('ouch', *ks('freesound/gasp-', 1, 2, 3), want=.3)
# --- the world around
put('dog', *ks('opengameart/dog-', 1, 3, 4), want=.3)
put('rooster', *ks('freesound/rooster-', 1, 4), want=.25)
put('hen', *ks('freesound/chicken-', 1, 2, 3, 4), want=.25)
put('bird', *ks('opengameart/bird-', 1, 3, 4), want=.2)
put('thunder', k('opengameart/thunder-1'), want=.7)
for n, x in dict(car=cut('car-sound-effects-pack-low-quality/car_sound_effects_pack/Car_Engine_Loop.ogg'), moto=cut('K:freesound/generator-1', 1, 5), boat=cut('some-sounds-0/all-in-one_0/motorseamless01.wav'), siren=cut('sirens-and-alarm-noise/siren_0.mp3', 3.54, 6.55 + .02),
                 rain=cut('K:opengameart/rain-2', 1, 8), city=cut('K:freesound/traffic-3', 1, 13), day=cut('K:opengameart/forest-1', .5, 13), night=cut('K:opengameart/crickets-2', .5, 13), crowd=cut('K:opengameart/crowd-1', .5, 11), fry=cut('K:freesound/frying_sizzle-2', 1, 6), river=cut('K:opengameart/water_flow-2', .5, 8), wind=cut('K:opengameart/wind-4', 1, 12)).items():
    LOOPS[n] = loop(x, .02 if n == 'siren' else .5 if len(x) > 6 * RATE else .2)

def mp3(x, kb):
    return subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-ar', '32000' if kb < 60 else '44100', '-b:a', f'{kb}k', '-f', 'mp3', '-write_xing', '1', '-'], input=np.asarray(x, 'f4').tobytes(), capture_output=True, check=True).stdout
buf, idx, sec = bytearray(), {'one': {}, 'loop': {}}, 0
for n, L in V.items():
    assert L, n
    idx['one'][n] = []
    for x in L: d = mp3(x, 64); idx['one'][n].append([len(buf), len(d)]); buf += d; sec += len(x) / RATE
for n, (x, t) in LOOPS.items(): d = mp3(x, 48 if t > 6 else 64); idx['loop'][n] = [len(buf), len(d), round(t, 4)]; buf += d; sec += t
open(os.path.join(ROOT, 'public/assets/sfx.pack'), 'wb').write(buf)
json.dump(idx, open(os.path.join(ROOT, 'public/assets/sfx.json'), 'w'), separators=(',', ':'))
by = {}
for s, u in used.items():
    if s.startswith('K:'):
        f, n = u.split('/'); more = MORE.get(n.rsplit('-', 1)[0]) if f in ('opengameart', 'freesound') else None
        by.setdefault({'freesound': 'Freesound (FSD50K), CC0', 'opengameart': 'OpenGameArt, CC0'}.get(f, 'Kenney, https://kenney.nl, CC0: ' + f), []).append(n)
    else: by.setdefault(u + ', CC0', []).append(os.path.basename(s))
open(os.path.join(ROOT, 'docs/SOUNDS.md') if os.path.isdir(os.path.join(ROOT, 'docs')) else os.path.join(ROOT, 'SOUNDS.md'), 'w').write('# ที่มาของเสียงในเกม\n\nทุกเสียงเป็นไฟล์จากคลังเสียงฟรีแบบ CC0 1.0 (สาธารณสมบัติ ใช้เชิงพาณิชย์ได้ ไม่ต้องให้เครดิต) ไม่มีเสียงที่เกมสังเคราะห์เอง\nตัดต่อด้วย `tools/sounds.py` โดยโหลดผ่าน npm `game-sound-effects@0.2.6` และสำเนา OpenGameArt ของ `zuujis-cc0`\n\n' + '\n'.join(f'- **{a}**: {", ".join(sorted(b))}' for a, b in sorted(by.items())) + '\n')
print({n: len(L) for n, L in V.items()}); print(len(buf) // 1024, 'KB', round(sec), 's')
