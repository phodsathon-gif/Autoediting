// ทั้งคลิปเป็นโลกเดียวต่อเนื่อง: กล้องเลื่อนตามถนนจากฉากหนึ่งไปอีกฉาก (ไม่มีภาพดับ/จางระหว่างฉาก)
// window.build({clip, timing, images, svgs, logo}) → {dur, problems, sfx} · window.render(t) วาดเฟรมที่เวลา t
const MOVE = 0.62, END = 3, STILL = 3; let FILM = null, late = false;      // END = จอปิดหลังเสียงจบ (วิ) · STILL = ภาพนิ่งนานสุดที่ยอมได้ (วิ)
async function loadImg(url) { const i = new Image(); i.src = url; await i.decode(); return { url, w: i.naturalWidth || 400, h: i.naturalHeight || 400 }; }
window.build = async (o) => {
  const { clip } = o; problems.length = 0;
  // จอปิด (โลโก้ + ปุ่มชวน) ต่อท้ายเสียงพูดเอง 3 วิ เหมือน Skill 2–3 · "end": false = ไม่มี · ฉากสุดท้ายเป็น end อยู่แล้ว = ใช้ฉากนั้น
  if (clip.end != null && clip.end !== false && (typeof clip.end !== 'object' || Array.isArray(clip.end))) problem('"end" ต้องเป็น {"text": ..., "action": ...} หรือ false');
  const auto = clip.end !== false && clip.scenes.length && clip.scenes[clip.scenes.length - 1].scene !== 'end', T0 = o.timing, E = typeof clip.end === 'object' && clip.end ? clip.end : {};
  const SC = auto ? [...clip.scenes, { ...E, scene: 'end', say: '' }] : clip.scenes;
  const timing = auto ? { ...T0, dur: T0.dur + END, scenes: [...T0.scenes, { start: T0.dur + .1, end: T0.dur + END, phrases: [T0.dur + .1] }] } : T0; const root = document.getElementById('stage'); root.replaceChildren();
  if (clip.theme && !THEMES[clip.theme]) problem(`theme ใช้ได้: ${Object.keys(THEMES).join(', ')}`);
  C = THEMES[clip.theme] ?? THEMES.light; await Promise.all([600, 700, 800].map((w) => document.fonts.load(`${w} 40px NST`, 'กขa1')));
  IMGS = {}; SVGS = o.svgs ?? {}; for (const [k, u] of Object.entries(o.images ?? {})) { try { IMGS[k] = await loadImg(u); } catch { problem(`เปิดรูป ${k} ไม่ได้`); } }
  if (o.logo) { try { IMGS.__logo = await loadImg(o.logo); } catch { problem('ไฟล์โลโก้ FairDee ของ Skill เสีย ให้ติดตั้ง Skill ใหม่ (ไม่ใช่ปัญหาของ clip.json)'); } }
  const dark = C === THEMES.dark, n = SC.length, names = o.sounds ?? [], plan = [];
  // ---------- ฉากหลังยาวทั้งเรื่อง ----------
  rect(root, 0, 0, W, H, C.bg); const far = G(root), mid = G(root), world = G(root), wide = (k) => W * (1 + (n - 1) * k) + 400;
  const c1 = mix(C.bg, C.tint, dark ? .1 : .1), c2 = mix(C.bg, C.tint, dark ? .18 : .2), cloud = dark ? C.surface2 : mix(C.bg, '#ffffff', .62);
  const clouds = Array.from({ length: Math.ceil(wide(.25) / 420) }, (_, i) => { const q = G(far), s = .8 + ((i * 37) % 50) / 100; circ(q, -50, 0, 34, cloud); circ(q, 0, -20, 48, cloud); circ(q, 52, -2, 36, cloud); rect(q, -84, 0, 172, 36, cloud, 18); show(q, dark ? .7 : .85); return { q, x: i * 420 + ((i * 131) % 200), y: 190 + ((i * 173) % 260), s }; });
  for (let i = 0, x = -60; x < wide(.25); i++) { const w = 110 + ((i * 53) % 90), h = 190 + ((i * 97) % 260); rect(far, x, GROUND - h, w, h + 40, c1, 10); for (let y = GROUND - h + 30; y < GROUND - 60; y += 54) for (let z = x + 20; z < x + w - 30; z += 40) rect(far, z, y, 18, 24, mix(c1, C.bg, .5), 3); x += w + 24; }
  { let d = `M-100 ${H} V${GROUND}`; for (let x = -100; x < wide(.55) + 100; x += 60) d += ` L${x} ${n2(GROUND - 62 - Math.sin(x / 210) * 34 - Math.sin(x / 97) * 10)}`; path(mid, d + ` V${H} Z`, c2); }
  for (let i = 0; i * 330 < wide(.55); i++) { const x = i * 330 + ((i * 91) % 160), s = .34 + ((i * 29) % 20) / 100; const q = G(mid, { transform: `translate(${x} ${GROUND - 30}) scale(${s})` }); rect(q, -10, -150, 20, 160, mix(c2, C.good, .2)); circ(q, 0, -220, 95, mix(c2, C.good, .34)); circ(q, -52, -170, 62, mix(c2, C.good, .34)); circ(q, 52, -170, 62, mix(c2, C.good, .34)); }
  rect(root, 0, 0, 0, 0, C.bg); const road = G(root); root.insertBefore(road, world); const LW = W * n + 1400;
  rect(road, -700, GROUND - 14, LW, 26, dark ? C.border : '#ffffff'); const fg = mix(C.bg, C.tint, dark ? .24 : .3); rect(road, -700, GROUND + 12, LW, 92, dark ? C.surface2 : mix(C.muted, '#ffffff', .12)); rect(road, -700, GROUND + 104, LW, H, fg); rect(road, -700, GROUND + 104, LW, 14, dark ? C.border : '#ffffff'); for (let x = -700, i = 0; x < LW; x += 270, i++) el('ellipse', { cx: x, cy: H + 60, rx: 250, ry: 190 + ((i * 61) % 70), fill: mix(C.bg, C.tint, dark ? .3 : .37) }, road); for (let x = -700; x < LW; x += 190) rect(road, x, GROUND + 52, 100, 12, dark ? C.muted : '#ffffff', 6, { opacity: .75 });
  // ---------- ฉาก ----------
  const film = SC.map((S, i) => {
    const tm = timing.scenes[i], g = G(world), s0 = i ? (timing.scenes[i - 1].end + tm.start) / 2 - MOVE / 2 : 0, s1 = i < n - 1 ? (tm.end + timing.scenes[i + 1].start) / 2 + MOVE / 2 : timing.dur; NOW = auto && i === n - 1 ? 'จอปิด' : `ฉาก ${i + 1}`;
    const cues = []; const at = tm.phrases.map((x, k) => Math.max(k ? 0 : .12, x - s0)), dur = s1 - s0, K = { at, dur, T: (k) => { k = Math.max(0, Math.round(k)); return k < at.length ? at[k] : at.length > 1 || k === 0 ? at[at.length - 1] + .5 * (k - at.length + 1) : Math.min(dur * .7, at[0] + k * .65); }, sfx: (kind, t) => { if (!CUE[kind]) return; cues.push({ kind, t: Math.max(0, s0 + t) }); if (!['good', 'bad', 'warn', 'ask', 'call', 'count'].includes(kind) && t > s1 - s0 - .35) late = true; } };
    const fn = SCENES[S.scene], before = problems.length; let tick = () => {}; late = false; if (!fn) problem(`${NOW}: ไม่รู้จักชนิดฉาก "${S.scene}" ใช้ได้: ${Object.keys(SCENES).join(', ')}`); else {
      checkAt(S, at.length);
      // ลองวาดตลอดฉากก่อน: ข้อมูลผิดต้องขึ้นเป็นข้อความที่แก้ตามได้ ไม่ใช่ภาพหายเงียบ ๆ
      try { tick = fn(g, S, K); for (let q = 0; q <= 8; q++) tick(dur * q / 8); if (/NaN|\[object|undefined/.test(g.outerHTML.replace(/href="[^"]*"/g, ""))) problem(`${NOW}: ข้อมูลบางช่องผิดชนิด ทำให้ภาพไม่ขึ้น`); } catch (e) { if (problems.length === before) problem(`${NOW}: วาดไม่ได้ ข้อมูลฉากไม่ครบหรือผิดชนิด (${e.message})`); }
      if (late && problems.length === before) problem(`${NOW}: ของในฉากขึ้นไม่ทันก่อนจบฉาก ให้ลดจำนวน หรือให้ขึ้นเร็วขึ้น (at น้อยลง)`);
      if (problems.length > before) tick = () => {};
    }
    plan.push({ s0, cues, want: readSound(S.sound, names, at.length), phraseAt: at.map((x) => s0 + x), main: s0 + K.T(Number.isInteger(S.at) ? S.at : 0) });
    let title = null; if (S.title) { title = G(world); const b = G(title), t = textBox(title, 0, 0, S.title, { size: 92, min: 56, maxW: 820, lines: 2, w: 800, lh: 1.36 }), w = t.w + 76, h = t.h + 26; rect(b, -w / 2, -h / 2, w, h, C.surface, 36); title._bar = rect(b, -60, h / 2 - 7, 120, 14, C.hot, 7); title._y = 330; }
    // คำบรรยายทีละวลี บรรทัดเดียว เว้นขอบซ้าย/ขวาจากปุ่มของแอป
    const ph = String(S.say ?? '').split('|').map((x) => x.trim()).filter(Boolean); NOW = `${NOW} คำบรรยาย`;
    const subs = clip.subtitles === false ? [] : ph.map((x, k) => { const q = G(root); const bx = G(q), t = textBox(q, 0, 0, x, { size: 54, min: 38, maxW: 700, lines: 1, fill: '#ffffff', hot: C.hot }); rect(bx, -t.w / 2 - 30, -t.size * .88, t.w + 60, t.size * 1.76, '#14173d', 24, { opacity: .88 }); put(q, 520, SUB_Y, 1, 0, 0); return { q, a: tm.phrases[k], b: k + 1 < ph.length ? tm.phrases[k + 1] : tm.end + .12 }; });
    return { g, i, s0, s1, dur, tick, title, subs };
  }); NOW = '';
  // โลโก้ FairDee มุมซ้ายบนทุกเฟรม (ฉากปิดมีโลโก้ใหญ่ในการ์ดแล้ว มุมจึงจางออก)
  const lg = IMGS.__logo, badge = G(root); if (lg) { const w = 250, h = (w * lg.h) / lg.w; rect(badge, 44, 76, w + 44, h + 36, '#ffffff', 22); el('image', { href: lg.url, x: 66, y: 94, width: w, height: h }, badge); }
  licenseTag(root, clip.license_no);
  // ตัวการ์ตูน (Skill 4): ย้ายฉาก/คำบรรยาย/โลโก้ขึ้นแผ่นบน ตัวการ์ตูนจึงอยู่ใต้ตัวหนังสือและกราฟิกทุกชิ้น เหนือแค่ฉากหลัง
  { const top = document.getElementById('top'); top.replaceChildren(); for (let q = world; q;) { const nx = q.nextSibling; top.appendChild(q); q = nx; } }
  if (o.avatar) { const A = o.avatar, sc = film.map((f, i) => ({ a: i ? f.s0 + MOVE / 2 : 0, b: i < n - 1 ? film[i + 1].s0 + MOVE / 2 : timing.dur + 1, av: A.scenes[i] ?? null }));
    if (!(await avatarBuild({ poses: A.poses, scenes: sc, env: A.env, safe: clip.subtitles === false ? H : SUB_Y - 62, gl: document.getElementById('avgl'), m: document.getElementById('avm') }))) problem('เครื่องนี้วาดตัวการ์ตูนไม่ได้ (เบราว์เซอร์ปิดการวาดภาพ 3 มิติ) ให้ลองอัปเดต Microsoft Edge หรือเอาตัวการ์ตูนออก'); }
  else await avatarBuild({ scenes: [], gl: document.getElementById('avgl'), m: document.getElementById('avm') });
  // จัดที่ให้ตัวการ์ตูน: ภาพในฉากที่ซ้อนกับตัว ย่อแล้วย้ายไปฝั่งตรงข้าม (ฐานภาพยังวางบนถนนเดิม) · ภาพไม่ซ้อนอยู่แล้วไม่แตะ
  const room = []; if (o.avatar) film.forEach((f, i) => {
    f.fit = ''; const v = o.avatar.scenes[i]; if (!v) return; const A = avatarBox(v, clip.subtitles === false ? H : SUB_Y - 62); if (!A) return;
    let B = null; world.removeAttribute('transform'); f.g.setAttribute('display', ''); f.g.removeAttribute('transform'); const o0 = document.getElementById('top').getBoundingClientRect();
    // กรอบเฉพาะของที่ "มองเห็น" บนจอ: ข้ามชิ้นที่จางหมด/ซ่อน และตัดส่วนที่อยู่นอกจอ (ตอนบินเข้า/ออก)
    const seen = (e) => { let a = 1; for (let q = e; q && q !== f.g.parentNode; q = q.parentNode) { if (q.getAttribute?.('display') === 'none') return 0; a *= +(q.getAttribute?.('opacity') ?? 1) * +(q.style?.opacity || 1); } return a; };
    for (let q = 2; q <= 10; q++) { try { f.tick(f.dur * q / 10); } catch {}
      for (const e of f.g.querySelectorAll('rect,circle,ellipse,path,image,text,line,polygon,polyline,use')) { if (seen(e) < .05) continue; const r = e.getBoundingClientRect(), x0 = Math.max(0, r.left - o0.left), y0 = Math.max(0, r.top - o0.top), x1 = Math.min(W, r.right - o0.left), y1 = Math.min(H, r.bottom - o0.top); if (x1 - x0 < 2 || y1 - y0 < 2) continue; B = B ? { x: Math.min(B.x, x0), y: Math.min(B.y, y0), r: Math.max(B.r, x1), b: Math.max(B.b, y1) } : { x: x0, y: y0, r: x1, b: y1 }; } }
    const gap = 24; if (!B) return; const over = Math.max(0, Math.min(B.r, A.x1 + gap) - Math.max(B.x, A.x0 - gap)) * Math.max(0, B.b - (A.y0 - gap)); if (over <= 0) return room.push({ i, k: 1 });
    // เลือกวิธีที่ภาพเปลี่ยนน้อยสุด: 1 ยกขึ้น 2 ย่อจากขอบบน (ภาพที่ไม่ได้วางบนถนน) 3 ย่อแล้วย้ายไปอีกฝั่ง (ฐานอยู่ที่เดิม)
    const top = f.title ? f.title._y + f.title.getBBox().height / 2 + 30 : 200, need = B.b - (A.y0 - gap), onRoad = B.b >= GROUND - 2;
    const right = (A.x0 + A.x1) / 2 > CX, l0 = right ? 40 : A.x1 + gap, l1 = right ? A.x0 - gap : W - 40, ks = Math.min(1, (l1 - l0) / (B.r - B.x));
    const opts = [{ k: ks, fit: ` translate(${n2((l0 + l1) / 2 - ks * (B.x + B.r) / 2)} ${n2(B.b * (1 - ks))}) scale(${n2(ks)})`, cost: 1 - ks, kind: ks < 1 ? 'side' : 'move' }];
    if (!onRoad && B.y - need >= top) opts.push({ k: 1, fit: ` translate(0 ${n2(-need)})`, cost: need / 1200, kind: 'lift' });
    if (!onRoad) { const kt = (A.y0 - gap - Math.max(top, B.y)) / (B.b - B.y), cy = Math.max(top, B.y); if (kt > 0) opts.push({ k: kt, fit: ` translate(${n2(CX * (1 - kt))} ${n2(cy - kt * B.y)}) scale(${n2(kt)})`, cost: 1 - kt, kind: 'top' }); }
    const best = opts.filter((x) => x.k >= .55).sort((a, b) => a.cost - b.cost)[0];
    if (!best) { room.push({ i, k: 0 }); return problem(`ฉาก ${i + 1}: ภาพในฉากนี้เต็มจอ ไม่มีที่ให้ตัวการ์ตูนยืนโดยไม่ทับ ให้เอาตัวการ์ตูนออกจากฉากนี้ หรือใช้ "size": "s" อีกฝั่ง`); }
    f.fit = best.fit; room.push({ i, k: best.k, kind: best.kind });
  });
  // ภาพนิ่ง: ไล่ดูทุกฉากทีละ 0.2 วิ ของในฉากต้องขยับ/ขึ้นใหม่/เปลี่ยน อย่างน้อยทุก STILL วิ (ผู้ใช้: ภาพนิ่งสนิทรับไม่ได้)
  const still = []; world.removeAttribute('transform'); film.forEach((f, i) => {
    if (!f.dur) return; f.g.setAttribute('display', ''); f.g.setAttribute('transform', f.fit ?? ''); const o0 = document.getElementById('top').getBoundingClientRect(), els = [...f.g.querySelectorAll('rect,circle,ellipse,path,image,text,line,polygon,polyline,use')];
    const alpha = (e) => { let a = 1; for (let q = e; q && q !== f.g.parentNode; q = q.parentNode) { if (q.getAttribute?.('display') === 'none') return 0; a *= +(q.getAttribute?.('opacity') ?? 1) * +(q.style?.opacity || 1); } return a; };
    const snap = () => els.map((e) => { const a = alpha(e); if (a < .05) return null; const r = e.getBoundingClientRect(); return [r.left - o0.left, r.top - o0.top, r.width, r.height, a, e.textContent, +(e.getAttribute('stroke-dashoffset') ?? 0)]; });
    const moved = (A, B) => A.some((x, k) => { const y = B[k]; if (!x !== !y) return true; if (!x) return false; return Math.max(Math.abs(x[0] - y[0]), Math.abs(x[1] - y[1]), Math.abs(x[2] - y[2]), Math.abs(x[3] - y[3])) > 12 || Math.abs(x[4] - y[4]) > .25 || x[5] !== y[5] || Math.abs(x[6] - y[6]) > .1; });
    const lo = i ? MOVE : 0, hi = f.dur - (i < n - 1 ? MOVE : 0); let ref = null, last = lo, worst = [0, 0];
    try { for (let t = lo; t <= hi + 1e-6; t += .2) { f.tick(t); const s = snap(); if (!ref || moved(ref, s)) { if (t - last > worst[1] - worst[0]) worst = [last, t]; ref = s; last = t; } } } catch { return; }
    if (hi - last > worst[1] - worst[0]) worst = [last, hi];
    if (worst[1] - worst[0] > STILL + .1) { const nm = auto && i === n - 1 ? 'จอปิด' : `ฉาก ${i + 1}`; still.push({ i, a: f.s0 + worst[0], b: f.s0 + worst[1] }); problem(`${nm}: ภาพนิ่งไม่มีอะไรขยับ ${(worst[1] - worst[0]).toFixed(1)} วิ (วินาทีที่ ${(f.s0 + worst[0]).toFixed(1)}–${(f.s0 + worst[1]).toFixed(1)}) เกิน ${STILL} วิ ให้ของในฉากขึ้นทีละชิ้นตามวลีที่พูด (ตั้ง at ให้เร็วขึ้น/กระจายหลายวลี) หรือแยกเป็น 2 ฉาก`); }
  });
  FILM = { badge, endAt: SC[n - 1].scene === 'end' ? film[n - 1].s0 : Infinity, film, far, mid, world, road, clouds, dur: timing.dur, n }; window.render(0);
  return { dur: timing.dur, problems: [...problems], sfx: pickSounds(plan, timing.dur, names), mids: film.map((f, i) => Math.max(f.s0, Math.min(timing.scenes[i].end - .05, f.s1 - MOVE - .02))), starts: film.map((f) => f.s0), room, still, auto };
};
window.render = (t) => {
  avatarRender(t);
  const { film, far, mid, world, road, clouds, n, badge, endAt } = FILM; show(badge, 1 - prog(t, endAt, .4)); let cam = 0; for (let i = 1; i < n; i++) cam += eio(prog(t, film[i].s0, MOVE));
  const drift = t * 5, x = cam * W; far.setAttribute('transform', `translate(${n2(-x * .25 - drift)} 0)`); mid.setAttribute('transform', `translate(${n2(-x * .55 - drift)} 0)`); world.setAttribute('transform', `translate(${n2(-x)} 0)`); road.setAttribute('transform', `translate(${n2(-x)} 0)`);
  clouds.forEach((c, i) => put(c.q, c.x + drift * .8 + Math.sin(t * .4 + i) * 12, c.y, c.s, 0, C === THEMES.dark ? .7 : .85));
  for (const f of film) {
    const on = t >= f.s0 - .001 && t <= f.s1 + .001; f.g.setAttribute('display', on ? '' : 'none'); f.title?.setAttribute('display', on ? '' : 'none');
    if (on) { const lt = t - f.s0; f.g.setAttribute('transform', `translate(${f.i * W} 0)${f.fit ?? ''}`); f.tick(lt); if (f.title) { const k = back(prog(lt, .12, .5)); put(f.title, f.i * W + CX, f.title._y + Math.sin(lt * 1.1) * 3, .7 + .3 * k, 0, f.i === 0 ? prog(lt, 0, .12) : 1); const bw = 220 * eo(prog(lt, .45, .6)); f.title._bar.setAttribute('x', -bw / 2); f.title._bar.setAttribute('width', n2(bw)); } }
    for (const s of f.subs) { const o = t >= s.a - .06 && t < s.b - .06; s.q.setAttribute('display', o ? '' : 'none'); if (o) put(s.q, 520, SUB_Y, .94 + .06 * eo(prog(t, s.a - .06, .16)), 0, 1); }
  }
};
