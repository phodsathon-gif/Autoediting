"""คลิปชีวิตประจำวัน + เสียงพากย์ (ต้องรัน voice.py ของส่วนกลางก่อน ให้รู้ว่าแต่ละฉากยาวเท่าไร)
python daily.py <โฟลเดอร์คลิป> sheet [ไฟล์]           ภาพย่อทุก 1 วิของคลิปในฟุตเทจ (_work/sheets/*.png) + ความยาวแต่ละฉาก
python daily.py <โฟลเดอร์คลิป> look <ไฟล์> <วิ>...    ภาพใหญ่มีเส้นตาราง % ไว้กำหนดจุดเบลอ (_work/look.png)
python daily.py <โฟลเดอร์คลิป> check                  ทุกฉาก ต้น/กลาง/ท้าย หลังเบลอ + ข้อความเด้ง (_work/check-*.png)
python daily.py <โฟลเดอร์คลิป> plan                   ประกอบคลิปกับเสียงพากย์ แล้วทำแผนตัดต่อ (แผนตัดต่อ.png)
python daily.py <โฟลเดอร์คลิป> video                  ทำวิดีโอจริง (โฟลเดอร์ วิดีโอ)"""
import sys, os, json, glob, subprocess, math, hashlib, shutil, re, html
from pathlib import Path
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED_SCRIPTS = os.path.join(os.path.dirname(HERE), 'insurance-shared', 'scripts')
sys.path.insert(0, SHARED_SCRIPTS)      # ส่วนกลางที่ทุก Skill ใช้ร่วมกัน
from common import FF, ROOT as SHARED, clip_dir, load_clip, say_error
from order import natural
import sounds

W, H, FPS = 1080, 1920, 30
VIDEO = ('.mp4', '.mov', '.m4v', '.webm', '.mkv', '.avi', '.3gp', '.mts')
PAD = 2.5           # เผื่อขอบกล่องเบลอ (% ของจอ) เผื่อมือสั่น
BLUR = 22           # ความเบลอ (ใกล้เคียงคลิปลอง 4)
FACE = {'x': 50, 'y': 42, 'h': 38}      # ตัวตัดต่อต้องมีค่านี้ คลิปชีวิตประจำวันไม่มีภาพประกอบทับหน้า ใช้ค่ากลางตามคลิปลอง 4
TALK_KEYS = 'say read note noteAt button buttonAt big sound avatar pic'
OWN_KEYS = 'shot hide phone screen'
VERSION = 3
SW, SH = 540, 1170     # หน้าจอมือถือที่ขึ้นทับคลิป (สัดส่วน 9:19.5)
PHONE_W, PHONE_TOP = .50, 170      # ภาพมือถือนิ่ง ๆ กว้าง 50% ของจอ ขอบบนที่ y=170 (ใต้โลโก้ เหนือซับ) (ผู้ใช้สั่ง 15 ธ.ค.: ไม่วิ่งตามมือถือในคลิป · ขยายจาก 40% อีก 25% แล้วผ่าน)
BEZ, SHADOW = 18, 60
BACK_BLUR = 12      # เบลอคลิปด้านหลังภาพมือถือ (ผู้ใช้สั่ง 15 ธ.ค.)


# ---------- ไฟล์และข้อมูลคลิป ----------
def footage(d): return sorted((f for f in glob.glob(os.path.join(glob.escape(os.path.join(d, 'ฟุตเทจ')), '*')) if f.lower().endswith(VIDEO)), key=natural)
def key_of(fs): return [[os.path.basename(f), os.path.getsize(f), int(os.path.getmtime(f))] for f in fs]


def probe(f):
    e = subprocess.run([FF, '-nostdin', '-hide_banner', '-i', f], capture_output=True).stderr.decode('utf-8', 'replace')
    v = re.search(r'Stream #.*Video:.*', e)
    if not v: say_error(f'เปิดคลิป {os.path.basename(f)} ไม่ได้ ไฟล์อาจเสียหรือส่งมาไม่ครบ ให้ส่งใหม่')
    t = re.search(r'Duration: (\d+):(\d+):([\d.]+)', e)
    return {'dur': int(t[1]) * 3600 + int(t[2]) * 60 + float(t[3]) if t else 0, 'hdr': bool(re.search('arib-std-b67|smpte2084', v[0])), 'm601': bool(re.search('bt470bg|smpte170m|bt601', v[0]))}


_probe = {}
def info(f):
    if f not in _probe: _probe[f] = probe(f)
    return _probe[f]


def vf(f, size=(W, H)):
    p = info(f); hdr = 'zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.5:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,' if p['hdr'] else ''
    return f'{hdr}scale={size[0]}:{size[1]}:force_original_aspect_ratio=increase:in_color_matrix={"bt601" if p["m601"] and not p["hdr"] else "bt709"},crop={size[0]}:{size[1]},setsar=1,fps={FPS}'


def find(d, name):
    fs = footage(d); m = [f for f in fs if os.path.basename(f) == name]
    if not m: say_error(f'ไม่มีคลิปชื่อ "{name}" ในโฟลเดอร์ฟุตเทจ (มี: {", ".join(os.path.basename(f) for f in fs) or "-"})')
    return m[0]


def is_num(v, a, b): return isinstance(v, (int, float)) and not isinstance(v, bool) and a <= v <= b


def check_clip(d, c, final=False):
    x = sorted(set(c) - set('title scenes end hook light sfx_volume blur'.split()))
    if x: say_error(f'clip.json มีช่องที่ไม่รู้จัก: {", ".join(x)}')
    if not isinstance(c.get('title'), str) or not c['title'].strip(): say_error('clip.json ต้องมี "title" เป็นข้อความ (ใช้ตั้งชื่อไฟล์วิดีโอ)')
    if 'blur' in c and type(c['blur']) is not bool: say_error('"blur" ต้องเป็น true หรือ false ไม่ใส่เครื่องหมายคำพูด')
    if c.get('hook') is not None and type(c['hook']) is not bool: say_error('"hook" ต้องเป็น true หรือ false ไม่ใส่เครื่องหมายคำพูด')
    if c.get('light', 'auto') not in ('auto', 'more', 'none'): say_error('"light" ใช้ได้: auto, more, none')
    e = c.get('end')
    if e is not None and e is not False and not (isinstance(e, dict) and not set(e) - {'text', 'action', 'name', 'contact'} and all(isinstance(v, (str, list)) for v in e.values())): say_error('"end" ต้องเป็น { "text": ..., "action": ... } หรือ false')
    have = set(sounds.read_all())
    if final and c.get('blur') not in (True, False): say_error('ยังไม่ได้ถามผู้ใช้ว่าจะเบลอไหม ต้องถามทุกครั้ง แล้วใส่ "blur": true (เบลอ) หรือ false (ไม่เบลอ)')
    for i, s in enumerate(c['scenes']):
        n = f'ฉาก {i + 1}'; x = sorted(set(s) - set((TALK_KEYS + ' ' + OWN_KEYS).split()))
        if x: say_error(f'{n} มีช่องที่ไม่รู้จัก: {", ".join(x)} (ใช้ได้: {TALK_KEYS} {OWN_KEYS})')
        sh = s.get('shot')
        if final and sh is None: say_error(f'{n} ยังไม่ได้เลือกภาพ ("shot": {{"file": ชื่อคลิป, "at": วินาทีเริ่ม}})')
        if sh is not None:
            if not isinstance(sh, dict) or not isinstance(sh.get('file'), str) or not is_num(sh.get('at'), 0, 1e5) or set(sh) - {'file', 'at'}: say_error(f'{n} "shot" ต้องเป็น {{"file": "ชื่อคลิป", "at": วินาทีเริ่ม}}')
            find(d, sh['file'])
        hd = s.get('hide')
        if hd is not None:
            ok = isinstance(hd, list) and hd and all(isinstance(k, list) and len(k) == 2 and is_num(k[0], 0, 1) and isinstance(k[1], list) for k in hd)
            ok = ok and all(len(k[1]) == len(hd[0][1]) for k in hd) and all(a[0] <= b[0] for a, b in zip(hd, hd[1:]))
            ok = ok and all(isinstance(b, list) and len(b) == 4 and all(is_num(v, 0, 100) for v in b) and b[0] < b[2] and b[1] < b[3] for k in hd for b in k[1])
            if not ok: say_error(f'{n} "hide" ต้องเป็น [[ช่วงในฉาก 0–1, [[ซ้าย, บน, ขวา, ล่าง], ...]], ...] เป็น % ของจอ ทุกช่วงมีจำนวนกล่องเท่ากัน เรียงช่วงจากน้อยไปมาก')
        sd = s.get('sound')
        if sd is not None:
            for x in (sd if isinstance(sd, list) else [sd]):
                m = re.fullmatch(r'([\w-]+)(@\d+)?', x) if isinstance(x, str) else None
                if not m or (m[1] != 'none' and m[1] not in have): say_error(f'{n} เสียงประกอบ "{x}" ไม่มีในคลัง (ชื่อที่มี: {", ".join(sorted(have - {"pen"}))})')
        ph = s.get('phone')
        if ph is not None:
            if not isinstance(ph, dict) or ph.get('type') not in ('chat', 'call') or set(ph) - {'type', 'name', 'text', 'at'}: say_error(f'{n} "phone" ต้องเป็น {{"type": "chat" หรือ "call", "name": ..., "text": ..., "at": วินาทีในฉาก}}')
            if any(ph.get(k) is not None and not isinstance(ph[k], str) for k in ('name', 'text')) or (ph.get('at') is not None and not is_num(ph['at'], 0, 60)): say_error(f'{n} "phone": name/text ต้องเป็นข้อความ at เป็นวินาที')
            if ph['type'] == 'chat' and not (ph.get('text') or '').strip(): say_error(f'{n} ข้อความเด้งต้องมี "text"')
        sc = s.get('screen')
        if sc is not None:
            bad = f'{n} "screen" ต้องเป็น {{"at": วินาทีที่ขึ้น, "type": "chat"/"call"/"plain", "name": ..., "text": ...}}'
            if not isinstance(sc, dict) or set(sc) - {'at', 'type', 'name', 'text'} or sc.get('type', 'plain') not in ('chat', 'call', 'plain'): say_error(bad)
            if any(sc.get(k) is not None and not isinstance(sc[k], str) for k in ('name', 'text')) or (sc.get('at') is not None and not is_num(sc['at'], 0, 60)): say_error(bad)
            kind = sc.get('type', 'chat' if (sc.get('text') or '').strip() else 'plain')
            if kind == 'chat' and not (sc.get('text') or '').strip(): say_error(f'{n} จอมือถือแบบข้อความต้องมี "text"')
            if kind != 'chat' and sc.get('text'): say_error(f'{n} จอมือถือแบบ {kind} ไม่แสดง "text" ให้ลบออก หรือเปลี่ยนเป็น "type": "chat"')
            if kind == 'plain' and sc.get('name'): say_error(f'{n} จอมือถือเปล่า (plain) ไม่แสดง "name" ให้ลบออก หรือเลือก "type": "call"/"chat"')
            if ph is not None: say_error(f'{n} ใส่ได้อย่างเดียว "phone" (การ์ดเด้ง) หรือ "screen" (ภาพมือถือ) ขึ้นที่เดียวกันจะทับกัน')
        pc = s.get('pic')      # ภาพประกอบครึ่งบน (Skill 5 / ภาพของผู้ใช้) ผู้ใช้สั่ง 16 ธ.ค.
        if pc is not None:
            ANIM = ('show', 'crash', 'number', 'bars', 'list', 'split', 'custom')      # Skill 6: ภาพเคลื่อนไหวครึ่งบนแบบคลิปพูดหน้ากล้อง (ผู้ใช้สั่ง 16 ธ.ค.) ช่องย่อยให้ตัวตัดต่อส่วนกลางตรวจ
            if not isinstance(pc, dict) or pc.get('type') not in ('photo',) + ANIM: say_error(f'{n} "pic" ต้องเป็นรูปจริง {{"type": "photo", "image": "ชื่อไฟล์ในโฟลเดอร์ ภาพ"}} หรือภาพเคลื่อนไหวแบบคลิปพูดหน้ากล้อง ("type": {" / ".join(ANIM)})')
            if pc['type'] == 'photo':
                if set(pc) - {'type', 'image', 'fit'} or not isinstance(pc.get('image'), str) or pc.get('fit', 'cover') not in ('cover', 'contain'): say_error(f'{n} "pic" รูปจริงต้องเป็น {{"type": "photo", "image": "ชื่อไฟล์ในโฟลเดอร์ ภาพ"}} (เอกสาร/ภาพหน้าจอ ใส่ "fit": "contain")')
                if re.search(r'[\\/]', pc['image']) or not pc['image'].lower().endswith(('.png', '.jpg', '.jpeg', '.webp')): say_error(f'{n} "pic" ต้องเป็นชื่อไฟล์ภาพ (png jpg webp) ในโฟลเดอร์ ภาพ ไม่ใส่ชื่อโฟลเดอร์')
                if not os.path.isfile(os.path.join(d, 'ภาพ', pc['image'])): say_error(f'{n} ไม่พบรูป "{pc["image"]}" ในโฟลเดอร์ ภาพ')
            elif pc['type'] == 'custom':
                if not isinstance(pc.get('svg'), str) or re.search(r'[\\/]', pc['svg']) or not pc['svg'].lower().endswith('.svg'): say_error(f'{n} "pic" แบบ custom ต้องมี "svg": "ชื่อไฟล์.svg" ในโฟลเดอร์ ภาพ')
                if not os.path.isfile(os.path.join(d, 'ภาพ', pc['svg'])): say_error(f'{n} ไม่พบไฟล์ "{pc["svg"]}" ในโฟลเดอร์ ภาพ')
            if ph is not None or sc is not None: say_error(f'{n} มีภาพประกอบครึ่งบนแล้ว ใส่ "phone" หรือ "screen" ไม่ได้ (ขึ้นที่เดียวกันจะทับกัน)')

    sc = [(i, s) for i, s in enumerate(c['scenes']) if isinstance(s, dict) and s.get('screen') is not None]      # ภาพมือถือสูงถึงเหนือซับ ซับต้องบรรทัดเดียว ตัวปกติ (ผู้ใช้สั่ง 15 ธ.ค. ภาพห้ามทับตัวอักษร)
    for i, s in sc:
        if s.get('big') is not None: say_error(f'ฉาก {i + 1} มีภาพมือถือ ใช้ตัวใหญ่ ("big") ไม่ได้ ตัวใหญ่จะทับภาพมือถือ ให้ลบ "big" ออก')
        if '\n' in str(s.get('say', '')): say_error(f'ฉาก {i + 1} มีภาพมือถือ คำบรรยายต้องบรรทัดเดียว ห้ามขึ้นบรรทัดใหม่')
    ph = [(i, x.strip()) for i, s in sc for x in str(s.get('say', '')).split('|') if x.strip()]
    for (i, x), n in zip(ph, sub_lines([x for _, x in ph]) if ph else []):
        if n > 1: say_error(f'ฉาก {i + 1} มีภาพมือถือ วลี "{x.replace("*", "")}" ยาวจนซับขึ้น 2 บรรทัดและทับภาพมือถือ ให้แบ่งวลีด้วย | ให้สั้นลง')


def sub_lines(texts):
    """นับบรรทัดซับแต่ละวลีด้วยตัววัดเดียวกับตัวตัดต่อส่วนกลาง (ขนาด 92 กว้างสุด 950)"""
    p = browser().new_page(); p.goto(Path(SHARED, 'engine', 'video', 'page.html').as_uri()); p.evaluate("document.fonts.load('800 92px NST').then(() => 1)")
    try: return p.evaluate('(a) => a.map((t) => wrap(t, 92, 950, 800).length)', texts)
    finally: p.close()


def timing(d, c):
    try: t = json.load(open(os.path.join(d, '_work', 'timing.json'), encoding='utf-8'))
    except (OSError, ValueError): say_error('ยังไม่ได้แบ่งเสียงพากย์ ให้รัน voice.py ของส่วนกลางก่อน')
    if not t.get('voice') or t.get('say') != [[s['say'], s.get('read')] for s in c['scenes']] or not os.path.exists(os.path.join(d, '_work', 'voice.wav')):
        say_error('บทเปลี่ยนไปหลังแบ่งเสียงพากย์ ให้รัน voice.py ของส่วนกลางใหม่')
    st = [0] + [s['start'] for s in t['scenes'][1:]] + [t['dur']]; fr = [round(x * FPS) for x in st]
    return t, [(fr[i], fr[i + 1]) for i in range(len(c['scenes']))]


# ---------- เบลอ + ข้อความเด้ง ----------
def box(a, r, ax):
    p = [(0, 0)] * 3; p[ax] = (r + 1, r); c = np.cumsum(np.pad(a, p, mode='edge'), axis=ax, dtype=np.float32); n = a.shape[ax]
    return (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, np.arange(n), axis=ax)) / (2 * r + 1)


def soft(a, r=None):
    a = a.astype(np.float32); r = r or BLUR
    for _ in range(3): a = box(box(a, r, 0), r, 1)      # กล่องเบลอ 3 รอบ ≈ เบลอแบบนุ่ม
    return np.clip(a + .5, 0, 255).astype(np.uint8)


def back_blur(im):
    """เบลอทั้งจอแบบเร็ว: ย่อ 4 เท่า เบลอ แล้วขยายกลับ (หน้าตาใกล้เบลอเต็มจอรัศมี BACK_BLUR แต่เร็วกว่า)"""
    h, w = im.shape[0] // 4 * 4, im.shape[1] // 4 * 4; s = im[:h, :w].reshape(h // 4, 4, w // 4, 4, 3).mean((1, 3), dtype=np.float32)
    for _ in range(3): s = box(box(s, BACK_BLUR // 4, 0), BACK_BLUR // 4, 1)
    for k in (0, 1):      # ขยายกลับแบบเส้นตรงทีละแกน (เนียนกว่าขยายเป็นบล็อก)
        n = s.shape[k]; x = (np.arange(n * 4) + .5) / 4 - .5; i = np.clip(np.floor(x).astype(int), 0, n - 1); f = np.clip(x - np.floor(x), 0, 1).astype(np.float32).reshape([-1, 1, 1][:3] if k == 0 else [1, -1, 1])
        s = np.take(s, i, axis=k) * (1 - f) + np.take(s, np.minimum(i + 1, n - 1), axis=k) * f
    o = np.empty(im.shape, np.float32); o[:h, :w] = s; o[h:] = o[h - 1:h]; o[:, w:] = o[:, w - 1:w]
    return o


def boxes(hd, u):
    for (a, ba), (b, bb) in zip(hd, hd[1:]):
        if a <= u <= b:
            r = (u - a) / (b - a) if b > a else 0; return [[p + (q - p) * r for p, q in zip(x, y)] for x, y in zip(ba, bb)]
    return hd[0][1] if u < hd[0][0] else hd[-1][1]


def px(b):
    return (max(0, int((b[0] - PAD) / 100 * W)), max(0, int((b[1] - PAD) / 100 * H)), min(W, int((b[2] + PAD) / 100 * W)), min(H, int((b[3] + PAD) / 100 * H)))


def shot_png(body, w, h, tmpdir, name, scale=None):
    page = os.path.join(tmpdir, name + '.html'); out = os.path.join(tmpdir, name + '.png')
    open(page, 'w', encoding='utf-8').write('<!doctype html><meta charset="utf-8">' + body)
    p = browser().new_page(viewport={'width': w, 'height': h}); p.goto(Path(page).as_uri()); p.evaluate('document.fonts.ready.then(() => 1)'); p.screenshot(path=out, omit_background=True); p.close()
    if scale: w, h = scale
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-i', out] + (['-vf', f'scale={w}:{h}:flags=lanczos'] if scale else []) + ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 4)


TEL = 'M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.6 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.6 3.6a1 1 0 0 1-.25 1z'


def screen_img(sc, tmpdir):
    """ภาพมือถือ (ขอบดำ + เงา) หน้าจอสีโลโก้ FairDee ไม่มีนาฬิกา (กันเวลาไม่ตรงกับในคลิป) → ภาพโปร่งใสย่อแล้ว"""
    font = Path(SHARED, 'engine', 'fonts', 'NotoSansThai.ttf').as_uri(); name = html.escape((sc.get('name') or 'ลูกค้า').strip()[:30]); kind = sc.get('type', 'chat' if (sc.get('text') or '').strip() else 'plain')
    css = f'@font-face{{font-family:N;src:url({font});font-weight:100 900}}body{{margin:0;background:transparent;font-family:N}}.ph{{position:absolute;left:{SHADOW}px;top:{SHADOW}px;padding:{BEZ}px;background:#111;border-radius:78px;box-shadow:0 24px 50px rgba(10,12,40,.45),inset 0 0 0 3px #333}}.scr{{width:{SW}px;height:{SH}px;overflow:hidden;border-radius:60px;background:radial-gradient(120% 70% at 30% 20%,#4a52b8 0%,#2c317d 55%,#1d2160 100%);position:relative}}.o{{position:absolute;border-radius:50%;filter:blur(40px)}}'
    glow = '<div class=o style="width:360px;height:360px;left:-90px;top:120px;background:rgba(120,130,255,.35)"></div><div class=o style="width:300px;height:300px;left:300px;top:-120px;background:rgba(245,135,32,.25)"></div>'
    if kind == 'chat':
        body = f'''<style>{css}.c{{position:absolute;left:26px;right:26px;top:300px;background:rgba(255,255,255,.96);border-radius:30px;padding:24px;display:flex;gap:18px;box-shadow:0 10px 30px rgba(0,0,0,.25)}}.i{{width:76px;height:76px;border-radius:20px;background:#f58720;display:flex;align-items:center;justify-content:center;flex:none}}.t{{flex:1;min-width:0}}.n{{font-size:30px;font-weight:700;color:#2c317d}}.m{{font-size:27px;color:#444;line-height:1.35;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}.h{{font-size:22px;color:#999}}</style>{glow}
<div class=c><div class=i><svg width=44 height=44 viewBox="0 0 24 24"><path fill="#fff" d="M4 4h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg></div><div class=t><div class=n>{name}</div><div class=m>{html.escape(sc["text"].strip())}</div></div><div class=h>ตอนนี้</div></div>'''
    elif kind == 'call':
        body = f'''<style>{css}.a{{position:absolute;left:180px;top:250px;width:180px;height:180px;border-radius:90px;background:#f58720;display:flex;align-items:center;justify-content:center}}.s{{position:absolute;top:470px;width:100%;text-align:center;color:#fff;font-size:30px;opacity:.85}}.n{{position:absolute;top:515px;width:100%;text-align:center;color:#fff;font-size:52px;font-weight:700}}.b{{position:absolute;top:900px;width:120px;height:120px;border-radius:60px;display:flex;align-items:center;justify-content:center}}</style>{glow}
<div class=a><svg width=110 height=110 viewBox="0 0 24 24"><circle cx=12 cy=8 r=4.5 fill="#fff"/><path fill="#fff" d="M3 22c0-5 4-8 9-8s9 3 9 8z"/></svg></div><div class=s>สายเรียกเข้า</div><div class=n>{name}</div>
<div class=b style="left:70px;background:#e5484d"><svg width=62 height=62 viewBox="0 0 24 24"><path fill="#fff" transform="rotate(135 12 12)" d="{TEL}"/></svg></div><div class=b style="right:70px;background:#30a46c"><svg width=62 height=62 viewBox="0 0 24 24"><path fill="#fff" d="{TEL}"/></svg></div>'''
    else: body = f'<style>{css}</style>{glow}'
    st = body.index('</style>') + 8; body = body[:st] + '<div class=ph><div class=scr>' + body[st:] + '</div></div>'
    pw, ph = SW + 2 * BEZ + 2 * SHADOW, SH + 2 * BEZ + 2 * SHADOW; k = PHONE_W * W / (SW + 2 * BEZ)
    return shot_png(body, pw, ph, tmpdir, 'screen', (round(pw * k) // 2 * 2, round(ph * k) // 2 * 2))


def card(ph, tmpdir):
    """การ์ดข้อความเด้ง/สายเรียกเข้า → ภาพโปร่งใส 1080×400 (สีโลโก้ FairDee)"""
    font = Path(SHARED, 'engine', 'fonts', 'NotoSansThai.ttf').as_uri(); name = html.escape((ph.get('name') or 'ลูกค้า').strip()[:30])
    css = f'@font-face{{font-family:N;src:url({font});font-weight:100 900}}body{{margin:0;background:transparent;font-family:N}}'
    if ph['type'] == 'chat':
        body = f'''<style>{css}.c{{position:absolute;left:60px;top:40px;width:960px;background:#fff;border-radius:44px;box-shadow:0 18px 50px rgba(20,24,60,.35);display:flex;align-items:center;padding:34px 40px;box-sizing:border-box;gap:30px}}
.i{{width:110px;height:110px;border-radius:30px;background:#f58720;display:flex;align-items:center;justify-content:center;flex:none}}.t{{flex:1;min-width:0}}.n{{font-size:44px;font-weight:700;color:#2c317d}}.m{{font-size:40px;color:#444;margin-top:4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}.h{{font-size:32px;color:#999;align-self:flex-start}}</style>
<div class=c><div class=i><svg width=64 height=64 viewBox="0 0 24 24"><path fill="#fff" d="M4 4h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg></div><div class=t><div class=n>{name}</div><div class=m>{html.escape(ph["text"].strip())}</div></div><div class=h>ตอนนี้</div></div>'''
    else:
        tel = TEL
        body = f'''<style>{css}.c{{position:absolute;left:60px;top:40px;width:960px;background:#2c317d;border-radius:52px;box-shadow:0 18px 50px rgba(20,24,60,.4);display:flex;align-items:center;padding:40px 44px;box-sizing:border-box;gap:30px;color:#fff}}
.a{{width:120px;height:120px;border-radius:60px;background:#f58720;display:flex;align-items:center;justify-content:center;flex:none}}.t{{flex:1;min-width:0}}.s{{font-size:34px;opacity:.8}}.n{{font-size:50px;font-weight:700;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}.b{{width:104px;height:104px;border-radius:52px;display:flex;align-items:center;justify-content:center;flex:none}}</style>
<div class=c><div class=a><svg width=70 height=70 viewBox="0 0 24 24"><circle cx=12 cy=8 r=4.5 fill="#fff"/><path fill="#fff" d="M3 22c0-5 4-8 9-8s9 3 9 8z"/></svg></div><div class=t><div class=s>สายเรียกเข้า</div><div class=n>{name}</div></div>
<div class=b style="background:#e5484d"><svg width=56 height=56 viewBox="0 0 24 24"><path fill="#fff" transform="rotate(135 12 12)" d="{tel}"/></svg></div><div class=b style="background:#30a46c"><svg width=56 height=56 viewBox="0 0 24 24"><path fill="#fff" d="{tel}"/></svg></div></div>'''
    return shot_png(body, W, 400, tmpdir, 'card')


_pw = []
def browser():
    if not _pw:
        sys.path.insert(0, SHARED_SCRIPTS); import edit      # ใช้ตัวเปิด Edge/Chrome ของส่วนกลาง
        _pw.append(edit.Stage())
    return _pw[0].b


def close_browser():
    if _pw: _pw.pop().close()


def apply(im, s, u, tt, dur, blur_on, cards, i):
    """ภาพ 1 เฟรม (H×W×3) → เบลอเฉพาะจุด + การ์ดเด้ง"""
    if blur_on and s.get('hide'):
        for b in boxes(s['hide'], u):
            x0, y0, x1, y1 = px(b)
            if x1 > x0 and y1 > y0: im[y0:y1, x0:x1] = soft(im[y0:y1, x0:x1])
    sc = s.get('screen')
    if sc is not None:
        o = cards[('s', i)]; a = min(1, max(0, (tt - sc.get('at', 0)) / .2)); e = 1 - (1 - a) ** 3
        if a > 0:
            im[:] = (im * (1 - e) + back_blur(im) * e + .5).astype(np.uint8)      # คลิปด้านหลังค่อย ๆ เบลอพร้อมภาพมือถือ
            k = PHONE_W * W / (SW + 2 * BEZ); y = int(PHONE_TOP - SHADOW * k + 80 * (1 - e)); x = (W - o.shape[1]) // 2
            if sc.get('type') == 'call' and a >= 1 and tt < dur - .1: x += int(4 * math.sin(tt * 40))      # สั่นเบา ๆ ตอนสายเข้า
            y0, y1 = max(0, y), min(H, y + o.shape[0]); src = o[y0 - y:y1 - y]; al = src[..., 3:4].astype(np.float32) / 255 * a
            im[y0:y1, x:x + o.shape[1]] = (im[y0:y1, x:x + o.shape[1]] * (1 - al) + src[..., :3] * al + .5).astype(np.uint8)
    ph = s.get('phone')
    if ph:
        o = cards[i]
        if ph['type'] == 'chat':
            a = min(1, max(0, (tt - ph.get('at', .12)) / .25)); e = 1 - (1 - a) ** 3; y = int(260 - 120 * (1 - e))
        else:
            a = min(1, max(0, (tt - ph.get('at', 0)) / .2)); y = 260 + int(6 * math.sin(tt * 40)) if tt < dur - .1 else 260
        if a > 0:
            al = o[..., 3:4].astype(np.float32) / 255 * a; part = im[y:y + 400]
            im[y:y + 400] = (part * (1 - al[:part.shape[0]]) + o[:part.shape[0], :, :3] * al[:part.shape[0]] + .5).astype(np.uint8)
    return im


def need_cards(c, tmp):
    o = {i: card(s['phone'], tmp) for i, s in enumerate(c['scenes']) if s.get('phone')}
    o.update({('s', i): screen_img(s['screen'], tmp) for i, s in enumerate(c['scenes']) if s.get('screen') is not None})
    return o


def grab(f, t, size=(W, H)):
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-ss', f'{max(0, t):.3f}', '-i', f, '-an', '-vf', vf(f, size), '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    if len(r) < size[0] * size[1] * 3: return None
    return np.frombuffer(r[:size[0] * size[1] * 3], np.uint8).reshape(size[1], size[0], 3).copy()


def jpg(im, out, q=4):
    subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{im.shape[1]}x{im.shape[0]}', '-i', '-', '-q:v', str(q), out], input=im.tobytes(), check=True)


def page(body, width, out):
    """หน้าเอกสาร → ภาพ PNG (ใช้เบราว์เซอร์ตัวเดียวกับการ์ด เปิดซ้อน 2 ตัวไม่ได้)"""
    font = Path(SHARED, 'engine', 'fonts', 'NotoSansThai.ttf').as_uri(); tmp = out + '.html'
    open(tmp, 'w', encoding='utf-8').write(f'<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:NST;src:url({font});font-weight:100 900}}*{{box-sizing:border-box}}body{{margin:0;font:24px/1.5 NST,sans-serif;color:#2c317d;background:#fff}}</style>{body}')
    try:
        p = browser().new_page(viewport={'width': width, 'height': 900}); p.goto(Path(tmp).as_uri()); p.evaluate('document.fonts.ready.then(() => 1)'); p.screenshot(path=out, full_page=True); p.close()
    finally: os.remove(tmp)


# ---------- ภาพย่อให้ Claude เลือกท่อน ----------
def sheet(d, only=None):
    fs = footage(d)
    if not fs: say_error('ยังไม่มีคลิปในโฟลเดอร์ ฟุตเทจ ให้ผู้ใช้ลากคลิปมาก่อน')
    if only: fs = [find(d, only)]
    out = os.path.join(d, '_work', 'sheets'); os.makedirs(out, exist_ok=True); made = []
    for n, f in enumerate(fs, 1):
        name = os.path.basename(f); p = info(f); key = hashlib.sha1(json.dumps(key_of([f])).encode()).hexdigest()[:10]; td = os.path.join(out, key)
        if not os.path.isdir(td) or not os.listdir(td):
            os.makedirs(td, exist_ok=True); print(f'กำลังดูคลิป {name} ({p["dur"]:.0f} วิ)...', flush=True)
            subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-i', f, '-an', '-vf', vf(f, (180, 320)).replace(f'fps={FPS}', 'fps=1'), '-q:v', '5', '%04d.jpg'], cwd=td)
            if not os.listdir(td): subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-i', f, '-an', '-vf', vf(f, (180, 320)), '-frames:v', '1', '-q:v', '5', '0001.jpg'], cwd=td)      # คลิปสั้นไม่ถึง 1 วิ
        th = sorted(os.listdir(td)); per = 48
        if not th: print(f'⚠ เปิดภาพจากคลิป {name} ไม่ได้ ไฟล์อาจเสีย ข้ามคลิปนี้'); continue
        if p['dur'] < 1: print(f'⚠ คลิป {name} สั้นมาก ({p["dur"]:.1f} วิ) ใช้ได้แค่ฉากสั้นมาก')
        for k in range(0, len(th), per):
            cells = ''.join(f'<figure><img src="{Path(td, x).as_uri()}"><figcaption>{j}</figcaption></figure>' for j, x in enumerate(th[k:k + per], k))
            o = os.path.join(out, f'{name.replace(".", "_")}-{k // per + 1}.png'.replace('%', '_'))
            page(f'<style>h2{{margin:8px 12px;font-size:28px}}.g{{display:grid;grid-template-columns:repeat(8,180px);gap:6px;padding:6px}}figure{{margin:0;position:relative}}img{{width:180px;height:320px;display:block}}figcaption{{position:absolute;left:4px;top:4px;background:#2c317d;color:#fff;font-size:22px;padding:0 8px;border-radius:8px}}</style><h2>{html.escape(name)} · ยาว {p["dur"]:.1f} วิ · เลขบนภาพ = วินาที</h2><div class=g>{cells}</div>', 8 * 186 + 6, o)
            made.append(o)
    print('ภาพย่อ (เปิดดูทุกภาพก่อนเลือกท่อน):'); print('\n'.join('  ' + m for m in made))
    try:
        c = load_clip(d); t, fr = timing(d, c)
        print('\nแต่ละฉากต้องการภาพยาว:'); print('\n'.join(f'  ฉาก {i + 1}: {(b - a) / FPS:.1f} วิ  {s["say"]}' for i, ((a, b), s) in enumerate(zip(fr, c['scenes']))))
    except SystemExit: print('\n(ยังไม่รู้ความยาวแต่ละฉาก ต้องรัน voice.py ก่อน)')


def look(d, name, ts):
    f = find(d, name); cells = []
    with __import__('tempfile').TemporaryDirectory() as tmp:
        for k, t in enumerate(ts):
            im = grab(f, t, (540, 960))
            if im is None: say_error(f'วินาที {t} เกินความยาวคลิป {name} ({info(f)["dur"]:.1f} วิ)')
            o = os.path.join(tmp, f'{k}.jpg'); jpg(im, o, 2); cells.append((t, Path(o).as_uri()))
        lines = ''.join(f'<div class=v style="left:{p * 5.4}px"><b>{p}</b></div><div class=h style="top:{p * 9.6}px"><b>{p}</b></div>' for p in range(10, 100, 10))
        out = os.path.join(d, '_work', 'look.png'); os.makedirs(os.path.dirname(out), exist_ok=True)
        page('<style>.w{display:flex;gap:16px;padding:12px;flex-wrap:wrap}.f{position:relative;width:540px;height:960px}.f img{width:540px;height:960px;display:block}.v,.h{position:absolute;background:rgba(255,40,40,.55)}.v{top:0;bottom:0;width:1px}.h{left:0;right:0;height:1px}.v b,.h b{position:absolute;font-size:16px;color:#fff;background:#e5484d;padding:0 3px}.v b{top:0}.h b{left:0}p{margin:4px 0;font-size:22px}</style><div class=w>'
             + ''.join(f'<div><p>{html.escape(name)} วินาที {t}</p><div class=f><img src="{u}">{lines}</div></div>' for t, u in cells) + '</div><p style="padding:0 12px">เส้นแดง = % ของจอ (ซ้าย→ขวา, บน→ล่าง) ใช้กำหนดกล่องเบลอ [ซ้าย, บน, ขวา, ล่าง]</p>', min(4, len(ts)) * 556 + 24, out)
    print(out)


def check(d):
    c = load_clip(d); check_clip(d, c); t, fr = timing(d, c); rows = []; out = []
    blur_on = c.get('blur') is not False
    with __import__('tempfile').TemporaryDirectory() as tmp:
        cards = need_cards(c, tmp)
        for i, (s, (a, b)) in enumerate(zip(c['scenes'], fr)):
            sh = s.get('shot'); dur = (b - a) / FPS; imgs = []
            if sh:
                f = find(d, sh['file'])
                for u in (0, .5, 1):
                    tt = u * max(0, dur - 1 / FPS); im = grab(f, sh['at'] + tt, (W, H))
                    if im is None: imgs.append(''); continue
                    im = apply(im, s, u, tt, dur, blur_on, cards, i); im = im[::2, ::2].copy(); o = os.path.join(tmp, f'{i}_{u}.jpg'); jpg(im, o); rs = ''
                    for bx in (boxes(s['hide'], u) if s.get('hide') else []):
                        x0, y0, x1, y1 = px(bx); rs += f'<i style="left:{x0 / 2}px;top:{y0 / 2}px;width:{(x1 - x0) / 2}px;height:{(y1 - y0) / 2}px"></i>'
                    imgs.append(f'<div class=f><img src="{Path(o).as_uri()}">{rs}</div>')
                end = sh['at'] + dur; long = info(f)['dur']; src = f'{html.escape(sh["file"])} วินาที {sh["at"]:.1f}–{end:.1f}' + (f' <em>เกินความยาวคลิป ({long:.1f} วิ)</em>' if end > long + .05 else '')
            else: src = '<em>ยังไม่ได้เลือกภาพ</em>'
            tags = (' · เบลอ ' + ('<em>ปิดอยู่</em>' if not blur_on else str(len(s['hide'][0][1])) + ' จุด') if s.get('hide') else '') + (f' · {"ข้อความเด้ง" if s["phone"]["type"] == "chat" else "สายเรียกเข้า"}' if s.get('phone') else '') + (f' · ภาพมือถือขึ้นวินาที {s["screen"].get("at", 0)}' if s.get('screen') is not None else '') + ''.join(f' <em>{w} ขึ้นวินาที {s[k].get("at", 0)} เกินความยาวฉาก</em>' for k, w in (('phone', 'การ์ดเด้ง'), ('screen', 'ภาพมือถือ')) if isinstance(s.get(k), dict) and s[k].get('at', 0) > dur - .3)
            rows.append(f'<section><h3>ฉาก {i + 1} · {dur:.1f} วิ · {src}{tags}</h3><p>{html.escape(s["say"])}</p><div class=r>{"".join(imgs)}</div></section>')
        css = '<style>section{padding:10px 14px;border-bottom:2px solid #eee}h3{margin:0;font-size:24px}p{margin:2px 0 8px;font-size:22px;color:#555}em{color:#e5484d;font-style:normal}.r{display:flex;gap:10px}.f{position:relative;width:540px;height:960px;background:#ddd}.f img{width:540px;height:960px;display:block}.f i{position:absolute;outline:3px dashed #e5484d}</style>'
        for k in range(0, len(rows), 3):
            o = os.path.join(d, '_work', f'check-{k // 3 + 1}.png'); page(css + ''.join(rows[k:k + 3]), 3 * 550 + 40, o); out.append(o)
    close_browser()
    for f in glob.glob(os.path.join(glob.escape(os.path.join(d, '_work')), 'check-*.png')):
        if f not in out: os.remove(f)
    print('ภาพตรวจทุกฉาก (กรอบแดงประ = จุดเบลอ):'); print('\n'.join('  ' + o for o in out))
    if c.get('blur') not in (True, False): print('\n⚠ ยังไม่ได้ถามผู้ใช้ว่าจะเบลอไหม ต้องถามทุกครั้งก่อนทำแผน')


# ---------- ประกอบคลิป ----------
def stamp(d, c, t):
    k = [VERSION, hashlib.sha1(open(__file__, 'rb').read()).hexdigest(), [{x: s.get(x) for x in OWN_KEYS.split()} for s in c['scenes']], c.get('blur'), t['key'], t['dur'], [s['start'] for s in t['scenes']], key_of(footage(d))]
    return hashlib.sha1(json.dumps(k, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def edit_dir(d): return os.path.join(d, '_work', 'edit')


def build(d, c, t, fr):
    e = edit_dir(d); raw = os.path.join(e, 'คลิปดิบ'); os.makedirs(raw, exist_ok=True); out = os.path.join(raw, 'รวม.mp4'); sf = os.path.join(d, '_work', 'build.json'); k = stamp(d, c, t)
    try:
        if json.load(open(sf, encoding='utf-8'))['stamp'] == k and os.path.exists(out): return
    except (OSError, ValueError, KeyError): pass
    for i, (s, (a, b)) in enumerate(zip(c['scenes'], fr)):
        f = find(d, s['shot']['file']); end = s['shot']['at'] + (b - a) / FPS; long = info(f)['dur']
        if end > long + .05: say_error(f'ฉาก {i + 1} ต้องใช้ภาพถึงวินาที {end:.1f} แต่คลิป {s["shot"]["file"]} ยาวแค่ {long:.1f} วิ ให้เลื่อนวินาทีเริ่มหรือเลือกคลิปอื่น')
        for key, w in (('phone', 'การ์ดเด้ง'), ('screen', 'ภาพมือถือ')):
            if isinstance(s.get(key), dict) and s[key].get('at', 0) > (b - a) / FPS - .3: say_error(f'ฉาก {i + 1} {w} ขึ้นวินาที {s[key].get("at", 0)} แต่ฉากยาวแค่ {(b - a) / FPS:.1f} วิ จะมองไม่เห็น ให้ลด "at"')
    blur_on = c['blur'] is True; vid = os.path.join(e, 'ภาพ.mp4'); n = fr[-1][1]; done = 0
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        cards = need_cards(c, tmp); close_browser()
        wr = subprocess.Popen([FF, '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '17', '-preset', 'fast', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', vid], stdin=subprocess.PIPE)
        for i, (s, (a, b)) in enumerate(zip(c['scenes'], fr)):
            f = find(d, s['shot']['file']); m = b - a; dur = m / FPS; last = None
            rd = subprocess.Popen([FF, '-nostdin', '-v', 'error', '-ss', f'{s["shot"]["at"]:.3f}', '-i', f, '-t', f'{dur + .5:.3f}', '-an', '-vf', vf(f), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            for j in range(m):
                x = rd.stdout.read(W * H * 3)
                if len(x) == W * H * 3: last = np.frombuffer(x, np.uint8).reshape(H, W, 3).copy()
                elif last is None: say_error(f'อ่านภาพจากคลิป {s["shot"]["file"]} ไม่ได้')
                im = apply(last.copy(), s, j / max(1, m - 1), j / FPS, dur, blur_on, cards, i); wr.stdin.write(im.tobytes())
            rd.stdout.close(); rd.wait(); done += m
            if (i + 1) % 4 == 0 or i == len(fr) - 1: print(f'ประกอบภาพ {done * 100 // n}%', flush=True)
        wr.stdin.close()
        if wr.wait(): say_error('รวมภาพไม่สำเร็จ')
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-i', vid, '-i', os.path.join(d, '_work', 'voice.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-t', f'{n / FPS:.3f}', out], capture_output=True)
    if r.returncode: say_error('ใส่เสียงพากย์ไม่สำเร็จ: ' + r.stderr.decode('utf-8', 'replace')[-300:])
    os.remove(vid); json.dump({'stamp': k}, open(sf, 'w', encoding='utf-8'))


def edit_clip(d, c):
    """บทของ Skill นี้ → บทของตัวตัดต่อส่วนกลาง (ซับ เสียงประกอบ โลโก้ ฉากจบ)"""
    o = {'title': c['title'], 'face': FACE, 'hook': c.get('hook', False), 'scenes': [{k: s[k] for k in TALK_KEYS.split() if k in s} for s in c['scenes']]}
    for k in ('end', 'light', 'sfx_volume'):
        if k in c: o[k] = c[k]
    im, src = os.path.join(edit_dir(d), 'ภาพ'), os.path.join(d, 'ภาพ')      # ภาพประกอบ (pic) ส่งให้ตัวตัดต่อส่วนกลาง
    shutil.rmtree(im, ignore_errors=True)
    if os.path.isdir(src): shutil.copytree(src, im)
    p = os.path.join(edit_dir(d), 'clip.json'); s = json.dumps(o, ensure_ascii=False, indent=1)
    if not os.path.exists(p) or open(p, encoding='utf-8').read() != s: open(p, 'w', encoding='utf-8').write(s)


def run_edit(d, mode):
    r = subprocess.run([sys.executable, os.path.join(SHARED_SCRIPTS, 'edit.py'), edit_dir(d), mode], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(r.stdout.replace(edit_dir(d), d).rstrip())
    if r.returncode: sys.exit(r.returncode)


def plan(d):
    c = load_clip(d); check_clip(d, c, True); close_browser(); t, fr = timing(d, c); build(d, c, t, fr); edit_clip(d, c); run_edit(d, 'plan')
    shutil.copyfile(os.path.join(edit_dir(d), 'แผนตัดต่อ.png'), os.path.join(d, 'แผนตัดต่อ.png')); print('\nแผนตัดต่อ: ' + os.path.join(d, 'แผนตัดต่อ.png'))


def video(d):
    c = load_clip(d); check_clip(d, c, True); close_browser(); t, fr = timing(d, c)
    try: ok = json.load(open(os.path.join(d, '_work', 'build.json'), encoding='utf-8'))['stamp'] == stamp(d, c, t)
    except (OSError, ValueError, KeyError): ok = False
    if not ok: say_error('ภาพหรือเสียงเปลี่ยนไปหลังทำแผน ให้รัน plan แล้วส่งภาพแผนให้ผู้ใช้ตกลงก่อน')
    edit_clip(d, c); od = os.path.join(edit_dir(d), 'วิดีโอ'); shutil.rmtree(od, ignore_errors=True); run_edit(d, 'video')
    got = glob.glob(os.path.join(glob.escape(od), '*.mp4'))
    if not got: say_error('ทำวิดีโอไม่สำเร็จ')
    dst = os.path.join(d, 'วิดีโอ'); os.makedirs(dst, exist_ok=True); stem = os.path.splitext(os.path.basename(got[0]))[0]; to = os.path.join(dst, stem + '.mp4'); i = 2
    while os.path.exists(to): to = os.path.join(dst, f'{stem} ({i}).mp4'); i += 1
    shutil.move(got[0], to); print('\nวิดีโออยู่ที่: ' + to)


def main():
    d = clip_dir(); mode = sys.argv[2] if len(sys.argv) > 2 else ''
    if mode == 'sheet': sheet(d, sys.argv[3] if len(sys.argv) > 3 else None)
    elif mode == 'look':
        if len(sys.argv) < 5: say_error('look ต้องบอกชื่อคลิปและวินาที เช่น look IMG_01.mp4 3 5.5')
        try: ts = [max(0.0, float(x)) for x in sys.argv[4:]]
        except ValueError: say_error('วินาทีต้องเป็นตัวเลข')
        look(d, sys.argv[3], ts[:8])
    elif mode == 'check': check(d)
    elif mode == 'plan': plan(d)
    elif mode == 'video': video(d)
    else: say_error('คำสั่งต้องเป็น sheet, look, check, plan หรือ video')


if __name__ == '__main__':
    try: main()
    finally: close_browser()
