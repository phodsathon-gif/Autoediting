// ภาพประกอบครึ่งบนของจอ · พื้นที่ x 60–1020, y 190–600 (โลโก้อยู่มุมซ้ายบน คำบรรยายอยู่ใต้ y 640)
// ทุกชนิด (g, S, K) → tick(t) · K.T(k) = วินาทีของคลิปตอนเริ่มวลีที่ k · K.sfx(เสียง, เวลา, สำคัญแค่ไหน)
const GY = 575, PALE = '#a9addb';
const isText = (x) => (typeof x === 'string' && x.trim() !== '') || Number.isFinite(x);
const list = (v, name, min, max) => { if (!Array.isArray(v) || v.length < min || v.length > max || v.some((x) => !x || typeof x !== 'object')) { problem(`${NOW}: "${name}" ต้องเป็นรายการ ${min}–${max} อัน แต่ละอันเป็น { ... }`); return null; } return v; };
const num = (v, name) => { const n = typeof v === 'string' ? (v.trim() ? Number(v.replace(/,/g, '')) : NaN) : v; if (!Number.isFinite(n) || n < 0) { problem(`${NOW}: "${name}" ต้องเป็นตัวเลข`); return 0; } return n; };
const pop = (g, x, y, t, t0, s = 1) => put(g, x, y, s * back(prog(t, t0, .42)), 0, prog(t, t0, .1));
const decimals = (v) => Math.min(2, (String(v).split('.')[1] ?? '').length);
const burst = (p) => { const b = G(p); [[150, C.bad], [104, C.warn], [56, '#fff']].forEach(([r, c]) => { let d = ''; for (let i = 0; i < 20; i++) { const q = r * (i % 2 ? .52 : 1), A = (i / 20) * 6.283; d += `${i ? 'L' : 'M'}${n2(q * Math.cos(A))} ${n2(q * Math.sin(A))}`; } path(b, d + 'Z', c); }); return b; };
const TALL = ['man', 'woman', 'agent', 'doctor', 'worried', 'elder'];

// ของ 1–3 อย่างเรียงกัน: { art, label, mark, at, markAt, flip } · arrow = มีลูกศรจากซ้ายไปขวา
function row(g, items, K, o = {}) {
  const n = items.length, xs = [[540], [285, 795], [200, 540, 880]][n - 1], w = [620, 430, 290][n - 1];
  const R = items.map((s, i) => {
    if (!s.art) problem(`${NOW}: ภาพอันที่ ${i + 1} ต้องมี "art"`); const lab = isText(s.label), x = xs[i], t0 = K.T(s.at ?? i), room = lab ? 285 : 375;
    const a = artAt(g, s.art ?? 'policy', 0, 0, { h: TALL.includes(s.art) ? room : Math.min(room, 330), maxW: w - 20, flip: !!s.flip });
    const l = lab && pill(g, x, GY - a.h - 48, String(s.label), { size: 50, maxW: w, fill: '#fff' }), m = s.mark && mark(g, s.mark), tm = s.markAt != null ? K.T(s.markAt) : t0 + .3; if (l && l.w > w + 2) problem(`${NOW}: ป้าย "${s.label}" ยาวไป`);
    if (!s.still) K.sfx('pop', t0, 1); if (m) K.sfx({ good: 'ding', bad: 'wrong', warn: 'alert', ask: 'pingpong' }[s.mark], tm, 3);
    const mx = Math.min(1010, x + a.w / 2 + (n < 3 ? 20 : -14)), my = GY - a.h * (a.h > 260 ? .72 : .9);
    // still = ของชิ้นเดิมจากช่วงก่อน (อยู่กลางจอ) เลื่อนไปที่ใหม่ ไม่หายแล้วเด้งซ้ำ
    if (s.still) { const h0 = Math.min(TALL.includes(s.art) ? room : Math.min(room, 330), 600 * a.h / a.w), z = h0 / a.h; return (t) => { const q = eio(prog(t, t0, .4)), u = lerp(z, 1, q), X = lerp(540, x, q); put(a.g, X, GY, u); a.tick(t, 0); l && put(l, X, GY - a.h * u - 48); m && put(m, mx, my, back(prog(t, tm, .4)) * (n < 3 ? 1.2 : .95), 0, prog(t, tm, .1)); }; }
    return (t) => { pop(a.g, x, GY, t, t0); a.tick(t, 0); l && l.pop(t, t0 + .12); m && put(m, mx, my, back(prog(t, tm, .4)) * (n < 3 ? 1.2 : .95), 0, prog(t, tm, .1)); };
  });
  const L = o.arrow ? items.slice(1).map((s, i) => { const q = G(g), a = xs[i] + w / 2 - 20, b = xs[i + 1] - w / 2 + 20, len = Math.max(60, b - a), x0 = (xs[i] + xs[i + 1]) / 2 - len / 2; line(q, `M0 0 H${len - 14}`, C.hot, 14); line(q, `M${len - 36} -24 L${len - 8} 0 L${len - 36} 24`, C.hot, 14); const t0 = K.T(s.at ?? i + 1) - .12; return (t) => put(q, x0, GY - 150, 1, 0, prog(t, t0, .15)); }) : [];
  return (t) => { R.forEach((f) => f(t)); L.forEach((f) => f(t)); };
}

const PICS = {
  show(g, S, K) { const it = list(S.items ?? [{ art: S.art, label: S.label, mark: S.mark, at: S.at ?? 0, markAt: S.markAt }], 'items', 1, 3); return it ? row(g, it, K, S) : () => {}; },
  // รถชน · hit = car2 motorcycle tree pole · then = ของที่ขึ้นมาแทนหลังชน (อันแรกยืนกลางก่อน แล้วรถออกไปเมื่ออันที่สองมา)
  crash(g, S, K) {
    const hit = S.hit ?? 'car2', ok = ['car2', 'motorcycle', 'tree', 'pole']; if (!ok.includes(hit)) problem(`${NOW}: "hit" ใช้ได้: ${ok.join(', ')}`); const mv = hit === 'car2' || hit === 'motorcycle';
    const sh = G(g), car = artAt(sh, 'car', 0, 0, { h: 190 }), cr = artAt(sh, 'carcrash', 0, 0, { h: 235 }), o = artAt(sh, ok.includes(hit) ? hit : 'car2', 0, 0, { h: mv ? 190 : 370, maxW: 420, flip: mv }), boom = burst(g);
    const th = Math.max(K.T(0) + .5, K.T(S.at ?? 0) + .35), th0 = K.T(0), th1 = Math.min(.75, th - th0 + .15); K.sfx('brake', th - Math.min(.6, th1), 4); K.sfx('crash', th, 9);
    const then = S.then ? list(S.then, 'then', 1, 2) : null, t1 = then && Math.max(th + .55, K.T(then[0].at ?? 1)), t2 = then?.[1] ? Math.max(t1 + .6, K.T(then[1].at ?? 2)) : t1;
    const A = then?.map((s, i) => { if (!s.art) problem(`${NOW}: "then" อันที่ ${i + 1} ต้องมี "art"`); const lab = isText(s.label), a = artAt(g, s.art ?? 'worried', 0, 0, { h: lab ? 285 : 340, maxW: then.length > 1 ? 400 : 600 }), x = then.length > 1 ? [270, 770][i] : 540, l = lab && pill(g, x, GY - a.h - 48, String(s.label), { size: 50, maxW: 480, fill: '#fff' }), m = s.mark && mark(g, s.mark), t0 = i ? t2 : t1; K.sfx('pop', t0, 1); if (m) K.sfx({ good: 'ding', bad: 'wrong', warn: 'alert', ask: 'pingpong' }[s.mark], t0 + .35, 3); return { a, x, l, m, t0 }; });
    const xa = mv ? 310 : 400, xo = mv ? 770 : 690;
    return (t) => {
      const u = prog(t, th - th1, th1), af = t - th, k = af < 0 ? 0 : Math.exp(-af * 6), rec = eo(prog(t, th, .5)), out = then ? eio(prog(t, t2 - .12, .4)) : 0, x1 = lerp(-300, xa, u) - 22 * rec, x2 = mv ? lerp(1380, xo, u) + 26 * rec : xo;
      sh.setAttribute('transform', `translate(${n2(Math.sin(t * 70) * 16 * k - out * 1400)} ${n2(Math.cos(t * 83) * 8 * k)})`); put(car.g, x1, GY, 1, 0, af < 0 ? 1 : 0); put(cr.g, x1, GY, 1, 0, af < 0 ? 0 : 1); put(o.g, x2, GY, 1, mv ? 0 : 6 * rec); car.tick(t, x1); o.tick(t, -x2); cr.tick(Math.max(0, af));
      put(boom, 540, GY - 120, af < 0 ? 0 : back(prog(af, 0, .25)), af * 20, af < 0 ? 0 : 1 - prog(af, .35, .35));
      A?.forEach((s, i) => { const x = i || A.length < 2 ? s.x : lerp(540, s.x, out); pop(s.a.g, x, GY, t, s.t0); s.a.tick(t); if (s.l) put(s.l, x, GY - s.a.h - 48, back(prog(t, s.t0 + .12, .4)), 0, prog(t, s.t0 + .12, .1)); if (s.m) put(s.m, x + s.a.w / 2 + 14, GY - s.a.h * .72, back(prog(t, s.t0 + .35, .4)) * 1.15, 0, prog(t, s.t0 + .35, .1)); });
    };
  },
  // ตัวเลขใหญ่นับขึ้น
  number(g, S, K) {
    const v = num(S.value, 'value'), dec = decimals(S.value), c = G(g), tn = K.T(S.at ?? K.n - 1); rect(c, -430, -195, 860, 390, '#fff', 40); if (isText(S.prefix)) textBox(c, 0, -122, S.prefix, { size: 46, maxW: 780, lines: 1, fill: C.muted, w: 600 });
    let size = 170; while (size > 70 && tw(fmt(v, dec), size, 800) > 780) size -= 4; const n = el('text', { x: 0, y: isText(S.unit) ? 64 : 90, 'font-size': size, 'font-weight': 800, 'text-anchor': 'middle', fill: S.tone ? toneOf(S.tone) : C.hot }, c); if (isText(S.unit)) textBox(c, 0, 138, S.unit, { size: 48, lines: 1, maxW: 780 });
    K.sfx('count', tn, 3); const t0 = Math.min(K.T(0), tn - .3);
    return (t) => { pop(c, 560, 400, t, t0); n.textContent = fmt(v * eo(prog(t, tn - .1, .85)), dec); };
  },
  // แท่งเทียบเงิน สูงตามสัดส่วนจริง
  bars(g, S, K) {
    const gr = list(S.groups, 'groups', 1, 3); if (!gr) return () => {}; const ser = S.series ?? [], all = []; gr.forEach((q, i) => { const b = list(q.bars, `groups อันที่ ${i + 1} bars`, 1, 2); b?.forEach((x, j) => all.push({ i, j, v: num(x.value, 'value'), at: x.at })); if (!isText(q.label)) problem(`${NOW}: "groups" อันที่ ${i + 1} ต้องมี "label"`); });
    if (!all.length) return () => {}; if (all.length > 4) problem(`${NOW}: แท่งรวมกันไม่เกิน 4 แท่ง`); const max = Math.max(...all.map((x) => x.v), 1), cw = 900 / gr.length, two = gr.some((q) => q.bars?.length > 1); if (two && ser.length !== 2) problem(`${NOW}: มีแท่งคู่ ต้องใส่ "series" 2 ชื่อ เพื่อบอกว่าสีไหนคืออะไร`);
    const bw = Math.min(152, cw / 2 - 30), H0 = two ? 315 : 350;
    const B = all.map((b, k) => { const pair = gr[b.i].bars.length > 1, x = 90 + cw * (b.i + .5) + (pair ? (b.j ? 1 : -1) * (bw / 2 + 14) : 0), col = two ? (b.j ? C.hot : PALE) : b.v === max ? C.hot : PALE; const t0 = K.T(b.at ?? k); K.sfx(b.v === max ? 'count' : 'pop', t0, b.v === max ? 3 : 1);
      return { r: rect(g, x - bw / 2, GY, bw, 0, col, 10), n: textless(g, x, 46), v: b.v, t0, x, dec: decimals(gr[b.i].bars[b.j].value) }; });
    const lab = gr.map((q, i) => { const t = textBox(g, 90 + cw * (i + .5), GY + 36, q.label ?? '', { size: 44, maxW: cw - 20, lines: 1 }); return { t, t0: Math.min(...B.filter((_, k) => all[k].i === i).map((b) => b.t0)) }; });
    if (two) { let x = 1020; [...ser].reverse().forEach((s, i) => { const t = textBox(g, x, 122, s, { size: 40, anchor: 'end', lines: 1, maxW: 400 }); circ(g, x - t.w - 28, 122, 14, i ? PALE : C.hot); x -= t.w + 80; }); if (x < 330) problem(`${NOW}: ชื่อใน "series" ยาวไป`); }
    return (t) => { lab.forEach((l) => show(l.t, prog(t, l.t0, .2))); B.forEach((b) => { const k = eo(prog(t, b.t0, b.v === max ? .85 : .55)), h = Math.max(8, (b.v / max) * H0) * k; b.r.setAttribute('y', n2(GY - h)); b.r.setAttribute('height', n2(h)); b.n.setAttribute('y', n2(GY - h - 14)); b.n.textContent = fmt(b.v * k, b.dec); show(b.n, prog(t, b.t0, .1)); }); };
  },
  // รายการ 2–3 ข้อ ขึ้นทีละข้อ · value = ข้อความชิดขวา
  list(g, S, K) {
    const it = list((S.items ?? []).map?.((x) => (typeof x === 'string' ? { text: x } : x)), 'items', 2, 3); if (!it) return () => {}; const n = it.length, rh = n === 3 ? 134 : 170, y0 = 400 - ((n - 1) * rh) / 2;
    const R = it.map((s, i) => { const c = G(g), y = y0 + i * rh, t0 = K.T(s.at ?? Math.max(0, K.n - n + i)), h = rh - 18; if (!isText(s.text)) problem(`${NOW}: "items" อันที่ ${i + 1} ต้องมี "text"`); rect(c, -440, -h / 2, 880, h, '#fff', 30);
      if (s.mark) put(mark(c, s.mark), -372, 0, .8); else { circ(c, -372, 0, 42, C.primary); textBox(c, -372, 0, String(i + 1), { size: 48, fill: '#fff' }); } const val = isText(s.value) ? textBox(c, 405, 0, s.value, { size: 50, anchor: 'end', maxW: 330, lines: 1, w: 800 }) : null; textBox(c, -300, 0, s.text ?? '', { size: 52, anchor: 'start', maxW: 690 - (val ? val.w + 30 : 0), lines: n === 2 ? 2 : 1, lh: 1.2 });
      K.sfx(s.mark ? { good: 'ding', bad: 'wrong', warn: 'alert', ask: 'pingpong' }[s.mark] : 'tick', t0, 2); return (t) => put(c, 540 + 260 * (1 - eo(prog(t, t0, .45))), y, 1, 0, prog(t, t0, .18)); });
    return (t) => R.forEach((f) => f(t));
  },
  // เงินก้อนเดียว แบ่งสองฝ่าย
  split(g, S, K) {
    const a = S.left ?? {}, b = S.right ?? {}; if (!isText(a.label) || !isText(b.label)) problem(`${NOW}: "split" ต้องมี left และ right ที่มี "label"`); const real = a.value != null && b.value != null, va = real ? num(a.value, 'left value') : 1, vb = real ? num(b.value, 'right value') : 3; if (!real && (a.value != null || b.value != null)) problem(`${NOW}: "split" ใส่ value ต้องใส่ทั้งสองฝั่ง`);
    const t1 = K.T(S.at ?? 1), k0 = clamp(va / Math.max(1, va + vb), .12, .88), X = 90, BW = 900, y = 290, h = 130; textBox(g, 620, 232, S.total ?? 'ค่าเสียหายทั้งหมด', { size: 46, lines: 1, maxW: 700 });
    const F = rect(g, X, y, BW, h, C.muted, 22), A = rect(g, X, y, 10, h, C.hot, 22), B = rect(g, X, y, 10, h, C.primary, 22), txt = (s) => `${s.label ?? ''}${real ? ` ${fmt(num(s.value, 'value'), decimals(s.value))}` : ''}`;
    const la = pill(g, 280, 520, txt(a), { size: 46, maxW: 450, fill: C.hot, ink: C.primary }), lb = pill(g, 800, 520, txt(b), { size: 46, maxW: 450, fill: C.primary, ink: '#fff' }), wa = line(g, '', C.hot, 10), wb = line(g, '', C.primary, 10); K.sfx('coin', t1, 3);
    return (t) => { const k = eio(prog(t, t1, .5)), wA = (BW - 30 * k) * k0, on = t >= t1 ? 1 : 0, kk = prog(t, t1 + .25, .3); show(F, 1 - on); F.setAttribute('width', n2(BW * eo(prog(t, K.T(0), .45)))); A.setAttribute('width', n2(wA)); B.setAttribute('x', n2(X + wA + 30 * k)); B.setAttribute('width', n2(BW - 30 * k - wA)); show(A, on); show(B, on);
      [[wa, X + wA / 2, 280], [wb, X + wA + 30 + (BW - 30 - wA) / 2, 800]].forEach(([e, x0, x1]) => e.setAttribute('d', kk > 0 ? `M${n2(x0)} ${y + h} L${n2(lerp(x0, x1, kk))} ${n2(lerp(y + h, 480, kk))}` : '')); la.pop(t, t1 + .3); lb.pop(t, t1 + .42); };
  },
  // รูปของผู้ใช้ เต็มครึ่งบน (fit: "contain" = เห็นครบทั้งรูป เหมาะกับเอกสาร)
  photo(g, S, K) {
    const im = IMGS[S.image]; if (!im) { problem(`${NOW}: ไม่พบรูป "${S.image}" ในโฟลเดอร์ ภาพ`); return () => {}; } K.sfx('camera', K.T(0), 2);
    if (S.fit === 'contain') { const s = Math.min(900 / im.w, 430 / im.h), c = G(g), w = im.w * s, h = im.h * s; rect(c, -w / 2 - 18, -h / 2 - 18, w + 36, h + 36, '#fff', 24); el('image', { href: im.url, x: -w / 2, y: -h / 2, width: w, height: h }, c); return (t) => pop(c, w > 620 ? 540 : 620, 400, t, K.T(0)); }
    const s = Math.max(W / im.w, 800 / im.h), c = G(g), w = im.w * s, h = im.h * s; el('image', { href: im.url, x: -w / 2, y: -h / 2, width: w, height: h }, c); return (t) => put(c, 540, 400, 1 + .02 * Math.max(0, t - K.T(0)));
  },
  // ภาพที่ Claude วาดเอง viewBox 960×400 · <g data-at="1" data-in="pop|left|right|up|fade">
  custom(g, S, K, [X0, Y0, BW, BH] = [60, 200, 960, 400]) {
    const src = SVGS[S.svg]; if (!src) { problem(`${NOW}: ไม่พบไฟล์ ภาพ/${S.svg}`); return () => {}; } const d = new DOMParser().parseFromString(src, 'image/svg+xml').documentElement; if (d.nodeName !== 'svg') { problem(`${NOW}: ไฟล์ ${S.svg} ไม่ใช่ SVG ที่ใช้ได้`); return () => {}; }
    d.querySelectorAll('script,foreignObject').forEach((e) => e.remove()); const vb = (d.getAttribute('viewBox') ?? '0 0 960 400').split(/[\s,]+/).map(Number), s = Math.min(BW / vb[2], BH / vb[3]); if (!(s > 0)) { problem(`${NOW}: viewBox ของ ${S.svg} ผิด`); return () => {}; }
    const r = G(g, { transform: `translate(${X0 + BW / 2 - (vb[2] * s) / 2} ${Y0 + BH - vb[3] * s}) scale(${s}) translate(${-vb[0]} ${-vb[1]})` }); [...d.childNodes].forEach((x) => r.appendChild(document.importNode(x, true)));
    const it = [...r.querySelectorAll('[data-at]')].map((e) => { const k = +e.dataset.at; if (!Number.isInteger(k) || k < 0 || k >= K.n) problem(`${NOW}: data-at="${e.dataset.at}" ใน ${S.svg} ต้องเป็นเลขวลี 0 ถึง ${K.n - 1}`); const t0 = K.T(k) + (+e.dataset.delay || 0), bb = e.getBBox(); K.sfx(e.dataset.sound ?? 'pop', t0, e.dataset.sound ? 8 : 1); return { e, t0, m: e.dataset.in ?? 'pop', base: e.getAttribute('transform') ?? '', cx: bb.x + bb.width / 2, cy: bb.y + bb.height / 2 }; });
    return (t) => it.forEach(({ e, t0, m, base, cx, cy }) => { const q = 260 * (1 - eo(prog(t, t0, .5))); show(e, prog(t, t0, .12)); e.setAttribute('transform', `${base} ${m === 'left' ? `translate(${-q} 0)` : m === 'right' ? `translate(${q} 0)` : m === 'up' ? `translate(0 ${q})` : m === 'fade' ? '' : `translate(${cx} ${cy}) scale(${Math.max(.001, n2(back(prog(t, t0, .42))))}) translate(${-cx} ${-cy})`}`); });
  },
};
const textless = (g, x, size) => el('text', { x, 'font-size': size, 'font-weight': 800, 'text-anchor': 'middle', fill: C.text }, g);
let SVGS = {};
