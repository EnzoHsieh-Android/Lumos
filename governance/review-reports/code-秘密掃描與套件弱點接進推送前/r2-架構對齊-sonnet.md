severity: major

### C1 補掃的新增行比對自己釘了一組 git diff 旗標,沒用專案那份唯一的釘法
severity: major
blocking: 是
引句:「r = _lens_git_dl(repo_root, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--text", "--diff-algorithm=myers",」
- 不對齊處:`_ss_added_lines` 取 `git diff -U0` 的區塊標頭,釘旗標用的是自己拼的一串。
  - 它釘了 `--diff-algorithm=myers` 和 `--indent-heuristic`,沒有 `--inter-hunk-context=0`。
- 對照:`scripts/lumos:55690` 的 `_DIFF_PIN_HUNK_ARGS = ("--inter-hunk-context=0", "--diff-algorithm=myers")`。
  - 該處註解寫明「釘住 hunk 切法的兩個旗標只有這一份」。
  - 筆記形狀閘 `_ns_diff` 與回頭重讀指紋都共用這一份。
- 重現(在臨時 repo 實跑,用修後 `_ss_added_lines` 同一串旗標比兩個物件,兩處改動中間隔三行未改):
  - 沒設定時標頭是 `@@ -3 +3 @@` 和 `@@ -8 +8 @@`,兩個區段。
  - 加上 `-c diff.interHunkContext=10` 後變成一個 `@@ -3,6 +3,6 @@`。
  - `_SS_HUNK_RE` 於是把第 3 到 8 行都當成「這次新增的行」,中間沒動的第 4 到 7 行也算進去。
- 後果:`_ss_multiline` 的「範圍要碰到新增的行」過濾變寬。
  - 沒動到的既有秘密在這台機器會重報,別台機器不會。
  - 這正是 `_DIFF_PIN_HUNK_ARGS` 的註解說要避免的「本機與 CI 結果就不一樣」。
  - 方向是多報,不是漏報。
- ⚠ 同一段的另一處,鄰居本身也不一致:專案裡已有 `_notelines_parse_hunks`(`scripts/lumos:55602`,照 `@@` 計數走)。`_lens_hunks_base_ranges`(`scripts/lumos:78232` 附近)則自己用一條正則取 `@@` 標頭。`_SS_HUNK_RE` 算第三種寫法,但專案沒有統一做法,交編排者裁。釘旗標那一點不含糊,該用共用常數。
- 歸因:有證據的修復回歸。
  - 修前版 `e54b2e80` 的 `scripts/lumos` 裡 `def _ss_added_lines` 數量為 0,修後 `9d55dc7b` 才有。
  - 兩版查證:修前沒有這個函式,修後套同一串旗標,在 `diff.interHunkContext=10` 下標頭合併,如上。

### C2 掛鉤用 grep 找 lumos 檔裡有沒有子指令註冊字樣,鄰居都直接叫
severity: minor
blocking: 否
引句:「if grep -q -- 'add_parser("secret-scan"' "$GRAPHCTL" 2>/dev/null; then」
- 不對齊處:Room 守衛與存量漂移那兩段都是直接叫子指令。
  - 舊版 lumos 沒有該子指令時回 2,落進「其他非零 → 這次沒檢查」放行(`scripts/hooks/pre-push:775` 附近的註解)。
  - 這一段多包了一層 grep 註冊字樣,是掛鉤裡第一處這樣做的(`scripts/hooks/pre-push:811`)。
  - 另有一個分支:舊 lumos 又在設定檔看到 `"secret_scan"` 時,多印一句提醒。
- 離開碼對映沒有分歧:1 擋、128 以上停、其他非零講「沒檢查」。只是為了多印一句提示而多出一套偵測方式。
- 歸因:未判定。這段不在修補差異裡(`scripts/hooks/pre-push` 在修前與修後之間沒有差異),判不準算不算原有漏查,所以不升級。
- ⚠ 計劃有寫理由(新掛鉤配舊 lumos 的提示),專案沒有同類做法可對,交編排者裁。

## 三問

1. **分層與依賴方向:對齊。**
   - 掛鉤直接叫獨立子指令 `secret-scan`,參數與 `scripts/hooks/pre-push:811` 以下的 Room 守衛(`pre-push:795` 附近)同形:`--diff`、`--push-remote`、`--pushed-ref`、`--repo`。
   - 離開碼與 `pp_stop_if_signaled`、`pp_record_block` 的用法和鄰居一致。
   - 掛鉤沒有越層去碰 `_ss_*`。
   - 新碼往下只叫既有底層:`_lens_git`、`_lens_git_dl`、`_lint_spawn`、`_lint_wait`、`_lint_wt_begin`、`_lint_waivers_load`、`_write_bytes_atomic`、`_gate_event_or_warn`。
   - 沒有跨層直呼。
   - 例外是 C1 的旗標釘法。

2. **命名與錯誤處理:對齊。**
   - 前綴 `_ss_`、`_SS_` 比照 `_lint_`、`_choice_sg_`。
   - 修補把記帳函式外面包的 `try/except Exception` 拿掉,改成直接叫 `_gate_event_or_warn`。這跟 `scripts/lumos:1978` 該函式的契約和其他約 80 個呼叫端一致。
   - 擋下走 `_say_block`(`scripts/lumos:22915` 附近),外來文字走 `_out_clean`,放行指令走 `_lint_waive_cmd`。
   - 狀態檔寫入從自拼 tmp 加 `os.replace` 換成 `_write_bytes_atomic`(`scripts/lumos:35022`),是往專案唯一做法收斂。
   - 掛鉤把離開碼 3 對映成「沒檢查」放行,與 Room 守衛的「其他非零」同一格。

3. **第二種做法:有一處,見 C1;其餘對齊。**
   - 修補新增的記憶體上限輪詢,走的是共用 `_lint_wait(poll=…)` 加 `_choice_sg_rss` 加 `_CHOICE_SG_RSS_POLL`(`scripts/lumos:47627`、`85636`、`85633`),沒有另開一套輪詢。
   - 上限數值 `_SS_RSS_MAX`(2GB)和選擇點掃描的 1GB 是各自的常數。工具不同、註解有實測理由,不算第二種做法。
   - 開子程序與收尾仍走 `_lint_spawn` 加 `_lint_wait`。
   - 放行檔仍走 `_lint_waivers_split` 的第四份。
   - 工具輸出的有界讀取是 `fh.read(limit)`,與鄰居同形。

沒驗到的範圍:沒有在本機真跑 gitleaks 全流程,也沒有跑 repo 內的測試。C1 只驗了 git 旗標行為,沒有量它對 `_ss_multiline` 實際輸出的影響。

不對齊共 2 條,其中 major 1 條

severity: major
