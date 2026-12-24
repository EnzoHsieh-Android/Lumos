severity: minor
模型:Sonnet 5.6(`claude-sonnet-5-6`)

五個待驗症狀都有對到期望行為。沒有找到會做錯事的地方,只有兩條小問題。

### F1 計劃的條款與範圍沒補上「讀測試總檔原文的守衛」
severity: minor
blocking: 否
引句:「- [S14] 當改到主程式,直接讀主程式原文的守衛應被挑中 [scope:5] [test:t_keys_select_source_guards]」
file: `docs/lumos-toolchain-knowledge/Projects/推送排隊與挑測試修復_計劃.md:114`
依據: file: `scripts/test_lumos.py:410`
1. 這次程式讓改到 `test_lumos` 時,讀測試總檔原文的守衛也進第二類(`me and _reads_whole_file(...)`)。
2. 驗證筆記與 `Systems/測試執行器` 都改了,但計劃的〈範圍〉第二類(約 92 行)和 S14 仍只寫主程式。
3. 照計劃讀的人會以為這類守衛不在第二類,也不知道兩者共用 900 秒配額。

### F2 直接讀的寬鬆寫法不再認 `.resolve()`
severity: minor
blocking: 否
引句:「return _reads_whole_file(src, rf"(?:{_KEYS_SOURCE_PATH}|/ \"lumos\"\)*)", _KEYS_SOURCE_PATH)」
file: `scripts/test_lumos.py:365`
依據: repro: 把 `scripts/` 加進 `sys.path` 後 `import test_lumos`,對下面兩種原始碼呼叫 `_reads_main_source`
```
(base / "lumos").read_text() True
(base / "lumos").resolve().read_text() False
```
1. 第二個分支 `/ "lumos"\)*` 沒有帶 `(?:\.resolve\(\))?\)*`。根變數自己取名、中間又接 `.resolve()` 的守衛會漏挑;修補前認得。
2. 目前測試總檔裡沒有這種實例。修補前後比對,少掉的只有 5 支 `t_slim_*`。抽看它們讀的是瘦身版或別的檔,屬預期。

## 待驗症狀結果
- **截斷時檔名先留**:`t_affected_keys_capped` 綠。另用空樹到 `HEAD` 的真實範圍跑,14400 個關鍵字截到 2500 個,`lumos`、`test_lumos`、`pre-push` 都還在;平常量不受影響。
- **瘦身版與改指別檔的變數**:`t_keys_select_source_guards` 18 項綠。直接讀、根變數自己取名的照認,例外見 F2。
- **類別方法與自主迴圈判斷**:`t_affected_keys_header_scope` 與 `t_autoloop_full_unchanged_by_new_keys` 綠。`dirs=False` 回到 git 預設標頭;關鍵字順序雖然變了,整字比對不看順序。
- **改到測試總檔時挑守衛**:認出 15 支。我對照了在測試本體裡讀總檔原文的位置,沒看到漏的。用本分支範圍 `49acc21a3..HEAD` 實跑,只有 `t_test_durations_refresh`(157 秒)因配額放不下,`t_hook_fakes_answer_hook_api` 有挑中。
- **假主程式接共用握手**:`t_hook_fakes_answer_hook_api`、`t_prepush_queue_before_gates`、`t_prepush_reports_key_selection` 綠。`_HOOK_API_FAKE` 與版本常數都定義在 `_PQH_LUMOS` 之前,握手後直接結束,行為與原本相同。

git 呼叫改用展開寫法後,`t_lumos_content_diffs_all_disable_external_drivers` 仍是 87 項綠。

## 圖譜鏡頭(前 8 篇)
- **`bound-tests-gate`(★INVARIANT★)**:修補沒碰合約綁定測試的執行與擋下邏輯,不影響。
- **`lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle` 的合約行**:修補只動挑測試的關鍵字函式和測試檔,不碰 search、guard kill、re-inject。
- **`code-loop守衛main-direct盲區`、`pitfalls-code-loop`、`loop-convergence-recording`**:掛鉤本體、分級、收斂記帳都沒改。
- **`測試執行器`**:已同步更新第二類的描述,與程式一致。

## 三問
1. **原問題有沒有行為證據**:有。上面各支測試是實際跑過的,挑選結果也用真實範圍算過。線上紅的那支現在確實會被挑中。
2. **正常、錯誤、相鄰路徑**:正常量、超量截斷、只改隔壁檔、只改主程式或只改測試總檔,都有測試或實跑覆蓋。
3. **修前修後**:
   - 讀原文:修前版本把 5 支讀瘦身版的測試也算進來,修後不算。
   - 改到測試總檔:修前挑不到掃它原文的守衛,修後挑得到。
   - 截斷與標頭設定:修前行為我是從差異讀出來的,沒有另外重跑舊版。

## 沒做的
- 沒跑整套測試。
- 沒做改壞測試檢查;新測試抓不抓得住改壞,只從斷言內容推斷。
- 沒改任何 repo 檔案;臨時目錄 `/tmp/lumos-seat-work/code-推送排隊/s-correct` 已刪。
