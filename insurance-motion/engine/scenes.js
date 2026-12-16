// ชนิดฉาก · ทุกฉาก (g, S, K) → tick(t) โดย t = วินาทีในฉาก
// K.at[k] = เวลาที่เริ่มพูดวลีที่ k · K.T(k) = เวลาเริ่มวลีที่ k (ไม่มี = แบ่งเท่า ๆ กัน) · K.sfx(เหตุการณ์ใน CUE ของ sound.js, เวลา)
const need = (S, keys) => keys.forEach((k) => { if (S[k] == null || S[k] === '') problem(`${NOW}: ฉากชนิด "${S.scene}" ต้องมี "${k}"`); });
const arr = (v, name, min, max, keys) => { if (!Array.isArray(v) || v.length < min || v.length > max) { problem(`${NOW}: "${name}" ต้องเป็นรายการ ${min}–${max} อัน`); return []; }
  v.forEach((x, i) => { if (keys) { if (!x || typeof x !== 'object') problem(`${NOW}: "${name}" อันที่ ${i + 1} ต้องเป็น { ${keys.map((k) => `"${k}": ...`).join(', ')} }`); else keys.forEach((k) => { if (!isText(x[k])) problem(`${NOW}: "${name}" อันที่ ${i + 1} ต้องมี "${k}" เป็นข้อความ`); }); } else if (!isText(x)) problem(`${NOW}: "${name}" อันที่ ${i + 1} ต้องเป็นข้อความ`); });
  return v; };
const isText = (x) => (typeof x === 'string' && x.trim() !== '') || Number.isFinite(x);
// at / ...At ทุกช่อง = เลขวลี เริ่มที่ 0 และต้องมีวลีนั้นจริง
const checkAt = (o, n) => { if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) { if (/^at$|At$/.test(k) && v != null) { if (!Number.isInteger(v) || v < 0 || v >= n) problem(`${NOW}: "${k}" ต้องเป็นเลขวลี 0 ถึง ${n - 1} (ฉากนี้มี ${n} วลี)`); } else checkAt(v, n); } };
// จังหวะของรายการ n ชิ้น: ระบุ at เองได้ ไม่งั้นชิ้นสุดท้ายตรงกับวลีสุดท้ายย้อนขึ้นมา
const beats = (n, K, list) => Array.from({ length: n }, (_, i) => (list?.[i]?.at != null ? K.T(list[i].at) : K.at.length >= n ? K.at[K.at.length - n + i] : 0.35 + (i * Math.max(1, K.dur - 1.3)) / n));

let PHOTO_ID = 0;
const SCENES = {
  // ภาพใหญ่ชิ้นเดียว + ป้าย + เครื่องหมาย
  show(g, S, K) {
    need(S, ['art']); const side = S.art2, drive = ['car', 'car2', 'motorcycle', 'ambulance'].includes(S.art);
    const a = artAt(g, S.art, side ? 320 : CX, GROUND, { h: S.h ?? 560, maxW: side ? 400 : 720 }), b = side && artAt(g, side, 770, GROUND, { h: S.h2 ?? 480, maxW: 360 });
    const tb = K.T(S.art2At ?? 1); if (b) K.sfx('pop', tb);
    const tl = K.T(S.labelAt ?? 1), l = S.label && pill(g, CX, GROUND - Math.max(a.h, b?.h ?? 0) - 78, S.label, { size: 50, maxW: 760 }); if (l) K.sfx('pop', tl);
    const tm = K.T(S.markAt ?? K.at.length - 1), m = S.mark && mark(g, S.mark); if (m) K.sfx(S.mark, tm);
    const mx = clamp(a.x + a.w / 2 - 12, 200, 900), my = GROUND - a.h * .86;
    return (t) => {
      if (drive) { const x = lerp(-420, a.x, eo(prog(t, .1, 1.1))); put(a.g, x, GROUND); a.tick(t, x); } else { a.pop(t, .15, .6); a.tick(t, 0); }
      if (b) { b.pop(t, tb); b.tick(t); }
      l && l.pop(t, tl); m && put(m, mx, my, back(prog(t, tm, .45)) * (1.15 + .04 * Math.sin(t * 5)), 0, prog(t, tm, .1));
    };
  },
  // รูปจริง (Skill 5 / รูปของผู้ใช้) ครึ่งจอในกรอบมุมมน ซูมเข้าช้า ๆ + ป้าย + เครื่องหมาย (Skill 6 ผู้ใช้สั่ง 16 ธ.ค.) · fit "contain" = เห็นครบทั้งรูป (เอกสาร ภาพหน้าจอ)
  photo(g, S, K) {
    need(S, ['image']); const im = IMGS[S.image]; if (!im) { if (S.image) problem(`${NOW}: ไม่พบรูป "${S.image}" ในโฟลเดอร์ ภาพ`); return () => {}; }
    if (S.fit != null && S.fit !== 'cover' && S.fit !== 'contain') problem(`${NOW}: "fit" ใช้ได้: cover (เต็มกรอบ) หรือ contain (เห็นครบทั้งรูป)`);
    const top = S.title ? 470 : 300, bot = GROUND - 40, BW = 960, BH = bot - top, cy = (top + bot) / 2, id = `photo${++PHOTO_ID}`, contain = S.fit === 'contain';
    const card = G(g); rect(card, -BW / 2 - 12, -BH / 2 - 12, BW + 24, BH + 24, C.surface, 46); const cp = el('clipPath', { id }, card); rect(cp, -BW / 2, -BH / 2, BW, BH, '#000', 34);
    const box = G(card, { 'clip-path': `url(#${id})` }); if (contain) rect(box, -BW / 2, -BH / 2, BW, BH, C === THEMES.dark ? C.border : C.soft);
    const k = Math.min((BW - 40) / im.w, (BH - 40) / im.h), w = contain ? im.w * k : BW, h = contain ? im.h * k : BH, zoom = G(box); el('image', { href: im.url, x: -w / 2, y: -h / 2, width: w, height: h, preserveAspectRatio: contain ? 'none' : 'xMidYMid slice' }, zoom);      // เต็มกรอบด้วย slice ขนาดที่วัดได้ = กรอบพอดี (ตัวการ์ตูนหาที่ยืนถูก)
    const tl = K.T(S.labelAt ?? 1), l = S.label && pill(g, CX, bot - 70, S.label, { size: 50, maxW: 820 }); if (l) K.sfx('pop', tl);
    const tm = K.T(S.markAt ?? K.at.length - 1), m = S.mark && mark(g, S.mark); if (m) K.sfx(S.mark, tm); K.sfx('pop', .15);
    return (t) => {
      put(card, CX, cy, .9 + .1 * eo(prog(t, .1, .5)), 0, prog(t, .1, .25)); if (!contain) put(zoom, 0, 0, 1 + .07 * prog(t, .1, Math.max(1, K.dur)));
      l && l.pop(t, tl); m && put(m, CX + BW / 2 - 70, top + 70, back(prog(t, tm, .45)) * (1.15 + .04 * Math.sin(t * 5)), 0, prog(t, tm, .1));
    };
  },
  // เหตุกับรถที่อธิบายกลไกให้เห็น (ผู้ใช้ 16 ธ.ค.: ภาพต้องตรงบท ไม่ใช่รูปรถเฉย ๆ) · event: tire ยางระเบิด | engine เครื่องพัง ควันขึ้น | fire ไฟไหม้เอง | fall ของหล่นใส่หลังคา | flood น้ำท่วม
  carcase(g, S, K) {
    const EV = ['tire', 'engine', 'fire', 'fall', 'flood'], ev = S.event; if (!EV.includes(ev)) { problem(`${NOW}: "event" ใช้ได้: ${EV.join(', ')}`); return () => {}; }
    if (S.art != null && !['car', 'car2'].includes(S.art)) problem(`${NOW}: "art" ของ carcase ใช้ได้แค่ car หรือ car2 (ตำแหน่งยาง ฝากระโปรง หลังคา คิดจากรูปรถเก๋ง)`);
    const t0 = K.T(S.at ?? 1), drive = ev === 'tire' || ev === 'engine', X = CX, body = G(g), a = artAt(body, ['car', 'car2'].includes(S.art) ? S.art : 'car', 0, 0, { h: 300, maxW: 720 }), k = a.s;
    const ent = clamp(t0 - .05, .25, 1), e0 = Math.max(0, t0 - .05 - ent), xAt = (t) => lerp(-420, X - 40, eo(prog(t, e0, ent))) + Math.max(0, Math.min(t, t0) - e0 - ent) * 14;      // รถเข้าจอทันเกิดเหตุเสมอ แม้ at = 0
    const fw = { x: 130 * k, y: -42 * k }, hood = { x: 160 * k, y: -112 * k }, roof = { x: -4 * k, y: -190 * k };
    const fx = G(g), puffs = [], bits = [], star = (p, r, cs) => { const q = G(p); cs.forEach((c, j) => { let d = ''; const R = r * (1 - j * .3); for (let i = 0; i < 18; i++) { const rr = R * (i % 2 ? .5 : 1), A = (i / 18) * 6.283; d += `${i ? 'L' : 'M'}${n2(rr * Math.cos(A))} ${n2(rr * Math.sin(A))}`; } path(q, d + 'Z', c); }); return q; };
    const smoke = (n, col) => { for (let i = 0; i < n; i++) puffs.push({ e: circ(fx, 0, 0, 30, col), i }); };
    let boom = null, flat = null, dent = null, fire = null, nut = null, tree = null, water = null, warn = null;
    if (ev === 'tire') { boom = star(fx, 120, [C.bad, C.warn, '#ffffff']); flat = el('ellipse', { rx: 50 * k, ry: 24 * k, fill: INK }, fx); for (let i = 0; i < 9; i++) bits.push({ e: rect(fx, -16, -6, 30 + (i % 3) * 10, 12, i % 2 ? INK : '#5f6b7a', 5), vx: (i - 4) * 70 + 60, vy: -380 - ((i * 53) % 220), r: i * 47 }); smoke(4, '#c9ced6'); K.sfx('crash', t0); }
    if (ev === 'engine') { smoke(9, '#9aa6b5'); warn = G(g); path(warn, 'M0 -66 L60 40 H-60 Z', C.warn, { stroke: '#ffffff', 'stroke-width': 10, 'stroke-linejoin': 'round' }); rect(warn, -7, -30, 14, 40, INK, 6); circ(warn, 0, 24, 8, INK); K.sfx('warn', t0); }
    if (ev === 'fire') { smoke(8, '#6b7280'); fire = artAt(fx, 'fire', 0, 0, { h: 300 }); K.sfx('bad', t0); }
    if (ev === 'fall') { tree = artAt(g, 'tree', 0, GROUND, { h: 760, maxW: 520 }); tree.x = Math.max(270, X - 300 * k); /* ต้นไม้อยู่ในจอทั้งต้น: ส่วนที่ล้นขอบจะโผล่กลับมาตอนภาพถูกย่อหลบตัวการ์ตูน */ g.insertBefore(tree.g, body); nut = G(fx); circ(nut, 0, 0, 30, '#7a5a43'); circ(nut, -9, -9, 8, '#9b7a5c'); boom = star(fx, 90, [C.warn, '#ffffff']); dent = path(fx, '', sh(C.primary, .45)); K.sfx('crash', t0); }
    if (ev === 'flood') { water = G(g, { 'data-floor': 1 }); g.insertBefore(water, body); K.sfx('warn', t0); }
    const wv = water && path(water, '', mix(C.primary, '#7fb7e6', .55), { opacity: .82 }), wv2 = water && path(water, '', mix(C.primary, '#ffffff', .6), { opacity: .5 });
    const tl = K.T(S.labelAt ?? Math.min(K.at.length - 1, (S.at ?? 1) + 1)), l = S.label && pill(g, CX, GROUND - 300 * k * 1.25 - 90, S.label, { size: 50, maxW: 760, fill: C.bad, ink: C.surface }); if (l) K.sfx('pop', tl);
    const tm = K.T(S.markAt ?? K.at.length - 1), m = S.mark && mark(g, S.mark); if (m) K.sfx(S.mark, tm);
    return (t) => {
      const after = t - t0, hit = after >= 0, u = eo(prog(t, .1, 1.1));
      // รถ: วิ่งเข้ามา (tire/engine วิ่งต่อจนเกิดเหตุ) หรือจอดนิ่งขยับเบา ๆ
      const slide = hit ? 46 * eo(prog(after, 0, .7)) : 0;
      let x = drive ? xAt(t) + slide : X, y = GROUND, rot = 0, dist = drive ? x + Math.min(t, t0) * 260 + slide * 2.6 : 0;
      if (ev === 'tire' && hit) { rot = 3.2 * eo(prog(after, 0, .25)) + Math.sin(after * 18) * 1.4 * (1 - prog(after, 0, .9)); y += 10 * eo(prog(after, 0, .25)); }
      if (ev === 'engine' && hit) rot = Math.sin(after * 30) * 1.2 * (1 - prog(after, 0, .8));
      if (ev === 'fall' && hit) y += 8 * Math.sin(Math.min(after, .3) / .3 * Math.PI);
      if (ev === 'flood') y -= hit ? (Math.sin(t * 2) * 14 + 10) * prog(after, .8, 1) : 0;
      put(body, x, y, 1, rot, drive ? 1 : prog(t, .05, .3)); a.tick(t, ev === 'tire' && hit ? dist - Math.max(0, after - .7) * 0 : dist);
      put(fx, x, y, 1, rot, 1);
      if (ev === 'tire') { put(boom, fw.x, fw.y, hit ? back(prog(after, 0, .18)) * (1 - prog(after, .35, .25)) : 0, after * 40, hit ? 1 - prog(after, .4, .2) : 0); put(flat, fw.x, fw.y + 22 * k, 1, 0, hit ? prog(after, .05, .1) : 0); flat.setAttribute('transform', `translate(${n2(fw.x)} ${n2(fw.y + 26 * k)})`);
        bits.forEach((b) => { const q = Math.max(0, after); const on = hit && after < 1.1; b.e.setAttribute('display', on ? '' : 'none'); b.e.setAttribute('transform', `translate(${n2(fw.x + b.vx * q)} ${n2(Math.min(-4, fw.y + b.vy * q + 900 * q * q))}) rotate(${n2(b.r + q * 500)})`); b.e.setAttribute('opacity', on ? n2(1 - prog(after, .7, .4)) : 0); }); }
      if (ev === 'fall') { const ty = -GROUND - 120, q = prog(t, t0 - .55, .55), bx = hit ? roof.x - 260 * eo(prog(after, 0, .9)) : roof.x, by = hit ? roof.y - 30 - 260 * Math.sin(prog(after, 0, .9) * Math.PI) + 700 * prog(after, .45, .6) ** 2 : lerp(ty, roof.y - 30, q * q);
        const nOn = t > t0 - .6 && after < 1.05; nut.setAttribute('display', nOn ? '' : 'none'); put(nut, bx, Math.min(-30, by), 1, t * 200, nOn ? 1 - prog(after, .8, .25) : 0); put(boom, roof.x, roof.y, hit ? back(prog(after, 0, .18)) * (1 - prog(after, .3, .25)) : 0, 0, hit ? 1 : 0); dent.setAttribute('d', hit ? `M${n2(roof.x - 70 * k)} ${n2(roof.y + 2)} Q${n2(roof.x)} ${n2(roof.y + 26 * k * eo(prog(after, 0, .2)))} ${n2(roof.x + 70 * k)} ${n2(roof.y + 2)} Z` : ''); tree.tick(t); put(tree.g, tree.x + Math.sin(t * 1.5) * 2, GROUND, 1, Math.sin(t * 1.2) * 1.2); }
      if (ev === 'fire') { const gr = hit ? eo(prog(after, 0, 1.6)) : 0; put(fire.g, hood.x - 20 * k, hood.y + 40 * k, .25 + .75 * gr, 0, hit ? 1 : 0); fire.tick(t); }
      if (warn) put(warn, x + hood.x - 40, GROUND - 320 * k * 1.12 + Math.sin(t * 3) * 6, hit ? back(prog(after, .2, .4)) : 0, 0, hit ? (Math.floor(after * 3) % 2 ? .55 : 1) : 0);
      puffs.forEach((p) => { const on = hit && (ev !== 'tire' || after < 1.6), q = ((Math.max(0, after) * .45 + p.i / Math.max(1, puffs.length)) % 1), src = ev === 'tire' ? fw : hood;
        p.e.setAttribute('cx', n2(src.x + (ev === 'tire' ? -q * 160 : Math.sin(q * 6 + p.i) * 30 - q * 60))); p.e.setAttribute('cy', n2(src.y - (ev === 'fire' ? 120 * k : 0) - q * (ev === 'tire' ? 60 : ev === 'fire' ? 300 : 380))); p.e.setAttribute('r', n2((ev === 'tire' ? 26 : 34) + q * (ev === 'fire' ? 80 : 60))); p.e.setAttribute('opacity', on ? n2((1 - q) * (ev === 'fire' ? .75 : .6) * prog(after, 0, .3)) : 0); });
      if (water) { const lv = GROUND - 150 * k * eo(prog(after, 0, 2.2)) * (hit ? 1 : 0) - (hit ? 0 : -20); const wb = GROUND + 104; let d = `M0 ${wb}`, d2 = ''; for (let xx = 0; xx <= W; xx += 30) { const yy = n2(lv + Math.sin(xx / 70 + t * 3) * 10); d += ` L${xx} ${yy}`; d2 += `${xx ? 'L' : 'M'}${xx} ${yy}`; } wv.setAttribute('d', d + ` L${W} ${wb} Z`); /* น้ำท่วมถึงขอบถนน ไม่ลงไปถึงขอบจอล่าง */ wv2.setAttribute('d', d2 + ` L${W} ${n2(lv + 16)} L0 ${n2(lv + 16)} Z`); }
      l && l.pop(t, tl); m && put(m, clamp(x + 260 * k * .9, 200, 900), GROUND - 300 * k * 1.05, back(prog(t, tm, .45)) * (1.15 + .04 * Math.sin(t * 5)), 0, prog(t, tm, .1));
    };
  },
  // รถวิ่งมาชน: hit = car2 | tree | pole | motorcycle
  crash(g, S, K) {
    const hit = S.hit ?? 'car2', moving = hit === 'car2' || hit === 'motorcycle', shake = G(g);
    const th = K.T(S.at ?? 1) + .1, d1 = Math.min(th, 1.3);
    const a = artAt(shake, 'car', 0, GROUND, { h: 250, maxW: 480 }), z = artAt(shake, 'carcrash', 0, GROUND, { h: 320, maxW: 480 });
    const o = artAt(shake, hit, 0, GROUND, { h: moving ? 250 : 500, maxW: 470, flip: moving });
    const xa = moving ? 295 : 330, xo = moving ? (hit === 'motorcycle' ? 735 : 785) : 640;
    const boom = G(g); const star = (r, c) => { let d = ''; for (let i = 0; i < 20; i++) { const R = r * (i % 2 ? .52 : 1), A = (i / 20) * 6.283; d += `${i ? 'L' : 'M'}${n2(R * Math.cos(A))} ${n2(R * Math.sin(A))}`; } return path(boom, d + 'Z', c); };
    star(170, C.bad); star(118, C.warn); star(64, '#ffffff');
    const bits = Array.from({ length: 12 }, (_, i) => { const e = rect(g, -10, -7, 20 + (i % 3) * 8, 14, [C.primary, C.warn, '#9aa6b5'][i % 3], 3); return { e, vx: (i - 5.5) * 62, vy: -330 - ((i * 71) % 240), r: i * 70 }; });
    const cx = moving ? 540 : 590, cy = GROUND - 130;
    const l = S.label && pill(g, CX, GROUND - 560, S.label, { size: 50, maxW: 760, fill: C.bad, ink: C.surface }), tl = K.T(S.labelAt ?? 2);
    K.sfx('crash', th); if (l) K.sfx('pop', tl);
    return (t) => {
      const u = prog(t, th - d1, d1), after = t - th, rec = eo(prog(t, th, .5));
      const x = lerp(-320, xa, u * u * .35 + u * .65) - rec * 26; put(a.g, x, GROUND, 1, 0, after < 0 ? 1 : 0); put(z.g, x, GROUND, 1, 0, after < 0 ? 0 : 1); a.tick(t, x); z.tick(Math.max(0, after));
      const ox = moving ? lerp(1400, xo, u * u * .35 + u * .65) + rec * 26 : xo; put(o.g, ox, GROUND, 1, moving ? 0 : 7 * rec); o.tick(t, -ox);
      const k = after < 0 ? 0 : Math.exp(-after * 6); shake.setAttribute('transform', `translate(${n2(Math.sin(t * 70) * 16 * k)} ${n2(Math.cos(t * 83) * 9 * k)})`);
      put(boom, cx, cy, after < 0 ? 0 : back(prog(after, 0, .25)) * 1.1, after * 20, after < 0 ? 0 : 1 - prog(after, .35, .35));
      for (const b of bits) { const q = Math.max(0, after), y = Math.min(cy + b.vy * q + 620 * q * q, GROUND - 8), land = (-b.vy + Math.sqrt(b.vy * b.vy + 4 * 620 * 122)) / 1240, qq = Math.min(q, land); put(b.e, cx + b.vx * qq, y, 1, b.r + qq * 400, after < 0 ? 0 : 1); }
      l && l.pop(t, tl);
    };
  },
  // เทียบซ้าย-ขวา
  compare(g, S, K) {
    const sides = [S.left, S.right].map((x, i) => { if (!x?.label || !x?.art) problem(`${NOW}: "${i ? 'right' : 'left'}" ต้องมี art และ label`); return x ?? {}; });
    const P = sides.map((x, i) => {
      const t0 = x.at != null ? K.T(x.at) : i ? K.T(Math.max(1, Math.ceil(K.at.length / 2))) : .15, c = G(g), cx = i ? 800 : 280, tone = x.mark ? toneOf(x.mark) : C.primary;
      // การ์ดสูงพอดีภาพ (ภาพกว้างอย่างรถ ไม่เหลือที่ว่างครึ่งการ์ด) · เครื่องหมายอยู่มุมการ์ด ไม่ทับภาพ (ผู้ใช้ 16 ธ.ค.)
      const D = ART[x.art] ?? IMGS[x.art] ?? { w: 300, h: 400 }, ah = D.h * Math.min(400 / D.h, 390 / D.w), top = Math.max(-340, 206 - ah - 92 - (x.note ? 66 + (x.mark ? 34 : 0) : 0)), mid = (top + 340) / 2;
      rect(c, -235, top, 470, 340 - top, C.surface, 40); rect(c, -235, 206, 470, 134, x.mark ? softOf(x.mark) : C.soft, 40); rect(c, -235, 206, 470, 60, x.mark ? softOf(x.mark) : C.soft);
      const ny = top + 58 + (x.note && x.mark ? 34 : 0), nb = x.note && textBox(c, 0, ny, x.note, { size: 40, maxW: x.mark ? 330 : 410, fill: C.muted, w: 600, lines: 1, min: 26 }); /* note บรรทัดเดียวเสมอ (ยาว = ตัวเล็กลง) ภาพไม่ทับ */ const t = textBox(c, 0, 274, x.label, { size: 50, maxW: 420, fill: C.text });
      // มีเครื่องหมาย = ข้อความ note แคบลงและเลื่อนลง ไม่ให้เครื่องหมายบัง
      const by = nb ? ny + (nb.h ?? 50) / 2 + 20 : top + 24; backing(c, 0, by, 422, 184 - by); const a = artAt(c, x.art ?? 'policy', 0, 176, { h: 400, maxW: 390 }); const m = x.mark && mark(c, x.mark); const tm = t0 + .55;
      K.sfx('pop', t0); if (m) K.sfx(x.mark, tm);
      return (q) => { const k = eo(prog(q, t0, .6)); put(c, cx + (i ? 1 : -1) * 620 * (1 - k), MID - mid + Math.sin(q * 1.4 + i) * 5, 1); a.tick(q); m && put(m, 200, top + 24, back(prog(q, tm, .4)) * 1.15, 0, prog(q, tm, .1)); };
    });
    return (t) => P.forEach((f) => f(t));
  },
  // ค่าใช้จ่ายก้อนเดียว แบ่งเป็น "คุณจ่าย" กับ "ประกันจ่าย" · ใส่ตัวเลขจริงหรือไม่ใส่ก็ได้
  split(g, S, K) {
    const you = S.you ?? {}, ins = S.insurer ?? {}; const real = Number(you.value) > 0 && Number(ins.value) > 0;
    if (!real && (you.value != null || ins.value != null)) problem(`${NOW}: "split" ถ้าใส่ตัวเลข ต้องใส่ value ทั้ง you และ insurer`);
    const share = clamp(real ? you.value / (+you.value + +ins.value) : .24, .06, .94), bw = 800, gap = 34, x0 = CX - bw / 2, y0 = 650, h = 130;
    const t1 = K.T(S.at ?? 1), tot = G(g); const tl = textBox(g, CX, y0 - 60, S.total?.label ?? 'ค่าเสียหายทั้งหมด', { size: 46, maxW: 780 });
    const A = rect(tot, 0, y0, 10, h, C.bad, 24), B = rect(tot, 0, y0, 10, h, C.primary, 24), full = rect(tot, x0, y0, bw, h, C.muted, 24);
    const pa = artAt(g, 'worried', 265, GROUND, { h: 370 }), pb = artAt(g, 'shield', 790, GROUND, { h: 330 });
    const wa = line(g, '', C.bad, 10), wb = line(g, '', C.primary, 10);
    const la = pill(g, 265, 866, (you.label ?? 'คุณจ่ายเอง') + (real ? ` ${fmt(you.value)}` : ''), { size: 44, maxW: 440, fill: C.bad, ink: C.surface }), lb = pill(g, 775, 866, (ins.label ?? 'ประกันจ่าย') + (real ? ` ${fmt(ins.value)}` : ''), { size: 44, maxW: 440, fill: C.primary, ink: C.onPrimary });
    const dots = [0, 1, 2, 3, 4, 5].map((i) => circ(g, 0, 0, 11, i < 3 ? C.bad : C.primary)); K.sfx('coin', t1 + .35);
    // why = ภาพเงื่อนไขก่อนแยกเงิน เช่น "ถ้าไม่มีคู่กรณี" = รถเราคันเดียว + รถอีกคันจาง ๆ ถูกกากบาท · ไม่ปล่อยแท่งว่างรอ (ผู้ใช้ 16 ธ.ค.)
    const W0 = S.why, wy = W0 && G(g), wt = W0 && K.T(W0.at ?? 0), gt = W0 && Math.max(wt + .4, K.T(W0.ghostAt ?? Math.min(1, Math.max(0, (S.at ?? 1) - 1))));      // รถจางขึ้นหลังรถหลักเสมอ
    const wa1 = W0 && artAt(wy, W0.art ?? 'car', 0, 0, { h: 260, maxW: 470 }), wg = W0?.ghost && artAt(wy, W0.ghost, 0, 0, { h: 260, maxW: 420, flip: true }), wx = wg && mark(wy, 'bad'), wl = W0?.label && pill(g, CX, GROUND - 400, W0.label, { size: 52, maxW: 760, fill: C.text, ink: C.surface });
    if (W0) { K.sfx('pop', wt); if (wg) K.sfx('bad', gt + .35); }
    const t0b = W0 ? t1 - .45 : .15;
    return (t) => {
      const k = eio(prog(t, t1, .55)), gw = eo(prog(t, t0b, .6)); show(tl, prog(t, t0b - .05, .3)); show(tot, 1);
      if (W0) { const out = eio(prog(t, t1 - .5, .45)), on = eo(prog(t, wt, .6)), sc = 1 - .35 * out;
        put(wy, CX, GROUND + 260 * out, sc, 0, 1 - out); put(wa1.g, wg ? lerp(-500, -190, on) + Math.sin(t * 2) * 4 : lerp(-500, 0, on), 0, 1, 0, t >= wt ? 1 : 0); wa1.tick(t, t * 200 * (1 - on) + on * 300);
        if (wg) { put(wg.g, 240, 0, 1, 0, .28 * prog(t, gt - .1, .3)); wg.tick(t); put(wx, 240, -130, back(prog(t, gt + .3, .4)) * (1.25 + .04 * Math.sin(t * 5)), 0, prog(t, gt + .3, .1)); }
        if (wl) { wl.pop(t, wg ? gt + .3 : wt + .3); show(wl.g ?? wl, 1 - out); } }
      full.setAttribute('width', n2(bw * gw)); show(full, 1 - prog(t, t1, .2));
      const wA = (bw - gap * k) * share; A.setAttribute('x', x0); A.setAttribute('width', n2(wA)); B.setAttribute('x', n2(x0 + wA + gap * k)); B.setAttribute('width', n2(bw - gap * k - wA)); const on = t >= t1 ? 1 : 0; show(A, on); show(B, on);
      const ca = x0 + wA / 2, cb = x0 + wA + gap + (bw - gap - wA) / 2, kk = prog(t, t1 + .3, .35);
      const da = [ca, y0 + h, 265, 828], db = [cb, y0 + h, 775, 828]; [[wa, da], [wb, db]].forEach(([e, d]) => { e.setAttribute('d', kk > 0 ? `M${n2(d[0])} ${d[1]} L${n2(lerp(d[0], d[2], kk))} ${n2(lerp(d[1], d[3], kk))}` : ''); show(e, kk ? .35 : 0); });
      dots.forEach((e, i) => { const d = i < 3 ? da : db, u = (t * .8 + i / 3) % 1; e.setAttribute('cx', n2(lerp(d[0], d[2], u))); e.setAttribute('cy', n2(lerp(d[1], d[3], u))); show(e, kk < 1 ? 0 : Math.sin(u * 3.14)); });
      la.pop(t, t1 + .4); lb.pop(t, t1 + .6); pa.pop(t, t1 + .45); pb.pop(t, t1 + .65); pa.tick(t);
    };
  },
  // ตัวเลขใหญ่ นับขึ้น
  number(g, S, K) {
    need(S, ['value']); const v = Number(String(S.value).replace(/,/g, '')); if (!Number.isFinite(v)) problem(`${NOW}: "value" ต้องเป็นตัวเลข`);
    const dec = (String(S.value).split('.')[1] ?? '').length, t0 = K.T(S.at ?? Math.max(0, K.at.length - 1)), tone = S.tone ? toneOf(S.tone) : C.primary;
    const a = S.art && artAt(g, S.art, CX, GROUND, { h: 350, maxW: 620 }); const card = G(g); rect(card, -430, -165, 860, 330, C.surface, 48); const yy = a ? 760 : MID;
    const pre = S.prefix ? textBox(card, 0, -108, S.prefix, { size: 46, maxW: 760, fill: C.muted, w: 600, lines: 1 }) : null;
    let size = 190; const uw = S.unit ? tw(S.unit, 72) + 26 : 0; while (size > 80 && tw(fmt(v, dec), size, 800) + uw > 780) size -= 4;
    if (tw(fmt(v, dec), size, 800) + uw > 800) problem(`${NOW}: ตัวเลขกับหน่วยยาวเกินการ์ด ให้ใช้หน่วยสั้นลง เช่น 1.5 "ล้านบาท"`);
    const w = tw(fmt(v, dec), size, 800), nt = el('text', { x: n2(-(w + uw) / 2), y: (pre ? 24 : 0) + size * .36, 'font-size': size, 'font-weight': 800, fill: tone }, card); if (S.unit) el('text', { x: n2(-(w + uw) / 2 + w + 26), y: (pre ? 24 : 0) + size * .36, 'font-size': 72, 'font-weight': 700, fill: C.text }, card).textContent = S.unit;
    K.sfx('count', t0);
    return (t) => { const k = eo(prog(t, t0, .85)), bump = Math.sin(prog(t, t0 + .75, .35) * Math.PI) * .05; nt.textContent = fmt(v * k, dec); put(card, CX, yy, back(prog(t, Math.max(.1, t0 - .25), .45)) + bump, 0, prog(t, Math.max(.1, t0 - .25), .1)); if (a) { a.pop(t, .2); a.tick(t); } };
  },
  // รายการขึ้นทีละข้อตามคำพูด
  list(g, S, K) {
    const it = arr((Array.isArray(S.items) ? S.items : [S.items]).map((x) => (typeof x === 'string' ? { text: x } : x)), 'items', 2, 5, ['text']), n = it.length, rh = Math.min(168, 760 / Math.max(1, n)), y0 = MID - ((n - 1) * rh) / 2, B = beats(n, K, it);
    const R = it.map((x, i) => { const c = G(g); rect(c, -430, -rh / 2 + 10, 860, rh - 20, C.surface, 34); const left = x.art ? (backing(c, -356, -rh * .38, 116, rh * .76), artAt(c, x.art, -356, rh * .32, { h: rh * .62, maxW: 98 })) : null; if (!left && !x.mark) { circ(c, -356, 0, 44, C.primary); textBox(c, -356, 0, String(i + 1), { size: 50, fill: C.onPrimary }); } const m = x.mark && mark(c, x.mark); if (m) put(m, left ? 360 : -356, 0, .86);
      textBox(c, -278, 0, x.text ?? '', { size: 52, maxW: left && x.mark ? 560 : 680, anchor: 'start', lines: rh > 140 ? 2 : 1, lh: 1.25 }); K.sfx('pop', B[i]);
      return (t) => { const k = eo(prog(t, B[i], .5)); put(c, CX + 260 * (1 - k), y0 + i * rh, 1, 0, prog(t, B[i], .2)); left?.tick(t); }; });
    return (t) => R.forEach((f) => f(t));
  },
  // เส้นเวลา เช่น ระยะรอคอย ขั้นตอนตามวัน
  timeline(g, S, K) {
    const pts = arr(S.points, 'points', 2, 4, ['label']), n = pts.length, B = beats(n, K, pts), y0 = 610, dy = 640 / Math.max(1, n - 1), X = 230;
    line(g, `M${X} ${y0} V${y0 + dy * (n - 1)}`, C.surface, 22); const f = line(g, '', C.primary, 22);
    const R = pts.map((p, i) => { const y = y0 + dy * i, d = G(g), c = G(g); circ(d, 0, 0, 40, C.surface); circ(d, 0, 0, 29, p.mark ? toneOf(p.mark) : C.primary); rect(c, 0, -80, 650, 160, C.surface, 34); textBox(c, 36, p.sub ? -28 : 0, p.label ?? '', { size: 50, maxW: p.art ? 430 : 580, anchor: 'start', lines: 1 }); if (p.sub) textBox(c, 36, 36, p.sub, { size: 40, maxW: p.art ? 430 : 580, anchor: 'start', lines: 1, fill: C.muted, w: 600 }); const a = p.art && (backing(c, 560, -66, 150, 132), artAt(c, p.art, 560, 52, { h: 104, maxW: 128 })); K.sfx('pop', B[i]);
      return (t) => { put(d, X, y, back(prog(t, B[i], .4))); put(c, 310 + 160 * (1 - eo(prog(t, B[i], .5))), y, 1, 0, prog(t, B[i], .2)); a && a.tick(t); }; });
    return (t) => { let y = 0; for (let i = 1; i < n; i++) y += eio(prog(t, B[i] - .45, .5)); f.setAttribute('d', `M${X} ${y0} V${n2(y0 + dy * y + .1)}`); R.forEach((q) => q(t)); };
  },
  // ใบกรมธรรม์/แบบฟอร์ม ซูมไปบรรทัดที่สำคัญ
  document(g, S, K) {
    const rows = arr(S.rows, 'rows', 2, 5, ['k', 'v']), n = rows.length; if (!n) return () => {}; if (S.focus != null && !(Number.isInteger(S.focus) && S.focus >= 0 && S.focus < n)) { problem(`${NOW}: "focus" ต้องเป็นเลขแถว 0 ถึง ${n - 1}`); return () => {}; }
    const fo = S.focus ?? n - 1, tf = K.T(S.at ?? 1), p = G(g), rh = 128, hh = 150 + n * rh + 40;
    rect(p, -398, -hh / 2 + 14, 820, hh, INK, 36, { opacity: .12 }); rect(p, -410, -hh / 2, 820, hh, C.surface, 36); path(p, `M-410 ${-hh / 2 + 120} V${-hh / 2 + 36} Q-410 ${-hh / 2} -374 ${-hh / 2} H374 Q410 ${-hh / 2} 410 ${-hh / 2 + 36} V${-hh / 2 + 120} Z`, C.primary);
    textBox(p, 0, -hh / 2 + 60, S.heading ?? 'กรมธรรม์ประกันภัย', { size: 50, maxW: 740, lines: 1, fill: C.onPrimary, on: C.primary });
    const ry = (i) => -hh / 2 + 150 + rh * (i + .5), hl = rect(p, -388, ry(fo) - rh / 2 + 6, 776, rh - 12, softOf(rows[fo]?.mark), 24); let fv, fm;
    rows.forEach((r, i) => { textBox(p, -356, ry(i), r.k ?? '', { size: 42, maxW: 310, anchor: 'start', fill: C.muted, w: 600, lines: 2, lh: 1.2 }); const v = textBox(p, -24, ry(i), r.v ?? '', { size: 46, maxW: r.mark ? 280 : 370, anchor: 'start', lines: 2, lh: 1.2, fill: i === fo && r.mark ? inkOf(r.mark) : C.text }); if (i < n - 1) rect(p, -356, ry(i) + rh / 2 - 1, 712, 3, C.border); if (r.mark) { const m = mark(p, r.mark); if (i === fo) fm = m; else put(m, 336, ry(i), .72); } if (i === fo) fv = v; });
    K.sfx('paper', .05); K.sfx('small', tf); if (fm) K.sfx(rows[fo].mark, tf + .5);
    return (t) => { const k = eo(prog(t, .1, .7)), z = eio(prog(t, tf - .1, .8)), s = 1 + .1 * z; put(p, CX, MID + 900 * (1 - k) - ry(fo) * z * .25 + Math.sin(t * 1.2) * 4, s, -2 * (1 - z)); show(hl, prog(t, tf, .25) * (t < tf + 1 ? .55 + .45 * Math.cos((t - tf) * 12) ** 2 : 1)); show(fv, prog(t, tf, .25)); if (fm) put(fm, 336, ry(fo), .78 * back(prog(t, tf + .45, .4))); };
  },
  // โล่/ร่มคุ้มครอง ของตกลงมาแล้วเด้งออก
  protect(g, S, K) {
    const under = arr(S.under ?? ['family'], 'under', 1, 2), falls = arr(S.falls ?? [], 'falls', 1, 4), t0 = K.T(S.at ?? 1), tb = t0 + .45;
    const dome0 = G(g); path(dome0, `M-400 0 A400 400 0 0 1 400 0 Z`, C.primary, { opacity: .18 });
    const a = under.map((x, i) => artAt(g, x, under.length > 1 ? 400 + i * 290 : CX, GROUND, { h: 370, maxW: under.length > 1 ? 290 : 440 }));
    const R = 400, dome = G(g), d = `M${-R} 0 A${R} ${R} 0 0 1 ${R} 0`; line(dome, d, C.primary, 20); line(dome, `M${-R * .72} ${-R * .56} A${R * .91} ${R * .91} 0 0 1 ${-R * .3} ${-R * .86}`, C.surface, 12, { opacity: .8 });
    const n = falls.length, every = clamp((K.dur - tb - .75) / Math.max(1, n), .3, 1.1), F = falls.map((s, i) => { const e = pill(g, 0, 0, s, { size: 42, maxW: 330, fill: C.bad, ink: C.surface }); const hx = [-150, 160, -50, 70][i], hy = -Math.sqrt(R * R - hx * hx) - 46, t1 = tb + .1 + i * every; K.sfx('small', t1 + .4); return { e, hx, hy, t1, dir: hx < 0 ? -1 : 1 }; });
    K.sfx('shield', t0);
    return (t) => {
      a.forEach((x, i) => { x.pop(t, .15 + i * .15); x.tick(t); }); let hitp = 0;
      F.forEach((f) => { const u = prog(t, f.t1, .42), v = Math.max(0, t - f.t1 - .42); if (v > 0) hitp += Math.exp(-v * 7); const x = CX + f.hx + f.dir * 330 * v, y = v > 0 ? GROUND + f.hy - 170 * v + 620 * v * v : lerp(300, GROUND + f.hy, u * u); put(f.e, x, y, 1, f.dir * v * 70, t < f.t1 ? 0 : 1 - prog(v, .45, .35)); });
      for (const q of [dome0, dome]) put(q, CX, GROUND, back(prog(t, t0, .5)) * (1 + .025 * hitp), 0, prog(t, t0, .15));
    };
  },
  // ถาม-ตอบแบบแชท · from: "customer" (ซ้าย) | "agent" (ขวา)
  chat(g, S, K) {
    const ms = arr(S.messages, 'messages', 1, 4, ['text']), B = beats(ms.length, K, ms); let y = 0;
    const L = ms.map((m) => { const me = m.from === 'agent', c = G(g), b = G(c), t = textBox(c, 0, 0, m.text ?? '', { size: 50, maxW: 600, lines: 3, lh: 1.35, fill: me ? C.onPrimary : C.text, on: me ? C.primary : C.surface }), w = t.w + 80, h = t.h + 44; rect(b, -w / 2, -h / 2, w, h, me ? C.primary : C.surface, 40); path(b, me ? `M${w / 2 - 46} ${h / 2 - 6} L${w / 2 + 20} ${h / 2 + 26} L${w / 2 - 6} ${h / 2 - 46} Z` : `M${-w / 2 + 46} ${h / 2 - 6} L${-w / 2 - 20} ${h / 2 + 26} L${-w / 2 + 6} ${h / 2 - 46} Z`, me ? C.primary : C.surface); const r = { c, w, h, me, y: y + h / 2 }; y += h + 44; return r; });
    const top = Math.max(520, 930 - (y - 44) / 2); if (top + y > GROUND + 40) problem(`${NOW}: ข้อความแชทยาวเกินจอ ให้ย่อหรือแยกฉาก`); B.forEach((b) => K.sfx('chat', b));
    const pa = y < 460 ? [artAt(g, 'worried', 190, GROUND, { h: 250 }), ms.some((m) => m.from === 'agent') && artAt(g, 'agent', 880, GROUND, { h: 250 })].filter(Boolean) : [], lift = pa.length ? 130 : 0;
    return (t) => { L.forEach((m, i) => { const k = back(prog(t, B[i], .4)); put(m.c, (m.me ? 985 - m.w / 2 : 95 + m.w / 2) + (m.me ? 1 : -1) * 60 * (1 - k), top + m.y - lift, k, 0, prog(t, B[i], .1)); }); pa.forEach((a, i) => { a.pop(t, .1 + i * .3); a.tick(t); }); };
  },
  // ขั้นตอน/เหตุไปผล มีเส้นวิ่งเชื่อม
  flow(g, S, K) {
    const st = arr(S.steps, 'steps', 2, 3, ['label']), n = st.length, B = beats(n, K, st), xs = n === 2 ? [290, 790] : [205, 540, 875], cw = n === 2 ? 400 : 290, y = 930;
    const L = xs.slice(1).map((x, i) => { const a = xs[i] + cw / 2 + 4, b = x - cw / 2 - 4; line(g, `M${a} ${y} H${b}`, C.muted, 10, { opacity: .35 }); return { a, b, e: line(g, '', C.primary, 10), h: path(g, 'M-2 -20 L22 0 L-2 20 Z', C.primary) }; });
    const R = st.map((s, i) => { const c = G(g); rect(c, -cw / 2, -230, cw, 460, C.surface, 38); backing(c, 0, -206, cw - 48, 296); const a = artAt(c, s.art ?? 'policy', 0, 70, { h: 240, maxW: cw - 50 }); textBox(c, 0, 150, s.label ?? '', { size: 44, min: 30, maxW: cw - 36, lines: 2, lh: 1.25 }); const m = s.mark && mark(c, s.mark); if (m) put(m, cw / 2 - 30, -206, .75); K.sfx('pop', B[i]); return (t) => { put(c, xs[i], y, back(prog(t, B[i], .45)), 0, prog(t, B[i], .1)); a.tick(t); }; });
    return (t) => { L.forEach((l, i) => { const k = eio(prog(t, B[i + 1] - .4, .4)), x = lerp(l.a, l.b, k); l.e.setAttribute('d', k > 0 ? `M${l.a} ${y} H${n2(x)}` : ''); put(l.h, x - 10, y, 1, 0, k > 0 ? 1 : 0); }); R.forEach((f) => f(t)); };
  },
  // ปิดคลิป: โลโก้ ชื่อ ช่องทาง ปุ่มชวน
  end(g, S, K) {
    const c = G(g), lg = IMGS.__logo, ch = 300 + (S.text ? 90 : 0) + (S.name ? 90 : 0) + (S.contact?.length ?? 0) * 70 + (S.action ? 50 : 0); rect(c, -410, -ch / 2, 820, ch, C.surface, 48); let y = -ch / 2 + 130;
    if (lg) { const s = Math.min(420 / lg.w, 170 / lg.h); if (C === THEMES.dark) rect(c, (-lg.w * s) / 2 - 36, y - 93, lg.w * s + 72, lg.h * s + 56, '#ffffff', 28); el('image', { href: lg.url, x: (-lg.w * s) / 2, y: y - 65, width: lg.w * s, height: lg.h * s }, c); y += 190; } else { const q = G(c, { transform: `translate(0 ${y + 110}) scale(.42)` }); ART.shield.draw(q); y += 190; }
    if (S.text) { textBox(c, 0, y, S.text, { size: 56, maxW: 740, lines: 1, w: 700 }); y += 90; }
    if (S.name) { textBox(c, 0, y, S.name, { size: 60, maxW: 740, lines: 1 }); y += 90; }
    for (const s of arr(S.contact ?? [], 'contact', 0, 3)) { textBox(c, 0, y, s, { size: 44, maxW: 740, lines: 1, fill: C.muted, w: 600 }); y += 70; }
    const t1 = K.T(S.at ?? 1), b = S.action && pill(g, CX, MID, S.action, { size: 54, maxW: 780, padX: 56, fill: C.primary, ink: C.onPrimary }); K.sfx('move', .05); if (b) K.sfx('call', t1);
    return (t) => { put(c, CX, MID - 30, back(prog(t, .1, .55)), 0, prog(t, .1, .1)); if (b) put(b, CX, MID - 30 + ch / 2, back(prog(t, t1, .45)) * (1 + .025 * Math.sin(t * 5)), 0, prog(t, t1, .1)); };
  },
  // ภาพที่ Claude วาดเองเป็น SVG (ไฟล์ในโฟลเดอร์ ภาพ) · <g data-at="1" data-in="pop|left|right|up|fade|draw">
  custom(g, S, K) {
    need(S, ['svg']); const src = SVGS[S.svg]; if (!src) { problem(`${NOW}: ไม่พบไฟล์ ภาพ/${S.svg}`); return () => {}; }
    const d = new DOMParser().parseFromString(src, 'image/svg+xml').documentElement; if (d.nodeName !== 'svg') { problem(`${NOW}: ไฟล์ ${S.svg} ไม่ใช่ SVG ที่ใช้ได้`); return () => {}; }
    d.querySelectorAll('script,foreignObject').forEach((e) => e.remove()); const vb = (d.getAttribute('viewBox') ?? '0 0 900 740').split(/[\s,]+/).map(Number), s = Math.min(960 / vb[2], 740 / vb[3]); if (!(s > 0)) { problem(`${NOW}: viewBox ของ ${S.svg} ผิด`); return () => {}; }
    const r = G(g, { transform: `translate(${CX - (vb[2] * s) / 2} ${GROUND - vb[3] * s}) scale(${s}) translate(${-vb[0]} ${-vb[1]})` }); [...d.childNodes].forEach((x) => r.appendChild(document.importNode(x, true)));
    const it = [...r.querySelectorAll('[data-at]')].map((e) => { const t0 = K.T(+e.dataset.at), m = e.dataset.in ?? 'pop', base = e.getAttribute('transform') ?? ''; const bb = e.getBBox(); if (m === 'draw') e.querySelectorAll('path,line,polyline,circle').forEach((x) => { x.setAttribute('pathLength', 1); x.setAttribute('stroke-dasharray', 1); }); else K.sfx('pop', t0); return { e, t0, m, base, cx: bb.x + bb.width / 2, cy: bb.y + bb.height / 2 }; });
    return (t) => it.forEach(({ e, t0, m, base, cx, cy }) => { const k = eo(prog(t, t0, .6)), o = prog(t, t0, .15); show(e, o); if (m === 'draw') e.querySelectorAll('path,line,polyline,circle').forEach((x) => x.setAttribute('stroke-dashoffset', n2(1 - k))); else { const b = back(prog(t, t0, .5)), q = 260 * (1 - k); e.setAttribute('transform', base + (m === 'pop' ? ` translate(${cx} ${cy}) scale(${Math.max(.001, n2(b))}) translate(${-cx} ${-cy})` : m === 'left' ? ` translate(${-q} 0)` : m === 'right' ? ` translate(${q} 0)` : m === 'up' ? ` translate(0 ${q})` : '')); } });
  },
};
let SVGS = {};
