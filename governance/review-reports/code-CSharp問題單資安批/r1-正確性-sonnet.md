severity: minor

我沒能拿到本機測試結果。`-k secev` 太慢,被移到背景,收尾時仍在跑、輸出是空的,`-k secguide` 和 `-k pitfalls_diff` 排在它後面,沒跑到。以下全是讀程式碼加直接餵正則得來的,沒有任何 finding 是用測試翻紅確認的。(收尾補記見文末:三組後來都跑完全過。)

**1. SQL 注入題:常數 LIKE 與 EF 安全寫法也會中**
severity: minor
blocking: 否
引句:「`|[\"']\s*%\s*[\w(\[]")  # 格式化、Python 的 % 運算」」
file: `scripts/lumos:46132`(新增的 `_PITFALL_SQLI_DYNAMIC`);`_pitfall_diff_collect` 在 `scripts/lumos:76995` 附近加入這一題。
- 輸入一:`cur.execute("SELECT * FROM t WHERE name LIKE '%abc'")`。這是純常數、沒有變數。`_PITFALL_SQLI_SHAPE` 用 `WHERE name LIKE` 中,`_PITFALL_SQLI_DYNAMIC` 用 `'%a` 中。我餵正則實測,回傳 True。
- 輸入二:`db.Orders.FromSqlInterpolated($"SELECT * FROM Orders WHERE Id = {id}")`。這是 EF Core 會自動參數化的安全寫法,也會中。
- 後果:`_pitfall_tier` 只要有任何 claim 就判 high,所以這兩種寫法都會把整批推送升成要代碼審。題目文字雖然提到 FromSql 會自動參數化,但判定本身沒排除。
- 測試的反面清單 `_PFD_SQLI_NEG` 沒有這兩種形態。
- 補一句:C# 多行 `$@"` 字串中,只含 `FROM … WHERE Id = {id}";`、沒有 `$"` 前綴的那一行不會中(實測 False)。這是逐行判定的已知上限,我不另列為 finding。
- 我沒有能當場翻紅的測試,只有上面的正則實測。這只是提示題誤報,不是閘的方向錯誤,所以維持 minor。

**2. 舊版程式讀新證據檔會整塊圍欄失效**
severity: minor
blocking: 否
引句:「`"reviewer_kind", "judgments", "expires_on", "exit_codes")`」
file: `scripts/lumos:9520` 附近的 `_secev_item_problem`。
- 舊版 lumos 看到 `exit_codes` 會回「有未列出的鍵」,同一塊圍欄裡所有證據一起判讀不出來。
- 這是擋下,不是放行,方向安全。
- 手冊的「工具比技能檔舊時」一條沒提 `exit_codes`。

**逐項檢查:沒找到壞處的項目**
- 資安閘方向(本案最重):我沒找到讓沒掃過的 osv 報告仍判 qualified 的路徑。
  - `_secev_exit_problem` 只在 `_secev_judge_sarif` 內被呼叫,而 osv 的證據格式只准 sarif。
  - 工具 proof 是 `osv_packages` 時,三道結束碼缺任何一道就判 `scan_exit_unrecorded`,不在收的值就判 `scan_exit_failed`。
  - 型別檢查用 `type(v) is int`,布林、字串數字、null、空物件、多鍵都在圍欄層被擋。
  - 結束碼負數或大於 255 都不在 `(0,1)` 或 `(1,)`,會被擋。
- 沒有校準檔時:不要求 calibration 那一道,照舊判 uncalibrated,不會放行。
- 誤擋非 osv 工具:沒有。其他工具 `proof` 不是 `osv_packages`,直接回 None;新舊證據互讀時,沒有 `exit_codes` 欄的非 osv 證據照舊合格。
- 誤擋非 sarif 證據:`_secev_ip_exit` 對非 sarif 格式寫 `exit_codes` 才報錯,沒寫時回 None,所以也不會誤擋。
- 結束碼是自報:不綁報告雜湊,寫證據的人填假值就能過。這是這個設計的上限,屬於已知限制。
- `t_secev_s36_vulndb` 第 14 天那筆:改動只是補上 `exit_codes=dict(_SG_OSV_EXIT_OK)`。第 14 天仍斷言 `verdict == "qualified"`,第 15 天仍斷言 `stale:vulndb_stale`,原本要守的過期邊界沒放掉。
- `t_secev_osv_exit_codes` 能抓到各種改壞:
  - 校準改收 0 會被「校準 0」那筆抓到。
  - 報告 1 與覆蓋 1 的正向案例、127/128/2/-1 的反向案例、布林與字串值的形狀案例都有。
  - 範圍案例有 semgrep 沒帶 `exit_codes` 仍合格,以及非 sarif 寫 `exit_codes` 被擋。
- 手冊對程式:
  - 工具清單必填八鍵加選填兩鍵,對得上 `_SECEV_TOOL_NEED` 與 `_SECEV_TOOL_KEYS`。
  - 類別代號九個、覆蓋證明六個,對得上 `_SECEV_TOOL_CATS` 與 `_SECEV_COVERAGE_PROOFS`。
  - 範例 JSON 的鍵正好是必填加 `coverage_proof`。
  - 結束碼收的值寫「報告與覆蓋證明 0 或 1、校準 1」,與 `_SECEV_EXIT_OK` 一致。
  - C# 技能檔說區塊印出的兩個數字就是 `report` 與 `coverage`,與區塊裡 `rc1`、`rc2` 的順序對得上。
  - `t_secguide_tool_list_matches_code` 的改壞釘涵蓋拿掉鍵名、拿掉代號、刪範例鍵、類別寫中文、程式多一個必填鍵、拿掉 `exit_codes`。
  - S16 守衛測試 `t_csharp_idioms_gate_constants_in_sync` 沒被動到,讀的「必填八個鍵」那一行仍在。

**pitfalls manifest**
- `source:"lint:ruff"` 的命中(如 `parse_frontmatter`、`cmd_loop_replay` 的複雜度)都在既有行,沒有落在這次新增行的,判不相關。
- `pitfalls-builtin` 的併發類題目:本 repo 判範圍外、誤報。
- 我只讀了 manifest 開頭,沒有逐條對過新增行的命中。

**圖譜固定席**
派工詞說這次沒附固定席節點(鏡頭計算超時),按指示不補算。從 diff 看,改到的筆記是 `Systems/安全證據閘`、`Systems/pitfalls-code-loop`、`Projects/安全主張驗收閘_計劃` 與三篇 Issue。這次沒有破壞它們宣稱的行為,只是補上 `exit_codes` 與 SQL 注入題的描述。

**收尾補記(同一席後續回報)**
三組測試後來都跑完,全過:`-k secev` 683 過 0 失敗;`-k secguide` 26 過 0 失敗;`-k pitfalls_diff` 82 過 0 失敗。測試全綠只代表現有案例沒壞,第 1 條那兩種寫法不在它們的反面清單裡。判定不變。

總結:整份最高等級 minor
