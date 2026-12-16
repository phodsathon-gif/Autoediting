"""ทางเดินการใช้งาน (Skill เริ่มใช้งาน) เก็บสถานะไว้ที่ Desktop\\คลิปประกัน\\การใช้งาน.json ในเครื่องผู้ใช้เอง
python journey.py status                               ครั้งแรกหรือเคยใช้แล้ว + ตัวการ์ตูนในคลัง + จำนวนข้อในความจำ + เรื่องที่เคยทำ
python journey.py setup-done                           จดว่าติดตั้งและต้อนรับครบแล้ว (ครั้งต่อไปไม่ต้อนรับซ้ำ)
python journey.py add "<แบบคลิป>" "<หมวด>" "<เรื่อง>"    จดคลิปที่ผู้ใช้อนุมัติแล้ว (ไว้ไม่เสนอเรื่องซ้ำ และรู้ว่าเคยเลือกอะไร)
python journey.py pick "<แบบคลิป>" "<ตัวการ์ตูน|ไม่ใช้>" "<ภาพเสริม เป็นคำ>"  จดสิ่งที่เลือกคลิปล่าสุด ไว้ถามคลิปถัดไป (แบบคลิปเดียวกัน) ว่าใช้แบบเดิมไหม
python journey.py license "<เลขใบอนุญาตนายหน้า>"       จดเลขใบอนุญาตไว้ใส่คลิปขาย/ปิดการขาย/ขอบคุณลูกค้า (ถามครั้งเดียว)
กติกาใช้งานอยู่ใน insurance-start\\SKILL.md"""
import sys, os, json, datetime
from avatar import desktop, characters
from memory import load as memory_load, rules

for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
KINDS = ('Motion', 'พูดหน้ากล้อง', 'ชีวิตประจำวัน')
GROUPS = ('ให้ความรู้', 'สนุกแต่เกี่ยวกับประกัน', 'แพ็กเกจปิดการขาย', 'ขอบคุณลูกค้า')


def ok_license(v):   # เกณฑ์เดียวกับ load_clip ใน common.py
    return isinstance(v, str) and 0 < len(v.strip()) <= 30 and not any(ch in v for ch in '\r\n\t*')


def path():
    return os.environ.get('INSURANCE_VIDEO_JOURNEY') or os.path.join(os.environ.get('INSURANCE_VIDEO_CLIPS') or os.path.join(desktop(), 'คลิปประกัน'), 'การใช้งาน.json')


def load():
    p = path(); j = {}
    if os.path.exists(p):
        try:
            with open(p, encoding='utf-8-sig') as f: j = json.load(f)
        except ValueError:      # ไฟล์เสีย: เก็บของเดิมไว้ก่อน ไม่เขียนทับเงียบ ๆ
            b = p + '.bak'; os.replace(p, b); print(f'ไฟล์จดการใช้งานเสีย ย้ายของเดิมไปไว้ที่ {b} แล้วเริ่มจดใหม่'); j = {}
        except OSError as e: print(f'เปิดไฟล์จดการใช้งานไม่ได้ ({e.strerror}) ปิดโปรแกรมที่เปิดไฟล์นี้อยู่แล้วลองใหม่: {p}'); sys.exit(1)
    if not isinstance(j, dict): j = {}
    j['setup'] = j.get('setup') is True
    j['clips'] = [x for x in j.get('clips') or [] if isinstance(x, dict)] if isinstance(j.get('clips'), list) else []
    if not isinstance(j.get('last'), dict): j['last'] = {}
    if not ok_license(j.get('license_no')): j.pop('license_no', None)
    return j


def save(j):
    p = path(); os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f: json.dump(j, f, ensure_ascii=False, indent=1)
    os.replace(t, p)


def main(a):
    if not a or a[0] not in ('status', 'setup-done', 'add', 'pick', 'license'): print(__doc__); return 2
    j = load()
    if a[0] == 'status':
        print('RETURNING' if j['setup'] else 'FIRST_TIME')
        ch = characters(); print('ตัวการ์ตูนในคลัง: ' + (', '.join(ch) if ch else 'ยังไม่มี'))
        _, s = memory_load(); print(f'ความจำ: {len(rules(s))} ข้อ')
        print('เลขใบอนุญาตนายหน้า: ' + (j.get('license_no') or 'ยังไม่มี (ถามตอนทำคลิปขายครั้งแรก)'))
        last = j['last']
        if last: print(f'คลิปล่าสุดเลือก ({last.get("kind", "-")}): ตัวการ์ตูน {last.get("avatar", "-")} · ภาพเสริม {last.get("pics", "-")}')
        c = j['clips'][-15:]
        print('เรื่องที่เคยทำ: ' + ('ยังไม่มี' if not c else ''))
        for x in c: print(f'  {x.get("date", "")} · {x.get("kind", "")} · {x.get("group", "")} · {x.get("topic", "")}')
        return 0
    if a[0] == 'setup-done':
        j['setup'] = True; save(j); print('จดแล้ว: ติดตั้งครบ'); return 0
    if a[0] == 'license':
        v = ' '.join(' '.join(a[1:]).split())
        if not ok_license(v): print('ต้องมีเลขใบอนุญาต ยาวไม่เกิน 30 ตัว ห้ามมีเครื่องหมาย *'); return 2
        j['license_no'] = v; save(j); print(f'จดแล้ว: ใบอนุญาตนายหน้า เลขที่ {v}'); return 0
    if a[0] == 'add':
        if len(a) < 4 or not all(x.strip() for x in a[1:4]): print('ต้องมี แบบคลิป หมวด และเรื่อง'); return 2
        if a[1].strip() not in KINDS: print('แบบคลิปต้องเป็น: ' + ' / '.join(KINDS)); return 2
        if a[2].strip() not in GROUPS: print('หมวดต้องเป็น: ' + ' / '.join(GROUPS)); return 2
        j['clips'].append({'date': f'{datetime.date.today():%d/%m/%Y}', 'kind': a[1].strip(), 'group': a[2].strip(), 'topic': ' '.join(a[3].split())})
        save(j); print('จดแล้ว:', j['clips'][-1]['topic']); return 0
    if len(a) < 4 or not all(x.strip() for x in a[1:4]): print('ต้องมี แบบคลิป ตัวการ์ตูน (หรือ ไม่ใช้) และภาพเสริม'); return 2
    if a[1].strip() not in KINDS: print('แบบคลิปต้องเป็น: ' + ' / '.join(KINDS)); return 2
    if a[3].strip().isdigit(): print('ภาพเสริมให้เขียนเป็นคำ เช่น ผสม / รูปจริง / ภาพเคลื่อนไหว / ไม่ใส่ ไม่ใช่เลขข้อ'); return 2
    j['last'] = {'kind': a[1].strip(), 'avatar': a[2].strip(), 'pics': a[3].strip()}; save(j); print('จดแล้ว: คลิปถัดไปจะถามว่าใช้แบบนี้อีกไหม'); return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
