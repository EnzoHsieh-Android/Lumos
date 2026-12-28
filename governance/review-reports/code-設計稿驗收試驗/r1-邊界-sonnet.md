severity: major

兩條較重的發現,都是「默默給錯結果」:安卓裁圖在標準圖缺席時會全部判成沒紅;改版比對看不到寬度、圖示顏色等改動。分數重算的部分沒有發現算錯。

### F1 安卓標準圖缺席時,裁圖一律當沒紅且不出聲
severity: major
依據: repro: `python3.14 -c`(在實驗資料夾呼叫 `judge.crop_check`,基準分別給「新存」與三門檻皆 ok,題目版給「新存」)
```
base= 新存 -> []
base= verify-ok -> []
```
blocking: 是
引句:「if (!case.startsWith("BASE")) { crops.put(k, "新存"); continue }」
file: `governance/eval/design-check-compare-2026-12/judge.py:48`

- **成因**:蒐集端只看標準圖檔在不在。`-Pgolden` 打錯路徑、版本清單把 K01 排在 BASE1 前面、或只跑題目版本時,題目版本的每一格都記成「新存」。
- **判定端**:`judge.py` 看到「新存」一律不算紅,即使正確版在同一情境有比對結果,代表標準圖本來應該在。`evaluate.py` 也不擋。
- **後果**:裁圖的指對數與誤擋數偏低或歸零,指令照樣成功。CHANGES 第 5 點改之前,這種情況會直接中斷。
- **建議**:只有當基準在該格是「缺」或「看不到」時才接受「新存」,否則停下。注意基準版自己第一次存圖時也記「新存」,要分得開。
- **對本次分數的影響**:原始證據不在 repo,我無法驗證這次有沒有踩到 ⚠。

### F2 改版比對漏掉容器寬度、圖示顏色、外框粗細、透明度、停用與對齊
severity: major
依據: repro: 用 `selftest.FRAME` 加一個含子節點的 card,逐項改一個值後呼叫 `drift.drift(A,B)`
```
容器寬 160->120 []
圖示顏色 []
外框粗 1->4 []
透明度 []
停用 []
對齊 []
```
blocking: 否
引句:「只列會影響標準的:範例資料、整個 FRAME 搬位置、備註、沒人用的變數都不列。」
file: `governance/eval/design-check-compare-2026-12/drift.py:38`

- **成因**:`FIELDS` 沒有 `icons`、`opacity`、`enabled`、`align`,外框只比顏色不比粗細。有子節點的容器只比下內距,寬度完全不比(`anchors` 算出的 `right` 也沒有人用)。
- **後果**:這些都是 `judge.py` 實際拿來判紅的標準。設計稿改了它們,輸出是空的,看起來像沒有東西過時。
- **對本次結果沒有影響**:我比過 v1 與 v2 兩份對照表,這幾項沒有任何差異,「改版 8 處全列到」不受影響。

### F3 註記用全形冒號時,讀屏與點擊區檢查整類消失
severity: minor
依據: repro: 把 `design/v1/design.json` 的 `讀屏:`、`最小點擊區:` 換成全形冒號後呼叫 `table.build`
```
半形 label 68 minTap 72
全形 label 0 minTap 0
```
blocking: 否
引句:「if t.startswith("讀屏:"):」
file: `governance/eval/design-check-compare-2026-12/table.py:59`

認不得的註記直接忽略,也不列進 `uncovered`。中文輸入法很容易打出全形冒號,`water_convert.py` 就做過一次全形轉半形。

### F4 iOS 重跑到同一個輸出資料夾會沿用舊證據
severity: minor
依據: file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`
blocking: 否
引句:「if FileManager.default.fileExists(atPath: dir.appendingPathComponent("nodes.json").path) { continue }」
file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`

未能重現(不准跑模擬器),所以降一級。

- 換了畫面程式或對照表之後重跑,已有 `nodes.json` 的格子直接跳過,仍印 `rc 0`,`evaluate.py` 分不出新舊。
- 第 19 行的等待畫面斷言失敗後,程式仍可能寫出 `nodes.json`。負載高、啟動超過 30 秒時,那份半載入的畫面會被永久沿用。

### F5 清單裡打錯的名字無聲略過
severity: minor
依據: repro: `crops.plan` 給 `crops:["title","buttom"]`;`evaluate.main(..., 'BASE', 'K99')`
```
{'content': {'title': 0}}
{}
```
blocking: 否
引句:「for k in cfg["crops"] if k in N and seen(N[k]["box"], W, H)」
file: `governance/eval/design-check-compare-2026-12/crops.py:19`

元件名打錯就少裁一張,而且 `evaluate.py` 的清單一致檢查照過,因為兩邊用同一個算法。第 49 行的版本過濾打錯名字時,輸出空結果並成功結束。

### F6 seal.py 核不了已提交的題目指紋
severity: minor
依據: repro: `python3.14 seal.py check questions seals/1-questions.json`
```
指紋不同
rc 1
```
blocking: 否
引句:「same = json.load(open(sys.argv[3])) == now」
file: `governance/eval/design-check-compare-2026-12/seal.py:43`

已提交的指紋檔格式是 `date/files/sha256 清單/all`,程式比的是「路徑對指紋」的字典,永遠不會相同。照程式開頭的用法核對,會誤以為題目被改過。逐檔算雜湊時,題目、改版答案與 v2 資料的指紋都在清單裡。

### F7 標準圖指紋停在舊裁圖清單那一版
severity: minor
依據: file: `governance/eval/design-check-compare-2026-12/seals/3-base.json:1`
blocking: 否
引句:「正確版兩個平台各跑三次:三次的紅完全一樣,畫面範圍內逐點相同;不穩定 0 處。」
file: `governance/eval/design-check-compare-2026-12/CHANGES.md:8`

`android_golden` 只有 48 筆,沒有 `item0.check`、`item0.price`、`item2`、`summary.button`。CHANGES 第 10 點重存了標準圖(計劃筆記寫 69 張),指紋沒有更新,文件也沒講。最後計分用的那批標準圖沒有指紋可對。

### F8 README 說 v1 設計稿被封存指紋綁住,實際沒有
severity: minor
依據: repro: 對 `design/v1/design.json`、`tokens.light.json`、`content.png` 算 sha256,在三個 `seals/*.json` 裡查
```
design/v1/design.json False
design/v1/tokens.light.json False
design/v1/content.png False
```
blocking: 否
引句:「它們是重算對照表與改版清單的來源,而且封存指紋綁著原檔,所以沒有壓縮。」
file: `governance/eval/design-check-compare-2026-12/README.md:47`

只有 v2 的 `design.json` 在指紋清單裡。v1 靠的是提交 `d7f8e5717`,之後沒有改過。

### 密鑰命中逐條
- 誤報: E8f021075630f 理由:`.lumos/lint-waivers.json:5906` 是一筆 C901 告警豁免的 `key` 識別碼,不是憑證。
- 誤報: E83c9e6102e86, E242fb9301625 理由:`3-base.json` 第 54、57 行是 `Tokens.kt` 與 `Tokens.swift` 的 sha256 指紋,檔名含 Token 才命中。

### 其他證據與表態
- **‹資源› 29 筆**(E 編號如派工詞所列):都是一次跑完就結束的腳本裡沒有用 `with` 的 `open()`,寫檔在程序結束時會落盤,我沒找到會造成錯誤結果的路徑。
- **棧別題 11 題**:表態大致成立。`infra-timeout` 的「沒有網路外呼」只適用於判定端,Android 建置用 `--offline`;不另列問題。
- **表態沒涵蓋的一點**:`run_ios.sh` 不論各版本成敗,最後都以 0 結束。檔頭寫明缺的證據由 `evaluate.py` 擋,但舊證據擋不到(見 F4)。

### 固定席筆記
- **Android資安靜態檢查補齊第三批**:這份 diff 沒碰它的檢查程式,不影響。
- **guard-kill 兩條合約**:沒改 `scripts/lumos` 與相關測試,退出碼順序與 JSON 輸出不受影響。
- **lumos-cli-lifecycle**:沒改注入邏輯,也沒改 `CLAUDE.md`,不影響。
- **lumos-cli-read**:沒改搜尋過濾,不影響。新增的筆記狀態是 `doing`,不是 `superseded`。

### 我實跑確認過的
- `selftest.py` 全過。
- 照 README 重算分數,與提交的 `results/score.json` 只差 `detail` 欄(提交版沒收)。
- 改版比對結果是 8 處無漏、多列 1 條,與 `facts.json` 一致。
- 兩份 `score-input` 的 `BASE1` 對照表紅都是空的,與「已扣掉正確版原有的紅」一致。

沒有跑建置與模擬器,蒐集程式只讀過。我自己的臨時目錄已照指定指令刪除,repo 沒有改動。

最高等級:major(F1、F2)。
