// คลิปพูดหน้ากล้อง: ภาพคนจริง (canvas) + กราฟิก (svg) · เวลา t = วินาทีของคลิปใหม่
// window.build({clip, cut, frames, n, images, svgs, logo, sounds}) → {dur, sfx, problems, mids, pics} · await render(t)
const PH = 800, EDGE = '#14173d', FPS = 30, END = 3;
async function loadImg(url) { const i = new Image(); i.src = url; await i.decode(); return { url, w: i.naturalWidth || 400, h: i.naturalHeight || 400 }; }
// เลขวลีทุกช่องที่ลงท้ายด้วย at / At ต้องมีจริง
const checkAt = (o, n) => { if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) { if (/^at$|At$/.test(k) && v != null) { if (!Number.isInteger(v) || v < 0 || v >= n) problem(`${NOW}: "${k}" ต้องเป็นเลขวลี 0 ถึง ${n - 1} (ช่วงนี้มี ${n} วลี)`); } else checkAt(v, n); } };
window.build = async (o) => {
  const { clip, cut } = o, S = cut.scenes, body = cut.body, E = clip.end ?? {}, dur = clip.end === false ? body : body + END; problems.length = 0; C = THEMES.light;
  await Promise.all([600, 700, 800].map((w) => document.fonts.load(`${w} 40px NST`, 'กขa1'))); IMGS = {}; SVGS = o.svgs ?? {};
  for (const [k, u] of Object.entries(o.images ?? {})) { try { IMGS[k] = await loadImg(u); } catch { problem(`เปิดรูป ${k} ไม่ได้`); } } const logo = await loadImg(o.logo);
  const root = document.getElementById('stage'); root.replaceChildren(); const cues = []; const cue = (kind, t, w, scene) => cues.push({ kind, t: Math.max(0, t), w, scene });
  // ---------- หน้าคน ----------
  const F = clip.face ?? {}, fx = (F.x ?? 50) * 10.8, fy = (F.y ?? 42) * 19.2, fh = (F.h ?? 38) * 19.2, down = clamp(1300 - fy, 0, PH), chin = fy + fh / 2, capY = clamp(chin + 190, 1240, 1440);
  const runs = []; clip.scenes.forEach((s, i) => { if (!s.pic) return; const l = runs.at(-1), b = S[i + 1]?.start ?? body; if (l && l.k === i - 1) { l.b = b; l.k = i; } else runs.push({ a: S[i].start, b, k: i, k0: i }); });
  const open = (t) => Math.max(0, ...runs.map((r) => eio(prog(t, r.a - .05, .32)) * (r.b >= body - .01 ? 1 : 1 - eio(prog(t, r.b - .22, .24)))));
  // ขนาดภาพสลับใกล้/ไกลทุกรอยตัด แล้วค่อย ๆ ซูมเข้า
  const shots = cut.shots.map((s, i) => ({ ...s, d: s.n / FPS, z0: i % 2 ? 1.1 : 1 })); shots.forEach((s) => { s.z1 = s.z0 + Math.min(.08, s.d * .022); });
  // ---------- เส้นพุ่งตอนเปิด ----------
  const speed = G(root), hookT = clip.hook === false ? 0 : Math.min(2.2, (S[0].phrases[1] ?? S[0].end) + .55), rays = hookT ? Array.from({ length: 40 }, (_, i) => ({ e: path(speed, '', '#ffffff', { opacity: .92 }), a: i * 9 + (i * 37) % 7, r: 730 + (i * 97) % 190 })) : []; if (hookT) cue('whoosh', 0, 5, 0);
  // ---------- ภาพครึ่งบน ----------
  const top = G(root); rect(el('clipPath', { id: 'pc' }, el('defs', {}, root)), 0, 0, W, PH, '#000'); const pan = G(top, { 'clip-path': 'url(#pc)' }); rect(pan, 0, 0, W, PH, C.bg); circ(pan, 930, 120, 260, mix(C.bg, C.tint, .06)); circ(pan, 120, 620, 190, mix(C.bg, C.tint, .05)); rect(pan, 0, 566, W, PH, mix(C.bg, C.tint, .12)); rect(top, 0, PH - 10, W, 12, C.hot);
  runs.forEach((r) => cue('whoosh', r.a - .05, 2, r.k0));
  const parts = [], main = [];
  clip.scenes.forEach((s, i) => {
    NOW = `ช่วง ${i + 1}`; const tm = S[i], n = tm.phrases.length, T = (k) => tm.phrases[clamp(Math.round(k), 0, n - 1)], K = { T, n, sfx: (k, t, w) => cue(k, t, w, i) }; checkAt(s, n); main[i] = T(n - 1);
    if (s.big != null && !(Number.isInteger(s.big) && s.big >= 0 && s.big < n)) problem(`${NOW}: "big" ต้องเป็นเลขวลี 0 ถึง ${n - 1}`);
    if (!s.pic) return; if (typeof s.pic !== 'object' || !Object.hasOwn(PICS, s.pic.type)) return problem(`${NOW}: "pic" ต้องมี "type" เป็นหนึ่งใน ${Object.keys(PICS).join(', ')}`);
    const g = G(pan), before = problems.length; let tick = () => {}; try { tick = PICS[s.pic.type](g, s.pic, K); } catch (e) { if (problems.length === before) problem(`${NOW}: ข้อมูลภาพ "${s.pic.type}" ไม่ถูกรูปแบบ (${e.message})`); }
    const a = clip.scenes[i - 1]?.pic ? tm.start : tm.start - .34, b = S[i + 1]?.start ?? body + 1; parts.push((t) => { const on = t >= a && t < b; g.setAttribute('display', on ? '' : 'none'); if (on) tick(t); });
  });
  // ---------- คำบรรยาย ----------
  const caps = [], notes = []; clip.scenes.forEach((s, i) => {
    NOW = `ช่วง ${i + 1}`; const tm = S[i], ph = s.say.split('|').map((x) => x.trim()).filter(Boolean), half = !!s.pic;
    ph.forEach((x, k) => {
      const big = s.big === k, g = G(root), q = textBox(g, 0, 0, x, { size: big ? 150 : 92, min: big ? 90 : half ? 60 : 72, maxW: 950, lines: half ? 1 : 2, w: 800, fill: '#ffffff', hot: '#ff9a3c', lh: 1.28 }); if (half && x.includes('\n')) problem(`${NOW}: ช่วงที่มีภาพ คำบรรยายต้องบรรทัดเดียว ห้ามมี \\n`);
      q.querySelectorAll('text').forEach((e) => { for (const [a, v] of [['paint-order', 'stroke'], ['stroke', EDGE], ['stroke-width', big ? 34 : 24], ['stroke-linejoin', 'round']]) e.setAttribute(a, v); });
      const a = tm.phrases[k], b = tm.phrases[k + 1] ?? (S[i + 1]?.start ?? body); if (b - a < .28) problem(`${NOW}: วลี "${x.replace(/[*\n]/g, '')}" ขึ้นจอสั้นไป (${(b - a).toFixed(2)} วิ) ให้รวมกับวลีข้าง ๆ`); caps.push({ g, a, b, half, big }); if (big) cue('pop', a + .05, 5, i);
    });
    if (s.note && s.button) problem(`${NOW}: ใส่ note กับ button พร้อมกันไม่ได้`); const b = S[i + 1]?.start ?? body;
    if (s.note) { const g = G(root), x = textBox(g, 0, 0, `＊${s.note}`, { size: 44, maxW: 900, lines: 1, fill: '#fff' }); rect(g, -x.w / 2 - 28, -38, x.w + 56, 76, EDGE, 20, { opacity: .85 }); g.appendChild(x); const a = tm.phrases[s.noteAt ?? 0]; notes.push((t) => put(g, 540, 1600, 1, 0, t < b ? prog(t, a, .2) : 0)); }
    if (s.button) { const g = pill(root, 540, 1600, s.button, { size: 56, padX: 64, maxW: 820, fill: C.hot, ink: C.primary }), a = tm.phrases[s.buttonAt ?? 0]; cue('pingpong', a, 6, i); notes.push((t) => put(g, 540, 1600, back(prog(t, a, .4)) * (1 + .03 * Math.sin((t - a) * 6)), 0, prog(t, a, .1))); }
  });
  // ---------- โลโก้มุมจอ + จอปิด ----------
  const badge = G(root), lh = 250 * logo.h / logo.w; rect(badge, 44, 76, 294, lh + 36, '#fff', 22); el('image', { href: logo.url, x: 66, y: 94, width: 250, height: lh }, badge);
  let endTick = () => {}; if (clip.end !== false) {
    NOW = 'จอปิด'; const end = G(root), ct = Array.isArray(E.contact) ? E.contact : []; if (ct.length > 2) problem('จอปิด: "contact" ใส่ได้ไม่เกิน 2 บรรทัด'); rect(end, 0, 0, W, H + 60, C.bg); circ(end, 960, 260, 420, mix(C.bg, C.tint, .06)); circ(end, 90, 1640, 480, mix(C.bg, C.tint, .07)); rect(end, 0, -12, W, 14, C.hot);
    const L = [E.text && [E.text, 56, C.text, 700], E.name && [E.name, 56, C.text, 800], ...ct.map((x) => [x, 46, C.muted, 600])].filter(Boolean), ch = 330 + L.length * 84, c = G(end); rect(c, -430, -ch / 2, 860, ch, '#fff', 56); const w = 620, h = w * logo.h / logo.w; el('image', { href: logo.url, x: -w / 2, y: -ch / 2 + 95, width: w, height: h }, c); L.forEach(([x, z, f, q], i) => textBox(c, 0, -ch / 2 + 95 + h + 80 + i * 84, x, { size: z, fill: f, w: q, maxW: 780, lines: 1 }));
    const b = E.action && pill(end, 540, 0, E.action, { size: 64, padX: 70, maxW: 900, fill: C.primary, ink: '#ffffff' }), e0 = body - .05; cue('whoosh', e0, 6, -1); cue('sparkle', e0 + .35, 6, -1);
    endTick = (t) => { const k = eio(prog(t, e0, .45)); end.setAttribute('display', k > 0 ? '' : 'none'); end.setAttribute('transform', `translate(0 ${n2((H + 20) * (1 - k))})`); put(c, 540, 840, .8 + .2 * back(prog(t, e0 + .25, .5))); b && put(b, 540, 840 + ch / 2 + 110, back(prog(t, e0 + .75, .4)) * (1 + .02 * Math.sin(t * 5)), 0, prog(t, e0 + .75, .1)); };
  }
  licenseTag(root, clip.license_no);   // ชิ้นสุดท้ายใน root: อยู่บนทุกอย่างรวมจอปิด
  // ---------- วาด ----------
  const cv = document.getElementById('v').getContext('2d'); cv.imageSmoothingQuality = 'high'; let last = [0, null];
  const load = async (n) => { if (last[0] !== n) { const i = new Image(); i.src = `${o.frames}/${String(n).padStart(6, '0')}.jpg`; await i.decode(); last = [n, i]; } return last[1]; };
  window.render = async (t) => {
    const s = shots.findLast((x) => t >= x.t - 1e-4) ?? shots[0], lt = t - s.t, im = await load(clamp(s.a + Math.min(s.n - 1, Math.round(lt * FPS)) + 1, 1, o.n)), p = open(t);
    const z = lerp(s.z0, s.z1, clamp(lt / s.d)) + (hookT && t < 1.2 ? .28 * (1 - eo(prog(t, 0, .5))) : 0), y = fy + down * p; cv.drawImage(im, fx - fx * z, y - fy * z, W * z, H * z);
    const sp = hookT ? 1 - prog(t, hookT - .4, .4) : 0; speed.setAttribute('display', sp > 0 ? '' : 'none'); if (sp > 0) rays.forEach((r, i) => { const A = (r.a + Math.floor(t * 12) * 47 % 9) * Math.PI / 180, r0 = r.r + 330 * (1 - sp) + 60 * Math.sin(t * 40 + i * 2), P = (q, u) => `${n2(540 + q * Math.cos(A + u) * .74)} ${n2(960 + q * Math.sin(A + u) * 1.2)}`; r.e.setAttribute('d', `M${P(r0, 0)} L${P(1300, .02)} L${P(1300, -.02)} Z`); });
    top.setAttribute('display', p > 0 ? '' : 'none'); top.setAttribute('transform', `translate(0 ${n2(-(PH + 10) * (1 - p))})`); parts.forEach((f) => f(t));
    caps.forEach((c) => { const on = t >= c.a - .02 && t < c.b - .02 && t < body - .02; c.g.setAttribute('display', on ? '' : 'none'); if (on) put(c.g, 540, c.half ? 702 - (PH + 10) * (1 - p) : capY, .8 + .2 * back(prog(t, c.a - .02, .2))); });
    notes.forEach((f) => f(t)); endTick(t); avatarRender(t);
  };
  // ---------- เสียงประกอบ ----------
  const names = o.sounds ?? []; let got = cues;
  clip.scenes.forEach((s, i) => { NOW = `ช่วง ${i + 1}`; if (s.sound == null) return; got = got.filter((c) => c.scene !== i); for (const x of Array.isArray(s.sound) ? s.sound : [s.sound]) { if (x === 'none') continue; const [k, w] = String(x).split('@'); if (!names.includes(k)) problem(`${NOW}: ไม่มีเสียง "${k}" ใช้ได้: ${names.join(', ')} หรือ none`); else if (w !== undefined && !(/^\d+$/.test(w) && +w < S[i].phrases.length)) problem(`${NOW}: "${x}" หลัง @ ต้องเป็นเลขวลี 0 ถึง ${S[i].phrases.length - 1}`); else got.push({ kind: k, t: w === undefined ? S[i].phrases[0] : S[i].phrases[+w], w: 8, scene: i }); } });
  const sfx = []; got.filter((c) => c.t < dur - .2).sort((a, b) => b.w - a.w || a.t - b.t).forEach((c) => { const pair = (a, b) => a === 'brake' && b === 'crash'; if (sfx.every((q) => Math.abs(q.t - c.t) >= (pair(c.kind, q.kind) || pair(q.kind, c.kind) ? .2 : c.w >= 8 ? .12 : .3))) sfx.push(c); }); sfx.sort((a, b) => a.t - b.t);
  // ---------- ตัวการ์ตูน (Skill 4) ----------
  // canvas ตัวการ์ตูนอยู่ระหว่างภาพคน (#v) กับกราฟิก/คำบรรยาย (#stage) จึงไม่ทับตัวหนังสือ · ปากต้องอยู่เหนือคำบรรยายและป้ายล่าง
  const avs = o.avatar?.scenes ?? clip.scenes.map(() => null);
  // เส้นบนสุดของคำบรรยายแต่ละฉาก วัดจากตัวหนังสือจริง (ตัวใหญ่/2 บรรทัดสูงกว่า) เผื่อตอนเด้งขยาย 10% · ฉากมีแผงภาพ: ตาต้องอยู่ใต้แผง
  const capTop = clip.scenes.map((s, i) => Math.min(H, ...caps.filter((c) => !c.half && c.a >= S[i].start - 1e-3 && c.a < (S[i + 1]?.start ?? body + 1)).map((c) => { const bb = c.g.getBBox(); return capY + bb.y * 1.1 - 12; })));
  if (!(await avatarBuild({ poses: o.avatar?.poses ?? {}, scenes: clip.scenes.map((s, i) => ({ a: S[i].start, b: S[i + 1]?.start ?? body, av: avs[i], safe: s.pic ? H : capTop[i], floor: s.pic ? PH + 70 : 0 })), env: o.avatar?.env, gl: document.getElementById('avgl'), m: document.getElementById('avm') })))
    problem('เครื่องนี้วาดตัวการ์ตูนไม่ได้ (เบราว์เซอร์ปิดการวาดภาพ 3 มิติ) ให้ลองอัปเดต Microsoft Edge หรือเอาตัวการ์ตูนออก');
  await render(0); return { dur, body, sfx: sfx.map(({ kind, t, scene }) => ({ kind, t, scene })), problems, S: S.map((s, i) => ({ a: s.start, b: S[i + 1]?.start ?? body, half: !!clip.scenes[i].pic })) };
};
