// ตัวขยับ Avatar (ขั้นที่ 2 · PROJECT.md หัวข้อ 9 ต่อ 21–30) ใช้ร่วมกัน 3 ที่: composition ที่เรนเดอร์, ตัวอย่างในหน้าเว็บ, ตัวตั้งโครงในคลัง
// สคริปต์ธรรมดา (ไม่ใช่ module) ตั้งค่า globalThis.AvatarRT · Node import ได้เพื่อทดสอบฟังก์ชันที่ไม่ใช้ DOM
// วิธี 2+3 ที่ผู้ใช้เลือก: ดัดภาพทั้งแผ่นด้วยตาข่ายสามเหลี่ยม (WebGL) + ตัดแขนที่โบกเป็นชิ้นแยก + ปากที่ระบบวาด (รูปปากปิด) หรือยืดปาก (รูปปากเปิด)
// ทุกอย่างคำนวณจากเวลา t จึง seek ไปมาได้ (HyperFrames เรนเดอร์ทีละเฟรม) · ค่าคงที่มาจากคลิปทดลอง avatar-proto ที่ผ่าน QA แล้ว
(function (G) {
  'use strict';
  const TAU = Math.PI * 2, D2R = Math.PI / 180;
  const RATE = 50; // ความดังเสียง 50 ค่า/วินาที (ทุก 20 ms)
  const clamp01 = (x) => Math.min(1, Math.max(0, x));
  const smooth = (e0, e1, x) => { const t = clamp01((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t); };
  const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const isNum = (n) => typeof n === 'number' && Number.isFinite(n);

  // ---------- ข้อมูลโครง ----------
  const JOINTS = ['neck', 'shL', 'shR', 'elL', 'elR', 'wrL', 'wrR', 'hip', 'ftL', 'ftR', 'mouthL', 'mouthR'];
  // จุดตา (ต่อ 100): ไม่บังคับ · โครงเก่าไม่มี = ระบบหาตาเองตอน prepare (เดาจากมุมปาก+ความสูงหัว แล้วหาตาจริงจากพิกเซล)
  const EYES = ['eyeL', 'eyeR'];
  const JOINT_NAMES = { neck: 'คอ', shL: 'ไหล่ซ้าย', shR: 'ไหล่ขวา', elL: 'ข้อศอกซ้าย', elR: 'ข้อศอกขวา', wrL: 'ข้อมือซ้าย', wrR: 'ข้อมือขวา', hip: 'สะโพก', ftL: 'เท้าซ้าย', ftR: 'เท้าขวา', mouthL: 'มุมปากซ้าย', mouthR: 'มุมปากขวา', eyeL: 'ตาซ้าย', eyeR: 'ตาขวา' };
  const MOUTHS = { closed: 'ปากปิด (ระบบวาดปากตอนพูด)', open: 'ปากเปิดอยู่แล้ว (ระบบปิดปากเดิม หรือยืด-หดปากเดิม)', none: 'ไม่ขยับปาก' };
  const ARMS = { subtle: 'ขยับเบา', wave: 'โบกมือ', sway: 'มือแกว่งเบา', none: 'ไม่ขยับ' };
  // ตัวนิ่งแบบอนิเมะทีวี (ผู้ใช้เลือก ต่อ 100 · design/avatar-proto/breathe-research.md + nod-research.md รอบ 2): หายใจ/พยักหน้า/ถ่ายน้ำหนัก/ข้อศอก ไม่ขยับแล้ว
  // คีย์เก่ายังอยู่ให้โครงเก่าอ่านได้ไม่พัง แต่หน้าคลังแสดงเฉพาะ MOTIONS_UI
  const MOTIONS = { breathe: 'หายใจ / ไหล่ยก', nod: 'พยักหน้าตามเสียง', mouth: 'ปากตามเสียง', sway: 'ถ่ายน้ำหนัก', elbow: 'ข้อศอก / แขน', blink: 'กะพริบตา' };
  const MOTIONS_UI = ['mouth', 'blink'];

  // ตรวจและทำความสะอาดโครงที่ส่งมา (ใช้ทั้ง server และหน้าเว็บ) · คืน null ถ้าใช้ไม่ได้
  const AMP_MAX = 8; // Skill วิดีโอ: มือขยับชัดขึ้น (ต่อ 143 ผู้ใช้ผ่าน แรง 3 / โบก 1.5) · แอปชงกาแฟเดิม = 2
  const SWAY_DEG = 2.5; // มือแกว่งเบา: องศาสูงสุดที่ความแรง 100% (ต่อ 101)
  function cleanRig(r) {
    if (!r || typeof r !== 'object' || !r.joints || typeof r.joints !== 'object') return null;
    const joints = {};
    for (const k of JOINTS) {
      const p = r.joints[k];
      if (!Array.isArray(p) || !isNum(p[0]) || !isNum(p[1])) return null;
      joints[k] = [Math.round(clamp01(p[0]) * 10000) / 10000, Math.round(clamp01(p[1]) * 10000) / 10000];
    }
    // จุดตา: ต้องมาครบคู่และเป็นตัวเลข ไม่งั้นทิ้งทั้งคู่ (ระบบหาเอง) · ไม่ทำให้โครงทั้งอันใช้ไม่ได้
    if (EYES.every((k) => Array.isArray(r.joints[k]) && isNum(r.joints[k][0]) && isNum(r.joints[k][1])))
      for (const k of EYES) joints[k] = [Math.round(clamp01(r.joints[k][0]) * 10000) / 10000, Math.round(clamp01(r.joints[k][1]) * 10000) / 10000];
    const lasso = {};
    for (const s of ['L', 'R']) {
      const pts = Array.isArray(r.lasso?.[s]) ? r.lasso[s].filter((p) => Array.isArray(p) && isNum(p[0]) && isNum(p[1])).slice(0, 80) : [];
      lasso[s] = pts.length >= 3 ? pts.map((p) => [Math.round(clamp01(p[0]) * 10000) / 10000, Math.round(clamp01(p[1]) * 10000) / 10000]) : null;
    }
    const arms = {};
    for (const s of ['L', 'R']) { const a = r.arms?.[s]; arms[s] = ARMS[a] ? a : 'subtle'; if ((arms[s] === 'wave' || arms[s] === 'sway') && !lasso[s]) arms[s] = 'subtle'; }
    const motion = {};
    for (const k of Object.keys(MOTIONS)) motion[k] = r.motion?.[k] !== false;
    const rest = isNum(r.rest) ? Math.min(1, Math.max(0.3, r.rest)) : 0.6;
    // ความแรงการขยับ: ผู้ใช้ลากละเอียด 0–200% ทีละ 5% (1 = ปกติ · PROJECT.md ต่อ 32) · โครงเก่าเก็บ strength 0/1/2 = เบา/ปกติ/มาก
    const amp = isNum(r.amp) ? Math.round(Math.min(AMP_MAX, Math.max(0, r.amp)) * 20) / 20 : ([0.5, 1, 1.6][r.strength] ?? 1);
    return { v: 1, joints, mouth: MOUTHS[r.mouth] ? r.mouth : 'closed', rest: Math.round(rest * 100) / 100, arms, lasso, motion, amp };
  }

  // ---------- เดาจุดข้อต่อจากความโปร่งใสของรูป (ระบบเดา ผู้ใช้ลากแก้) ----------
  // สัดส่วนอิงตัวละคร SD ที่ผู้ใช้ทำจาก ChatGPT (หัวโต) · เป็นข้อสันนิษฐาน ผู้ใช้ต้องตรวจในขั้น 1 เสมอ
  function guess(img) {
    const { data, width: W, height: H } = img;
    const A = (x, y) => data[(y * W + x) * 4 + 3] > 24;
    const L = new Int32Array(H).fill(-1), R = new Int32Array(H).fill(-1);
    let top = -1, bottom = -1;
    for (let y = 0; y < H; y++) {
      let l = -1, r = -1;
      for (let x = 0; x < W; x++) if (A(x, y)) { if (l < 0) l = x; r = x; }
      L[y] = l; R[y] = r;
      if (l >= 0) { if (top < 0) top = y; bottom = y; }
    }
    if (top < 0) throw new Error('รูปนี้ไม่มีส่วนทึบ (โปร่งใสทั้งรูป)');
    const Hc = bottom - top + 1;
    const width = (y) => (L[y] < 0 ? 0 : R[y] - L[y]);
    const avgW = (y) => { let s = 0, n = 0; for (let k = -3; k <= 3; k++) { const yy = Math.min(bottom, Math.max(top, y + k)); s += width(yy); n++; } return s / n; };
    // คอ = แถวที่แคบที่สุดระหว่างหัวกับไหล่
    let neckY = top + Math.round(Hc * 0.35), best = 1e9;
    for (let y = top + Math.round(Hc * 0.18); y < top + Math.round(Hc * 0.62); y++) { const w = avgW(y); if (w > 0 && w < best) { best = w; neckY = y; } }
    const headH = Math.max(20, neckY - top);
    // ครึ่งตัว = ลำตัวใต้คอสั้นกว่า ~1.5 เท่าของหัว (ตัว SD เต็มตัว ≈ 2 เท่า) · ดูแค่ชนขอบล่างไม่ได้ เพราะรองเท้าของรูปเต็มตัวก็ชนขอบ
    const half = (bottom - neckY) / headH < 1.5;
    let hx = 0, hn = 0;
    for (let y = top + Math.round(headH * 0.3); y < neckY; y++) if (L[y] >= 0) { hx += (L[y] + R[y]) / 2; hn++; }
    const cx = hn ? hx / hn : W / 2;
    const feetY = half ? Math.round(H * 0.975) : bottom - Math.round(Hc * 0.03); // ครึ่งตัว: วางไว้ที่ขอบล่าง (ใช้เป็นจุดหมุนโยกตัว)
    const hipY = half ? Math.min(H - 2, neckY + Math.round((bottom - neckY) * 0.8)) : neckY + Math.round((feetY - neckY) * 0.45);
    const row = (y) => { y = Math.min(bottom, Math.max(top, Math.round(y))); return L[y] < 0 ? [cx - 10, cx + 10] : [L[y], R[y]]; };
    const shY = neckY + Math.round(headH * 0.12);
    const [sl, sr] = row(shY + headH * 0.1);
    const elY = shY + (hipY - shY) * 0.48, [el, er] = row(elY);
    const wrY = shY + (hipY - shY) * 0.92, [wl, wr] = row(wrY);
    let fl = cx - headH * 0.25, fr = cx + headH * 0.25;
    if (!half) { const [a, b] = row(feetY); fl = a + (b - a) * 0.25; fr = b - (b - a) * 0.25; }
    const mouthY = neckY - headH * 0.17, mh = headH * 0.08;
    // ปากเปิดไหม: นับพิกเซลสีส้มแดง (ในปาก) รอบตำแหน่งปากที่เดา · เป็นการเดา ผู้ใช้เลือกเองได้ในขั้น 1
    let red = 0, tot = 0;
    for (let y = Math.round(mouthY - mh * 1.2); y <= Math.round(mouthY + mh * 1.6); y++) for (let x = Math.round(cx - mh * 1.6); x <= Math.round(cx + mh * 1.6); x++) {
      if (x < 0 || y < 0 || x >= W || y >= H) continue;
      const i = (y * W + x) * 4; tot++;
      if (data[i + 3] > 200 && data[i] > 140 && data[i] - data[i + 1] > 72) red++; // ในปาก (ส้มแดง) ต่างจากผิว/แก้มที่แดงน้อยกว่า
    }
    const mouth = tot && red / tot > 0.12 ? 'open' : 'closed';
    const P = (x, y) => [Math.round((x / W) * 10000) / 10000, Math.round((y / H) * 10000) / 10000];
    // ตา: เดาจากสัดส่วนก่อน แล้วหาตาจริงจากพิกเซลรอบจุด (เจอ = วางกลางตาจริง)
    const es = eyeSeeds([cx - mh, mouthY], [cx + mh, mouthY], headH);
    const fe = findEyes(data, W, H, { L: es[0], R: es[1], hh: headH });
    const eL = fe ? fe.eyes[0].c : es[0], eR = fe ? fe.eyes[1].c : es[1];
    return {
      half, top: top / H, mouth,
      joints: {
        neck: P(cx, neckY), shL: P(sl + (sr - sl) * 0.15, shY), shR: P(sr - (sr - sl) * 0.15, shY),
        elL: P(el + (er - el) * 0.06, elY), elR: P(er - (er - el) * 0.06, elY),
        wrL: P(wl + (wr - wl) * 0.12, wrY), wrR: P(wr - (wr - wl) * 0.12, wrY),
        hip: P(cx, hipY), ftL: P(fl, feetY), ftR: P(fr, feetY),
        mouthL: P(cx - mh, mouthY), mouthR: P(cx + mh, mouthY),
        eyeL: P(...eL), eyeR: P(...eR),
      },
    };
  }

  // วงแขนอัตโนมัติจากไหล่-ข้อศอก-ข้อมือ (ผู้ใช้วาดใหม่ได้) · หน่วย 0..1
  function autoLasso(j, side, aspect) {
    const sh = j['sh' + side], el = j['el' + side], wr = j['wr' + side];
    const pts = [sh, el, wr];
    const rx = 0.05, ry = 0.05 * aspect; // ความกว้างแขนโดยประมาณ (ข้อสันนิษฐาน)
    const out = [], back = [];
    for (let i = 0; i < pts.length; i++) {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
      let nx = -(b[1] - a[1]), ny = b[0] - a[0]; const n = Math.hypot(nx, ny) || 1; nx /= n; ny /= n;
      out.push([pts[i][0] + nx * rx, pts[i][1] + ny * ry]); back.unshift([pts[i][0] - nx * rx, pts[i][1] - ny * ry]);
    }
    const tip = [wr[0] + (wr[0] - el[0]) * 0.35, wr[1] + (wr[1] - el[1]) * 0.35];
    return [...out, tip, ...back].map((p) => [clamp01(p[0]), clamp01(p[1])]);
  }

  // ---------- เสียง: ความดังจากไฟล์เสียงพากย์จริง ----------
  // samples = Int16Array (mono) · คืน array 0..1 ทุก 20 ms (ปรับระดับตามเสียงของไฟล์นั้น: พื้นเสียงรบกวน = 0, ช่วงดัง = 1)
  function envelope(samples, sampleRate) {
    const hop = Math.max(1, Math.round(sampleRate / RATE)), n = Math.ceil(samples.length / hop);
    const rms = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      let s = 0, c = 0;
      for (let k = Math.max(0, i * hop - (hop >> 1)); k < Math.min(samples.length, i * hop + hop + (hop >> 1)); k++) { const v = samples[k] / 32768; s += v * v; c++; }
      rms[i] = c ? Math.sqrt(s / c) : 0;
    }
    const sorted = Array.from(rms).sort((a, b) => a - b);
    const q = (p) => sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))] ?? 0;
    const floor = Math.max(0.004, q(0.2) * 1.3), peak = Math.max(floor * 2, q(0.95));
    return Array.from(rms, (v) => Math.round(clamp01((v - floor) / (peak - floor)) * 100) / 100);
  }

  // สัญญาณที่ใช้ขยับ: talk (หัวพยักตามพยางค์), mouth (ปาก เร็วกว่า), phrase (กำลังพูดอยู่ไหม ค่อย ๆ เข้า/ออก)
  function signals(env, speed) {
    const e = Array.isArray(env) ? env : [];
    const n = e.length, sp = speed > 0 ? speed : 1;
    const at = (i) => (i >= 0 && i < n ? e[i] : 0);
    const talk = new Float32Array(n), mouth = new Float32Array(n), gate = new Float32Array(n), phrase = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      talk[i] = (at(i) + at(i - 1) + at(i - 2) + at(i - 3)) / 4;
      let m = 0; for (let k = -12; k <= 12; k++) m = Math.max(m, at(i + k));
      gate[i] = m > 0.15 ? 1 : 0;
    }
    for (let i = 0; i < n; i++) { let s = 0; for (let k = -10; k <= 10; k++) s += i + k >= 0 && i + k < n ? gate[i + k] : 0; phrase[i] = smooth(0, 1, s / 21); }
    // ปากแบบอนิเมะ 3 รูป (口パク · ผู้ใช้เลือก ต่อ 99 · design/avatar-proto/mouth-research.md): ปิด / ครึ่ง / เปิด ค้างรูปละ MOUTH_HOLD วิ ปัดเป็นเฟรมเสียง (6 × 1/50 = 0.12 วิ ≈ 3 เฟรมที่ 24 ภาพ/วิ · ที่ 30 ภาพ/วิ ค้าง 3–4 ภาพ)
    // เลือกรูปจากเสียงดังสุดในช่วงค้างถัดไป (ปากนำเสียงเล็กน้อย) · เริ่มด้วยครึ่ง · เปิดซ้ำ = สลับไปครึ่ง · ครึ่งซ้ำ = แทรกปิด · จบประโยค ครึ่ง → ปิด · เงียบทั้งช่วง = ปิด
    const hold = Math.max(1, Math.round(MOUTH_HOLD * RATE));
    let cur = 0;
    for (let i = 0; i < n; i += hold) {
      let pk = 0; for (let k = 1; k <= hold; k++) pk = Math.max(pk, at(i + k));
      const want = pk > MOUTH_OPEN ? 2 : pk > MOUTH_HALF ? 1 : 0;
      let nx = want;
      if (want === 2 && cur !== 1) nx = 1; // ปิด→เปิด ผ่านครึ่ง · เปิด→เปิด สลับครึ่ง
      if (want === 0 && cur === 2) nx = 1; // เปิด→ปิด ผ่านครึ่ง
      if (want === 1 && cur === 1) nx = 0; // ครึ่งซ้ำ = แทรกปิด (ไม่ค้างปากครึ่งนาน ๆ · "อย่าตัดปากปิดทิ้ง")
      cur = nx;
      for (let k = i; k < Math.min(n, i + hold); k++) mouth[k] = MOUTH_LV[cur];
    }
    const pick = (arr, f) => { const i = Math.floor(f), w = f - i; const a = i >= 0 && i < n ? arr[i] : 0, b = i + 1 >= 0 && i + 1 < n ? arr[i + 1] : 0; return a + (b - a) * w; };
    // tl = วินาทีนับจากต้นฉาก · เสียงเร่ง/ชะลอตาม speed ของฉาก
    const step = (arr, f) => { const i = Math.floor(f + 1e-6); // กันเศษทศนิยม (10.2×50 = 509.999…) · QA ต่อ 99
      return i >= 0 && i < n ? arr[i] : 0; }; // รูปปากค้าง ไม่ไล่ค่า
    return (tl) => { const f = tl * sp * RATE; return { talk: pick(talk, f), mouth: step(mouth, f), phrase: pick(phrase, f) }; };
  }
  const SILENT = () => ({ talk: 0, mouth: 0, phrase: 0 });
  const MOUTH_HOLD = 0.125, MOUTH_HALF = 0.15, MOUTH_OPEN = 0.5, MOUTH_LV = [0, 0.45, 1];

  // เสียงตัวอย่างสำหรับดูโครงในคลัง (พูด 2 ท่อน) · ไม่ใช่เสียงจริง
  function sampleEnv(sec) {
    const out = [];
    for (let i = 0; i < Math.round(sec * RATE); i++) {
      const t = i / RATE;
      const k = smooth(0.3, 0.4, t) * (1 - smooth(2.5, 2.6, t)) + smooth(3.1, 3.2, t) * (1 - smooth(5.5, 5.6, t));
      out.push(Math.round(k * clamp01(0.5 + 0.5 * Math.sin(t * TAU * 4.3) * (0.6 + 0.4 * Math.sin(t * TAU * 1.1 + 1))) * 100) / 100);
    }
    return out;
  }

  // ---------- กระดูก ----------
  // สร้างกระดูกจากจุดข้อต่อ · หน่วยพิกเซลของรูป · ระยะทั้งหมดเทียบกับความสูงหัว hh (คอ − ยอดหัว)
  // ค่าคงที่แปลงจาก rig01 ของคลิปทดลอง (หัวสูง ≈ 405 px) ด้วยสัดส่วน จึงใช้กับรูปขนาดอื่นได้
  function buildRig(rig, W, H, topY) {
    const r = rig ? cleanRig(rig) : null;
    // ยังไม่ตั้งโครง: นิ่ง (ตัวนิ่งแบบอนิเมะทีวี · ผู้ใช้เลือก ต่อ 100 · เดิมหายใจ) · ไม่กะพริบ เพราะยังไม่รู้ตำแหน่งหน้า
    if (!r) return { cell: Math.max(10, Math.round(Math.max(W, H) / 70)), bones: [], body: 0, waves: [], mouth: null, eyes: null, foot: H };
    const J = (k) => [r.joints[k][0] * W, r.joints[k][1] * H];
    const neck = J('neck'), ftL = J('ftL'), ftR = J('ftR');
    const hh = Math.max(30, neck[1] - (isNum(topY) ? topY : 0));
    const amp = r.amp, on = r.motion;
    const bones = [];
    // ขากรรไกร (รูปปากเปิด): ยืด/หดปากเดิมตามเสียง ขอบบนอยู่กับที่
    // มุมปากวางสลับฝั่ง = สลับให้ซ้ายอยู่ซ้ายของจอ (ปากระบบไม่กลับหัว · QA ต่อ 99)
    let mL = J('mouthL'), mR = J('mouthR'); if (mR[0] < mL[0]) [mL, mR] = [mR, mL];
    const mw = Math.max(8, dist(mL, mR)), mc = [(mL[0] + mR[0]) / 2, (mL[1] + mR[1]) / 2];
    if (r.mouth === 'open' && on.mouth && r.rest >= 1) {
      const x0 = Math.min(mL[0], mR[0]), x1 = Math.max(mL[0], mR[0]), top = mc[1] - 0.3 * mw, bot = mc[1] + 0.7 * mw, rest = r.rest;
      bones.push({ c: [mc[0], top + 0.07 * mw], w: (x, y) => smooth(x0 - 0.55 * mw, x0 + 0.02 * mw, x) * smooth(x1 + 0.55 * mw, x1 - 0.02 * mw, x) * smooth(top - 0.27 * mw, top, y) * smooth(bot, bot - 0.2 * mw, y),
        T: (t, s) => ({ sy: rest + s.phrase * (0.55 + 0.6 * s.mouth - rest) }) });
    }
    // ตัวนิ่งแบบอนิเมะทีวี (ผู้ใช้เลือก ต่อ 100): ไม่มีกระดูกหัว (พยัก/เอียง) ไหล่ยก อกขยาย ถ่ายน้ำหนัก ข้อศอกกาง แล้ว · motion.breathe/nod/sway/elbow ในโครงเก่าไม่มีผล
    const body = bones.length; // ไม่มีกระดูกลำตัวแล้ว (ชิ้นแขนที่ตัดขยับเองอย่างเดียว)
    // แขนที่โบก: ชิ้นแยก งอจากปากแขนเสื้อ (น้ำหนัก 0 ที่ข้อศอก → 1 ที่ข้อมือ)
    const waves = [];
    for (const side of ['L', 'R']) {
      if ((r.arms[side] !== 'wave' && r.arms[side] !== 'sway') || !r.lasso[side]) continue;
      const el = J('el' + side), wr = J('wr' + side), len = Math.max(10, dist(el, wr)), dx = (wr[0] - el[0]) / len, dy = (wr[1] - el[1]) / len;
      const poly = r.lasso[side].map((p) => [p[0] * W, p[1] * H]);
      // มือแกว่งเบา (ผู้ใช้เลือก ต่อ 101 · design/avatar-proto/hand-research.md): ตัดชิ้นแขนแกว่งช้า ๆ ตลอด ตัวนิ่ง (แบบอนิเมะทีวี "แยกชิ้นแขน")
      // 2 คลื่นรอบไม่ลงตัว 3.2345/5.5345 วิ (หลัก Live2D docs.live2d.com breath) · สูงสุด 2.5° × ความแรง (ข้อสันนิษฐาน ไม่มีแหล่งตัวเลข) · ลื่นทุกเฟรม (ผู้ใช้เลือก)
      const ph = side === 'L' ? 0 : 1.7;
      const SP = (typeof globalThis !== 'undefined' && globalThis.AV_SWAY_SPEED) || 1; // Skill วิดีโอ: แกว่งเร็ว 2 เท่า (ผู้ใช้ผ่าน ต่อ 143)
      const sway = (t) => SWAY_DEG * amp * (0.65 * Math.sin(t * SP * TAU / 3.2345 + ph) + 0.35 * Math.sin(t * SP * TAU / 5.5345 + 2 * ph));
      const wave = r.arms[side] === 'sway' ? sway : (t, s, dur) => { const D = dur > 1 ? dur : 6; const kk = smooth(0.2, 0.6, t) * (1 - smooth(Math.min(3, D - 0.6), Math.min(3.4, D - 0.2), t)); const sn = Math.sin(t * TAU * 1.7); return amp * (sn > 0 ? 8 : 10) * sn * kk + 1.5 * Math.sin(t * TAU * 0.4); };
      waves.push({ side, poly, sway: r.arms[side] === 'sway', bones: [{ c: el, w: (x, y) => smooth(0, 0.6 * len, (x - el[0]) * dx + (y - el[1]) * dy), T: (t, s, dur) => ({ a: wave(t, s, dur) }) }, ...bones.slice(body)] });
    }
    // ปากที่ระบบวาด (รูปปากปิด) · รูปปากเปิดที่ตั้ง "ปากตอนเงียบ" ไม่ใช่ปากเดิม = ปิดปากเดิมด้วยสีผิวแล้ววาดปากใหม่ (cover · หาขอบปากจริงตอน prepare · ผู้ใช้สั่ง ต่อ 99)
    let mouth = null;
    if (r.mouth === 'closed' && on.mouth) {
      const ang = Math.atan2(mR[1] - mL[1], mR[0] - mL[0]);
      mouth = { L: mL, R: mR, f: mw / 65, skinAt: [mc[0] - Math.sin(ang) * 0.4 * mw, mc[1] + Math.cos(ang) * 0.4 * mw] };
    } else if (r.mouth === 'open' && on.mouth && r.rest < 1) {
      mouth = { L: mL, R: mR, f: mw / 65, skinAt: [mc[0], mc[1] + 0.4 * mw], seek: { c: mc, mw } };
    }
    // ตา (ต่อ 100): จุดเริ่มค้นหา = จุดตาที่ตั้ง (ถ้ามี) หรือเดาจากมุมปาก · หาขอบเขตตาจริงตอน prepare (findEyes) · หาไม่เจอ = ไม่กะพริบ
    const eyes = on.blink ? { seeds: r.joints.eyeL ? [J('eyeL'), J('eyeR')] : eyeSeeds(mL, mR, hh), hh, set: !!r.joints.eyeL } : null;
    const fy = Math.max(ftL[1], ftR[1]);
    return { cell: Math.max(10, Math.round(Math.max(W, H) / 72)), bones, body, waves, mouth, eyes, foot: fy >= H * 0.97 ? H : fy }; // foot = ระดับจุดหมุนท่าหัน (ครึ่งตัว = ขอบล่างรูป)
  }

  // ---------- ท่าหัน (ต่อ 99 A2 · ผู้ใช้เลือก "ตั้งทิศหน้ารายฉาก") ----------
  // หันหน้าไปอีกด้าน = บีบแนวนอน 1 → 0.1 → −1 (กลับด้าน) + เฉือน/เอียงนำไปทางที่หันเล็กน้อย + ย่อตัวลงนิด ๆ กลางท่า (เท้าอยู่ที่พื้น)
  // ทำหลังดัดกระดูก (ครอบทั้งตัว ปากที่วาด และแขนที่ตัด) · จุดหมุน = กลางส่วนทึบของรูป (px) ระดับเท้า ตัวละครจึงไม่เลื่อนที่และกล่องหลบไม่เปลี่ยน
  // turn = { from: 0|1 (1 = เริ่มแบบกลับด้าน), turns: [{ at (วินาที), dur }], px: 0..1 } · ทุกอย่างคิดจากเวลา t (seek ได้) · ต้นแบบ design/avatar-proto/a2/turn
  const TURN_MIN = 0.1, TURN_DUR = 0.8, TURN_FAST = 0.15;
  const ease5 = (x) => { x = clamp01(x); return x * x * x * (x * (x * 6 - 15) + 10); };
  function cleanTurn(c) {
    if (!c || typeof c !== 'object') return null;
    const from = c.from === 1 || c.from === true ? 1 : 0;
    const turns = (Array.isArray(c.turns) ? c.turns : []).map((x) => ({ at: Number(x?.at), dur: isNum(x?.dur) ? Math.min(3, Math.max(TURN_FAST, x.dur)) : TURN_DUR }))
      .filter((x) => isNum(x.at)).sort((a, b) => a.at - b.at).slice(0, 60);
    // ฉากสั้นกว่าเวลาหัน (QA ต่อ 99): หันเร็วขึ้นให้เสร็จก่อนการหันครั้งถัดไป/ท้ายช่วง (end) แทนการเลื่อนเวลา ทิศจึงตรงฉากเสมอ · ไม่ให้ซ้อนกัน
    const end = isNum(c.end) ? c.end : Infinity;
    for (let i = 0; i < turns.length; i++) {
      const lim = (i + 1 < turns.length ? turns[i + 1].at : end) - turns[i].at;
      if (lim < turns[i].dur) turns[i].dur = Math.max(TURN_FAST, lim);
      if (i + 1 < turns.length) turns[i + 1].at = Math.max(turns[i + 1].at, turns[i].at + turns[i].dur);
    }
    if (!from && !turns.length) return null;
    return { from, turns, px: isNum(c.px) ? clamp01(c.px) : 0.5 };
  }
  // สถานะที่เวลา t: sx (<0 = กลับด้าน), sy, kx (เฉือน), a (องศา)
  function turnState(cfg, t) {
    let f = cfg.from, lean = 0;
    for (const x of cfg.turns) {
      const p = ease5((t - x.at) / x.dur); if (p <= 0) break;
      const sg = f < 0.5 ? 1 : -1; f += sg * p; lean += sg * Math.sin(Math.PI * p);
    }
    const th = Math.PI * f, edge = Math.abs(Math.sin(th));
    return { sx: (f < 0.5 ? 1 : -1) * Math.max(TURN_MIN, Math.abs(Math.cos(th))), sy: 1 - 0.035 * edge, kx: 0.09 * lean, a: lean ? -1.2 * lean : 0 };
  }
  function turnMap(p, st, c) {
    const a = st.a * D2R, lx = (p[0] - c[0]) * st.sx + st.kx * (p[1] - c[1]), ly = (p[1] - c[1]) * st.sy;
    return [c[0] + lx * Math.cos(a) - ly * Math.sin(a), c[1] + lx * Math.sin(a) + ly * Math.cos(a)];
  }

  // ---------- ดัดจุด ----------
  function frameT(bones, t, s, dur) { return bones.map((b) => b.T(t, s, dur)); }
  function apply(p, bones, Ts) {
    let x = p[0], y = p[1];
    for (let i = 0; i < bones.length; i++) {
      const b = bones[i], w = b.w(x, y); if (w <= 0) continue;
      const T = Ts[i], a = (T.a || 0) * D2R, sx = T.sx ?? 1, sy = T.sy ?? 1;
      const lx = (x - b.c[0]) * sx, ly = (y - b.c[1]) * sy;
      const qx = b.c[0] + lx * Math.cos(a) - ly * Math.sin(a) + (T.dx || 0), qy = b.c[1] + lx * Math.sin(a) + ly * Math.cos(a) + (T.dy || 0);
      x += (qx - x) * w; y += (qy - y) * w;
    }
    return [x, y];
  }

  // ---------- WebGL ----------
  function makeGL(canvas) {
    const gl = canvas.getContext('webgl', { premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: true, alpha: true });
    if (!gl) return null;
    const sh = (type, src) => { const o = gl.createShader(type); gl.shaderSource(o, src); gl.compileShader(o); return o; };
    const pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, 'attribute vec2 p;attribute vec2 u;uniform vec2 r;varying vec2 v;void main(){v=u;vec2 c=p/r*2.0-1.0;gl_Position=vec4(c.x,-c.y,0,1);}'));
    gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 v;uniform sampler2D t;uniform float al;void main(){gl_FragColor=texture2D(t,v)*al;}'));
    gl.linkProgram(pr); gl.useProgram(pr);
    const ur = gl.getUniformLocation(pr, 'r'), ua = gl.getUniformLocation(pr, 'al');
    gl.uniform1f(ua, 1);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    const pb = gl.createBuffer(), ub = gl.createBuffer(), lp = gl.getAttribLocation(pr, 'p'), lu = gl.getAttribLocation(pr, 'u');
    gl.enableVertexAttribArray(lp); gl.enableVertexAttribArray(lu);
    return {
      gl,
      clear() { gl.disable(gl.SCISSOR_TEST); gl.viewport(0, 0, canvas.width, canvas.height); gl.uniform2f(ur, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); },
      // ความทึบ (0–1) และกรอบตัด {x,y,w,h} พิกัดบนจอ (null = ไม่ตัด) · ใช้ตอนเปลี่ยนฉาก
      look(alpha, clip) {
        gl.uniform1f(ua, alpha);
        if (clip) { gl.enable(gl.SCISSOR_TEST); gl.scissor(Math.round(clip.x), Math.round(canvas.height - clip.y - clip.h), Math.max(0, Math.round(clip.w)), Math.max(0, Math.round(clip.h))); } else gl.disable(gl.SCISSOR_TEST);
      },
      tex(src) {
        const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        return t;
      },
      draw(t, M, U) {
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.bindBuffer(gl.ARRAY_BUFFER, pb); gl.bufferData(gl.ARRAY_BUFFER, M, gl.DYNAMIC_DRAW); gl.vertexAttribPointer(lp, 2, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, ub); gl.bufferData(gl.ARRAY_BUFFER, U, gl.STATIC_DRAW); gl.vertexAttribPointer(lu, 2, gl.FLOAT, false, 0, 0);
        gl.drawArrays(gl.TRIANGLES, 0, U.length / 2);
      },
    };
  }
  const canvasOf = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  const polyPath = (g, pts) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); };
  // ตาข่ายเฉพาะช่องที่มีพิกเซลทึบ · สร้างครั้งเดียว ใช้ array เดิมทุกเฟรม
  function buildMesh(alpha, W, H, cell) {
    const nx = Math.ceil(W / cell), ny = Math.ceil(H / cell), cells = [];
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      let hit = false;
      for (let y = Math.max(0, j * cell - 2); y < Math.min(H, (j + 1) * cell + 2) && !hit; y += 2)
        for (let x = Math.max(0, i * cell - 2); x < Math.min(W, (i + 1) * cell + 2); x += 2) if (alpha[(y * W + x) * 4 + 3] > 0) { hit = true; break; }
      if (hit) cells.push(i, j);
    }
    const vx = [], vy = [];
    for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) { vx.push(Math.min(i * cell, W)); vy.push(Math.min(j * cell, H)); }
    const tris = (cells.length / 2) * 6, U = new Float32Array(tris * 2), P = new Float32Array(tris * 2), I = new Uint32Array(tris);
    let k = 0;
    for (let n = 0; n < cells.length; n += 2) {
      const i = cells[n], j = cells[n + 1], A = j * (nx + 1) + i, B = A + 1, C = A + nx + 1, D = C + 1;
      for (const v of [A, B, D, A, D, C]) { I[k] = v; U[k * 2] = vx[v] / W; U[k * 2 + 1] = vy[v] / H; k++; }
    }
    return { vx, vy, I, U, P, out: new Float32Array(vx.length * 2) };
  }

  // ---------- ตา: กะพริบแบบอนิเมะทีวี (ผู้ใช้เลือก ต่อ 100 · design/avatar-proto/blink-research.md "รอบ 2") ----------
  // รูปตา 3 แบบจากรูปเดียว: ลืม (รูปเดิม) / ครึ่ง (ระบายผิวทับส่วนบน ~2/5 แล้ววาดหนังตาโค้ง) / ปิด (ระบายผิวทับทั้งดวง แล้ววาดเส้นโค้งลง ∪ ที่ ~1/5 จากขอบล่าง)
  // ตำแหน่ง: มายนาวี https://news.mynavi.jp/techplus/article/kurieita-21/ (ปิดกลางตา = ดูเหมือนสัตว์เลื้อยคลาน) · ระบายทับแล้ววาดใหม่ = หลัก "หน้าไม่มีตา" ของ CLIP STUDIO 165110
  const EYE_HALF_AT = 0.4; // หนังตารูปครึ่ง: ~2/5 ของความสูงตาจากขอบบน (มายนาวี)
  const EYE_HALF_DROP = 0.15; // หัว-หางหนังตารูปครึ่งต่ำกว่ากลาง (โค้งตามลูกตา · CLIP STUDIO 165110) · ความโค้ง = ข้อสันนิษฐาน
  const EYE_CLOSE_AT = 0.8; // เส้นตาปิดจุดต่ำสุด: ~1/5 ของความสูงตาจากขอบล่าง (มายนาวี)
  const EYE_CLOSE_LIFT = 0.13; // หัว-หางเส้นตาปิดสูงกว่ากลาง (โค้งลง ∪) · ข้อสันนิษฐาน
  const EYE_WHITE = 30; // สว่างกว่าผิวเกินเท่านี้ (ผลรวม RGB) = ตาขาว · ข้อสันนิษฐาน ปรับจากรูปจริงในคลัง ต่อ 100
  const EYE_OFF = 60; // ต่างจากสีผิวเกินเท่านี้ (ผลรวม |R|+|G|+|B|) = ส่วนของตา · ข้อสันนิษฐาน ปรับจากรูปจริงในคลัง ต่อ 100

  // จุดเริ่มหาตาจากมุมปาก: ตาอยู่เหนือกลางปาก ~0.14 และห่างกลางหน้า ~0.15 ของความสูงหัว
  // (วัดจากรูปในคลัง 2 รูปที่ตั้งโครงแล้ว ต่อ 100: เหนือปาก 0.136/0.15 · ห่างกลาง 0.15/0.157) · ข้อสันนิษฐาน ใช้แค่เป็นจุดเริ่มค้น ตาจริงหาจากพิกเซล
  function eyeSeeds(mL, mR, hh) {
    if (mR[0] < mL[0]) [mL, mR] = [mR, mL];
    const LIM = 20 * D2R, a = Math.max(-LIM, Math.min(LIM, Math.atan2(mR[1] - mL[1], mR[0] - mL[0])));
    const c = [(mL[0] + mR[0]) / 2, (mL[1] + mR[1]) / 2], ca = Math.cos(a), sa = Math.sin(a);
    const P = (u, v) => [c[0] + u * ca - v * sa, c[1] + u * sa + v * ca];
    return [P(-0.15 * hh, -0.14 * hh), P(0.15 * hh, -0.14 * hh)];
  }

  // หาตาจริงจากพิกเซลรอบจุดเริ่ม (แบบ coverMouth): จุดมืด (ขนตา/ตาดำ) ที่ใกล้จุดเริ่ม → ไล่สีที่ "ไม่ใช่ผิว" ออกไป → เติมเต็มแต่ละแถว (ตาขาวระหว่างขนตากับตาดำ)
  // ตรวจรูปทรง (ไม่ใช่คิ้ว/ผม) และตรวจคู่ตา (ระยะห่าง ขนาดใกล้กัน เอียงไม่เกิน 20°) · ไม่ผ่าน = null (ไม่กะพริบ ดีกว่าวาดผิดที่)
  // o = { L, R: จุดเริ่ม [x,y] px, hh: ความสูงหัว px } · คืน { eyes: [ซ้าย, ขวา], skin: [r,g,b], ang } · ตา = { c, w, h, ang, u0,u1,v0,v1 (รอบ c), mask, line, lash }
  function findEyes(px, W, H, o) {
    const hh = o.hh; if (!(hh > 10)) return null;
    const at = (x, y) => (y * W + x) * 4, lum = (i) => px[i] + px[i + 1] + px[i + 2];
    const med = (a) => a.sort((p, q) => p - q)[a.length >> 1];
    let [sL, sR] = [o.L, o.R]; if (sR[0] < sL[0]) [sL, sR] = [sR, sL];
    // สีผิว: ค่ากลางของสันจมูกระหว่างตา + แก้มใต้ตา (ตัดจุดโปร่ง และจุดที่มืดกว่าค่ากลางชัด ๆ เช่น จมูก/เส้น)
    const cand = [];
    const box = (cx, cy, rx, ry) => { for (let y = Math.max(0, Math.round(cy - ry)); y <= Math.min(H - 1, Math.round(cy + ry)); y++) for (let x = Math.max(0, Math.round(cx - rx)); x <= Math.min(W - 1, Math.round(cx + rx)); x++) { const i = at(x, y); if (px[i + 3] >= 230) cand.push(i); } };
    box((sL[0] + sR[0]) / 2, (sL[1] + sR[1]) / 2 + 0.04 * hh, 0.04 * hh, 0.05 * hh);
    box(sL[0], sL[1] + 0.17 * hh, 0.04 * hh, 0.025 * hh); box(sR[0], sR[1] + 0.17 * hh, 0.04 * hh, 0.025 * hh);
    if (cand.length < 20) return null;
    const ml = med(cand.map(lum)), keep = cand.filter((i) => lum(i) >= 0.75 * ml);
    const sk = [0, 1, 2].map((k) => med(keep.map((i) => px[i + k]))), skL = sk[0] + sk[1] + sk[2];
    const diff = (i) => Math.abs(px[i] - sk[0]) + Math.abs(px[i + 1] - sk[1]) + Math.abs(px[i + 2] - sk[2]);
    // ตาขาวสีอ่อนใกล้ผิว (ต่าง ~60) = นับเป็นตาเมื่อสว่างกว่าผิวชัด (ผลรวม RGB เกิน EYE_WHITE) · พบในรูปถือแก้ว ต่อ 100
    const off = (i) => px[i + 3] > 200 && (diff(i) > EYE_OFF || lum(i) > skL + EYE_WHITE);
    const dark = (i) => px[i + 3] > 200 && lum(i) < 0.5 * skL;
    const one = (seed) => {
      const X0 = Math.max(0, Math.round(seed[0] - 0.26 * hh)), X1 = Math.min(W - 1, Math.round(seed[0] + 0.26 * hh));
      const Y0 = Math.max(0, Math.round(seed[1] - 0.2 * hh)), Y1 = Math.min(H - 1, Math.round(seed[1] + 0.2 * hh));
      const gw = X1 - X0 + 1, gh = Y1 - Y0 + 1, lab = new Int32Array(gw * gh);
      const ds = [], rr = 0.15 * hh;
      for (let y = Math.max(Y0, Math.round(seed[1] - rr)); y <= Math.min(Y1, Math.round(seed[1] + rr)); y++) for (let x = Math.max(X0, Math.round(seed[0] - rr)); x <= Math.min(X1, Math.round(seed[0] + rr)); x++) {
        const d = Math.hypot(x - seed[0], y - seed[1]); if (d <= rr && dark(at(x, y))) ds.push([d, x, y]);
      }
      ds.sort((a, b) => a[0] - b[0]);
      let comp = 0;
      for (const [, sx, sy] of ds) {
        if (lab[(sy - Y0) * gw + sx - X0]) continue;
        if (++comp > 8) break;
        const pts = [], st = [sx, sy]; let bx0 = sx, bx1 = sx, by0 = sy, by1 = sy, touch = false;
        while (st.length) {
          const y = st.pop(), x = st.pop();
          if (x < X0 || x > X1 || y < Y0 || y > Y1) continue;
          const k = (y - Y0) * gw + (x - X0); if (lab[k]) continue;
          if (!off(at(x, y))) { lab[k] = -1; continue; }
          lab[k] = comp; pts.push(x, y);
          if (x === X0 || x === X1 || y === Y0 || y === Y1) touch = true;
          if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y;
          st.push(x + 1, y, x - 1, y, x, y + 1, x, y - 1);
        }
        // ล้างจุดที่ไม่ใช่ตา (-1) ให้ส่วนอื่นค้นต่อได้
        for (let k = 0; k < lab.length; k++) if (lab[k] === -1) lab[k] = 0;
        const bw = bx1 - bx0 + 1, bh = by1 - by0 + 1, n = pts.length / 2;
        if (touch || n < 0.004 * hh * hh || bw < 0.07 * hh || bw > 0.42 * hh || bh < 0.06 * hh || bh > 0.34 * hh || bh / bw < 0.3 || bh / bw > 1.6) continue;
        // เติมเต็มแต่ละแถวและแต่ละคอลัมน์ (ตาขาว/แสงในตาที่ขอบสีใกล้ผิวจนไล่สีไม่ถึง เช่น มุมตาล่าง)
        const mask = new Uint8Array(gw * gh), lo = new Int32Array(gh).fill(1 << 30), hi = new Int32Array(gh).fill(-1), cl = new Int32Array(gw).fill(1 << 30), ch = new Int32Array(gw).fill(-1);
        for (let p = 0; p < pts.length; p += 2) { const r = pts[p + 1] - Y0, q = pts[p] - X0; if (pts[p] < lo[r]) lo[r] = pts[p]; if (pts[p] > hi[r]) hi[r] = pts[p]; if (pts[p + 1] < cl[q]) cl[q] = pts[p + 1]; if (pts[p + 1] > ch[q]) ch[q] = pts[p + 1]; }
        for (let r = 0; r < gh; r++) for (let x = lo[r]; x <= hi[r]; x++) mask[r * gw + x - X0] = 1;
        for (let q = 0; q < gw; q++) for (let y = cl[q]; y <= ch[q]; y++) mask[(y - Y0) * gw + q] = 1;
        // สีเส้น = ค่ากลางของจุดที่มืดสุด 5% ในตา (ขนตา/เส้นตา)
        const byL = []; for (let p = 0; p < pts.length; p += 2) byL.push(at(pts[p], pts[p + 1]));
        byL.sort((a, b) => lum(a) - lum(b));
        const dk = byL.slice(0, Math.max(1, Math.round(byL.length * 0.05)));
        const line = [0, 1, 2].map((k) => med(dk.map((i) => px[i + k])));
        return { mask: { X0, Y0, gw, gh, m: mask }, box: [bx0, by0, bx1, by1], line };
      }
      return null;
    };
    const a = one(sL), b = one(sR);
    if (!a || !b) return null;
    const ctr = (e) => [(e.box[0] + e.box[2]) / 2, (e.box[1] + e.box[3]) / 2];
    const ca0 = ctr(a), cb0 = ctr(b), dd = dist(ca0, cb0);
    const ang = Math.atan2(cb0[1] - ca0[1], cb0[0] - ca0[0]);
    const wa = a.box[2] - a.box[0] + 1, wb = b.box[2] - b.box[0] + 1;
    if (dd < 0.15 * hh || dd > 0.75 * hh || wa / wb > 2 || wb / wa > 2 || Math.abs(ang) > 20 * D2R) return null;
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const fin = (e) => {
      // ขอบเขตในแนวตา (u = ตามแนวสองตา, v = ตั้งฉาก ลงล่าง) รอบกลางกรอบ
      const { X0, Y0, gw, gh, m } = e.mask, o0 = ctr(e);
      let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9;
      for (let r = 0; r < gh; r++) for (let q = 0; q < gw; q++) if (m[r * gw + q]) {
        const dx = X0 + q - o0[0], dy = Y0 + r - o0[1], u = dx * ca + dy * sa, v = -dx * sa + dy * ca;
        if (u < u0) u0 = u; if (u > u1) u1 = u; if (v < v0) v0 = v; if (v > v1) v1 = v;
      }
      const uc = (u0 + u1) / 2, vc = (v0 + v1) / 2, c = [o0[0] + uc * ca - vc * sa, o0[1] + uc * sa + vc * ca];
      const w = u1 - u0 + 1, h = v1 - v0 + 1;
      // ความหนาขนตาบน: นับจุดมืดต่อกันจากขอบบนของตา ที่คอลัมน์ข้างตาดำ (±0.32–0.38 ของความกว้าง) · ไม่ได้ = 8% ของความสูงตา (ข้อสันนิษฐาน)
      const runs = [];
      for (const f of [-0.38, -0.32, 0.32, 0.38]) {
        const x = Math.round(c[0] + f * w * ca), yT = Math.round(c[1] + f * w * sa - h / 2 - 2);
        let n = 0, started = false;
        for (let y = yT; y < yT + h; y++) {
          if (x < 0 || x >= W || y < 0 || y >= H) continue;
          const d = dark(at(x, y)) || lum(at(x, y)) < 0.62 * skL;
          if (d) { n++; started = true; } else if (started) break;
        }
        if (n) runs.push(n);
      }
      const lash = Math.min(0.16 * h, Math.max(0.04 * h, runs.length ? med(runs) : 0.08 * h));
      return { c, w, h, ang, u0: u0 - uc, u1: u1 - uc, v0: v0 - vc, v1: v1 - vc, mask: e.mask, line: e.line, lash };
    };
    return { eyes: [fin(a), fin(b)], skin: sk, ang };
  }

  // ภาพแปะตา (พิกัดรูป) สำหรับรูป 'half' หรือ 'closed' · ไม่ใช้ DOM (ทดสอบใน Node ได้) · คืน { x0, y0, pw, ph, data: RGBA }
  // ผิวที่ระบายทับ = เติมจากผิวรอบตาแบบไล่ระดับ (pull-push) ไม่ใช่สีเดียว จึงกลืนกับผิวลายพู่กัน · ขอบนุ่ม (ขยายแล้วเบลอ แบบ coverMouth)
  function eyePatch(px, W, H, eye, skin, kind) {
    const { X0, Y0, gw, gh, m } = eye.mask;
    const dil = Math.max(2, Math.round(0.07 * eye.h)), fe = Math.max(1, Math.round(0.05 * eye.h)), pad = dil + 3 * fe + 2;
    const x0 = Math.max(0, X0 - pad), y0 = Math.max(0, Y0 - pad), pw = Math.min(W, X0 + gw + pad) - x0, ph = Math.min(H, Y0 + gh + pad) - y0, N = pw * ph;
    const base = new Float32Array(N);
    for (let r = 0; r < gh; r++) for (let q = 0; q < gw; q++) if (m[r * gw + q]) { const x = X0 + q - x0, y = Y0 + r - y0; if (x >= 0 && y >= 0 && x < pw && y < ph) base[y * pw + x] = 1; }
    // ขยาย (กรองค่ามากสุด แนวนอน-แนวตั้ง) แล้วเบลอกล่อง 2 รอบ = ขอบนุ่ม
    const grow = (a, rad) => { const t = new Float32Array(N), o = new Float32Array(N);
      for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) { let v = 0; for (let k = Math.max(0, x - rad); k <= Math.min(pw - 1, x + rad) && !v; k++) v = a[y * pw + k]; t[y * pw + x] = v; }
      for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) { let v = 0; for (let k = Math.max(0, y - rad); k <= Math.min(ph - 1, y + rad) && !v; k++) v = t[k * pw + x]; o[y * pw + x] = v; }
      return o; };
    const blur = (a, rad) => { const t = new Float32Array(N), o = new Float32Array(N), n = 2 * rad + 1;
      for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) { let s = 0; for (let k = x - rad; k <= x + rad; k++) s += a[y * pw + Math.min(pw - 1, Math.max(0, k))]; t[y * pw + x] = s / n; }
      for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) { let s = 0; for (let k = y - rad; k <= y + rad; k++) s += t[Math.min(ph - 1, Math.max(0, k)) * pw + x]; o[y * pw + x] = s / n; }
      return o; };
    const cov = blur(blur(grow(base, dil + fe), fe), fe);
    const far = grow(base, dil + 2 * fe);
    // ผิวรอบตาที่ใช้เติม: นอกบริเวณตา ทึบ และสีใกล้ผิว (ไม่เอาคิ้ว/ผม/ขอบรูป)
    const R = new Float32Array(N), Gc = new Float32Array(N), B = new Float32Array(N), Wt = new Float32Array(N);
    for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) {
      const k = y * pw + x, i = ((y0 + y) * W + x0 + x) * 4;
      if (far[k] || px[i + 3] < 230) continue;
      if (Math.abs(px[i] - skin[0]) + Math.abs(px[i + 1] - skin[1]) + Math.abs(px[i + 2] - skin[2]) > 90) continue;
      R[k] = px[i]; Gc[k] = px[i + 1]; B[k] = px[i + 2]; Wt[k] = 1;
    }
    let any = false; for (let k = 0; k < N && !any; k++) any = Wt[k] > 0;
    if (any) pullPush(R, Gc, B, Wt, pw, ph); else for (let k = 0; k < N; k++) { R[k] = skin[0]; Gc[k] = skin[1]; B[k] = skin[2]; }
    // แนวตา: u ตามแนวสองตา, v ตั้งฉาก ลงล่าง · รอบกลางตา
    const ca = Math.cos(eye.ang), sa = Math.sin(eye.ang), w = eye.w, h = eye.h, cx = eye.c[0] - x0, cy = eye.c[1] - y0;
    const UV = (x, y) => { const dx = x - cx, dy = y - cy; return [dx * ca + dy * sa, -dx * sa + dy * ca]; };
    const XY = (u, v) => [cx + u * ca - v * sa, cy + u * sa + v * ca];
    const half = kind === 'half';
    // เส้น: ครึ่ง = หนังตาโค้งตามลูกตา (กลางสูง หัว-หางต่ำ) · ปิด = โค้งลง ∪ ต่ำสุดที่ ~1/5 จากขอบล่าง
    const lidV = (u) => { const q = Math.min(1, Math.abs(u) / (w / 2)); return eye.v0 + h * (EYE_HALF_AT + EYE_HALF_DROP * q * q); };
    const lineV = (u) => { const q = Math.min(1, Math.abs(u) / (w / 2)); return half ? lidV(u) : eye.v0 + h * (EYE_CLOSE_AT - EYE_CLOSE_LIFT * q * q); };
    const span = half ? 0.5 : 0.46, th = half ? Math.max(2, eye.lash) : Math.max(2, 0.75 * eye.lash);
    const seg = []; for (let s = 0; s <= 32; s++) { const u = -span * w + (2 * span * w * s) / 32; seg.push(XY(u, lineV(u)), 1 - (2 * s / 32 - 1) ** 2); }
    const out = new Uint8ClampedArray(N * 4), L = eye.line;
    for (let y = 0; y < ph; y++) for (let x = 0; x < pw; x++) {
      const k = y * pw + x;
      let a = Math.min(1, cov[k] * 1.0);
      if (half) { const [u, v] = UV(x, y); a *= smooth(lidV(u) + 1.5, lidV(u) - 1.5, v); }
      // ระยะถึงเส้น (ปลายเรียว: หนาสุดกลางเส้น)
      let best = 1e9, tk = 0;
      for (let s = 0; s + 2 < seg.length; s += 2) {
        const A = seg[s], Bp = seg[s + 2], ex = Bp[0] - A[0], ey = Bp[1] - A[1], l2 = ex * ex + ey * ey || 1;
        const t = clamp01(((x - A[0]) * ex + (y - A[1]) * ey) / l2), d = Math.hypot(x - A[0] - t * ex, y - A[1] - t * ey);
        if (d < best) { best = d; tk = seg[s + 1] + (seg[s + 3] - seg[s + 1]) * t; }
      }
      const lc = clamp01((th * (0.35 + 0.65 * tk)) / 2 - best + 0.5);
      const ao = lc + a * (1 - lc);
      if (ao <= 0.002) continue;
      const mixc = (c, f) => (L[c] * lc + f * a * (1 - lc)) / ao;
      out[k * 4] = mixc(0, R[k]); out[k * 4 + 1] = mixc(1, Gc[k]); out[k * 4 + 2] = mixc(2, B[k]); out[k * 4 + 3] = Math.round(ao * 255);
    }
    return { x0, y0, pw, ph, data: out };
  }
  // เติมช่องว่างด้วยค่าเฉลี่ยรอบ ๆ แบบปิรามิด (pull-push): ย่อทีละครึ่งเก็บค่าเฉลี่ยถ่วงน้ำหนัก แล้วขยายกลับเติมเฉพาะจุดที่ไม่รู้ค่า (ขยายแบบ bilinear ให้ไล่ระดับเนียน)
  function pullPush(R, G, B, Wt, w, h) {
    const lv = [{ R, G, B, Wt, w, h }];
    while (lv[lv.length - 1].w > 1 || lv[lv.length - 1].h > 1) {
      const p = lv[lv.length - 1], nw = Math.max(1, (p.w + 1) >> 1), nh = Math.max(1, (p.h + 1) >> 1), n = nw * nh;
      const q = { R: new Float32Array(n), G: new Float32Array(n), B: new Float32Array(n), Wt: new Float32Array(n), w: nw, h: nh };
      for (let y = 0; y < p.h; y++) for (let x = 0; x < p.w; x++) { const i = y * p.w + x, j = (y >> 1) * nw + (x >> 1), a = p.Wt[i]; if (!a) continue; q.Wt[j] += a; q.R[j] += p.R[i] * a; q.G[j] += p.G[i] * a; q.B[j] += p.B[i] * a; }
      for (let j = 0; j < n; j++) if (q.Wt[j] > 0) { q.R[j] /= q.Wt[j]; q.G[j] /= q.Wt[j]; q.B[j] /= q.Wt[j]; q.Wt[j] = Math.min(1, q.Wt[j]); }
      lv.push(q);
    }
    for (let l = lv.length - 2; l >= 0; l--) {
      const p = lv[l], q = lv[l + 1];
      const sm = (A, fx, fy) => { const x0 = Math.max(0, Math.min(q.w - 1, Math.floor(fx))), y0 = Math.max(0, Math.min(q.h - 1, Math.floor(fy))), x1 = Math.min(q.w - 1, x0 + 1), y1 = Math.min(q.h - 1, y0 + 1), tx = clamp01(fx - x0), ty = clamp01(fy - y0);
        return (A[y0 * q.w + x0] * (1 - tx) + A[y0 * q.w + x1] * tx) * (1 - ty) + (A[y1 * q.w + x0] * (1 - tx) + A[y1 * q.w + x1] * tx) * ty; };
      for (let y = 0; y < p.h; y++) for (let x = 0; x < p.w; x++) {
        const i = y * p.w + x, a = p.Wt[i]; if (a >= 1) continue;
        const fx = (x + 0.5) / 2 - 0.5, fy = (y + 0.5) / 2 - 0.5;
        p.R[i] = p.R[i] * a + sm(q.R, fx, fy) * (1 - a); p.G[i] = p.G[i] * a + sm(q.G, fx, fy) * (1 - a); p.B[i] = p.B[i] * a + sm(q.B, fx, fy) * (1 - a); p.Wt[i] = 1;
      }
    }
  }

  // ---------- จังหวะกะพริบ (คิดจากเวลา t อย่างเดียว · seek ได้ · ไม่สุ่มจริง) ----------
  // คลิปเรนเดอร์ 30 ภาพ/วิ · ปิด 2 ภาพ = มายนาวี แบบ (1) "ตาปิด 1 ภาพที่ 15 ภาพ/วิ" (≈0.067 วิ) · ตอนหัน/เปลี่ยนท่า/โผล่ = แบบ (2) ปิด แล้ว ครึ่ง 1 ภาพที่ 15 (= 2 ภาพที่ 30)
  const BLINK_CLOSE = 2 / 30, BLINK_HALF = 2 / 30;
  // ระยะห่างกะพริบปกติ (วิ) ไม่เท่ากัน: ข้อสันนิษฐาน แก้ได้ที่นี่ · แหล่งตัวอย่าง: มายนาวี ใส่ 2 วิ แล้ว 3 วิ · LIGHT.VN สุ่ม 0.1–4 วิ · Live2D เว็บ 0–7 วิ
  const BLINK_GAP = [2, 5];
  const BLINK_APPEAR = 0.3; // Avatar โผล่ (ไม่มีจางเข้า) แล้วกะพริบที่วินาทีนี้ · ข้อสันนิษฐาน: ไม่ใช้ 0 เพราะภาพแรกมองไม่ทัน และภาพนิ่ง Storyboard ฉากแรกจับที่ 0 วิ
  const BLINK_QUIET = 1; // กะพริบปกติที่ห่างกะพริบพิเศษไม่ถึงเท่านี้ (วิ) = ข้าม ไม่กะพริบซ้อน · ข้อสันนิษฐาน
  const hash01 = (a, b) => { let x = Math.imul((a | 0) ^ 0x9e3779b9, 0x85ebca6b) ^ Math.imul((b | 0) + 0x632be5ab, 0xc2b2ae35); x ^= x >>> 15; x = Math.imul(x, 0x2c1b3c6d); x ^= x >>> 12; x = Math.imul(x, 0x297a2d39); x ^= x >>> 15; return (x >>> 0) / 4294967296; };
  const hashStr = (s) => { let x = 2166136261; for (const ch of String(s ?? '')) x = Math.imul(x ^ ch.codePointAt(0), 16777619); return x | 0; };
  // o = { seed, dur, turns: [วินาทีที่เริ่มหัน], fadeIn, fadeOut (วิ ของจางสลับ · 0 = ไม่มี) }
  // คืน { normal: [เวลาเริ่มกะพริบปกติ], special: [{ from, at }] (ปิดตั้งแต่ from ถึง at+ปิด แล้วครึ่ง), closeFrom (ท่าที่กำลังจางออก ปิดตาตั้งแต่เวลานี้) }
  function blinkPlan(o) {
    const dur = isNum(o?.dur) && o.dur > 0 ? o.dur : 6, fi = isNum(o?.fadeIn) && o.fadeIn > 0 ? o.fadeIn : 0, fo = isNum(o?.fadeOut) && o.fadeOut > 0 ? o.fadeOut : 0;
    const special = [];
    // เปลี่ยนท่า (จางเข้า): ปิดตั้งแต่ต้นจนกลางช่วงจาง แล้วครึ่ง → ลืม (ท่าเก่าก็ปิดตาที่กลางช่วงจาง = ตาปิดตรงรอยต่อทั้งสองท่า) · โผล่เฉย ๆ = กะพริบที่ BLINK_APPEAR
    if (fi) special.push({ from: 0, at: Math.max(0, fi / 2 - BLINK_CLOSE / 2) });
    else if (dur > BLINK_APPEAR + BLINK_CLOSE + BLINK_HALF) special.push({ from: BLINK_APPEAR, at: BLINK_APPEAR });
    for (const t of Array.isArray(o?.turns) ? o.turns : []) if (isNum(t) && t >= 0 && t < dur) special.push({ from: t, at: t });
    special.sort((a, b) => a.at - b.at);
    const closeFrom = fo ? dur + fo / 2 - BLINK_CLOSE / 2 : null;
    const normal = [], end = dur + fo, seed = hashStr(o?.seed);
    for (let k = 0, b = 0; k < 400; k++) {
      b += BLINK_GAP[0] + (BLINK_GAP[1] - BLINK_GAP[0]) * hash01(seed, k);
      if (b >= end) break;
      if (closeFrom !== null && b + BLINK_CLOSE > closeFrom - BLINK_QUIET) break;
      if (special.some((e) => Math.abs(b - e.at) < BLINK_QUIET)) continue;
      normal.push(Math.round(b * 1e6) / 1e6);
    }
    return { normal, special, closeFrom };
  }
  // รูปตาที่เวลา t: 0 = ลืม, 1 = ครึ่ง, 2 = ปิด
  // เผื่อเศษทศนิยม 1e-6 วิ (2.4 + 4/30 ≠ 76/30 ในเลขทศนิยม) ให้ได้ 2 ภาพพอดีเมื่อเวลาตรงภาพ
  function blinkAt(plan, t) {
    if (!plan || !isNum(t)) return 0;
    const e6 = 1e-6, T = t + e6;
    if (plan.closeFrom !== null && T >= plan.closeFrom) return 2;
    for (const e of plan.special) { const c = e.at + BLINK_CLOSE; if (T >= e.from && T < c) return 2; if (T >= c && T < c + BLINK_HALF) return 1; }
    for (const b of plan.normal) { if (b > T) break; if (T < b + BLINK_CLOSE) return 2; }
    return 0;
  }

  // เวที: 1 WebGL canvas + 1 canvas 2D (วาดปาก) ซ้อนกัน · ใช้ร่วมทุกฉาก (WebGL ต่อหน้ามีจำกัด)
  // หาปากที่วาดเปิดไว้จริงจากพิกเซล (ไล่สีจากจุดใกล้มุมปากที่ตั้ง ที่ต่างจากสีผิวชัด) → ที่ปิดปากเดิม + ตำแหน่งปากใหม่ (เส้นปากที่ 30% จากขอบบน)
  // ไม่เจอ = กลับไปใช้มุมปากที่ตั้งไว้ (ปิดกว้างตามสัดส่วน)
  function coverMouth(Mo, px, W, H) {
    const { c, mw } = Mo.seek;
    const at = (x, y) => (y * W + x) * 4;
    const X0 = Math.max(0, Math.round(c[0] - 1.4 * mw)), X1 = Math.min(W - 1, Math.round(c[0] + 1.4 * mw));
    const Y0 = Math.max(0, Math.round(c[1] - 0.6 * mw)), Y1 = Math.min(H - 1, Math.round(c[1] + 1.3 * mw));
    // สีผิว = ค่ากลางของแถบเหนือปาก (ตัดจุดโปร่ง และจุดที่มืดกว่าค่ากลางชัด ๆ เช่น เส้น/รูจมูก · ผิวเข้มก็ใช้ได้ · QA ต่อ 99)
    const cand = [];
    for (let y = Y0; y <= Math.min(Y1, Math.round(c[1] - 0.25 * mw)); y++) for (let x = Math.round(c[0] - 0.8 * mw); x <= Math.round(c[0] + 0.8 * mw); x++) {
      if (x < 0 || x >= W) continue; const i = at(x, y); if (px[i + 3] < 230) continue; cand.push(i);
    }
    const lum = (i) => px[i] + px[i + 1] + px[i + 2];
    const med = (a) => a.sort((p, q) => p - q)[a.length >> 1];
    const ml = cand.length ? med(cand.map(lum)) : 0, keep = cand.filter((i) => lum(i) >= 0.75 * ml);
    let sk;
    if (keep.length) sk = [0, 1, 2].map((o) => med(keep.map((i) => px[i + o])));
    else { const sx = Math.max(0, Math.min(W - 1, Math.round(Mo.skinAt[0]))), sy = Math.max(0, Math.min(H - 1, Math.round(Mo.skinAt[1]))), i = at(sx, sy); sk = [px[i], px[i + 1], px[i + 2]]; }
    const off = (i) => px[i + 3] > 200 && Math.abs(px[i] - sk[0]) + Math.abs(px[i + 1] - sk[1]) + Math.abs(px[i + 2] - sk[2]) > 70;
    // จุดเริ่ม = จุด "ไม่ใช่ผิว" ที่ใกล้กลางปากที่สุด (ต่ำกว่าเส้นมุมปากไม่เกิน 0.6 mw)
    let seed = null, bd = 1e9;
    for (let y = Math.round(c[1] - 0.2 * mw); y <= Math.round(c[1] + 0.6 * mw); y++) for (let x = Math.round(c[0] - 0.8 * mw); x <= Math.round(c[0] + 0.8 * mw); x++) {
      if (x < X0 || x > X1 || y < Y0 || y > Y1) continue; if (!off(at(x, y))) continue; const d = Math.hypot(x - c[0], y - c[1]); if (d < bd) { bd = d; seed = [x, y]; }
    }
    let bx0 = c[0] - mw / 2, bx1 = c[0] + mw / 2, by0 = c[1] - 0.1 * mw, by1 = c[1] + 0.6 * mw, dark = null, dl = 1e9, pts = null;
    if (seed) {
      const seen = new Uint8Array((X1 - X0 + 1) * (Y1 - Y0 + 1)), st = [seed]; let n = 0; bx0 = bx1 = seed[0]; by0 = by1 = seed[1]; pts = [];
      const CAP = Math.max(40000, (X1 - X0 + 1) * (Y1 - Y0 + 1));
      while (st.length && n < CAP) {
        const [x, y] = st.pop(); if (x < X0 || x > X1 || y < Y0 || y > Y1) continue;
        const k = (y - Y0) * (X1 - X0 + 1) + (x - X0); if (seen[k]) continue; seen[k] = 1; const i = at(x, y); if (!off(i)) continue;
        n++; bx0 = Math.min(bx0, x); bx1 = Math.max(bx1, x); by0 = Math.min(by0, y); by1 = Math.max(by1, y); pts.push(x, y);
        const l = px[i] + px[i + 1] + px[i + 2]; if (l < dl) { dl = l; dark = [px[i], px[i + 1], px[i + 2]]; }
        st.push([x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]);
      }
      if (n < 12 || n >= CAP || bx1 - bx0 > 1.8 * mw || by1 - by0 > 1.4 * mw) { bx0 = c[0] - mw / 2; bx1 = c[0] + mw / 2; by0 = c[1] - 0.1 * mw; by1 = c[1] + 0.6 * mw; dark = null; pts = null; }
    }
    // ความเอียงของหน้า = แกนยาวของปากที่วาดไว้ (ผู้ใช้เลือก ต่อ 99 · ปากเดิมขนานแนวตา) ไม่เกิน ±20° · ไม่เจอปาก = มุมจากมุมปากที่ตั้งในคลัง
    let ang;
    if (pts) {
      let mx = 0, my = 0; const m = pts.length / 2; for (let k = 0; k < pts.length; k += 2) { mx += pts[k]; my += pts[k + 1]; } mx /= m; my /= m;
      let sxx = 0, syy = 0, sxy = 0; for (let k = 0; k < pts.length; k += 2) { const dx = pts[k] - mx, dy = pts[k + 1] - my; sxx += dx * dx; syy += dy * dy; sxy += dx * dy; }
      ang = sxx > syy * 1.15 ? 0.5 * Math.atan2(2 * sxy, sxx - syy) : 0; // ปากเกือบกลม = บอกทิศไม่ได้ ใช้แนวนอน
    } else ang = Math.atan2(Mo.R[1] - Mo.L[1], Mo.R[0] - Mo.L[0]);
    if (ang > Math.PI / 2) ang -= Math.PI; else if (ang < -Math.PI / 2) ang += Math.PI; // ทิศกลับ = มุมเดียวกัน
    const LIM = (20 * Math.PI) / 180; ang = Math.max(-LIM, Math.min(LIM, ang));
    const ca = Math.cos(ang), sa = Math.sin(ang);
    // ขอบเขตในแนวปาก (u = ตามแนวปาก, v = ตั้งฉาก ลงล่าง)
    let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9; const ox = (bx0 + bx1) / 2, oy = (by0 + by1) / 2;
    const add = (x, y) => { const u = (x - ox) * ca + (y - oy) * sa, v = -(x - ox) * sa + (y - oy) * ca; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); };
    if (pts) for (let k = 0; k < pts.length; k += 2) add(pts[k], pts[k + 1]); else { add(bx0, by0); add(bx1, by0); add(bx0, by1); add(bx1, by1); }
    const w = u1 - u0, h = v1 - v0, uc = (u0 + u1) / 2, vl = v0 + 0.3 * h, vc = (v0 + v1) / 2, f = (0.62 * w) / 65;
    const P = (u, v) => [ox + u * ca - v * sa, oy + u * sa + v * ca];
    let L = P(uc - 0.31 * w, vl), R = P(uc + 0.31 * w, vl); const C = P(uc, vc);
    if (!pts) { // หาปากเดิมไม่เจอ = เส้นปากใหม่อยู่ตรงมุมปากที่ผู้ใช้วาง (QA ต่อ 99)
      const a = Mo.L[0] <= Mo.R[0] ? Mo.L : Mo.R, b = a === Mo.L ? Mo.R : Mo.L; L = [a[0], a[1]]; R = [b[0], b[1]];
      ang = Math.max(-LIM, Math.min(LIM, Math.atan2(R[1] - L[1], R[0] - L[0])));
    }
    const ln = dark ?? [90, 50, 45], mix = (i) => Math.round(ln[i] * 0.75 + sk[i] * 0.25);
    return { L, R, f, ang, cover: { cx: C[0], cy: C[1], rx: w / 2 + 0.1 * w + 3, ry: h / 2 + 0.12 * h + 3, m: 0.09 * w + 3, a: ang }, box: [bx0, by0, bx1, by1],
      colors: { skin: `rgb(${sk[0]},${sk[1]},${sk[2]})`, line: `rgb(${mix(0)},${mix(1)},${mix(2)})` } };
  }

  // มือแกว่งเบา (ต่อ 101): รูที่ตัดแขนออกแล้วแขนเคยทับตัว = เติมสีจากรอบ ๆ ไล่เข้าไปทีละชั้น (แขนขยับน้อย จึงเห็นแค่ขอบรู)
  // นับเพื่อนบ้านทั้งทึบและโปร่ง: ติดพื้นว่างมากกว่า = ปล่อยโปร่ง (ไม่ให้สีขอบเสื้อลามออกนอกตัว · พบตอนลองท่า 3/5)
  // baseA = พิกเซลภาพฐานที่ตัดแขนออกแล้ว · px = รูปเดิม · คืนพิกเซลใหม่ (ไม่มีรู = คืนตัวเดิม) · ฟังก์ชันบริสุทธิ์ (เทสต์ได้)
  function fillHole(baseA, px, W, H, mask) {
    // mask (ไม่บังคับ) = เติมเฉพาะในวงแขนที่แกว่ง (รูของแขนที่โบกยังเป็นแบบเดิม · QA ต่อ 101) · ไล่เฉพาะกรอบที่มีรู ไม่จำกัดความลึก · ขอบรูปก็เติม
    const A = new Uint8ClampedArray(baseA), hole = new Uint8Array(W * H);
    let x0 = W, y0 = H, x1 = -1, y1 = -1;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x;
      if ((!mask || mask[i]) && px[i * 4 + 3] > 24 && A[i * 4 + 3] < px[i * 4 + 3] - 8) { hole[i] = 1; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    }
    if (x1 < 0) return baseA;
    for (;;) {
      const add = [];
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
        const i = y * W + x; if (!hole[i]) continue;
        let r = 0, g = 0, bb = 0, n = 0, z = 0;
        const nb = (j) => { if (hole[j]) return; const aj = A[j * 4 + 3]; if (aj >= 128) { r += A[j * 4]; g += A[j * 4 + 1]; bb += A[j * 4 + 2]; n++; } else z++; };
        if (x > 0) nb(i - 1); if (x < W - 1) nb(i + 1); if (y > 0) nb(i - W); if (y < H - 1) nb(i + W);
        if (z && z >= n) add.push(i, -1, 0, 0); else if (n) add.push(i, r / n, g / n, bb / n);
      }
      if (!add.length) break;
      for (let k = 0; k < add.length; k += 4) { const i = add[k]; hole[i] = 0; if (add[k + 1] < 0) { A[i * 4 + 3] = 0; continue; } A[i * 4] = add[k + 1]; A[i * 4 + 1] = add[k + 2]; A[i * 4 + 2] = add[k + 3]; A[i * 4 + 3] = 255; }
    }
    return A;
  }

  function createStage(glCanvas, mouthCanvas) {
    const G = makeGL(glCanvas);
    const m2 = mouthCanvas ? mouthCanvas.getContext('2d') : null;
    const cache = new Map();
    // รูที่เติมแล้วจำไว้ตามรูป+วงแขน (ไม่ขึ้นกับความแรง: ลากแถบความแรงไม่ต้องเติมใหม่ · QA ต่อ 101) · เก็บไม่เกิน 12 แบบ
    const fills = new Map();
    function prepare(key, img, rig) {
      const ck = key + '|' + JSON.stringify(rig ?? null);
      if (cache.has(ck)) return cache.get(ck);
      const W = img.naturalWidth || img.width, H = img.naturalHeight || img.height;
      const full = canvasOf(W, H), g = full.getContext('2d'); g.drawImage(img, 0, 0);
      const px = g.getImageData(0, 0, W, H).data;
      let top = 0; outer: for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (px[(y * W + x) * 4 + 3] > 24) { top = y; break outer; }
      const R = buildRig(rig, W, H, top);
      // ฐาน = รูปที่ลบแขนที่โบกออก · แขน = ชิ้นที่ตัดตามวงแขน
      let base = full, baseA = px;
      if (R.waves.length) {
        base = canvasOf(W, H); const b = base.getContext('2d'); b.drawImage(img, 0, 0); b.globalCompositeOperation = 'destination-out';
        for (const w of R.waves) { polyPath(b, w.poly); b.fill(); }
        baseA = b.getImageData(0, 0, W, H).data;
        const sw = R.waves.filter((w) => w.sway);
        if (sw.length) {
          const fk = key + '|' + W + 'x' + H + '|' + JSON.stringify(R.waves.map((w) => [w.side, w.sway, w.poly]));
          let A = fills.get(fk);
          if (!A) {
            const mc = canvasOf(W, H), mg = mc.getContext('2d'); mg.fillStyle = '#000';
            for (const w of sw) { polyPath(mg, w.poly); mg.fill(); }
            const md = mg.getImageData(0, 0, W, H).data, mask = new Uint8Array(W * H); for (let i = 0; i < W * H; i++) mask[i] = md[i * 4 + 3] > 0 ? 1 : 0;
            A = fillHole(baseA, px, W, H, mask);
            fills.set(fk, A); if (fills.size > 12) fills.delete(fills.keys().next().value);
          }
          if (A !== baseA) { b.putImageData(new ImageData(new Uint8ClampedArray(A), W, H), 0, 0); baseA = A; }
        }
      }
      // รูปปากเปิดที่ตั้งหุบ: ระบายสีผิวทับปากเดิมลงในรูปตัวละครเลย (เฉพาะส่วนทึบ) · จางสลับ/ดัด/หัน ไปพร้อมตัว ไม่ล้นฉากหลัง (QA ต่อ 99)
      if (R.mouth?.seek) {
        R.mouth = coverMouth(R.mouth, px, W, H);
        const c = R.mouth.cover, b = base.getContext('2d');
        b.save(); b.globalCompositeOperation = 'source-atop'; b.fillStyle = R.mouth.colors.skin;
        b.beginPath(); b.ellipse(c.cx, c.cy, c.rx, c.ry, c.a, 0, TAU); b.fill();
        b.filter = `blur(${(c.m * 0.45).toFixed(2)}px)`; b.beginPath(); b.ellipse(c.cx, c.cy, c.rx + c.m, c.ry + c.m, c.a, 0, TAU); b.fill(); b.restore();
      }
      const parts = [{ t: G ? G.tex(base) : null, M: buildMesh(baseA, W, H, R.cell), bones: R.bones }];
      for (const w of R.waves) {
        const c = canvasOf(W, H), a = c.getContext('2d'); polyPath(a, w.poly); a.clip(); a.drawImage(img, 0, 0);
        parts.push({ t: G ? G.tex(c) : null, M: buildMesh(a.getImageData(0, 0, W, H).data, W, H, Math.max(8, Math.round(R.cell * 0.75))), bones: w.bones });
      }
      let colors = null;
      if (R.mouth?.cover) colors = R.mouth.colors;
      else if (R.mouth) {
        const P = (x, y) => { x = Math.max(0, Math.min(W - 1, Math.round(x))); y = Math.max(0, Math.min(H - 1, Math.round(y))); const i = (y * W + x) * 4; return [px[i], px[i + 1], px[i + 2], px[i + 3]]; };
        const sk = P(...R.mouth.skinAt); let best = [60, 40, 40, 255], lum = 1e9;
        for (let q = 0; q <= 20; q++) {
          const x = R.mouth.L[0] + (R.mouth.R[0] - R.mouth.L[0]) * q / 20, y0 = R.mouth.L[1] + (R.mouth.R[1] - R.mouth.L[1]) * q / 20;
          for (let dy = -3; dy <= 5; dy++) { const p = P(x, y0 + dy * R.mouth.f), l = p[0] + p[1] + p[2]; if (p[3] > 200 && l < lum) { lum = l; best = p; } }
        }
        const mix = (i) => Math.round(best[i] * 0.7 + sk[i] * 0.3);
        colors = { skin: `rgb(${sk[0]},${sk[1]},${sk[2]})`, line: `rgb(${mix(0)},${mix(1)},${mix(2)})` };
      }
      // ตา (ต่อ 100): หาตาจริงจากพิกเซล แล้วเตรียมภาพแปะรูปครึ่ง/ปิดไว้ครั้งเดียว · หาไม่เจอ = ไม่กะพริบ
      if (R.eyes) {
        const fe = findEyes(px, W, H, { L: R.eyes.seeds[0], R: R.eyes.seeds[1], hh: R.eyes.hh });
        const cv = (p) => { const c = canvasOf(p.pw, p.ph); c.getContext('2d').putImageData(new ImageData(p.data, p.pw, p.ph), 0, 0); return { c, x0: p.x0, y0: p.y0 }; };
        R.eyes = fe ? fe.eyes.map((e) => ({ c: [e.c[0] + 0.5, e.c[1] + 0.5], half: cv(eyePatch(px, W, H, e, fe.skin, 'half')), closed: cv(eyePatch(px, W, H, e, fe.skin, 'closed')) })) : null;
      }
      const prep = { W, H, R, parts, colors };
      cache.set(ck, prep);
      return prep;
    }
    function drawMesh(part, view, Ts, tm) {
      const M = part.M;
      for (let v = 0; v < M.vx.length; v++) { let q = apply([M.vx[v], M.vy[v]], part.bones, Ts); if (tm) q = tm(q); M.out[v * 2] = view.ox + q[0] * view.s; M.out[v * 2 + 1] = view.oy + q[1] * view.s; }
      for (let k = 0; k < M.I.length; k++) { const v = M.I[k]; M.P[k * 2] = M.out[v * 2]; M.P[k * 2 + 1] = M.out[v * 2 + 1]; }
      G.draw(part.t, M.P, M.U);
    }
    // ตาครึ่ง/ปิด: แปะภาพที่เตรียมไว้ตามกระดูก (apply) และท่าหัน (tm) ที่กลางตา · ตาจึงกลับด้าน/แคบตามตัว · ความทึบ/กรอบตัดเดียวกับปาก
    // c = กลางตาในพิกัดรูป (พิกเซล k กินพื้นที่ k..k+1 จึง +0.5 จากเลขพิกเซล)
    function drawEyes(prep, view, Ts, st, alpha = 1, clip = null, tm = null) {
      const E = prep.R.eyes; if (!E || !m2 || !st || alpha <= 0.001) return;
      const map = (p) => { const q = apply(p, prep.R.bones, Ts); return tm ? tm(q) : q; };
      for (const e of E) {
        const P = st === 2 ? e.closed : e.half, k = 10, C = map(e.c), X = map([e.c[0] + k, e.c[1]]), Y = map([e.c[0], e.c[1] + k]);
        m2.save();
        if (clip) { m2.setTransform(1, 0, 0, 1, 0, 0); m2.beginPath(); m2.rect(clip.x, clip.y, clip.w, clip.h); m2.clip(); }
        m2.setTransform(view.s, 0, 0, view.s, view.ox, view.oy); m2.transform((X[0] - C[0]) / k, (X[1] - C[1]) / k, (Y[0] - C[0]) / k, (Y[1] - C[1]) / k, C[0], C[1]);
        m2.globalAlpha = alpha; m2.drawImage(P.c, P.x0 - e.c[0], P.y0 - e.c[1]);
        m2.restore();
      }
    }
    function drawMouth(prep, view, Ts, s, alpha = 1, clip = null, tm = null) {
      const Mo = prep.R.mouth, a = s.phrase * alpha; if (!Mo || !m2 || (a <= 0.001 && !(Mo.cover && alpha > 0.001))) return;
      const m = s.mouth, f = Mo.f;
      m2.save();
      if (clip) { m2.setTransform(1, 0, 0, 1, 0, 0); m2.beginPath(); m2.rect(clip.x, clip.y, clip.w, clip.h); m2.clip(); }
      let half;
      if (tm) {
        // กำลังหัน/กลับด้าน: วาดปากในพิกัดรูปเดิม แล้วแปลงตามการดัดเฉพาะจุดกลางปาก · ปากจึงกลับด้านและแคบตามตัว ไม่คว่ำ (ต้นแบบ a2/turn)
        const map = (p) => tm(apply(p, prep.R.bones, Ts));
        const C0 = [(Mo.L[0] + Mo.R[0]) / 2, (Mo.L[1] + Mo.R[1]) / 2], e = 10 * f;
        const C = map(C0), X = map([C0[0] + e, C0[1]]), Y = map([C0[0], C0[1] + e]);
        half = Math.hypot(Mo.R[0] - Mo.L[0], Mo.R[1] - Mo.L[1]) / 2;
        m2.setTransform(view.s, 0, 0, view.s, view.ox, view.oy); m2.transform((X[0] - C[0]) / e, (X[1] - C[1]) / e, (Y[0] - C[0]) / e, (Y[1] - C[1]) / e, C[0], C[1]); m2.rotate(Math.atan2(Mo.R[1] - Mo.L[1], Mo.R[0] - Mo.L[0]));
      } else {
        const L = apply(Mo.L, prep.R.bones, Ts), R = apply(Mo.R, prep.R.bones, Ts);
        half = Math.hypot(R[0] - L[0], R[1] - L[1]) / 2;
        m2.setTransform(view.s, 0, 0, view.s, view.ox, view.oy); m2.translate((L[0] + R[0]) / 2, (L[1] + R[1]) / 2); m2.rotate(Math.atan2(R[1] - L[1], R[0] - L[0]));
      }
      if (Mo.cover) {
        // ปากเดิมถูกระบายทับในรูปแล้ว (prepare) · ตรงนี้วาดเส้นปากหุบตอนเงียบ · ตอนพูดปากระบบอ้าทับ
        const cw = half * (1 - 0.3 * s.phrase);
        m2.beginPath(); m2.moveTo(-cw, -2 * f); m2.quadraticCurveTo(0, 9 * f, cw, -2 * f); m2.lineWidth = 2.6 * f; m2.lineCap = 'round'; m2.strokeStyle = prep.colors.line; m2.globalAlpha = alpha * (1 - s.phrase); m2.stroke();
        if (a <= 0.001) { m2.restore(); return; }
      }
      m2.globalAlpha = a;
      m2.filter = `blur(${(3 * f).toFixed(2)}px)`; m2.fillStyle = prep.colors.skin;
      m2.beginPath(); m2.ellipse(0, 2 * f, half + 14 * f, 12 * f, 0, 0, TAU); m2.fill(); m2.filter = 'none';
      const w = half * (0.96 + 0.06 * m), h = 26 * f * m;
      const shape = () => { m2.beginPath(); m2.moveTo(-w, -2 * f); m2.quadraticCurveTo(0, 7 * f, w, -2 * f); m2.bezierCurveTo(w * 0.85, h * 1.3, -w * 0.85, h * 1.3, -w, -2 * f); m2.closePath(); };
      shape(); m2.fillStyle = '#7a2e27'; m2.fill();
      m2.save(); shape(); m2.clip(); m2.fillStyle = '#e8907f'; m2.beginPath(); m2.ellipse(0, h * 1.02, w * 0.62, Math.max(0.01, h * 0.5), 0, 0, TAU); m2.fill(); m2.restore();
      shape(); m2.lineWidth = 2.6 * f; m2.lineJoin = 'round'; m2.strokeStyle = prep.colors.line; m2.stroke();
      m2.restore();
    }
    return {
      ok: !!G,
      prepare,
      clear() { if (G) G.clear(); if (m2) { m2.setTransform(1, 0, 0, 1, 0, 0); m2.clearRect(0, 0, mouthCanvas.width, mouthCanvas.height); } },
      // item = { key, img, rig, view:{s,ox,oy}, t (วินาทีในฉาก), dur, sig (ฟังก์ชันจาก signals), alpha?, clip?, turn? (ท่าหัน ดู cleanTurn),
      //   ti?/to? ([ชนิด, วิ] การเปลี่ยนเข้า/ออก · 'fade' = จางสลับท่า), tr? (วินาทีนับจากต้นช่วงแบบไม่ตัดที่ dur ใช้ตอนจางออก) }
      draw(item) {
        if (!G) return;
        const alpha = item.alpha ?? 1, clip = item.clip ?? null;
        if (alpha <= 0.001 || (clip && (clip.w <= 0 || clip.h <= 0))) return;
        const prep = prepare(item.key, item.img, item.rig);
        const s = (item.sig || SILENT)(item.t);
        const tc = cleanTurn(item.turn), st = tc ? turnState(tc, item.t) : null;
        // ยังเป็นท่าปกติ (ก่อนจุดหัน) = วาดแบบเดิมทุกอย่าง · cos/sin คิดครั้งเดียวต่อเฟรม (QA ต่อ 99)
        const plain = !st || (st.sx === 1 && st.sy === 1 && !st.kx && !st.a);
        const tm = plain ? null : ((cx, cy, ca, sa) => (q) => {
          const lx = (q[0] - cx) * st.sx + st.kx * (q[1] - cy), ly = (q[1] - cy) * st.sy;
          return [cx + lx * ca - ly * sa, cy + lx * sa + ly * ca];
        })(tc.px * prep.W, prep.R.foot, Math.cos(st.a * D2R), Math.sin(st.a * D2R));
        let baseTs = null;
        G.look(alpha, clip);
        for (const part of prep.parts) { const Ts = frameT(part.bones, item.t, s, item.dur); if (!baseTs) baseTs = Ts; drawMesh(part, item.view, Ts, tm); }
        G.look(1, null);
        // กะพริบตา: กะพริบปกติเว้นระยะไม่เท่ากัน (กำหนดได้จาก key) + กะพริบตอนโผล่/เปลี่ยนท่า/หัน (ต่อ 100)
        if (prep.R.eyes) {
          const fd = (x) => (Array.isArray(x) && x[0] === 'fade' && isNum(x[1]) ? x[1] : 0);
          const plan = blinkPlan({ seed: item.key, dur: item.dur, turns: tc ? tc.turns.map((x) => x.at) : [], fadeIn: fd(item.ti), fadeOut: fd(item.to) });
          // ภาพนิ่ง Storyboard (still) = ตาลืมเสมอ ไม่ติดจังหวะกะพริบ (QA ต่อ 100)
          drawEyes(prep, item.view, baseTs, item.still ? 0 : blinkAt(plan, isNum(item.tr) ? item.tr : item.t), alpha, clip, tm);
        }
        drawMouth(prep, item.view, baseTs, s, alpha, clip, tm);
      },
    };
  }

  // วางรูปในกรอบ: x,y = จุดกึ่งกลางเป็น % ของกรอบ · w = ความกว้างรูปเป็นพิกเซลของกรอบ
  function placeView(imgW, imgH, a, frameW, frameH) {
    const s = a.w / imgW;
    return { s, ox: (a.x / 100) * frameW - (imgW * s) / 2, oy: (a.y / 100) * frameH - (imgH * s) / 2 };
  }

  G.AvatarRT = { RATE, AMP_MAX, JOINTS, EYES, JOINT_NAMES, MOUTHS, ARMS, MOTIONS, MOTIONS_UI, cleanRig, guess, autoLasso, envelope, signals, sampleEnv, buildRig, apply, frameT, createStage, placeView, smooth, cleanTurn, turnState, turnMap, TURN_DUR, coverMouth,
    eyeSeeds, findEyes, fillHole, SWAY_DEG, eyePatch, blinkPlan, blinkAt, hashStr, BLINK_CLOSE, BLINK_HALF, BLINK_GAP, BLINK_APPEAR, EYE_HALF_AT, EYE_CLOSE_AT };
})(typeof globalThis !== 'undefined' ? globalThis : window);
