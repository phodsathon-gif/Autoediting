"""ตัวถอดเสียงไทย: check = มีครบไหม (ไม่ต่อเน็ต) · download = ดาวน์โหลด"""
import os, sys
if __name__ == '__main__':
    name = os.environ.get('INSURANCE_VIDEO_MODEL', 'small')
    if os.path.isdir(name): sys.exit(0)
    from faster_whisper.utils import download_model
    try: download_model(name, local_files_only=sys.argv[1:] != ['download'])
    except Exception as e: print(str(e)[:300]); sys.exit(1)
