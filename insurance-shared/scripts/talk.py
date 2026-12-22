"""ฟังคลิปพูดหน้ากล้อง → หาช่วงที่พูด → เทียบกับบทใน clip.json → รายการช่วงที่เก็บ/ทิ้ง (ใช้โดย edit.py)
เวลาทุกไฟล์ดิบต่อกันเป็นเส้นเดียว นับเป็นเฟรม 30 ต่อวินาที ภาพกับเสียงจึงตรงกันเสมอ"""
import os, re, glob, json, math, shutil, subprocess
import numpy as np
import voice
from common import FF, say_error, norm, phrases
from order import natural

FPS = 30; SR = 48000
VIDEO = ('.mp4', '.mov', '.m4v', '.webm', '.mkv', '.avi', '.3gp', '.mts')
PAD_A, PAD_B = .07, .11      # เผื่อหัว/ท้ายคำ (เสียง ส ต้นคำ และ ง น ม ท้ายคำ เบากว่าที่วัดได้)
TIGHT = (.15, .03, .05)       # ช่วงที่สั่ง "tight": ตัดช่วงหยุดตั้งแต่ .15 วิ เผื่อหัว/ท้ายคำน้อยลง (ไม่เร่งเสียงพูด)
JOIN = .34                   # เว้นสั้นกว่านี้ = ไม่ตัด ปล่อยต่อเนื่อง
MAX_MIN = 10
NOISY = 22                   # ช่วงพูดดังกว่าเสียงรอบข้างไม่ถึงนี้ (dB) = เสียงรบกวนมาก


def band(a, sr):
    """เหลือเฉพาะย่านที่เป็นเสียงพูดชัด 900–6000 Hz: ลมหรือมือโดนไมค์ดังเท่าเสียงพูดได้ แต่อยู่ต่ำกว่า 600 Hz · ใช้วัดเท่านั้น ไม่แตะเสียงในคลิป"""
    out = np.empty_like(a); n = sr * 30; pad = sr // 2
    for i in range(0, len(a), n):
        lo, hi = max(0, i - pad), min(len(a), i + n + pad); X = np.fft.rfft(a[lo:hi]); f = np.fft.rfftfreq(hi - lo, 1 / sr)
        g = 1 / np.sqrt(1 + (900 / np.maximum(f, 1)) ** 8) / np.sqrt(1 + (f / 6000) ** 8); out[i:i + n] = np.fft.irfft(X * g, hi - lo)[i - lo:i - lo + n]
    return out


_plain = voice.loudness
def loudness(a, sr):
    db, _ = _plain(band(a, sr), sr); q = np.percentile(db, [8, 95]); return db, (max(q[0] + 8, q[1] - 30) if q[1] - q[0] > 12 else -90)
voice.loudness = loudness


def raw_files(d):
    return sorted((f for f in glob.glob(os.path.join(glob.escape(os.path.join(os.path.abspath(d), 'คลิปดิบ')), '*')) if f.lower().endswith(VIDEO)), key=natural)


def probe(f):
    e = subprocess.run([FF, '-nostdin', '-hide_banner', '-i', f], capture_output=True).stderr.decode('utf-8', 'replace')
    v = re.search(r'Stream #.*Video:.*', e); name = os.path.basename(f)
    if not v: say_error(f'เปิดคลิป {name} ไม่ได้ ไฟล์อาจเสียหรือส่งมาไม่ครบ ให้ส่งใหม่')
    if 'Audio:' not in e: say_error(f'คลิป {name} ไม่มีเสียง')
    m = re.search(r'(?<![\w])(\d{2,5})x(\d{2,5})', v[0]); w, h = int(m[1]), int(m[2]); r = re.search(r'rotation of (-?[\d.]+)', e)
    if r and abs(round(float(r[1]) / 90)) % 2: w, h = h, w
    t = re.search(r'Duration: (\d+):(\d+):([\d.]+)', e); dur = int(t[1]) * 3600 + int(t[2]) * 60 + float(t[3]) if t else 0
    return {'name': name, 'w': w, 'h': h, 'dur': dur, 'hdr': bool(re.search('arib-std-b67|smpte2084', v[0])), 'm601': bool(re.search('bt470bg|smpte170m|bt601', v[0]))}


def key_of(fs): return [[os.path.basename(f), os.path.getsize(f), int(os.path.getmtime(f))] for f in fs]


def tone(f, p, light):
    """ปรับแสงเบา ๆ ตามความสว่างจริงของคลิป"""
    if light == 'none': return ''
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-i', f, '-vf', f'fps={min(2, 24 / max(1, p["dur"])):.4f},scale=64:-2,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    y = np.frombuffer(r, np.uint8).mean() if r else 120
    g = 1.16 if light == 'more' else 1.08 if y < 105 else 1.0; return f'eq=contrast={1.07 if y < 105 else 1.03}:brightness={.015 if g > 1 else 0}:gamma={g}:saturation=1.07,'


def extract(d, fs, light='auto'):
    """คลิปดิบ → ภาพทีละเฟรม _work/f + เสียง _work/raw.npy"""
    w = os.path.join(d, '_work'); meta = os.path.join(w, 'frames.json'); fd = os.path.join(w, 'f'); key = [key_of(fs), light, 2]
    try:
        m = json.load(open(meta, encoding='utf-8'))
        if m['key'] == key and len(os.listdir(fd)) == m['n'] and os.path.exists(os.path.join(w, 'raw.npy')): return m
    except (OSError, ValueError, KeyError): pass
    P = [probe(f) for f in fs]; total = sum(p['dur'] for p in P)
    if total > MAX_MIN * 60: say_error(f'คลิปดิบรวมกันยาว {total / 60:.0f} นาที ยาวเกิน {MAX_MIN} นาที ให้เลือกเฉพาะช่วงที่จะใช้')
    need = total * FPS * 330e3 + 5e8; free = shutil.disk_usage(w).free
    if free < need: say_error(f'พื้นที่ในเครื่องเหลือ {free / 1e9:.1f} GB ต้องว่างอย่างน้อย {need / 1e9:.1f} GB')
    shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd); n = 0; au = []
    for f, p in zip(fs, P):
        print(f'กำลังเปิดคลิป {p["name"]} ({p["dur"]:.0f} วิ)...', flush=True)
        hdr = 'zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.5:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,' if p['hdr'] else ''
        vf = f'fps={FPS}:start_time=0,{hdr}scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos:in_color_matrix={"bt601" if p["m601"] and not p["hdr"] else "bt709"}:out_color_matrix=bt601:out_range=pc,crop=1080:1920,setsar=1,{tone(f, p, light)}unsharp=5:5:{.35 if p["h"] < 1900 else .15},format=yuvj420p'
        r = subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-i', f, '-an', '-vf', vf, '-q:v', '2', '-start_number', str(n + 1), '%06d.jpg'], capture_output=True, cwd=fd)      # cwd: ชื่อโฟลเดอร์มี % ได้
        k = len(os.listdir(fd)) - n
        if not k: say_error(f'อ่านภาพจากคลิป {p["name"]} ไม่ได้: ' + r.stderr.decode('utf-8', 'replace')[-200:])
        if k < FPS // 2: say_error(f'คลิป {p["name"]} สั้นเกินไป (ไม่ถึงครึ่งวินาที) ให้ย้ายออกจากโฟลเดอร์ คลิปดิบ')
        a = subprocess.run([FF, '-nostdin', '-v', 'error', '-i', f, '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
        x = np.frombuffer(a.stdout, np.float32); m = round(k / FPS * SR)
        if a.returncode and len(x) < m * .9: say_error(f'อ่านเสียงจากคลิป {p["name"]} ได้ไม่ครบ ไฟล์อาจเสีย ให้ส่งใหม่')
        au.append(np.pad(x[:m], (0, max(0, m - len(x))))); p['at'] = round(n / FPS, 2); n += k
    x = np.concatenate(au)
    if np.abs(x).max() < .003: say_error('คลิปนี้แทบไม่มีเสียง ไมค์อาจปิดอยู่ ต้องถ่ายใหม่')
    np.save(os.path.join(w, 'raw.npy'), x); m = {'key': key, 'n': n, 'files': P}; json.dump(m, open(meta, 'w', encoding='utf-8'), ensure_ascii=False); return m


def again(a16, spans):
    from faster_whisper import WhisperModel
    m = WhisperModel(voice.MODEL, device='cpu', compute_type='int8'); out = []
    for x, y in spans:
        sg, _ = m.transcribe(np.pad(a16[int(x * 16000):int(y * 16000)], 8000), language='th', beam_size=5, word_timestamps=True, temperature=0, condition_on_previous_text=False, repetition_penalty=1.2)
        ws = [(w.word, max(x, x + float(w.start) - .5), min(y, x + float(w.end) - .5)) for s in sg for w in (s.words or [])]
        if len(voice.norm(''.join(w for w, _, _ in ws))) <= 30 * (y - x): out += [w for w in ws if w[2] > w[1]]
    return out


def listen(d, fs, a, fresh=False):
    """→ (คำที่ได้ยิน [(คำ, เริ่ม, จบ)], ช่วงที่มีเสียงแต่ฟังไม่ออก [(เริ่ม, จบ)]) เก็บไว้ใช้ซ้ำ"""
    c = os.path.join(d, '_work', 'words.json'); key = [key_of(fs), voice.MODEL, 5]
    try:
        o = json.load(open(c, encoding='utf-8'))
        if o['key'] == key and not fresh: return [tuple(w) for w in o['words']], o['lost']
    except (OSError, ValueError, KeyError): pass
    print('กำลังฟังว่าพูดอะไรตอนไหน...', flush=True)
    r = np.fft.rfft(a); a16 = np.fft.irfft(r[:len(a) // 6 + 1], len(a) // 3).astype(np.float32) / 3 if len(a) % 3 == 0 else np.interp(np.arange(0, len(a), 3), np.arange(len(a)), a).astype(np.float32)
    w = voice.transcribe(a16)
    # ช่วงที่ตัวฟังวนคำจนถูกทิ้ง: ฟังใหม่แบบห้ามวนคำ แล้วเอามาเติม
    miss = lambda ws: [(x, y) for x, y in voice.islands(a16, 16000) if y - x > 1 and not any(x <= (p + q) / 2 <= y for _, p, q in ws)]
    lost = miss(w)
    if lost: w = sorted(w + [z for z in again(a16, lost) if any(x <= (z[1] + z[2]) / 2 <= y for x, y in lost)], key=lambda z: z[1]); lost = miss(w)
    if not w: say_error('ไม่ได้ยินเสียงพูดในคลิปนี้')
    w = [(s, round(float(x), 3), round(float(y), 3)) for s, x, y in w]; lost = [(round(float(x), 1), round(float(y), 1)) for x, y in lost]; json.dump({'key': key, 'words': w, 'lost': lost}, open(c, 'w', encoding='utf-8'), ensure_ascii=False); return w, lost


def sentences(words, db, thr):
    """คำที่ได้ยินแบ่งเป็นช่วงตามที่หยุดพูดจริง"""
    sil = voice.silences(db, thr, .3); out = []
    for w, a, b in words:
        m = (a + b) / 2; k = sum(1 for x, y in sil if (x + y) / 2 < m)
        if out and out[-1][0] == k: out[-1][1] += w; out[-1][3] = b
        else: out.append([k, w, a, b])
    return [(s.strip(), a, b) for _, s, a, b in out if len(norm(s)) > 1 or b - a > .3]      # พยัญชนะลอยตัวเดียว = เศษจากตัวฟัง


def cut(clip, words, a):
    """→ {scenes:[{start,end,phrases,...}], shots:[{t,a,b}], body, dropped}  เวลา start/end/t = คลิปใหม่, a/b = คลิปดิบ"""
    skip = clip.get('skip') or []      # ช่วงในคลิปดิบที่ห้ามใช้ เช่น คำที่พูดค้างแล้วเริ่มใหม่ ตัวฟังมักรวมเป็นคำเดียว
    said = words
    for x, y in skip: words = [(w, y if x <= p < y < q else p, x if p < x < q <= y else q) for w, p, q in words if not (x <= p and q <= y)]
    P = [phrases(s) for s in clip['scenes']]; S = [norm(voice.s_raw(s, p)) for s, p in zip(clip['scenes'], P)]
    T, t0, t1 = voice.stream(words); got = voice.pick(S, T) if T else [None] * len(S); miss = [i for i, g in enumerate(got) if g is None]
    if miss: say_error('หาช่วงที่พูดประโยคนี้ในคลิปไม่เจอ ให้แก้ say ให้ตรงกับที่พูดจริง ใส่ read ตามที่ได้ยิน หรือเรียงฉากตามลำดับที่พูด:\n' + '\n'.join(f'  ช่วง {i + 1}: {"".join(P[i])}' for i in miss))
    db, thr = loudness(a, SR); q8, q95 = np.percentile(db, [8, 95]); noisy = q95 - q8 < NOISY
    for x, y in skip: db[int(x / voice.HOP):int(y / voice.HOP)] = -120
    sil = voice.silences(db, thr, .12); dur = len(a) / SR; spans, ends, joint = [], [], []
    # ต้น/ท้ายประโยคฟังเพี้ยนจนเทียบไม่ติด (เช่น พ.ร.บ. → "เพราะละบอร์") ให้รวมคำที่พูดติดกันไปถึงช่วงเงียบ ไม่งั้นคำแรกหรือคำท้ายหาย
    gap = lambda j: any(v - u >= JOIN and t0[j] - .1 <= (u + v) / 2 <= t1[j + 1] + .1 for u, v in sil)
    part = []
    for i, (x, y, sim, p) in enumerate(got):
        ok = [q is not None and T[q] == c for q, c in zip(p, S[i])]; h = ok[:4].count(False); g = ok[-4:].count(False); a0 = got[i - 1][1] if i else 0; b0 = got[i + 1][0] if i + 1 < len(got) else len(T); m, n = x, y
        while h > 1 and m > a0 and not gap(m - 1): m -= 1
        while g > 1 and n < b0 and not gap(n - 1): n += 1
        got[i] = (m if x - m <= 4 * h + 2 else x, n if n - y <= 4 * g + 2 else y, sim, p); part.append((h > 2 and got[i][0] == x) or (g > 2 and got[i][1] == y))
    for i, (x, y, sim, p) in enumerate(got):
        lo = spans[-1][1] if spans else 0; touch = i and x - got[i - 1][1] <= 2      # ต่อจากช่วงก่อนทันที ไม่มีคำที่ทิ้งคั่น
        if i + 1 < len(got) and got[i + 1][0] - y <= 2: nx, nh = t0[got[i + 1][0]], t1[min(got[i + 1][0] + 3, got[i + 1][1] - 1)]
        elif y < len(T): nx, nh = t0[y], t0[min(y + 2, len(T) - 1)]                  # คำถัดไปถูกทิ้ง ห้ามลากเข้ามา
        else: nx = nh = dur
        if not touch and x: lo = max(lo, t1[x - 1] - .12)
        if touch and ends[-1]: lo = max(lo, max((v for u, v in sil if u <= lo <= v), default=lo))
        joint.append(bool(touch)); s = lo if touch and not ends[-1] else voice.begin(t0[x], sil, db, lo, t1[min(x + 3, y - 1)] + .3)
        e, ok = voice.finish(t1[y - 1], sil, db, s + .2, nx, nh); spans.append([s, min(dur, max(e, s + .2))]); ends.append(ok)
    # เผื่อหัวท้ายคำ · ประโยคที่พูดต่อกันเกือบไม่เว้น = ปล่อยต่อเนื่อง ไม่ตัด
    keep = []; J = lambda i: 0 < i < len(joint) and joint[i]      # ช่วง i พูดต่อจากช่วงก่อนทันที
    for i, (s, e) in enumerate(spans):
        prev = spans[i - 1][1] if i else 0; nx = spans[i + 1][0] if i + 1 < len(spans) else dur; hard = 0 < i and not J(i) and not any(v > s - .05 and u < s + .05 for u, v in sil); (jn, pa, pb) = TIGHT if clip['scenes'][i].get('tight') else (JOIN, PAD_A, PAD_B); cur = keep[-1][-1][1] if J(i) and s - prev < JOIN else max(0, s - (0 if hard else min(pa, (s - prev) / 2))); k = []
        mids = [(t0[j] + t1[j]) / 2 for j in range(got[i][0], got[i][1])] if noisy else []      # ห้องมีเสียงรบกวน: พยางค์เบาดูเหมือนเงียบ ไม่ตัดตรงที่ได้ยินคำ
        for u, v in sil:
            if any(u < m < v for m in mids): continue
            if u > s + .05 and v < e - .05 and v - u > jn: k.append([cur, u + pb]); cur = v - pa
        k.append([cur, (e + nx) / 2 if nx - e < JOIN and J(i + 1) else min(dur, e + (min(pb, (nx - e) / 2) if ends[i] or got[i][1] >= len(T) else 0))]); keep.append(k)
    for x, y in skip:      # ท่อนที่สั่งทิ้งต้องหายครบ แม้สั้นหรืออยู่กลางประโยคที่พูดติดกัน
        keep = [[p for u, v in k for p in ([[u, v]] if v <= x or u >= y else [[u, x], [y, v]]) if p[1] - p[0] > (0 if p == [u, v] else .05)] for k in keep]
    gone = [str(i + 1) for i, k in enumerate(keep) if not k]
    if gone: say_error(f'"skip" ตัดช่วง {", ".join(gone)} ทิ้งทั้งช่วง ให้แก้เวลาใน "skip"')
    q = lambda t: round(t * FPS); shots, pos, scenes, soft, lead = [], 0, [], set(), {}
    for i, k in enumerate(keep):
        mp = []; st = pos; n0 = len(shots); sp = clip['scenes'][i].get('speed') or 1      # speed: ผู้ใช้สั่งเร่งเฉพาะช่วง ภาพกับเสียงเร็วขึ้นเท่ากัน
        for u, v in k:
            u, v = q(u), q(v)
            if v <= u: continue
            if shots and u <= shots[-1][2] + 1 and shots[-1][3] == sp: u = shots[-1][2]; shots[-1][2] = v
            else:
                if clip['scenes'][i].get('tight') and mp and u - shots[-1][2] < .34 * FPS: soft.add(len(shots))      # ตัดช่วงหยุดสั้น ๆ กลางประโยค: ไม่สลับขนาดภาพ จะได้ไม่กระตุก
                if shots and u < shots[-1][2]: u = shots[-1][2]
                if v <= u: continue
                if shots and u == shots[-1][2]: soft.add(len(shots))      # พูดต่อกันไม่หยุดแต่ความเร็วต่างกัน: ไม่ใช่รอยตัดจริง ห้ามสลับขนาดภาพ
                shots.append([pos, u, v, sp])
            mp.append((u / FPS, v / FPS, pos / FPS)); pos = shots[-1][0] + max(1, round((v - shots[-1][1]) / sp))
        if i and clip['scenes'][i - 1].get('look_away'):
            ask = clip['scenes'][i - 1]['look_away']; ok = min(ask, (shots[n0][1] - shots[n0 - 1][2]) / FPS / sp, (shots[n0][0] - shots[n0 - 1][0]) / FPS - .2) if len(shots) > n0 and shots[n0][0] == st and shots[n0][1] >= shots[n0 - 1][2] else 0
            if ok >= .03: lead[n0] = round(ok, 3)
            if ok < ask - .02: scenes[i - 1]['warn'].append('look_away ใช้ได้แค่ %.2f วิ เพราะช่วงถัดไปพูดชิดกันหรือช่วงนี้สั้น ให้ดูภาพท้ายช่วงว่ายังหันหน้าไหม' % max(0, ok))      # ท้ายช่วงก่อนหันหน้าหนี: เสียงพูดจนจบ แต่ภาพสลับไปช่วงนี้ก่อน
        def new(t):
            for u, v, n in mp:
                if t <= v: return n + max(0, t - u) / sp
            return pos / FPS
        (x, y, sim, p), raw, N = got[i], ' '.join(P[i]), len(S[i]); s, e = spans[i]; ph, c = [new(s)], 0
        for z in P[i][:-1]:
            c += len(z) + 1; m = round(N * len(norm(raw[:c])) / max(1, len(norm(raw)))); j = next((p[o] for o in range(min(m, N - 1), N) if p[o] is not None), None)
            ph.append(max(ph[-1] + .15, new(voice.begin(t0[j] if j is not None else s + (e - s) * m / N, sil, db, s, e))))
        inn = lambda j: any(u - .02 <= (t0[j] + t1[j]) / 2 <= v + .02 for u, v, _ in mp); warn = voice.doubts(voice.s_raw(clip['scenes'][i], P[i]), S[i], T, p, T[x:y], sim, False)
        extra = ''.join(T[j] for j in range(len(T)) if not x <= j < y and inn(j) and not (i and j < got[i - 1][1] and j >= got[i - 1][0]) and not (i + 1 < len(got) and got[i + 1][0] <= j < got[i + 1][1]))
        if len(extra) > 4 or y - x > N * 1.25 + 5: warn.append('มีคำที่ไม่ได้อยู่ในบทติดมาในช่วงนี้ ให้เทียบบรรทัด "ได้ยิน" แล้วใส่คำนั้นใน say หรือเปลี่ยนจุดตัดไปตรงที่หยุดพูด')
        if part[i]: warn.append('ไม่ได้ยินคำต้นหรือคำท้ายของประโยคนี้ ให้เช็กว่าพูดครบไหม')
        if noisy and sum(not inn(j) for j in range(x, y)) > 3: warn.append('อาจมีคำถูกตัดหายเพราะเสียงรบกวน')
        scenes.append({'start': round(st / FPS, 3), 'end': round(pos / FPS, 3), 'phrases': [round(min(o, pos / FPS - .1), 3) for o in ph], 'match': round(sim, 2), 'from': [round(s, 2), round(e, 2)],
                       'heard': voice.raw_heard(words, (s, e)), 'warn': warn})
    used = [(u - 1, v + 1) for _, u, v, _ in shots]; drop = [w for w in said if not any(u <= (w[1] + w[2]) / 2 * FPS <= v for u, v in used)]
    return {'scenes': scenes, 'shots': [{'t': t / FPS, 'a': u, 'n': max(1, round((v - u) / z)), **({'speed': z, 'raw': v - u} if z != 1 else {}), **({'soft': True} if j in soft else {}), **({'lead': lead[j]} if j in lead else {})} for j, (t, u, v, z) in enumerate(shots)], 'body': pos / FPS, 'raw': round(dur, 1), 'noisy': bool(noisy), 'dropped': sentences(drop, db, thr) if drop else []}
