// เลือกเสียงประกอบ: ฉากบอกแค่ "เกิดอะไรขึ้น" (K.sfx) แล้วที่นี่เลือกเสียงให้ทั้งคลิป ไม่ให้ถี่และไม่ให้ซ้ำ
// เหตุการณ์ → [ความสำคัญ, เสียงที่เข้ากัน]
const CUE = {
  crash: [6, ['crash']], shield: [4, ['sparkle']], call: [4, ['pingpong', 'ding']], good: [3, ['ding', 'success']], bad: [3, ['wrong', 'alert']], warn: [3, ['alert', 'wrong']], ask: [3, ['pingpong', 'ding']],
  coin: [3, ['coin']], count: [3, ['count']], paper: [2, ['paper']], chat: [2, ['chat', 'pop']], pop: [1, ['pop', 'click', 'tick']], small: [1, ['tick', 'click', 'pop']], move: [1, ['whoosh']], turn: [.5, ['whoosh']],
};
const GAP = 1.3, PER_SCENE = 2;
// sound ของฉาก: ไม่ใส่ = เลือกให้ · "none" = เงียบ · "coin" = ตอนภาพสำคัญ · ["keys@0", "cash@1"] = ตอนวลีที่ 0 และ 1 · "paper@in" = ตอนเข้าฉาก
function readSound(v, names, phrases) {
  if (v == null) return null; if (v === 'none' || (Array.isArray(v) && v.length === 1 && v[0] === 'none')) return [];
  const out = []; for (const x of Array.isArray(v) ? v : [v]) {
    const [name, when] = names.includes(x) ? [x] : typeof x === 'string' && x.includes('@') ? [x.slice(0, x.lastIndexOf('@')).trim(), x.slice(x.lastIndexOf('@') + 1).trim()] : typeof x === 'string' ? [x.trim()] : [];
    if (!names.includes(name)) problem(`${NOW}: ไม่มีเสียง "${typeof x === 'string' ? name : JSON.stringify(x)}" ในคลัง ใช้ได้: ${names.join(', ')} หรือ none`);
    else if (when !== undefined && when !== 'in' && !(/^\d+$/.test(when) && +when < phrases)) problem(`${NOW}: "${x}" หลัง @ ต้องเป็น in หรือเลขวลี 0 ถึง ${phrases - 1}`);
    else out.push({ name, when });
  } return out;
}
// scenes = [{s0, cues: [{kind, t}], want, phraseAt: [วินาที], main}] เวลาเป็นเวลาของทั้งคลิป
function pickSounds(scenes, dur, names) {
  const got = [], far = (t) => got.every((g) => Math.abs(g.t - t) >= GAP), cap = 2 + Math.floor(dur / 30), auto = [];
  scenes.forEach((f, i) => {
    const big = f.cues.filter((c) => CUE[c.kind][0] >= 2).sort((a, b) => CUE[b.kind][0] - CUE[a.kind][0]);
    if (f.want) for (const w of f.want) {
      const t = w.when === 'in' ? f.s0 : w.when === undefined ? big[0]?.t ?? f.main : f.phraseAt[+w.when], near = /^\d+$/.test(w.when ?? '') && big.find((c) => Math.abs(c.t - t) < .45);
      got.push({ t: near ? near.t : t, scene: i, name: w.name });
    } else auto.push(...f.cues.map((c) => ({ ...c, scene: i })));
    if (i && !(f.want && !f.want.length)) auto.push({ kind: 'turn', t: f.s0, scene: i });
  });
  auto.sort((a, b) => CUE[b.kind][0] - CUE[a.kind][0] || a.t - b.t);
  for (const c of auto) if (c.t < dur - .25 && far(c.t) && got.filter((g) => g.scene === c.scene && g.kind).length < PER_SCENE) got.push(c);
  got.sort((a, b) => a.t - b.t); const used = {}; got.forEach((g) => { if (g.name) used[g.name] = (used[g.name] ?? 0) + 1; });
  const out = []; got.forEach((g, k) => {
    if (!g.name) {
      const [w, pool] = CUE[g.kind], beside = [out.at(-1)?.kind, got[k + 1]?.name];
      const has = pool.filter((x) => names.includes(x)), fresh = has.filter((x) => !beside.includes(x) && (w >= 4 || (used[x] ?? 0) < cap)), ok = (fresh.length || w < 4 ? fresh : has).sort((a, b) => (used[a] ?? 0) - (used[b] ?? 0)); if (!ok.length) return;
      g.name = ok[0]; used[g.name] = (used[g.name] ?? 0) + 1;
    }
    out.push({ kind: g.name, t: g.t, scene: g.scene });
  }); return out;
}
