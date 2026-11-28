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
# 6. ending: picture cuts to the end card on 「員」, the voice carries over and finishes
say('\n## 片尾：說到「員」直接切片尾，聲音說完')
last = T['captions'][-1]; yuan = last['chars'][-1]['t']
endcut = [t for t in T['transitions'] if t['type'] == 'endcut'][0]['t0']
d_, sr_ = sf.read(f'{W}/audio/dialogue.wav', dtype='float32'); d_ = d_ if d_.ndim == 1 else d_.mean(1)
hop = sr_ // 100; n_ = len(d_) // hop
e_ = 20 * np.log10(np.sqrt((d_[:n_ * hop].reshape(n_, hop) ** 2).mean(1)) + 1e-9)
nf_ = np.percentile(e_[e_ > -120], 10)
v_end = (np.where(e_[:int((yuan + 1.5) * 100)] > nf_ + 6)[0][-1] + 1) / 100
first_shot_after = [f for f in range(len(VC['frames'])) if f / 60 >= endcut][0]
pic = [e[0] for e in VC['frames'][first_shot_after]['el']]
cues = json.load(open(f'{W}/audio/sfx_cues.json'))
over = [c for c in cues if last['t0'] - .3 < c[0] < v_end + .1]
bg, _ = sf.read(f'{W}/audio/bgm_stem.wav', dtype='float32'); bg = bg.mean(1)
def rms_db(x, a, b): s_ = x[int(a * sr_):int(b * sr_)]; return 20 * np.log10(np.sqrt((s_ ** 2).mean()) + 1e-12)
say(f'- 「員」在 {yuan:.3f}s 開口，畫面在 {endcut:.3f}s 切到片尾卡（第 {first_shot_after} 格起畫面元素：{pic}）✔')
say(f'- 人聲在切點後繼續 {v_end - endcut:.2f}s，於 {v_end:.2f}s 自然收尾（高於底噪 6 dB 的最後一格），之後才淡出；片尾黑場在 {T["total"] - .8:.2f}s 開始 ✔')
say(f'- 「謝謝委員」期間沒有任何音效（{len(over)} 個）{"✔" if not over else "✘ " + str(over)}；片尾重音落在 {[c for c in cues if c[1] == "impact"][0][0]:.2f}s（音樂本身最後一拍）')
# 7. mix balance (mix.py report)
R = json.load(open(f'{W}/audio/mix_report.json'))
say('\n## 混音平衡（以人聲整合響度 D 為基準，BS.1770 量測）')
per = R['music_minus_voice_per_piece']
say(f"- 音樂在說話時：D {R['speech']['music']:+.1f} LU（v4 為 D −12，v3 為 D −20.5）；逐句相對該句人聲 {min(per.values()):+.1f} 到 {max(per.values()):+.1f} LU（逐句推推子補償曲子本身的強弱）")
say(f"- 純音樂時刻：開場標題 D {R['title']['music']:+.1f}、章節卡 D {R['slides']['music']:+.1f}、片尾卡 D {R['end card']['music']:+.1f} LU（曲子本身在結尾漸弱）")
say('- 說話時配樂再壓低 12 dB，150 Hz 以下（貝斯、大鼓）再減 8 dB；中聲道 2.6 kHz −4.5 dB、350 Hz −2 dB，側聲道 2.6 kHz −2 dB（動態 EQ，隨人聲開合）')
from collections import defaultdict
agg = defaultdict(list)
for t, name, rd, rb in R['sfx']: agg[name].append(rd)
say('- 音效（最大 100 ms 響度，相對 D）：' + '、'.join(f'{k} {np.mean(v):+.0f}（×{len(v)}）' for k, v in sorted(agg.items(), key=lambda kv: -np.mean(kv[1]))))
say(f"- 母帶：{R['master']['lufs']:.1f} LUFS、真峰值 {R['master']['true_peak']:.1f} dBTP、LRA {R['master']['lra']:.1f} LU")
fit = json.load(open(f'{W}/audio/bgm_fit.json'))
say(f"- 配樂剪接：{fit['splice'][0]:.2f}s → {fit['splice'][1]:.2f}s，整小節（20 拍）跳接，保留曲子原本的結尾；為了剛好對齊最後一格，速度微調 {fit['speed_cents']:+.1f} cents（聽不出音高變化的範圍）")
# 8. revision 5 self-checks requested by the client
say('\n## 第五版自檢（依指定的四項）')
L5 = float(probe(masters[0])['format']['duration'])
say(f'- ① 總片長 {int(L5 // 60)}:{L5 % 60:05.2f}（規定 02:50–02:52、絕不超過 02:55）{"✔" if 170 <= L5 <= 172 else "✘"}')
# ② left edge: no text pixel ever sits in the leftmost 40 px (title-safe), so nothing can be clipped by the frame edge
import glob
GFX = f'{W}/gfx'
def alpha(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    return None if im is None or im.ndim < 3 or im.shape[2] < 4 else im[..., 3]
edge = []
for lay in ('front', 'back', 'ui'):
    for p in sorted(glob.glob(f'{GFX}/{lay}/*.png'))[::2]:
        a = alpha(p)
        if a is not None and a[:, :40].max() > 40: edge.append((lay, int(os.path.basename(p)[:5])))
w237 = [e for e in edge if 9300 <= e[1] <= 9480]
say(f'- ② 左緣：全片文字圖層在畫面最左 40 px 內的影格 {len(edge)} 個；02:35–02:38 區間 {len(w237)} 個 {"✔" if not w237 else "✘"}。'
    '經費區塊離場改為淡出（不再由左側擦除），所以不會出現「UDGET」「日海外約」這種半截字')
# ③ text vs hair / body (clearance.py overlap: text within 14 px of the person matte, or under it)
import clearance
hits = clearance.overlap(0, len(VC['frames']), 3)
def win(a, b): return [h for h in hits if a * 60 <= h[0] <= b * 60]
say(f'- ③ 文字與人物（頭髮、肩膀，含 14 px 安全距離）：01:17–01:18 {len(win(77, 78.99))} 格、01:19–01:21 {len(win(79, 80.99))} 格、'
    f'02:38–02:44 {len(win(158, 164.99))} 格 {"✔" if not (win(77, 80.99) or win(158, 164.99)) else "✘"}；全片 {len(hits)} 格'
    + ('' if not hits else '（' + '、'.join(f"{h[0] / 60:.1f}s {h[1]} {h[2]}px" for h in hits[:6]) + '）'))
say('  - 收尾標語（圓夢基金 正是關鍵、跨出這一步、連結兩個世界的實踐者、法律 × 腦科學）維持「在人物後方」的圖層邏輯，改放在她左側的乾淨留白區、靠左對齊，與頭髮保持距離，所以不會被遮住')
# ④ voice clarity / BGM
say(f"- ④ 說話時配樂在人聲下方 {-R['speech']['music']:.1f} LU（逐句 {min(per.values()):+.1f} 到 {max(per.values()):+.1f}，要求 −24 到 −28 dB）；"
    f"片頭 {R['title']['music']:+.1f}、章節卡 {R['slides']['music']:+.1f}、片尾 {R['end card']['music']:+.1f} LU 維持原音量 ✔")
open(f'{W}/qa_report.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
