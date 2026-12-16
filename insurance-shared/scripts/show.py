"""เปิดไฟล์หรือโฟลเดอร์ให้ผู้ใช้เห็นบนจอทันที (ผู้ใช้ไม่ต้องไปหาเอง · ผู้ใช้สั่ง 16 ธ.ค.)
python show.py "<ไฟล์หรือโฟลเดอร์>" ...
หน้าเว็บ (.html) เปิดในเบราว์เซอร์ · วิดีโอ/ภาพเปิดด้วยโปรแกรมประจำเครื่อง · โฟลเดอร์เปิดในหน้าต่างไฟล์"""
import sys, os, re, subprocess, webbrowser
from pathlib import Path
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError): pass


def show(p):
    """เปิดให้ผู้ใช้ดู คืน True ถ้าเปิดได้ (ใช้จากสคริปต์อื่นได้)"""
    p = os.path.abspath(p)
    if not os.path.exists(p): print(f'ไม่พบ {p}'); return False
    print(f'ปุ่มสำหรับแชท (ใส่ข้อความนี้ในคำตอบทุกครั้ง): [👉 กดตรงนี้เพื่อเปิด {re.sub(r'[][*_`<>]', ' ', os.path.basename(p))}]({Path(p).as_uri()})')
    try:
        if hasattr(os, 'startfile'): os.startfile(p)
        elif sys.platform == 'darwin': subprocess.Popen(['open', p])
        elif p.lower().endswith('.html'): webbrowser.open(f'file://{p}')
        else: subprocess.Popen(['xdg-open', p])
    except OSError as e:
        print(f'เปิดเองไม่ได้ ({e.strerror or e}) ให้ผู้ใช้กดปุ่มในแชทข้างบน หรือดับเบิลคลิกเปิด: {p}'); return False
    print(f'เปิดให้ผู้ใช้แล้ว: {p}'); return True


if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    sys.exit(0 if all([show(a) for a in sys.argv[1:]]) else 1)
