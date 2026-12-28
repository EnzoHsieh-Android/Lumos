severity: major

兩個重算指令實跑都成功:分數、判定結果和改版清單(漏 0、多列 1)對得上 repo,`selftest.py` 全過。各情境裁圖數、門檻放寬收緊的增減、兩平台「只有誰抓到」的題號,跟 `results/` 一致。題目與第二版設計稿的指紋對得上 `seals/1-questions.json`。提交先後順序跟宣稱的封存順序一致。問題在封存紀錄、照文件重跑的路,和幾句宣稱。

### F1 重跑後換過的 Android 標準圖,封存指紋沒跟著換
severity: major
blocking: 是
引句:「標準圖指紋在 `seals/3-base.json`」
依據: repro: `python3.14 -c "import json;g=json.load(open('seals/3-base.json'))['android_golden'];print(len(g),sum('item0.check' in k or 'item0.price' in k or 'summary.button' in k or 'item2' in k for k in g))"`
```
48 0
```
file: `governance/eval/design-check-compare-2026-12/CHANGES.md:8`

`CHANGES.md` 第 10 點說 Android 照 71 張的清單重新存了標準圖(筆記寫實際 69 張)。`3-base.json` 仍是 09:16 的 48 筆,清單上新增的勾選框、價格、主按鈕一張都沒有。

現在報的 Android 裁圖分數,用的是看過分數之後才存、沒有指紋的標準圖。`CHANGES.md`、README〈封存順序〉和計劃筆記〈限制〉都沒講這件事。接手的人拿指紋核對重跑出來的標準圖,一定對不上。

### F2 照 README 的順序重跑會漏掉兩步
severity: major
blocking: 是
引句:「有了它,照 README 的順序蒐集、判定、計分。」
依據: repro: `grep -n -E 'known|crops\.py|build_ios|audit' governance/eval/design-check-compare-2026-12/README.md`
```
(沒有任何輸出)
```
file: `governance/eval/design-check-compare-2026-12/README.md:13`

README 給的流程是 `table.py → run_*.sh → evaluate.py → score.py`,缺了三步:
- **`crops.py`**:產生裁圖清單。它是蒐集和判定的必要參數,這次用錯清單就出在這一步。
- **`known.py`**:判定之後、計分之前要扣掉正確版原有的紅。照 README 跳過它,iOS 本來要扣的 360 條、Android 39 條會留在每一題上,對照表的紅與指對數字會跟著錯,而且程式不會出聲。
- **`build_ios.sh`**:跑 `run_ios.sh` 之前要先建置。

另外,蒐集和判定的實際指令與參數一條都沒寫。`research-58-sealed-apps` 只有資料夾名,沒有路徑。

### F3 README 說封存後只修蒐集程式,實際改過計分與判定
severity: minor
blocking: 否
引句:「封存後只准修蒐集程式的錯,改了什麼列在 `CHANGES.md`。」
依據: file: `governance/eval/design-check-compare-2026-12/CHANGES.md:20`
file: `governance/eval/design-check-compare-2026-12/README.md:25`

同一份 `CHANGES.md` 列出的封存後改動包括:
- 計分加了 `known.py`(第 1 點)。
- `evaluate.py` 改了比對範圍(第 4 點)。
- `score.py` 改了退回規則(第 6 點)。
- 判定程式加了清單檢查(第 10 點)。

### F4 對照表卡住的門檻是三項,筆記寫兩處
severity: minor
blocking: 否
引句:「對照表卡在兩處:iOS 誤擋合計 3,超過上限 2」
依據: repro: `python3.14 score.py questions/cases.json results/score-input-android.json results/score-input-ios.json results/facts.json <輸出檔>`
```
ios table red 22 / ios now red 19
"five": {"比現況多至少 4 種": false, "比裁圖多至少 4 種,或有確認的自然畫錯": false, ...}
```
file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:96`

iOS 對照表只比現況多 3 種,這一項也沒過。結論仍是第 4 項,但「誤擋全當 0 也一樣」靠的正是這一項和另一項,讀者看不出來。

### F5 核對席的結論建立在舊裁圖清單上,筆記沒交代
severity: minor
blocking: 否
引句:「核對席看完 28 題的告警,沒有碰巧抓到的。」
依據: file: `governance/eval/design-check-compare-2026-12/verify-2.md:14`
file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:104`

`verify-2.md` 看的是 49 張清單那次的告警。重跑後裁圖「剛好同一節點」從 10 變 13、8 變 11,告警內容換過,沒有人再核對。`verify-2.md` 本身和 README 的說明都沒標它過期。

計劃筆記全篇沒提第一次計分用錯清單、開封後重跑。`verify-2.md` 另寫了 K09 的 Android 裁圖紅是碰巧,筆記那句「沒有碰巧」只對「指對」欄成立。

### F6 外留 12 點的依據數字跟 iOS 實際比法對不上
severity: minor
blocking: 否
引句:「貼邊裁時,陰影不見仍有 99.8% 相同;外留 12 點是 95.1%」
依據: file: `governance/eval/design-check-compare-2026-12/verify-2.md:74`
file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:80`

表上寫這是 iOS 模擬器實測。但同一題 K32 用現行比圖算法、外留 12 點,item0 容許後是 100% 相同,不容許色差才是 86.085%。95.1% 顯然不是用同一套比法量的 ⚠。

〈給實作的人〉寫「往外多裁 12 點,不然陰影不見也抓不到」,讀起來像裁了就抓得到。實際上 iOS 裁了仍抓不到。Android 貼邊與外留的差別則沒有量測紀錄。

同節的「愛心要顧就單獨裁它」也沒有量過。iOS 有一成色差容許,單獨裁是否會紅沒有證據。

### F7 撤除條件說刪掉檢查程式,現在的處置是留著
severity: minor
blocking: 否
引句:「這個實驗資料夾就只留結果、刪掉檢查程式。」
依據: file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:58`
file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:108`

主人已決定不做通用版,撤除條件成立。〈主人的決定〉卻說照撤除條件「標成只供重算的實驗」。接手的人照 `RETIRE-IF` 刪程式,README 的重算指令就跑不了。兩處要改成一致。

### F8 檢查程式行數過期
severity: minor
blocking: 否
引句:「維護:對照表要養約 490 行檢查程式」
依據: repro: `wc -l judge.py table.py drift.py`,再比 `git show f61585704:<檔> | wc -l`
```
現在 547 + 162 + 151 = 860
封存版 319 + 88 + 81 = 488
```
file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:101`

490 是排版攤開前的數字。這個數字是拿來比維護成本的。

### F9 考題並沒有涵蓋每道檢查
severity: minor
blocking: 否
引句:「每道檢查各有該紅與不能紅的例子。」
依據: file: `governance/eval/design-check-compare-2026-12/selftest.py:92`
file: `docs/lumos-toolchain-knowledge/Systems/設計稿驗收試驗.md:49`

`BAD` 清單裡沒有 `scale`、`stroke`、`icon`、`padTop`、`padBottom`、`padRight`、`height`、`width`、`offscreen`、`gapLeft`。`now_check`、`known.py`、裁圖清單不一致就停那道也沒有考題。例如把圖示顏色那段整個拿掉,`selftest.py` 仍會全過。

### F10 官方檢查表把別處的方塊實驗寫成本題結果
severity: minor
blocking: 否
引句:「搜尋按鈕點擊區縮成 24×24 | 抓得到(見」
依據: file: `docs/lumos-toolchain-knowledge/Projects/Android儀器測試範本與架構測試_計劃.md:97`
file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:114`

引用的實測是 lab 複本裡一個 24dp 的可點方塊,不是這個畫面的搜尋按鈕。下一列有寫「這題沒有實跑」,這一列沒寫。

### F11 有些數字與檔案在 repo 裡查不到,清單也沒列
severity: minor
blocking: 否
引句:「分數、判定用的事實、重算分數要用的最小資料」
依據: repro: 重跑 `score.py` 後 `cmp` 輸出與 `results/score.json`
```
differ: char 101, line 9
```
file: `governance/eval/design-check-compare-2026-12/README.md:17`

- 重算輸出比 `results/score.json` 多一個 `detail` 欄,存檔版拿掉了卻沒說。其他欄位相同。
- 重錄張數 44/71、37/71 和澆水畫面 15/16 在 repo 裡沒有可重算的資料。
- `verify-2.md` 提到的 `audit.py` 不在 repo,〈沒有放進來的〉也沒列。

### 證據包與表態
- 誤報: E8f021075630f 理由:`.lumos/lint-waivers.json` 第 5906 行是放行紀錄的 `key` 內容雜湊,不是密鑰。
- 誤報: E83c9e6102e86, E242fb9301625 理由:`seals/3-base.json` 第 54、57 行是 `Tokens.kt`、`Tokens.swift` 的檔案指紋,不是密鑰。
- `pitfalls` 的「資源」類(沒用 `with` 開檔):都是跑完就結束的一次性腳本,我沒找到實際後果。
- 棧別題的表態:我沒找到能反駁的地方。
- 固定席筆記(guard-kill、lumos-cli-lifecycle、lumos-cli-read、Android 資安靜態檢查):這份 diff 沒改 `scripts/` 或掛鉤,只加實驗資料夾、筆記和放行紀錄,不影響它們宣稱的合約。
- Systems 筆記列的 20 支程式檔都存在,職責描述大致相符,唯一不符的是 F9。

自己的臨時目錄已照指定的字面指令刪掉。沒有改 repo 裡的檔,沒有跑建置或模擬器。

最高等級:major(F1、F2)。
