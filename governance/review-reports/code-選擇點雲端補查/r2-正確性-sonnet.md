severity: major

### F1 預設分支是 master、遠端還留著舊的 main 時,雲端改讀舊 main 的設定,本機過、雲端紅
severity: major
blocking: 是
file: `scripts/lumos:90589`(同一段在 `configs/new-project/ci/tail.yml:30`)
引句:「for b in main master "$DEFAULT_BRANCH"; do」
依據: repro: `bash run.sh s.py pre`,再跑 `bash run.sh s.py post`(臨時腳本已刪,做法與輸出如下)

```
專案:預設分支 master;遠端另有舊的 main,停在加入 choice.skip_dirs 之前;master 後來加了 skip_dirs=app/src/dbg;
功能分支從新 master 開,改 app/src/dbg/A.cs。
本機:全新取出,只有本機 master 與功能分支。雲端:只取出功能分支,跑那一版流程步驟的準備段,再跑 cmd_choice_ci。
(假遠端用 git clone --bare 建;語法樹工具用測試的假工具)

== pre
LOCAL blocked False
CLOUD rc 0  選擇點略過(只在除錯版的資料夾):1 支 … app/src/dbg/A.cs
== post
LOCAL blocked False
CLOUD rc 1  ✗ — 選擇點 1 行沒有有效處置 … 缺紀錄 1 行 … app/src/dbg/A.cs:7
```

- **輸入:** 預設分支 `master`,遠端有一條沒人用的舊 `main`,開發者本機沒有 `main`。
- **走到哪:** 修後的準備段把 `main` 和 `master` 都建成本機分支。`_mainline_ref` 依序找 `main@{upstream}`、`master@{upstream}`,於是雲端拿舊 `main` 當主線。
- **壞在哪:** 主線設定從舊分支的分岔點讀,排除資料夾失效。本機讀 `master` 照樣放行,雲端變紅,印出的下一步也修不好。這和上一輪 cor-F1 的症狀相同,是換一種分支布局。修前雲端只補預設分支,這個布局是過的。
- **鏡像情形(只讀碼推得,未實跑):** 預設分支 `develop`、遠端有舊 `master`、本機只有 `develop` 時,雲端會讀到舊分支的設定,本機則不讀。
- **歸因:** 這次修補造成。

### F2 第二個語言拿滿時限這個修法,呼叫端改回舊寫法時考題照綠
severity: minor
blocking: 否
file: `scripts/lumos:112117`
引句:「left = _choice_scan_share(i, scan_timeout, scan_end, end, time.monotonic())」
依據: repro: `bash run.sh m.py mut`(臨時腳本已刪;mut 版把上面那行換回 `scan_timeout if i == 0 else max(1.0, scan_end - time.monotonic())`)

```
t_choice_ci_time_shares     FAIL 0
t_choice_ci_total_budget    FAIL 0
t_choice_ci_slower_machine  FAIL 0
```

- **缺口:** `t_choice_ci_time_shares` 只直接呼叫 `_choice_scan_share`,沒有任何考題走「雲端、兩個語言」的呼叫端。
- **後果:** 接線改壞後,第二個語言又只分到第一個用剩的時間,也就是上一輪 res-F2。整次總時限內仍會退回逐檔去判,所以列 minor。
- **修前對照:** 修前沒有這支函式,呼叫端就是上面換回去的那一行。
- **歸因:** 這次修補造成(新考題沒蓋到接線)。

### 上一輪重大問題逐條複看(修前 697c58f16、修後 923a1afcc)

| 問題 | 修前 | 修後 | 判定 |
|---|---|---|---|
| cor-F1、gen-F1:預設分支 `develop`、另有 `main` | 雲端 rc 1,找不到主線 | rc 0;預設分支 `main` 的對照兩版都是 0 | 已修;同類另一布局仍壞,見 F1 |
| tst-F1:指令分派 | 上一輪席位實跑照綠 | 改成 `return 0`,紅 3 條 | 已修 |
| tst-F2:健檢接線 | 同上 | 迴圈清空,紅 1 條 | 已修 |
| tst-F3:安裝寫 `source` | 同上 | 不傳 `src`,紅 1 條 | 已修 |
| tst-F5:規則資料夾漏 `skills` | 同上 | 只留 `configs`,紅 2 條 | 已修 |
| tst-F6:總表讀平台宣告 | 同上 | 固定回 False,紅 1 條 | 已修 |
| tst-F7:挑壞法吃總時限 | 同上 | `pick_dl = deadline`,紅 1 條 | 已修 |
| tst-F4:漏取 `skills` | 同上 | 只讀考題:假 python 現在會印 `skills/x.md` 的內容並斷言 | 未實跑改壞,未判定 |

測試缺口那幾條的「修前照綠」是沿用上一輪席位的結果,我沒有重跑舊考題。

### 其他修補組與正常路徑

- **怪副檔名(cor-F2):** 舊計劃涵蓋的 `A.CS`,修前 rc 1、修後 rc 0;一般的 `A.cs` 兩版都是 0。已修。
- **主線舊值不在:** 修前印帶 40 個 1 的指令,並叫人設完整歷史;修後兩者都沒有。已修。
- **無規格出口:** 修後照印的 `lint-waive … --diff` 做(修後版實跑),放行 rc 0,提交後補查 rc 0。指令有用。
- **總時限:** `t_choice_ci_total_budget` 跑在修前版紅 1 條(列檔與判要不要求沒吃總時限),修後版的相關斷言是綠的。
- **先問一次:**
  - 只改 Python、沒有 `vendored.json` 的專案,修前步驟 rc 1,修後 rc 0。
  - 沒有規則檔時,改到 C#(含只有怪副檔名檔)的專案仍是 rc 1,沒有把「沒查成」當成「過」。
  - 離開碼由最後一行 `check "$kit"` 帶出(讀碼)。
- **流程事件:** 只在 `pull_request` 觸發而直接推主線,修前說「這一次會紅」,修後說「不會再查」。單行、清單、對照表、引號、註解、分支與路徑過濾的寫法都讀得對。
- **推送前那一道:** `deadline` 與時限分法在 `end=None` 時同舊行為,每行開頭的字串相同(讀碼與上述考題)。雲端路徑上沒找到漏掉、仍印 `[spec-gate 推送前]` 的字面字串。

### 固定席與證據包

- **`lumos-cli-lifecycle`(re-inject 合約)、`lumos-cli-read`(search 排除合約)、`guard-kill`(離開碼與 JSON 合約):** 這次修補沒碰這些函式,判不影響。
- **`bound-tests-gate`、`pitfalls-code-loop`、`code-loop守衛main-direct盲區`:** 沒改 `code-loop check` 的判定或留痕,判不影響。
- **`專案檢查總表`:** 總表接線有考題(上表 tst-F6),判不破壞。
- **`測試執行器`:** 只增改分檔考題,沒改執行器,判不影響。
- **其餘只列名的節點:** 修補沒改到它們描述的行為,只依名稱與修補範圍判斷,沒有逐篇開讀。
- **新增殘留:** 沒有新增。修補的圖譜改動只在本計劃與 `規格閘` 的一行 `WHY`,沒有新的索引或問答列。
- **證據包:** 0 筆,無可逐條答。其中 secret-scan 標為 partial(1 支檔太大或讀不到)。

實驗目錄 `/tmp/lumos-seat-work/code-選擇點雲端補查/正確性-sonnet/` 已刪,repo 沒有改動。

最高等級:major
