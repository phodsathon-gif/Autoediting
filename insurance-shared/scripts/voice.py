"""ตัดเสียงอัดเข้าฉาก: ถอดเสียง → เทียบกับสคริปต์ → เลือกรอบที่พูดดี → ตัดช่วงเงียบ/พูดซ้ำ → เวลาของทุกวลี
ใช้: python voice.py <โฟลเดอร์คลิป> [--fresh = ฟังใหม่ทั้งหมด]     (อ่าน clip.json + ไฟล์ในโฟลเดอร์ เสียง/)
ผล: _work/voice.wav, _work/timing.json"""
import math, sys, os, json, re, subprocess, wave
import numpy as np
from common import FF, clip_dir, load_clip, phrases, say_error, norm, voice_files

SR = 48000
HOP = 0.01
GAP = 0.28        # เว้นระหว่างฉาก
KEEP = 0.24       # ช่วงหยุดกลางประโยคที่เหลือไว้หลังตัดช่วงเงียบ
DEAD = 0.38       # เงียบนานกว่านี้ = ตัดให้สั้นลง
MODEL = os.environ.get('INSURANCE_VIDEO_MODEL', 'small')


def decode(path, sr):
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.float32)
    if r.returncode or len(a) < sr * 0.5:
        say_error(f'เปิดไฟล์เสียงไม่ได้ หรือไฟล์สั้นเกินไป: {os.path.basename(path)}')
    return a.copy()


def islands(a, sr):
    """ช่วงที่มีเสียงพูด คั่นด้วยความเงียบ (ช่วงสั้นมากรวมกับช่วงข้าง ๆ)"""
    db, thr = loudness(a, sr); out, cur = [], 0.0
    for x, y in silences(db, thr, 0.35) + [(len(a) / sr, len(a) / sr)]:
        if x - cur > 0.12: out.append([cur, x])
        cur = y
    k = 0
    while k < len(out) - 1:
        (a0, b0), (a1, b1) = out[k], out[k + 1]
        if min(b0 - a0, b1 - a1) < 1.2 and a1 - b0 < 0.8 and b1 - a0 < 25: out[k:k + 2] = [[a0, b1]]
        else: k += 1
    return [(max(0, x - 0.2), min(len(a) / sr, y + 0.2)) for x, y in out]


def transcribe(audio16, split=True):
    """ฟังทีละช่วงพูด: ถ้าช่วงหนึ่งทำให้ตัวฟังวนคำ (เช่น "ฮัลโหล เทส เทส") ช่วงอื่นต้องไม่เสียไปด้วย"""
    from faster_whisper import WhisperModel
    m = WhisperModel(MODEL, device='cpu', compute_type='int8'); out = []
    for x, y in islands(audio16, 16000) if split else [(0, len(audio16) / 16000)]:
        segs, _ = m.transcribe(audio16[int(x * 16000):int(y * 16000)], language='th', beam_size=5, word_timestamps=True,
                               temperature=0,   # ไม่สุ่ม: พูดซ้ำหลายรอบทำให้โหมดปกติสุ่มจนได้ข้อความมั่ว
                               condition_on_previous_text=False, vad_filter=not split)
        ws = [(w.word, x + float(w.start), min(y, x + float(w.end))) for s in segs for w in (s.words or [])]
        if len(norm(''.join(w for w, _, _ in ws))) > 30 * (y - x): continue     # เร็วเกินคนพูด = วนคำ ทิ้ง
        out += ws
    return out


def stream(words):
    """ตัวอักษรที่ได้ยินทั้งหมดพร้อมเวลา (แปลงเลขเป็นคำอ่านเหมือนสคริปต์)"""
    # รวมตัวเลขที่ถูกหั่นคนละคำก่อน เช่น "6", ",000"
    merged = []
    for w, a, b in words:
        if merged and re.search(r'[\d,.]$', merged[-1][0]) and re.match(r'^([\d,.]|\s*\d{3}(?!\d))', w):
            merged[-1] = (merged[-1][0] + w, merged[-1][1], b)
        else:
            merged.append((w, a, b))
    ch, t0, t1 = [], [], []
    said = ''
    for w, a, b in merged:
        n = norm(re.sub(r'(?<=\d)[.\s](?=\d{3}(?!\d))', '', w))     # "6.000" / "6 000" = หกพัน
        if 'ๆ' in w:    # ตัวฟังส่ง ๆ มาเป็นชิ้นแยก: แปลงพร้อมคำก่อนหน้า ให้อ่านซ้ำแบบเดียวกับสคริปต์
            h, f = norm(said[-40:]), norm(said[-40:] + w)
            if f.startswith(h): n = f[len(h):]
        said += w
        for i, c in enumerate(n):
            ch.append(c); t0.append(a + (b - a) * i / len(n)); t1.append(a + (b - a) * (i + 1) / len(n))
    return ''.join(ch), t0, t1


def align(s, T):
    """หา s ในสายตัวอักษร T แบบเริ่ม/จบตรงไหนก็ได้ → (cost ต่อทุกจุดจบ, ตารางย้อนกลับ)"""
    n, m = len(s), len(T)
    D = np.zeros((n + 1, m + 1), np.int32); D[:, 0] = np.arange(n + 1)
    Ta = np.array([ord(c) for c in T]) if m else np.zeros(0, int)
    for i in range(1, n + 1):
        sub = D[i - 1, :-1] + (Ta != ord(s[i - 1]))
        up = D[i - 1, 1:] + 1
        row = np.minimum(sub, up)
        # การแทรก (ตัวที่ได้ยินเกิน): สะสมจากซ้าย
        base = np.concatenate([[D[i, 0]], row]) - np.arange(m + 1)
        D[i] = np.minimum.accumulate(base) + np.arange(m + 1)
    return D


def trace(D, s, T, j):
    i = len(s); pos = [None] * len(s); end = j
    while i > 0:
        if j > 0 and D[i, j] == D[i - 1, j - 1] + (s[i - 1] != T[j - 1]):
            pos[i - 1] = j - 1; i -= 1; j -= 1
        elif D[i, j] == D[i - 1, j] + 1:
            i -= 1
        else:
            j -= 1
    return j, end, pos


def pick(scenes, T):
    """เลือกตำแหน่งของทุกฉากให้เรียงลำดับ · พูดซ้ำ = เอารอบหลังสุดที่ครบ"""
    C = []
    for s in scenes:
        D = align(s, T); last = D[-1]; n = len(s); cand = []
        for j in range(1, len(T) + 1):
            c = last[j]
            if c <= n * 0.5 and c <= last[max(0, j - 3):j + 4].min():
                a, b, pos = trace(D, s, T, j)
                cand.append((a, b, 1 - c / n, pos))
        # จุดจบติดกันหลายจุดของรอบเดียวกัน: เก็บอันดีสุด
        keep = []
        for x in sorted(cand, key=lambda x: -x[2]):
            if all(min(x[1], k[1]) - max(x[0], k[0]) < 0.5 * min(x[1] - x[0], k[1] - k[0]) for k in keep):
                keep.append(x)
        keep.sort(key=lambda x: x[0])
        if keep:
            # หัวหรือท้ายประโยคไม่ตรงเลย = น่าจะพูดไม่จบ
            whole = lambda k: k[2] - 0.2 * sum(not any(k[3][z] is not None and T[k[3][z]] == s[z] for z in zs) for zs in (range(min(5, n)), range(max(0, n - 5), n)))
            top = max(map(whole, keep))
            # รอบที่แย่กว่ารอบดีสุดมาก = พูดไม่จบ/พูดผิด ไม่เอา
            keep = [k for k in keep if whole(k) >= top - 0.14]
        C.append(keep)
    # ไล่จากฉากท้ายมาต้น: best[i][k] = คะแนนรวมดีสุดเมื่อฉาก i ใช้ตัวเลือก k
    NI = -1e9; best = [None] * len(scenes); nxt = [None] * len(scenes)
    for i in range(len(scenes) - 1, -1, -1):
        best[i] = []; nxt[i] = []
        for k, c in enumerate(C[i]):
            late = 0.15 * k      # ทุกตัวเลือกที่ผ่านเกณฑ์ใกล้เคียงกัน ต่างกันแค่ตัวฟังสะกดเพี้ยน จึงให้รอบหลังชนะ
            b, n_ = 0.0, None
            for i2 in range(i + 1, len(scenes)):
                for k2, c2 in enumerate(C[i2]):
                    if c2[0] >= c[1] - 2 and best[i2][k2] > b:
                        b, n_ = best[i2][k2], (i2, k2)
            best[i].append(1 + c[2] + late + b); nxt[i].append(n_)
    start = None; bv = 0
    for i in range(len(scenes)):
        for k in range(len(C[i])):
            if best[i][k] > bv: bv, start = best[i][k], (i, k)
    res = [None] * len(scenes)
    while start:
        i, k = start; res[i] = C[i][k]; start = nxt[i][k]
    return res


def loudness(a, sr):
    h = int(sr * HOP); n = len(a) // h
    e = np.sqrt((a[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(e)
    db = np.convolve(db, np.ones(3) / 3, 'same')
    floor, sp = np.percentile(db, 10), np.percentile(db, 95)
    return db, max(floor + max(6, (sp - floor) * 0.3), sp - 28) if sp - floor > 12 else -90


def silences(db, thr, mn):
    q = np.concatenate([[False], db < thr, [False]]); d = np.flatnonzero(np.diff(q.astype(int)))
    return [(a * HOP, b * HOP) for a, b in zip(d[::2], d[1::2]) if (b - a) * HOP >= mn]


def quiet(t, db, w=0.12):
    i0, i1 = max(0, int((t - w) / HOP)), min(len(db), int((t + w) / HOP) + 1)
    return (i0 + int(np.argmin(db[i0:i1]))) * HOP if i1 > i0 else t


def begin(t, sil, db, lo, hi):
    """ต้นประโยค = จุดที่เสียงดังจริง (ตัวถอดเสียงมักลากคำแรกไปทับช่วงเงียบก่อนหน้า)"""
    for a, b in sil:
        if a <= t <= b: return max(lo, b)
    near = [b for a, b in sil if lo <= b <= hi and abs(b - t) <= 0.7]
    if near: return min(near, key=lambda b: abs(b - t))
    for a, b in sil:
        if 0 <= a - t <= 0.15 and b - a >= DEAD: return b
    return max(lo, quiet(t, db))


def finish(t, sil, db, lo, nx, nh):
    """ท้ายประโยค = ช่วงเงียบถัดไปเสมอ (ตัวถอดเสียงมักจบคำเร็วไป) → (เวลา, เจอช่วงเงียบไหม)"""
    for a, b in sil:
        if b - a >= 0.18 and b > t - 0.1 and lo <= a <= min(nh + 0.3, t + 1.6): return a, True
    # พูดต่อเนื่องไปฉากถัดไป: จุดเบาสุดระหว่างคำสุดท้ายกับคำแรกของฉากถัดไป
    c = (t + nx) / 2 if nx - t < 1.6 else t
    return max(lo, quiet(c, db, max(0.12, min(0.4, (nx - t) / 2)))), False


def s_raw(scene, ph):
    return (scene.get('read') or ' '.join(ph)).replace('*', '')     # เว้นวรรคระหว่างวลี: "วัน ๆ" ต้นวลีจะได้อ่านซ้ำ


NUM = re.compile('(?:' + '|'.join(norm(x) for x in 'หนึ่ง สอง สาม สี่ ห้า หก เจ็ด แปด เก้า ศูนย์ ยี่ เอ็ด สิบ ร้อย พัน หมื่น แสน ล้าน จุด'.split()) + '){2,}')


def doubts(raw, s, T, pos, heard, sim, joined):
    """สิ่งที่ต้องให้คนเช็ก: ตัวเลข คำว่าไม่ และประโยคที่ไม่ตรง"""
    out = []
    if sim < 0.75: out.append('ได้ยินไม่ค่อยตรงสคริปต์')
    spans = [m.span() for m in NUM.finditer(s)]
    spans += [(len(norm(raw[:m.start()])), len(norm(raw[:m.end()]))) for m in re.finditer(r'[0-9๐-๙][0-9๐-๙,.]*', raw)]
    if any(pos[k] is None or T[pos[k]] != s[k] for a, b in spans for k in range(a, min(b, len(s)))):
        out.append('ตัวเลขที่ได้ยินไม่ตรงกับสคริปต์ ต้องเช็กก่อนทำวิดีโอ')
    if s.count('ไม') != heard.count('ไม'): out.append('คำว่า "ไม่" ในเสียงกับสคริปต์ไม่เท่ากัน ต้องเช็กความหมาย')
    if joined: out.append('พูดติดกับประโยคถัดไปโดยไม่หยุด ให้ฟังรอยต่อ')
    return out


def raw_heard(words, span):
    return ''.join(w for w, a, b in words if (a + b) / 2 >= span[0] - 0.1 and (a + b) / 2 <= span[1] + 0.1).strip()


def raw_part(r, k0, k1):
    """ตัวอักษร k0..k1 ของข้อความที่ norm แล้ว → ข้อความเดิมช่วงนั้น (มีวรรณยุกต์ครบ)"""
    nk = [len(norm(r[:i])) for i in range(len(r) + 1)]
    i0 = next((i for i in range(len(r)) if nk[i + 1] > k0), len(r)); i1 = next((i for i in range(i0, len(r) + 1) if nk[i] >= k1), len(r))
    num = lambda c: re.match(r'[0-9๐-๙,.%]', c)
    while 0 < i0 < len(r) and (re.match('[ะ-ฺ็-๎]', r[i0]) or num(r[i0]) and num(r[i0 - 1])): i0 -= 1      # ไม่ตัดกลางตัวเลข/สระ
    while i1 < len(r) and (re.match('[ะ-ฺ็-๎]', r[i1]) or i1 and num(r[i1]) and num(r[i1 - 1])): i1 += 1
    want = norm(r)[k0:k1]
    while want not in norm(r[i0:i1]) and (i0 > 0 or i1 < len(r)): i0, i1 = max(0, i0 - 1), min(len(r), i1 + 1)      # ตัวเลข/ไม้ยมกแปลงเป็นคำอ่านแล้วยาวขึ้น
    m = re.match(r'\s*ๆ', r[i1:])
    if m and r[i0:i1].strip() and not r[i0:i1].rstrip().endswith('ๆ'): i1 += m.end()
    return r[i0:i1].strip()


DEP, LEAD, TOP = set('ะาำิีึืุูั็'), set('เแโใไ'), set('ิีึืุูั็')


def cutpen(x, st, en):
    """ช่วง x[st:en] ตัดกลางพยางค์ไหม (สระหลัง/สระบนล่างต้องติดพยัญชนะหน้า · สระหน้าต้องติดพยัญชนะหลัง)"""
    con = lambda c: 'ก' <= c <= 'ฮ'
    return ((x[st] in DEP) + (st > 0 and (x[st - 1] in LEAD or x[st - 1] in TOP and x[st] not in LEAD)) + (en < len(x) and x[en] in DEP) + (x[en - 1] in LEAD)
            + (en < len(x) and x[en - 1] in TOP and con(x[en]))) if en > st else 9      # สระบน + พยัญชนะ = ตัวสะกด ห้ามแยก


def slips(s, T, t0, t1, a, b, pos, loud=None):
    """ในช่วงที่เลือกของฉาก: (1) คำที่พูดเกิน/พูดผิดแล้วพูดใหม่ = ตัวที่ได้ยินเกินมาล้วน ๆ ≥3 ตัว ระหว่างตัวที่ตรงสคริปต์ติดกัน
    → [(ตัวแรก, ตัวท้าย+1)] เลื่อนไปทางซ้ายถ้าซ้ำกับคำก่อนหน้า (เก็บรอบหลัง) และแก้ pos ให้ชี้รอบหลัง
    (2) คำในสคริปต์ที่ไม่ได้ยินเลย ≥2 ตัว ทั้งที่ตัวก่อน/หลังได้ยินติดกัน → [(k0, k1)]"""
    pos = list(pos); inv = {j: k for k, j in enumerate(pos) if j is not None}; extra = []; j = a
    while j < b:
        if j in inv: j += 1; continue
        g0 = j
        while j < b and j not in inv: j += 1
        g1 = j
        if g1 - g0 < 3 or g0 - 1 not in inv or g1 not in inv or inv[g1] != inv[g0 - 1] + 1: continue
        # ช่วงที่ตัดเลื่อนซ้ายได้เมื่อตัวที่ข้ามซ้ำกัน: เลือกจุดที่ (1) ไม่ตัดกลางพยางค์ (2) ท่อนที่ตัดขึ้นต้นเหมือนรอบที่พูดใหม่ (3) เสียงเบาสุด (4) ตัดรอบแรก เก็บรอบหลัง
        c0, d = g0, 0
        while c0 - 1 - d in inv and T[c0 - 1 - d] == T[g1 - 1 - d] and (c0 - 2 - d in inv and inv[c0 - 2 - d] == inv[c0 - 1 - d] - 1 or c0 - 2 - d < a): d += 1
        r = 0      # เลื่อนขวาได้ด้วย
        while g1 + r + 1 < b and g1 + r in inv and g1 + r + 1 in inv and inv[g1 + r + 1] == inv[g1 + r] + 1 and T[g0 + r] == T[g1 + r]: r += 1
        L = g1 - g0
        def score(z):
            st, en = g0 - z, g1 - z; same = next((u for u in range(min(L, len(T) - en)) if T[st + u] != T[en + u]), min(L, len(T) - en))      # รอบที่พูดใหม่ขึ้นต้นเหมือนท่อนที่ตัด
            return (cutpen(T, st, en), -same, round(loud(t0[st]) / 3) if loud else 0, -z)
        z = min(range(-r, d + 1), key=score)
        for _ in range(z):
            k = inv.pop(g0 - 1); pos[k] = g1 - 1; inv[g1 - 1] = k; g0 -= 1; g1 -= 1
        for _ in range(-z):
            k = inv.pop(g1); pos[k] = g0; inv[g0] = k; g0 += 1; g1 += 1
        if t1[g1 - 1] - t0[g0] >= 0.25: extra.append((g0, g1))
    miss, k = [], 0
    while k < len(s):
        if pos[k] is not None: k += 1; continue
        k0 = k
        while k < len(s) and pos[k] is None: k += 1
        # ตัวรอบข้าง 3 ตัวต้องได้ยินตรงเป๊ะ (ถ้ารอบข้างเพี้ยนด้วย = ตัวฟังได้ยินผิด ไม่ใช่ไม่ได้พูด)
        exact = lambda z: 0 <= z < len(s) and pos[z] is not None and T[pos[z]] == s[z]
        if k - k0 >= 2 and k0 >= 3 and k + 3 <= len(s) and pos[k] == pos[k0 - 1] + 1 and all(map(exact, (*range(k0 - 3, k0), *range(k, k + 3)))):
            # ตัวที่หายเลื่อนได้ถ้าตัวหัว/ท้ายเหมือนกัน (เช่น ง ของ "หนึ่ง" กับ "ครอง") เลือกช่วงที่ไม่ตัดกลางพยางค์
            c = [(k0, k)]
            while c[-1][0] > 1 and s[c[-1][0] - 1] == s[c[-1][1] - 1]: c.append((c[-1][0] - 1, c[-1][1] - 1))
            x = (k0, k)
            while x[1] < len(s) - 1 and s[x[0]] == s[x[1]]: x = (x[0] + 1, x[1] + 1); c.append(x)
            miss.append(min(c, key=lambda q: (cutpen(s, *q), abs(q[0] - k0))))
    # หัว/ท้ายฉาก (ผู้ใช้ 17 ธ.ค.: สคริปต์ "รถเจอ 4 เรื่อง" แต่พูด "เจอ 4 เรื่อง" ตัวตรวจเดิมดูแค่กลางประโยค เลยหลุด)
    # ตัวที่หายมักถูกจับไปคู่กับคำของฉากข้าง ๆ (บางตัวบังเอิญตรงด้วย): นับว่าหายเมื่อไม่มีตัวไหนจับคู่กับเสียงที่ติดกับช่วงที่ตรง (ห่างไม่เกิน 0.2 วิ)
    # ถ้ามีเสียงติดกันแต่สะกดไม่ตรง = ตัวฟังได้ยินเพี้ยน ไม่เตือน · ต้องเป็นพยางค์เต็ม (ตัดกลางพยางค์ เช่น "เหตุ" ได้ยินเป็น "เทศ" = ได้ยินเพี้ยน)
    # เสียงช่วงนี้ไม่อยู่ในฉากอยู่แล้ว ซับจึงต้องไม่มีคำนี้
    n = len(s); ex = lambda z: pos[z] is not None and T[pos[z]] == s[z]
    run = lambda z: all(ex(z + u) for u in range(3)) and pos[z + 1] == pos[z] + 1 and pos[z + 2] == pos[z] + 2
    h = next((z for z in range(n - 2) if run(z)), None)
    if h is not None and h >= 2 and not cutpen(s, 0, h) and all(pos[z] is None or t0[pos[h]] - t1[pos[z]] > 0.2 for z in range(h)):
        miss.append((0, h))
    e = next((z + 3 for z in range(n - 3, -1, -1) if run(z)), None)
    if e is not None and n - e >= 2 and not cutpen(s, e, n) and all(pos[z] is None or t0[pos[z]] - t1[pos[e - 1]] > 0.2 for z in range(e, n)):
        miss.append((e, n))
    return extra, miss, pos


def unused(words, kept, db, thr):
    """คำที่ได้ยินแต่ไม่ได้อยู่ในเสียงที่ใช้ แบ่งตามช่วงหยุดพูด → [(ข้อความ, เริ่ม, จบ)]"""
    sil = silences(db, thr, .3); out = []
    for w, a, b in words:
        m = (a + b) / 2
        if any(x <= m <= y for x, y in kept): continue
        k = sum(1 for x, y in sil if (x + y) / 2 < m)
        if out and out[-1][0] == k: out[-1][1] += w; out[-1][3] = b
        else: out.append([k, w, a, b])
    return [(x.strip(), a, b) for _, x, a, b in out if len(norm(x)) > 2 or b - a > .5]      # เศษหัวคำ 1–2 ตัว = ตัวฟังลากต้นคำเกินมา


def tame(v, top=0.6):
    """หรี่เฉพาะจังหวะที่ยอดเสียงสูงเกิน โดยเริ่มหรี่ก่อนถึงยอด รูปคลื่นไม่ถูกบี้ เสียงจึงไม่แตก"""
    B = 48; n = math.ceil(len(v) / B); pk = np.abs(np.pad(v, (0, n * B - len(v)))).reshape(n, B).max(1)
    hold = np.lib.stride_tricks.sliding_window_view(np.pad(pk, 12), 25).max(1); g = np.minimum(1, top / np.maximum(hold, 1e-9))
    g = np.convolve(np.pad(g, 10, 'edge'), np.ones(21) / 21, 'valid'); return v * np.interp(np.arange(len(v)), np.arange(n) * B + B / 2, g)


CHECK = 2      # รุ่นตัวตรวจซับ: เปลี่ยนเมื่อคำเตือนเปลี่ยน make.py จะให้รัน voice.py ใหม่ (timing เก่าไม่มีคำเตือนหัว/ท้ายฉาก)


def main():
    d = clip_dir(); clip = load_clip(d)
    files = voice_files(d)
    if not files:
        say_error('ยังไม่มีไฟล์เสียงในโฟลเดอร์ "เสียง" ของคลิปนี้')
    os.makedirs(os.path.join(d, '_work'), exist_ok=True)
    print(f'ใช้ไฟล์เสียง {len(files)} ไฟล์: ' + ', '.join(os.path.basename(f) for f in files))
    a48 = np.concatenate([np.concatenate([decode(f, SR), np.zeros(int(SR * 0.8), np.float32)]) for f in files])
    key = [[os.path.basename(f), os.path.getsize(f), int(os.path.getmtime(f))] for f in files] + [MODEL + ' v4']
    cache = os.path.join(d, '_work', 'words.json'); words = None
    if os.path.exists(cache) and '--fresh' not in sys.argv:
        try:
            c = json.load(open(cache, encoding='utf-8')); words = [tuple(w) for w in c['words']] if c['key'] == key else None
        except Exception: words = None
    fresh = words is None
    if fresh:
        print('กำลังฟังเสียง (ครั้งแรกอาจต้องดาวน์โหลดตัวถอดเสียง)...', flush=True)
        a16 = np.concatenate([np.concatenate([decode(f, 16000), np.zeros(12800, np.float32)]) for f in files])
        words = transcribe(a16)
    def listen(ws):
        x = stream(ws); return x, pick(S, x[0]) if x[0] else [None] * len(S)
    P = [phrases(s) for s in clip['scenes']]
    S = [norm(s_raw(s, p)) for s, p in zip(clip['scenes'], P)]
    (T, t0, t1), got = listen(words)
    if fresh and None in got:      # ประโยคสั้นมากอาจต้องฟังรวมทั้งไฟล์จึงจะออก
        w2 = transcribe(a16, False); h2, g2 = listen(w2)
        if g2.count(None) < got.count(None): words, (T, t0, t1), got = w2, h2, g2
    if fresh: json.dump({'key': key, 'words': words}, open(cache, 'w', encoding='utf-8'), ensure_ascii=False)
    if not T: say_error('ไม่ได้ยินเสียงพูดในไฟล์นี้')
    miss = [i for i, g in enumerate(got) if g is None]
    if miss:
        print('ได้ยินว่า: ' + ''.join(w for w, _, _ in words))
        say_error('หาเสียงของฉากนี้ไม่เจอ ต้องอัดเพิ่มหรือแก้สคริปต์ให้ตรงกับที่พูด:\n' +
                  '\n'.join(f'  ฉาก {i + 1}: {"".join(P[i])}' for i in miss))
    db, thr = loudness(a48, SR); sil = silences(db, thr, 0.12); dur = len(a48) / SR
    out, pos, scenes, used = [], 0.0, [], []
    def push(x):
        nonlocal pos
        out.append(x); pos += len(x) / SR
    push(np.zeros(int(SR * 0.15), np.float32))
    spans, joined, ended = [], [], True
    for i, (a, b, sim, p) in enumerate(got):
        lo = spans[-1][1] if spans else 0
        nx, nh = (t0[got[i + 1][0]], t1[min(got[i + 1][0] + 3, got[i + 1][1] - 1)]) if i + 1 < len(got) else (dur, dur)
        if i and ended: lo = max(lo, max((y for x, y in sil if x <= lo <= y), default=lo) - 0.04)     # ข้ามช่วงเงียบที่ปิดท้ายฉากก่อน
        if i and not ended: s = lo      # พูดติดกับฉากก่อน: ต่อจากจุดตัดเดิมพอดี ไม่ให้คำหาย
        else: s = max(lo, begin(t0[a], sil, db, lo, t1[min(a + 3, b - 1)] + 0.3) - 0.04)
        e, ended = finish(t1[b - 1], sil, db, s + 0.2, nx, nh)
        spans.append((s, min(dur, max(e, s + 0.2) + (0.06 if ended else 0)))); joined.append(not ended and i + 1 < len(got))
    kept_all, rates = [], []
    for i, ((a, b, sim, p), (s, e)) in enumerate(zip(got, spans)):
        # คำที่พูดผิดแล้วพูดใหม่/พูดเกินในฉาก = ตัดทิ้ง เก็บรอบหลัง · คำในสคริปต์ที่ไม่ได้พูด = เตือนให้แก้ซับ
        extra, miss, p = slips(S[i], T, t0, t1, a, b, p, lambda t: float(db[max(0, int((t - .04) / HOP)):int((t + .04) / HOP) + 1].min()) if len(db) else 0); cuts = []
        for g0, g1 in extra:
            x = max(s, quiet(t0[g0], db, 0.08)); y = t1[g1 - 1]; stop = t0[g1] - 0.02 if g1 < len(T) else e      # ห้ามเลยคำแรกของรอบที่พูดใหม่
            nxt = [u for u, v in sil if y - 0.1 <= u <= y + 0.45 and u < stop]      # ช่วงเงียบแรกหลังคำที่พูดผิด (เดิมใช้ปลายช่วงเงียบ ทำให้ช่วงเงียบยาวถูกข้ามแล้วตัดก่อนหางคำ)
            y = min(stop, nxt[0] + KEEP / 2 if nxt else quiet(y, db, 0.08))      # ตัดเข้าไปในช่วงเงียบ ไม่ให้หางคำที่พูดผิดค้าง (ผู้ใช้ 16 ธ.ค.: เสียงไม่ smooth)
            if y - x > 0.15: cuts.append((x, min(e, y), g0, g1))
        # ช่วงที่เก็บ = ทั้งประโยค ลบเงียบนานให้เหลือ KEEP แล้วเว้นช่วงที่ตัดทิ้ง
        keep, cur = [], s
        for x, y in sil:
            if x > s + 0.05 and y < e - 0.05 and y - x > DEAD:
                keep.append((cur, x + KEEP / 2)); cur = y - KEEP / 2
        keep.append((cur, e)); st = pos
        for x, y, _, _ in cuts:
            keep = [q for u, v in keep for q in ((u, min(v, x)), (max(u, y), v)) if q[1] - q[0] > 0.03]
        kept_all += keep; rates.append(len(S[i]) / max(0.3, sum(v - u for u, v in keep)))
        mp = []
        for x, y in keep:
            seg = a48[int(x * SR):int(y * SR)].copy(); f = min(384, len(seg) // 2)
            if f: seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
            mp.append((x, y, pos)); push(seg)
        def to_new(t):
            for x, y, n in mp:
                if t < x: return n
                if t <= y: return n + t - x
            return mp[-1][2] + mp[-1][1] - mp[-1][0]
        # เวลาเริ่มของแต่ละวลี
        starts, k = [st], 0
        raw = ' '.join(P[i]); N = len(S[i])
        for q in P[i][:-1]:
            k += len(q) + 1
            c = round(N * len(norm(raw[:k])) / max(1, len(norm(raw))))
            j = next((p[z] for z in range(min(c, N - 1), N) if p[z] is not None), None)
            t = t0[j] if j is not None else s + (e - s) * c / N
            t = begin(t, sil, db, s, e)
            starts.append(max(starts[-1] + 0.15, to_new(t)))
        en = pos
        r = s_raw(clip['scenes'][i], P[i]); warn = doubts(r, S[i], T, p, T[a:b], sim, joined[i])
        warn += [f'สคริปต์มี "{raw_part(r, k0, k1)}" แต่ไม่ได้ยินในเสียง ถ้าไม่ได้พูดจริง ให้ลบออกจาก say (ซับต้องตรงกับเสียง) แล้วรัน voice.py ใหม่' for k0, k1 in miss]
        scenes.append({'start': round(st, 3), 'end': round(en, 3), 'phrases': [round(x, 3) for x in starts], 'match': round(sim, 2),
                       'from': [round(s, 2), round(e, 2)], 'heard': T[a:b], 'warn': warn,
                       'cut': [[''.join(w for w, u, v in words if x <= (u + v) / 2 <= y).strip() or T[g0:g1], round(x, 2), round(y, 2)] for x, y, g0, g1 in cuts]})
        push(np.zeros(int(SR * (GAP if i < len(got) - 1 else 0.3)), np.float32))
    # พูดยืด/ช้ากว่าฉากอื่นชัดเจน (นับตัวอักษรต่อวินาทีหลังตัดช่วงเงียบ)
    md = float(np.median(rates))
    for sc, rt, x in zip(scenes, rates, S):
        if len(x) >= 12 and rt < 0.75 * md: sc['warn'].append(f'พูดช้า/ยืดกว่าฉากอื่นชัดเจน ({rt / md * 100:.0f}% ของความเร็วปกติในคลิปนี้) ให้ผู้ใช้ฟังว่าต้องอัดฉากนี้ใหม่ไหม')
    dropped = unused(words, kept_all, db, thr)
    v = np.concatenate(out)
    # ระดับเสียงแต่ละฉากเท่ากัน
    for sc in scenes:
        x, y = int(sc['start'] * SR), int(sc['end'] * SR); r = np.sqrt(np.mean(v[x:y] ** 2)) + 1e-9
        v[x:y] *= np.clip(0.1 / r, 0.1, 12)
    v = tame(v)
    with wave.open(os.path.join(d, '_work', 'voice.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(v, -1, 1) * 32767).astype('<i2').tobytes())
    json.dump({'voice': True, 'check': CHECK, 'key': key[:-1], 'say': [[s['say'], s.get('read')] for s in clip['scenes']], 'scenes': scenes, 'dropped': [[x, round(a, 2), round(b, 2)] for x, a, b in dropped], 'dur': round(len(v) / SR, 3)},
              open(os.path.join(d, '_work', 'timing.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'เสียงเดิม {dur - 0.8 * len(files):.1f} วิ → หลังตัด {len(v) / SR:.1f} วิ')
    for i, sc in enumerate(scenes):
        print(f'ฉาก {i + 1}: {sc["start"]:.1f}–{sc["end"]:.1f} วิ ตรง {sc["match"] * 100:.0f}% (จากไฟล์วินาที {sc["from"][0]}–{sc["from"][1]})')
        print('   สคริปต์: ' + s_raw(clip['scenes'][i], P[i])); print('   ได้ยิน:  ' + raw_heard(words, sc['from']))
        for x, a, b in sc['cut']: print(f'   ✂ ตัดคำที่พูดผิด/พูดซ้ำในฉากนี้ทิ้ง: "{x}" (วินาที {a:.1f}–{b:.1f} ในไฟล์เสียง) เก็บรอบที่พูดใหม่ ถ้าคำนี้ต้องอยู่ ให้ใส่ใน say')
        for w in sc['warn']: print('   ⚠ ' + w)
    if dropped:
        print('\nคำพูดที่ตัดทิ้ง (ไม่ได้ใช้ในวิดีโอ · วินาทีในไฟล์เสียง' + ('' if len(files) == 1 else 'ที่ต่อกันทุกไฟล์ เว้นไฟล์ละ 0.8 วิ') + '):')
        print('\n'.join(f'  {a:6.1f}–{b:5.1f}  {x}' for x, a, b in dropped))


if __name__ == '__main__':
    main()
