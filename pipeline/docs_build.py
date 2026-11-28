"""Write deliverables/EDL.md and the zh-Hant SRT from the current timeline/layout."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from segments import FILES
SCR = os.environ['SCR']; W = f'{SCR}/work'
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = f'{REPO}/deliverables'
T = json.load(open(f'{W}/timeline.json')); L = json.load(open(f'{W}/layout.json'))
def tc(t): return f'{int(t // 60):02d}:{t % 60:06.3f}'
SIDE = {'R': '人物右側（字卡在左）', 'L': '人物左側（字卡在右）', 'C': '人物置中'}
TRN = {'endcut': '說到「員」直切片尾卡', 'cut': '直切（鏡位切換）', 'rise': '段落上推', 'chapter_in': '章節投影片推出', 'map_in': '地圖投影片淡出', 'slide': '側推（換邊）', 'lift': '標題投影片上移', None: '—'}
tr_in = {t['b']: t['type'] for t in T['transitions']}
rows = []
for i, p in enumerate(T['pieces'], 1):
    f = L['frame'][p['id']]
    rot = f"{f['rot']:.1f}°" + (f"（殘差 {f['resid']:.1f}°）" if f['resid'] > .05 else '')
    rows.append(f"| {i} | {p['id']} | {os.path.basename(FILES[p['clip']])} | {tc(p['a_in'])} | {tc(p['a_out'])} | {tc(p['tl_in'])} | {tc(p['tl_out'])} | "
                f"×{f['s']:.2f}、{SIDE[L['side'][p['id']]]}、水平校正 {rot} | {TRN.get(tr_in.get(p['id']), '隱藏於章節投影片下')} |")
md = f"""# 剪輯決定表（EDL）— 第五版

輸出 1920×1080、60 fps、總長 {tc(T['total'])}（< 03:00）。時間為「分:秒.毫秒」。來源入／出點為台詞（音訊）範圍；畫面只使用各段的「可用畫面」範圍（見 QA 報告），範圍外只在轉場推移中以凍結畫面帶過。

| # | 片段 | 來源檔 | 來源入點 | 來源出點 | 時間軸入點 | 時間軸出點 | 構圖 | 進場轉場 |
|---|---|---|---|---|---|---|---|---|
""" + '\n'.join(rows) + f"""

## 投影片與轉場

| 類型 | 時間 | 內容 |
|---|---|---|
""" + '\n'.join(f"| {t['type']} | {tc(t['t0'])}–{tc(t['t1'])} | {t['a']} → {t['b']} |" for t in T['transitions']) + """

## 說明

- **鏡次選擇。** 每一句台詞都比對了 5 個鏡次的所有版本，依三項條件挑選：
  - 流暢度：兩套語音辨識交叉比對。
  - 看稿程度：頭部補償後的虹膜偏移。
  - 動作量。
- **換掉的版本：**
  - S01 開場：C138 → C142，C138 每 10 秒約 4 次看稿。
  - S05b：C142 → C139，去除看蚊子的片段。
  - S06 開頭：C140 → C142，C140 的「見學」含糊且有看稿。
  - S07「舉辦八場…」：C141 說成「八項」→ 改用 C142。
  - S08「圓夢基金…實踐者」：改用 C142。
- **S07 剪接。** 在「返國後｜除了論文撰寫外｜我將…」處剪除「除了論文撰寫外」，讓口白與原稿一致；剪接點藏在 PART 04 章節投影片下。
- **水平校正。** 依椅子扶手立柱逐段量測。C142 在錄製途中被碰到，各段傾斜 5–10° 不等。旋轉後仍只在原始畫面內裁切，0 個生成像素。3 個近景受原始頭頂空間限制，保留 1.5–3.2° 殘差。
- **轉場分工。** 同一段內近景與中景交替時直切，像在兩台攝影機之間切換；換段落時畫面上推；章節用水平推移的投影片；地圖以縮放淡入淡出。段落轉場一律等最後一個字的尾音完全結束後才開始。
- **章節卡（第五版）。** 三張章節卡改為 0.52 秒推出、0.50 秒推回，回到人像的時間約在下一句開口後 0.2–0.3 秒（原本約 1.1 秒）。口播完全沒有移動，片長不變。04 卡必須蓋住「返國後｜我將」的剪接點（剪掉「除了論文撰寫外」），所以 04 卡在剪接點之後才推回。
- **構圖（第五版）。** 沒有右側文件插圖的中景（S05b、S07b、S08a、S08c）放大 6%，減少椅子扶手入鏡；有文件插圖的中景（S02、S04、S06b、S07d）維持原構圖，避免插圖壓到人物。
- **片尾（第四版）。** 說到「謝謝委員」的「員」時直接切到片尾卡（endcut），聲音不停：人聲延續到「員」說完，片尾卡的標題在切點時已經在上升。
- **縮放強調只有兩處：** 片頭（×1.41→×1.46 緩推），以及 S06「見學重在雙向交流」（×1.22→×1.33）。
"""
open(f'{D}/EDL.md', 'w', encoding='utf-8').write(md)
def stc(t):
    ms = int(round(t * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
srt = []
for i, c in enumerate(T['captions'], 1):
    srt.append(f"{i}\n{stc(c['show'])} --> {stc(c['hide'])}\n{c['text']}\n")
open(f'{D}/Video_Master_captions_zh-Hant.srt', 'w', encoding='utf-8').write('\n'.join(srt))
print('EDL rows', len(rows), 'captions', len(srt))
