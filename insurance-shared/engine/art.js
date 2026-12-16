// คลังภาพประกันแบบสีเรียบ · ทุกชิ้นยืนบนพื้นที่ (0,0) สูง h กว้าง w · draw คืน tick(t, ระยะวิ่ง) ถ้ามีส่วนขยับ
const SKIN = '#f0bf9b', SKIN2 = '#e0a67f', HAIR = '#2b2f3a', INK = '#1c2330', GLASS = '#dfe2f8';
const sh = (c, k = .16) => mix(c, INK, k), hi = (c, k = .3) => mix(c, '#ffffff', k);
const floorShade = (g, rx, ry = 10) => el('ellipse', { cx: 0, cy: 0, rx, ry, fill: INK, opacity: .14 }, g);
const wheel = (g, x, r) => {
  const w = G(g); circ(w, 0, 0, r, INK); circ(w, 0, 0, r * .56, '#dde1e7');
  for (let i = 0; i < 5; i++) rect(w, -r * .06, -r * .5, r * .12, r * .42, '#5f6b7a', 0, { transform: `rotate(${i * 72})` });
  circ(w, 0, 0, r * .14, '#5f6b7a');
  const f = (a) => w.setAttribute('transform', `translate(${x} ${-r}) rotate(${n2(a)})`); f(0); return f;
};
function carBody(g, col, driver) {
  floorShade(g, 235, 11); const b = G(g);
  path(b, 'M-118 -116 C-100 -172 -84 -190 -50 -190 H42 C72 -190 92 -164 122 -116 Z', sh(col, .12));
  path(b, 'M-98 -118 C-84 -160 -72 -174 -48 -174 H-10 V-118 Z', GLASS); path(b, 'M4 -118 V-174 H40 C62 -174 80 -150 98 -118 Z', GLASS);
  path(b, 'M-76 -120 L-54 -172 H-34 L-56 -120 Z', '#ffffff', { opacity: .55 });
  if (driver) { circ(b, 38, -140, 17, SKIN); path(b, 'M20 -142 C18 -164 56 -166 56 -144 C48 -152 32 -152 20 -142 Z', HAIR); path(b, 'M16 -118 C18 -130 58 -130 60 -118 Z', C.warn); }
  path(b, 'M-222 -44 C-226 -96 -206 -110 -150 -118 H128 C186 -110 220 -94 222 -50 C222 -38 216 -34 206 -34 H-208 C-218 -34 -222 -36 -222 -44 Z', col);
  path(b, 'M-222 -56 C-222 -38 -218 -34 -208 -34 H206 C216 -34 222 -38 222 -56 Z', sh(col, .2));
  rect(b, -3, -116, 5, 62, sh(col, .22)); rect(b, -42, -98, 28, 7, sh(col, .35), 3); rect(b, 58, -98, 28, 7, sh(col, .35), 3);
  path(b, 'M222 -72 C200 -70 194 -78 192 -92 C208 -88 218 -82 222 -72 Z', '#fff4d6'); rect(b, -221, -90, 16, 22, C.bad, 6);
  rect(b, 196, -50, 30, 12, '#dde1e7', 5); rect(b, -228, -50, 30, 12, '#dde1e7', 5);
  for (const x of [-130, 130]) path(b, `M${x - 56} -34 A56 56 0 0 1 ${x + 56} -34 Z`, INK);
  const a = wheel(g, -130, 42), c = wheel(g, 130, 42);
  return (t, dist = 0) => { const r = (dist / 42) * 57.3; a(r); c(r); b.setAttribute('transform', `translate(0 ${n2(Math.sin(t * 9) * 1.2)})`); };
}
function person(g, o = {}) {
  const { shirt = C.primary, pants = C === THEMES.dark ? '#5f6b7a' : '#33405a', hair = 'short', coat, tie, sad, worry, wave } = o;
  floorShade(g, 84, 9);
  rect(g, -42, -190, 40, 180, pants, 8); rect(g, 2, -190, 40, 180, sh(pants, .14), 8);
  path(g, 'M-58 0 C-58 -16 -44 -20 -4 -18 V0 Z', INK); path(g, 'M58 0 C58 -16 44 -20 4 -18 V0 Z', INK);
  const up = G(g), la = G(up), ra = G(up);
  for (const [arm, sk] of [[la, SKIN2], [ra, SKIN]]) { rect(arm, -9, 70, 20, 52, sk, 10); circ(arm, 1, 126, 14, sk); path(arm, 'M-17 0 C-17 -20 17 -20 17 0 L13 92 H-11 Z', sh(shirt, .18)); }
  path(up, 'M-66 -330 C-66 -362 -40 -372 0 -372 C40 -372 66 -362 66 -330 L58 -176 H-58 Z', shirt); path(up, 'M26 -371 C54 -368 66 -356 66 -330 L58 -176 H32 Z', sh(shirt, .1));
  if (coat) { path(up, 'M-20 -371 L0 -320 L20 -371 Z', C.primary); line(up, 'M-26 -366 C-34 -320 -20 -300 -4 -300 M26 -366 C32 -330 26 -312 18 -300', '#5f6b7a', 6); circ(up, 18, -294, 10, '#5f6b7a'); rect(up, -44, -250, 30, 6, sh(shirt, .3), 3); line(up, 'M0 -284 V-180', sh(shirt, .2), 4); }
  else if (tie) { path(up, 'M-24 -371 L0 -336 L24 -371 Z', '#ffffff'); path(up, 'M-9 -346 H9 L13 -270 L0 -252 L-13 -270 Z', C.warn); } else path(up, 'M-20 -372 C-16 -352 16 -352 20 -372 Z', SKIN2);
  rect(up, -17, -396, 34, 30, SKIN2, 8);
  const hd = G(up);
  if (hair === 'long') path(hd, 'M-60 -440 C-64 -512 64 -512 60 -440 C64 -402 62 -374 52 -360 H-52 C-62 -374 -64 -402 -60 -440 Z', HAIR);
  circ(hd, -50, -436, 11, SKIN2); circ(hd, 50, -436, 11, SKIN2); path(hd, 'M-50 -452 C-50 -506 50 -506 50 -452 V-432 C50 -396 26 -382 0 -382 C-26 -382 -50 -396 -50 -432 Z', SKIN);
  if (hair === 'long') path(hd, 'M-54 -436 C-62 -512 62 -516 54 -436 C46 -466 24 -478 6 -480 C-14 -468 -44 -462 -54 -436 Z', HAIR);
  else if (hair === 'grey') path(hd, 'M-54 -440 C-62 -506 -20 -516 4 -508 C52 -510 60 -470 54 -440 C50 -466 36 -474 6 -474 C-22 -474 -48 -470 -54 -440 Z', '#9aa6b5');
  else path(hd, 'M-54 -440 C-66 -510 -22 -524 8 -512 C54 -514 62 -474 54 -440 C50 -462 40 -474 20 -478 C-8 -470 -44 -474 -54 -440 Z', HAIR);
  const eyes = G(hd); circ(eyes, -19, 0, 5.5, INK); circ(eyes, 19, 0, 5.5, INK);
  line(hd, sad ? 'M-28 -447 L-12 -453 M12 -453 L28 -447' : 'M-28 -450 H-11 M11 -450 H28', HAIR, 4.5);
  line(hd, sad ? 'M-14 -404 C-7 -413 7 -413 14 -404' : 'M-14 -411 C-7 -402 7 -402 14 -411', '#8f3d35', 5);
  circ(hd, -31, -418, 8, '#ff6b6b', { opacity: .22 }); circ(hd, 31, -418, 8, '#ff6b6b', { opacity: .22 });
  return (t) => {
    eyes.setAttribute('transform', `translate(0 -432) scale(1 ${((t + 1) % 3.1) < .13 ? .12 : 1})`);
    up.setAttribute('transform', `translate(0 ${n2(Math.sin(t * 2) * 2)})`); hd.setAttribute('transform', `rotate(${n2(Math.sin(t * 1.3) * 1.8)} 0 -390)`);
    la.setAttribute('transform', `translate(-52 -338) rotate(${n2((worry ? 4 : 10) + Math.sin(t * 1.6) * 2)})`);
    ra.setAttribute('transform', `translate(52 -338) rotate(${n2(wave ? -138 + Math.sin(t * 7) * 11 : -10 - Math.sin(t * 1.6) * 2)})`);
  };
}
const shieldD = 'M0 -400 C50 -364 102 -350 160 -346 V-196 C160 -92 88 -30 0 0 C-88 -30 -160 -92 -160 -196 V-346 C-102 -350 -50 -364 0 -400 Z';
const tickMark = (g, dy = 0, w = 32) => line(g, `M-70 ${-206 + dy} L-18 ${-152 + dy} L76 ${-262 + dy}`, '#ffffff', w);
const ART = {
  car: { w: 456, h: 192, draw: (g) => carBody(g, C.primary, true) },
  car2: { w: 456, h: 192, draw: (g) => carBody(g, C.warn, true) },
  carcrash: { w: 470, h: 250, draw(g) {
    const t = carBody(g, C.primary); path(g, 'M226 -60 L206 -84 L184 -70 L166 -100 L142 -82 L128 -118 C186 -110 222 -94 226 -60 Z', sh(C.primary, .4));
    line(g, 'M52 -170 L66 -150 L54 -136 L76 -122', INK, 4);
    const s = [0, 1, 2].map(() => circ(g, 0, 0, 20, '#9aa6b5'));
    return (q) => { t(0); s.forEach((e, i) => { const u = (q * .55 + i / 3) % 1; e.setAttribute('cx', n2(172 + Math.sin(u * 5 + i) * 14)); e.setAttribute('cy', n2(-118 - u * 110)); e.setAttribute('r', n2(13 + u * 24)); e.setAttribute('opacity', n2((1 - u) * .7)); }); };
  } },
  // รถที่บอกปัญหาในภาพ (ใช้ใน compare/show ให้ตรงบท ไม่ใช่รถเฉย ๆ)
  cartire: { w: 480, h: 215, draw(g) { const q = G(g, { transform: 'rotate(3 -130 0) translate(0 6)' }), t = carBody(q, C.primary); el('ellipse', { cx: 130, cy: -14, rx: 60, ry: 22, fill: INK }, g); rect(g, 88, -22, 30, 9, '#5f6b7a', 4, { transform: 'rotate(-20 103 -18)' }); rect(g, 150, -10, 34, 9, '#5f6b7a', 4, { transform: 'rotate(18 167 -6)' });
    const st = path(g, 'M178 -88 l14 -26 l4 22 l22 -14 l-10 22 l24 2 l-24 10', 'none', { stroke: C.bad, 'stroke-width': 7, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }); return (q2) => { t(0); show(st, .55 + .45 * Math.sin(q2 * 6)); }; } },
  carsmoke: { w: 470, h: 360, draw(g) { const t = carBody(g, C.primary, true), s = [0, 1, 2, 3].map(() => circ(g, 0, 0, 20, '#9aa6b5'));
    return (q) => { t(0); s.forEach((e, i) => { const u = (q * .5 + i / 4) % 1; e.setAttribute('cx', n2(160 + Math.sin(u * 5 + i) * 16 - u * 40)); e.setAttribute('cy', n2(-112 - u * 200)); e.setAttribute('r', n2(16 + u * 34)); e.setAttribute('opacity', n2((1 - u) * .75)); }); }; } },
  carfire: { w: 470, h: 410, draw(g) { const t = carBody(g, sh(C.primary, .25)), f = G(g, { transform: 'translate(120 -96) scale(.62)' }), ft = ART.fire.draw(f), s = [0, 1, 2].map(() => circ(g, 0, 0, 20, '#6b7280'));
    return (q) => { t(0); ft(q); s.forEach((e, i) => { const u = (q * .45 + i / 3) % 1; e.setAttribute('cx', n2(100 + Math.sin(u * 4 + i) * 20)); e.setAttribute('cy', n2(-300 - u * 60)); e.setAttribute('r', n2(20 + u * 30)); e.setAttribute('opacity', n2((1 - u) * .5)); }); }; } },
  motorcycle: { w: 330, h: 300, draw(g) {
    floorShade(g, 160, 9); line(g, 'M104 -46 L74 -168 L48 -176', '#5f6b7a', 13); const a = wheel(g, -100, 46), b = wheel(g, 104, 46);
    path(g, 'M-126 -100 C-100 -134 -50 -130 -36 -110 C-10 -76 30 -74 52 -82 L70 -150 C84 -150 92 -140 92 -126 L80 -62 C70 -36 30 -34 -30 -38 C-76 -40 -110 -60 -126 -100 Z', C.primary);
    path(g, 'M-128 -116 C-90 -142 -40 -138 -18 -118 L-24 -106 C-60 -118 -100 -116 -126 -100 Z', INK); circ(g, 92, -150, 13, '#fff4d6');
    line(g, 'M-34 -128 L14 -116 L6 -62', '#33405a', 25); rect(g, -12, -64, 42, 16, INK, 7);
    path(g, 'M-70 -126 C-80 -170 -70 -212 -42 -222 C-16 -228 2 -206 0 -180 L-12 -122 Z', C.warn); line(g, 'M-28 -198 L14 -164 L48 -174', sh(C.warn, .15), 17); circ(g, 54, -174, 10, SKIN);
    circ(g, -28, -250, 30, SKIN); path(g, 'M-64 -246 C-70 -298 8 -302 8 -258 L-18 -254 L-24 -232 H-54 Z', C.bad); line(g, 'M-18 -252 H8', GLASS, 8);
    return (t, d = 0) => { a(d * 1.25); b(d * 1.25); };
  } },
  ambulance: { w: 460, h: 270, draw(g) {
    floorShade(g, 225); path(g, 'M-220 -34 V-222 Q-220 -240 -200 -240 H80 V-200 H126 C150 -200 160 -190 170 -168 L190 -122 C212 -118 224 -106 224 -84 V-34 Z', '#ffffff');
    path(g, 'M-220 -34 V-70 H224 V-34 Z', '#dde1e7'); rect(g, -220, -96, 444, 20, C.bad); path(g, 'M96 -182 H126 C142 -182 148 -176 154 -162 L170 -124 H96 Z', '#c5c9ee');
    rect(g, -96, -212, 28, 88, C.bad, 5); rect(g, -126, -182, 88, 28, C.bad, 5); const l = rect(g, 20, -262, 46, 24, C.bad, 9);
    const a = wheel(g, -126, 42), b = wheel(g, 134, 42);
    return (t, d = 0) => { a(d * 1.36); b(d * 1.36); l.setAttribute('fill', Math.sin(t * 11) > 0 ? C.bad : C.primary); };
  } },
  house: { w: 420, h: 400, draw(g) {
    rect(g, 96, -374, 44, 96, sh(C.bad, .1)); rect(g, -160, -236, 320, 236, '#fff4d6'); rect(g, 70, -236, 90, 236, sh('#fff4d6', .07));
    path(g, 'M-206 -222 L0 -388 L206 -222 Q212 -206 194 -204 H-194 Q-212 -206 -206 -222 Z', C.bad); path(g, 'M0 -388 L206 -222 Q212 -206 194 -204 H112 Z', sh(C.bad, .16));
    rect(g, -36, -138, 72, 138, C.primary, 6); circ(g, 22, -66, 6, C.warn);
    for (const x of [-134, 62]) { rect(g, x, -172, 72, 72, '#ffffff', 6); rect(g, x + 7, -165, 58, 58, '#c5c9ee'); rect(g, x + 33, -165, 6, 58, '#ffffff'); rect(g, x + 7, -139, 58, 6, '#ffffff'); }
    rect(g, -52, -10, 104, 10, '#9aa6b5', 3);
  } },
  hospital: { w: 440, h: 430, draw(g) {
    rect(g, -210, -250, 420, 250, '#ffffff'); rect(g, 160, -250, 50, 250, '#dde1e7'); rect(g, -110, -410, 220, 410, '#f5f6f8'); rect(g, 60, -410, 50, 410, '#dde1e7');
    rect(g, -122, -424, 244, 20, C.primary, 6); rect(g, -216, -262, 94, 16, C.primary, 6); rect(g, 122, -262, 94, 16, C.primary, 6);
    circ(g, 0, -338, 50, C.bad); rect(g, -10, -368, 20, 60, '#ffffff', 3); rect(g, -30, -348, 60, 20, '#ffffff', 3);
    for (const y of [-218, -134]) for (const x of [-186, 140]) rect(g, x, y, 46, 52, '#c5c9ee', 5);
    for (const x of [-84, -23, 38]) rect(g, x, -252, 46, 52, '#c5c9ee', 5);
    rect(g, -62, -132, 124, 132, C.primary, 6); rect(g, -50, -120, 46, 120, GLASS); rect(g, 4, -120, 46, 120, GLASS); rect(g, -84, -152, 168, 24, sh(C.primary), 6);
  } },
  man: { w: 210, h: 510, draw: (g) => person(g) },
  woman: { w: 210, h: 510, draw: (g) => person(g, { shirt: C.warn, hair: 'long' }) },
  agent: { w: 290, h: 510, draw: (g) => person(g, { shirt: '#2c317d', tie: true, wave: true }) },
  doctor: { w: 210, h: 510, draw: (g) => person(g, { shirt: '#ffffff', coat: true, hair: 'long', pants: C.primary }) },
  worried: { w: 210, h: 510, draw: (g) => person(g, { shirt: '#5f6b7a', sad: true, worry: true }) },
  elder: { w: 210, h: 510, draw: (g) => person(g, { shirt: C.good, hair: 'grey', pants: '#5f6b7a' }) },
  family: { w: 440, h: 510, draw(g) {
    const t = [[-126, 1, {}], [126, .95, { shirt: C.warn, hair: 'long' }], [0, .6, { shirt: C.good }]].map(([x, s, o]) => person(G(g, { transform: `translate(${x} 0) scale(${s})` }), o));
    return (q) => t.forEach((f, i) => f(q + i * .9));
  } },
  policy: { w: 330, h: 430, draw(g) {
    rect(g, -145, -410, 310, 420, INK, 18, { opacity: .12 }); rect(g, -155, -420, 310, 420, '#ffffff', 18); path(g, 'M-155 -356 V-402 Q-155 -420 -137 -420 H137 Q155 -420 155 -402 V-356 Z', C.primary);
    rect(g, -125, -398, 130, 20, '#ffffff', 10);
    for (let i = 0; i < 4; i++) { rect(g, -125, -326 + i * 48, 70, 14, '#9aa6b5', 7); rect(g, -40, -326 + i * 48, [150, 110, 165, 90][i], 14, '#dde1e7', 7); }
    const s = G(g, { transform: 'translate(82 -24) scale(.26)' }); path(s, shieldD, C.primary); tickMark(s, 0, 36);
    line(g, 'M-122 -62 C-104 -92 -92 -40 -74 -66 S-40 -54 -22 -66', C.primary, 5); line(g, 'M-125 -44 H-10', '#dde1e7', 4);
  } },
  shield: { w: 345, h: 416, draw(g) { path(g, shieldD, '#ffffff', { transform: 'translate(0 8) scale(1.07 1.05)' }); path(g, shieldD, C.primary); path(g, 'M0 -400 C50 -364 102 -350 160 -346 V-196 C160 -92 88 -30 0 0 Z', sh(C.primary, .16)); tickMark(g); } },
  umbrella: { w: 440, h: 420, draw(g) {
    line(g, 'M0 -390 V-40 C0 4 -58 4 -58 -36', '#5f6b7a', 15); path(g, 'M-214 -214 C-200 -330 -110 -392 0 -392 C110 -392 200 -330 214 -214 C180 -244 128 -244 107 -214 C80 -244 26 -244 0 -214 C-26 -244 -80 -244 -107 -214 C-128 -244 -180 -244 -214 -214 Z', C.primary);
    path(g, 'M0 -392 C-64 -350 -100 -290 -107 -214 C-80 -244 -26 -244 0 -214 C26 -244 80 -244 107 -214 C100 -290 64 -350 0 -392 Z', hi(C.primary, .22)); circ(g, 0, -396, 11, '#5f6b7a');
  } },
  money: { w: 360, h: 250, draw(g) {
    for (let i = 0; i < 4; i++) { const q = G(g, { transform: `translate(${[6, -10, 8, 0][i]} ${-i * 38})` }); rect(q, -170, -38, 340, 36, hi(C.good, .42), 5); for (const y of [-29, -20, -11]) rect(q, -170, y, 340, 2.5, hi(C.good, .12)); rect(q, -32, -38, 64, 36, C.warn); }
    const b = G(g, { transform: 'translate(0 -152)' }); path(b, 'M-170 0 L-130 -86 H130 L170 0 Z', hi(C.good, .42)); path(b, 'M-140 -10 L-112 -74 H112 L140 -10 Z', hi(C.good, .62)); el('ellipse', { cx: 0, cy: -42, rx: 44, ry: 27, fill: C.good }, b);
    el('text', { x: 0, y: -28, 'font-size': 38, 'font-weight': 800, 'text-anchor': 'middle', fill: '#ffffff' }, b).textContent = '฿';
  } },
  coins: { w: 300, h: 220, draw(g) { for (const [x, n] of [[-96, 3], [0, 6], [96, 4]]) for (let i = 0; i < n; i++) { const y = -15 - i * 30; el('ellipse', { cx: x, cy: y, rx: 44, ry: 15, fill: sh(C.warn, .25) }, g); rect(g, x - 44, y - 18, 88, 18, sh(C.warn, .25)); el('ellipse', { cx: x, cy: y - 18, rx: 44, ry: 15, fill: C.warn }, g); el('ellipse', { cx: x, cy: y - 18, rx: 30, ry: 9, fill: hi(C.warn, .35) }, g); } } },
  wallet: { w: 320, h: 260, draw(g) { rect(g, -104, -250, 210, 90, hi(C.good, .42), 8, { transform: 'rotate(-5)' }); rect(g, -90, -226, 210, 80, hi(C.good, .2), 8); rect(g, -152, -196, 304, 196, '#33405a', 26); path(g, 'M-152 -150 V-172 Q-152 -196 -126 -196 H126 Q152 -196 152 -172 V-150 Z', sh('#33405a', .45)); rect(g, 66, -124, 100, 66, '#5f6b7a', 18); circ(g, 100, -91, 13, C.warn); line(g, 'M-130 -22 H130', hi('#33405a', .25), 3, { 'stroke-dasharray': '12 10' }); } },
  phone: { w: 230, h: 440, draw(g) { rect(g, -110, -440, 220, 440, INK, 34); rect(g, -97, -426, 194, 412, '#ffffff', 24); rect(g, -34, -416, 68, 15, INK, 8); const q = G(g, { transform: 'translate(0 -206) scale(.42)' }); path(q, shieldD, C.primary); tickMark(q); rect(g, -66, -176, 132, 15, '#9aa6b5', 8); rect(g, -50, -148, 100, 13, '#dde1e7', 7); rect(g, -72, -96, 144, 46, C.primary, 23); } },
  calendar: { w: 340, h: 350, draw(g) { rect(g, -156, -318, 330, 326, INK, 24, { opacity: .12 }); rect(g, -165, -326, 330, 326, '#ffffff', 24); path(g, 'M-165 -244 V-302 Q-165 -326 -141 -326 H141 Q165 -326 165 -302 V-244 Z', C.bad); for (const x of [-86, 86]) rect(g, x - 9, -350, 18, 58, '#5f6b7a', 9); for (let r = 0; r < 4; r++) for (let c = 0; c < 5; c++) rect(g, -138 + c * 58, -222 + r * 52, 44, 38, r === 2 && c === 3 ? C.primary : '#f0f2f5', 8); line(g, 'M47 -99 L56 -90 L72 -108', '#ffffff', 7); } },
  license: { w: 430, h: 272, draw(g) { rect(g, -200, -252, 416, 262, INK, 22, { opacity: .12 }); rect(g, -208, -262, 416, 262, '#ffffff', 22); path(g, 'M-208 -204 V-240 Q-208 -262 -186 -262 H186 Q208 -262 208 -240 V-204 Z', C.primary); rect(g, -184, -242, 150, 18, '#ffffff', 9); rect(g, -182, -180, 124, 150, GLASS, 12); path(g, 'M-172 -30 C-170 -78 -70 -78 -68 -30 Z', C.primary); circ(g, -120, -112, 33, SKIN); path(g, 'M-154 -112 C-160 -156 -82 -158 -86 -112 C-96 -130 -140 -130 -154 -112 Z', HAIR); for (let i = 0; i < 3; i++) { rect(g, -28, -172 + i * 46, 60, 11, '#9aa6b5', 6); rect(g, -28, -154 + i * 46, [190, 150, 170][i], 15, '#dde1e7', 7); } } },
  bed: { w: 460, h: 280, draw(g) { rect(g, -220, -240, 20, 240, '#5f6b7a', 8); rect(g, 200, -170, 18, 170, '#5f6b7a', 8); rect(g, -206, -92, 410, 32, '#9aa6b5', 8); rect(g, -202, -128, 402, 42, '#ffffff', 14); rect(g, -192, -166, 112, 46, GLASS, 22); circ(g, -120, -184, 34, SKIN); path(g, 'M-152 -184 C-160 -232 -80 -232 -88 -184 C-98 -206 -132 -208 -152 -184 Z', HAIR); line(g, 'M-132 -180 H-124 M-112 -180 H-104', INK, 5); path(g, 'M-84 -100 C-76 -186 -20 -186 30 -182 C110 -176 190 -176 200 -126 V-92 H-84 Z', C.primary); } },
  heart: { w: 360, h: 330, draw(g) { const q = G(g); path(q, 'M0 160 C-70 104 -176 40 -176 -60 C-176 -158 -54 -186 0 -100 C54 -186 176 -158 176 -60 C176 40 70 104 0 160 Z', C.bad); line(q, 'M-134 -20 H-70 L-44 -70 L-8 48 L26 -44 L46 -20 H134', '#ffffff', 13); return (t) => q.setAttribute('transform', `translate(0 -165) scale(${n2(1 + .05 * Math.max(0, Math.sin(t * 6.3)) ** 3)})`); } },
  fire: { w: 260, h: 330, draw(g) { const a = path(g, '', C.bad), b = path(g, '', C.warn); return (t) => { const s = Math.sin(t * 7) * 12, u = Math.sin(t * 9 + 1) * 9; a.setAttribute('d', `M0 0 C-130 0 -138 -110 -84 -178 C-74 -146 -58 -138 -44 -142 C-66 -214 ${n2(-26 + s)} -282 ${n2(14 + s)} -326 C8 -258 60 -232 70 -176 C82 -184 88 -198 88 -212 C140 -130 126 0 0 0 Z`); b.setAttribute('d', `M0 0 C-70 0 -74 -62 -38 -104 C-28 -86 -16 -84 -8 -92 C-18 -130 ${n2(6 + u)} -160 ${n2(18 + u)} -184 C24 -140 66 -108 62 -62 C58 -22 34 0 0 0 Z`); }; } },
  flood: { w: 460, h: 330, draw(g) { ART.house.draw(G(g, { transform: 'scale(.8)' })); const a = path(g, '', C.tint, { opacity: .55 }), b = path(g, '', C.tint); return (t) => { const wv = (y, p, A) => { let d = `M-230 0 V${y}`; for (let x = -230; x <= 230; x += 23) d += ` L${x} ${n2(y + Math.sin(x / 34 + t * 2.4 + p) * A)}`; return d + ' V0 Z'; }; a.setAttribute('d', wv(-118, 0, 10)); b.setAttribute('d', wv(-84, 2, 9)); }; } },
  tree: { w: 220, h: 325, draw(g) { path(g, 'M-12 0 L-8 -150 H8 L12 0 Z', '#7a5a43'); circ(g, 0, -230, 92, C.good); circ(g, -50, -176, 60, C.good); circ(g, 48, -178, 62, sh(C.good, .14)); circ(g, 24, -262, 48, hi(C.good, .14)); } },
  pole: { w: 152, h: 420, draw(g) { rect(g, -13, -420, 26, 420, '#9aa6b5', 5); rect(g, 2, -420, 11, 420, '#5f6b7a', 3); rect(g, -76, -384, 152, 15, '#5f6b7a', 5); for (const x of [-60, 60]) rect(g, x - 6, -402, 12, 20, '#dde1e7', 4); } },
  key: { w: 330, h: 150, draw(g) { const q = G(g, { transform: 'translate(-80 -75)' }); path(q, 'M0 -72 A72 72 0 1 0 0.1 -72 Z M-10 -28 A28 28 0 1 1 -10.1 -28 Z', C.warn, { 'fill-rule': 'evenodd' }); rect(q, 64, -15, 170, 30, C.warn, 8); rect(q, 160, 10, 22, 42, C.warn, 4); rect(q, 204, 10, 22, 32, C.warn, 4); } },
  building: { w: 310, h: 445, draw(g) { rect(g, -150, -440, 300, 440, C.tint, 8); rect(g, 60, -440, 90, 440, sh(C.tint, .2), 8); for (let r = 0; r < 5; r++) for (let c = 0; c < 4; c++) rect(g, -122 + c * 66, -404 + r * 62, 44, 42, (r * 3 + c) % 4 ? GLASS : '#fff4d6', 5); rect(g, -38, -84, 76, 84, INK, 4); } },
  magnifier: { w: 290, h: 325, draw(g) { line(g, 'M66 -112 L124 -30', '#33405a', 36); circ(g, -14, -198, 118, '#5f6b7a'); circ(g, -14, -198, 94, GLASS); line(g, 'M-76 -214 C-68 -244 -44 -262 -14 -266', '#ffffff', 13); } },
};
let IMGS = {};
// วางภาพสูง h ที่ (x,y) = กลางฐาน · ชื่อไฟล์ในโฟลเดอร์ "ภาพ" ใช้ได้เหมือนกัน
function artAt(p, name, x, y, o = {}) {
  const A = ART[name], g = G(p), inner = G(g); let w, h, tick;
  if (A) { tick = A.draw(inner); ({ w, h } = A); }
  else if (IMGS[name]) { ({ w, h } = IMGS[name]); el('image', { href: IMGS[name].url, x: -w / 2, y: -h, width: w, height: h }, inner); }
  else { problem(`${NOW}: ไม่รู้จักภาพ "${name}" ใช้ได้: ${Object.keys(ART).join(', ')} หรือชื่อไฟล์ในโฟลเดอร์ ภาพ`); w = h = 200; }
  const s = Math.min((o.h ?? 400) / h, (o.maxW ?? 900) / w); inner.setAttribute('transform', `scale(${o.flip ? -s : s} ${s})`); put(g, x, y);
  return { g, x, y, w: w * s, h: h * s, s, tick: (t, d = 0) => tick && tick(t, d / s), pop: (t, t0, d = .55) => put(g, x, y, back(prog(t, t0, d)), 0, prog(t, t0, .12)) };
}
