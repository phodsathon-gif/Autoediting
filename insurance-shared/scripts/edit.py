"""ตัดต่อคลิปพูดหน้ากล้อง
python edit.py <โฟลเดอร์คลิป> listen       ฟังคลิปดิบ: ได้คำพูดพร้อมเวลา + ภาพตัวอย่างมีเส้นบอกตำแหน่ง (_work/frames.png)
python edit.py <โฟลเดอร์คลิป> plan         แผนตัดต่อให้ผู้ใช้ดูก่อน (แผนตัดต่อ.png) + ตรวจ clip.json
python edit.py <โฟลเดอร์คลิป> frame 3.2    ภาพเดียวที่วินาที 3.2 ของคลิปใหม่ (_work/frame.png)
python edit.py <โฟลเดอร์คลิป> video        วิดีโอ MP4 ในโฟลเดอร์ วิดีโอ"""
import sys, os, json, glob, subprocess, math, re, base64, time, tempfile, shutil, html, hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from common import FF, ROOT, IMG_EXT, clip_dir, load_clip, phrases, say_error
import sounds, talk, avatar

FPS, SR = talk.FPS, talk.SR
# ความดังเสียงประกอบเทียบกับช่วงที่พูดดังของคลิปนี้ (dB) · UP = ดันขึ้นทั้งชุด เผื่อผู้ใช้ใส่เพลงทับตอนโพสต์
LEVEL = {'whoosh': -9, 'pop': -7, 'tick': -6, 'click': 0, 'crash': -3, 'brake': -11, 'cash': -7, 'count': -9, 'ding': -9, 'alert': -10, 'wrong': -8, 'pingpong': -8, 'sparkle': -12, 'success': -6, 'siren': -11, 'thunder': -8, 'pen': -8, 'keys': -8, 'chat': -9}
UP = 6


def files(d, sub, ext): return sorted(f for f in glob.glob(os.path.join(glob.escape(os.path.join(d, sub)), '*')) if f.lower().endswith(ext))


def data_uri(f):
    m = {'.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml'}.get(os.path.splitext(f)[1].lower(), 'image/jpeg')
    return f'data:{m};base64,' + base64.b64encode(open(f, 'rb').read()).decode()


def read_svg(f):
    try: return open(f, encoding='utf-8-sig').read()
    except UnicodeDecodeError: say_error(f'ไฟล์ภาพ {os.path.basename(f)} ต้องบันทึกเป็น UTF-8')


def is_num(v, a, b): return isinstance(v, (int, float)) and not isinstance(v, bool) and a <= v <= b


def check_clip(c):
    f = c.get('face')
    if not isinstance(f, dict) or not all(is_num(f.get(k), 1, 100) for k in 'xyh'): say_error('clip.json ต้องมี "face": {"x": กึ่งกลางหน้าแนวนอน, "y": กึ่งกลางหน้าแนวตั้ง, "h": ความสูงจากผมถึงคาง} เป็นเปอร์เซ็นต์ของจอ ดูจาก _work/frames.png')
    if not (20 <= f['x'] <= 80 and 15 <= f['y'] <= 65 and 8 <= f['h'] <= 60): say_error('"face" ไม่น่าใช่ตำแหน่งหน้า ให้ดูเส้นใน _work/frames.png อีกครั้ง (x 20–80, y 15–65, h 8–60)')
    if c.get('end') is not None and c['end'] is not False and not isinstance(c['end'], dict): say_error('"end" ต้องเป็น { "text": ..., "action": ... } หรือ false')
    if c.get('light', 'auto') not in ('auto', 'more', 'none'): say_error('"light" ใช้ได้: auto, more, none')
    if not isinstance(c.get('title'), str) or not c['title'].strip(): say_error('clip.json ต้องมี "title" เป็นข้อความ')
    if c.get('hook') not in (None, True, False): say_error('"hook" ต้องเป็น true หรือ false ไม่ใส่เครื่องหมายคำพูด')
    known(c, 'title face scenes end hook light sfx_volume license_no skip', 'clip.json'); e = c.get('end') or {}; known(e, 'text action name contact', '"end"')
    if isinstance(e.get('contact'), str): e['contact'] = [e['contact']]
    if any(not isinstance(v, str) for k, v in e.items() if k != 'contact' and v is not None) or not all(isinstance(x, str) for x in (e.get('contact') or [])): say_error('ข้อความใน "end" ต้องอยู่ในเครื่องหมายคำพูด และ "contact" เป็นรายการข้อความ')
    sk = c.get('skip')
    if sk is not None and not (isinstance(sk, list) and all(isinstance(x, list) and len(x) == 2 and all(is_num(v, 0, 1e5) for v in x) and x[0] < x[1] for x in sk)): say_error('"skip" ต้องเป็นรายการ [[เริ่ม, จบ]] เป็นวินาทีในคลิปดิบ')
    for i, s in enumerate(c['scenes']):
        for k in ('note', 'button'):
            if s.get(k) is not None and not isinstance(s[k], str): say_error(f'ช่วง {i + 1} ช่อง "{k}" ต้องเป็นข้อความ')
        for k in ('noteAt', 'buttonAt'):
            if s.get(k) is not None and not (isinstance(s[k], int) and 0 <= s[k] < len(phrases(s))): say_error(f'ช่วง {i + 1} ช่อง "{k}" ต้องเป็นเลขวลี 0 ถึง {len(phrases(s)) - 1}')
        known(s, 'say read note noteAt button buttonAt big sound pic avatar tight look_away speed trans full', f'ช่วง {i + 1}')
        if s.get('trans') is not None and (not isinstance(s['trans'], str) or s['trans'] not in TRANS or not i): say_error(f'ช่วง {i + 1} "trans" ใช้ได้: {", ".join(TRANS)} (ช่วงแรกใส่ไม่ได้)')
        if s.get('full') is not None:
            if not isinstance(s['full'], dict): say_error(f'ช่วง {i + 1} "full" ต้องเป็น {{ "svg": ชื่อไฟล์, "at": เลขวลี }}')
            known(s['full'], 'svg at', f'ช่วง {i + 1} "full"')
            if s.get('pic') or s.get('note') or s.get('button') or s.get('avatar'): say_error(f'ช่วง {i + 1} "full" ใส่พร้อม pic note button avatar ไม่ได้')
            if not isinstance(s['full'].get('at', 0), int) or not 0 <= s['full'].get('at', 0) < len(phrases(s)): say_error(f'ช่วง {i + 1} "full" ช่อง "at" ต้องเป็นเลขวลี')
        if s.get('speed') is not None and not is_num(s['speed'], 1, 1.25): say_error(f'ช่วง {i + 1} "speed" ต้องเป็นเลข 1 ถึง 1.25')
        if s.get('tight') not in (None, True, False): say_error(f'ช่วง {i + 1} "tight" ต้องเป็น true หรือ false')
        if s.get('look_away') and i == len(c['scenes']) - 1: say_error(f'ช่วง {i + 1} เป็นช่วงสุดท้าย ใส่ "look_away" ไม่ได้ เพราะไม่มีภาพช่วงถัดไปให้สลับ')
        if s.get('look_away') not in (None, False) and not is_num(s['look_away'], .05, .6): say_error(f'ช่วง {i + 1} "look_away" ต้องเป็นวินาที 0.05 ถึง 0.6')
        p = s.get('pic')
        if isinstance(p, dict) and p.get('type') in PIC:
            known(p, 'type ' + PIC[p['type']], f'ช่วง {i + 1} "pic"')
            for k, f in (('items', ITEM), ('then', ITEM), ('groups', 'label bars')):
                for x in p[k] if isinstance(p.get(k), list) else []:
                    if isinstance(x, dict):
                        known(x, f, f'ช่วง {i + 1} "{k}"')
                        if x.get('still') not in (None, True, False) or (x.get('still') and (p['type'], k) != ('show', 'items')): say_error(f'ช่วง {i + 1} "still" ต้องเป็น true หรือ false และใช้ได้เฉพาะ items ของภาพแบบ show')
            for g in p['groups'] if isinstance(p.get('groups'), list) else []:
                for b in g['bars'] if isinstance(g, dict) and isinstance(g.get('bars'), list) else []:
                    if isinstance(b, dict): known(b, 'value at', f'ช่วง {i + 1} "bars"')
            for k in ('left', 'right'):
                if isinstance(p.get(k), dict): known(p[k], 'label value', f'ช่วง {i + 1} "{k}"')


TRANS = {'cut': 'ตัดชน', 'whip': 'กล้องปาดเร็ว', 'zoom': 'พุ่งเข้า', 'flash': 'แสงวาบ', 'wipe': 'แถบสี FairDee ปาดเต็มจอ'}
ITEM = 'art label mark at markAt flip text value still'
PIC = {'show': 'items arrow art label mark at markAt', 'crash': 'hit at then', 'number': 'prefix value unit at tone', 'bars': 'series groups', 'list': 'items', 'split': 'total left right at', 'photo': 'image fit', 'custom': 'svg'}


def known(o, names, where):
    x = sorted(set(o) - set(names.split()))
    if x: say_error(f'{where} มีช่องที่ไม่รู้จัก: {", ".join(x)} (ใช้ได้: {", ".join(names.split())})')


class Stage:
    """เปิด Edge (มีมากับ Windows) หรือ Chrome แบบไม่แสดงหน้าต่าง"""
    def __init__(self, data=None):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start(); self.b = None; err = None
        for ch in ('msedge', 'chrome'):
            try: self.b = self.pw.chromium.launch(channel=ch, headless=True, args=['--force-color-profile=srgb', '--disable-background-timer-throttling', '--allow-file-access-from-files', '--enable-unsafe-swiftshader']); break
            except Exception as e: err = e
        if not self.b: self.pw.stop(); say_error(f'เปิด Microsoft Edge หรือ Google Chrome ไม่ได้: {str(err)[:200]}')
        if data is None: return
        self.p = self.b.new_page(viewport={'width': 1080, 'height': 1920}, device_scale_factor=1)
        self.p.goto(Path(ROOT, 'engine', 'video', 'page.html').as_uri()); self.info = self.p.evaluate('(d) => build(d)', data); self.cdp = self.p.context.new_cdp_session(self.p)

    def shot(self, t, fmt='jpeg'):
        self.p.evaluate('(t) => render(t)', t); a = {'format': fmt, 'optimizeForSpeed': True}
        if fmt == 'jpeg': a['quality'] = 94
        return base64.b64decode(self.cdp.send('Page.captureScreenshot', a)['data'])

    def close(self): self.b.close(); self.pw.stop()


def page_png(body, width, out, css=''):
    """หน้าเอกสาร → ภาพ PNG"""
    s = Stage(); tmp = out + '.html'
    font = Path(ROOT, 'engine', 'fonts', 'NotoSansThai.ttf').as_uri()
    open(tmp, 'w', encoding='utf-8').write(f'<!doctype html><meta charset="utf-8"><style>@font-face{{font-family:NST;src:url({font});font-weight:100 900}}*{{box-sizing:border-box}}body{{margin:0;font:24px/1.5 NST,sans-serif;color:#2c317d;background:#fff}}{css}</style>{body}')
    try:
        p = s.b.new_page(viewport={'width': width, 'height': 900}); p.goto(Path(tmp).as_uri()); p.evaluate('document.fonts.ready.then(() => 1)'); p.screenshot(path=out, full_page=True)
    finally: s.close(); os.remove(tmp)


# ---------- ฟังคลิปดิบ ----------
LOUD = '⚠ คลิปนี้มีเสียงรบกวนมาก จุดตัดอาจไม่แม่นและคำอาจขาด บอกผู้ใช้ว่าถ้าถ่ายใหม่ในห้องเงียบจะดีกว่า'
def unheard(lost):
    for x, y in lost: print(f'  ⚠ วินาที {x}–{y} มีเสียงแต่ฟังไม่ออก ถ้าเป็นคำพูด จะถูกตัดทิ้งและใส่ในบทไม่ได้ ให้ถามผู้ใช้ว่าพูดอะไร จำเป็นต้องใช้ไหม')


def prepare(d, light='auto', fresh=False):
    fs = talk.raw_files(d)
    if not fs: say_error('ยังไม่มีคลิปในโฟลเดอร์ "คลิปดิบ"')
    os.makedirs(os.path.join(d, '_work'), exist_ok=True); m = talk.extract(d, fs, light); a = np.load(os.path.join(d, '_work', 'raw.npy')); return fs, m, a, talk.listen(d, fs, a, fresh)


def listen(d):
    light = 'auto'; p = os.path.join(d, 'clip.json')
    if os.path.exists(p): light = load_clip(d).get('light', 'auto')
    fs, m, a, (words, lost) = prepare(d, light); db, thr = talk.loudness(a, SR)
    print(f'คลิปดิบยาว {m["n"] / FPS:.1f} วิ' + (f' จาก {len(fs)} ไฟล์ ต่อกันตามลำดับนี้' if len(fs) > 1 else ''))
    for f in m['files']:
        print(f'  {f["name"]} {f["w"]}×{f["h"]} เริ่มวินาทีที่ {f["at"]}')
        if f['w'] > f['h']: print('  ⚠ คลิปนี้ถ่ายแนวนอน จะถูกตัดซ้ายขวาออกมาก ดูใน frames.png ว่าหน้ายังอยู่ครบไหม ถ้าไม่ครบต้องถ่ายแนวตั้งใหม่')
        elif min(f['w'], f['h']) < 700: print('  ⚠ ไฟล์ความละเอียดต่ำ ภาพจะไม่คม ให้ขอไฟล์ต้นฉบับจากมือถือ (ส่งผ่านแชทมักถูกลดความชัด)')
    q = np.percentile(db, [8, 95])
    if q[1] < -38: print('  ⚠ เสียงพูดเบามาก ให้ผู้ใช้เปิดฟังว่าชัดพอไหม')
    if q[1] - q[0] < talk.NOISY: print('  ' + LOUD)
    unheard(lost)
    print('\nได้ยินว่า (วินาทีในคลิปดิบ):')
    for s, x, y in talk.sentences(words, db, thr): print(f'  {x:6.1f}–{y:5.1f}  {s}')
    # ภาพตัวอย่างจากช่วงที่พูด มีเส้นทุก 10% ไว้อ่านตำแหน่งหน้า
    w = os.path.join(d, '_work'); k = 8; at = [words[int((i + .5) * len(words) / k)] for i in range(k)]; cells = ''
    ln = ''.join(f'<i style="left:{q}%;top:0;width:1px;height:100%"></i><i style="top:{q}%;left:0;height:1px;width:100%"></i><b style="top:{q}%">{q}</b><b style="left:{q}%;top:0">{q}</b>' for q in range(10, 100, 10))
    for s, x, y in at:
        n = min(m['n'], int((x + y) / 2 * FPS) + 1); cells += f'<div class="c"><img src="{Path(w, "f", f"{n:06d}.jpg").as_uri()}">{ln}<em>{(x + y) / 2:.1f} วิ</em></div>'
    page_png(f'<div class="g">{cells}</div>', 1720, os.path.join(w, 'frames.png'), '.g{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:8px}.c{position:relative;font-size:15px}.c img{width:100%;display:block}.c i{position:absolute;background:#ffffffaa;box-shadow:0 0 1px #000}.c b,.c em{position:absolute;color:#fff;background:#000a;line-height:1.2;padding:0 3px}.c em{right:0;bottom:0;font-style:normal}')
    print('\n' + os.path.join(w, 'frames.png'))


# ---------- แผน ----------
SND = lambda k: sounds.LABEL[k][0] if k in sounds.LABEL else k
KIND = {'show': 'ภาพประกอบ', 'crash': 'ภาพรถชน', 'number': 'ตัวเลขใหญ่', 'bars': 'แท่งเทียบเงิน', 'list': 'รายการ', 'split': 'แบ่งจ่ายสองฝ่าย', 'photo': 'รูปของคุณ', 'custom': 'ภาพวาดเฉพาะเรื่อง'}
def mmss(t): return f'{int(t // 60)}:{t % 60:04.1f}'


def load(d):
    clip = load_clip(d); check_clip(clip); fs, m, a, (words, lost) = prepare(d, clip.get('light', 'auto')); cut = talk.cut(clip, words, a); cut['lost'] = lost; im = files(d, 'ภาพ', IMG_EXT)
    data = {'clip': clip, 'cut': cut, 'frames': Path(d, '_work', 'f').as_uri(), 'n': m['n'], 'images': {os.path.basename(f): data_uri(f) for f in im}, 'svgs': {os.path.basename(f): read_svg(f) for f in im if f.lower().endswith('.svg')}, 'logo': data_uri(os.path.join(ROOT, 'engine', 'logo.png')), 'sounds': list(sounds.read_all())}
    avs = [avatar.check_scene(x.get('avatar'), f'ช่วง {i + 1}') for i, x in enumerate(clip['scenes'])]      # ตัวการ์ตูน (Skill 4)
    data['avatar'] = avatar.payload(avs, voice_line(cut, a) if any(avs) else None, SR)
    return clip, cut, a, data


def shot_voice(a, s):
    """เสียงพูดของช็อตเดียว ยาวเท่าภาพ · มี speed (ผู้ใช้สั่งเร่ง) = เร็วขึ้นแต่โทนเสียงเท่าเดิม นอกนั้นเสียงดิบตรง ๆ"""
    U = SR // FPS; n = s['n'] * U
    if s.get('speed', 1) == 1: return a[s['a'] * U:s['a'] * U + n]
    x = np.asarray(a[s['a'] * U:(s['a'] + s['raw']) * U]); r = subprocess.run([FF, '-nostdin', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f"atempo={len(x) / n:.6f}", '-f', 'f32le', '-'], input=x.astype('<f4').tobytes(), capture_output=True)
    if r.returncode: say_error('เร่งเสียงไม่สำเร็จ: ' + r.stderr.decode('utf-8', 'replace')[-300:])
    y = np.frombuffer(r.stdout, '<f4').astype(np.float64)[:n]; return np.pad(y, (0, n - len(y)))


def voice_line(cut, a):
    """เสียงพูดเรียงตามคลิปใหม่ (ให้ปากตัวการ์ตูนขยับตาม) · แบบเดียวกับ mix_audio แต่ไม่จางรอยต่อ"""
    U = SR // FPS; sh = cut['shots']; n = max([round(s['t'] * FPS) * U + s['n'] * U for s in sh] or [0]); v = np.zeros(n)
    for s in sh: y = shot_voice(a, s); k = round(s['t'] * FPS) * U; v[k:k + len(y)] = y[:n - k]
    return v


def check(info):
    if info['problems']: say_error('มีจุดที่ต้องแก้ใน clip.json\n' + '\n'.join('  - ' + p for p in info['problems']))


def plan(d):
    clip, cut, a, data = load(d); s = Stage(data); info = s.info; warn = []; rows = ''; S = info['S']
    print(f'ก่อนตัด {cut["raw"]:.0f} วิ → หลังตัด {info["dur"]:.0f} วิ\n')
    with tempfile.TemporaryDirectory() as tmp:
        for i, (c, x, q) in enumerate(zip(clip['scenes'], cut['scenes'], S)):
            ph = x['phrases'] + [q['b']]; im = ''
            for j, t in enumerate((ph[0] + (ph[1] - ph[0]) * .75, q['b'] - .28) if len(ph) > 2 else (q['b'] - .28,)):
                f = os.path.join(tmp, f'{i}_{j}.jpg'); open(f, 'wb').write(s.shot(max(q['a'] + (.4 if c.get('trans') and q['b'] - q['a'] > .8 else .05), t))); im += f'<img src="{Path(f).as_uri()}">'
            say = re.sub(r'\*([^*]+)\*', r'<mark>\1</mark>', html.escape(' '.join(phrases(c)).replace('\n', ' '))); ks = list(dict.fromkeys(SND(z['kind']) for z in info['sfx'] if (z['at'] == i if z.get('at') is not None else q['a'] - .1 <= z['t'] < q['b'] - .1)))
            pic = KIND.get((c.get('pic') or {}).get('type'), '') if c.get('pic') else 'คุณพูด แล้วเป็นภาพวาดเต็มจอ' if c.get('full') else 'คุณพูดเต็มจอ'; av = avatar.describe((data.get('avatar') or {}).get('scenes', [None] * (i + 1))[i]); ex = (f'<p>เปลี่ยนภาพเข้า <b>{TRANS[c["trans"]]}</b></p>' if c.get('trans') else '') + (f'<p>ตัวการ์ตูน <b>{html.escape(av)}</b></p>' if av else '') + ''.join(f'<p>{n} <b>{html.escape(c[k])}</b></p>' for k, n in (('note', 'ข้อความเล็ก'), ('button', 'ปุ่ม')) if c.get(k))
            rows += f'<section><div class="im">{im}</div><div><h2>{i + 1}</h2><small>วินาทีที่ {q["a"]:.1f} ถึง {q["b"]:.1f}</small><p class="say">{say}</p><p>บนจอ <b>{pic}</b></p>{ex}<p>เสียงประกอบ <b>{" · ".join(ks) or "ไม่มี"}</b></p></div></section>'
            print(f'ช่วง {i + 1} [{q["a"]:.1f}–{q["b"]:.1f}] คลิปดิบ {x["from"][0]}–{x["from"][1]} ตรง {x["match"] * 100:.0f}%\n  สคริปต์: {" | ".join(phrases(c))}\n  ได้ยิน:   {x["heard"]}')
            if av: print(f'  ตัวการ์ตูน: {av}')
            for w in x['warn']: print('  ⚠ ' + w)
        if clip.get('end') is not False:
            f = os.path.join(tmp, 'e.jpg'); open(f, 'wb').write(s.shot(info['dur'] - .4)); rows += f'<section><div class="im"><img src="{Path(f).as_uri()}"></div><div><h2>จบ</h2><p class="say">จอปิดโลโก้ FairDee</p></div></section>'
        s.close(); dr = cut['dropped']; dl = ''.join(f'<li>นาทีที่ {mmss(x)} “{html.escape(t)}”</li>' for t, x, y in dr)
        out = os.path.join(d, 'แผนตัดต่อ.png')
        page_png(f'<header><h1>แผนตัดต่อ: {html.escape(str(clip["title"]))}</h1><p>คลิปเดิม {cut["raw"]:.0f} วินาที หลังตัดเหลือ <b>{info["dur"]:.0f} วินาที</b></p></header><main>{rows}</main><footer><h3>คำพูดที่ตัดทิ้ง</h3>{f"<ul>{dl}</ul>" if dl else "<p>ไม่มี ตัดแค่ช่วงเงียบ</p>"}</footer>', 1500, out,
                 'header,footer{padding:36px 44px;background:#e9eaf7}h1{margin:0;font-size:46px}header p{margin:4px 0 0;font-size:28px}main{padding:28px 44px;display:grid;grid-template-columns:1fr 1fr;gap:28px}section{display:grid;grid-template-columns:auto 1fr;gap:22px;border-bottom:2px solid #e9eaf7;padding-bottom:26px}.im{display:flex;gap:8px}.im img{width:176px;height:313px;border-radius:10px}h2{margin:0;font-size:34px;line-height:1.1}small{color:#62668a;font-size:20px}p{margin:8px 0}.say{font-size:28px;line-height:1.45;font-weight:600}mark{background:none;color:#c85d00}h3{margin:0}ul{margin:8px 0 0}footer li{overflow-wrap:anywhere}')
    if dr: print('\nคำพูดที่ตัดทิ้ง (วินาทีในคลิปดิบ):'); print('\n'.join(f'  {x:6.1f}–{y:5.1f}  {t}' for t, x, y in dr))
    print('\nเสียงประกอบ: ' + (' · '.join(f'{c["t"]:.1f} วิ {c["kind"]}' for c in info['sfx']) or 'ไม่มี'))
    unheard(cut['lost'])
    if cut['noisy']: print(LOUD)
    if info['dur'] > 63: print(f'⚠ คลิปยาว {info["dur"]:.0f} วิ เกินเป้า 45–60 วิ ให้ชวนผู้ใช้ตัดช่วงที่ไม่จำเป็น')
    check(info); load_sounds(info)
    json.dump(state(d, data), open(os.path.join(d, '_work', 'plan.json'), 'w', encoding='utf-8')); print('\n' + out)


def state(d, data):
    """ลายนิ้วมือของแผนที่ผู้ใช้เห็น: บท/ภาพ/คลิปเปลี่ยน ต้องให้ดูแผนใหม่"""
    k = json.dumps([data['clip'], data['cut']['shots'], talk.key_of(talk.raw_files(d)), sorted(data['images'].items())] + ([avatar.fingerprint(data['avatar'])] if data.get('avatar') else []), ensure_ascii=False, sort_keys=True, default=float); return hashlib.sha1(k.encode()).hexdigest()


# ---------- เสียง ----------
def read_wav(path):
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-i', path, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode: say_error('เปิดไฟล์เสียงไม่ได้: ' + os.path.basename(path))
    return np.frombuffer(r.stdout, np.float32).astype(np.float64).reshape(-1, 2)


def load_sounds(info):
    lib, got = sounds.read_all(), {}
    for k in {c['kind'] for c in info['sfx']}:
        x = read_wav(lib[k]) if k in lib else np.zeros((0, 2))
        if not len(x) or np.abs(x).max() < 1e-5: say_error(f'ไฟล์เสียงประกอบ "{k}" หายหรือไม่มีเสียง')
        got[k] = x
    return got


short, tidy = sounds.short, sounds.tidy


def mix_audio(clip, cut, a, info, frames, out):
    # เสียงพูดจากคลิปดิบตรง ๆ ไม่ผ่านตัวกรองใด ๆ · จางสั้น ๆ เฉพาะตรงรอยตัดกันเสียงแก๊ก
    U = SR // FPS; n = frames * U; v = np.zeros(n); f = int(.008 * SR); sh = cut['shots']
    end = lambda s: s['a'] + s.get('raw', s['n']); g = int(.0015 * SR)      # ภาพดิบต่อกันพอดี (แค่ความเร็วเปลี่ยน) จางแค่ 1.5 ms เสียงไม่วูบ
    for j, s in enumerate(sh):
        f0 = g if j and end(sh[j - 1]) == s['a'] else f; f1 = g if j + 1 < len(sh) and end(s) == sh[j + 1]['a'] else f
        y = shot_voice(a, s).astype(np.float64).copy(); y[:f0] *= np.linspace(0, 1, f0); y[-f1:] *= np.linspace(1, 0, f1); k = round(s['t'] * FPS) * U; y = y[:n - k]; v[k:k + len(y)] = y
    body = round(cut['body'] * FPS) * U; hp = v[:body].copy()
    F = np.fft.rfft(hp); F *= 1 / np.sqrt(1 + (150 / np.maximum(np.fft.rfftfreq(len(hp), 1 / SR), 1)) ** 4); ref = short(np.fft.irfft(F, len(hp)), 80); fx = np.zeros((n, 2))
    vol = clip.get('sfx_volume', 1)
    if vol > 0:
        got = load_sounds(info); items = []
        for c in info['sfx']:
            y = got[c['kind']]; y = y * 10 ** ((ref + LEVEL.get(c['kind'], -11 if c['kind'] in sounds.EXTRA and len(y) > 2 * SR else -6) + UP - short(y)) / 20) * vol      # ชุดใหม่ที่ยาว (ปรบมือ ลุ้น กลองรัว) ดังทั้งก้อน ใช้ -11
            i = int(c['t'] * SR)
            if i < n: items.append((i, y[:n - i], c['kind']))
        fx = tidy(v, items, ref)
    k = int(SR * .1); fx[-k:] *= np.linspace(1, 0, k)[:, None]
    # ตั้งความดังจากเสียงพูดอย่างเดียว แล้วกันยอดแตก
    e = subprocess.run([FF, '-nostdin', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=np.repeat(v[:body, None], 2, 1).astype('<f4').tobytes(), capture_output=True).stderr.decode('utf-8', 'replace')
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e); g = min(30.0, -16 - float(I[-1])) if I else 0
    r = subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', f'volume={g:.2f}dB,alimiter=limit=0.8:attack=2:release=60:level=false', '-ar', str(SR), '-ac', '2', '-c:a', 'aac', '-b:a', '192k', out], input=(v[:, None] + fx).astype('<f4').tobytes(), capture_output=True)
    if r.returncode: say_error('รวมเสียงไม่สำเร็จ: ' + r.stderr.decode('utf-8', 'replace')[-300:])


# ---------- วิดีโอ ----------
def worker(args):
    jf, a, b, out, tick = args; p = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--segment', jf, str(a), str(b), out], stdout=subprocess.PIPE, stderr=subprocess.STDOUT); log = []
    for l in p.stdout:
        l = l.decode('utf-8', 'replace').strip()
        if l.startswith('F '): tick()
        else: log.append(l)
    return p.wait(), '\n'.join(log)


def segment(jf, a, b, out):
    s = Stage(json.load(open(jf, encoding='utf-8')))
    p = subprocess.Popen([FF, '-nostdin', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '18',
                          '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-r', str(FPS), '-threads', '2', out], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(s.shot(f / FPS))
        if f % 10 == 0: print('F ', f, flush=True)
    p.stdin.close(); rc = p.wait(); s.close(); sys.exit(rc)


def video(d):
    clip, cut, a, data = load(d); s = Stage(data); info = s.info; s.close(); check(info); load_sounds(info)
    try: seen = json.load(open(os.path.join(d, '_work', 'plan.json'), encoding='utf-8'))
    except (OSError, ValueError): seen = None
    if seen != state(d, data): say_error('แผนเปลี่ยนไปหรือยังไม่เคยทำแผน ให้รัน plan แล้วส่งภาพแผนให้ผู้ใช้ตกลงก่อน')
    n = round(info['dur'] * FPS); k = max(1, min(4, (os.cpu_count() or 4) // 3, n // 45 or 1)); t0 = time.time(); done = [0, 0]; tmp = tempfile.mkdtemp()
    try:
        jf = os.path.join(tmp, 'd.json'); json.dump(data, open(jf, 'w', encoding='utf-8'), ensure_ascii=False, default=float); part = [round(n * i / k) for i in range(k + 1)]
        def tick():
            done[0] += 10; q = min(99, done[0] * 100 // n)
            if q >= done[1] + 20: done[1] = q // 20 * 20; print(f'กำลังทำวิดีโอ {done[1]}%', flush=True)
        with ThreadPoolExecutor(k) as ex:
            for rc, log in ex.map(worker, [(jf, part[i], part[i + 1], os.path.join(tmp, f'{i}.mp4'), tick) for i in range(k)]):
                if rc: say_error('ทำภาพไม่สำเร็จ: ' + log[-600:])
        open(os.path.join(tmp, 'l.txt'), 'w').write(''.join(f"file '{i}.mp4'\n" for i in range(k))); au = os.path.join(tmp, 'a.m4a'); mix_audio(clip, cut, a, info, n, au)
        od = os.path.join(d, 'วิดีโอ'); os.makedirs(od, exist_ok=True); name = re.sub(r'[\\/:*?"<>|\r\n]+', ' ', str(clip['title'])).strip(' .')[:60] or 'วิดีโอ'; out = os.path.join(od, name + '.mp4'); i = 2
        while os.path.exists(out): out = os.path.join(od, f'{name} ({i}).mp4'); i += 1
        r = subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'l.txt'), '-i', au, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-t', f'{n / FPS:.3f}', '-movflags', '+faststart', out], capture_output=True)
        if r.returncode: say_error('รวมวิดีโอไม่สำเร็จ: ' + r.stderr.decode('utf-8', 'replace')[-300:])
    finally: shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(os.path.join(d, '_work', 'f'), ignore_errors=True)      # ภาพทีละเฟรมกินที่มาก ต้องใช้อีกค่อยแตกใหม่
    print(f'เสร็จแล้ว ยาว {n / FPS:.1f} วิ ใช้เวลาทำ {time.time() - t0:.0f} วิ\n{out}')


def main():
    if sys.argv[1:2] == ['--segment']: return segment(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    d = clip_dir(); mode = sys.argv[2] if len(sys.argv) > 2 else ''
    if mode == 'listen': listen(d)
    elif mode == 'plan': plan(d)
    elif mode == 'video': video(d)
    elif mode == 'frame':
        try: at = max(0.0, float(sys.argv[3]))
        except (IndexError, ValueError): say_error('frame ต้องบอกวินาที เช่น frame 3.2')
        s = Stage(load(d)[3]); p = os.path.join(d, '_work', 'frame.png'); open(p, 'wb').write(s.shot(min(s.info['dur'], at), 'png')); i = s.info; s.close(); print(p); check(i)
    else: say_error('คำสั่งต้องเป็น listen, plan, frame หรือ video')


if __name__ == '__main__': main()
