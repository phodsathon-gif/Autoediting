// ตัวช่วยกลาง + ชุดสี (โทนสีจากโลโก้ FairDee: น้ำเงิน #2c317d ส้ม #f58720)
const W = 1080, H = 1920, CX = 540, GROUND = 1345, MID = 950, SUB_Y = 1530;
const THEMES = {
  light: { bg: '#e9eaf7', surface: '#ffffff', surface2: '#f1f2f9', text: '#2c317d', muted: '#62668a', border: '#dcdeee', hot: '#f58720', tint: '#2c317d',
    primary: '#2c317d', onPrimary: '#ffffff', soft: '#e9eaf7', good: '#1a7f37', goodSoft: '#e3f4e8', warn: '#f58720', warnSoft: '#fef0e1', bad: '#c62828', badSoft: '#fde8e8' },
  dark: { bg: '#14173d', surface: '#1f2358', surface2: '#282d6b', text: '#f1f2fb', muted: '#aeb2d9', border: '#3a3f86', hot: '#f58720', tint: '#7078dc',
    primary: '#f58720', onPrimary: '#14173d', soft: '#2c317d', good: '#4cc272', goodSoft: '#15301f', warn: '#ffb561', warnSoft: '#3d2a18', bad: '#ff6b6b', badSoft: '#3a1717' },
};
let C = THEMES.light;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const prog = (t, t0, d) => clamp((t - t0) / d);
const eo = (x) => 1 - Math.pow(1 - clamp(x), 3);
const eio = (x) => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const back = (x) => { x = clamp(x); const c = 1.5; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
const lerp = (a, b, k) => a + (b - a) * k;
const mix = (a, b, k) => { const h = (s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)); const [x, y] = [h(a), h(b)]; return '#' + x.map((v, i) => Math.round(lerp(v, y[i], k)).toString(16).padStart(2, '0')).join(''); };
const n2 = (v) => Math.round(v * 100) / 100;
function el(tag, attrs, parent) { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
const G = (p, a = {}) => el('g', a, p);
const rect = (p, x, y, w, h, fill, r = 0, a = {}) => el('rect', { x, y, width: Math.max(0, w), height: Math.max(0, h), rx: r, fill, ...a }, p);
const circ = (p, cx, cy, r, fill, a = {}) => el('circle', { cx, cy, r, fill, ...a }, p);
const path = (p, d, fill, a = {}) => el('path', { d, fill: fill ?? 'none', ...a }, p);
const line = (p, d, stroke, w, a = {}) => el('path', { d, fill: 'none', stroke, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', ...a }, p);
const put = (g, x, y, s = 1, r = 0, o = 1) => { g.setAttribute('transform', `translate(${n2(x)} ${n2(y)}) rotate(${n2(r)}) scale(${Math.max(0.0001, Math.round(s * 1e4) / 1e4)})`); g.setAttribute('opacity', n2(clamp(o))); };
const show = (g, o) => g.setAttribute('opacity', n2(clamp(o)));
const problems = []; const problem = (m) => { if (!problems.includes(m)) problems.push(m); };
let NOW = ''; // ฉากที่กำลังสร้าง (ใช้ในข้อความแจ้ง)

// ---------- ตัวหนังสือ ----------
const _c = document.createElement('canvas').getContext('2d');
const tw = (s, size, w = 700) => { _c.font = `${w} ${size}px NST`; return _c.measureText(s).width; };
const seg = new Intl.Segmenter('th', { granularity: 'word' });
const isMark = (s) => s.split(/(\*[^*]+\*)/).filter(Boolean).map((p) => (/^\*[^*]+\*$/.test(p) ? { s: p.slice(1, -1), hot: true } : { s: p.replace(/\*/g, ''), hot: false }));
// ตัดบรรทัดตามคำไทย → [[{s,hot}]]
function wrap(text, size, maxW, w = 700) {
  const lines = []; let cur = [], cw = 0;
  for (const para of String(text).split('\n')) {
    for (const part of isMark(para)) for (const x of seg.segment(part.s)) {
      const sw = tw(x.segment, size, w);
      // ไม้ยมก/วงเล็บปิด/เครื่องหมาย ห้ามขึ้นต้นบรรทัด
      if (cw + sw > maxW && cur.length && x.segment.trim() && !/^[ๆ)\]!?%,.ฯ”]/.test(x.segment)) { lines.push(cur); cur = []; cw = 0; }
      if (!cur.length && !x.segment.trim()) continue;
      const last = cur.at(-1); if (last && last.hot === part.hot) last.s += x.segment; else cur.push({ s: x.segment, hot: part.hot });
      cw += sw;
    }
    lines.push(cur); cur = []; cw = 0;
  }
  return lines.filter((l) => l.length);
}
// สีคำเน้นที่อ่านออกบนพื้นแต่ละสี: หัวใหญ่ใช้ส้มโลโก้ ตัวเล็กบนพื้นขาวใช้ส้มเข้มขึ้น บนปุ่มสีใช้สีอ่อน
const lum = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255).map((v) => (v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)).reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0);
const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
const hotOn = (bg, size) => (bg === C.surface && size >= 64 ? C.hot : [C.hot, '#c85d00', '#ffd9a8'].find((c) => contrast(c, bg) >= 3) ?? '#ffffff');
// กล่องข้อความหลายบรรทัด ย่อขนาดเองให้พอดี · y = กึ่งกลางแนวตั้ง
function textBox(p, x, y, text, o = {}) {
  const { size = 60, min = 34, maxW = 800, lines: maxL = 2, w = 700, fill = C.text, on = C.surface, hot = null, anchor = 'middle', lh = 1.42 } = o;
  const lw = (l, s) => l.reduce((a, r) => a + tw(r.s, s, w), 0);
  let s = size, L;
  for (;; s -= 2) {
    L = wrap(text, s, maxW, w); const bad = L.length > maxL || L.some((l) => lw(l, s) > maxW + 2);
    if (!bad) break;
    if (s <= min) { problem(`${NOW}: ข้อความยาวเกินที่ว่าง ให้ย่อ "${String(text).replace(/[*\n]/g, '')}"`); break; }
  }
  const g = G(p); const y0 = y - ((L.length - 1) * s * lh) / 2;
  g.rows = L.map((l, i) => {
    const t = el('text', { x, y: n2(y0 + i * s * lh + s * 0.34), 'font-size': s, 'font-weight': w, 'text-anchor': anchor, fill, 'xml:space': 'preserve' }, g);
    l[l.length - 1].s = l[l.length - 1].s.trimEnd();
    for (const r of l) { const q = el('tspan', r.hot ? { fill: hot ?? hotOn(on, s) } : {}, t); q.textContent = r.s; }
    return t;
  });
  g.size = s; g.h = L.length * s * lh; g.w = Math.max(0, ...L.map((l) => lw(l, s)));
  return g;
}
// เลขใบอนุญาตนายหน้า (คลิปขาย): ป้ายเล็กล่างสุดของจอ ใต้คำบรรยาย ขึ้นตลอดคลิปรวมจอปิด · วาดเป็นชิ้นสุดท้าย จึงไม่มีอะไรทับ
function licenseTag(p, no) {
  if (no == null) return null; if (typeof no !== 'string' || !no.trim()) { problem('"license_no" ต้องเป็นเลขใบอนุญาตในเครื่องหมายคำพูด'); return null; }
  const was = NOW; NOW = 'เลขใบอนุญาต'; const g = G(p), t = textBox(g, 0, 0, `ใบอนุญาตนายหน้า เลขที่ ${no.trim()}`, { size: 38, min: 30, maxW: 900, lines: 1, w: 700, fill: '#ffffff' }); NOW = was;
  const b = rect(g, -t.w / 2 - 30, -t.size * .85, t.w + 60, t.size * 1.7, '#14173d', 20, { opacity: .82 }); g.insertBefore(b, t); put(g, CX, 1745); return g;
}
function pill(p, x, y, text, o = {}) {
  const { size = 44, fill = C.surface, ink = C.text, maxW = 420, padX = 30, stroke = null, lines = 1 } = o;
  const g = G(p), b = G(g); const t = textBox(g, 0, 0, text, { size, maxW: maxW - padX * 2, fill: ink, on: fill, min: 26, lines, lh: 1.3 });
  const h = t.h + t.size * 0.5, w = Math.max(t.w + padX * 2, h);
  rect(b, -w / 2, -h / 2, w, h, fill, Math.min(h / 2, 40), stroke ? { stroke, 'stroke-width': 5 } : {});
  g.w = w; g.h = h; put(g, x, y); g.at = [x, y];
  g.pop = (t2, t0, d = .45) => put(g, x, y, back(prog(t2, t0, d)), 0, prog(t2, t0, .1));
  return g;
}
// เครื่องหมายถูก/ผิด/ระวัง/ถาม ในวงกลม (กลาง 0,0 รัศมี 56)
const toneOf = (m) => ({ good: C.good, bad: C.bad, warn: C.warn }[m] ?? C.primary);
const inkOf = (m) => (m === 'warn' && C === THEMES.light ? '#a85208' : toneOf(m)); // สีตัวหนังสือบนพื้นอ่อน 
const softOf = (m) => ({ good: C.goodSoft, bad: C.badSoft, warn: C.warnSoft }[m] ?? C.soft);
const MARKS = ['good', 'bad', 'warn', 'ask'];
function mark(p, m) {
  if (!MARKS.includes(m)) problem(`${NOW}: ไม่รู้จักเครื่องหมาย "${m}" ใช้ได้: ${MARKS.join(', ')}`);
  const g = G(p); circ(g, 0, 0, 56, C.surface); circ(g, 0, 0, 48, toneOf(m)); const k = m === 'warn' ? '#1c2330' : C.surface;
  if (m === 'good') line(g, 'M-22 2 L-6 18 L23 -15', k, 11);
  else if (m === 'bad') line(g, 'M-17 -17 L17 17 M17 -17 L-17 17', k, 11);
  else if (m === 'warn') { line(g, 'M0 -24 V5', k, 11); circ(g, 0, 23, 6.5, k); }
  else { line(g, 'M-14 -10 C-14 -32 16 -30 15 -10 C14 2 0 2 0 13', k, 9.5); circ(g, 0, 27, 6, k); }
  return g;
}
// แผ่นสีอ่อนรองหลังภาพในการ์ด (ภาพสีขาวจะได้ไม่จมหาย)
const backing = (p, x, y, w, h) => rect(p, x - w / 2, y, w, h, C === THEMES.dark ? C.border : C.soft, 26);
const fmt = (v, d = 0) => Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
