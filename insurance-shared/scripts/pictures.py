"""ภาพประกอบจาก Google (Skill 5) ใช้ร่วมกับ Skill 1–2 (Skill 3 ไม่ใส่ภาพเสริม) · กติกาใช้งานอยู่ใน <SHARED>\\pictures.md
Claude ค้น Google รูปภาพ (ตัวกรองครีเอทีฟคอมมอนส์) ในเบราว์เซอร์ของตัวเอง แล้วส่งภาพที่คัดได้ให้คำสั่งนี้
python pictures.py offer <คลิป> <ฉาก> "<คำค้น>" "<ลิงก์ภาพ> | <หน้าต้นทาง> | <สัญญาอนุญาต> | <ผู้สร้าง>" ...   (1–4 ภาพ) → หน้า เลือกภาพ.html
python pictures.py show <คลิป>                    เปิดหน้าเลือกภาพบนจอผู้ใช้ (ทำหลัง offer ครบทุกฉาก)
python pictures.py pick <คลิป> <ฉาก> <เลขภาพ>               ภาพที่ผู้ใช้เลือก → โฟลเดอร์ ภาพ (ชื่อ ฉาก<N>.jpg) + จดที่มา
python pictures.py add <คลิป> "<ไฟล์หรือลิงก์ภาพ>" [ชื่อ]   ภาพที่ผู้ใช้หามาเอง → โฟลเดอร์ ภาพ + จดที่มา
โหลดภาพมาเก็บในเครื่อง ไม่ดึงจากเว็บตอนทำวิดีโอ"""
import sys, os, json, re, shutil, html, datetime, base64, subprocess, http.client, urllib.request, urllib.parse, urllib.error
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError): pass

N = 4                       # ตัวเลือกต่อฉาก (ผู้ใช้เลือก 16 ธ.ค.: 3–4 ตัวเลือก)
MAX = 25 * 1024 * 1024
OK_LICENSE = re.compile(r'(CC0|CC[- ]?BY(-SA)?|public domain|สาธารณสมบัติ)( ?\d(\.\d)?)?( \w+)?', re.I)   # ใช้ได้เท่านี้ (ไม่มี NC / ND)
NET = (urllib.error.URLError, http.client.HTTPException, OSError, ValueError)
UA = {'User-Agent': 'insurance-video/1.0 (image download for a personal video project)'}


def fail(msg): print('\nต้องแก้: ' + msg); sys.exit(1)


def get(url, head=None, limit=MAX):
    url = urllib.parse.quote(url.strip(), safe=":/?#[]@!$&'()*+,;=%~")      # ช่องว่าง/อักษรไทยในลิงก์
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


def site(u):
    try: return urllib.parse.urlparse(u).hostname.removeprefix('www.') or ''
    except (ValueError, AttributeError): return ''


def txt(x): return str(x) if isinstance(x, (str, int, float)) and not isinstance(x, bool) else ''


def clip(d):
    d = os.path.abspath(d)
    if not os.path.isfile(os.path.join(d, 'clip.json')): fail(f'ไม่พบคลิปที่ {d}')
    return d


def scene_no(s):
    try: n = int(s); assert n >= 1; return n
    except (ValueError, AssertionError): fail(f'เลขฉาก "{s}" ต้องเป็นเลข 1 ขึ้นไป')


def says(d):
    try: return [txt(x.get('say')) if isinstance(x, dict) else '' for x in json.load(open(os.path.join(d, 'clip.json'), encoding='utf-8')).get('scenes', [])]
    except (OSError, ValueError, AttributeError): return []


def ffmpeg():
    try:
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: return shutil.which('ffmpeg')


def thumb(f, rel):
    """ภาพย่อฝังในหน้า (data:) หน้าเลือกภาพจึงเห็นภาพแม้เปิดในช่องดูไฟล์ของแอปที่ไม่โหลดไฟล์ข้าง ๆ (ผู้ใช้เจอ 16 ธ.ค.)"""
    ff = ffmpeg()
    if ff and os.path.isfile(f):
        try:
            r = subprocess.run([ff, '-v', 'error', '-i', f, '-vf', 'scale=640:-2', '-frames:v', '1', '-q:v', '5', '-f', 'image2pipe', '-c:v', 'mjpeg', '-'], capture_output=True, timeout=60)
            if r.returncode == 0 and r.stdout[:3] == b'\xff\xd8\xff': return 'data:image/jpeg;base64,' + base64.b64encode(r.stdout).decode()
        except (OSError, subprocess.SubprocessError): pass
    try:
        if os.path.getsize(f) <= 10 * 1024 * 1024:
            mime = {'.jpg': 'jpeg', '.png': 'png', '.webp': 'webp'}.get(os.path.splitext(f)[1].lower(), 'jpeg')
            return f'data:image/{mime};base64,' + base64.b64encode(open(f, 'rb').read()).decode()
    except OSError: pass
    return urllib.parse.quote(rel)


def page(d):
    w = os.path.join(d, '_work', 'ค้นภาพ'); sy = says(d); rows = ''
    for f in sorted((f for f in os.listdir(w) if re.fullmatch(r'ฉาก(\d+)\.json', f)), key=lambda f: int(re.sub(r'\D', '', f))):
        n = int(re.sub(r'\D', '', f))
        try: cs = json.load(open(os.path.join(w, f), encoding='utf-8')); assert isinstance(cs, dict)
        except (OSError, ValueError, AssertionError): continue
        cards = ''.join(f'<figure data-s="{n}" data-k="{k + 1}" tabindex="0"><b>{k + 1}</b><i>✓ เลือกแล้ว</i><img src="{html.escape(thumb(os.path.join(w, os.path.basename(txt(c.get("file")))), "_work/ค้นภาพ/" + txt(c.get("file"))))}"><figcaption>{html.escape(txt(c.get("site")))} · {html.escape(txt(c.get("license")))} · {html.escape(txt(c.get("by")))}</figcaption></figure>' for k, c in enumerate(cs.get('options', [])) if isinstance(c, dict))
        say = html.escape(re.sub(r'[*|]', ' ', sy[n - 1]) if n <= len(sy) else '')
        rows += f'<section><h2>ฉาก {n}</h2><p class="say">{say}</p><p class="q">ค้นว่า: {html.escape(txt(cs.get("q")))}</p><div class="row">{cards}<figure class="none" data-s="{n}" data-k="หาใหม่" tabindex="0"><i>✓ เลือกแล้ว</i><span>ไม่ชอบสักภาพ<br>ให้หาใหม่</span></figure></div></section>'
    css = 'body{font-family:Tahoma,sans-serif;background:#f3f5fb;margin:0;color:#1b2340}header{background:#1f4fa3;color:#fff;padding:18px 28px}h1{margin:0;font-size:26px}header p{margin:6px 0 0}section{background:#fff;margin:18px 28px;padding:16px 20px;border-radius:14px}h2{color:#f08a24;margin:0}.say{font-size:18px;margin:6px 0}.q{color:#778;margin:0 0 10px;font-size:13px}.row{display:flex;gap:14px;flex-wrap:wrap}figure{margin:0;width:260px;position:relative}figure img{width:260px;height:180px;object-fit:cover;border-radius:10px;display:block}figure b{position:absolute;left:8px;top:8px;background:#f08a24;color:#fff;border-radius:50%;width:38px;height:38px;display:grid;place-items:center;font-size:22px}figcaption{font-size:12px;color:#667;margin-top:4px}figure{cursor:pointer;border:5px solid transparent;border-radius:14px;padding:3px}figure:hover{border-color:#f6c08a}figure.on{border-color:#f08a24;background:#fff3e6}figure i{display:none;position:absolute;right:10px;top:10px;background:#1f4fa3;color:#fff;font-style:normal;padding:4px 10px;border-radius:20px;font-size:15px}figure.on i{display:block}figure.none{width:170px;display:grid;place-items:center;background:#eef1f8;min-height:180px;text-align:center;font-size:17px;color:#445}body{padding-bottom:220px}#bar{position:fixed;left:0;right:0;bottom:0;background:#1b2340;color:#fff;padding:14px 28px;display:flex;gap:18px;align-items:center;flex-wrap:wrap;font-size:18px}#ans{flex:1;min-width:200px}#copy{font-size:22px;padding:14px 28px;border:0;border-radius:12px;background:#f08a24;color:#fff;cursor:pointer;font-family:inherit}#copy:disabled{background:#667;cursor:default}'
    js = ("const pick={},all=[...new Set([...document.querySelectorAll('figure')].map(f=>f.dataset.s))];"
          "const ans=document.getElementById('ans'),btn=document.getElementById('copy');"
          "function txt(){return all.filter(s=>pick[s]).map(s=>'ฉาก '+s+' '+(pick[s]==='หาใหม่'?'หาภาพใหม่':'เอาภาพ '+pick[s])).join(', ')}"
          "function draw(){const left=all.filter(s=>!pick[s]);ans.textContent=left.length?'กดเลือกให้ครบทุกฉาก (เหลือ ฉาก '+left.join(', ')+')':'ครบแล้ว กดปุ่มสีส้ม แล้วไปวางในแชท Claude (กด Ctrl+V แล้ว Enter)';btn.disabled=!all.length||!!left.length;if(!all.length)ans.textContent='ยังไม่มีภาพให้เลือก';btn.textContent='คัดลอกคำตอบ'}"
          "function sel(f){pick[f.dataset.s]=f.dataset.k;document.querySelectorAll('figure[data-s=\"'+f.dataset.s+'\"]').forEach(x=>x.classList.toggle('on',x===f));draw()}"
          "document.querySelectorAll('figure').forEach(f=>{f.onclick=()=>sel(f);f.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();sel(f)}}});"
          "function old(t){const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();let ok=false;try{ok=document.execCommand('copy')}catch(e){}a.remove();return ok}"
          "btn.onclick=async()=>{const t='เลือกภาพแล้ว: '+txt();let ok=false;try{await navigator.clipboard.writeText(t);ok=true}catch(e){ok=old(t)}"
          "if(ok){btn.textContent='คัดลอกแล้ว ✓';ans.textContent='ไปที่แชท Claude กด Ctrl+V แล้ว Enter ได้เลย'}else{ans.textContent='คัดลอกเองไม่ได้ พิมพ์ข้อความนี้ในแชท Claude: '+t}};draw();")
    p = os.path.join(d, 'เลือกภาพ.html')
    open(p, 'w', encoding='utf-8').write(f'<!doctype html><meta charset="utf-8"><title>เลือกภาพ</title><style>{css}</style><header><h1>เลือกภาพประกอบ</h1><p>กดภาพที่ชอบ ฉากละ 1 ภาพ (กดซ้ำเปลี่ยนได้) · ไม่ชอบสักภาพ กดช่อง "ให้หาใหม่" · ครบแล้วกดปุ่มสีส้มข้างล่าง</p></header>{rows}<div id="bar"><span id="ans"></span><button id="copy">คัดลอกคำตอบ</button></div><script>{js}</script>')
    return p


def offer(d, n, q, *items):
    d = clip(d); n = scene_no(n); q = q.strip(); sy = says(d)
    if sy and n > len(sy): fail(f'คลิปนี้มี {len(sy)} ฉาก ไม่มีฉาก {n}')
    if not 1 <= len(items) <= N: fail(f'ส่งภาพได้ 1 ถึง {N} ภาพต่อฉาก')
    got, err = [], []
    for k, it in enumerate(items, 1):
        p = [x.strip() for x in it.split('|')]
        if len(p) != 4 or not all(re.match(r'https?://', x, re.I) for x in p[:2]) or not p[2]: fail(f'ภาพที่ {k} ต้องเป็น "<ลิงก์ภาพ> | <หน้าต้นทาง> | <สัญญาอนุญาต> | <ผู้สร้าง>" (ไม่รู้ผู้สร้าง ใส่ ไม่ระบุ)')
        if not OK_LICENSE.fullmatch(p[2]): err.append(f'ภาพที่ {k}: สัญญา "{p[2]}" ใช้ไม่ได้ (ใช้ได้แค่ CC0, Public domain, CC BY, CC BY-SA · ห้าม NC เพราะคลิปประกันเป็นงานขาย ห้าม ND) ตัดทิ้ง'); continue
        try: b = get(p[0])[0]; e = kind(b)
        except urllib.error.HTTPError as x: err.append(f'ภาพที่ {k}: เว็บไม่ให้โหลด ({x.code})'); continue
        except NET as x: err.append(f'ภาพที่ {k}: โหลดไม่ได้ ({x})'); continue
        if not e or e == '.gif': err.append(f'ภาพที่ {k}: ลิงก์นี้ไม่ใช่ภาพนิ่ง (jpg png webp)'); continue
        got.append(({'img': p[0], 'page': p[1], 'license': p[2], 'by': p[3] or 'ไม่ระบุ', 'site': site(p[1]), 'file': f'ฉาก{n}-{len(got) + 1}{e}'}, b))
    for x in err: print('หมายเหตุ ' + x)
    if not got: fail('ไม่ได้ภาพสักภาพ ค้นใหม่หรือเลือกภาพอื่นจาก Google')
    w = os.path.join(d, '_work', 'ค้นภาพ'); os.makedirs(w, exist_ok=True)
    for f in os.listdir(w):      # ได้ภาพใหม่แล้วจึงลบตัวเลือกเก่าของฉากนี้
        if f.startswith(f'ฉาก{n}-'): os.remove(os.path.join(w, f))
    for c, b in got: open(os.path.join(w, c['file']), 'wb').write(b)
    opts = [c for c, _ in got]
    json.dump({'q': q, 'options': opts}, open(os.path.join(w, f'ฉาก{n}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for i, c in enumerate(opts): print(f'{i + 1}. {c["site"]} · {c["license"]} · {c["by"]} → {os.path.join(w, c["file"])}')
    print(f'หน้าเลือกภาพ: {page(d)} (offer ครบทุกฉากแล้ว รัน show เพื่อเปิดให้ผู้ใช้)')


def note(d, name, line):
    """จดที่มาภาพไว้ใน ภาพ\\ที่มาภาพ.txt (ภาพเดิมชื่อเดียวกัน = แทนบรรทัดเดิม)"""
    p = os.path.join(d, 'ภาพ', 'ที่มาภาพ.txt'); old = open(p, encoding='utf-8-sig').read().splitlines() if os.path.isfile(p) else []
    base = os.path.splitext(name)[0]
    old = [l for l in old if not re.match(re.escape(base) + r'\.(jpg|jpeg|png|webp) · ', l)]      # ภาพเดิมชื่อนี้ทุกนามสกุล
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
    d = clip(d); n = scene_no(n); w = os.path.join(d, '_work', 'ค้นภาพ')
    try: cs = json.load(open(os.path.join(w, f'ฉาก{n}.json'), encoding='utf-8'))['options']; assert isinstance(cs, list)
    except (OSError, ValueError, KeyError, TypeError, AssertionError): fail(f'ฉาก {n} ยังไม่มีภาพให้เลือก ให้ค้นภาพแล้วรัน offer ก่อน')
    try: c = cs[int(k) - 1]; assert int(k) >= 1 and isinstance(c, dict)
    except (ValueError, IndexError, AssertionError): fail(f'ฉาก {n} มีภาพเลข 1 ถึง {len(cs)}')
    try: b = open(os.path.join(w, txt(c.get('file'))), 'rb').read()
    except OSError: fail('ไฟล์ภาพตัวเลือกหายไป ให้ค้นใหม่')
    src = os.path.join(d, 'ภาพ', 'ที่มาภาพ.txt')
    if os.path.isfile(src) and any(re.match(rf'ฉาก{n}\.\w+ · ผู้ใช้หามาเอง', l) for l in open(src, encoding='utf-8-sig')): print(f'หมายเหตุ ภาพ ฉาก{n} เดิมเป็นภาพที่ผู้ใช้หามาเอง ถูกแทนแล้ว')
    f = save(d, b, f'ฉาก{n}')
    note(d, f, f'Google รูปภาพ (ตัวกรองครีเอทีฟคอมมอนส์) · {txt(c.get("site"))} · {txt(c.get("page"))} · สัญญาอนุญาต: {txt(c.get("license"))} · ผู้สร้าง {txt(c.get("by"))}')
    print(f'ได้ภาพแล้ว: {os.path.join(d, "ภาพ", f)}\nชื่อที่ใส่ในบท: {f}\nเครดิต: ภาพ: {txt(c.get("by"))} / {txt(c.get("license"))} ({txt(c.get("site"))})')


def add(d, src, name=None):
    d = clip(d); src = src.strip().strip('"')
    if re.match(r'https?://', src, re.I):
        try: b, _ = get(src)
        except urllib.error.HTTPError as e: fail(f'เว็บไม่ให้โหลดภาพนี้ ({e.code}) ให้ผู้ใช้บันทึกภาพลงเครื่องแล้วลากไฟล์มาในแชทแทน')
        except NET as e: fail(f'โหลดลิงก์ไม่ได้ ({e})')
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


def main(a):
    if a[:1] == ['offer'] and len(a) >= 5: return offer(*a[1:])
    if a[:1] == ['show'] and len(a) == 2:
        d = clip(a[1]); p = os.path.join(d, 'เลือกภาพ.html')
        if not os.path.isfile(p): fail('ยังไม่มีหน้าเลือกภาพ รัน offer ก่อน')
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from show import show
        return 0 if show(page(d)) else 1
    if a[:1] == ['pick'] and len(a) == 4: return pick(*a[1:])
    if a[:1] == ['add'] and len(a) in (3, 4): return add(*a[1:])
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]) or 0)
