"""Source segments used in the edit (seconds in source clip). warm = decode start for recurrent models;
vin/vout = usable video range incl. handles. Frame k of a segment = source time warm + k/60."""
import os
REPO = '/home/user/videoedit'
FILES = {c: f'{REPO}/' + [f for f in os.listdir(REPO) if f.endswith(f'_{c}.mov')][0]
         for c in ['C134','C136','C137','C138','C139','C140','C141','C142']}
SEGS = {
 'S01':  dict(clip='C138', warm=7.40,   vin=8.40,   vout=31.90),
 'S02':  dict(clip='C139', warm=42.00,  vin=42.80,  vout=64.70),
 'S03':  dict(clip='C142', warm=70.00,  vin=70.80,  vout=94.70),
 'S04':  dict(clip='C139', warm=210.00, vin=210.90, vout=228.80),
 'S05a': dict(clip='C142', warm=183.60, vin=184.40, vout=202.20),
 'S05b': dict(clip='C142', warm=230.10, vin=230.90, vout=238.90),
 'S06':  dict(clip='C140', warm=0.00,   vin=0.90,   vout=15.30),
 'S07':  dict(clip='C141', warm=60.60,  vin=61.50,  vout=83.60),
 'S08':  dict(clip='C141', warm=149.50, vin=150.30, vout=175.60),
 # ---- revision 2: renditions with steadier eye-line / no slips (see EDL.md) ----
 'N01a': dict(clip='C142', warm=0.20,   vin=1.00,   vout=6.40),    # 各位委員好，我是…孔令妍
 'N01b': dict(clip='C142', warm=17.00,  vin=17.80,  vout=36.90),   # 主修法律… → 科學轉譯者 (leans to camera at 36.9)
 'N05b': dict(clip='C139', warm=294.30, vin=295.10, vout=302.20),  # 並以兩校圖書館… 完成兩篇初稿 (replaces the mosquito take)
 'N06a': dict(clip='C142', warm=244.60, vin=245.40, vout=252.60),  # 見學重在雙向交流：我將在美西與美東…
 'N07c': dict(clip='C142', warm=279.20, vin=280.00, vout=286.60),  # 舉辦八場演講…觸及四百八十人以上
 'N08b': dict(clip='C142', warm=314.90, vin=315.70, vout=323.80),  # 圓夢基金正是… 腦科學的實踐者
}
FPS = 60
def decode_cmd(seg, pix='rgb24', scale=None, start=None, dur=None):
    s = SEGS[seg]
    st = s['warm'] if start is None else start
    du = (s['vout'] - st) if dur is None else dur
    vf = 'fps=60'
    if scale: vf += f',zscale=w={scale[0]}:h={scale[1]}:filter=spline36:matrixin=709:rangein=limited'
    vf += f',zscale=matrixin=709:rangein=limited:matrix=709:range=full,format={pix}' if pix != 'gray' else f',format={pix}'
    return ['ffmpeg', '-v', 'error', '-ss', f'{st:.4f}', '-i', FILES[s['clip']], '-t', f'{du:.4f}', '-an', '-vf', vf, '-f', 'rawvideo', '-pix_fmt', pix, '-']
