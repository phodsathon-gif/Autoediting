"""เริ่มคลิปใหม่ / ดูว่าโฟลเดอร์คลิปยังขาดอะไร
python start.py new "<ชื่อคลิป>"      สร้างโฟลเดอร์บน Desktop แล้วเปิดให้เห็น
python start.py status <โฟลเดอร์คลิป>  บอกว่ามีอะไรแล้ว ขาดอะไร
python start.py open <โฟลเดอร์>        เปิดหน้าต่างโฟลเดอร์"""
import sys, os, re, glob, ctypes
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'insurance-shared', 'scripts'))      # ส่วนกลางที่ทุก Skill ใช้ร่วมกัน
from order import natural
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.opus', '.flac', '.mp4', '.mov', '.webm', '.amr', '.3gp')
IMG = ('.png', '.jpg', '.jpeg', '.webp', '.svg')


def desktop():
    # Desktop อาจอยู่ใน OneDrive: ถาม Windows ตรง ๆ
    b = ctypes.create_unicode_buffer(300)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, b) == 0 and os.path.isdir(b.value): return b.value
    return os.path.expanduser('~')


def names(d, sub, ext=None):
    fs = [os.path.basename(f) for f in sorted(glob.glob(os.path.join(glob.escape(os.path.join(d, sub)), '*')), key=natural) if os.path.isfile(f)]
    return [f for f in fs if ext is None or f.lower().endswith(ext)]


def status(d):
    if not os.path.isdir(d): print('ไม่พบโฟลเดอร์: ' + d); sys.exit(2)
    a, m, p, v = names(d, 'เสียง', AUDIO), names(d, 'เพลง', AUDIO), names(d, 'ภาพ', IMG), names(d, 'วิดีโอ', ('.mp4',))
    f = lambda x: ', '.join(x) if x else '-'
    print(f'โฟลเดอร์: {d}')
    print(f'{"มี " if os.path.exists(os.path.join(d, "clip.json")) else "ขาด"} บทและฉาก (Claude เขียนให้)')
    print(f'{"มี " if a else "ขาด"} เสียงอัด (ต้องมี): {f(a)}')
    if not a: print('     ย้ำผู้ใช้: ลองอัด 10 วินาทีแล้วเปิดฟังก่อน ต้องชัด ไม่อู้ ไม่มีเสียงรบกวน เพราะแก้ทีหลังไม่ได้')
    if len(a) > 1: print('     ใช้ต่อกันตามลำดับนี้ (ซ้ายไปขวา)')
    print(f'{"มี " if m else "ว่าง"} เพลง (ไม่บังคับ): {f(m)}')
    print(f'{"มี " if p else "ว่าง"} ภาพของคุณเอง (ไม่บังคับ): {f(p)}')
    print(f'วิดีโอที่ทำแล้ว: {f(v)}')
    odd = [x for x in names(d, 'เสียง') if x not in a]
    if odd: print('ไฟล์ในโฟลเดอร์เสียงที่ใช้ไม่ได้: ' + f(odd))
    out = [x for x in names(d, '') if x.lower().endswith(AUDIO)]
    if out: print('เจอไฟล์เสียงวางผิดที่ (ต้องย้ายเข้าโฟลเดอร์ เสียง): ' + f(out))


def main():
    c, a = (sys.argv[1:] + ['', ''])[:2]
    if c == 'new' and a.strip():
        name = re.sub(r'[\\/:*?"<>|\r\n]+', ' ', a).strip(' .')[:50] or 'คลิปใหม่'
        base = os.path.join(os.environ.get('INSURANCE_VIDEO_CLIPS') or os.path.join(desktop(), 'คลิปประกัน')); d = os.path.join(base, name); i = 2
        while os.path.exists(d): d = os.path.join(base, f'{name} ({i})'); i += 1
        for s in ('เสียง', 'เพลง', 'ภาพ', 'วิดีโอ'): os.makedirs(os.path.join(d, s))
        print(d)
    elif c == 'status': status(os.path.abspath(a))
    elif c == 'open' and os.path.isdir(a): os.startfile(os.path.abspath(a)); print('เปิดโฟลเดอร์แล้ว')
    else: print(__doc__); sys.exit(2)


if __name__ == '__main__':
    main()
