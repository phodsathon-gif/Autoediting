"""เริ่มคลิปใหม่ / รับไฟล์ที่ผู้ใช้ลากมา / ดูว่ายังขาดอะไร
python start.py new "<ชื่อคลิป>"                 สร้างโฟลเดอร์บน Desktop
python start.py add <โฟลเดอร์คลิป> <ไฟล์...>      คัดลอกไฟล์ที่ลากมา: วิดีโอ → ฟุตเทจ · เสียง → เสียง · ZIP แตกให้
python start.py add <โฟลเดอร์คลิป> --voice <ไฟล์...>  ไฟล์เหล่านี้คือเสียงพากย์ (แม้เป็นไฟล์วิดีโอ)
python start.py status <โฟลเดอร์คลิป>             บอกว่ามีอะไรแล้ว ขาดอะไร
python start.py open <โฟลเดอร์>                   เปิดหน้าต่างโฟลเดอร์"""
import sys, os, re, glob, ctypes, shutil, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'insurance-shared', 'scripts'))      # ส่วนกลางที่ทุก Skill ใช้ร่วมกัน
from order import natural
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
VIDEO = ('.mp4', '.mov', '.m4v', '.webm', '.mkv', '.avi', '.3gp', '.mts')
AUDIO = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.opus', '.flac', '.amr')
VOICE = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.opus', '.flac', '.mp4', '.mov', '.webm', '.amr', '.3gp')      # ต้องตรงกับที่ตัวแบ่งเสียง (common.AUDIO_EXT) อ่านได้
SKIP = ('__macosx', 'desktop.ini', 'thumbs.db')


def desktop():
    # Desktop อาจอยู่ใน OneDrive: ถาม Windows ตรง ๆ
    b = ctypes.create_unicode_buffer(300)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, b) == 0 and os.path.isdir(b.value): return b.value
    return os.path.expanduser('~')


def names(d, sub, ext=None):
    fs = [os.path.basename(f) for f in sorted(glob.glob(os.path.join(glob.escape(os.path.join(d, sub)), '*')), key=natural) if os.path.isfile(f)]
    return [f for f in fs if ext is None or f.lower().endswith(ext)]


def clean(name):
    stem, e = os.path.splitext(re.sub(r'[\\/:*?"<>|\r\n]+', ' ', name).strip(' .'))
    return (stem.strip(' .')[:80] or 'ไฟล์') + e      # ตัดชื่อยาวแต่เก็บนามสกุลไว้


def target(d, name, voice):
    e = os.path.splitext(name)[1].lower()
    if voice: return os.path.join(d, 'เสียง') if e in VOICE else None
    if e in VIDEO: return os.path.join(d, 'ฟุตเทจ')
    if e in AUDIO: return os.path.join(d, 'เสียง')
    return None


def place(folder, name, size):
    """ที่วางไฟล์ · ชื่อซ้ำขนาดเท่ากัน = มีแล้ว (ลากซ้ำได้) · ขนาดต่างกัน = ต่อท้าย (2)"""
    os.makedirs(folder, exist_ok=True); stem, e = os.path.splitext(clean(name)); p = os.path.join(folder, stem + e); i = 2
    while os.path.exists(p):
        if os.path.getsize(p) == size: return p, False
        p = os.path.join(folder, f'{stem} ({i}){e}'); i += 1
    return p, True


def add(d, items):
    if not os.path.isdir(d): print('ไม่พบโฟลเดอร์คลิป: ' + d); sys.exit(2)
    voice = '--voice' in items; items = [x for x in items if x != '--voice']; got, had, odd = [], [], []
    def take(name, size, write):
        if any(p.lower() in SKIP for p in re.split(r'[\\/]', name)) or os.path.basename(name).startswith('._'): return
        t = target(d, os.path.basename(name), voice)
        if not t: odd.append(os.path.basename(name)); return
        p, new = place(t, os.path.basename(name), size)
        if new:
            try: write(p)
            except OSError as e:
                if os.path.exists(p): os.remove(p)
                print(f'คัดลอก {os.path.basename(name)} ไม่สำเร็จ: {e.strerror or e} (พื้นที่เครื่องอาจเต็ม)'); sys.exit(2)
        (got if new else had).append(os.path.relpath(p, d))
    items = [os.path.abspath(x.strip().strip('"')) for x in items]; lost = [x for x in items if not os.path.exists(x)]
    if lost: print('ไม่พบไฟล์ (ยังไม่ได้คัดลอกอะไร): ' + ', '.join(lost)); sys.exit(2)
    def unzip_all(x):
            try:
                with zipfile.ZipFile(x) as z:
                    for m in sorted((m for m in z.infolist() if not m.is_dir()), key=lambda m: natural(m.filename)):
                        def unzip(p, m=m):
                            with z.open(m) as a, open(p, 'wb') as b: shutil.copyfileobj(a, b, 1 << 20)
                        take(m.filename, m.file_size, unzip)       # ใช้แค่ชื่อไฟล์ ไม่ใช้ทางในไฟล์ ZIP (กันไฟล์หลุดออกนอกโฟลเดอร์)
            except zipfile.BadZipFile: print(f'แตกไฟล์ {os.path.basename(x)} ไม่ได้ ไฟล์อาจโหลดมาไม่ครบ ให้โหลดใหม่'); sys.exit(2)
    for x in items:
        if os.path.isdir(x):
            for r, _, fs in os.walk(x):
                for f in sorted(fs, key=natural):
                    q = os.path.join(r, f)
                    if f.lower().endswith('.zip'): unzip_all(q)
                    else: take(os.path.relpath(q, x), os.path.getsize(q), lambda p, q=q: shutil.copyfile(q, p))
        elif x.lower().endswith('.zip'): unzip_all(x)
        else: take(os.path.basename(x), os.path.getsize(x), lambda p, x=x: shutil.copyfile(x, p))
    if got: print('รับแล้ว:\n' + '\n'.join('  ' + g for g in got))
    if had: print('มีอยู่แล้ว (ข้าม):\n' + '\n'.join('  ' + g for g in had))
    if odd: print(('ใช้เป็นเสียงพากย์ไม่ได้: ' if voice else 'ไม่ใช่วิดีโอหรือเสียง (ไม่ได้ใช้): ') + ', '.join(odd))
    if not got and not had: print('ไม่เจอวิดีโอหรือเสียงในไฟล์ที่ส่งมา'); sys.exit(2)
    status(d)


def status(d):
    if not os.path.isdir(d): print('ไม่พบโฟลเดอร์: ' + d); sys.exit(2)
    v, a, o = names(d, 'ฟุตเทจ', VIDEO), names(d, 'เสียง', VOICE), names(d, 'วิดีโอ', ('.mp4',)); f = lambda x: ', '.join(x) if x else '-'
    print(f'\nโฟลเดอร์: {d}\n{"มี " if v else "ขาด"} คลิปชีวิตประจำวัน {len(v)} ไฟล์: {f(v)}')
    print(f'{"มี " if a else "ขาด"} เสียงพากย์: {f(a)}')
    if len(a) > 1: print('     ใช้ต่อกันตามลำดับนี้ (ซ้ายไปขวา) ต้องตรงกับลำดับที่พูด')
    print(f'{"มี " if os.path.exists(os.path.join(d, "clip.json")) else "ขาด"} บท (Claude เขียนให้)\nวิดีโอที่ทำแล้ว: {f(o)}')


def main():
    c, a = (sys.argv[1:] + ['', ''])[:2]
    if c == 'new' and a.strip():
        name = re.sub(r'[\\/:*?"<>|\r\n]+', ' ', a).strip(' .')[:50] or 'คลิปใหม่'
        base = os.path.join(os.environ.get('INSURANCE_VIDEO_CLIPS') or os.path.join(desktop(), 'คลิปประกัน')); d = os.path.join(base, name); i = 2
        while os.path.exists(d): d = os.path.join(base, f'{name} ({i})'); i += 1
        for s in ('ฟุตเทจ', 'เสียง', 'วิดีโอ'): os.makedirs(os.path.join(d, s))
        print(d)
    elif c == 'add' and len(sys.argv) > 3: add(os.path.abspath(a), sys.argv[3:])
    elif c == 'status': status(os.path.abspath(a))
    elif c == 'open' and os.path.isdir(a): os.startfile(os.path.abspath(a)); print('เปิดโฟลเดอร์แล้ว')
    else: print(__doc__); sys.exit(2)


if __name__ == '__main__':
    main()
