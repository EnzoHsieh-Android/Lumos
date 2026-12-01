severity: minor

我逐行讀了整份 `r5-snapshot.patch` 的 `scripts/lumos` 與測試部分,也讀了 r5 修補差異。固定席鏡頭檔我也看了,見最後的固定席判斷。八個角度都走過,會出錯的類別沒有找到 major 以上的問題,只有兩條 minor。

## G1 新增告警閘的工具副本跳過,仍把檔名前後空白當成同一支檔
severity: minor
blocking: 否
file: `scripts/lumos:_lint_new_tools`(新增的 `vskip = _vendored_skip(...)` 與 `_stack_changed_ok(a, skip=vskip, ...)`)。判斷來自 `_stack_changed_ok` 最後一行的 `_posix_norm(cur_file) in skip`。
失敗情境:消費專案裡 `scripts/lumos` 是原封不動的工具副本,另有人新增一支檔名帶尾端空白的 `scripts/lumos `。`_posix_norm` 會 strip,所以這支自己的程式被當成工具副本跳過,新增告警與太大檢查都不掃它。
重現:我載入 `scripts/lumos` 呼叫 `_stack_changed_ok("scripts/lumos ", skip=frozenset({"scripts/lumos"}))`,回 False(不掃),不帶 skip 時回 True。
這跟本輪 G4 修補的立場相反:r4 E2 把小改動閘改成路徑不 strip(`own = [f for f in files if f[0] not in skip]` 用精確比對),新增告警閘這條新接上的路卻仍會 strip。
更簡單的改法:`_lint_new_tools` 的過濾用精確比對 `a not in vskip`,不經 `_posix_norm`。
引句:「code_pairs = [(a, b) for (a, b) in pairs_all if _stack_changed_ok(a, skip=vskip, keep_test_ext=cfg["include_test_paths"])]」

## G2 `t_seat_check_lone_surrogate` 的說明與標籤跟實作不符
severity: minor
blocking: 否
file: `scripts/test_lumos.py` 的 `t_seat_check_lone_surrogate`(docstring 與一條 check 標籤)。
說明與現碼矛盾:docstring 寫「--json 與 --ledger 用 json.dumps 預設 ensure_ascii」,實作與 r5 修補已改走 `_json_text_escaped`(中文照原樣,不用 ensure_ascii)。
檢查標籤「全是 ASCII」也不對:同一條斷言要求帳檔含中文原文,而且沒檢查 ASCII。
這是給下一個讀者看的說明,會誤導他以為這裡的輸出是 `ensure_ascii`。行為沒有錯,測試本身有守住中文照原樣。
引句:「--json 與 --ledger 用 json.dumps 預設 ensure_ascii(孤立代理字元、U+2028、控制字元都成 \\uXXXX,讀回來不失真)」

## 查過、沒有列出的項目(都給不出失敗情境)
1. **`_sc_changed_files`**:改讀位元組後,`split("\t", 2)`、改名分支與 `not t.strip()` 在含 TAB 與 `\r` 的路徑上行為正確。另一個呼叫端 `_choice_push_files` 只用數量與 `f[0] != _LINT_NEW_WAIVERS_REL`,不受不 strip 影響。
2. **`_small_change_check`**:`own` 為空時只回裁判檔判斷,會略過「落點風險標籤」與「連到 Issues」兩項。但 `if not files: return []` 本來就有同樣的略過,屬一致。
3. **`_sc_judge`**:`new_intact = intact_end - present_start`,改名、刪除、舊安裝第一次更新都有測試釘住。`states` 為 None 時會自己重算,不會用到未定義的變數。
4. **`cmd_seat_check` 的挑席流程**:四種組合都沒有未綁定變數或漏接,具體是 seat 有/無 × chosen 有/無 × top_mats 有/無。`_SeatPickError` 只在 `elems` 已賦值後才會丟。材料重複項會讓 `resolved` 與 `unreadable` 重複記,只是觀測輸出,沒有判定影響。
5. **成本**:`_json_text_escaped` 第一次呼叫要掃 0x110000 個碼位。我實測 `seat-check` 文字輸出約 0.98 秒,`--json` 約 1.08 秒,差別在雜訊內,不算退化。
6. **`_range_start_sha`、`_lint_new_verdict` 的空樹改寫、`cmd_test_guard`、`lint-waive --diff`**:
   - 六碼前綴不認、大寫認得、先照提交解再看空樹,都對。
   - 三點寫法在 `_diff_range_ends` 解不到時退回 `a`,之後被改寫成 `空樹..終點`,正確。
   - `--diff` 的互斥判斷涵蓋 `--list`/`--ack`/`--all`/非 choice 指紋。
7. **`_tg_config_range_skip`**:兩步線性判斷正確。多行 `@Config(` 與同行後面的 `val minSdk` 兩個已知邊界已寫進〈天花板〉,不屬回歸。

## 固定席判斷(`fx2-lens-r5.txt`)
- `design-loop`、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`pitfalls-code-loop`、`loop-convergence-recording` 這幾節點宣稱的合約:這份 diff 不影響。
  - 理由:它們管的是處置閘、綁定測試、guard kill 的 rc 與 JSON、re-inject、search 過濾,這次改動都沒碰。
  - 唯一接近的是 `seat-check` 的 rc 語意,從「恆 rc0」改為「挑不到席 rc2」,但這不在上述任何節點的合約行裡。
- 「這次新增的殘留」段:鏡頭算不出(時間預算用完),我沒有自己補算。這份 diff 的 `scripts/lumos` 與 `scripts/test_lumos.py` 部分也沒有碰殘留問答的編號或判定,所以對那題我給不出「有」或「沒有」的實質答案,留給知道殘留索引的席。

最嚴重 severity:minor;blocking 共 0 條
