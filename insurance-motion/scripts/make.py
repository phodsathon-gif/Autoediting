"""ทำวิดีโอจาก clip.json
python make.py <โฟลเดอร์คลิป> preview          ภาพรวมทุกฉาก (_work/preview.png)
python make.py <โฟลเดอร์คลิป> frame 3.2        ภาพเดียวที่วินาที 3.2 (_work/frame.png)
python make.py <โฟลเดอร์คลิป> video            วิดีโอ MP4 ในโฟลเดอร์ วิดีโอ
python make.py <โฟลเดอร์คลิป> looks            ภาพตัวอย่างทุกหน้าตา/ฉากหลัง (_work/look-*.png) ให้ผู้ใช้เลือก
ยังไม่มีเสียงที่ตัดแล้ว (_work/timing.json) = ใช้เวลาประมาณ ดูภาพได้ แต่ยังทำวิดีโอไม่ได้ ยกเว้นใส่ --silent
ซับยังมีคำที่ไม่ได้พูดในเสียง = ทำวิดีโอไม่ได้ ยกเว้นใส่ --keep-sub (ผู้ใช้ฟังแล้วยืนยันว่าพูดจริง)"""
import sys, os, json, glob, subprocess, math, re, base64, time, tempfile, shutil, hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'insurance-shared', 'scripts'))      # ส่วนกลางที่ทุก Skill ใช้ร่วมกัน
from common import FF, ROOT as SHARED, IMG_EXT, MUSIC_EXT, clip_dir, load_clip, phrases, norm, say_error, voice_files
import sounds, avatar
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # โฟลเดอร์ Skill นี้ (ฉากของ Motion)

FPS = 30
SR = 48000


def estimate(clip):
    """เวลาโดยประมาณตอนยังไม่มีเสียง (ราว 13 ตัวอักษรต่อวินาที)"""
    t, sc = 0.15, []
    for s in clip['scenes']:
        st, ph = t, []
        for p in phrases(s):
            ph.append(round(t, 3)); t += max(0.8, len(norm(p)) / 11) + 0.2
        sc.append({'start': round(st, 3), 'end': round(t, 3), 'phrases': ph}); t += 0.28
    return {'voice': False, 'scenes': sc, 'dur': round(t + 0.1, 3)}


def voice_key(d):
    return [[os.path.basename(f), os.path.getsize(f), int(os.path.getmtime(f))] for f in voice_files(d)]


def get_timing(d, clip):
    p = os.path.join(d, '_work', 'timing.json'); w = os.path.join(d, '_work', 'voice.wav')
    if os.path.exists(p) and os.path.exists(w):
        t = json.load(open(p, encoding='utf-8'))
        if t['say'] == [[s['say'], s.get('read')] for s in clip['scenes']] and t['key'] == voice_key(d) and t.get('check') == 2:      # 2 = CHECK ใน voice.py
            return t
        print('หมายเหตุ: บทพูด ไฟล์เสียง หรือตัวตรวจซับเปลี่ยนไปแล้ว ต้องรัน voice.py ใหม่ ตอนนี้ใช้เวลาประมาณแทน')
    return estimate(clip)


LOOKS = {'road': {'label': 'ถนนการ์ตูน', 'backdrops': {'city': 'เมือง', 'country': 'ทุ่งนา ภูเขา', 'sea': 'ริมทะเล'}}}      # ต้องตรงกับ engine/looks.js


def combos():
    return [(l, b) for l in LOOKS for b in LOOKS[l]['backdrops']]


def look_name(l, b):
    return f"{LOOKS[l]['label']} · {LOOKS[l]['backdrops'][b]}"


def used_looks(d):
    """หน้าตาที่คลิปอื่นในโฟลเดอร์เดียวกัน (Desktop\\คลิปประกัน) ใช้ไปแล้ว ใหม่สุดก่อน"""
    out = []
    for f in glob.glob(os.path.join(glob.escape(os.path.dirname(os.path.abspath(d))), '*', 'clip.json')):
        if os.path.samefile(os.path.dirname(f), d): continue
        try: c = json.load(open(f, encoding='utf-8-sig'))
        except Exception: continue
        if not isinstance(c, dict): continue
        sc = c.get('scenes'); motion = isinstance(sc, list) and any(isinstance(x, dict) and 'scene' in x for x in sc)
        if not c.get('look') and not motion: continue      # คลิปของ Skill อื่น (ไม่มีฉากแบบ Motion) ไม่นับ
        l, b = c.get('look') or 'road', c.get('backdrop')
        if not isinstance(l, str) or l not in LOOKS: continue
        out.append((os.path.getmtime(f), l, b if isinstance(b, str) and b in LOOKS[l]['backdrops'] else next(iter(LOOKS[l]['backdrops']))))
    return [(l, b) for _, l, b in sorted(out, reverse=True)]


def pick_look(d, only=None):
    """แบบที่ใช้น้อยสุด เสมอกัน = ที่ไม่ได้ใช้นานสุด · only = เลือกเฉพาะฉากหลังของ look นี้"""
    u = used_looks(d); cs = [c for c in combos() if only in (None, c[0])]; last = {c: u.index(c) if c in u else 10 ** 6 for c in cs}
    return min(cs, key=lambda c: (u.count(c), -last[c]))


def ensure_look(d, clip):
    """clip.json ยังไม่บอกหน้าตา = เลือกให้เอง (ไม่ซ้ำคลิปก่อน ๆ) แล้วจดลง clip.json ให้ทุกคำสั่งใช้แบบเดียวกัน"""
    l, b = clip.get('look') or None, clip.get('backdrop') or None
    if l and b: return
    if l and (not isinstance(l, str) or l not in LOOKS): return      # look ผิด = ให้หน้าเว็บแจ้งปัญหาเอง ไม่เขียนทับ
    if b and (not isinstance(b, str) or b not in LOOKS[l or 'road']['backdrops']): return      # backdrop ผิด = เหมือนกัน
    if not l and b: l = 'road'
    elif not l and glob.glob(os.path.join(glob.escape(os.path.join(d, 'วิดีโอ')), '*.mp4')): l, b = 'road', 'city'      # คลิปเก่าที่ทำวิดีโอไปแล้ว = คงหน้าตาเดิม
    else: l, b = pick_look(d, l)
    clip['look'], clip['backdrop'] = l, b; p = os.path.join(d, 'clip.json')
    raw = json.load(open(p, encoding='utf-8-sig')); raw['look'], raw['backdrop'] = l, b
    json.dump(raw, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'หน้าตาคลิปนี้: {look_name(l, b)} (เลือกให้ไม่ซ้ำคลิปก่อน ๆ · เปลี่ยนได้ด้วยคำสั่ง looks)')


def files(d, sub, ext):
    return sorted(f for f in glob.glob(os.path.join(glob.escape(os.path.join(d, sub)), '*')) if f.lower().endswith(ext))


def data_uri(f):
    m = {'.png': 'png', '.jpg': 'jpeg', '.jpeg': 'jpeg', '.webp': 'webp', '.svg': 'svg+xml'}[os.path.splitext(f)[1].lower()]
    return f'data:image/{m};base64,' + base64.b64encode(open(f, 'rb').read()).decode()


def read_svg(f):
    try: return open(f, encoding='utf-8-sig').read()
    except UnicodeDecodeError: say_error(f'ไฟล์ภาพ {os.path.basename(f)} ต้องบันทึกเป็น UTF-8')


def payload(d, clip, timing):
    im = files(d, 'ภาพ', IMG_EXT); lg = os.path.join(SHARED, 'engine', 'logo.png')
    if not os.path.exists(lg): say_error('ไฟล์โลโก้ FairDee ของ Skill หายไป ให้ติดตั้ง Skill ใหม่')
    avs = [avatar.check_scene(s.get('avatar'), f'ฉาก {i + 1}') for i, s in enumerate(clip['scenes'])]      # ตัวการ์ตูน (Skill 4)
    voice = read_wav(os.path.join(d, '_work', 'voice.wav')) if timing['voice'] and any(avs) else None
    return {'clip': clip, 'timing': timing, 'images': {os.path.basename(f): data_uri(f) for f in im},
            'svgs': {os.path.basename(f): read_svg(f) for f in im if f.lower().endswith('.svg')},
            'logo': data_uri(lg), 'sounds': list(sounds.read_all()), 'avatar': avatar.payload(avs, voice, SR)}


class Stage:
    """เปิด Edge (มีมากับ Windows) หรือ Chrome แบบไม่แสดงหน้าต่าง"""
    def __init__(self, data):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start(); self.b = None; err = None
        for ch in ('msedge', 'chrome'):
            try: self.b = self.pw.chromium.launch(channel=ch, headless=True, args=['--force-color-profile=srgb', '--disable-background-timer-throttling', '--allow-file-access-from-files', '--enable-unsafe-swiftshader']); break
            except Exception as e: err = e
        if not self.b:
            self.pw.stop(); say_error(f'เปิด Microsoft Edge หรือ Google Chrome ไม่ได้: {str(err)[:200]}')
        self.p = self.b.new_page(viewport={'width': 1080, 'height': 1920}, device_scale_factor=1)
        self.p.goto(Path(ROOT, 'engine', 'page.html').as_uri()); self.info = self.p.evaluate('(d) => build(d)', data)
        self.cdp = self.p.context.new_cdp_session(self.p)

    def rebuild(self, data):
        self.info = self.p.evaluate('(d) => build(d)', data)

    def shot(self, t, fmt='jpeg'):
        self.p.evaluate('(t) => render(t)', t)
        a = {'format': fmt, 'optimizeForSpeed': True}
        if fmt == 'jpeg': a['quality'] = 94
        return base64.b64decode(self.cdp.send('Page.captureScreenshot', a)['data'])

    def close(self):
        self.b.close(); self.pw.stop()


def read_wav(path, ch=1):
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-i', path, '-vn', '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode: say_error('เปิดไฟล์เสียงไม่ได้: ' + os.path.basename(path))
    return np.frombuffer(r.stdout, np.float32).astype(np.float64).reshape((-1, ch) if ch > 1 else -1)


# ปรับความดังเสียงชุดใหม่ (ต่อ 139) ให้เปลี่ยนจากเสียงเดิมเท่ากับที่ผู้ใช้ฟังผ่านใน insurance-talk (dB)
MIX = {'ding': 4.3, 'tick': -2.7, 'pop': 3, 'sparkle': -2, 'whoosh': -3.7, 'pingpong': -1, 'alert': .2, 'wrong': -2}


def load_sounds(clip, info):
    lib, got = sounds.read_all(), {}
    for k in {c['kind'] for c in info['sfx']} if clip.get('sfx', True) else ():
        x = read_wav(lib[k], 2)
        if not len(x) or np.abs(x).max() < 1e-5: say_error(f'ไฟล์เสียงประกอบ {os.path.basename(lib[k])} ไม่มีเสียง ให้เปลี่ยนไฟล์')
        own = not sounds.ours(lib[k]) and not sounds.extra(lib[k])      # ไฟล์ที่ผู้ใช้วางเอง ปรับให้ดังเท่าเพื่อน (ชุดใหม่ใน เพิ่ม.json ปรับไว้แล้ว)
        got[k] = sounds.level(x, -22) if own else x * sounds.GAIN.get(k, 1) * 10 ** (MIX.get(k, 0) / 20)
    return got


def mix_audio(d, clip, info, timing, out):
    n = int(info['dur'] * SR); v = np.zeros(n)
    if timing['voice']:
        a = read_wav(os.path.join(d, '_work', 'voice.wav'))[:n]; v[:len(a)] = a
    fx = np.zeros((n, 2))
    if clip.get('sfx', True):
        got = load_sounds(clip, info); q = (.22 if timing['voice'] else .385) * float(np.clip(clip.get('sfx_volume', 1), 0, 3))
        fx = sounds.tidy(v, [(int(c['t'] * SR), got[c['kind']][:n - int(c['t'] * SR)] * q, c['kind']) for c in info['sfx'] if int(c['t'] * SR) < n], sounds.short(v, 80) if timing['voice'] else None)      # ไม่ซ้อนกัน + ไม่กลบคำพูด
        k = min(n, int(SR * .08)); fx[n - k:] *= np.linspace(1, 0, k)[:, None]      # หางเสียงไม่ขาดห้วนตอนจบ
    m = np.zeros(n); mf = files(d, 'เพลง', MUSIC_EXT)
    if mf:
        a = read_wav(mf[0])
        if len(a) > SR: a = np.tile(a, math.ceil(n / len(a)))[:n]; m = a / (np.sqrt(np.mean(a ** 2)) + 1e-9)
        f = min(SR, n // 3); m[:f // 3] *= np.linspace(0, 1, f // 3); m[-f:] *= np.linspace(1, 0, f)
        # เพลงเบาลงตอนพูด
        k = int(SR * .02); env = np.sqrt(np.convolve(v ** 2, np.ones(k) / k, 'same')) if timing['voice'] else v
        h = env[::480]; talk = np.array([1.0 if h[max(0, i - 25):i + 26].max() > .01 else 0.0 for i in range(len(h))]); talk = np.convolve(talk, np.ones(31) / 31, 'same'); talk = np.interp(np.arange(n), np.arange(len(h)) * 480, talk)
        m *= (.034 - .022 * talk) if timing['voice'] else .06
    x = (v + m * float(np.clip(clip.get('music_volume', 1), 0, 4)))[:, None] + fx      # คูณความดังไว้แล้วก่อนเข้า tidy
    if np.abs(x).max() < 1e-6: x = x + 1e-7
    raw = os.path.join(d, '_work', 'mix.f32'); (x.astype('<f4')).tofile(raw)
    af = 'loudnorm=I=-16:TP=-1.5:LRA=11' if timing['voice'] or mf else 'anull'
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw, '-af', af, '-ar', str(SR), '-ac', '2', '-c:a', 'aac', '-b:a', '192k', out], capture_output=True)
    os.remove(raw)
    if r.returncode: say_error('รวมเสียงไม่สำเร็จ: ' + r.stderr.decode('utf-8', 'replace')[-300:])


def sound_plan(clip, info):
    if clip.get('sfx', True): print('เสียงประกอบ: ' + (' · '.join(f'{c["t"]:.1f} วิ {c["kind"]} (' + ('จอปิด' if c['scene'] >= len(clip['scenes']) else f'ฉาก {c["scene"] + 1}') + ')' for c in info['sfx']) or 'ไม่มี'))


def check(info):
    for r in info.get('room', []):
        if r.get('kind') == 'lift': print(f'ตัวการ์ตูน ฉาก {r["i"] + 1}: ยกภาพในฉากขึ้นเล็กน้อย ให้ตัวการ์ตูนมีที่ยืน')
        elif r.get('kind') == 'move': print(f'ตัวการ์ตูน ฉาก {r["i"] + 1}: เลื่อนภาพในฉากไปอีกฝั่ง ให้ตัวการ์ตูนมีที่ยืน')
        elif 0 < r['k'] < 1: print(f'ตัวการ์ตูน ฉาก {r["i"] + 1}: ย่อภาพในฉากเหลือ {r["k"] * 100:.0f}% ให้ตัวการ์ตูนมีที่ยืน (ดูใน preview ว่ายังอ่านง่าย)')
    if info['problems']:
        say_error('มีจุดที่ต้องแก้ใน clip.json\n' + '\n'.join('  - ' + p for p in info['problems']))


def worker(args):
    jf, a, b, out, show = args
    cmd = [sys.executable, os.path.abspath(__file__), '--segment', jf, str(a), str(b), out]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); log = []
    for l in p.stdout:
        l = l.decode('utf-8', 'replace').strip()
        if l.startswith('F '): show()
        else: log.append(l)
    return p.wait(), '\n'.join(log)


def segment(jf, a, b, out):
    s = Stage(json.load(open(jf, encoding='utf-8')))
    p = subprocess.Popen([FF, '-nostdin', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                          '-vf', 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                          '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-r', str(FPS), '-threads', '2', out], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(s.shot(f / FPS))
        if f % 10 == 0: print('F ', f, flush=True)
    p.stdin.close(); rc = p.wait(); s.close(); sys.exit(rc)


def looks(d, clip, timing):
    """ภาพตัวอย่าง 3 ภาพต่อหน้าตา (ฉากแรก กลางคลิป ท้ายคลิป) ใช้เนื้อหาคลิปนี้เอง ให้ผู้ใช้กดเลือก"""
    data = payload(d, clip, timing); s = None; out = []; rec = pick_look(d); u = used_looks(d)
    old = glob.glob(os.path.join(glob.escape(os.path.join(d, '_work')), 'look-*.png'))
    try:
        for l, b in combos():
            c = {**clip, 'look': l, 'backdrop': b}; dd = {**data, 'clip': c}
            if s: s.rebuild(dd)
            else: s = Stage(dd)
            m = s.info['mids']; ts = [m[0], m[len(m) // 2], m[max(0, len(m) - 2)]]
            with tempfile.TemporaryDirectory() as tmp:
                for i, t in enumerate(ts): open(os.path.join(tmp, f'{i}.png'), 'wb').write(s.shot(t, 'png'))
                f = os.path.join(d, '_work', f'look-{l}-{b}.png')
                subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-i', os.path.join(tmp, '%d.png'), '-vf', 'scale=360:-2,tile=3x1:padding=8:color=white', '-frames:v', '1', '-update', '1', f], check=True)
            out.append(f); n = u.count((l, b))
            print(f'{look_name(l, b)}  →  look "{l}", backdrop "{b}"  ·  คลิปก่อน ๆ ใช้แล้ว {n} ครั้ง{"  ← แนะนำ (ไม่ซ้ำ)" if (l, b) == rec else ""}\n  {f}')
    finally:
        if s: s.close()
    for f in old:
        if f not in out: os.remove(f)
    cur = (clip.get('look'), clip.get('backdrop'))
    print(f'ตอนนี้ clip.json ใช้: {look_name(*cur) if all(isinstance(x, str) for x in cur) and cur[0] in LOOKS and cur[1] in LOOKS[cur[0]]["backdrops"] else "ยังไม่ได้เลือก"}')


def main():
    if sys.argv[1:2] == ['--segment']:
        return segment(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    d = clip_dir(); clip = load_clip(d); mode = sys.argv[2] if len(sys.argv) > 2 else 'preview'
    if mode not in ('preview', 'frame', 'video', 'looks'): say_error('คำสั่งต้องเป็น preview, frame, video หรือ looks')
    if mode == 'frame':
        try: at = max(0.0, float(sys.argv[3]))
        except (IndexError, ValueError): say_error('frame ต้องบอกวินาที เช่น frame 3.2')
    os.makedirs(os.path.join(d, '_work'), exist_ok=True); timing = get_timing(d, clip)
    if mode == 'looks': return looks(d, clip, timing)
    ensure_look(d, clip); data = payload(d, clip, timing)
    s = Stage(data); info = s.info
    if mode == 'frame':
        open(os.path.join(d, '_work', 'frame.png'), 'wb').write(s.shot(min(info['dur'], at), 'png')); s.close(); print('ได้ภาพ _work/frame.png'); return check(info)
    if mode == 'preview':
        ts = []
        for i, m in enumerate(info['mids']): ts += [info['starts'][i] + (m - info['starts'][i]) * .45, m]
        with tempfile.TemporaryDirectory() as tmp:
            for i, t in enumerate(ts): open(os.path.join(tmp, f'{i:03d}.png'), 'wb').write(s.shot(t, 'png'))
            s.close(); cols = min(6, len(ts)); pages = []
            for k in range(0, len(ts), 12):
                out = os.path.join(d, '_work', f'preview{k // 12 + 1}.png'); c = min(12, len(ts) - k)
                subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-start_number', str(k), '-i', os.path.join(tmp, '%03d.png'), '-vf', f'scale=324:-2,tile={cols}x{math.ceil(c / cols)}:padding=8:color=white', '-frames:v', '1', '-update', '1', out], check=True); pages.append(out)
        for old in glob.glob(os.path.join(glob.escape(os.path.join(d, '_work')), 'preview*.png')):
            if old not in pages: os.remove(old)
        print(f'ความยาว {info["dur"]:.1f} วิ ({"ตามเสียงจริง" if timing["voice"] else "ประมาณ ยังไม่มีเสียง"}) แต่ละฉากมี 2 ภาพ: ระหว่างฉาก, ท้ายฉาก'); print('\n'.join(pages)); sound_plan(clip, info); load_sounds(clip, info); return check(info)
    s.close(); check(info); load_sounds(clip, info)
    if not timing['voice'] and '--silent' not in sys.argv: say_error('ยังไม่มีเสียงที่ตัดแล้ว ให้ใส่ไฟล์ในโฟลเดอร์ "เสียง" แล้วรัน voice.py ก่อน')
    # ซับต้องตรงเสียง (ผู้ใช้สั่ง 17 ธ.ค.): ยังมีคำในสคริปต์ที่ไม่ได้พูด = ห้ามทำวิดีโอ จนกว่าจะลบออกจาก say หรือผู้ใช้ฟังแล้วยืนยันว่าพูดจริง (--keep-sub)
    left = [f'  ฉาก {i + 1}: {w.split(" ถ้าไม่ได้พูดจริง")[0]}' for i, sc in enumerate(timing.get('scenes', [])) for w in sc.get('warn', []) if 'ไม่ได้ยินในเสียง' in w] if timing['voice'] else []
    if left and '--keep-sub' not in sys.argv: say_error('ซับยังมีคำที่ไม่ได้พูดในเสียง ให้ลบคำนั้นออกจาก say แล้วรัน voice.py ใหม่ (ถ้าผู้ใช้ฟังแล้วยืนยันว่าพูดจริง ให้ใส่ --keep-sub):\n' + '\n'.join(left))
    n = max(1, int(info['dur'] * FPS)); k = max(1, min(4, (os.cpu_count() or 4) // 3, n // 45 or 1)); t0 = time.time(); done = [0, 0]
    tmp = tempfile.mkdtemp()
    try:
        jf = os.path.join(tmp, 'd.json'); json.dump(data, open(jf, 'w', encoding='utf-8'), ensure_ascii=False)
        cut = [round(n * i / k) for i in range(k + 1)]
        def tickf():
            done[0] += 10; q = min(99, done[0] * 100 // n)
            if q >= done[1] + 20: done[1] = q // 20 * 20; print(f'กำลังทำวิดีโอ {done[1]}%', flush=True)
        jobs = [(jf, cut[i], cut[i + 1], os.path.join(tmp, f'{i}.mp4'), tickf) for i in range(k)]
        with ThreadPoolExecutor(k) as ex:
            for rc, log in ex.map(worker, jobs):
                if rc: say_error('ทำภาพไม่สำเร็จ: ' + log[-600:])
        open(os.path.join(tmp, 'l.txt'), 'w').write(''.join(f"file '{i}.mp4'\n" for i in range(k)))
        au = os.path.join(tmp, 'a.m4a'); mix_audio(d, clip, info, timing, au)
        od = os.path.join(d, 'วิดีโอ'); os.makedirs(od, exist_ok=True); name = re.sub(r'[\\/:*?"<>|\r\n]+', ' ', str(clip.get('title') or 'วิดีโอ')).strip(' .')[:60] or 'วิดีโอ'
        out = os.path.join(od, name + '.mp4'); i = 2
        while os.path.exists(out): out = os.path.join(od, f'{name} ({i}).mp4'); i += 1
        r = subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'l.txt'), '-i', au, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-t', f'{n / FPS:.3f}', '-movflags', '+faststart', out], capture_output=True)
        if r.returncode: say_error('รวมวิดีโอไม่สำเร็จ: ' + r.stderr.decode('utf-8', 'replace')[-300:])
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print(f'เสร็จแล้ว ยาว {n / FPS:.1f} วิ ใช้เวลาทำ {time.time() - t0:.0f} วิ\n{out}')


if __name__ == '__main__':
    main()
