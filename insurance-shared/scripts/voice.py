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


def tame(v, top=0.6):
    """หรี่เฉพาะจังหวะที่ยอดเสียงสูงเกิน โดยเริ่มหรี่ก่อนถึงยอด รูปคลื่นไม่ถูกบี้ เสียงจึงไม่แตก"""
    B = 48; n = math.ceil(len(v) / B); pk = np.abs(np.pad(v, (0, n * B - len(v)))).reshape(n, B).max(1)
    hold = np.lib.stride_tricks.sliding_window_view(np.pad(pk, 12), 25).max(1); g = np.minimum(1, top / np.maximum(hold, 1e-9))
    g = np.convolve(np.pad(g, 10, 'edge'), np.ones(21) / 21, 'valid'); return v * np.interp(np.arange(len(v)), np.arange(n) * B + B / 2, g)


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
    for i, ((a, b, sim, p), (s, e)) in enumerate(zip(got, spans)):
        # ช่วงที่เก็บ = ทั้งประโยค ลบเงียบนานให้เหลือ KEEP
        keep, cur = [], s
        for x, y in sil:
            if x > s + 0.05 and y < e - 0.05 and y - x > DEAD:
                keep.append((cur, x + KEEP / 2)); cur = y - KEEP / 2
        keep.append((cur, e)); st = pos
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
        scenes.append({'start': round(st, 3), 'end': round(en, 3), 'phrases': [round(x, 3) for x in starts], 'match': round(sim, 2),
                       'from': [round(s, 2), round(e, 2)], 'heard': T[a:b],
                       'warn': doubts(s_raw(clip['scenes'][i], P[i]), S[i], T, p, T[a:b], sim, joined[i])})
        push(np.zeros(int(SR * (GAP if i < len(got) - 1 else 0.3)), np.float32))
    v = np.concatenate(out)
    # ระดับเสียงแต่ละฉากเท่ากัน
    for sc in scenes:
        x, y = int(sc['start'] * SR), int(sc['end'] * SR); r = np.sqrt(np.mean(v[x:y] ** 2)) + 1e-9
        v[x:y] *= np.clip(0.1 / r, 0.1, 12)
    v = tame(v)
    with wave.open(os.path.join(d, '_work', 'voice.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(v, -1, 1) * 32767).astype('<i2').tobytes())
    json.dump({'voice': True, 'key': key[:-1], 'say': [[s['say'], s.get('read')] for s in clip['scenes']], 'scenes': scenes, 'dur': round(len(v) / SR, 3)},
              open(os.path.join(d, '_work', 'timing.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'เสียงเดิม {dur - 0.8 * len(files):.1f} วิ → หลังตัด {len(v) / SR:.1f} วิ')
    for i, sc in enumerate(scenes):
        print(f'ฉาก {i + 1}: {sc["start"]:.1f}–{sc["end"]:.1f} วิ ตรง {sc["match"] * 100:.0f}% (จากไฟล์วินาที {sc["from"][0]}–{sc["from"][1]})')
        print('   สคริปต์: ' + s_raw(clip['scenes'][i], P[i])); print('   ได้ยิน:  ' + raw_heard(words, sc['from']))
        for w in sc['warn']: print('   ⚠ ' + w)


if __name__ == '__main__':
    main()
