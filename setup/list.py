"""ทำรายการไฟล์ (ขนาด ชื่อ) ให้ตัวติดตั้งเช็กว่าแตก ZIP ครบ: python setup/list.py · รันทุกครั้งก่อน commit"""
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = []
for name in sorted(os.listdir(R)):
    src = os.path.join(R, name)
    if not os.path.isdir(src) or not (os.path.exists(os.path.join(src, 'SKILL.md')) or name == 'insurance-shared'): continue
    for d, ds, fs in os.walk(src):
        ds[:] = sorted(x for x in ds if x not in ('__pycache__', '_work') and not x.startswith('.'))
        for f in sorted(fs):
            if f.endswith('.pyc'): continue
            p = os.path.join(d, f); out.append(f'{os.path.getsize(p)} {os.path.relpath(p, R).replace(os.sep, "/")}')
open(os.path.join(R, 'setup', 'list.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n'); print(len(out), 'files')
