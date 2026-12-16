import sys, os, json, re, glob
from order import natural
for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding='utf-8', line_buffering=True)
HOME = os.environ.get('INSURANCE_VIDEO_HOME') or os.path.join(os.path.expanduser('~'), '.insurance-video')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_EXT = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.opus', '.flac', '.mp4', '.mov', '.webm', '.amr', '.3gp')
MUSIC_EXT = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.flac')
IMG_EXT = ('.png', '.jpg', '.jpeg', '.webp', '.svg')


def say_error(msg):
    print('\nต้องแก้: ' + msg); sys.exit(2)


try:
    import imageio_ffmpeg
    FF = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    import shutil
    FF = shutil.which('ffmpeg')
    if not FF: say_error('ยังไม่ได้เตรียมเครื่อง ให้รัน check.ps1 ก่อน')


def clip_dir():
    if len(sys.argv) < 2 or not os.path.isdir(sys.argv[1]): say_error('ไม่พบโฟลเดอร์คลิป: ' + ' '.join(sys.argv[1:2]))
    return os.path.abspath(sys.argv[1])


def load_clip(d):
    p = os.path.join(d, 'clip.json')
    if not os.path.exists(p): say_error('ยังไม่มีไฟล์ clip.json ในโฟลเดอร์คลิป')
    try: c = json.load(open(p, encoding='utf-8-sig'))
    except json.JSONDecodeError as e: say_error(f'clip.json เขียนผิดรูปแบบ บรรทัด {e.lineno}: {e.msg}')
    except UnicodeDecodeError: say_error('clip.json ต้องบันทึกเป็น UTF-8')
    if not isinstance(c, dict): say_error('clip.json ต้องเป็น { "title": ..., "scenes": [...] }')
    if not isinstance(c.get('scenes'), list) or not c['scenes']: say_error('clip.json ไม่มีฉาก (scenes)')
    if 'license_no' in c:   # เลขใบอนุญาตนายหน้า: คลิปขาย/ปิดการขาย/ขอบคุณลูกค้า ขึ้นล่างสุดตลอดคลิป
        v = c['license_no']
        if not isinstance(v, str) or not v.strip() or len(v.strip()) > 30 or any(ch in v for ch in '\r\n\t*'): say_error('"license_no" ต้องเป็นเลขใบอนุญาตในเครื่องหมายคำพูด ยาวไม่เกิน 30 ตัว บรรทัดเดียว เช่น "license_no": "1234567"')
    for i, s in enumerate(c['scenes']):
        if not isinstance(s, dict): say_error(f'ฉาก {i + 1} ต้องเป็น {{ "say": ..., "scene": ... }}')
        for k in ('say', 'read', 'title', 'scene'):
            if s.get(k) is not None and not isinstance(s[k], str): say_error(f'ฉาก {i + 1} ช่อง "{k}" ต้องเป็นข้อความในเครื่องหมายคำพูด')
        if not norm(s.get('say') or ''): say_error(f'ฉาก {i + 1} ไม่มีคำพูด (say)')
    for k in ('music_volume', 'sfx_volume'):
        if c.get(k) is None: c.pop(k, None)
        elif isinstance(c[k], bool) or not isinstance(c[k], (int, float)) or not 0 <= c[k] <= 3: say_error(f'"{k}" ต้องเป็นตัวเลข 0 ถึง 3 (ปกติ 1) ไม่ใส่เครื่องหมายคำพูด')
    return c


def voice_files(d):
    return sorted((f for f in glob.glob(os.path.join(glob.escape(os.path.join(d, 'เสียง')), '*')) if f.lower().endswith(AUDIO_EXT)), key=natural)


def phrases(s):
    return [p.strip() for p in s['say'].split('|') if p.strip()]


D = ['ศูนย์', 'หนึ่ง', 'สอง', 'สาม', 'สี่', 'ห้า', 'หก', 'เจ็ด', 'แปด', 'เก้า']
U = ['', 'สิบ', 'ร้อย', 'พัน', 'หมื่น', 'แสน']


def read_int(n):
    if n == 0: return D[0]
    if n >= 1000000: return read_int(n // 1000000) + 'ล้าน' + (read_int(n % 1000000) if n % 1000000 else '')
    s = str(n); o = ''
    for i, c in enumerate(s):
        v, u = int(c), len(s) - 1 - i
        if not v: continue
        if u == 1: o += {1: '', 2: 'ยี่'}.get(v, D[v]) + 'สิบ'
        elif u == 0 and v == 1 and len(s) > 1: o += 'เอ็ด'
        else: o += D[v] + U[u]
    return o


def _num(m):
    a, _, b = m.group().replace(',', '').partition('.')
    return (read_int(int(a)) if a and len(a) < 13 else ''.join(D[int(c)] for c in a)) + ('จุด' + ''.join(D[int(c)] for c in b) if b else '')


def norm(s):
    """ข้อความสำหรับเทียบเสียง: เลข → คำอ่าน ตัดวรรค/เครื่องหมาย/วรรณยุกต์"""
    s = s.translate(str.maketrans('๐๑๒๓๔๕๖๗๘๙', '0123456789')).replace('%', 'เปอร์เซ็นต์').replace('+', 'พลัส').replace('฿', 'บาท')
    s = re.sub(r'(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?', _num, s)
    # ไม้ยมก: คำสั้น (≤4 ตัว ไม่นับวรรณยุกต์) หน้า ๆ อ่านซ้ำ เช่น "วัน ๆ" = วันวัน · คำยาวกว่านั้นแยกคำไม่ได้ ไม่ซ้ำ
    s = re.sub(r'([^\sๆ]+)\s*ๆ', lambda m: m[1] * 2 if len(re.sub('[่-๋์็]', '', m[1])) <= 4 else m[1], s)
    return re.sub(r'[^ก-ฮะ-ูเ-ๅa-z]', '', s.lower().replace('ํา', 'ำ'))
