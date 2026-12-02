severity: major

我先在未改動的 repo 上跑了 `-k tq_guard`(415 筆)、`-k test_guard`(87)、`-k redbase`(204)、`-k catalog`(425)、`-k ast_grep`(6),全綠,沒有現成紅燈。下面兩條 major 是照計劃字面實作後會翻紅的存量測試,第三條是計劃沒講清楚的重構細節。

## K1 型錄統計數字被存量測試寫死,計劃沒列要同步改
severity: major
blocking: 是

`scripts/test_lumos.py` 的 `_KT_STATS_LINES`(約第 131045 行)把〈統計〉每個數寫死:總列數 535、TEST 38、B 228、規則包條數 228、hint 49、逐列查證 534、形狀類 428、級的組合 B 179 等。`t_kt_catalog_stats_consistent`(`-k catalog` 會跑到)用 `_kt_line_sub` 把這些字樣各改成「加 1」,再要求型錄自檢多報。

計劃範圍 3 照字面把型錄改成 539、42、227、48、538 等。改完之後,`_kt_line_sub` 在型錄裡找不到 `總列數:535`,改壞變成空操作,每一項 `★前置★ 改壞「…」有套上` 都會紅。涉及的數字有總列數、TEST、逐列查證、規則包條數與 hint、各級含 B、各級首字 B、B 組合、形狀類,共約十項。

範圍 3 和〈驗收條款〉S10 只列了 `t_tq_catalog_rows_wired`,沒有把 `_KT_STATS_LINES` 同步改列為待辦。這個改動會動到 `test_lumos.py`,按專案規矩要先簽名,不補進計劃就會在推送前才發現。

建議改法:在範圍 3 和 S10 明列「同步改 `_KT_STATS_LINES` 的新數字」,並說明這是動測試檔、要走簽名。

file: `scripts/test_lumos.py:131045-131084`

引句:「〈統計〉手寫數字同步(總列數 535→539、TEST 38→42、逐列查證 534→538、規則包條數 228→227 與 hint 49→48」

## K2 check.py 新增的那項檢查要借 `scripts/lumos`,計劃沒講掛在哪,掛錯會讓所有複本測試紅
severity: major
blocking: 是

計劃寫 check.py 用 `load_lumos()` 載入 `scripts/lumos` 來查 `_TG_WHY`,但沒說這項檢查掛進哪個函式。check.py 自己已有明文慣例:凡是要借 `scripts/lumos` 的檢查,不放進 `catalog_problems`(`check.py:797` 的註解),在主流程另外接(約 `check.py:2027` 另接 `situation_sample_problems` 等)。

原因是 `test_lumos.py` 的 `_ktpack(copy=True)` 只複製規則包、型錄、範本,不複製 `scripts/lumos`,而且把 `m.HERE` 指到複本。`load_lumos()` 在複本裡找不到檔,會回「找不到 …/scripts/lumos」。

若實作者照字面把新檢查放進 `catalog_problems`:
- 每個複本在改壞之前就多報一條問題。
- 以下斷言會紅:
  - `test_lumos.py:127915` 的 `not m.catalog_problems(...)`
  - `139819` 的 `m.catalog_problems() == []`
  - `130720` 的對照組
- 約 425 筆 catalog 測試裡,所有用 copy 並比對「問題數沒變多」的改壞實驗,基線都會被汙染。

計劃的新測試 `t_tq_catalog_rows_wired` 也有同樣問題。它要把通電批次改成 `tq/nope` 驗證會報,必須改複本;而複本沒有 `scripts/lumos`。

建議改法:
1. 計劃明寫新檢查不進 `catalog_problems`,仿 `api_decision_problems`、`bad_snippet_reach_problems`,獨立函式,由主流程帶 `lumos=` 參數呼叫。
2. 載不到 lumos 時照既有的 `<lumos>` 那條報原因。
3. 測試用 `lumos=` 參數傳入真的模組。

file: `configs/ast-grep/kotlin-android/check.py:797`、`check.py:2027`、`scripts/test_lumos.py:127794-127815`

引句:「規則 id 要在 `scripts/lumos` 的 `_TG_WHY` 裡(用它既有的 `load_lumos()` 載入)」

## K3 `_tg_statement_spans` 要保住 `_tg_statements` 現有的重複計數,否則既有規則的身分會漂移
severity: minor
blocking: 否

我實測了現況:`_tg_statements` 對同一行有多個中綴 `shouldBe` 的情況,會每個比對各回一筆,同一行文字重複放進清單(例如 `x shouldBe x ; y shouldBe y` 回兩筆相同文字)。`tq/assert-weakened` 的身分字串用 `len(so)`、`_tg_strong`、`_tg_const_stmt` 的計數,存量放行指紋因此綁著這個重複計數。

計劃只說兩者「共用同一套切法」。若 `_tg_statement_spans` 為了新規則的 `nth` 或避免重複而對同一行去重,`_tg_statements` 的筆數就會變,既有 `tq/assert-weakened` 的指紋漂移,存量放行失效。

另外中綴那一筆的文字是整行原文。一行寫完的測試 `@Test fun b() { x shouldBe x }` 切出的預期值是 `x }`、實際值是 `@Test fun b() { x`,比自己判不出。這屬漏報,但〈天花板〉第 7 條沒列這種寫法。

建議改法:
- 在計劃寫明 spans 保留中綴逐個比對的重複筆數。
- 加一支對照測試:改動前後 `_tg_statements` 的輸出逐字相同。
- 天花板補「一行寫完的測試」。

引句:「`_tg_statements` 照舊回文字清單(其他呼叫端不動),兩者共用同一套切法」

## 已查證、不致翻紅的存量面
- 既有的 `tq/` 放行(`.lumos/lint-waivers.json` 裡 19 筆)用 rule 加 file 加 key 比對,新增規則不影響。
- 規則包樣本目錄已被 `_tg_kind` 的 `_RULEPACK_SAMPLE_RE` 排除,新規則不會掃到樣本。
- 紅燈版鏈目前手寫跳過 `tq/no-assertion` 與 `tq/catch-no-fail`,改成讀常數行為等價。
- `kt-test-no-assertion` 在 `testing.yml` 裡是最後一條規則,拿掉後檔案仍有三條;型錄裡只有 TEST-27 引用它。
- 所有 `_tg_functions` 的呼叫端(約 15863、56758、57144、57198 行)都走同一個函式,新增三欄不用另補。

最嚴重 severity:major;blocking 共 2 條

臨時目錄 `/tmp/lumos-seat-work/test-guard補敷衍寫法規則/相容-sonnet-r1` 已照指定指令刪除。
