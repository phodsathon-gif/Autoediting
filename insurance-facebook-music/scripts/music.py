"""Create standalone MP4 copies with background music for short clips."""
import argparse
import html
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import imageio_ffmpeg
import numpy as np

from score import RATE, SONGS, score
from offline import package_video, package_audio, package_song

FF = imageio_ffmpeg.get_ffmpeg_exe()
NAMES = dict(bounce='สนุกขี้เล่น', sunny='สดใสริมทะเล', cafe='คาเฟ่สบาย ๆ')


def run(args, raw=None):
    result = subprocess.run([FF, '-hide_banner', '-nostdin', '-loglevel', 'error', *args],
                            input=raw, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode('utf8','replace')[-600:])
    return result.stdout


def probe(file):
    if shutil.which('ffprobe'):
        info = subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format',
                                        '-of','json',str(file)],stderr=subprocess.PIPE)
        info = json.loads(info)
        v = next((s for s in info['streams'] if s['codec_type']=='video'
                  and not s.get('disposition',{}).get('attached_pic')),None)
        if not v:
            raise ValueError('ไม่มีภาพวิดีโอ')
        return float(v.get('duration') or info['format']['duration']), any(
            s['codec_type']=='audio' for s in info['streams'])
    # The Autoediting venv bundles FFmpeg, but not necessarily FFprobe.
    meta = subprocess.run([FF,'-hide_banner','-i',str(file)],capture_output=True).stderr.decode('utf8','replace')
    match = re.search(r'Duration: (\d+):(\d+):([\d.]+)',meta)
    if not match or 'Video:' not in meta:
        raise ValueError('อ่านความยาววิดีโอไม่ได้')
    h,m,s = map(float,match.groups())
    return 3600*h+60*m+s, 'Audio:' in meta


def decode(file, seconds, start=0):
    raw = run(['-ss',str(start),'-i',str(file),'-map','0:a:0','-t',str(seconds),
               '-ar',str(RATE),'-ac','2','-f','f32le','-'])
    return np.frombuffer(raw,dtype='<f4').reshape(-1,2)


def bed(original, song, n, level, imported=False):
    power = np.sqrt(np.mean(song**2)) if len(song) else 0
    if not np.isfinite(power) or power<1e-6:
        raise ValueError('ไม่ได้ยินเพลง ลองตรวจไฟล์หรือเวลาเริ่มเพลง')
    # Follow the existing mix in 20 ms windows, with look-ahead and slow release.
    hop = RATE//50
    rms = np.zeros(math.ceil(n/hop))
    if len(original):
        mono_power = np.mean(original[:n]**2,axis=1)
        rms[:] = np.sqrt(np.pad(mono_power,(0,len(rms)*hop-len(mono_power))).reshape(-1,hop).mean(1))
    active = rms[rms>.003]
    ref = np.percentile(active,65) if len(active) else .1
    gate = np.clip((rms/ref-.025)*8,0,1)
    gate = np.max(np.lib.stride_tricks.sliding_window_view(np.pad(gate,(12,6)),19),axis=1)
    gate = np.convolve(np.pad(gate,(6,6),mode='edge'), np.ones(13)/13,'valid')
    target = min(ref*.32,.048) * level/100
    if not len(active):
        target = .072 * level/100
    result = np.empty((n,2),'f')
    # Repeat short music beds. Blend the seam of imported recordings.
    overlap = min(int(.075*RATE),len(song)//8) if imported else 0
    for start in range(0,n,len(song)-overlap):
        chunk = song[:n-start]
        if start and overlap:
            k=min(overlap,len(chunk))
            alpha = np.linspace(0,1,k)[:,None]
            result[start:start+k] = result[start:start+k]*(1-alpha)+chunk[:k]*alpha
            result[start+k:start+len(chunk)] = chunk[k:]
        else:
            result[start:start+len(chunk)] = chunk
        if start+len(chunk)>=n:
            break
    result *= target/power
    result *= np.interp(np.arange(n),np.arange(len(gate))*hop,1-.64*gate)[:,None]
    for view,seconds in ((result,.25),(result[::-1],1.25)):
        k=min(n//3,round(seconds*RATE))
        view[:k] *= np.linspace(0,1,k)[:,None]
    return result


def export(source, out, music, seconds, has_audio):
    args = ['-n','-i',str(source),'-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0']
    mix = ('[0:a:0]aresample=48000:async=1:first_pts=0[a];[1:a]aresample=48000[m];'
           '[a][m]amix=inputs=2:duration=longest:normalize=0' if has_audio else '[1:a]aresample=48000')
    graph = mix + ',alimiter=limit=0.88:level=false:latency=1,atrim=duration='+str(seconds)+'[out]'
    run(args+['-filter_complex',graph,'-map','0:V:0','-map','[out]','-c:v','copy','-c:a','aac',
              '-ar','48000','-ac','2','-b:a','192k','-movflags','+faststart',str(out)],music.astype('<f4',copy=False).tobytes())
    duration,audio = probe(out)
    if not audio or abs(duration-seconds)>.12:
        raise ValueError('ความยาวภาพหรือเสียงผิดปกติ')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('video',type=Path)
    parser.add_argument('--style',choices=['all',*SONGS],default='all')
    parser.add_argument('--music',type=Path)
    parser.add_argument('--start',type=float,default=0)
    parser.add_argument('--level',type=int,default=100)
    parser.add_argument('--out',type=Path,help='Parent directory for a new Facebook folder')
    a=parser.parse_args()
    src=a.video.resolve(strict=True)
    if src.suffix.lower()!='.mp4' or not 1<=a.level<=400 or not 0<=a.start<86400:
        parser.error('ใช้คลิป MP4 และระดับเพลง 1 ถึง 400')
    if a.music and a.style!='all' or a.start and not a.music:
        parser.error('เวลาเริ่มใช้กับไฟล์เพลงเท่านั้น เลือกไฟล์เพลงหรือแนวเพลงอย่างใดอย่างหนึ่ง')
    if src.name.startswith('FB-'):
        parser.error('ใช้คลิปต้นฉบับเพื่อไม่ให้เพลงซ้อนกัน')
    seconds,has_audio = probe(src)
    if not .1<=seconds<=600:
        parser.error('รองรับคลิปสั้น 0.1 ถึง 600 วินาที')
    original = decode(src,seconds) if has_audio else np.empty((0,2))
    songs = ['custom'] if a.music else list(SONGS) if a.style=='all' else [a.style]
    base = (a.out or src.parent).resolve()
    base.mkdir(parents=True, exist_ok=True)
    folder = base/'Facebook'
    i=1
    while folder.exists():
        i+=1
        folder=base/f'Facebook ({i})'
    folder.mkdir()
    assets = folder/'_music'
    assets.mkdir()
    package_video(run, src, seconds, assets)
    package_audio(run, assets, src, seconds, has_audio)
    buttons=[]
    for style in songs:
        name = a.music.stem if a.music else NAMES[style]
        song = decode(a.music.resolve(strict=True),seconds,a.start) if a.music else score(style)
        music = bed(original,song,round(seconds*RATE),100,imported=bool(a.music))
        package_song(run,assets,style,music,RATE)
        music *= a.level / 100
        out = folder/f'FB-{style}-{a.level}-{src.stem[:50]}.mp4'
        export(src,out,music,seconds,has_audio)
        print(out,flush=True)
        bpm = 'เพลงของคุณ' if a.music else str(SONGS[style][0])+' BPM'
        buttons.append(f'<button class="track" data-style="{style}" data-src="{quote(out.name)}"><b>{html.escape(name)}</b><small>{bpm}</small></button>')
    template=Path(__file__).with_name('listen.html').read_text(encoding='utf8')
    page=folder/'เลือกเพลง.html'
    page.write_text(template.replace('@@level@@',str(a.level)).replace('@@audio@@',json.dumps(has_audio))
                    .replace('@@script@@',Path(__file__).with_name('mixer.js').read_text(encoding='utf8'))
                    .replace('@@buttons@@',''.join(buttons))
                    .replace('@@original@@',html.escape(src.as_uri())).replace('@@title@@',html.escape(src.stem)),encoding='utf8')
    print(page)


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        sys.exit(f'ทำเพลงไม่สำเร็จ {error}')
