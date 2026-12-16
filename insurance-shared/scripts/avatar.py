"""คลังตัวการ์ตูน (Skill 4) ใช้ร่วมกันทุก Skill · มีได้หลายตัว อยู่ในเครื่องผู้ใช้เท่านั้น (ไม่ขึ้น repo)
คลัง (ตัวที่เสร็จแล้ว ใช้ในคลิปได้): Desktop\\คลิปประกัน\\ตัวการ์ตูน\\<ชื่อตัว>\\  (รูปพื้นใส 1 รูป = 1 ท่า + ตั้งค่า.json)
กำลังทำ (ยังใช้ในคลิปไม่ได้):      Desktop\\คลิปประกัน\\ตัวการ์ตูนกำลังทำ\\<ชื่อตัว>\\
python avatar.py list                          ตัวการ์ตูนทั้งหมด (คลัง + กำลังทำ)
python avatar.py list "<ตัว>"                   ท่าของตัวนั้น + ใช้ตอนไหน (ใช้เลือกท่าใส่ clip.json)
python avatar.py new "<ตัว>"                    เริ่มตัวใหม่ (สร้างโฟลเดอร์กำลังทำ ให้ผู้ใช้วางรูป)
python avatar.py setup "<ตัว>"                  ตั้งค่ารูปใหม่/รูปที่เปลี่ยน + ภาพตรวจหน้า (จุดเขียว = ตา, แดง = มุมปาก)
python avatar.py fix "<ตัว>" "<ท่า>" eyeL=x,y …  แก้จุดเอง (ค่า 0–1 ของความกว้าง/สูงรูป) · noblink / blink · full / half
python avatar.py use "<ตัว>" "<ท่า>" "<ใช้ตอน>"   เขียนว่าท่านี้เหมาะกับตอนไหน
python avatar.py about "<ตัว>" "<คำอธิบาย>"      ตัวนี้คือใคร เหมาะกับคลิปแบบไหน
python avatar.py save "<ตัว>"                   ตรวจครบแล้วย้ายเข้าคลัง (จากนี้ Skill 1–3 ใช้ได้)
python avatar.py page                          หน้าดูตัวการ์ตูนทุกตัวทุกท่าแบบขยับได้ (ดูตัวการ์ตูน.html ในโฟลเดอร์คลัง)
ใน clip.json ทุก Skill: "avatar": {"who": "<ตัว>", "pose": "<ท่า>", "where": "right", "size": "m"} (มีตัวเดียวในคลัง ไม่ต้องใส่ who)"""
import sys, os, json, hashlib, base64, ctypes, tempfile, shutil, html
from pathlib import Path
import numpy as np
from common import ROOT, HOME, say_error

POINTS = ('eyeL', 'eyeR', 'mouthL', 'mouthR', 'neck', 'shL', 'shR', 'elL', 'elR', 'wrL', 'wrR', 'hip', 'ftL', 'ftR')
WHERE = {'left': 27, 'center': 50, 'right': 73}
SIZE = {'s': 440, 'm': 620, 'l': 820}
EXT = ('.png', '.webp', '.jpg', '.jpeg')   # jpg/รูปมีฉากหลังสีเรียบ: setup ตัดฉากหลังให้แล้วเก็บเป็น png
ORIG = 'รูปเดิมก่อนตัดฉากหลัง'
RATE = 50      # ความดังเสียงทุก 20 ms (ต้องตรงกับ AvatarRT.RATE)
SET = 'ตั้งค่า.json'; OLD = 'ตัวหลัก'      # คลังแบบเดิม (มีตัวเดียว รูปอยู่ในโฟลเดอร์คลังตรง ๆ) ย้ายเข้าโฟลเดอร์ชื่อนี้
BADCH = set('\\/:*?"<>|')


def desktop():
    b = ctypes.create_unicode_buffer(300)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, b) == 0 and os.path.isdir(b.value): return b.value
    return os.path.expanduser('~')


def library():
    return os.environ.get('INSURANCE_VIDEO_AVATARS') or os.path.join(os.environ.get('INSURANCE_VIDEO_CLIPS') or os.path.join(desktop(), 'คลิปประกัน'), 'ตัวการ์ตูน')


def drafts():
    return os.environ.get('INSURANCE_VIDEO_AVATAR_DRAFTS') or os.path.join(os.path.dirname(os.path.abspath(library())), 'ตัวการ์ตูนกำลังทำ')


def pictures(d):
    if not os.path.isdir(d): return []
    return sorted(f for f in os.listdir(d) if f.lower().endswith(EXT) and os.path.isfile(os.path.join(d, f)))


def migrate():
    """คลังแบบเดิม (รูปท่าวางตรง ๆ ในโฟลเดอร์คลัง) → ย้ายเข้า ตัวการ์ตูน\\ตัวหลัก ครั้งเดียว ค่าที่ตั้งไว้ใช้ต่อได้"""
    L = library(); fs = pictures(L) + ([SET] if os.path.isfile(os.path.join(L, SET)) else [])
    if not fs: return
    d = os.path.join(L, OLD)
    if os.path.exists(d) and os.listdir(d): say_error(f'โฟลเดอร์ตัวการ์ตูนมีรูปวางนอกโฟลเดอร์ตัว และมีโฟลเดอร์ "{OLD}" อยู่แล้ว ให้ผู้ใช้ย้ายรูปในโฟลเดอร์ {L} เข้าโฟลเดอร์ของตัวนั้นเอง')
    os.makedirs(d, exist_ok=True)
    for f in fs: os.replace(os.path.join(L, f), os.path.join(d, f))
    print(f'ย้ายตัวการ์ตูนเดิม ({len(fs)} ไฟล์) เข้าคลังชื่อ "{OLD}" แล้ว เปลี่ยนชื่อได้ด้วยการเปลี่ยนชื่อโฟลเดอร์ {d}')


def characters(where=None):
    """ชื่อตัวการ์ตูนในคลัง (where=None) หรือในโฟลเดอร์กำลังทำ (where='draft')"""
    if where is None: migrate()
    d = drafts() if where == 'draft' else library()
    if not os.path.isdir(d): return []
    return sorted(n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n)) and not n.startswith(('.', '_')))


def same(name, names):
    """ชื่อในรายการที่ตรงกัน (Windows ถือว่าตัวพิมพ์ใหญ่/เล็กเป็นชื่อเดียวกัน) · ไม่มี = None"""
    k = (name or '').strip().casefold()
    return next((n for n in names if n.casefold() == k), None)


def locate(name, need=False):
    """ชื่อตัว → (โฟลเดอร์, อยู่ในคลังไหม) · รับเฉพาะชื่อตัวที่มีจริง · ไม่มี = say_error"""
    name = (name or '').strip(); migrate()
    for d, lib in ((library(), True), (drafts(), False)):
        n = same(name, characters(None if lib else 'draft'))
        if n: return os.path.join(d, n), lib
    have = ', '.join(characters() + [n + ' (กำลังทำ)' for n in characters('draft')]) or 'ยังไม่มี'
    say_error(f'ไม่มีตัวการ์ตูนชื่อ "{name}" ตัวที่มี: {have}')


def load(d):
    p = os.path.join(d, SET)
    if not os.path.exists(p): return {'v': 1, 'poses': {}}
    try: s = json.load(open(p, encoding='utf-8-sig'))
    except (ValueError, UnicodeDecodeError): say_error(f'ไฟล์ {SET} ของตัวการ์ตูน {os.path.basename(d)} เสีย ให้ Claude รัน avatar.py setup "{os.path.basename(d)}" ใหม่')
    s.setdefault('poses', {}); return s


def save(d, s):
    s['คำอธิบาย'] = 'ไฟล์ตั้งค่าตัวการ์ตูน (Claude ใช้) ห้ามลบ · ใส่รูปพื้นใสใหม่ในโฟลเดอร์นี้ได้เลย แล้วบอก Claude ให้ตั้งค่า'
    json.dump(s, open(os.path.join(d, SET), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def pose_name(f): return os.path.splitext(f)[0]


def md5(f): return hashlib.md5(open(f, 'rb').read()).hexdigest()


def data_uri(f): return 'data:image/' + {'.webp': 'webp', '.jpg': 'jpeg', '.jpeg': 'jpeg'}.get(os.path.splitext(f)[1].lower(), 'png') + ';base64,' + base64.b64encode(open(f, 'rb').read()).decode()


def find(s, name):
    """ชื่อท่า (ไม่ต้องมี .png) → ชื่อไฟล์ใน ตั้งค่า.json"""
    for f in s['poses']:
        if f == name or pose_name(f) == name: return f
    return None


def todo(d, s):
    """รูปที่ยังไม่ได้ตั้งค่า หรือรูปถูกเปลี่ยนหลังตั้งค่า"""
    return [f for f in pictures(d) if f not in s['poses'] or s['poses'][f].get('sum') != md5(os.path.join(d, f))]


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


def make_sheet(pg, d, s, names, out):
    items = [{'url': data_uri(os.path.join(d, f)), 'name': pose_name(f), 'joints': s['poses'][f]['rig']['joints']} for f in names]
    pg.p.evaluate('(x) => sheet(x)', items); pg.p.locator('#sheet').screenshot(path=out)


def arm_text(r): return 'โบกมือ' if 'wave' in r['arms'].values() else 'มือแกว่ง' if 'sway' in r['arms'].values() else 'มือนิ่ง'


# ---------- คำสั่ง ----------
def cmd_list(name=None):
    if name is None:
        lib, dr = characters(), characters('draft')
        print(f'คลังตัวการ์ตูน: {library()}')
        if not lib: print('  (ยังไม่มีตัวที่เสร็จ)')
        for n in lib:
            d = os.path.join(library(), n); s = load(d); bad = todo(d, s)
            print(f'  {n} — {len(s["poses"])} ท่า · {s.get("about") or "(ยังไม่มีคำอธิบาย)"}' + (f' · ⚠ รูปยังไม่ได้ตั้งค่า {len(bad)} รูป' if bad else ''))
        if dr: print(f'กำลังทำ (ยังใช้ในคลิปไม่ได้ ต้อง save ก่อน): {drafts()}')
        for n in dr: print(f'  {n} — {len(pictures(os.path.join(drafts(), n)))} รูป')
        return
    d, lib = locate(name); s = load(d); fs = pictures(d); bad = todo(d, s)
    print(f'{os.path.basename(d)} ({"ในคลัง" if lib else "กำลังทำ"}): {d}' + (f'\nตัวนี้: {s["about"]}' if s.get('about') else ''))
    if not fs: print(f'  ยังไม่มีรูป ให้ผู้ใช้วางรูปพื้นใส (PNG) ในโฟลเดอร์ข้างบน')
    for f in fs:
        if f in bad: print(f'  ⚠ {pose_name(f)} — ยังไม่ได้ตั้งค่า ให้รัน setup'); continue
        p = s['poses'][f]; print(f'  {pose_name(f)} — {"เต็มตัว" if p.get("full_body") else "ครึ่งตัว"} · {arm_text(p["rig"])} · ใช้ตอน: {p.get("use") or "(ยังไม่ได้เขียน)"}')


def cmd_new(name):
    name = name.strip()
    if not name or set(name) & BADCH or name.startswith(('.', '_')) or name.endswith('.'): say_error(f'ชื่อ "{name}" ใช้เป็นชื่อโฟลเดอร์ไม่ได้ ห้ามมี \\ / : * ? " < > | หรือขึ้นต้นด้วย . _')
    if same(name, characters() + characters('draft')): say_error(f'มีตัวการ์ตูนชื่อ "{name}" อยู่แล้ว ใช้ชื่ออื่น หรือทำต่อตัวเดิม')
    d = os.path.join(drafts(), name); os.makedirs(d)
    print(f'เริ่มตัวการ์ตูน "{name}" แล้ว ให้ผู้ใช้วางรูปพื้นใส (PNG) 1 รูป = 1 ท่า ตั้งชื่อไฟล์เป็นชื่อท่า ในโฟลเดอร์:\n{d}')


def cmd_setup(name):
    d, lib = locate(name); s = load(d); fs = pictures(d)
    if not fs: print(f'ยังไม่มีรูปตัวการ์ตูน ให้ผู้ใช้วางรูปพื้นใส (PNG) ในโฟลเดอร์:\n{d}'); return
    gone = [f for f in s['poses'] if f not in fs]
    for f in gone: del s['poses'][f]
    for f in fs:      # ค่าที่ตั้งไว้ก่อนมีลายนิ้วมือรูป (ชุดแรกตั้งมือแล้ว) = เชื่อค่าเดิม ไม่เดาทับ
        if f in s['poses'] and 'sum' not in s['poses'][f]: s['poses'][f]['sum'] = md5(os.path.join(d, f))
    new = todo(d, s)
    names = [pose_name(f).casefold() for f in fs]; dup = [f for f in fs if names.count(pose_name(f).casefold()) > 1]   # Windows ไม่สนตัวพิมพ์ใหญ่เล็ก
    new = [f for f in new if f not in dup]
    pg = Page(); bad = []; broken = []; show = []; busy = []; small = []; cut = []; out = os.path.join(HOME, 'ตรวจตัวการ์ตูน.png'); cout = os.path.join(HOME, 'ตรวจตัดฉากหลัง.png')
    try:
        for n, f in enumerate(list(new)):
            try: c = pg.p.evaluate('(u) => cutBg(u)', data_uri(os.path.join(d, f)))
            except Exception: broken.append(f); s['poses'].pop(f, None); continue
            if c.get('error') == 'busy': busy.append(f); s['poses'].pop(f, None); continue
            if c.get('error') == 'small': small.append(f); s['poses'].pop(f, None); continue
            if c.get('url'):      # ตัดฉากหลังแล้ว: รูปเดิมย้ายไปเก็บ (ไม่ลบ) รูปใหม่พื้นใสชื่อท่าเดิม .png
                keep = os.path.join(d, ORIG); os.makedirs(keep, exist_ok=True); kept = os.path.join(keep, f); k = 2
                while os.path.exists(kept): kept = os.path.join(keep, f'{pose_name(f)} ({k}){os.path.splitext(f)[1]}'); k += 1
                f2 = pose_name(f) + '.png'
                if f2 != f and any(x.casefold() == f2.casefold() and x != f for x in os.listdir(d)): dup.append(f); continue   # กันเขียนทับรูปอื่น
                os.replace(os.path.join(d, f), kept); s['poses'].pop(f, None)
                with open(os.path.join(d, f2), 'wb') as o: o.write(base64.b64decode(c['url'].split(',', 1)[1]))
                cut.append({'f': f2, 'bg': c['bg'], 'holes': c['holes'], 'kept': kept}); new[n] = f = f2
            try: g = pg.p.evaluate('(u) => guessOne(u)', data_uri(os.path.join(d, f)))
            except Exception: broken.append(f); s['poses'].pop(f, None); continue
            if g.get('error') == 'no-alpha': bad.append(f); s['poses'].pop(f, None); continue
            s['poses'][f] = {'use': '', 'full_body': not g['half'], 'sum': md5(os.path.join(d, f)),
                             'rig': {'v': 1, 'joints': g['joints'], 'mouth': g['mouth'], 'rest': 0.6, 'arms': {'L': 'none', 'R': 'none'}, 'motion': {'blink': True}, 'amp': 3}}
            if not g['mouthFound']: print(f'  ⚠ {pose_name(f)}: หาปากไม่เจอ ต้องดูภาพตรวจแล้วแก้จุดปากเอง')
        save(d, s)
        show = [f for f in new if f in s['poses']] or [f for f in fs if f in s['poses']]
        os.makedirs(HOME, exist_ok=True)
        if show: make_sheet(pg, d, s, show, out)
        if cut:
            pg.p.evaluate('(x) => cutSheet(x)', [{'before': data_uri(x['kept']), 'after': data_uri(os.path.join(d, x['f'])), 'name': pose_name(x['f'])} for x in cut])
            pg.p.locator('#sheet').screenshot(path=cout)
    finally: pg.close()
    for f in gone: print(f'  ลบค่าของ {pose_name(f)} (ไม่มีรูปแล้ว)')
    for f in dup: print(f'  ✗ {f}: มีรูปชื่อท่าเดียวกันสองไฟล์ ให้ผู้ใช้ลบหรือเปลี่ยนชื่อไฟล์หนึ่ง (ระหว่างนี้ใช้ค่าเดิม)')
    for f in broken: print(f'  ✗ {pose_name(f)}: เปิดรูปนี้ไม่ได้ (ไฟล์เสีย) ให้ผู้ใช้บันทึกรูปใหม่')
    for f in bad: print(f'  ✗ {pose_name(f)}: รูปนี้มีพื้นหลัง ต้องเป็นรูปพื้นใส (PNG) ให้ผู้ใช้สั่ง AI ทำพื้นหลังโปร่งใส หรือลบพื้นหลังก่อน')
    for f in small: print(f'  ✗ {pose_name(f)}: รูปเล็กเกินไป (ต้องกว้างและสูงอย่างน้อย 64 จุด) ให้ผู้ใช้ส่งรูปที่ใหญ่กว่านี้')
    for f in busy: print(f'  ✗ {pose_name(f)}: ตัดฉากหลังเองไม่ได้ (ฉากหลังไม่ใช่สีเรียบ หรือในรูปไม่มีตัวการ์ตูน) ให้ผู้ใช้สั่ง AI วาดใหม่บนพื้นสีเรียบสีเดียว (ขาว ดำ เขียว หรือน้ำเงิน) หรือพื้นใส')
    for x in cut: print(f'  ✂ {pose_name(x["f"])}: ตัดฉากหลังสี{x["bg"]}แล้ว' + (f' (ลบช่องสีพื้นในตัวอีก {x["holes"]} ช่อง)' if x['holes'] else '') + f' · รูปเดิมเก็บไว้ที่ {x["kept"]}')
    if cut: print(f'ภาพตรวจการตัดฉากหลัง (ต้องเปิดดูเองทุกครั้ง: ช่องขวาบนสีชมพูต้องไม่มีขอบสีพื้นเดิมค้าง ผม/มือ/เสื้อต้องไม่แหว่ง ช่องระหว่างแขนกับตัวต้องไม่มีสีพื้นค้าง):\n{cout}')
    done = [f for f in new if f in s['poses']]
    print(f'ตั้งค่ารูปใหม่ {len(done)} รูป' if done else 'ไม่มีรูปใหม่ที่ตั้งค่าได้' if new else 'ไม่มีรูปใหม่ ทุกท่าตั้งค่าแล้ว')
    if show:
        print(f'ภาพตรวจหน้า (ต้องเปิดดูเองทุกครั้ง: จุดเขียวต้องอยู่กลางตาดำ จุดแดงต้องอยู่มุมปากซ้าย/ขวา ถ้าผิดให้แก้ด้วย fix):\n{out}')
        if done: print('ท่าใหม่ยังไม่มีคำว่า "ใช้ตอน" ให้ดูรูปแล้วเขียนด้วยคำสั่ง use · รูปที่หลับตาอยู่แล้วให้ fix "<ตัว>" "<ท่า>" noblink')
    if not lib: print(f'ตัวนี้ยังอยู่ในโฟลเดอร์กำลังทำ ตรวจครบแล้วใช้ save "{os.path.basename(d)}" เพื่อเข้าคลัง')


def cmd_fix(name, pose, args):
    d, _ = locate(name); s = load(d); f = find(s, pose)
    if not f: say_error(f'ตัว "{os.path.basename(d)}" ไม่มีท่าชื่อ "{pose}" ดูชื่อด้วย avatar.py list "{os.path.basename(d)}"')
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
    save(d, s); pg = Page()
    try: out = os.path.join(HOME, 'ตรวจตัวการ์ตูน.png'); os.makedirs(HOME, exist_ok=True); make_sheet(pg, d, s, [f], out)
    finally: pg.close()
    print(f'แก้ {pose_name(f)} แล้ว ภาพตรวจใหม่:\n{out}')


def cmd_use(name, pose, text):
    d, _ = locate(name); s = load(d); f = find(s, pose)
    if not f: say_error(f'ตัว "{os.path.basename(d)}" ไม่มีท่าชื่อ "{pose}" ดูชื่อด้วย avatar.py list "{os.path.basename(d)}"')
    s['poses'][f]['use'] = text.strip(); save(d, s); print(f'{pose_name(f)}: ใช้ตอน {text.strip()}')


def cmd_about(name, text):
    d, _ = locate(name); s = load(d); s['about'] = text.strip(); save(d, s); print(f'{os.path.basename(d)}: {text.strip()}')


def cmd_save(name):
    d, lib = locate(name); n = os.path.basename(d)
    if lib: print(f'"{n}" อยู่ในคลังแล้ว'); return
    s = load(d); fs = pictures(d); miss = []
    if not fs: miss.append('ยังไม่มีรูปท่าเลย')
    bad = todo(d, s)
    if bad: miss.append('รูปยังไม่ได้ตั้งค่า: ' + ', '.join(pose_name(f) for f in bad) + f' (รัน setup "{n}")')
    nouse = [pose_name(f) for f in fs if f in s['poses'] and f not in bad and not s['poses'][f].get('use')]
    if nouse: miss.append('ท่ายังไม่มี "ใช้ตอน": ' + ', '.join(nouse) + ' (ใช้คำสั่ง use)')
    if not s.get('about'): miss.append(f'ยังไม่มีคำอธิบายตัว (ใช้คำสั่ง about "{n}" "<ตัวนี้คือใคร เหมาะกับคลิปแบบไหน>")')
    if same(n, characters()): miss.append(f'ในคลังมีตัวชื่อ "{n}" อยู่แล้ว ให้ผู้ใช้เปลี่ยนชื่อโฟลเดอร์ตัวใดตัวหนึ่ง')
    if miss: say_error(f'ยังเข้าคลังไม่ได้:\n- ' + '\n- '.join(miss))
    os.makedirs(library(), exist_ok=True); shutil.move(d, os.path.join(library(), n))
    print(f'เก็บ "{n}" เข้าคลังแล้ว ({len(fs)} ท่า) Skill 1–3 ใช้ได้เลย: {os.path.join(library(), n)}')


PAGE = """<!doctype html><html lang="th"><meta charset="utf-8"><title>ตัวการ์ตูนในคลัง</title>
<style>body{{font-family:'Noto Sans Thai','Leelawadee UI',sans-serif;margin:0;background:#f4f6fb;color:#1b2440}}header{{background:#1f4fa3;color:#fff;padding:18px 28px}}h1{{margin:0;font-size:24px}}
main{{display:flex;gap:24px;padding:24px;align-items:flex-start}}#show{{position:sticky;top:24px;background:#fff;border-radius:14px;padding:14px;box-shadow:0 2px 8px #0002;text-align:center}}
#box{{position:relative;width:270px;height:480px;background:linear-gradient(#dfe8f7,#f7f9fd);border-radius:10px;overflow:hidden}}#box canvas{{position:absolute;left:0;top:0;width:270px;height:480px}}
#cap{{margin-top:10px;font-size:16px;font-weight:700}}#use{{font-size:14px;color:#556;max-width:270px}}.ch{{background:#fff;border-radius:14px;padding:16px;margin-bottom:18px;box-shadow:0 2px 8px #0002}}
.ch h2{{margin:0 0 4px;color:#f08a24}}.ch p{{margin:0 0 10px;color:#445}}.poses{{display:flex;flex-wrap:wrap;gap:10px}}button{{border:2px solid #dde3ef;background:#fff;border-radius:10px;padding:6px;cursor:pointer;width:120px;font:inherit;font-size:13px}}
button.on{{border-color:#f08a24}}button img{{width:100%;height:120px;object-fit:contain}}</style>
<header><h1>ตัวการ์ตูนในคลัง ({n} ตัว)</h1>กดท่าที่อยากดู ตัวการ์ตูนจะขยับเหมือนในคลิป (พูด 3 วินาที หยุด 2 วินาที)</header>
<main><div id="show"><div id="box"><canvas id="avgl" width="1080" height="1920"></canvas><canvas id="avm" width="1080" height="1920"></canvas></div><div id="cap"></div><div id="use"></div></div><div id="list">{cards}</div></main>
<script src="{rt}"></script><script src="{layer}"></script><script>
const D={data};const env=[];for(let i=0;i<50*60;i++){{const t=(i/50)%5;env.push(t<3?Math.max(0,0.55+0.45*Math.sin(i*0.9)*Math.sin(i*0.23)):0);}}
let t0=0;async function pick(k){{document.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.k===k));const p=D[k];
document.getElementById('cap').textContent=p.who+' · '+p.name;document.getElementById('use').textContent=p.use?'ใช้ตอน: '+p.use:'';
await avatarBuild({{poses:{{[k]:{{url:p.url,rig:p.rig,full:p.full}}}},scenes:[{{a:0,b:1e6,av:{{pose:k,x:50,w:p.full?560:760,flip:false,talk:true,enter:'fade'}}}}],env,gl:document.getElementById('avgl'),m:document.getElementById('avm')}});t0=performance.now();}}
function loop(){{avatarRender(0.5+((performance.now()-t0)/1000)%55);requestAnimationFrame(loop);}}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>pick(b.dataset.k));const f=Object.keys(D)[0];if(f)pick(f).then(loop);</script></html>"""


def cmd_page():
    data = {}; cards = []
    for n in characters():
        d = os.path.join(library(), n); s = load(d); bad = todo(d, s); bs = []
        for f in pictures(d):
            if f in bad or f not in s['poses']: continue
            p = s['poses'][f]; k = f'{n}/{f}'; u = data_uri(os.path.join(d, f))
            data[k] = {'who': n, 'name': pose_name(f), 'use': p.get('use', ''), 'url': u, 'rig': p['rig'], 'full': bool(p.get('full_body'))}
            bs.append(f'<button data-k="{html.escape(k)}"><img src="{html.escape(Path(n, f).as_posix())}"><br>{html.escape(pose_name(f))}</button>')      # ภาพย่ออ้างไฟล์ข้าง ๆ (หน้านี้อยู่ในโฟลเดอร์คลัง) · ตัวที่ขยับต้องใช้ data: ไม่งั้นเบราว์เซอร์ไม่ให้วาด
        cards.append(f'<div class="ch"><h2>{html.escape(n)}</h2><p>{html.escape(s.get("about", ""))}</p><div class="poses">{"".join(bs) or "ยังไม่มีท่าที่ตั้งค่าแล้ว"}</div></div>')
    if not data: print('ยังไม่มีตัวการ์ตูนในคลัง (ตัวที่กำลังทำต้อง save ก่อน)'); return
    os.makedirs(library(), exist_ok=True); out = os.path.join(library(), 'ดูตัวการ์ตูน.html')
    eng = Path(ROOT, 'engine', 'avatar')
    open(out, 'w', encoding='utf-8').write(PAGE.format(n=len(characters()), cards=''.join(cards), data=json.dumps(data, ensure_ascii=False).replace('</', '<\\/'),
                                                     rt=(eng / 'avatar-rt.js').as_uri(), layer=(eng / 'layer.js').as_uri()))
    print(f'หน้าดูตัวการ์ตูน ({len(data)} ท่า):')
    sys.path.insert(0, str(Path(__file__).resolve().parent)); from show import show
    show(out)


# ---------- ใช้ใน Skill 1–3 ----------
def check_scene(v, where):
    """ช่อง "avatar" ของฉาก → ค่าที่ใช้วาด หรือ None · ผิด = say_error พร้อมวิธีแก้ · ใช้ได้เฉพาะตัวที่อยู่ในคลังแล้ว"""
    if v is None or v is False: return None
    if isinstance(v, str): v = {'pose': v}
    if not isinstance(v, dict): say_error(f'{where} "avatar" ต้องเป็น {{"who": "<ตัว>", "pose": "<ท่า>", "where": "right", "size": "m"}} หรือชื่อท่า')
    x = sorted(set(v) - {'who', 'pose', 'where', 'size', 'flip', 'talk', 'enter'})
    if x: say_error(f'{where} "avatar" มีช่องที่ไม่รู้จัก: {", ".join(x)} (ใช้ได้: who pose where size flip talk enter)')
    lib = characters(); who = v.get('who')
    if who is None:
        if len(lib) != 1: say_error(f'{where} ' + (f'คลังมีตัวการ์ตูน {len(lib)} ตัว ต้องใส่ "who" ว่าใช้ตัวไหน: {", ".join(lib)}' if lib else 'ยังไม่มีตัวการ์ตูนในคลัง (ตัวที่กำลังทำต้อง save ก่อน)'))
        who = lib[0]
    if not isinstance(who, str) or not same(who, lib):
        dr = ' (ตัวนี้ยังอยู่ในโฟลเดอร์กำลังทำ ต้อง save เข้าคลังก่อน)' if isinstance(who, str) and same(who, characters('draft')) else ''
        say_error(f'{where} ไม่มีตัวการ์ตูนชื่อ "{who}" ในคลัง{dr} ตัวที่มี: {", ".join(lib) or "ยังไม่มี"}')
    who = same(who, lib); d = os.path.join(library(), who); s = load(d); f = find(s, str(v.get('pose', '')))
    if not f:
        names = ', '.join(pose_name(k) for k in s['poses']) or f'ยังไม่มี (ให้รัน avatar.py setup "{who}")'
        say_error(f'{where} ตัว "{who}" ไม่มีท่าชื่อ "{v.get("pose")}" ท่าที่มี: {names}')
    pf = os.path.join(d, f)
    if not os.path.exists(pf) or s['poses'][f].get('sum') != md5(pf):
        say_error(f'{where} รูปท่า "{pose_name(f)}" ของ "{who}" ถูกเปลี่ยนหรือหายไป ให้รัน avatar.py setup "{who}" แล้วตรวจภาพหน้าก่อน')
    w = v.get('where', 'right')
    if isinstance(w, bool) or not ((isinstance(w, str) and w in WHERE) or (isinstance(w, (int, float)) and 10 <= w <= 90)): say_error(f'{where} "where" ใช้ได้: left, center, right หรือตัวเลข 10–90 (กึ่งกลางตัวเป็น % ของความกว้างจอ)')
    z = v.get('size', 'm')
    if not isinstance(z, str) or z not in SIZE: say_error(f'{where} "size" ใช้ได้: s (เล็ก), m (กลาง), l (ใหญ่)')
    for k in ('flip', 'talk'):
        if k in v and type(v[k]) is not bool: say_error(f'{where} "{k}" ต้องเป็น true หรือ false ไม่ใส่เครื่องหมายคำพูด')
    e = v.get('enter', 'fade')
    if not isinstance(e, str) or e not in ('fade', 'walk'): say_error(f'{where} "enter" ใช้ได้: fade (จางเข้า), walk (เดินเข้าจากขอบจอ)')
    if e == 'walk' and s['poses'][f].get('full_body'): say_error(f'{where} ท่า "{pose_name(f)}" เป็นรูปเต็มตัว เดินเข้าไม่ได้ (จะเห็นขาไม่ก้าว) ให้ใช้ท่าครึ่งตัว หรือ "enter": "fade"')
    return {'pose': f'{who}/{f}', 'who': who, 'x': WHERE.get(w, w), 'w': SIZE[z], 'flip': bool(v.get('flip', False)), 'talk': bool(v.get('talk', True)), 'enter': e}


def split(k):
    who, f = k.split('/', 1); return os.path.join(library(), who), f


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
    poses = {}
    for k in sorted({v['pose'] for v in avs if v}):
        d, f = split(k); s = load(d); poses[k] = {'url': data_uri(os.path.join(d, f)), 'rig': s['poses'][f]['rig'], 'full': bool(s['poses'][f].get('full_body'))}
    return {'poses': poses, 'scenes': avs, 'env': envelope(voice, sr) if voice is not None else []}


def fingerprint(p):
    """ท่าที่ใช้ + ค่าตั้ง (รูปหรือจุดเปลี่ยน = ต้องดูแผนใหม่)"""
    if not p: return None
    out = {}
    for k in p['poses']:
        d, f = split(k); q = load(d)['poses'][f]; out[k] = [q.get('sum'), q.get('full_body'), q['rig']]
    return [p['scenes'], out]


def describe(v):
    """ข้อความสั้นในแผนตัดต่อ"""
    if not v: return ''
    side = {27: 'ซ้าย', 50: 'กลาง', 73: 'ขวา'}.get(v['x'], f'{v["x"]}%')
    who = v.get('who') or v['pose'].split('/')[0]; pose = pose_name(v['pose'].split('/', 1)[-1])
    return f'{who} · {pose} · {side} · {dict(zip(SIZE.values(), ("เล็ก", "กลาง", "ใหญ่")))[v["w"]]}' + (' · เดินเข้า' if v['enter'] == 'walk' else '') + (' · หันกลับด้าน' if v['flip'] else '') + ('' if v['talk'] else ' · ไม่ขยับปาก')


def main():
    a = sys.argv[1:]; m = a[0] if a else ''
    if m == 'list' and len(a) <= 2: cmd_list(a[1] if len(a) == 2 else None)
    elif m == 'new' and len(a) == 2: cmd_new(a[1])
    elif m == 'setup' and len(a) == 2: cmd_setup(a[1])
    elif m == 'fix' and len(a) > 3: cmd_fix(a[1], a[2], a[3:])
    elif m == 'use' and len(a) > 3: cmd_use(a[1], a[2], ' '.join(a[3:]))
    elif m == 'about' and len(a) > 2: cmd_about(a[1], ' '.join(a[2:]))
    elif m == 'save' and len(a) == 2: cmd_save(a[1])
    elif m == 'page' and len(a) == 1: cmd_page()
    else: say_error('คำสั่งต้องเป็น list ["<ตัว>"], new "<ตัว>", setup "<ตัว>", fix "<ตัว>" "<ท่า>" …, use "<ตัว>" "<ท่า>" "<ใช้ตอน>", about "<ตัว>" "<คำอธิบาย>", save "<ตัว>", page')


if __name__ == '__main__': main()
