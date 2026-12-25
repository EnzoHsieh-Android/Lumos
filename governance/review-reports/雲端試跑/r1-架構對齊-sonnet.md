severity: major

**四問逐答**

1. **分層與依賴方向:方向一致,但設計沒寫清楚。**
   - `scripts/push_queue.py:39-46` 與 `scripts/ci_all_green.py:31-39` 都是獨立小工具,用 SourceFileLoader 載入隔壁的 `scripts/lumos`,只借它的函式,主程式不回頭依賴它們。
   - 設計說 `cloud_run.py` 只給工具鏈自己用,秘密掃描走既有指令,這兩點沒有跨層。
   - 設計沒寫要不要載入主程式,見 F2。
2. **命名、離開碼、錯誤訊息:判定的離開碼沒打架。**
   - 0 過、1 紅或抓不到、2 判不出,對得上 `guard kill` 的 0 全殺、1 有存活、2 跑不出結果(`scripts/lumos:36681` 起的說明)。
   - `ci-wait` 的「未定」回 0(`scripts/lumos:92063` 起),但它是刻意放行的回流工具,本工具用 2 較合理。
   - 「不送」用哪個碼沒寫,見 F3。
   - 檔名、子指令、流程檔命名沒有不一致。
3. **第二種做法:殺傷力判定有,見 F1;其他部件沒寫沿用,見 F2。**
   - 秘密掃描加旗標沿用既有指令與 `--json` 的狀態、放行、看不到欄位,旗標限手動模式也比照 `--push-state` 的用法錯寫法,這部分對齊。
   - 忙碌負載產生器、套差異後比對檔案樹,我沒找到既有的對等功能(只做了關鍵字搜尋)。`push_queue` 的負載處理是「等負載降下來」,用途相反。
   - 「不自動重試」沒有引入第二套偶發重跑。
4. **落點:合理。** `--even-if-off` 改的是 `scripts/lumos` 的秘密掃描,`Systems/secret-scan` 的職責涵蓋它。新工具與新流程檔另開 `Systems/雲端試跑`,比照 `Systems/推送排隊`、`Systems/檢查全綠總結` 一支小工具一篇。不另立發現。

## F1 — 改壞驗證另立一套判定,且「同既有標準」與程式不符
severity: major
blocking: 是
引句:「改壞後的紅要是斷言失敗才算;逾時或例外(例如改出語法錯)算判不出,跟既有的殺傷力驗證同一個標準。」

**會出什麼錯**
- 照「同一個標準」實作,最自然的做法是沿用 `_kill_attribute`。
- 改出例外時,執行器印 `✗ t_x EXCEPTION: …`,既有歸因把它當成抓到。
- 結果工具回「測試抓得到」(離開碼 0),跟 S7 和預期值表「改壞後變成語法錯 → 判不出」相反。
- 反過來,照 S7 另寫判法,專案就有兩套殺傷力判定。`Systems/guard-kill` 的職責寫明它是臨時配方的「唯一判法」,設計沒寫為什麼不能沿用。

**查證**
- `scripts/lumos:36142` 的 `_KILL_FAIL_MARKS = ("FAIL", "FAILED", "✗", "AssertionError")`。
- `scripts/test_lumos.py` 約 1287、1291 行,逾時與例外都印 `✗`,而且都記進 FAIL。
- 實跑 `_kill_attribute`:`"  ✗ t_demo EXCEPTION: invalid syntax"` 回 True,`"  ✗ TIMEOUT t_demo: 180s"` 也回 True。
- 只有整個子程序逾時(`m_to`)時,`guard kill` 才另判 `timed_out_weak`;單支測試逾時與例外照算抓到。

**最小修法**
- 刪掉「同一個標準」,改寫成「比 `guard kill` 嚴」,並寫明不能沿用的理由。
- 寫明靠什麼分辨:例如該支輸出出現 `EXCEPTION` 或 `TIMEOUT` 行就判不出,`--json-summary` 的計數分不出這兩種。
- 能共用的部分照用:「舊字串剛好一次」用 `_count_overlapping`,讀寫原始檔用 `_kill_src_read`、`_kill_src_write`(保留換行格式)。
- 在 `Systems/guard-kill` 連到新節點,註明這是刻意分開的第二個判法。

## F2 — 沒寫要沿用哪些既有部件,容易各寫一份
severity: minor
blocking: 否
引句:「工具是 `scripts/cloud_run.py`(新增),送出、等待、雲端執行、判定同一支檔,判定邏輯兩邊共用。」

**會出什麼錯**
設計需要叫 `gh`、從線上檢查流程檔讀分片組、讀逐支測試結果,卻沒說沿用什麼。實作者可能自寫流程檔解析與 `gh` 包裝,或從畫面文字撈過與紅的條數。

**查證:既有部件**
- `_ci_gh`(`scripts/lumos:91956`)。
- `_ci_workflow_texts`、`_ci_split_jobs`(`scripts/lumos:86412`、`86430`),`ci_all_green.py` 已經這樣借用。
- 執行器的 `--json-summary`,含 `per_test`、`skipped_names`(`scripts/test_lumos.py` 約 1343 行)。

**最小修法**
在〈形狀〉加一句:比照 `ci_all_green.py` 載入主程式,沿用上面三項;逐次結果取自 `--json-summary`,不解析畫面文字。

## F3 — 「不送」的離開碼沒定
severity: minor
blocking: 否
引句:「最多等 30 分鐘,等不到就不送;查不到 GitHub 忙不忙也不送。」

**會出什麼錯**
測試名打錯、掃到秘密、等不到空檔這幾種「不送」,設計沒給離開碼。實作者若照秘密掃描的習慣回 1(「擋」),`send` 的呼叫端會把它讀成本設計的「紅」。

**查證**
- 設計〈判定〉只定義了跑完後的 0、1、2。
- 秘密掃描的 1 是擋、2 是用法錯、3 是沒檢查(`scripts/lumos` 中 `cmd_secret_scan` 的說明)。
- `guard kill` 把設定壞、零配方歸在 2。

**最小修法**
寫明所有「不送」一律回 2,訊息以「擋下:」開頭;1 只留給紅與抓不到。

(本次沒有建立臨時目錄,所以沒有東西要清。repo 只讀,只用 `python3.14 -B` 載入主程式呼叫過 `_kill_attribute`。)

共 3 條,blocking 1 條
