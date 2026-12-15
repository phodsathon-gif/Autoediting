// หาเส้นปากจริงใต้ตา: พิกเซลเข้มโทนอุ่น มีผิวอยู่ข้างใต้ · เลือกกลุ่มที่อยู่สูงสุด (กลุ่มล่างมักเป็นเส้นคาง) · ใช้ตอนตั้งค่ารูปใหม่ (avatar.py setup)
function findMouth(data, W, H, eL, eR) {
  const ex = [eL[0] * W, eR[0] * W], ey = [eL[1] * H, eR[1] * H];
  const d = Math.hypot(ex[1] - ex[0], ey[1] - ey[0]), cy = (ey[0] + ey[1]) / 2;
  const x0 = Math.max(0, Math.round(Math.min(...ex) - d * 0.1)), x1 = Math.min(W - 1, Math.round(Math.max(...ex) + d * 0.1));
  const y0 = Math.round(cy + d * 0.3), y1 = Math.min(H - 1, Math.round(cy + d * 1.05));
  const w = x1 - x0 + 1, h = y1 - y0 + 1, m = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = ((y + y0) * W + x + x0) * 4, r = data[i], g = data[i + 1], b = data[i + 2], a = data[i + 3];
    const lum = 0.3 * r + 0.59 * g + 0.11 * b;
    if (a > 200 && lum < 175 && r - b > 40 && r > g) m[y * w + x] = 1;
  }
  function skin(x, y) { if (x < 0 || y < 0 || x >= W || y >= H) return false; const i = (y * W + x) * 4, r = data[i], g = data[i + 1], b = data[i + 2]; return data[i + 3] > 200 && 0.3 * r + 0.59 * g + 0.11 * b > 170 && r >= g && g >= b; }
  // กลุ่มต่อกัน (8 ทิศ) เลือกกลุ่มบนสุด
  const lab = new Int32Array(w * h); let best = null, id = 0;
  for (let s = 0; s < w * h; s++) {
    if (!m[s] || lab[s]) continue; id++;
    const st = [s]; lab[s] = id; let mnx = 1e9, mxx = -1, L = null, R = null, n = 0, sk = 0, sy = 0;
    while (st.length) {
      const q = st.pop(), x = q % w, y = (q / w) | 0; n++; sy += y; if (skin(x + x0, y + y0 + Math.round(d * 0.12))) sk++;
      if (x < mnx) { mnx = x; L = [x, y]; } if (x > mxx) { mxx = x; R = [x, y]; }
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
        const k = yy * w + xx; if (m[k] && !lab[k]) { lab[k] = id; st.push(k); }
      }
    }
    const span = mxx - mnx;
    const my = sy / n; if (n > 20 && sk / n > 0.6 && span > d * 0.2 && (!best || my < best.my)) best = { span, L, R, n, my };
  }
  if (!best) return null;
  const P = (q) => [Math.round(((q[0] + x0) / W) * 10000) / 10000, Math.round(((q[1] + y0) / H) * 10000) / 10000];
  return { mouthL: P(best.L), mouthR: P(best.R), span: best.span / d };
}
