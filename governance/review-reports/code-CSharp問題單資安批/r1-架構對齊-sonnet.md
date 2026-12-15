severity: minor

**1. 分層與依賴方向:對齊。**
- `_secev_ip_exit` 加進 `_SECEV_ITEM_CHECKS`。這是既有的形狀檢查鏈(`scripts/lumos:9528`、`9544`、`9564`、`9574`、`9605`),寫法是「回字串或 None」,而且在 `it["format"]` 已由 `_secev_ip_required` 驗過之後才取用。
- `_secev_exit_problem` 放在 `_secev_sarif_calibration`(`scripts/lumos:10150`)旁邊,由 `_secev_judge_sarif`(`:10179`)呼叫。它回的是原因代碼字串,跟 `_secev_sarif_calibration` 回 `"calibration_missing"` 等代碼同一種寫法(`:10156-10163`)。
- 工具對照表 `_SECEV_EXIT_OK` 以覆蓋證明類型 `proof` 當鍵,跟 `proof in _SECEV_COVERAGE_PROOFS`(`:10196`)是同一個分派軸。我沒看到跨層直呼。
- 手冊漂移測試 `_secguide_tools_problems` 讀 `m._SECEV_*` 常數,並沿用既有的 `_cssec_md_section`(`scripts/test_lumos.py:149673`)和 `_csperf_fences`(`:152567`)。它放在 `t_secguide_index`(`:123689`)後面,同屬 `t_secguide_*` 族。
- pitfalls 新碼在 `_pitfall_diff_collect` 的同一個迴圈裡(`scripts/lumos:76989` 一帶),在既有的 `_PITFALL_DIFF_PATTERNS`(`:46131`)旁邊。

**2. 命名與錯誤處理:對齊。**
- `scan_exit_unrecorded` 和 `scan_exit_failed` 進了 `_SECEV_CODES["invalid"]`(`scripts/lumos:9407` 附近的元組)。名字是小寫蛇形加「名詞_形容詞」,跟 `sarif_*`、`kill_*`、`k6_*`、`receipt_*` 同形。
- `_SECEV_EXIT_*` 前綴和 `_SECEV_NO_EXPIRY_KINDS` 一致。函式 `_secev_ip_exit` 和 `_secev_exit_problem` 的命名分別對應 `_secev_ip_*`(`:9528`)與 `_secev_*_problem(s)`(`:9608`、`:9944`、`:11292`)。
- 錯誤處理用 `probs.append(ex)` 累積,跟 `_secev_judge_sarif` 內其他原因的處理方式相同。
- 新測試的 `check(...)` 風格、`★改壞★` 標記和 `_sg_*` 輔助函式,都跟鄰近測試一致。
- 輸出的 `class: "資安"` 是新值。pitfalls 的 claims 只有 `scripts/lumos:84877` 把它原樣當 `rule` 傳下去,沒有地方列舉類軸,所以沒有不一致。
- 原註解寫「類軸限 併發/效能/資源」。diff 已把註解改成「SQL 注入另一支獨立判(類軸 資安)」,這點有同步。

**3. 第二種做法:一條,屬 minor,⚠ 交編排者。**

1. 這份 diff 在 pitfalls 迴圈裡新增「同一行可並存的獨立判斷」。
severity: minor
   blocking: 否
   引句:「不走上面「每行只取第一條」:注入跟 N+1、交易是不同的題」
   - 原本 `_PITFALL_DIFF_PATTERNS` 的迴圈是「每行取第一條就 `break`」(`scripts/lumos:76989-76993`)。
   - 現在 SQL 注入不是表裡的一列,而是另外三個模組常數加 `_pitfall_sqli_hit` 函式,在迴圈後多一次 `claims.append`。
   - 既有先例:`stack_qs` 棧別追問(`scripts/lumos:76999` 一帶)也是主表之外另一條平行產出問題的路,所以「同一行多產出」不是全新概念。但同一個 claims 迴圈裡有兩種寫法,後面的人要自己判斷新判準該塞表還是另開函式。
   - 新路徑的表格列只有 3 欄,不是 4 欄 `(regex, 軸, 題, in_strings)`,也沒法納入 `t_pitfalls_diff` 以 `_PITFALL_DIFF_PATTERNS` 列舉的測試(`scripts/test_lumos.py:187480` 以問題文字抓表中的列)。
   - 我判 minor 而不是 major:diff 自己的註解寫明了為什麼不能放進表(表的「第一條取走」語意會互相吞掉),而且專案裡有 `stack_qs` 這種平行路徑的先例,結構上沒有兩套做同一件事。
   - 要不要判 major,取決於編排者是否認為「迴圈內多一條平行路」等同第二種做法。
   - 佐證行 file: `scripts/lumos:76989`

其他面向都沒有第二種做法:`_secev_int` 重用既有的 `type(v) is int`(`scripts/lumos:9523`);手冊對常數的漂移測試重用既有的 `_cssec_md_section` 和 `_csperf_fences`,沒有自寫工具函式。

不對齊共 1 條,其中 major 0 條。
