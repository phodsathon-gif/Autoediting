"""ตัวการ์ตูน (Skill 4) ใช้ร่วมกันทุก Skill
รูปอยู่ที่โฟลเดอร์กลาง Desktop\\คลิปประกัน\\ตัวการ์ตูน (รูปพื้นใส 1 รูป = 1 ท่า) + ไฟล์ ตั้งค่า.json (จุดตา ปาก แขน ของแต่ละท่า)
python avatar.py list                         รายชื่อท่า + ใช้ตอนไหน (ใช้เลือกท่าใส่ clip.json)
python avatar.py setup                        ตั้งค่ารูปใหม่/รูปที่เปลี่ยน + ภาพตรวจหน้า (จุดเขียว = ตา, แดง = มุมปาก)
python avatar.py fix "<ท่า>" eyeL=x,y ...     แก้จุดเอง (ค่า 0–1 ของความกว้าง/สูงรูป) · noblink / blink · full / half
python avatar.py use "<ท่า>" "<ใช้ตอน>"        เขียนว่าท่านี้เหมาะกับตอนไหน
ใน clip.json ทุก Skill: ฉากไหนมีตัวการ์ตูนใส่ "avatar": {"pose": "<ท่า>", "where": "right", "size": "m"} (ดู SKILL.md ของแต่ละ Skill)"""
import sys, os, json, hashlib, base64, ctypes, tempfile
from pathlib import Path
import numpy as np
from common import ROOT, HOME, say_error

POINTS = ('eyeL', 'eyeR', 'mouthL', 'mouthR', 'neck', 'shL', 'shR', 'elL', 'elR', 'wrL', 'wrR', 'hip', 'ftL', 'ftR')
WHERE = {'left': 27, 'center': 50, 'right': 73}
SIZE = {'s': 440, 'm': 620, 'l': 820}
EXT = ('.png', '.webp')
RATE = 50      # ความดังเสียงทุก 20 ms (ต้องตรงกับ AvatarRT.RATE)


def desktop():
    b = ctypes.create_unicode_buffer(300)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, b) == 0 and os.path.isdir(b.value): return b.value
    return os.path.expanduser('~')


def folder():
    return os.environ.get('INSURANCE_VIDEO_AVATARS') or os.path.join(os.environ.get('INSURANCE_VIDEO_CLIPS') or os.path.join(desktop(), 'คลิปประกัน'), 'ตัวการ์ตูน')


def settings_path(): return os.path.join(folder(), 'ตั้งค่า.json')


def load():
    p = settings_path()
    if not os.path.exists(p): return {'v': 1, 'poses': {}}
    try: s = json.load(open(p, encoding='utf-8-sig'))
    except (ValueError, UnicodeDecodeError): say_error('ไฟล์ ตั้งค่า.json ในโฟลเดอร์ตัวการ์ตูนเสีย ให้ Claude รัน avatar.py setup ใหม่')
    s.setdefault('poses', {}); return s


def save(s):
    s['คำอธิบาย'] = 'ไฟล์ตั้งค่าตัวการ์ตูน (Claude ใช้) ห้ามลบ · ใส่รูปพื้นใสใหม่ในโฟลเดอร์นี้ได้เลย แล้วบอก Claude ให้ตั้งค่า'
    json.dump(s, open(settings_path(), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def pictures():
    d = folder()
    if not os.path.isdir(d): return []
    return sorted(f for f in os.listdir(d) if f.lower().endswith(EXT) and os.path.isfile(os.path.join(d, f)))


def pose_name(f): return os.path.splitext(f)[0]


def md5(f): return hashlib.md5(open(f, 'rb').read()).hexdigest()


def data_uri(f): return 'data:image/' + ('webp' if f.lower().endswith('.webp') else 'png') + ';base64,' + base64.b64encode(open(f, 'rb').read()).decode()


def find(s, name):
    """ชื่อท่า (ไม่ต้องมี .png) → ชื่อไฟล์ใน ตั้งค่า.json"""
    for f in s['poses']:
        if f == name or pose_name(f) == name: return f
    return None


# ---------- เปิดเบราว์เซอร์ (Edge มีมากับ Windows) ----------
class Page:
    def __init__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start(); self.b = None; err = None
        for ch in ('msedge', 'chrome'):
            try: self.b = self.pw.chromium.launch(channel=ch, headless=True, args=['--force-color-profile=srgb', '--allow-file-access-from-files', '--enable-unsafe-swiftshader']); break
            except Exception as e: err = e
        if not self.b: self.pw.stop(); say_error(f'เปิด Microsoft Edge หรือ Google Chrome ไม่ได้: {str(err)[:200]}')
        self.p = self.b.new_page(viewport={'width': 1440, 'height': 900}); self.p.goto(Path(ROOT, 'engine', 'avatar', 'setup.html').as_uri())

    def close(self): self.b.close(); self.pw.stop()


def make_sheet(pg, s, names, out):
    items = [{'url': data_uri(os.path.join(folder(), f)), 'name': pose_name(f), 'joints': s['poses'][f]['rig']['joints']} for f in names]
    pg.p.evaluate('(x) => sheet(x)', items); pg.p.locator('#sheet').screenshot(path=out)


# ---------- คำสั่ง ----------
def cmd_list():
    s = load(); fs = pictures()
    if not fs: print(f'ยังไม่มีรูปตัวการ์ตูน ให้ผู้ใช้วางรูปพื้นใส (PNG) ในโฟลเดอร์:\n{folder()}'); return
    todo = [f for f in fs if f not in s['poses'] or s['poses'][f].get('sum') != md5(os.path.join(folder(), f))]
    print(f'โฟลเดอร์ตัวการ์ตูน: {folder()}')
    for f in fs:
        if f in todo: print(f'  ⚠ {pose_name(f)} — ยังไม่ได้ตั้งค่า ให้รัน setup'); continue
        p = s['poses'][f]; r = p['rig']; arm = 'โบกมือ' if 'wave' in r['arms'].values() else 'มือแกว่ง' if 'sway' in r['arms'].values() else 'มือนิ่ง'
        print(f'  {pose_name(f)} — {"เต็มตัว" if p.get("full_body") else "ครึ่งตัว"} · {arm} · ใช้ตอน: {p.get("use") or "(ยังไม่ได้เขียน)"}')


def cmd_setup():
    d = folder(); os.makedirs(d, exist_ok=True); s = load(); fs = pictures()
    if not fs: print(f'ยังไม่มีรูปตัวการ์ตูน ให้ผู้ใช้วางรูปพื้นใส (PNG) ในโฟลเดอร์:\n{d}'); return
    gone = [f for f in s['poses'] if f not in fs]
    for f in gone: del s['poses'][f]
    for f in fs:      # ค่าที่ตั้งไว้ก่อนมีลายนิ้วมือรูป (ชุดแรกตั้งมือแล้ว) = เชื่อค่าเดิม ไม่เดาทับ
        if f in s['poses'] and 'sum' not in s['poses'][f]: s['poses'][f]['sum'] = md5(os.path.join(d, f))
    new = [f for f in fs if f not in s['poses'] or s['poses'][f].get('sum') != md5(os.path.join(d, f))]
    names = [pose_name(f) for f in fs]; dup = [f for f in fs if names.count(pose_name(f)) > 1]
    new = [f for f in new if f not in dup]
    pg = Page(); bad = []; broken = []
    try:
        for f in new:
            try: g = pg.p.evaluate('(u) => guessOne(u)', data_uri(os.path.join(d, f)))
            except Exception: broken.append(f); s['poses'].pop(f, None); continue
            if g.get('error') == 'no-alpha': bad.append(f); s['poses'].pop(f, None); continue
            s['poses'][f] = {'use': '', 'full_body': not g['half'], 'sum': md5(os.path.join(d, f)),
                             'rig': {'v': 1, 'joints': g['joints'], 'mouth': g['mouth'], 'rest': 0.6, 'arms': {'L': 'none', 'R': 'none'}, 'motion': {'blink': True}, 'amp': 3}}
            if not g['mouthFound']: print(f'  ⚠ {pose_name(f)}: หาปากไม่เจอ ต้องดูภาพตรวจแล้วแก้จุดปากเอง')
        save(s)
        show = [f for f in new if f in s['poses']] or [f for f in fs if f in s['poses']]
        out = os.path.join(HOME, 'ตรวจตัวการ์ตูน.png'); os.makedirs(HOME, exist_ok=True)
        if show: make_sheet(pg, s, show, out)
    finally: pg.close()
    for f in gone: print(f'  ลบค่าของ {pose_name(f)} (ไม่มีรูปแล้ว)')
    for f in dup: print(f'  ✗ {f}: มีรูปชื่อท่าเดียวกันสองไฟล์ ให้ผู้ใช้ลบหรือเปลี่ยนชื่อไฟล์หนึ่ง (ระหว่างนี้ใช้ค่าเดิม)')
    for f in broken: print(f'  ✗ {pose_name(f)}: เปิดรูปนี้ไม่ได้ (ไฟล์เสีย) ให้ผู้ใช้บันทึกรูปใหม่')
    for f in bad: print(f'  ✗ {pose_name(f)}: รูปนี้มีพื้นหลัง ต้องเป็นรูปพื้นใส (PNG) ให้ผู้ใช้สั่ง AI ทำพื้นหลังโปร่งใส หรือลบพื้นหลังก่อน')
    done = [f for f in new if f in s['poses']]
    print(f'ตั้งค่ารูปใหม่ {len(done)} รูป' if done else 'ไม่มีรูปใหม่ที่ตั้งค่าได้' if new else 'ไม่มีรูปใหม่ ทุกท่าตั้งค่าแล้ว')
    if show:
        print(f'ภาพตรวจหน้า (ต้องเปิดดูเองทุกครั้ง: จุดเขียวต้องอยู่กลางตาดำ จุดแดงต้องอยู่มุมปากซ้าย/ขวา ถ้าผิดให้แก้ด้วย fix):\n{out}')
        if done: print('ท่าใหม่ยังไม่มีคำว่า "ใช้ตอน" ให้ดูรูปแล้วเขียนด้วยคำสั่ง use · รูปที่หลับตาอยู่แล้วให้ fix "<ท่า>" noblink')


def cmd_fix(name, args):
    s = load(); f = find(s, name)
    if not f: say_error(f'ไม่มีท่าชื่อ "{name}" ดูชื่อด้วย avatar.py list')
    p = s['poses'][f]; r = p['rig']
    for a in args:
        if a == 'noblink': r['motion']['blink'] = False
        elif a == 'blink': r['motion']['blink'] = True
        elif a in ('full', 'half'): p['full_body'] = a == 'full'
        elif '=' in a and a.split('=')[0] in POINTS:
            k, v = a.split('=', 1)
            try: x, y = [float(q) for q in v.split(',')]
            except ValueError: say_error(f'"{a}" ต้องเป็นแบบ {k}=0.42,0.45')
            if not (0 <= x <= 1 and 0 <= y <= 1): say_error(f'"{a}" ค่าต้องอยู่ระหว่าง 0 ถึง 1')
            r['joints'][k] = [round(x, 4), round(y, 4)]
        else: say_error(f'ไม่รู้จัก "{a}" ใช้ได้: {", ".join(POINTS)} (เช่น eyeL=0.42,0.45), noblink, blink, full, half')
    save(s); pg = Page()
    try: out = os.path.join(HOME, 'ตรวจตัวการ์ตูน.png'); make_sheet(pg, s, [f], out)
    finally: pg.close()
    print(f'แก้ {pose_name(f)} แล้ว ภาพตรวจใหม่:\n{out}')


def cmd_use(name, text):
    s = load(); f = find(s, name)
    if not f: say_error(f'ไม่มีท่าชื่อ "{name}" ดูชื่อด้วย avatar.py list')
    s['poses'][f]['use'] = text.strip(); save(s); print(f'{pose_name(f)}: ใช้ตอน {text.strip()}')


# ---------- ใช้ใน Skill 1–3 ----------
def check_scene(v, where):
    """ช่อง "avatar" ของฉาก → ค่าที่ใช้วาด หรือ None · ผิด = say_error พร้อมวิธีแก้"""
    if v is None or v is False: return None
    if isinstance(v, str): v = {'pose': v}
    if not isinstance(v, dict): say_error(f'{where} "avatar" ต้องเป็น {{"pose": "<ท่า>", "where": "right", "size": "m"}} หรือชื่อท่า')
    x = sorted(set(v) - {'pose', 'where', 'size', 'flip', 'talk', 'enter'})
    if x: say_error(f'{where} "avatar" มีช่องที่ไม่รู้จัก: {", ".join(x)} (ใช้ได้: pose where size flip talk enter)')
    s = load(); f = find(s, str(v.get('pose', '')))
    if not f:
        names = ', '.join(pose_name(k) for k in s['poses']) or 'ยังไม่มี (ให้รัน avatar.py setup)'
        say_error(f'{where} ไม่มีท่าตัวการ์ตูนชื่อ "{v.get("pose")}" ท่าที่มี: {names}')
    pf = os.path.join(folder(), f)
    if not os.path.exists(pf) or s['poses'][f].get('sum') != md5(pf):
        say_error(f'{where} รูปท่า "{pose_name(f)}" ถูกเปลี่ยนหรือหายไป ให้รัน avatar.py setup แล้วตรวจภาพหน้าก่อน')
    w = v.get('where', 'right')
    if isinstance(w, bool) or not ((isinstance(w, str) and w in WHERE) or (isinstance(w, (int, float)) and 10 <= w <= 90)): say_error(f'{where} "where" ใช้ได้: left, center, right หรือตัวเลข 10–90 (กึ่งกลางตัวเป็น % ของความกว้างจอ)')
    z = v.get('size', 'm')
    if not isinstance(z, str) or z not in SIZE: say_error(f'{where} "size" ใช้ได้: s (เล็ก), m (กลาง), l (ใหญ่)')
    for k in ('flip', 'talk'):
        if k in v and type(v[k]) is not bool: say_error(f'{where} "{k}" ต้องเป็น true หรือ false ไม่ใส่เครื่องหมายคำพูด')
    e = v.get('enter', 'fade')
    if not isinstance(e, str) or e not in ('fade', 'walk'): say_error(f'{where} "enter" ใช้ได้: fade (จางเข้า), walk (เดินเข้าจากขอบจอ)')
    if e == 'walk' and s['poses'][f].get('full_body'): say_error(f'{where} ท่า "{pose_name(f)}" เป็นรูปเต็มตัว เดินเข้าไม่ได้ (จะเห็นขาไม่ก้าว) ให้ใช้ท่าครึ่งตัว หรือ "enter": "fade"')
    return {'pose': f, 'x': WHERE.get(w, w), 'w': SIZE[z], 'flip': bool(v.get('flip', False)), 'talk': bool(v.get('talk', True)), 'enter': e}


def envelope(y, sr):
    """เสียง (float) → ความดัง 0–1 ทุก 20 ms แบบเดียวกับ AvatarRT.envelope"""
    y = np.asarray(y, np.float64).reshape(-1)
    if not len(y): return []
    hop = max(1, round(sr / RATE)); n = -(-len(y) // hop); c = np.concatenate([[0.0], np.cumsum(y * y)])
    i = np.arange(n); a = np.clip(i * hop - hop // 2, 0, len(y)); b = np.clip(i * hop + hop + hop // 2, 0, len(y))
    rms = np.sqrt(np.maximum(0, (c[b] - c[a])) / np.maximum(1, b - a)); s = np.sort(rms)
    q = lambda p: s[min(len(s) - 1, int(p * len(s)))]
    lo = max(0.004, q(0.2) * 1.3); hi = max(lo * 2, q(0.95))
    return [round(float(v), 2) for v in np.clip((rms - lo) / (hi - lo), 0, 1)]


def payload(avs, voice=None, sr=48000):
    """ค่าของทุกฉาก (จาก check_scene) + เสียงพากย์บนเส้นเวลาคลิปใหม่ → ข้อมูลให้หน้าเว็บวาด (None = ไม่มีตัวการ์ตูน)"""
    if not any(avs): return None
    s = load(); used = sorted({v['pose'] for v in avs if v})
    poses = {f: {'url': data_uri(os.path.join(folder(), f)), 'rig': s['poses'][f]['rig'], 'full': bool(s['poses'][f].get('full_body'))} for f in used}
    return {'poses': poses, 'scenes': avs, 'env': envelope(voice, sr) if voice is not None else []}


def fingerprint(p):
    """ท่าที่ใช้ + ค่าตั้ง (รูปหรือจุดเปลี่ยน = ต้องดูแผนใหม่)"""
    if not p: return None
    s = load(); return [p['scenes'], {f: [s['poses'][f].get('sum'), s['poses'][f].get('full_body'), s['poses'][f]['rig']] for f in p['poses']}]


def describe(v):
    """ข้อความสั้นในแผนตัดต่อ"""
    if not v: return ''
    side = {27: 'ซ้าย', 50: 'กลาง', 73: 'ขวา'}.get(v['x'], f'{v["x"]}%')
    return f'{pose_name(v["pose"])} · {side} · {dict(zip(SIZE.values(), ("เล็ก", "กลาง", "ใหญ่")))[v["w"]]}' + (' · เดินเข้า' if v['enter'] == 'walk' else '') + (' · หันกลับด้าน' if v['flip'] else '') + ('' if v['talk'] else ' · ไม่ขยับปาก')


def main():
    m = sys.argv[1] if len(sys.argv) > 1 else ''
    if m == 'list': cmd_list()
    elif m == 'setup': cmd_setup()
    elif m == 'fix' and len(sys.argv) > 3: cmd_fix(sys.argv[2], sys.argv[3:])
    elif m == 'use' and len(sys.argv) > 3: cmd_use(sys.argv[2], ' '.join(sys.argv[3:]))
    else: say_error('คำสั่งต้องเป็น list, setup, fix "<ท่า>" ..., use "<ท่า>" "<ใช้ตอน>"')


if __name__ == '__main__': main()
