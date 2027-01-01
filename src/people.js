// Who walks around: the sixteen sculpted people (tools/cast.py), which of them plays which part, and who may wear other colours.
import { lin } from './util.js';

/** What the player can look like, with the name in the menu. The order is part of the online protocol: only add at the end. */
export const CAST = [
  ['rider', 'หนุ่มส่งของ'], ['mechanic', 'ช่างสาว'], ['auntie', 'แม่ค้า'], ['farmer', 'ลุงชาวนา'], ['islander', 'หนุ่มชาวเกาะ'], ['scout', 'นักเดินป่า'], ['biker', 'สาวนักบิด'], ['boss', 'เสี่ย'],
  ['bruiser', 'นักเลง'], ['runner', 'สาวนักวิ่ง'], ['ranger', 'เจ้าหน้าที่ป่า'], ['medic', 'หมออาสา'], ['diver', 'นักดำน้ำ'], ['climber', 'สาวนักปีนเขา'], ['grandma', 'คุณยาย'],
];
const PART = {                                                       // the parts of the story and of the crowd, often played by several
  man: ['rider', 'islander', 'rider', 'diver', 'scout'], man_cap: ['rider', 'farmer', 'islander', 'ranger'], woman: ['mechanic', 'climber', 'runner', 'medic', 'biker'], woman_skirt: ['auntie', 'auntie', 'grandma', 'medic'],
  vendor: ['auntie', 'auntie', 'grandma'], driver: ['rider', 'islander', 'mechanic', 'medic', 'auntie', 'farmer'], thug: ['bruiser', 'scout', 'bruiser', 'biker', 'runner'],
};
export const ONE = [1, 1, 1];                                        // the colours of the picture
/** The person for a part: a fixed one, or one of several. */
export const cast = (k, r = Math.random) => { const L = PART[k]; return L ? L[Math.floor(r() * L.length)] : k; };

const CLOTH = [0x7d8f9c, 0x35658c, 0x9c3a34, 0xb08a3a, 0x4a7a58, 0x33383f, 0xb9788c, 0x6a5480, 0xb9b3a4, 0xb9683a].map(lin), LEGS = [0x2f3338, 0x38465c, 0x6b5a44, 0x4c5156, 0x3b4a3c].map(lin), TONE = [1, 1, .93, .86, .78];
const PLAIN = { rider: 2, mechanic: 3, islander: 3, auntie: 1, farmer: 3, medic: 3, climber: 2, runner: 3, scout: 1, diver: 1, grandma: 1, ranger: 0 };      // bit 1: shirt, bit 2: trousers may have another colour
/** Nobody in a crowd looks like the next one: other clothes, other skin. */
export function vary(p, r = Math.random) {
  const b = PLAIN[p.kind] ?? 0, of = (L) => L[Math.floor(r() * L.length)], t = of(TONE);
  p.shirt = b & 1 && r() < .7 ? of(CLOTH) : ONE; p.pants = b & 2 && r() < .6 ? of(LEGS) : ONE; p.skin = [t, t * .98, t * .96]; p.hair = ONE;
  return p;
}
