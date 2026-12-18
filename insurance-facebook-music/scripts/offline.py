"""Package local assets for the offline music slider. No web server is needed."""
import base64
import json
import struct
import tempfile
from pathlib import Path


def boxes(buf, start, end):
    # Only read the non-fragmented MP4 generated below, never the input container.
    while start + 8 <= end:
        size, kind = struct.unpack_from('>I4s', buf, start)
        if size < 8 or start + size > end:
            raise ValueError('อ่านตารางเสียง MP4 ไม่ได้')
        yield kind, start + 8, start + size
        start += size


def audio_tables(moov):
    def child(span, name):
        return next((s,e) for kind,s,e in boxes(moov,*span) if kind == name)

    def u32(pos):
        return struct.unpack_from('>I', moov, pos)[0]

    for name, start, end in boxes(moov, 0, len(moov)):
        if name != b'trak':
            continue
        mdia = child((start,end), b'mdia')
        handler = child(mdia, b'hdlr')[0]
        if moov[handler+8:handler+12] != b'soun':
            continue
        stbl = child(child(mdia,b'minf'),b'stbl')
        sizes = child(stbl,b'stsz')[0]
        offsets = child(stbl,b'stco')[0]
        stsc = child(stbl,b'stsc')[0]
        if u32(sizes+4):
            raise ValueError('ต้องการตารางเสียงแบบขนาดแปรผัน')
        # Keep the edit list, sample durations and video chunk offsets intact.
        changes = {u32(i):u32(i+4) for i in range(stsc+8,stsc+8+12*u32(stsc+4),12)}
        count = u32(sizes+8)
        chunks = []
        per_chunk = 0
        for i in range(1,u32(offsets+4)+1):
            per_chunk = changes.get(i,per_chunk)
            chunks.append(per_chunk)
        if sum(chunks) != count:
            raise ValueError('จำนวนเฟรมเสียงไม่ตรงกัน')
        return dict(sizes=sizes+12, offsets=offsets+8, count=count, chunks=chunks)
    raise ValueError('ไม่มีตารางเสียง')


def package_video(run, src, seconds, folder):
    """Store a copy of the video and a silent AAC timing track as local JS data."""
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp)/'base.mp4'
        run(['-i',str(src),'-f','lavfi','-i','anullsrc=r=48000:cl=stereo',
             '-map','0:V:0','-map','1:a','-c:v','copy','-c:a','aac','-t',str(seconds),
             '-map_metadata','-1','-movflags','+faststart',str(path)])
        with path.open('rb') as fh:
            while True:
                header = fh.read(8)
                if len(header)!=8:
                    raise ValueError('เตรียมไฟล์ MP4 ไม่สำเร็จ')
                size,kind = struct.unpack('>I4s',header)
                if size<8:
                    raise ValueError('ไฟล์ MP4 ใหญ่เกินไป')
                if kind==b'moov':
                    pos = fh.tell()
                    tables = audio_tables(fh.read(size-8))
                    tables['sizes'] += pos
                    tables['offsets'] += pos
                    break
                fh.seek(size-8,1)
            fh.seek(0)
            # Load only on export. Keep the individual scripts small for longer videos.
            parts = 0
            while data := fh.read(6*1024*1024):
                write_payload(folder/f'video-{parts}.js', data)
                parts += 1
        tables.update(parts=parts, seconds=seconds)
        (folder/'timing.js').write_text('receive('+json.dumps(tables)+')',encoding='ascii')


def write_payload(path, data):
    path.write_bytes(b'receive("'+base64.b64encode(data)+b'")')


def package_audio(run, folder, src, seconds, has_audio):
    if has_audio:
        data = run(['-i',str(src),'-map','0:a:0','-t',str(seconds),'-af',
                    'aresample=48000:async=1:first_pts=0','-ac','2','-c:a','flac','-sample_fmt','s16','-f','flac','-'])
        write_payload(folder/'voice.js', data)


def package_song(run, folder, style, music, rate):
    data = run(['-f','f32le','-ar',str(rate),'-ac','2','-i','pipe:0',
                '-c:a','flac','-sample_fmt','s16','-f','flac','-'], music.astype('<f4',copy=False).tobytes())
    write_payload(folder/f'{style}.js', data)
