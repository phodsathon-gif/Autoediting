// ชั้นตัวการ์ตูน (Skill 4) ใช้ร่วมกันทุก Skill · วาดบน canvas 2 แผ่น (#avgl ตัว + #avm ปาก/ตา) ที่วางไว้ "ใต้" ตัวหนังสือและกราฟิกทั้งหมด
// จึงไม่มีทางทับ Sub โลโก้ หรือข้อความในฉาก (กติกา 15 ธ.ค.) · อยู่เหนือฉากหลัง/ภาพคนเท่านั้น
// window.avatarBuild({poses:{ชื่อ:{url,rig,full}}, scenes:[{a,b,av}], env, gl, m, safe, stand, half}) → true/false · window.avatarRender(t)
// safe = เส้นบนสุดของ Sub (px) ใช้ทั้งคลิป หรือใส่รายฉาก scenes[i].safe · ปากต้องอยู่เหนือเส้นนี้ ถ้าไม่พอ ยกตัวขึ้นเองแล้วจางขอบล่างที่ลอย
// stand = เส้นที่เท้าแตะ (px) เช่นแนวถนนของ Animation: ตัวยืนบนเส้นนี้ทั้งตัว ไม่ลงไปหลัง Sub · ไม่ใส่ = ยืนที่ขอบล่างจอแบบเดิม
// half = ขอบล่างรูปท่าครึ่งตัว (px) เช่นกลางแถบคำบรรยาย = นั่งบนแถบ ขอบล่างจางหาย · ไม่ใส่ = ขอบล่างจอแบบเดิม
// scenes[i].floor = ตาต้องอยู่ต่ำกว่าเส้นนี้ (ฉากที่มีแผงภาพบังครึ่งบน) · ค่าทั้งสองค่อย ๆ เลื่อนรอบรอยต่อฉาก ตัวจึงไม่กระโดด
// av = {pose, x (กึ่งกลาง % ของจอ), w (กว้าง px), flip, talk, enter: 'fade'|'walk'} หรือ null (ฉากนี้ไม่มีตัวการ์ตูน)
// ท่าเหมือนกันติดกัน = ตัวเดิมต่อเนื่อง (ย้ายที่ = ลอยไป · หันกลับด้าน = หันตัว) · ต่างท่า = จางสลับ · ไม่มีก่อนหน้า = จางเข้า หรือเดินเข้า
(() => {
  const W = 1080, H = 1920;
  const XF = 0.5, FADE = 0.4, GLIDE = 0.6;                 // จางสลับท่า 0.5 วิ (แบบชงกาแฟ) · จางเข้า/ออก · ลอยย้ายที่
  const WALK = 1.6, STEP = 0.3, BOB = 0.025, TILT = 2.5;   // เดินเข้า (ผู้ใช้เลือกแบบ ก ต่อ 143): ก้าวละ 0.3 วิ เด้ง 2.5% ความสูง เอียง ±2.5° ขยับ 12 ครั้ง/วิ แบบอนิเมะ
  const SINK = 0.02, FOOT = 140;                             // ท่าครึ่งตัว: ขอบล่างรูปจมใต้จอนิดหน่อย · ท่าเต็มตัว: เท้าสูงจากขอบล่าง 140 px
  const ease = (p) => { p = Math.min(1, Math.max(0, p)); return p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2; };
  const QUIET = { talk: 0, mouth: 0, phrase: 0 };
  const LIFT_GAP = 40, EDGE_FADE = 140;
  let ST = null, RUNS = [], IM = {}, P = {}, SIG = null, CV = [], SAFE = H, BOX = {}, STAND = null, HALF = null;
  // เต็มตัว: เท้าแตะ stand · ครึ่งตัว: ขอบล่างรูปอยู่ที่ half (เช่นกลางแถบคำบรรยาย = นั่งอยู่บนแถบ) · ไม่ใส่ = ขอบล่างจอแบบเดิม
  const base = (pz, hh) => (pz.full ? (STAND != null ? STAND - hh : H - FOOT - hh) : HALF != null ? HALF - hh : H - hh * (1 - SINK));

  window.avatarBuild = async ({ poses, scenes, env, gl, m, safe, stand, half }) => {
    CV = [gl, m]; RUNS = []; ST = null; SAFE = Number.isFinite(safe) ? safe : H; STAND = Number.isFinite(stand) ? stand : null; HALF = Number.isFinite(half) ? half : null;
    if (!scenes.some((s) => s.av)) { CV.forEach((c) => (c.style.display = 'none')); return true; }
    CV.forEach((c) => (c.style.display = ''));
    globalThis.AV_SWAY_SPEED = 2;
    P = poses; IM = {};
    for (const [k, p] of Object.entries(poses)) { const im = new Image(); im.src = p.url; await im.decode(); IM[k] = im; }
    for (const [k, im] of Object.entries(IM)) {      // ขอบตัวจริง (ไม่นับพื้นใส) เป็นสัดส่วนของรูป ใช้หาที่ว่างให้ตัวการ์ตูน
      const w = 200, h = Math.max(1, Math.round(w * im.naturalHeight / im.naturalWidth)), c = new OffscreenCanvas(w, h), x = c.getContext('2d'); x.drawImage(im, 0, 0, w, h);
      const d = x.getImageData(0, 0, w, h).data; let l = w, r = 0, tp = h; for (let y = 0; y < h; y++) for (let q = 0; q < w; q++) if (d[(y * w + q) * 4 + 3] > 40) { if (q < l) l = q; if (q > r) r = q; if (y < tp) tp = y; }
      BOX[k] = { l: l / w, r: (r + 1) / w, t: tp / h };
    }
    ST = AvatarRT.createStage(gl, m); if (!ST.ok) return false;
    SIG = env && env.length ? AvatarRT.signals(env, 1) : null;
    let prev = null;
    scenes.forEach((s) => {
      const v = s.av; if (!v) { prev = null; return; }
      const part = { ...v, a: s.a, b: s.b, safe: Number.isFinite(s.safe) ? s.safe : SAFE, floor: Number.isFinite(s.floor) ? s.floor : 0 };
      if (prev && prev.pose === v.pose) { prev.b = s.b; prev.parts.push(part); return; }
      const r = { pose: v.pose, a: s.a, b: s.b, parts: [part], after: !!prev, before: false };
      if (prev) prev.before = true; RUNS.push(r); prev = r;
    });
    for (const r of RUNS) {
      const turns = []; for (let k = 1; k < r.parts.length; k++) if (!!r.parts[k].flip !== !!r.parts[k - 1].flip) turns.push({ at: Math.max(0, r.parts[k].a - r.a - 0.4) });
      r.turn = r.parts[0].flip || turns.length ? { from: r.parts[0].flip ? 1 : 0, turns, px: 0.5 } : null;
      r.walk = !r.after && r.parts[0].enter === 'walk';
      r.ts = r.a - (r.after ? XF / 2 : 0); r.te = r.b + (r.before ? XF / 2 : 0.2);
      r.fi = r.after ? XF : r.walk ? 0 : FADE; r.fo = r.before ? XF : FADE;
      prepare(r);
    }
    return true;
  };

  // เตรียมรูปไว้ก่อน (เติมรูใต้แขน/หาตา ทำครั้งเดียว) เฟรมแรกจะได้ไม่ช้า
  const prepare = (r) => ST.prepare(r.pose, IM[r.pose], P[r.pose].rig);

  // ที่วางตามเวลา: ลอยจากที่เดิมไปที่ใหม่รอบรอยต่อฉาก
  function place(r, t) {
    const ps = r.parts; let x = ps[0].x, w = ps[0].w, safe = ps[0].safe, floor = ps[0].floor;
    for (let j = 1; j < ps.length; j++) { const g = ease((t - (ps[j].a - GLIDE / 2)) / GLIDE); x += (ps[j].x - ps[j - 1].x) * g; w += (ps[j].w - ps[j - 1].w) * g; safe += (ps[j].safe - ps[j - 1].safe) * g; floor += (ps[j].floor - ps[j - 1].floor) * g; }
    let bob = 0, tilt = 0;
    if (r.walk) {
      const tq = Math.floor(t * 12) / 12, q = Math.min(1, Math.max(0, (tq - r.a) / WALK));
      const from = ps[0].x < 50 ? -30 : 130, e = q < 0.85 ? (q / 0.85) * 0.93 : 0.93 + 0.07 * (1 - Math.pow(1 - (q - 0.85) / 0.15, 2));
      x = from + (x - from) * e;
      if (tq >= r.a && tq < r.a + WALK) { const ph = (tq - r.a) / STEP; bob = -BOB * Math.abs(Math.sin(Math.PI * ph)); tilt = TILT * Math.sin(Math.PI * ph); }
    }
    return { x, w, bob, tilt, safe, floor };
  }

  // กรอบที่ตัวการ์ตูนกินบนจอ (ตอนยืนนิ่งในฉาก) {x0, x1, y0} — ใช้จัดภาพในฉากให้ไม่ซ้อนกับตัว
  window.avatarBox = (v, safe = SAFE, floor = 0) => {
    const im = IM[v.pose], pz = P[v.pose], b = BOX[v.pose]; if (!im || !b) return null;
    const iw = im.naturalWidth, ih = im.naturalHeight, s = v.w / iw, hh = ih * s, ox = (v.x / 100) * W - (iw * s) / 2, J = pz.rig.joints;
    let oy = base(pz, hh);
    const mouthY = oy + Math.max(J.mouthL?.[1] ?? 0, J.mouthR?.[1] ?? 0) * hh, eyeY = oy + Math.min(J.eyeL?.[1] ?? 1, J.eyeR?.[1] ?? 1) * hh;
    const lift = Math.max(0, mouthY - (safe - LIFT_GAP)), drop = Math.max(0, floor - eyeY); oy += drop > 0 ? drop : -lift;
    const mv = Object.values(pz.rig.arms || {}).some((x) => x === 'wave' || x === 'sway') ? v.w * 0.05 : 0;      // มือโบก/แกว่งออกนอกรูปนิ่งได้ เผื่อที่
    const L = ox + b.l * iw * s - mv, R = ox + b.r * iw * s + mv; const y1 = oy + hh, full = !!pz.full; return v.flip ? { x0: 2 * ((v.x / 100) * W) - R, x1: 2 * ((v.x / 100) * W) - L, y0: oy + b.t * hh - mv, y1, full } : { x0: L, x1: R, y0: oy + b.t * hh - mv, y1, full };
  };

  window.avatarRender = (t) => {
    if (!ST) return;
    ST.clear(); let tilt = 0, origin = '50% 100%', cut = null;
    for (const r of RUNS) {
      if (t < r.ts || t >= r.te) continue;
      let al = r.fi ? ease((t - r.ts) / r.fi) : 1; al *= ease((r.te - t) / r.fo);
      if (al <= 0.001) continue;
      const im = IM[r.pose], pz = P[r.pose], iw = im.naturalWidth, ih = im.naturalHeight, at = place(r, t);
      const s = at.w / iw, hh = ih * s, ox = (at.x / 100) * W - (iw * s) / 2;
      let oy = base(pz, hh) + at.bob * hh;
      const J = pz.rig.joints, mouthY = oy + Math.max(J.mouthL?.[1] ?? 0, J.mouthR?.[1] ?? 0) * ih * s, eyeY = oy + Math.min(J.eyeL?.[1] ?? 1, J.eyeR?.[1] ?? 1) * ih * s;
      const lift = Math.max(0, mouthY - (at.safe - LIFT_GAP)), drop = Math.max(0, at.floor - eyeY);
      if (drop > 0) oy += drop; else if (lift > 0) { oy -= lift; cut = Math.max(cut ?? 0, oy + hh - (pz.full ? hh * 0.3 : 0)); }
      else if (HALF != null && !pz.full) cut = Math.max(cut ?? 0, oy + hh);      // ครึ่งตัวบนแถบคำบรรยาย: ขอบล่างจางหาย ไม่เห็นขอบรูปตัด
      if (at.tilt) { tilt = at.tilt; origin = `${(at.x / 100) * W}px ${Math.min(H, oy + hh)}px`; }
      const sig = (tl) => { const ta = tl + r.a, p = r.parts.find((x) => ta < x.b) ?? r.parts[r.parts.length - 1]; return p.talk && SIG ? SIG(ta) : QUIET; };
      ST.draw({ key: r.pose, img: im, rig: pz.rig, view: { s, ox, oy }, t: t - r.a, dur: r.b - r.a, sig, alpha: al, turn: r.turn,
        ti: r.fi ? ['fade', r.fi] : null, to: ['fade', r.fo], tr: t - r.a });
    }
    const mask = cut ? `linear-gradient(to bottom, #000 ${Math.round(cut - EDGE_FADE)}px, transparent ${Math.round(cut - 4)}px)` : '';
    for (const c of CV) { c.style.transformOrigin = origin; c.style.transform = tilt ? `rotate(${tilt}deg)` : ''; c.style.webkitMaskImage = mask; c.style.maskImage = mask; }
  };
})();
