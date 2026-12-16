"""ภาพประกอบจากอินเทอร์เน็ต (Skill 5) ใช้ร่วมกับ Skill 1–3 · กติกาใช้งานอยู่ใน <SHARED>\\pictures.md
python pictures.py keys                                    เปิดไฟล์ให้ผู้ใช้วางคีย์ Pixabay / Pexels เอง
python pictures.py search <คลิป> <ฉาก> "<คำค้นภาษาอังกฤษ>" [wide|tall|any]   หาภาพ 4 ตัวเลือก → หน้า เลือกภาพ.html
python pictures.py pick <คลิป> <ฉาก> <เลขตัวเลือก>          โหลดภาพเต็มลงโฟลเดอร์ ภาพ (ชื่อ ฉาก<N>.jpg) + จดที่มา
python pictures.py add <คลิป> "<ไฟล์หรือลิงก์ภาพ>" [ชื่อ]   ภาพที่ผู้ใช้หามาเอง → โฟลเดอร์ ภาพ + จดที่มา
ใช้เฉพาะเว็บที่ให้ใช้ฟรีเชิงพาณิชย์ (Pixabay, Pexels) · โหลดมาเก็บในเครื่อง ไม่ดึงจากเว็บตอนทำวิดีโอ"""
import sys, os, json, re, time, hashlib, shutil, html, datetime, urllib.request, urllib.parse, urllib.error
from avatar import desktop

PIXABAY = os.environ.get('INSURANCE_VIDEO_PIXABAY_URL', 'https://pixabay.com/api/')
PEXELS = os.environ.get('INSURANCE_VIDEO_PEXELS_URL', 'https://api.pexels.com/v1/')
N = 4                       # ตัวเลือกต่อฉาก (ผู้ใช้เลือก 16 ธ.ค.: 3–4 ตัวเลือก)
DAY = 24 * 3600             # Pixabay ให้เก็บผลค้นไว้ 24 ชม. ไม่ค้นซ้ำถี่
MAX = 25 * 1024 * 1024
UA = {'User-Agent': 'insurance-video/1.0'}
KEYS_HEAD = '# วางคีย์ต่อท้ายเครื่องหมาย = แล้วกดบันทึก (Ctrl+S) · ได้คีย์ฟรีจาก pixabay.com/api/docs และ pexels.com/api (ต้องสมัครสมาชิกก่อน)\n'


def fail(msg): print('\nต้องแก้: ' + msg); sys.exit(1)


def root(): return os.environ.get('INSURANCE_VIDEO_CLIPS') or os.path.join(desktop(), 'คลิปประกัน')
def keys_file(): return os.environ.get('INSURANCE_VIDEO_PIC_KEYS') or os.path.join(root(), 'คีย์ค้นภาพ.txt')


def keys():
    p = keys_file(); k = {}
    if os.path.isfile(p):
        for l in open(p, encoding='utf-8-sig'):
            m = re.match(r'\s*(pixabay|pexels)\s*=\s*(\S+)', l, re.I)
            if m: k[m.group(1).lower()] = m.group(2)
    return k


def get(url, head=None, limit=MAX):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(head or {})}), timeout=30)
    b = r.read(limit + 1)
    if len(b) > limit: raise ValueError('ไฟล์ใหญ่เกินไป')
    return b, r.headers.get('Content-Type', '')


def kind(b):
    """ชนิดภาพจากหัวไฟล์จริง (ไม่เชื่อนามสกุลหรือที่เว็บบอก) · ไม่ใช่ภาพ = None"""
    if b[:3] == b'\xff\xd8\xff': return '.jpg'
    if b[:8] == b'\x89PNG\r\n\x1a\n': return '.png'
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP': return '.webp'
    if b[:6] in (b'GIF87a', b'GIF89a'): return '.gif'
    return None


def cached(d, key, fn):
    c = os.path.join(d, '_work', 'ค้นภาพ', 'จำผลค้น'); os.makedirs(c, exist_ok=True)
    f = os.path.join(c, hashlib.sha1(key.encode()).hexdigest()[:16] + '.json')
    if os.path.isfile(f) and time.time() - os.path.getmtime(f) < DAY:
        try: return json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError): os.remove(f)
    r = fn()
    if r: json.dump(r, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
    return r


def txt(x): return str(x) if isinstance(x, (str, int, float)) and not isinstance(x, bool) else ''


def items(r, k):
    """รายการผลค้นจากเว็บ (ข้อมูลผิดรูปแบบ = ว่าง) เอาเฉพาะรายการที่มีลิงก์ภาพ"""
    v = r.get(k) if isinstance(r, dict) else None
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def option(site, id, page, by, small, big, w, h, about):
    if not (isinstance(small, str) and small.startswith('http') and isinstance(big, str) and big.startswith('http')): return None
    return {'site': site, 'id': txt(id), 'page': txt(page), 'by': txt(by), 'small': small, 'big': big, 'w': txt(w), 'h': txt(h), 'about': txt(about)}


def from_pixabay(key, q, orient, n):
    o = {'wide': 'horizontal', 'tall': 'vertical'}.get(orient, 'all')
    u = PIXABAY + '?' + urllib.parse.urlencode({'key': key, 'q': q[:100], 'image_type': 'photo', 'orientation': o, 'safesearch': 'true', 'per_page': max(3, n)})
    got = [option('Pixabay', h.get('id'), h.get('pageURL'), h.get('user'), h.get('webformatURL') or h.get('previewURL'), h.get('largeImageURL') or h.get('webformatURL'), h.get('imageWidth'), h.get('imageHeight'), h.get('tags')) for h in items(json.loads(get(u)[0]), 'hits')]
    return [x for x in got if x][:n]


def from_pexels(key, q, orient, n):
    p = {'query': q[:100], 'per_page': n}
    if orient in ('wide', 'tall'): p['orientation'] = {'wide': 'landscape', 'tall': 'portrait'}[orient]
    got = []
    for x in items(json.loads(get(PEXELS + 'search?' + urllib.parse.urlencode(p), {'Authorization': key})[0]), 'photos'):
        sr = x.get('src') if isinstance(x.get('src'), dict) else {}
        got.append(option('Pexels', x.get('id'), x.get('url'), x.get('photographer'), sr.get('medium'), sr.get('large2x') or sr.get('large'), x.get('width'), x.get('height'), x.get('alt')))
    return [x for x in got if x][:n]


def fresh(c, k):
    """ลิงก์ภาพของ Pixabay ใช้ได้แค่ 24 ชม. → ขอลิงก์ใหม่จากเลขภาพ"""
    if c['site'] == 'Pixabay':
        h = items(json.loads(get(PIXABAY + '?' + urllib.parse.urlencode({'key': k['pixabay'], 'id': c['id']}))[0]), 'hits')[0]
        return h.get('largeImageURL') or h['webformatURL']
    return json.loads(get(PEXELS + f'photos/{int(c["id"])}', {'Authorization': k['pexels']})[0])['src']['large2x']


def clip(d):
    d = os.path.abspath(d)
    if not os.path.isfile(os.path.join(d, 'clip.json')): fail(f'ไม่พบคลิปที่ {d}')
    return d


def scene_no(s):
    try: n = int(s); assert n >= 1; return n
    except (ValueError, AssertionError): fail(f'เลขฉาก "{s}" ต้องเป็นเลข 1 ขึ้นไป')


def says(d):
    try: return [x.get('say', '') if isinstance(x, dict) else '' for x in json.load(open(os.path.join(d, 'clip.json'), encoding='utf-8')).get('scenes', [])]
    except (OSError, ValueError, AttributeError): return []


def page(d):
    w = os.path.join(d, '_work', 'ค้นภาพ'); sy = says(d); rows = ''
    for f in sorted((f for f in os.listdir(w) if re.fullmatch(r'ฉาก(\d+)\.json', f)), key=lambda f: int(re.sub(r'\D', '', f))):
        n = int(re.sub(r'\D', '', f))
        try: cs = json.load(open(os.path.join(w, f), encoding='utf-8')); assert isinstance(cs, dict)
        except (OSError, ValueError, AssertionError): continue
        cards = ''.join(f'<figure><b>{k + 1}</b><img src="_work/ค้นภาพ/{html.escape(urllib.parse.quote(txt(c.get("file"))))}"><figcaption>{html.escape(txt(c.get("site")))} · {html.escape(txt(c.get("by")))}</figcaption></figure>' for k, c in enumerate(cs.get('options', [])) if isinstance(c, dict))
        say = html.escape(re.sub(r'[*|]', ' ', sy[n - 1]) if n <= len(sy) else '')
        rows += f'<section><h2>ฉาก {n}</h2><p class="say">{say}</p><p class="q">ค้นว่า: {html.escape(txt(cs.get("q")))}</p><div class="row">{cards}</div></section>'
    css = 'body{font-family:Tahoma,sans-serif;background:#f3f5fb;margin:0;color:#1b2340}header{background:#1f4fa3;color:#fff;padding:18px 28px}h1{margin:0;font-size:26px}header p{margin:6px 0 0}section{background:#fff;margin:18px 28px;padding:16px 20px;border-radius:14px}h2{color:#f08a24;margin:0}.say{font-size:18px;margin:6px 0}.q{color:#778;margin:0 0 10px;font-size:13px}.row{display:flex;gap:14px;flex-wrap:wrap}figure{margin:0;width:260px;position:relative}figure img{width:260px;height:180px;object-fit:cover;border-radius:10px;display:block}figure b{position:absolute;left:8px;top:8px;background:#f08a24;color:#fff;border-radius:50%;width:38px;height:38px;display:grid;place-items:center;font-size:22px}figcaption{font-size:12px;color:#667;margin-top:4px}'
    p = os.path.join(d, 'เลือกภาพ.html')
    open(p, 'w', encoding='utf-8').write(f'<!doctype html><meta charset="utf-8"><title>เลือกภาพ</title><style>{css}</style><header><h1>เลือกภาพประกอบ</h1><p>บอก Claude ว่าฉากไหนเอาภาพเลขไหน เช่น "ฉาก 2 เอาภาพ 3" · ไม่ชอบสักภาพ บอกให้หาใหม่ได้</p></header>{rows}')
    return p


def search(d, n, q, orient='any'):
    d = clip(d); n = scene_no(n); q = q.strip(); sy = says(d)
    if sy and n > len(sy): fail(f'คลิปนี้มี {len(sy)} ฉาก ไม่มีฉาก {n}')
    if not q: fail('ต้องใส่คำค้น')
    if orient not in ('wide', 'tall', 'any'): fail('ทิศภาพต้องเป็น wide, tall หรือ any')
    k = keys()
    if not k: fail(f'ยังไม่มีคีย์ค้นภาพ ให้รัน keys แล้วบอกผู้ใช้สมัครและวางคีย์ในไฟล์ {keys_file()}')
    want = {'pixabay': N, 'pexels': N} if len(k) == 1 else {'pixabay': N - N // 2, 'pexels': N // 2}
    got, err = [], []
    for site, fn in (('pixabay', from_pixabay), ('pexels', from_pexels)):
        if site not in k: continue
        try: got += cached(d, f'{site}|{q}|{orient}|{want[site]}', lambda: fn(k[site], q, orient, want[site]))
        except urllib.error.HTTPError as e: err.append(f'{site}: ' + ('คีย์ไม่ถูกต้อง ให้ผู้ใช้ตรวจคีย์ในไฟล์อีกครั้ง' if e.code in (400, 401, 403) else 'ค้นถี่เกินไป รอ 1 นาทีแล้วลองใหม่' if e.code == 429 else f'เว็บตอบผิดพลาด ({e.code})'))
        except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError, AttributeError) as e: err.append(f'{site}: ต่ออินเทอร์เน็ตไม่ได้หรือข้อมูลผิดรูปแบบ ({e})')
    w = os.path.join(d, '_work', 'ค้นภาพ'); os.makedirs(w, exist_ok=True)
    opts = []
    for c in got:
        try: b = get(c['small'])[0]; e = kind(b)
        except (urllib.error.URLError, OSError, ValueError): continue
        if e and e != '.gif': c['file'] = f'ฉาก{n}-{len(opts) + 1}{e}'; opts.append((c, b))
    for x in err: print('หมายเหตุ ' + x)
    if opts:      # ได้ตัวเลือกใหม่แล้วจึงลบของเก่า (ค้นไม่สำเร็จ = ตัวเลือกเดิมยังอยู่ครบ)
        for f in os.listdir(w):
            if f.startswith(f'ฉาก{n}-'): os.remove(os.path.join(w, f))
        for c, b in opts: open(os.path.join(w, c['file']), 'wb').write(b)
        opts = [c for c, _ in opts]
    if not opts: fail(f'ไม่เจอภาพของ "{q}" ลองคำค้นภาษาอังกฤษที่กว้างขึ้น' if not err else 'ค้นไม่สำเร็จ ดูหมายเหตุด้านบน')
    json.dump({'q': q, 'orient': orient, 'options': opts}, open(os.path.join(w, f'ฉาก{n}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for i, c in enumerate(opts): print(f'{i + 1}. {c["site"]} · {c["by"]} · {c["w"]}×{c["h"]} · {c["about"]} → {os.path.join(w, c["file"])}')
    print(f'หน้าเลือกภาพ: {page(d)}')


def note(d, name, line):
    """จดที่มาภาพไว้ใน ภาพ\\ที่มาภาพ.txt (ภาพเดิมชื่อเดียวกัน = แทนบรรทัดเดิม)"""
    p = os.path.join(d, 'ภาพ', 'ที่มาภาพ.txt'); old = open(p, encoding='utf-8-sig').read().splitlines() if os.path.isfile(p) else []
    old = [l for l in old if not l.startswith(name + ' · ')]
    open(p, 'w', encoding='utf-8').write('\n'.join(old + [f'{name} · {line} · จดเมื่อ {datetime.date.today():%d/%m/%Y}']) + '\n')


def save(d, b, name):
    e = kind(b)
    if not e: fail('ไฟล์นี้ไม่ใช่ภาพ (ใช้ได้ jpg png webp) ถ้าเป็นลิงก์หน้าเว็บ ให้ผู้ใช้คลิกขวาที่ภาพ เลือก "คัดลอกที่อยู่รูปภาพ" หรือบันทึกภาพลงเครื่องแล้วลากไฟล์มาในแชท')
    if e == '.gif': fail('ตอนนี้ยังใช้ภาพเคลื่อนไหว (GIF) ไม่ได้ ใช้ภาพนิ่ง jpg png webp')
    os.makedirs(os.path.join(d, 'ภาพ'), exist_ok=True)
    base = name
    for x in ('.jpg', '.png', '.webp'):
        f = os.path.join(d, 'ภาพ', base + x)
        if x != e and os.path.isfile(f): os.remove(f)
    f = base + e; open(os.path.join(d, 'ภาพ', f), 'wb').write(b); return f


def pick(d, n, k):
    d = clip(d); n = scene_no(n); w = os.path.join(d, '_work', 'ค้นภาพ', f'ฉาก{n}.json')
    if not os.path.isfile(w): fail(f'ฉาก {n} ยังไม่ได้ค้นภาพ ให้รัน search ก่อน')
    cs = json.load(open(w, encoding='utf-8'))['options']
    try: c = cs[int(k) - 1]; assert int(k) >= 1
    except (ValueError, IndexError, AssertionError): fail(f'ฉาก {n} มีภาพเลข 1 ถึง {len(cs)}')
    try: b = get(c['big'])[0]
    except (urllib.error.URLError, OSError, ValueError):
        try: b = get(fresh(c, keys()))[0]
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError, TypeError, AttributeError): fail('โหลดภาพเต็มไม่สำเร็จ (ภาพอาจถูกลบจากเว็บ) ให้เลือกภาพอื่นหรือค้นใหม่')
    f = save(d, b, f'ฉาก{n}')
    note(d, f, f'{c["site"]} · ผู้ถ่าย {c["by"]} · {c["page"]} · ใช้ฟรีตามสัญญาอนุญาตของ {c["site"]} ไม่ต้องใส่เครดิตในคลิป')
    print(f'ได้ภาพแล้ว: {os.path.join(d, "ภาพ", f)}\nชื่อที่ใส่ในบท: {f}')


def add(d, src, name=None):
    d = clip(d); src = src.strip().strip('"')
    if re.match(r'https?://', src, re.I):
        try: b, _ = get(src)
        except urllib.error.HTTPError as e: fail(f'เว็บไม่ให้โหลดภาพนี้ ({e.code}) ให้ผู้ใช้บันทึกภาพลงเครื่องแล้วลากไฟล์มาในแชทแทน')
        except (urllib.error.URLError, OSError, ValueError) as e: fail(f'โหลดลิงก์ไม่ได้ ({e})')
        where = src
    else:
        if not os.path.isfile(src): fail(f'ไม่พบไฟล์ {src}')
        if os.path.getsize(src) > MAX: fail('ไฟล์ภาพใหญ่เกิน 25 MB')
        b = open(src, 'rb').read(); where = 'ไฟล์ของผู้ใช้ ' + os.path.basename(src)
    name = name or os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(src).path) if '://' in src else src)
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f\x7f]', '', os.path.splitext(name)[0]).strip(' .') or 'ภาพผู้ใช้'
    taken = lambda x: any(os.path.isfile(os.path.join(d, 'ภาพ', x + e)) for e in ('.jpg', '.png', '.webp', '.jpeg', '.svg'))
    base, k = name, 2
    while taken(name): name = f'{base} ({k})'; k += 1      # ไม่ทับภาพที่มีอยู่ (เช่น ฉาก1 ที่เลือกจากเว็บ)
    f = save(d, b, name)
    note(d, f, f'ผู้ใช้หามาเอง · {where} · ผู้ใช้ตรวจสิทธิ์การใช้เอง')
    print(f'ได้ภาพแล้ว: {os.path.join(d, "ภาพ", f)}\nชื่อที่ใส่ในบท: {f}')


def open_keys():
    p = keys_file(); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.isfile(p): open(p, 'w', encoding='utf-8').write(KEYS_HEAD + 'pixabay=\npexels=\n')
    k = keys(); print(f'KEYS_FILE {p}\nมีคีย์: {", ".join(sorted(k)) or "ยังไม่มี"}')
    if '--open' in sys.argv and hasattr(os, 'startfile'): os.startfile(p)


def main(a):
    try:
        if a[:1] == ['keys']: return open_keys()
        if a[:1] == ['search'] and len(a) in (4, 5): return search(*a[1:])
        if a[:1] == ['pick'] and len(a) == 4: return pick(*a[1:])
        if a[:1] == ['add'] and len(a) in (3, 4): return add(*a[1:])
    except KeyboardInterrupt: raise
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]) or 0)
