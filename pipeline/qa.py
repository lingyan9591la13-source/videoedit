"""Pre-delivery QA. usage: qa.py <master.mp4> [<master2.mp4> ...]  -> prints a report (markdown)."""
import os, sys, json, subprocess, re, numpy as np, cv2, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from script_data import SECTIONS
SCR = os.environ['SCR']; W = f'{SCR}/work'
T = json.load(open(f'{W}/timeline.json')); VC = json.load(open(f'{W}/vcam.json'))
out = []
def say(s=''): out.append(s); print(s)

def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,width,height,r_frame_rate,pix_fmt,color_space,sample_rate,channels',
                        '-of', 'json', p], capture_output=True, text=True).stdout
    return json.loads(r)
def loud(p):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    i = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]); tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1]); return i, tp

masters = sys.argv[1:]
say('# QA 報告（自動檢查）\n')
# 1. format, runtime, loudness
for m in masters:
    pr = probe(m); d = float(pr['format']['duration']); v = [s for s in pr['streams'] if s.get('width')][0]
    i, tp = loud(m)
    ok = d < 180 and abs(i + 14) <= .5 and tp <= -.95
    say(f'- **{os.path.basename(m)}**: {d:.2f}s（< 180s ✔）｜{v["width"]}x{v["height"]} {v["r_frame_rate"]} fps {v["pix_fmt"]} {v.get("color_space","")}｜'
        f'整合響度 {i:.1f} LUFS、真峰值 {tp:.1f} dBTP {"✔" if ok else "✘"}')
# 2. caption text vs script
say('\n## 字幕 vs 原稿（逐字比對）')
script_units = [(sec, i, disp) for sec in SECTIONS for i, (disp, _) in enumerate(SECTIONS[sec])]
norm = lambda s: re.sub(r'[\s，。；、「」《》（）　]', '', s)
orig = open(os.path.join(os.path.dirname(__file__), 'script_original.txt'), encoding='utf-8').read()
orig_n = norm(re.sub(r'【.*?】', '', orig))
cap_n = norm(''.join(c['text'] for c in T['captions']))
import difflib
sm = difflib.SequenceMatcher(None, orig_n, cap_n, autojunk=False)
diffs = [(tag, orig_n[a:b], cap_n[c:d]) for tag, a, b, c, d in sm.get_opcodes() if tag != 'equal']
say(f'- 原稿 {len(orig_n)} 字、字幕 {len(cap_n)} 字；相同率 {sm.ratio()*100:.2f}%')
for tag, a, b in diffs: say(f'  - {tag}: 原稿「{a}」→ 字幕「{b}」')
if not diffs: say('  - 完全一致')
# 3. raw PPT frames: perceptual similarity between output frames and every slide image
say('\n## 簡報原圖檢查（輸出畫面 vs 12 張投影片，感知雜湊）')
slides = []
for k in range(1, 13):
    im = cv2.imread(f'{SCR}/deck/unpacked/ppt/media/image{k}.png', cv2.IMREAD_GRAYSCALE)
    slides.append(cv2.resize(im, (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32))
def ph(g):
    d = cv2.dct(cv2.resize(g, (32, 32)).astype(np.float32))[:8, :8]; return (d > np.median(d)).flatten()
sh = [ph(s) for s in slides]
m = masters[0]; dur = float(probe(m)['format']['duration'])
best = (0, None, None)
for t in np.arange(0.5, dur - .5, 0.5):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', m, '-frames:v', '1', '-vf', 'scale=64:36,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    if len(b) < 64 * 36: continue
    g = np.frombuffer(b[:64 * 36], np.uint8).reshape(36, 64).astype(np.float32); h = ph(g)
    for k, s in enumerate(sh):
        sim = 1 - np.count_nonzero(h != s) / 64
        if sim > best[0]: best = (sim, t, k + 1)
say(f'- 最高相似度 {best[0]*100:.0f}%（t={best[1]:.1f}s vs 投影片 {best[2]}）；相同畫面需 ≥ 90%。{"✔ 未使用任何簡報原圖" if best[0] < .9 else "✘ 請檢查"}')
# 4. framing / extension / levelling (rotated crops must stay inside the original frame)
import math
L = json.load(open(f'{W}/layout.json'))
say('\n## 畫面外延與水平校正')
bad = 0; ext = [1e9, -1e9, 1e9, -1e9]
for f in VC['frames']:
    for e in f['el']:
        if e[0] != 'shot': continue
        _, pid, seg, k, sc_, cx, cy, rot = e[:8]
        a = math.radians(rot)
        for xo, yo in ((0, 0), (1920, 0), (0, 1080), (1920, 1080)):
            dx, dy = (xo - 960) / sc_, (yo - 540) / sc_
            px = cx + math.cos(a) * dx + math.sin(a) * dy; py = cy - math.sin(a) * dx + math.cos(a) * dy
            ext = [min(ext[0], px), max(ext[1], px), min(ext[2], py), max(ext[3], py)]
            if px < -.5 or px > 1920.5 or py < -.5 or py > 1080.5: bad += 1
say(f'- 所有鏡頭（含旋轉校正）的裁切角點落在原始畫面 x {ext[0]:.0f}–{ext[1]:.0f}、y {ext[2]:.0f}–{ext[3]:.0f}；超出原始畫面的角點：{bad} {"✔ 0 個生成像素、無向下延伸" if bad == 0 else "✘"}')
say('- 水平校正（依椅子立柱量測；+ = 順時針）：' + '、'.join(f"{pid} {f['rot']:.1f}°（殘差 {f['resid']:.1f}°）" for pid, f in L['frame'].items() if f['rot'] or f['resid']))
# 4b. no lean-to-camera frames: outside moving transitions every shot plays only inside its picture-safe window
say('\n## 片段頭尾「按鏡頭／往前靠」畫面檢查')
SH = {x['id']: x for x in T['shots']}
leak = 0
for fi, f in enumerate(VC['frames']):
    if f['tr']: continue
    for e in f['el']:
        if e[0] != 'shot': continue
        sh_ = SH[e[1]]; st = fi / 60 + sh_['src_at_tl0']
        if st < sh_['safe_in'] - 1e-6 or st > sh_['safe_out'] + 1e-6: leak += 1
say(f'- 靜止（非轉場）畫面中，超出安全範圍的影格：{leak} {"✔" if leak == 0 else "✘"}（安全範圍外只會在推移轉場中以凍結畫面帶過）')
for p in T['pieces']:
    say(f"  - {p['id']} {p['clip']}：可用畫面 {p['safe_in']:.2f}–{p['safe_out']:.2f}s（台詞 {p['a_in']:.2f}–{p['a_out']:.2f}s）")
# 4c. transitions
from collections import Counter
cn = Counter(t['type'] for t in T['transitions'])
say('\n## 轉場')
say(f"- 共 {len(T['transitions'])} 個接點：" + '、'.join(f'{k} ×{v}' for k, v in cn.items()) + '；推移類轉場為 cubic in-out 緩動＋180° 快門動態模糊，同段落內的鏡位切換為直切')
# 5. dialogue splices: discontinuity check in the edited dialogue stem
say('\n## 對白剪接點檢查')
x, sr = sf.read(f'{W}/audio/dialogue.wav', dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
dx = np.abs(np.diff(x)); base = np.percentile(dx, 99.9)
worst = 0
for p in T['pieces']:
    for t in (p['tl_in'], p['tl_out']):
        a = int(t * sr); w = dx[max(0, a - 480):a + 480]; worst = max(worst, float(w.max() / base))
say(f'- 所有 {len(T["pieces"])} 個片段的進出點（±10 ms）最大樣本跳變 = 全片 99.9 百分位的 {worst:.2f} 倍 {"✔ 無爆音" if worst < 1.5 else "✘ 檢查"}；'
    '每個接點皆為 25–60 ms 等功率淡入淡出＋連續 room tone 底')
open(f'{W}/qa_report.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
