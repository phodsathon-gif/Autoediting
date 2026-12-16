"""ความจำของผู้ใช้แต่ละคน (ใช้ร่วมกันทุก Skill) อยู่ที่ Desktop\\คลิปประกัน\\ความจำ.md ในเครื่องของเขาเอง
python memory.py show                          อ่านความจำ (ไม่มีไฟล์ = สร้างไฟล์เปล่าให้) · ทำทุกครั้งตอนเริ่มคลิป
python memory.py add "<หมวด>" "<ข้อที่จำ>"      จดข้อใหม่ใต้หมวดนั้น (ข้อซ้ำไม่จดซ้ำ) หมวด: บท ภาพ เสียง ซับ ตัวการ์ตูน อื่น ๆ
python memory.py del "<คำบางส่วนของข้อ>"         ลบข้อที่มีคำนี้ (ตรงหลายข้อ = ไม่ลบ ให้ระบุให้ชัดขึ้น)
กติกาใช้งานอยู่ใน <SHARED>\\memory.md"""
import sys, os, datetime
from avatar import desktop

TOPICS = ['บท', 'ภาพ', 'เสียง', 'ซับ', 'ตัวการ์ตูน', 'อื่น ๆ']
HEAD = '# ความจำของฉัน (ระบบทำคลิปประกัน)\n\nClaude จดไว้เองเวลาคุณสั่งแก้งาน แล้วอ่านทุกครั้งก่อนทำคลิปใหม่ · เปิดแก้หรือลบบรรทัดไหนเองก็ได้\n'


def path():
    return os.environ.get('INSURANCE_VIDEO_MEMORY') or os.path.join(os.environ.get('INSURANCE_VIDEO_CLIPS') or os.path.join(desktop(), 'คลิปประกัน'), 'ความจำ.md')


def load():
    p = path()
    if not os.path.isfile(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(HEAD + ''.join(f'\n## {t}\n' for t in TOPICS))
    return p, open(p, encoding='utf-8-sig').read().replace('\r\n', '\n')


def rules(s):
    return [l for l in s.split('\n') if l.startswith('- ')]


def main(a):
    if not a or a[0] not in ('show', 'add', 'del'): print(__doc__); return 2
    p, s = load()
    if a[0] == 'show':
        print('MEMORY_FILE', p); n = len(rules(s)); print(f'มี {n} ข้อ' if n else 'ยังไม่มีข้อไหน (คลิปแรก)'); print(s.strip()); return 0
    if a[0] == 'add':
        if len(a) < 3 or not a[2].strip(): print('ต้องมี หมวด และ ข้อที่จำ'); return 2
        t = a[1].strip() if a[1].strip() in TOPICS else 'อื่น ๆ'; r = ' '.join(a[2].split())
        if any(l[2:].split(' (จดเมื่อ')[0] == r for l in rules(s)): print('มีข้อนี้อยู่แล้ว ไม่จดซ้ำ'); return 0
        L = s.rstrip('\n').split('\n'); line = f'- {r} (จดเมื่อ {datetime.date.today():%d/%m/%Y})'
        h = [k for k, l in enumerate(L) if l.startswith('## ') and l[3:].strip() == t]
        if not h: L += ['', f'## {t}']; h = [len(L) - 1]
        i = h[0] + 1
        while i < len(L) and not L[i].startswith('## '): i += 1
        while L[i - 1] == '': i -= 1
        L.insert(i, line); open(p, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print(f'จดแล้ว [{t}] {r}'); return 0
    if len(a) < 2 or not a[1].strip(): print('ต้องบอกคำบางส่วนของข้อที่จะลบ'); return 2
    hit = [l for l in rules(s) if a[1].strip() in l[2:].split(' (จดเมื่อ')[0]]
    if len(hit) != 1: print('ไม่เจอข้อนี้' if not hit else 'ตรงหลายข้อ ไม่ลบ ระบุให้ชัดขึ้น:\n' + '\n'.join(hit)); return 1
    L = s.split('\n'); L.remove(hit[0]); open(p, 'w', encoding='utf-8').write('\n'.join(L)); print('ลบแล้ว', hit[0][2:]); return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
