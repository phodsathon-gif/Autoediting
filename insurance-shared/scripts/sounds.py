"""คลังเสียงประกอบ สร้างเองทั้งหมดด้วยสูตร (ไม่มีเรื่องลิขสิทธิ์)
python sounds.py build               สร้างไฟล์ทั้งคลังใหม่ลงโฟลเดอร์ sounds (ปกติไม่ต้องรัน ไฟล์มากับ Skill แล้ว)
python sounds.py page <ไฟล์.html>   หน้ากดฟังทุกเสียงในคลัง ส่งให้ผู้ใช้เลือก"""
import hashlib, json, os, sys, html, base64, subprocess
import numpy as np

SR = 48000
GAIN = {'crash': 1.8}      # ยอดเสียงสูงเกินไฟล์ เก็บเบาลงแล้วคูณคืนตอนใช้
HIDE = {'pen'}             # ผู้ใช้ฟังแล้วไม่เอา (ครืด ๆ ประหลาด ต่อ 138) ไม่โชว์ในหน้ากดฟัง
DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sounds')
# ชื่อ: (ชื่อไทย, ใช้ตอนไหน, หมวด)
INFO = {
    'whoosh': ('ลมวูบ', 'เปลี่ยนฉาก ของเลื่อนเข้า', 'เปลี่ยนฉาก'), 'paper': ('พลิกกระดาษ', 'เอกสาร กรมธรรม์ เปลี่ยนเรื่อง', 'เปลี่ยนฉาก'),
    'pop': ('ป๊อป', 'ป้ายหรือรูปเด้งขึ้น', 'ของขึ้นจอ'), 'click': ('คลิกเมาส์', 'กดปุ่ม เลือก สมัครออนไลน์', 'ของขึ้นจอ'), 'tick': ('ติ๊ก', 'ข้อย่อยทีละข้อ', 'ของขึ้นจอ'), 'sparkle': ('วิ้ง ๆ', 'โล่คุ้มครอง ข้อดี ของใหม่', 'ของขึ้นจอ'), 'camera': ('ชัตเตอร์กล้อง', 'ถ่ายรูปที่เกิดเหตุ หลักฐาน', 'ของขึ้นจอ'),
    'pingpong': ('ปิ๊งป่อง', 'เปิดเรื่อง ประกาศ คำถาม ชวนติดต่อ', 'ถูก ผิด เตือน'), 'ding': ('ติ๊ง', 'คำตอบ จุดสำคัญ', 'ถูก ผิด เตือน'), 'success': ('สำเร็จ', 'เคลมผ่าน ถูกต้อง สรุปดี', 'ถูก ผิด เตือน'), 'wrong': ('แอ๊ด ผิด', 'เข้าใจผิด ไม่คุ้มครอง ปฏิเสธ', 'ถูก ผิด เตือน'), 'alert': ('เตือน', 'ระวัง เงื่อนไขที่ต้องรู้', 'ถูก ผิด เตือน'),
    'coin': ('เหรียญ', 'จ่ายเงิน เบี้ย ค่าใช้จ่าย', 'เงินและเอกสาร'), 'cash': ('เครื่องคิดเงิน', 'ได้เงิน เงินชดเชย ยอดเงินใหญ่', 'เงินและเอกสาร'), 'count': ('ตัวเลขวิ่ง', 'ตัวเลขนับขึ้น', 'เงินและเอกสาร'), 'stamp': ('ประทับตรา', 'อนุมัติ ปฏิเสธ มีผลบังคับ', 'เงินและเอกสาร'), 'pen': ('ปากกาเขียน', 'เซ็นชื่อ กรอกใบคำขอ', 'เงินและเอกสาร'), 'keys': ('พิมพ์คีย์บอร์ด', 'กรอกข้อมูล ค้นหา', 'เงินและเอกสาร'),
    'chat': ('ข้อความเข้า', 'แชท ลูกค้าทัก', 'ติดต่อและเวลา'), 'phone': ('โทรศัพท์ดัง', 'โทรแจ้งเคลม ติดต่อตัวแทน', 'ติดต่อและเวลา'), 'clock': ('นาฬิกาเดิน', 'ระยะรอคอย ใกล้หมดเวลา', 'ติดต่อและเวลา'),
    'crash': ('รถชน', 'อุบัติเหตุรถ', 'เหตุการณ์'), 'brake': ('เบรกเอี๊ยด', 'ก่อนชน เกือบชน', 'เหตุการณ์'), 'horn': ('แตรรถ', 'บนถนน เตือนบนถนน', 'เหตุการณ์'), 'siren': ('ไซเรน', 'รถพยาบาล ฉุกเฉิน', 'เหตุการณ์'), 'glass': ('กระจกแตก', 'กระจกรถ ของเสียหาย', 'เหตุการณ์'), 'thunder': ('ฟ้าร้อง', 'พายุ น้ำท่วม ภัยธรรมชาติ', 'เหตุการณ์'), 'heart': ('หัวใจเต้น', 'สุขภาพ โรคร้าย ลุ้น', 'เหตุการณ์'),
}
# เสียงชุดใหม่จากโฟลเดอร์ Drive ที่ผู้ใช้ให้มา (ต่อ 143, 15 ธ.ค.) คัดเฉพาะเสียงทั่วไป ตัดเงียบ/ปรับดังแล้ว: {ชื่อ: [ชื่อไทย, ใช้ตอนไหน, หมวด, ไฟล์ต้นทาง]}
try: EXTRA = json.load(open(os.path.join(DIR, 'เพิ่ม.json'), encoding='utf-8-sig'))
except FileNotFoundError: EXTRA = {}
except (OSError, ValueError): EXTRA = {}; print('หมายเหตุ: อ่านไฟล์ sounds/เพิ่ม.json ไม่ได้ เสียงชุดใหม่จะไม่มีชื่อไทยและความดังอาจไม่เท่าเพื่อน')



# ---------- วางเสียงประกอบลงคลิป (ทุก Skill ใช้ร่วม) ----------
def short(y, q=None):
    """ความดังช่วงสั้น 100 ms (dB): ช่วงดังสุด หรือเปอร์เซ็นไทล์ที่ q"""
    p = y.mean(1) ** 2 if y.ndim > 1 else y ** 2; c = np.cumsum(np.r_[0, np.r_[p, np.zeros(4800)]]); e = (c[4800:] - c[:-4800]) / 4800
    return 10 * np.log10((e.max() if q is None else np.percentile(e[::2400], q)) + 1e-12)


GAP = 6      # เสียงประกอบต้องเบากว่าเสียงพูดตรงนั้นอย่างน้อยเท่านี้ (dB) ฟังคำพูดออกชัด


def tidy(v, items, ref, gap=GAP, say=True):
    """วางเสียงประกอบลงราง 2 ข้อ: (1) เสียงถัดไปเริ่มเมื่อไร เสียงก่อนหน้าจางหายก่อน ไม่ซ้อนกันจนตีกัน
    (2) ช่วงที่มีคนพูด (ref = ความดังเสียงพูด, None = คลิปไม่มีเสียงพูด) กดเสียงประกอบให้เบากว่าเสียงพูดตรงนั้นอย่างน้อย gap dB ไม่กลบคำพูด · คืนรางเสียงประกอบ"""
    n = len(v); fx = np.zeros((n, 2)); cut = []; F = int(.05 * SR); span = []
    items = sorted(((i, y[:max(0, n - i)], k) for i, y, k in items if 0 <= i < n), key=lambda q: q[0])
    for j, (i, y, k) in enumerate(items):
        if j + 1 < len(items) and items[j + 1][0] - i < len(y):
            e = max(1, items[j + 1][0] - i)
            if short(y[e:]) > max(short(y) - 30, -90): cut.append((i / SR, k, items[j + 1][2]))      # หางที่ยังได้ยินจริงเท่านั้นถึงนับว่าซ้อน
            y = y[:e].copy(); m = min(F, e); y[e - m:] *= np.linspace(1, 0, m + 1)[1:, None] if m == e else np.linspace(1, 0, m)[:, None]
        fx[i:i + len(y)] += y; span.append((i, len(y), k))
    H, W = SR // 100, SR // 5      # วัดทุก 10 ms ช่วงละ 200 ms (ฟังเป็นคำ ไม่ใช่เป็นพยางค์)
    def lev(p):
        c = np.cumsum(np.r_[0, p]); t = np.arange(0, n, H); a = np.clip(t - W // 2, 0, n); b = np.clip(t + W // 2, 0, n)
        return 10 * np.log10((c[b] - c[a]) / np.maximum(b - a, 1) + 1e-12)
    def wide(x, r):      # ค่ามากสุดในช่วง ±r ช่อง ไม่วนข้ามหัวท้ายคลิป
        p = np.r_[np.full(r, -np.inf), x, np.full(r, -np.inf)]; return np.max([p[s:s + len(x)] for s in range(2 * r + 1)], 0)
    Ls, Lf = lev(v ** 2), lev((fx ** 2).max(1)); Lw = wide(Ls, 20)      # เสียงประกอบวัดข้างที่ดังกว่า (ซ้าย/ขวา) · ความดังของคำนั้นทั้งคำ (±200 ms) ไม่ใช่ปลายพยางค์ที่เบา
    g = np.zeros(len(Ls)) if ref is None else np.where((Ls > max(ref - 20, -60)) & (Lw > max(ref - 12, -52)), np.minimum(0, Lw - gap - Lf), 0)      # ช่วงเงียบ (ไม่มีคนพูด) ไม่แตะ
    if len(g): g = -wide(-g, 10)      # ลดล่วงหน้า/ค้างไว้ 100 ms ไม่ให้เสียงวูบวาบ
    t = np.arange(0, n, H); fx *= 10 ** (np.interp(np.arange(n), t, g) / 20)[:, None] if n else 1
    if say:
        low = []
        for i, m, k in span:
            d = g[i // H:(i + m) // H + 1].min(initial=0)
            if d < -1: low.append(f'{i / SR:.1f} วิ {k} −{-d:.0f} dB')
        print('เสียงประกอบ: ' + ('ลดเสียงไม่ให้กลบคำพูด ' + ' · '.join(low) if low else 'ไม่กลบคำพูด') + ' | ' + ('ตัดหางที่ซ้อนกัน ' + ' · '.join(f'{t:.1f} วิ {a}→{b}' for t, a, b in cut) if cut else 'ไม่ซ้อนกัน'))
    return fx


def extra(path):
    """ไฟล์นี้เป็นเสียงชุดใหม่ตัวเดิม (ไม่ใช่ไฟล์ที่ผู้ใช้วางทับชื่อเดียวกัน)"""
    k = os.path.splitext(os.path.basename(path))[0]
    try: return k in EXTRA and len(EXTRA[k]) > 4 and EXTRA[k][4] == hashlib.sha1(open(path, 'rb').read()).hexdigest()
    except OSError: return False
LABEL = {**{k: v[:3] for k, v in EXTRA.items()}, **INFO}


# ---------- 6 เสียงชุดแรก ----------
def whoosh():
    """ลมผ่านหน้าตอนเปลี่ยนฉาก (สองลำโพง ขวาไปซ้ายตามภาพ) ต้องเรียบ: ไม่มีเสียงทุ้ม และรีดความดังให้นิ่ง ไม่งั้นได้ยินเป็น "ครืดๆ" """
    rng = np.random.default_rng(7); n = int(SR * .6); u = np.arange(n) / n; pan = .4 * np.cos(np.pi * u); out = np.zeros((int(SR * 1.1), 2))
    f = np.maximum(np.fft.rfftfreq(2 * n, 1 / SR), 1); flt = lambda x, g: np.fft.irfft(np.fft.rfft(x, 2 * n) * g, 2 * n)[:n]
    e = np.where(u < .42, np.sin(np.pi * u / .84) ** 2, np.cos(np.pi * (u - .42) / 1.16) ** 2)
    def air(lo, hi):
        x = flt(rng.standard_normal(n), 1 / np.sqrt((1 + (lo / f) ** 4) * (1 + (f / hi) ** 4)) / np.sqrt(f))
        return x / np.sqrt(np.maximum(flt(x ** 2, np.exp(-(f / 70) ** 2)), 0) + 1e-3 * np.mean(x ** 2))
    for lo, hi, g in ((450, 1500, e), (900, 3200, .45 * e ** 2), (2000, 6000, .16 * e ** 3)):      # ใกล้ตัว = ใสขึ้น
        for c, s in ((0, -1), (1, 1)): out[:n, c] += (air(lo, hi) * .8 + air(lo, hi) * .3) * g * np.sqrt((1 + s * pan) / 2)
    m = 2 * len(out); t = np.arange(len(out)) / SR                                               # หางก้องบาง ๆ ให้ไม่แห้ง
    for c in (0, 1):
        ir = rng.standard_normal(len(t)) * np.exp(-t / .09) * np.minimum(1, t / .015); F = np.fft.rfft(ir, m) / np.sqrt(1 + (np.fft.rfftfreq(m, 1 / SR) / 2500) ** 4)
        w = np.fft.irfft(np.fft.rfft(out[:, c], m) * F, m)[:len(out)]; out[:, c] += w * .3 * np.sqrt(np.sum(out[:, c] ** 2) / np.sum(w ** 2))
    return out / np.abs(out).max() * .22 * np.minimum(1, (t[-1] - t) / .1)[:, None]


def sfx(kind):
    rng = np.random.default_rng(7); T = lambda d: np.arange(int(SR * d)) / SR
    if kind == 'whoosh':
        return whoosh()
    if kind == 'pop':
        t = T(.12); f = 420 + 500 * np.exp(-t * 40); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38) * .5
    if kind == 'tick':
        t = T(.06); return np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 90) * .4
    if kind == 'ding':
        t = T(.8); return (np.sin(2 * np.pi * 1318.5 * t) + .5 * np.sin(2 * np.pi * 1975.5 * t)) * np.exp(-t * 6) * np.minimum(1, t * 400) * .2
    if kind == 'alert':
        t = T(.32); e = np.where(t < .14, np.exp(-t * 12), np.exp(-(t - .14) * 12)); f = np.where(t < .14, 392, 311); return np.sin(2 * np.pi * np.cumsum(f) / SR) * e * np.minimum(1, t * 300) * .34
    if kind == 'crash':
        t = T(.9); n = rng.standard_normal(len(t)); low = np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-t * 14)) / SR); return (n * np.exp(-t * 9) * .4 + low * np.exp(-t * 7) * .6) * np.minimum(1, t * 600) * .8
    return np.zeros(1)


# ---------- เครื่องมือ ----------
T = lambda d: np.arange(int(SR * d)) / SR


def noise(rng, n, lo, hi):
    """เสียงซ่าเฉพาะช่วงความถี่ เสียงสูงเบาลงเหมือนของจริง"""
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1); x = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) / np.sqrt((1 + (lo / f) ** 6) * (1 + (f / hi) ** 6) * f), n)
    return x / np.sqrt(np.mean(x ** 2))


def hit(d, modes, soft=.001):
    """เคาะวัตถุ: modes = [(Hz, ความดัง, วินาทีที่จางเหลือ 1/e)] เสียงสูงหายก่อน · soft = หัวไม้นุ่มแค่ไหน"""
    t = T(d); return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / q) for f, a, q in modes) * np.minimum(1, t / soft) * np.minimum(1, (d - t) / .01)


def burst(rng, lo, hi, q, d=None):
    t = T(d or q * 7); return noise(rng, len(t), lo, hi) * np.exp(-t / q) * np.minimum(1, t / .0004) * .3


def bell(f, d=.9, q=.3, k=1): return hit(d, [(f, 1, q), (f * 1.003, .4, q * .9), (f * 2, .16 * k, q * .5), (f * 2.76, .14 * k, q * .3), (f * 5.4, .04 * k, q * .12)], .002)


def scene(d, *items):
    """วางหลายเสียงบนเส้นเวลา: (วินาที, เสียง, ซ้ายขวา -1..1)"""
    out = np.zeros((int(SR * d), 2))
    for at, x, pan in items:
        i = int(at * SR); x = x[:max(0, len(out) - i)]; p = (pan + 1) * np.pi / 4; out[i:i + len(x), 0] += x * np.cos(p) * 1.414; out[i:i + len(x), 1] += x * np.sin(p) * 1.414
    return out


def room(x, wet=.25, size=.35):
    """เสียงก้องของห้องเล็ก ไม่ให้แห้ง"""
    n = len(x) + int(SR * size); m = 2 * n; t = np.arange(n) / SR; y = np.zeros((n, 2)); y[:len(x)] = x; rng = np.random.default_rng(11); f = np.fft.rfftfreq(m, 1 / SR); o = y.copy()
    for c in (0, 1):
        ir = rng.standard_normal(n) * np.exp(-t * 6.9 / size) * np.minimum(1, t / .006)
        for _ in range(6): ir[int(rng.uniform(.004, .03) * SR)] += rng.uniform(6, 14) * rng.choice((-1, 1))
        F = np.fft.rfft(ir, m) / np.sqrt(1 + (f / 4000) ** 4) / np.sqrt(1 + (250 / np.maximum(f, 1)) ** 4); w = np.fft.irfft(np.fft.rfft(y[:, c], m) * F, m)[:n]
        o[:, c] += w * wet * np.sqrt(np.sum(y[:, c] ** 2) / (np.sum(w ** 2) + 1e-12))
    return o * np.minimum(1, (t[-1] - t) / .08)[:, None]


def loud(x):
    """ความดังตามหูคน (ช่วง 100 ms ที่ดังสุด หูไวกับเสียงกลางมากกว่าเสียงทุ้ม)"""
    m = len(x) + SR // 10; f = np.maximum(np.fft.rfftfreq(m, 1 / SR), 1); A = (12194 ** 2 * f ** 4) / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194 ** 2)) * 1.26
    x = x if x.ndim == 2 else np.stack([x, x], 1); p = sum(np.fft.irfft(np.fft.rfft(x[:, c], m) * A, m) ** 2 for c in (0, 1)) / 2; k = SR // 10; s = np.cumsum(np.r_[0, p])
    return 10 * np.log10(max((s[k:] - s[:-k]).max() / k, 1e-12))


def level(x, db, peak=.85): return x * min(10 ** ((db - loud(x)) / 20), peak / np.abs(x).max())


# ---------- 22 เสียงเพิ่ม · แต่ละตัวคืน (เสียง, ความดัง) ----------
def more(kind):
    r = np.random.default_rng(sum(map(ord, kind))); u = r.uniform
    if kind == 'click':
        a = lambda k: np.r_[burst(r, 1800, 7000, .0016, .05) * k + hit(.05, [(2350 * k, .5, .004), (1080, .5, .006)], .0003)]
        return room(scene(.2, (0, a(1), .05), (.085, a(1.12) * .6, .05)), .18, .2), -25
    if kind == 'pingpong':
        c = lambda f: hit(1.2, [(f, 1, .42), (f * 2, .28, .2), (f * 3.01, .12, .11), (f * 4.2, .05, .05)], .002)
        return room(scene(1.6, (0, c(784), -.15), (.34, c(622.3), .15)), .3, .6), -21
    if kind == 'chat': return room(scene(.5, (0, bell(784, .3, .07, .5), -.1), (.085, bell(1174.7, .4, .12, .5), .1)), .25), -22
    if kind == 'keys':
        it, t = [], 0
        for i in range(9): k = u(.75, 1.2); it.append((t, (burst(r, 900, 4800, .003, .06) * .8 + hit(.06, [(310 * k, .8, .011), (1450 * k, .3, .005)], .0005)) * u(.6, 1), u(-.25, .25))); t += u(.075, .135)
        return room(scene(t + .1, *it), .2, .2), -25
    if kind == 'pen':
        it, t = [], 0
        for d in (.13, .1, .17, .12, .24):
            q = T(d); it.append((t, noise(r, len(q), 1500, 5200) * np.sin(np.pi * q / d) ** .8 * (.75 + .25 * np.sin(2 * np.pi * u(16, 24) * q)) * u(.7, 1), u(-.2, .2))); t += d + u(.02, .045)
        return room(scene(t, *it), .15, .2), -32
    if kind == 'paper':
        q = T(.34); e = np.sin(np.pi * (q / .34) ** .7) ** 1.6; it = [(0, noise(r, len(q), 900, 5200) * e * .55, .25), (.02, noise(r, len(q), 1500, 8000) * e ** 2 * .3, -.3)]
        it += [(.03 + .27 * u(0, 1), burst(r, 1500, 6500, u(.002, .006)) * u(.5, 1.6), u(-.5, .5)) for _ in range(26)] + [(.31, burst(r, 350, 2600, .014) * 2.2, -.2)]
        return room(scene(.5, *it), .2, .25), -24
    if kind == 'stamp': return room(scene(.35, (0, hit(.3, [(118, 1.2, .05), (236, .8, .035), (520, .5, .02), (1240, .2, .008)], .0015) + burst(r, 300, 2600, .009, .3) * 1.3, 0), (.11, burst(r, 900, 3200, .006) * .25, .1)), .3, .3), -20
    if kind == 'coin':
        c = lambda k, q: hit(.5, [(3120 * k, 1, q), (4870 * k, .6, q * .7), (7230 * k, .3, q * .4), (1890 * k, .25, q * .5)], .0004)
        return room(scene(.9, (0, c(1, .1), -.2), (.09, c(1.09, .07) * .6, .2), (.2, c(.96, .12) * .75, .1), (.29, c(1.04, .06) * .4, -.1), (.35, c(1.04, .05) * .28, -.1), (.39, c(1.04, .05) * .2, -.1)), .25, .4), -24
    if kind == 'cash':
        ch = hit(1.1, [(2093, 1, .3), (2100, .5, .26), (4190, .5, .17), (5730, .25, .09), (3140, .3, .14)], .0006)
        return room(scene(1.3, (0, burst(r, 500, 3800, .008) * 1.6 + hit(.056, [(420, .8, .012)]), -.1), (.09, burst(r, 900, 5000, .006) * 1.2, .1), (.15, ch * .6, .1), (.22, ch * .3, -.15), (.2, hit(.2, [(170, .6, .04), (380, .4, .03)]), 0)), .25, .45), -22
    if kind == 'count':
        it = [(.8 * (1 - (1 - i / 15) ** .5), hit(.05, [((900 + 34 * i), 1, .008), ((900 + 34 * i) * 2.6, .25, .004)], .0008) * (.5 + .03 * i), .25 * (-1) ** i) for i in range(16)]
        return room(scene(.95, *it), .2, .25), -25
    if kind == 'success': return room(scene(1.4, *[(i * .085, bell(f, 1.1, .2 + .06 * i, .6) * g, p) for i, (f, g, p) in enumerate(((523.25, .7, -.25), (659.25, .75, -.1), (783.99, .8, .1), (1046.5, 1, .25)))]), .32, .6), -21
    if kind == 'wrong':
        q = T(.17); b = lambda f: sum(np.sin(2 * np.pi * f * k * q) / k ** 1.35 for k in range(1, 9)) * np.minimum(1, np.minimum(q / .008, (q[-1] - q) / .03))
        return room(scene(.5, (0, b(277.2), 0), (.2, np.r_[b(207.7)] * 1.05, 0)), .22, .25), -23
    if kind == 'heart':
        b = lambda k: hit(.22, [(70 * k, .6, .06), (140 * k, 1, .05), (270 * k, .7, .035), (410 * k, .25, .02)], .006)
        return room(scene(1.5, *[(t + o, b(k) * g, 0) for t in (0, .8) for o, k, g in ((0, 1, 1), (.24, 1.22, .7))]), .15, .3), -23
    if kind == 'clock':
        b = lambda k: hit(.09, [(1750 * k, 1, .012), (3300 * k, .5, .007), (620 * k, .35, .018)], .0004) + burst(r, 2000, 6000, .0015, .09) * .5
        return room(scene(1.7, *[(i * .5, b((1, .78)[i % 2]), (-.15, .15)[i % 2]) for i in range(4)]), .3, .35), -25
    if kind == 'phone':
        n = lambda f: hit(.4, [(f, 1, .12), (f * 3.93, .16, .03), (f * 2, .12, .06)], .0015)
        return room(scene(1.5, *[(i * .125, n(f) * g, (-.12, .12)[i % 2]) for i, (f, g) in enumerate(((1046.5, 1), (1318.5, .8), (1568, .9), (1318.5, .7), (1046.5, 1), (1318.5, .8), (1568, .9), (2093, 1)))]), .25, .4), -23
    if kind == 'horn':
        q = T(.42); w = sum(g * sum(np.sin(2 * np.pi * f * k * q + k) * np.exp(-((f * k - 1100) / 1500) ** 2) for k in range(1, 12)) for f, g in ((415, 1), (523, .9)))
        return room(scene(.5, (0, np.tanh(w * .5) * np.minimum(1, np.minimum(q / .018, (q[-1] - q) / .05)), .1)), .35, .6), -22
    if kind == 'brake':
        q = T(.75); j = np.cumsum(r.standard_normal(len(q))); j = np.convolve(np.interp(q, np.linspace(0, .75, 60), r.standard_normal(60)), np.ones(480) / 480, 'same'); f = 1180 - 260 * (q / .75) ** 1.6 + 22 * j; p = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(p) + .45 * np.sin(2 * p + 1) + .5 * np.sin(p * 1.31) + .18 * np.sin(3 * p)) * (.8 + .2 * j / 2) * .5 + noise(r, len(q), 900, 4200) * .22
        return room(scene(.85, (0, x * np.minimum(1, q / .07) * np.minimum(1, (.75 - q) / .12), 0)), .3, .5), -24
    if kind == 'siren':
        q = T(2); f = 620 + 620 * np.sin(np.pi * q / 2) ** 1.2; p = 2 * np.pi * np.cumsum(f) / SR; w = np.sin(p) + .3 * np.sin(2 * p) + .16 * np.sin(3 * p)
        x = scene(2, (0, w * np.sin(np.pi * q / 2) ** .7, 0)); pan = np.linspace(-.5, .5, len(q)); x[:, 0] *= np.sqrt((1 - pan) / 2) * 1.4; x[:, 1] *= np.sqrt((1 + pan) / 2) * 1.4
        return room(x, .45, .9), -26
    if kind == 'glass':
        it = [(0, burst(r, 1500, 8000, .03) * 1.4, 0), (0, hit(.1, [(900, .6, .012), (2300, .5, .01)], .0005), 0)]
        for _ in range(34): k = r.uniform(2400, 7600); a = .75 * u(0, 1) ** 1.9; it.append((a, hit(.2, [(k, 1, .035), (k * 1.47, .5, .02), (k * 2.09, .2, .01)], .0004) * u(.1, .42) * np.exp(-a * 1.8), u(-.7, .7)))
        return room(scene(1.1, *it), .22, .4), -23
    if kind == 'thunder':
        q = T(2.2); sw = np.interp(q, np.linspace(0, 2.2, 16), [.2, 1, .7, .85, .5, .62, .4, .45, .3, .3, .2, .18, .12, .08, .04, 0]); w = lambda: noise(r, len(q), 60, 420) * sw + noise(r, len(q), 300, 1300) * sw ** 2.4 * .35
        a, b = w(), w(); return room(scene(2.2, (0, a, -.4), (0, b, .4), *[(.03 + .14 * u(0, 1), burst(r, 600, 4000, .012) * u(.4, 1.3), u(-.4, .4)) for _ in range(7)]), .35, 1.2), -24
    if kind == 'sparkle': return room(scene(1.3, *[(i * .052 + u(0, .012), bell(f, .7, .13, .7) * (.4 + .06 * i), u(-.6, .6)) for i, f in enumerate((1046.5, 1174.7, 1318.5, 1568, 1760, 2093, 2349.3, 2637, 3136))]), .4, .7), -24
    if kind == 'camera':
        a = burst(r, 1200, 6500, .006, .06) * 1.3 + hit(.06, [(1650, .5, .006), (620, .5, .009)], .0004); b = burst(r, 800, 5000, .009, .08) + hit(.08, [(980, .5, .009), (410, .5, .013)], .0004)
        q = T(.07); return room(scene(.3, (0, a, -.08), (.012, noise(r, len(q), 2000, 6000) * np.sin(np.pi * q / .07) * .12, 0), (.1, b * .9, .08)), .2, .22), -24


# ---------- รุ่นเสียงจริงขึ้น (แบบอย่างจากคลิปตัวอย่างของผู้ใช้) ----------
# หลัก: ไม่ใช้ไซน์ล้วน · เสียงแฝงตัวบนจางเร็วกว่าเสียงหลัก · ระดับเสียงสั่นเล็กน้อย · ซ้ายขวาไม่เหมือนกันเป๊ะ · หางจางจนเงียบเสมอ
def tone(d, f0, parts, rng, soft=.002, drop=0, wob=0):
    """เสียงมีระดับ: parts = [(อัตราส่วน, ความดัง, วินาทีที่จางเหลือ 1/e)] · drop = ระดับเสียงตกนิดตอนเคาะ · wob = สั่นเล็กน้อย"""
    t = T(d); out = np.zeros(len(t))
    for k, a, q in parts:
        if f0 * k >= SR * .45: continue      # สูงเกินที่ไฟล์เก็บได้ จะพับเป็นเสียงเพี้ยน
        f = f0 * k * (1 + rng.uniform(-.0015, .0015)) * (1 + drop * np.exp(-t / .012)) * (1 + wob * np.sin(2 * np.pi * rng.uniform(4, 6) * t + rng.uniform(0, 6)))
        out += a * np.sin(2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 6.28)) * np.exp(-t / q)
    return out * np.minimum(1, t / soft) * fade(t, d, min(.06, d / 2))


def fade(t, d, tail=.06): return np.clip((d - t) / tail, 0, 1) ** 2


def wide(x, rng, amt=.3, ms=.6):
    """ทำให้กว้างซ้ายขวา: อีกข้างหน่วงเวลาและสีเสียงต่างไปนิด"""
    k = int(SR * ms / 1000); y = np.r_[np.zeros(k), x[:len(x) - k]]; return np.stack([x * (1 + amt * .1), x * (1 - amt) + y * amt], 1)


def spread(x, amt=.3, ms=.6):
    """เสียงสองข้างอยู่แล้ว: ข้างขวาหน่วงนิดเดียว ให้กว้างขึ้น"""
    k = int(SR * ms / 1000); y = x.copy(); y[k:, 1] = x[:-k, 1] * amt + x[k:, 1] * (1 - amt); return y


def strike(rng, lo=2500, hi=9000, q=.0025, g=.25):
    """แก๊กเบา ๆ ตอนไม้/โลหะกระทบ"""
    t = T(q * 8); return noise(rng, len(t), lo, hi) * np.exp(-t / q) * np.minimum(1, t / .0003) * g


def real(kind):
    r = np.random.default_rng(sum(map(ord, kind)) + 101); u = r.uniform
    if kind == 'ding':      # ติ๊งยาว 2.64 kHz เสียงแฝง 2.6 เท่าหายใน 0.15 วิ เบาลง 20 dB ที่ ~0.65 วิ
        x = tone(1.7, 2640, [(1, 1, .3), (1.0018, .35, .26), (2.6, .11, .05), (4.15, .05, .025), (.5, .03, .2)], r, .0015, .006) + np.r_[strike(r), np.zeros(int(1.7 * SR) - len(strike(r)))]
        return room(wide(x, r, .12), .16, .5), -26
    if kind == 'tick':      # ติ๊ง 2 โน้ตสั้นไล่ลง 2.23 → 1.77 kHz เสียงแฝง 4 เท่า เบากว่า 18 dB
        n = lambda f: tone(.4, f, [(1, 1, .05), (1.002, .3, .045), (4, .13, .015), (2.76, .06, .02)], r, .0012, .008)
        return room(scene(.5, (0, n(2230) + np.r_[strike(r, q=.0015), np.zeros(len(n(1)) - len(strike(r, q=.0015)))], -.05), (.07, n(1770) * .85, .05)), .14, .3), -26
    if kind == 'pop':       # ป๊อปลอยขึ้น 2 → 7 kHz ใน 0.12 วิ เส้นขนานกัน ซ้ายขวาไม่เหมือนกัน
        def sw(f0, f1, ph):
            t = T(.16); f = f0 * (f1 / f0) ** np.minimum(1, t / .12); e = np.minimum(1, t / .004) * np.exp(-np.maximum(0, t - .02) / .045)
            return sum(a * np.sin(2 * np.pi * np.cumsum(f * k) / SR + ph * k) for k, a in ((1, 1), (1.5, .35), (2, .22))) * e * fade(t, .16, .03)
        body = tone(.05, 260, [(1, 1, .012), (2.3, .3, .006)], r, .0008, .3) * .5
        L = sw(1900, 6600, 0); R = sw(2150, 7300, 1.3); L[:len(body)] += body; R[:len(body)] += body
        return room(np.stack([L, R], 1), .12, .25), -27
    if kind == 'sparkle':   # วิ้งไล่ขึ้น 7.5 → 12.6 kHz ใน 0.25 วิ โน้ตค้างซ้อน + ชั้นต่ำกว่า 1 ช่วงคู่แปดเบา ๆ ให้มีเนื้อ
        it = []
        for i, st in enumerate((0, 2, 3, 5, 7, 9)):
            f = 7500 * 2 ** (st / 12); g = .5 + .1 * i
            it.append((i * .045 + u(0, .006), tone(.9, f, [(1, 1, .14), (1.004, .4, .12), (2.4, .12, .03)], r, .001, .004) * g, u(-.45, .45)))
            it.append((i * .045 + .004, tone(.7, f / 2, [(1, 1, .1), (2.76, .2, .03)], r, .002) * g * .25, u(-.3, .3)))
        return room(scene(1.3, *it), .3, .6), -27
    if kind == 'whoosh':    # ซ่าวูบ 3–16 kHz + ชั้นกลางเบา ๆ ยาว 0.45 วิ ค่อยขึ้นค่อยลง ช่วงความถี่เลื่อนขึ้นแล้วลงเหมือนของผ่านหน้า
        d = .45; t = T(d); e = np.sin(np.pi * (t / d) ** .8) ** 2
        def band(lo, hi):
            x = noise(r, len(t) * 2, lo, hi)[:len(t)]; X = np.fft.rfft(x); X[np.fft.rfftfreq(len(x), 1 / SR) > 19000] = 0; return np.fft.irfft(X, len(x))      # ตัดเสียงเกินหูได้ยิน
        a, b, c = band(3000, 16000), band(3000, 16000), band(700, 2600)
        L = (a * .8 + c * .35) * e; R = (b * .8 + c * .33) * np.r_[np.zeros(int(.02 * SR)), e[:-int(.02 * SR)]]
        return room(np.stack([L, R], 1) * fade(t, d, .05)[:, None], .22, .4), -24
    if kind == 'chat':      # ข้อความเข้า: 2 โน้ตขึ้น เสียงแก้ว/โลหะเล็ก
        n = lambda f: tone(.6, f, [(1, 1, .09), (1.003, .35, .08), (2.76, .12, .025), (4, .07, .015)], r, .0012, .006)
        return room(scene(.75, (0, n(1568) + np.r_[strike(r, q=.0012, g=.15), np.zeros(len(n(1)) - len(strike(r, q=.0012)))], -.1), (.09, n(2093), .1)), .2, .4), -25
    if kind == 'pingpong':  # กริ่งประตู: แท่งโลหะ (โหมด 1 : 2.76 : 5.40) ตีแล้วค้าง
        bar = lambda f: tone(1.4, f, [(1, 1, .5), (1.002, .3, .45), (2.756, .22, .16), (5.404, .07, .05)], r, .002, .004) + np.r_[strike(r, 1500, 6000, .002, .2), np.zeros(int(1.4 * SR) - len(strike(r, 1500, 6000, .002)))]
        return room(scene(1.9, (0, bar(784), -.15), (.36, bar(622.3), .15)), .3, .7), -23
    if kind == 'alert':     # เตือน: 2 โน้ตลง เนื้อเสียงหนาแบบเครื่องเป่า ไม่ใช่ไซน์
        def note(f, d):
            t = T(d); v = 1 + .004 * np.sin(2 * np.pi * 5.5 * t); p = 2 * np.pi * np.cumsum(f * v) / SR
            x = sum(np.sin(k * p + u(0, 6)) / k ** 1.25 * np.exp(-t * (2 + k * .9)) for k in range(1, 12))
            return x * np.minimum(1, t / .01) * fade(t, d, .05)
        return room(spread(scene(.5, (0, note(784, .16), 0), (.17, note(622.3, .24), 0)), .25), .22, .35), -25
    if kind == 'wrong':     # แอ๊ด ผิด: ออดเกมโชว์ 2 เสียงเพี้ยนกันเล็กน้อย เสียงตกท้ายโน้ต
        def buzz(f, d):
            t = T(d); out = np.zeros(len(t))
            for det in (-.006, .006):
                fr = f * (1 + det) * (1 - .05 * np.maximum(0, t - d * .55) / d); p = 2 * np.pi * np.cumsum(fr) / SR
                out += sum(np.sin(k * p) / k ** 1.1 * np.exp(-((f * k - 1400) / 2600) ** 2) for k in range(1, 18))
            return out * np.minimum(1, t / .006) * fade(t, d, .05)
        a = buzz(277.2, .2); b = buzz(207.7, .32)
        return room(spread(scene(.65, (0, a, 0), (.22, b, 0)), .3), .2, .3), -24
    return None


def read_all():
    """ไฟล์ทุกเสียงในคลัง รวมไฟล์ที่ผู้ใช้วางเพิ่มเอง: {ชื่อ: ที่อยู่ไฟล์}"""
    return {os.path.splitext(f)[0]: os.path.join(DIR, f) for f in sorted(os.listdir(DIR), key=lambda f: (not f.lower().endswith('.flac'), f)) if f.lower().endswith(('.flac', '.mp3', '.wav', '.m4a', '.ogg', '.aac'))} if os.path.isdir(DIR) else {}


def ours(path):
    """ไฟล์นี้เป็นเสียงเดิมของ Skill ไหม (ผู้ใช้อาจวางไฟล์ของตัวเองทับชื่อเดิม)"""
    try: return json.load(open(os.path.join(DIR, 'ours.json'), encoding='utf-8')).get(os.path.basename(path)) == hashlib.sha1(open(path, 'rb').read()).hexdigest()
    except (OSError, ValueError): return False


def build():
    from common import FF
    os.makedirs(DIR, exist_ok=True); mark = {}
    for k in INFO:
        z = real(k); x = level(*z) if z else sfx(k) if k in ('whoosh', 'pop', 'tick', 'ding', 'alert', 'crash') else level(*more(k)); x = x if x.ndim == 2 else np.stack([x, x], 1); x = x / GAIN.get(k, 1)
        assert np.isfinite(x).all() and np.abs(x).max() < 1, k
        subprocess.run([FF, '-nostdin', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-map_metadata', '-1', '-fflags', '+bitexact', '-sample_fmt', 's16', os.path.join(DIR, k + '.flac')], input=x.astype('<f4').tobytes(), check=True)
        mark[k + '.flac'] = hashlib.sha1(open(os.path.join(DIR, k + '.flac'), 'rb').read()).hexdigest()
        print(f'{k:9} {len(x) / SR:.2f} วิ ดัง {loud(x):.1f} ยอด {np.abs(x).max():.2f}')

    json.dump(mark, open(os.path.join(DIR, 'ours.json'), 'w', encoding='utf-8'), indent=1)


def page(out):
    from common import FF
    lib, cat = read_all(), {}
    order = list(INFO) + list(EXTRA)
    for k in sorted(lib, key=lambda k: order.index(k) if k in order else 999):
        if k in HIDE and ours(lib[k]): continue      # เสียงที่ผู้ใช้ไม่เอา ไม่โชว์ให้เลือก (ถ้าผู้ใช้วางไฟล์ชื่อเดียวกันเองยังโชว์)
        cat.setdefault(LABEL[k][2] if k in LABEL else 'เสียงที่เพิ่มเอง', []).append(k)
    def card(k):
        n, use = LABEL[k][:2] if k in LABEL else (k, ''); a = subprocess.run([FF, '-nostdin', '-v', 'error', '-i', lib[k], '-vn', '-af', 'volume=8dB,alimiter=limit=0.9', '-b:a', '96k', '-f', 'mp3', '-'], capture_output=True)
        if a.returncode: print('ข้ามไฟล์ที่เปิดไม่ได้: ' + os.path.basename(lib[k])); return ''
        a = a.stdout
        return f'<button type="button" data-a="{base64.b64encode(a).decode()}"><b>{html.escape(n)}</b><span>{html.escape(use)}</span><code>{html.escape(k)}</code></button>'
    body = ''.join(f'<h2>{c}</h2><div class="g">{"".join(map(card, ks))}</div>' for c, ks in cat.items())
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); open(out, 'w', encoding='utf-8').write(f'''<!DOCTYPE html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>คลังเสียงประกอบ</title><style>
body{{margin:0 auto;padding:24px 16px 48px;max-width:960px;font:16px/1.5 "Noto Sans Thai","Leelawadee UI",sans-serif;background:#f6f8fb;color:#1c2330}}h1{{font-size:26px;margin:0}}h2{{font-size:18px;margin:28px 0 10px}}p{{margin:4px 0;color:#5f6b7a}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}}button{{text-align:left;font:inherit;color:inherit;background:#fff;border:1px solid #dde1e7;border-radius:12px;padding:12px 14px;cursor:pointer;display:flex;flex-direction:column;gap:2px}}
button:hover,button:focus-visible{{border-color:#2c317d;outline:none}}button.on{{background:#fef0e1;border-color:#2c317d}}b{{font-size:17px}}span{{font-size:14px;color:#5f6b7a}}code{{font-size:13px;color:#2c317d}}</style></head><body><h1>คลังเสียงประกอบ {sum(map(len, cat.values()))} เสียง</h1><p>กดที่การ์ดเพื่อฟัง ในคลิปจริงเสียงจะเบากว่านี้เพราะอยู่ใต้เสียงพูด</p>{body}
<script>let now;document.querySelectorAll('button').forEach((b)=>b.onclick=()=>{{now?.pause();document.querySelector('.on')?.classList.remove('on');now=new Audio('data:audio/mpeg;base64,'+b.dataset.a);b.classList.add('on');now.onended=()=>b.classList.remove('on');now.play()}})</script></body></html>''')
    print(out)


if __name__ == '__main__':
    from common import say_error
    if sys.argv[1:] == ['build']: build()
    elif len(sys.argv) == 3 and sys.argv[1] == 'page': page(sys.argv[2])
    else: say_error('ใช้ sounds.py page <ไฟล์.html>')
