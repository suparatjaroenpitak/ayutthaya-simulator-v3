// Everything about a kind of vehicle that is not in its model: name, paint, traffic share, load, camera, sound.
import { lin } from './util.js';

const L = (...a) => a.map(lin), ANY = L(0xf4f4f2, 0x1d1f22, 0x9aa0a6, 0xb3261e, 0x23467a, 0xd8c9a0, 0x3f5f4a, 0x5b6670);
/** c = own paint (first = the usual one), any = share of cars in other colours, go / park = share in traffic / along the kerb,
    cap = units of cargo, hold = visible cargo [x, y, z, across, along, layers], cam = camera distance, eye = camera height,
    hum = engine pitch, slow = share of the normal traffic speed, pax = seat of a paying passenger [x, y, z, turn] */
export const FLEET = {
  sedan: { name: 'รถเก๋ง', c: [[.007, .014, .05]], any: .5, go: 14, park: 14, cap: 8 },
  hatch: { name: 'แฮทช์แบ็ก', c: [[.62, .36, .01]], any: .5, go: 11, park: 12, cap: 8 },
  wagon: { name: 'สเตชั่นแวกอน', c: [[.005, .055, .035]], any: .4, go: 5, park: 6, cap: 14 },
  mpv: { name: 'รถครอบครัว MPV', c: [[.75, .75, .73]], any: .3, go: 7, park: 7, cap: 16, cam: 7.8 },
  micro: { name: 'รถจิ๋ว', c: [[.78, .17, .14]], any: .35, go: 6, park: 7, cap: 5, cam: 6, hum: 54 },
  supercar: { name: 'ซูเปอร์คาร์', c: [[.5, .008, .01]], any: .2, go: 1.5, park: 1, cap: 2, hum: 58 },
  coupe: { name: 'รถคูเป้', c: [[.008, .018, .115]], any: .3, go: 3, park: 3, cap: 4, hum: 48 },
  roadster: { name: 'โรดสเตอร์', c: [[.004, .05, .02]], any: .25, go: 2, park: 2, cap: 2, hum: 46 },
  muscle: { name: 'มัสเซิลคาร์', c: [[.70, .345, .008]], any: .25, go: 3, park: 3, cap: 6, hum: 34 },
  formula: { name: 'รถฟอร์มูลา', c: [[1, 1, 1]], hum: 84 },
  pickup: { name: 'รถกระบะ', c: [[.46, .075, .010]], any: .5, go: 14, park: 12, cap: 30, hold: [0, .80, -1.25, 2, 3, 3], cam: 7.4 },
  suv: { name: 'รถ SUV', c: [[.008, .034, .095]], any: .45, go: 9, park: 8, cap: 14, cam: 7.4 },
  offroad: { name: 'รถลุย', c: [[.55, .42, .24]], any: .3, go: 3, park: 3, cap: 12, cam: 7.2, hum: 38 },
  van: { name: 'รถตู้ทึบ', c: [[.8, .8, .8]], any: .2, go: 5, park: 4, cap: 40, cam: 8.6, eye: 2.1, hum: 38 },
  camper: { name: 'รถบ้าน', c: [[.16, .38, .22], [.45, .16, .08], [.10, .24, .42]], go: 2, park: 2, cap: 18, cam: 8.2, eye: 1.9 },
  tuktuk: { name: 'ตุ๊กตุ๊ก', c: L(0x1257a5, 0x1257a5, 0x1257a5, 0xc4161c, 0x0b7a4b, 0xe8a21a), go: 8, park: 10, cap: 10, hold: [0, .90, -.74, 2, 1, 3], hum: 62, taxi: 1, pax: [0, .55, -.72, 0] },
  // the player's own tuk-tuk, in the five colours of TUK; the city drives the ones above
  huakob: { name: 'ตุ๊กตุ๊กหัวกบ', c: L(0xf0a500, 0xc8141c, 0x1560b0, 0x0e8a4c, 0xe0558c), cap: 10, hold: [0, .49, -.80, 1, 2, 3], cam: 7, hum: 58, taxi: 1, pax: [.44, .62, -1.0, -Math.PI / 2] },
  songthaew: { name: 'รถสองแถว', c: [[.45, .012, .015]], go: 6, park: 3, cap: 24, hold: [0, .66, -.75, 1, 4, 3], cam: 8, eye: 1.8, taxi: 1, pax: [.50, .78, -1.2, -Math.PI / 2] },
  bus: { name: 'รถเมล์', c: [[.42, .015, .015]], go: 3, cap: 50, cam: 14, eye: 3, hum: 28, slow: .72, big: 1 },
  boxtruck: { name: 'รถตู้ขนของ', c: [[.01, .37, .43]], any: .3, go: 4, cap: 70, cam: 11.5, eye: 2.8, hum: 31, slow: .8, big: 1 },
  towtruck: { name: 'รถยก', c: [[.75, .37, .01]], go: 2, cap: 20, cam: 11.5, eye: 2.8, hum: 31, slow: .8, big: 1 },
  truck: { name: 'รถบรรทุกรื้อถอน', c: [[.75, .37, .01]], go: 2, cap: 60, hold: [0, 1.08, 1.0, 3, 8, 3], cam: 11.5, eye: 2.8, hum: 30, slow: .8, big: 1 },
  police: { name: 'รถตำรวจ', c: [[.08, .01, .012]], cap: 6 },
  motorbike: { name: 'มอเตอร์ไซค์', any: 1, go: 13, park: 14, cap: 4, hold: [0, .86, -.62, 1, 1, 2], cam: 5, hum: 72 },
  boat: { name: 'เรือ', cap: 40, hold: [0, .3, 1.5, 1, 6, 2], cam: 10, hum: 48 },
  tractor: { name: 'แทรกเตอร์', cap: 6, cam: 7.5 }, harvester: { name: 'รถเกี่ยว', cam: 10.5, eye: 2.8 },
};
/** Names of the colours of the player's tuk-tuk, in the order of its paints. */
export const TUK = ['เหลือง', 'แดง', 'น้ำเงิน', 'เขียว', 'ชมพู'];
/** The twenty road vehicles, in the order of the show yard. */
export const SHOW = ['micro', 'hatch', 'sedan', 'wagon', 'mpv', 'coupe', 'roadster', 'muscle', 'supercar', 'formula', 'tuktuk', 'offroad', 'suv', 'pickup', 'camper', 'van', 'songthaew', 'towtruck', 'boxtruck', 'bus'];

const total = { go: 0, park: 0 };
for (const k in FLEET) for (const w in total) total[w] += FLEET[k][w] ?? 0;
/** A kind for u = 0..1, by its share w ('go' or 'park'). */
export const kindOf = (w, u) => { u *= total[w]; for (const k in FLEET) { u -= FLEET[k][w] ?? 0; if (u < 0) return k; } return 'sedan'; };
export const paint = (k, R) => { const f = FLEET[k] ?? {}; return !f.c ? (f.any ? R.pick(ANY) : null) : R() < (f.any ?? 0) ? R.pick(ANY) : R.pick(f.c); };
