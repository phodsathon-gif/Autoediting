"""ภาพประกอบจาก Google (Skill 5) ใช้ร่วมกับ Skill 1–2 (Skill 3 ไม่ใส่ภาพเสริม) · กติกาใช้งานอยู่ใน <SHARED>\\pictures.md
Claude ค้น Google รูปภาพ (ตัวกรองครีเอทีฟคอมมอนส์) ในเบราว์เซอร์ของตัวเอง แล้วส่งภาพที่คัดได้ให้คำสั่งนี้
python pictures.py offer <คลิป> <ฉาก> "<คำค้น>" "<ลิงก์ภาพ> | <หน้าต้นทาง> | <สัญญาอนุญาต> | <ผู้สร้าง>" ...   (1–4 ภาพ) → หน้า เลือกภาพ.html
python pictures.py ask <คลิป> [นาที]              เปิดหน้าเลือกภาพ รอผู้ใช้กด "ส่งคำตอบ" แล้วพิมพ์คำตอบ (รันแบบเบื้องหลัง · ทำหลัง offer ครบทุกฉาก)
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
    """หน้าเลือกภาพ: ฟอร์มธรรมดา กดเลือกได้แม้ไม่รันสคริปต์ · เปิดผ่าน ask = ปุ่ม "ส่งคำตอบ" ส่งกลับให้ Claude ทันที (ผู้ใช้สั่ง 16 ธ.ค.) · เปิดเป็นไฟล์ = ปุ่มคัดลอกแทน"""
    w = os.path.join(d, '_work', 'ค้นภาพ'); sy = says(d); rows = ''
    for f in sorted((f for f in os.listdir(w) if re.fullmatch(r'ฉาก(\d+)\.json', f)), key=lambda f: int(re.sub(r'\D', '', f))):
        n = int(re.sub(r'\D', '', f))
        try: cs = json.load(open(os.path.join(w, f), encoding='utf-8')); assert isinstance(cs, dict)
        except (OSError, ValueError, AssertionError): continue
        opts = [c for c in cs.get('options', []) if isinstance(c, dict)]
        cards = ''.join(f'<label class="fig"><input type="radio" name="s{n}" value="{k + 1}"{" required" if k == 0 else ""}><b>{k + 1}</b><i>✓ เลือกแล้ว</i><img src="{html.escape(thumb(os.path.join(w, os.path.basename(txt(c.get("file")))), "_work/ค้นภาพ/" + txt(c.get("file"))))}"><span class="cap">{html.escape(txt(c.get("site")))} · {html.escape(txt(c.get("license")))} · {html.escape(txt(c.get("by")))}</span></label>' for k, c in enumerate(opts))
        say = html.escape(re.sub(r'[*|]', ' ', sy[n - 1]) if n <= len(sy) else '')
        rows += f'<section><h2>ฉาก {n}</h2><p class="say">{say}</p><p class="q">ค้นว่า: {html.escape(txt(cs.get("q")))}</p><div class="row">{cards}<label class="fig none"><input type="radio" name="s{n}" value="new"{"" if opts else " required"}><i>✓ เลือกแล้ว</i><span>ไม่ชอบสักภาพ<br>ให้หาใหม่</span></label></div></section>'
    css = ('body{font-family:Tahoma,sans-serif;background:#f3f5fb;margin:0;color:#1b2340;padding-bottom:200px}header{background:#1f4fa3;color:#fff;padding:18px 28px}h1{margin:0;font-size:26px}header p{margin:6px 0 0}'
           'section{background:#fff;margin:18px 28px;padding:16px 20px;border-radius:14px}h2{color:#f08a24;margin:0}.say{font-size:18px;margin:6px 0}.q{color:#778;margin:0 0 10px;font-size:13px}.row{display:flex;gap:14px;flex-wrap:wrap}'
           '.fig{display:block;width:260px;position:relative;cursor:pointer;border:5px solid transparent;border-radius:14px;padding:3px}.fig:hover{border-color:#f6c08a}.fig input{position:absolute;left:50%;top:50%;opacity:0;width:1px;height:1px}'
           '.fig img{width:260px;height:180px;object-fit:cover;border-radius:10px;display:block}.fig b{position:absolute;left:8px;top:8px;background:#f08a24;color:#fff;border-radius:50%;width:38px;height:38px;display:grid;place-items:center;font-size:22px}'
           '.cap{display:block;font-size:12px;color:#667;margin-top:4px}.fig i{display:none;position:absolute;right:10px;top:10px;background:#1f4fa3;color:#fff;font-style:normal;padding:4px 10px;border-radius:20px;font-size:15px;z-index:1}'
           '.fig.none{width:170px;display:grid;place-items:center;background:#eef1f8;min-height:180px;text-align:center;font-size:17px;color:#445}'
           '.fig:has(input:checked){border-color:#f08a24;background:#fff3e6}.fig:has(input:checked) i{display:block}.fig:has(input:focus-visible){outline:3px solid #1f4fa3}'
           '#bar{position:fixed;left:0;right:0;bottom:0;background:#1b2340;color:#fff;padding:14px 28px;display:flex;gap:18px;align-items:center;flex-wrap:wrap;font-size:18px}#hint{flex:1;min-width:200px}'
           '#send{font-size:22px;padding:14px 28px;border:0;border-radius:12px;background:#f08a24;color:#fff;cursor:pointer;font-family:inherit}#send:disabled{background:#667;cursor:default}')
    js = ("const f=document.forms[0],btn=document.getElementById('send'),hint=document.getElementById('hint'),file=location.protocol==='file:',"
          "all=[...new Set([...f.querySelectorAll('input')].map(i=>i.name))];"
          "function txt(){return all.map(n=>{const c=f.querySelector('input[name=\"'+n+'\"]:checked'),s=n.slice(1);return c?'ฉาก '+s+' '+(c.value==='new'?'หาภาพใหม่':'เอาภาพ '+c.value):''}).filter(Boolean).join(', ')}"
          "function draw(){const left=all.filter(n=>!f.querySelector('input[name=\"'+n+'\"]:checked')).map(n=>n.slice(1));btn.disabled=!all.length||!!left.length;"
          "btn.textContent=file?'คัดลอกคำตอบ':'ส่งคำตอบให้ Claude';hint.textContent=!all.length?'ยังไม่มีภาพให้เลือก':left.length?'กดเลือกให้ครบทุกฉาก (เหลือ ฉาก '+left.join(', ')+')':file?'ครบแล้ว กดปุ่มสีส้ม แล้วไปวางในแชท Claude (Ctrl+V แล้ว Enter)':'ครบแล้ว กดปุ่มสีส้ม Claude จะทำต่อให้เอง'}"
          "f.addEventListener('change',draw);"
          "function old(t){const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();let ok=false;try{ok=document.execCommand('copy')}catch(e){}a.remove();return ok}"
          "f.addEventListener('submit',async e=>{if(!file)return;e.preventDefault();const t='เลือกภาพแล้ว: '+txt();let ok=false;try{await navigator.clipboard.writeText(t);ok=true}catch(x){ok=old(t)}"
          "if(ok){btn.textContent='คัดลอกแล้ว ✓';hint.textContent='ไปที่แชท Claude กด Ctrl+V แล้ว Enter ได้เลย'}else{hint.textContent='คัดลอกเองไม่ได้ พิมพ์ในแชท Claude: '+t}});draw();")
    p = os.path.join(d, 'เลือกภาพ.html')
    open(p, 'w', encoding='utf-8').write(f'<!doctype html><meta charset="utf-8"><title>เลือกภาพ</title><style>{css}</style><header><h1>เลือกภาพประกอบ</h1><p>กดภาพที่ชอบ ฉากละ 1 ภาพ (กดซ้ำเปลี่ยนได้) · ไม่ชอบสักภาพ กดช่อง "ให้หาใหม่" · ครบแล้วกดปุ่มสีส้มข้างล่าง</p></header>'
                                        f'<form method="post" action="/answer">{rows}<div id="bar"><span id="hint">เลือกให้ครบทุกฉาก แล้วกดปุ่มสีส้ม</span><button id="send" type="submit">ส่งคำตอบให้ Claude</button></div></form><script>{js}</script>')
    return p


def ask(d, minutes='55'):
    """เปิดหน้าเลือกภาพผ่านเซิร์ฟเวอร์ในเครื่อง (127.0.0.1 เท่านั้น) รอจนผู้ใช้กด "ส่งคำตอบ" แล้วพิมพ์คำตอบ · Claude รันแบบเบื้องหลัง พอผู้ใช้กดส่ง คำสั่งจบ Claude ทำต่อเอง"""
    import http.server, threading, time
    d = clip(d)
    if not os.path.isdir(os.path.join(d, '_work', 'ค้นภาพ')): fail('ยังไม่มีภาพให้เลือก รัน offer ก่อน')
    body = open(page(d), 'rb').read(); need = sorted(set(re.findall(r'name="s(\d+)"', body.decode('utf-8'))), key=int)
    if not need: fail('ยังไม่มีภาพให้เลือก รัน offer ก่อน')
    cnt = {s: len(re.findall(rf'name="s{s}" value="\d+"', body.decode('utf-8'))) for s in need}
    got = {}; ready = threading.Event(); lock = threading.Lock()
    def done_page(msg): return f'<!doctype html><meta charset="utf-8"><title>เลือกภาพ</title><body style="font-family:Tahoma,sans-serif;background:#f3f5fb;display:grid;place-items:center;height:90vh;margin:0"><div style="background:#fff;padding:40px 56px;border-radius:18px;text-align:center;font-size:22px">{msg}</div>'.encode('utf-8')

    class H(http.server.BaseHTTPRequestHandler):
        timeout = 15                                  # การเชื่อมต่อเปล่า/ส่งไม่ครบ ไม่ทำให้ค้าง
        def log_message(self, *a): pass
        def reply(self, b, code=200):
            self.send_response(code); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            if got: return self.reply(done_page('ส่งคำตอบไปแล้วครับ ✓<br><br>กลับไปที่แชท Claude ได้เลย'))
            self.reply(body) if urllib.parse.urlparse(self.path).path in ('/', '/index.html') else self.reply(b'', 404)
        def do_POST(self):
            if urllib.parse.urlparse(self.path).path != '/answer': return self.reply(b'', 404)
            try: n = min(int(self.headers.get('Content-Length') or 0), 100000)
            except ValueError: n = 0
            n = max(0, n)
            form = urllib.parse.parse_qs(self.rfile.read(n).decode('utf-8', 'replace'))
            ch = {s: (form.get('s' + s) or [''])[0] for s in need}
            miss = [s for s, v in ch.items() if not (v == 'new' or (re.fullmatch(r'[1-9][0-9]?', v) and int(v) <= cnt[s]))]
            if miss: return self.reply(done_page(f'ยังเลือกไม่ครบ (ฉาก {", ".join(miss)})<br><br><a href="/">กลับไปเลือกต่อ</a>'))
            with lock:
                if not got: got.update(ch); ready.set()
            self.reply(done_page('ส่งคำตอบให้ Claude แล้วครับ ✓<br><br>กลับไปที่แชทได้เลย Claude กำลังทำต่อให้'))

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; url = f'http://127.0.0.1:{srv.server_port}/'
    print(f'ปุ่มสำหรับแชท (ใส่ข้อความนี้ในคำตอบทุกครั้ง): [👉 กดตรงนี้เพื่อเปิดหน้าเลือกภาพ]({url})', flush=True)
    import webbrowser
    try: webbrowser.open(url); print('เปิดหน้าเลือกภาพบนจอผู้ใช้แล้ว รอผู้ใช้กด "ส่งคำตอบ"...', flush=True)
    except Exception: print('เปิดเองไม่ได้ ให้ผู้ใช้กดปุ่มในแชท', flush=True)
    try: end = time.time() + max(1, float(minutes)) * 60
    except ValueError: end = time.time() + 55 * 60
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ready.wait(max(1, end - time.time()))
    time.sleep(1.5)                                   # ให้หน้า "ส่งแล้ว" โหลดจบ
    srv.shutdown(); srv.server_close()
    if not got: print('\nยังไม่ได้คำตอบ (หมดเวลารอ) ถามผู้ใช้ในแชทว่าเลือกเสร็จหรือยัง แล้วรัน ask ใหม่'); return 3
    print('\nผู้ใช้เลือกแล้ว: ' + ', '.join(f'ฉาก {s} ' + ('หาภาพใหม่' if v == 'new' else f'เอาภาพ {v}') for s, v in got.items()))
    for s, v in got.items(): print(f'  ฉาก {s}: ' + ('ค้นใหม่ตาม pictures.md ข้อ 3–5 แล้ว ask อีกรอบ' if v == 'new' else f'python pictures.py pick "{d}" {s} {v}'))
    return 0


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
    print(f'หน้าเลือกภาพ: {page(d)} (offer ครบทุกฉากแล้ว รัน ask เพื่อเปิดให้ผู้ใช้เลือก)')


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
    if a[:1] == ['ask'] and len(a) in (2, 3): return ask(*a[1:])
    if a[:1] == ['pick'] and len(a) == 4: return pick(*a[1:])
    if a[:1] == ['add'] and len(a) in (3, 4): return add(*a[1:])
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]) or 0)
