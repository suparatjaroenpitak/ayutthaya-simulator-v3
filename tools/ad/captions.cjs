// Captions as pictures with alpha; the browser sets Thai vowels and tone marks in the right place. node tools/ad/captions.cjs OUT_DIR
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const out = process.argv[2], C = { temple: ['ใช้ชีวิตในกรุงเก่า', 'โอเพนเวิลด์อยุธยา 5 × 5 กม.'], farm: ['ทำนา เก็บเกี่ยว', 'ปลูกข้าว ปลูกผลไม้ ขายเอาเงิน'], food: ['ค้าขาย สร้างฐานะ', 'จากลูกหนี้ สู่เจ้าของที่ดิน'], street: ['ขับรถได้ 20 แบบ', 'ตุ๊กตุ๊ก สองแถว ยันรถแข่ง'], room: ['เข้าได้ทุกบ้าน', 'ร้านค้า บ้านไทย ตึกแถว วัด'], boat: ['ล่องเรือรอบเกาะเมือง', 'แม่น้ำเจ้าพระยา–ป่าสัก'], chase: ['หนีตำรวจ สู้แก๊งมืด', 'เนื้อเรื่องเงามืดกรุงเก่า'], boom: ['พังได้ทั้งเมือง', 'ตึกถล่มเป็นชิ้น ๆ ด้วยฟิสิกส์'], end: ['เล่นฟรีบนเว็บ ทั้งมือถือและคอม', 'ayutthaya-simulator-v3.vercel.app'] };
(async () => {
  fs.mkdirSync(out, { recursive: true }); const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 200 } });
  for (const [k, [a, s]] of Object.entries(C)) {
    await p.setContent(`<style>body{margin:0;font-family:Loma;font-weight:700;color:#fdedcb;width:1280px}div{padding:8px 56px;${k === 'end' ? 'text-align:center' : ''}}b{display:block;font-size:${k === 'end' ? 36 : 66}px;line-height:1.35;stroke-linejoin:round;margin-bottom:${k === 'end' ? 0 : 5}px;-webkit-text-stroke:${k === 'end' ? 9 : 16}px #053a25;paint-order:stroke fill;letter-spacing:.3px}span{display:inline-block;background:#d93d1f;border:5px solid #053a25;border-radius:9px;padding:${k === 'end' ? '1px 22px' : '2px 18px'};font-size:${k === 'end' ? 30 : 29}px;line-height:1.45}</style><div><b>${a}</b><span>${s}</span></div>`);
    await p.screenshot({ path: path.join(out, `${k}.png`), omitBackground: true });
  }
  await b.close();
})();
