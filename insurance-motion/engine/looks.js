// หน้าตาคลิป (look) = ฉากหลัง + วิธีเปลี่ยนฉาก + ชุดสี · clip.json: "look": "road", "backdrop": "sea"
// ไม่ใส่ = make.py เลือกแบบที่คลิปก่อน ๆ ในโฟลเดอร์เดียวกันใช้น้อยสุดให้เอง (ผู้ใช้: ฉากหลังต้องไม่ซ้ำทุกครั้ง)
// แต่ละ look: label, backdrops {ชื่อ: {label, build(L, wide)}} · L = {far, mid, dark} กลุ่มที่เลื่อนช้า/กลาง (parallax)
const cloudsOn = (L, wide, ys = [190, 260]) => { const cloud = L.dark ? C.surface2 : mix(C.bg, '#ffffff', .62);
  return Array.from({ length: Math.ceil(wide(.25) / 420) }, (_, i) => { const q = G(L.far), s = .8 + ((i * 37) % 50) / 100; circ(q, -50, 0, 34, cloud); circ(q, 0, -20, 48, cloud); circ(q, 52, -2, 36, cloud); rect(q, -84, 0, 172, 36, cloud, 18); return { q, x: i * 420 + ((i * 131) % 200), y: ys[0] + ((i * 173) % ys[1]), s }; }); };
const tint = (k, kd = k) => mix(C.bg, C.tint, L_DARK() ? kd : k); let L_DARK = () => false;
const LOOKS = {
  road: { label: 'ถนนการ์ตูน', backdrops: {
    city: { label: 'เมือง', build(L, wide) {
      const c1 = tint(.1), c2 = tint(.2, .18), clouds = cloudsOn(L, wide);
      for (let i = 0, x = -60; x < wide(.25); i++) { const w = 110 + ((i * 53) % 90), h = 190 + ((i * 97) % 260); rect(L.far, x, GROUND - h, w, h + 40, c1, 10); for (let y = GROUND - h + 30; y < GROUND - 60; y += 54) for (let z = x + 20; z < x + w - 30; z += 40) rect(L.far, z, y, 18, 24, mix(c1, C.bg, .5), 3); x += w + 24; }
      { let d = `M-100 ${H} V${GROUND}`; for (let x = -100; x < wide(.55) + 100; x += 60) d += ` L${x} ${n2(GROUND - 62 - Math.sin(x / 210) * 34 - Math.sin(x / 97) * 10)}`; path(L.mid, d + ` V${H} Z`, c2); }
      for (let i = 0; i * 330 < wide(.55); i++) { const x = i * 330 + ((i * 91) % 160), s = .34 + ((i * 29) % 20) / 100; const q = G(L.mid, { transform: `translate(${x} ${GROUND - 30}) scale(${s})` }); rect(q, -10, -150, 20, 160, mix(c2, C.good, .2)); circ(q, 0, -220, 95, mix(c2, C.good, .34)); circ(q, -52, -170, 62, mix(c2, C.good, .34)); circ(q, 52, -170, 62, mix(c2, C.good, .34)); }
      return clouds; } },
    country: { label: 'ทุ่งนา ภูเขา', build(L, wide) {
      const clouds = cloudsOn(L, wide, [170, 200]), m1 = tint(.13, .12), m2 = tint(.21, .2), field = mix(tint(.2, .18), C.good, .45);
      // ภูเขาสองชั้น ยอดมีหิมะ/แสงอ่อน
      for (let i = 0, x = -200; x < wide(.25) + 200; i++) { const w = 420 + ((i * 71) % 260), h = 330 + ((i * 113) % 280), c = i % 2 ? m1 : m2; path(L.far, `M${x} ${GROUND} L${x + w / 2} ${GROUND - h} L${x + w} ${GROUND} Z`, c); path(L.far, `M${x + w / 2 - 46} ${GROUND - h + 74} L${x + w / 2} ${GROUND - h} L${x + w / 2 + 46} ${GROUND - h + 74} L${x + w / 2 + 14} ${GROUND - h + 58} L${x + w / 2 - 10} ${GROUND - h + 80} Z`, mix(c, '#ffffff', L.dark ? .25 : .6)); x += w * .62; }
      // ทุ่งนาเป็นแปลง + คันนา + ต้นตาล
      rect(L.mid, -100, GROUND - 120, wide(.55) + 200, 140, field); for (let x = -100; x < wide(.55) + 100; x += 230) { line(L.mid, `M${x} ${GROUND - 118} L${x - 60} ${GROUND + 10}`, mix(field, '#ffffff', .35), 6); }
      line(L.mid, `M-100 ${GROUND - 70} H${wide(.55) + 100}`, mix(field, '#ffffff', .3), 5);
      for (let i = 0; i * 420 < wide(.55); i++) { const x = i * 420 + ((i * 97) % 200), s = .42 + ((i * 31) % 24) / 100, q = G(L.mid, { transform: `translate(${x} ${GROUND - 110}) scale(${s})` }), tr = mix(field, '#6b4a2b', .55), lf = mix(field, C.good, .5);
        rect(q, -9, -330, 18, 340, tr, 8); for (let k = 0; k < 7; k++) { const a = -150 + k * 50; path(q, `M0 -330 Q${n2(Math.cos(a * Math.PI / 180) * 70)} ${n2(-330 + Math.sin(a * Math.PI / 180) * 70 - 30)} ${n2(Math.cos(a * Math.PI / 180) * 130)} ${n2(-330 + Math.sin(a * Math.PI / 180) * 130 + 40)}`, 'none', { stroke: lf, 'stroke-width': 22, 'stroke-linecap': 'round' }); } }
      return clouds; } },
    sea: { label: 'ริมทะเล', build(L, wide) {
      const clouds = cloudsOn(L, wide, [150, 160]), sea = L.dark ? '#24477a' : mix('#3d7bd9', C.bg, .66), sand = mix(C.warn, C.bg, L.dark ? .78 : .72);
      // พระอาทิตย์ (ลอยกับฉากไกล) + ทะเล + คลื่น
      const sx = W * .72; circ(L.far, sx, GROUND - 430, 120, mix(C.hot, C.bg, L.dark ? .3 : .45)); circ(L.far, sx, GROUND - 430, 170, mix(C.hot, C.bg, .82), { opacity: .6 });
      rect(L.far, -200, GROUND - 330, wide(.25) + 400, 400, sea); for (let y = GROUND - 300, k = 0; y < GROUND - 20; y += 52, k++) for (let x = -200 + (k % 2) * 90; x < wide(.25) + 200; x += 180) line(L.far, `M${x} ${y} q22 -14 44 0 q22 14 44 0`, mix(sea, '#ffffff', .4), 6, { opacity: .7 });
      // หาดทราย + มะพร้าว
      { let d = `M-100 ${H} V${GROUND - 60}`; for (let x = -100; x < wide(.55) + 100; x += 60) d += ` L${x} ${n2(GROUND - 70 - Math.sin(x / 260) * 22)}`; path(L.mid, d + ` V${H} Z`, sand); }
      for (let i = 0; i * 520 < wide(.55); i++) { const x = i * 520 + ((i * 131) % 240), s = .45 + ((i * 17) % 20) / 100, q = G(L.mid, { transform: `translate(${x} ${GROUND - 70}) scale(${s})` }), tr = mix(sand, '#6b4a2b', .6), lf = mix(sand, C.good, .6);
        path(q, 'M-8 0 Q20 -180 60 -360 L76 -356 Q38 -176 12 0 Z', tr); for (let k = 0; k < 6; k++) { const a = -170 + k * 40; path(q, `M68 -358 q${n2(Math.cos(a * Math.PI / 180) * 60)} ${n2(Math.sin(a * Math.PI / 180) * 60 - 40)} ${n2(Math.cos(a * Math.PI / 180) * 150)} ${n2(Math.sin(a * Math.PI / 180) * 150 + 30)}`, 'none', { stroke: lf, 'stroke-width': 24, 'stroke-linecap': 'round' }); } circ(q, 60, -340, 14, tr); circ(q, 80, -336, 14, tr); }
      return clouds; } },
  } },
};
const lookOf = (clip) => { const lk = clip.look ?? 'road', L = LOOKS[lk]; if (!L) { problem(`look ใช้ได้: ${Object.keys(LOOKS).join(', ')}`); return [LOOKS.road, LOOKS.road.backdrops.city]; }
  const bd = clip.backdrop ?? Object.keys(L.backdrops)[0]; if (!L.backdrops[bd]) { problem(`backdrop ของ look "${lk}" ใช้ได้: ${Object.keys(L.backdrops).join(', ')}`); return [L, Object.values(L.backdrops)[0]]; } return [L, L.backdrops[bd]]; };
