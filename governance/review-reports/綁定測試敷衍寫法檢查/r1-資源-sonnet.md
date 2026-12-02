severity: major

量測環境:Python 3.14.6、macOS。被審 repo 是 `/Users/enzo/harness/lumos-test-smell`(唯讀),合成的 Kotlin 專案放在臨時目錄,量完已刪。

整體來看,計劃要新增的各道檢查本身很便宜,問題集中在 mock-echo 的字面實作。

## R1 mock-echo 照字面實作會有平方級的路徑
severity: major
blocking: 是

計劃只寫「`every { r.load(1) } returns u` 後 `assertEquals(u, r.load(1))`」,沒有規定怎麼抽出 stub。最直覺的寫法是對函式本體用 `(?:co)?every\s*\{\s*(.+?)\s*\}\s*returns\s+([\w.]+)` 加 DOTALL 去掃。

失敗場景:MockK 裡有大量不是 `returns` 的 stub,例如 `every { … } just Runs`、`answers`、`throws`。這時每個 `every {` 的惰性 `.+?` 都會掃到函式尾端才發現沒有 `returns`,總成本是平方級。

我用合成輸入量過這個正則,函式本體裡全是 `every { r.load(i) } just Runs`:

| stub 個數 | 本體大小 | 時間 |
|---|---|---|
| 2000 | 73 KB | 2.96 秒 |
| 4000 | 147 KB | 11.9 秒 |
| 8000 | 295 KB | 47.5 秒 |

每翻一倍就慢四倍。`_TG_MAX_BYTES` 允許單檔 5 MB,外推下去會到小時級。這一道在每次推送的 test-guard 與規格閘裡都會跑,而且只判新寫或改過的測試。生成的大型測試一出現,推送就卡住。

另一條路徑是 stub 與斷言兩兩比對。`_TG_MAX_STMTS=2000` 只限斷言個數,不限 stub 個數。我量過配對全部不中的最壞情況:2000 個斷言配 2000、4000、8000 個 stub,分別是 0.12、0.23、0.44 秒,和 stub 個數成正比。一個 5 MB 檔(約 12 萬個 stub)每個函式最壞約 7 秒,這條是 minor 等級。

建議改法:
- stub 用 `_rg_bracket_map` 配括號取出,不用惰性 `.+?`。
- stub 個數加上限,同 `_TG_MAX_STMTS` 的做法。
- 配對改成先把「(呼叫文字, 回傳值)」放進 dict,斷言只查 dict,複雜度變 O(s+a)。
- 補一支壓力測試:8000 個 `just Runs` 的 stub,要求在 1 秒內完成。

引句:「`tq/mock-echo`(新) | 沒有 | 兩處都判」

## R2 範圍 3 的成本沒有論證,實作上有兩個放大陷阱
severity: major
blocking: 是

這回應 P3。先給量測,結論是機制本身可行,但計劃必須寫死兩個實作約束。

量測結果:
- 本 repo 有 221 份 doing 計劃(Projects 共 455 份)。對全部計劃跑 `_clause_rows_noindex` 共 0.44 秒,跑 `_plan_sources_is_new`(共用 head 快取)共 0.56 秒,`Env` 載入 0.22 秒。
- `_plan_sources_is_new` 不傳 head 時約每份 17 毫秒。
- Kotlin 測試索引 `_platform_name_files`:實驗專案 `/Users/enzo/harness/lumos-android-lab`(11 檔、58 個測試名)是 0.007 秒。合成 3000 檔、12 萬個測試名是 0.29 秒,12000 檔、48 萬個測試名是 1.38 秒,記憶體約 230 MB。本 repo 的 python 平台(2 檔、3822 個名稱)是 0.25 秒。
- `_redbase_parse_file` 對 50 個小檔是 0.96 秒,約每檔 19 毫秒,主要成本是每檔一次 `git check-ignore` 子程序。

陷阱一,索引不共用:
- `_redbase_collect` 的 `idx`、`parsed` 是每次呼叫自己新建的區域變數。
- 計劃說「重用 `_redbase_find_one`」。若範圍 3 對每份進行中計劃各呼叫一次、各傳一個新的 `{}`,索引就重建 221 次。
- 我量到每次重建約 0.33 秒(3000 檔),221 次約 70 秒,大專案會更久。
- 這個索引在建之前並不看平台是不是 Kotlin 或 Java。

陷阱二,先解析再篩選:
- 若對所有進行中計劃的所有綁定測試檔都 `_redbase_parse_file`,是約 19 毫秒乘以檔數。1000 個檔約 19 秒。
- 正確順序是先建一次索引,把綁定測試名對到檔,和 `git diff --name-only` 的改動檔取交集,只有交集內的檔才讀檔、切函式。

建議改法:
- 計劃要寫明範圍 3 與範圍 2 共用同一個 `idx` 與 `parsed`。
- 要寫明先交集、再解析。
- 補一個效能驗收條款,例如 200 份進行中計劃加 3000 個測試檔,在 N 秒內完成。

引句:「以及綁定測試所在檔這次被改到的進行中計劃」

## R3 `assert_helpers` 沒規定比對對象,也沒規定壞值與 ReDoS 的處理
severity: minor
blocking: 否

這是 P4 的資源面補充。

量測結果:
- 正則套在呼叫名上,20 萬個名稱用 `^check[A-Z]` 是 0.027 秒。
- 正則套在 5.7 MB 的整個本體上,用 `check[A-Z]\w*\s*\(` 是 0.003 秒。
- 使用者寫成 `^(\w+)*$` 這類巢狀量詞時,25 字元的識別名就要 3.7 秒,每多一字約三倍。計劃沒有規定逐個呼叫名去比、也沒有規定要截長度,而 Python 的 `re` 沒有逾時機制。

考慮到威脅模型是單人、自用,這一條不阻塞。

建議改法:
- 規定正則只套在呼叫名識別字上,不套整個本體。
- 名稱長度加上限,例如 200 字元。
- 編譯失敗要捕捉 `re.error`,印一句話後放行。
- 每次執行只編譯一次,不要每個函式各編一次。

引句:「在 `.lumos/config.json` 的 `test_quality.assert_helpers`(名稱正則字串清單)登記後,呼叫它算作有斷言」

## 量過、確認不是問題的項目
- `_tg_functions` 對大測試檔是線性的:100、1000、5000、20000 個測試函式(最大 1.9 MB)分別是 0.00、0.03、0.15、0.63 秒。`_tg_statements` 加 `_tg_has_assertion` 對 20000 個函式是 0.31 秒。
- `self-compare` 若沿用 `_tg_call_parts`,對每個斷言敘述是線性的。`_tg_statements` 的 `pos` 前進,巢狀斷言不會重複掃,所以沒有平方級路徑。
- 規格閘那一道本身,在索引與 parsed 共用的前提下,成本是一次索引加每個綁定檔一次讀檔,量級是毫秒到數十毫秒。

最嚴重 severity:major;blocking 共 2 條
