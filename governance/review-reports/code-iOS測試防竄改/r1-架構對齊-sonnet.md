severity: minor

## F1 Swift 引入了專案原本沒有的兩種快取寫法(模組層 lru_cache、把結果存在函式資訊 dict 上)
severity: minor
blocking: 否(結果不受影響,只是寫法跟鄰居不一致)
引句:「@functools.lru_cache(maxsize=20000)」
依據: file: `scripts/lumos:73842`

- 鄰居的既有寫法寫在 `_tg_statement_spans` 的說明裡:「呼叫端切一次往下傳,不在 fn 上存快取」。需要記憶時,則是明傳 `memo` 字典,例如 file: `scripts/lumos:75296` 的 `_tg_cond_if_regions`。
- diff 在 `_tg_sw_parts`、`_tg_sw_lit`、`_tg_sw_split` 掛了全域 `functools.lru_cache`。這是本檔第一次用這個裝飾器,檔頭也為此新增 `import functools`。
- 另外把 `br`、`fails`、`checks`、`blocks`、`returns` 用 `f.setdefault` 或 `f["…"] =` 存回函式資訊 dict。C# 那套不這樣做,每次重算 `_tg_cs_statement_spans(f)`。
- 影響:接手的人要猜新語言該照哪一套。
- 改法:在 `_TG_LANG_OPS` 註解或 Swift 區段開頭寫明為什麼 Swift 要快取,或改成呼叫端算一次往下傳。
- ⚠ 這算不算嚴重度錨裡的「第二種做法」(升一級),交編排者裁。我判為輕:範圍只在 Swift 這一段內部,沒有跨語言的介面分歧。

## F2 字串遮罩在 Swift 抄了兩份,C# 那邊已經抽成一支函式
severity: minor
blocking: 否(重複的小工具,目前兩份行為相同)
引句:「blank, mask = _tg_sw_strip(stmt), bytearray(len(stmt))」
依據: file: `scripts/lumos:75546`

- C# 有 `_tg_cs_string_mask(text)`,`_tg_cs_prep` 與 `_tg_cs_nows` 都呼叫它。
- `_tg_sw_prep` 與 `_tg_sw_parts` 各自內嵌同一段「走 `_sw_strip_spans`、字串區段填 1」的迴圈。
- 改法:把它抽成吃區段清單的共用函式,或比照 C# 寫一支 `_tg_sw_string_mask`,兩處都改呼叫它。

## F3 誠實層與共用工具仍掛 cs 名字,實際已經是兩種語言在用
severity: minor
blocking: 否(命名不一致,結構正確)
引句:「誠實層用:範圍裡作弊比對真的比過的 .cs 與 .swift(兩版任一版認得出測試」
依據: file: `scripts/lumos:115774`

- 同一批改動把 `_tg_cs_rows_cands`、`_tg_cs_parse_pair`、`_tg_cs_side`、`_tg_cs_test_file` 改名成 `_tg_text_*`。
- `_tg_cs_compared`、memo 鍵 `cs_compared` 與 `cs_compared_err`、參數 `cs_err` 沒跟著改,但它們現在走 `_TG_TEXT_LANGS`,也涵蓋 Swift。
- 改法:改成 `_tg_text_compared`、`text_compared(_err)`、`text_err`。
- 相關的一點:Swift 直接呼叫 `_tg_cs_split`、`_tg_cs_squash`、`_tg_cs_ifs` 等。Swift 區段開頭有註解講明「改它們兩種語言都會變」,所以不另列一條。之後可以改成中性前綴。

## 三問

**1. 分層與依賴方向:對齊。**
- Swift 照 C# 的位置進 `_TG_LANG_OPS`(file: `scripts/lumos:77803`)。新增的 `_TG_TEXT_LANGS`(file: `scripts/lumos:77827`)把原本寫死的 `cs` 分支改成查表,方向正確。
- 剝註解仍走唯一入口 `_strip_c_comments`,多一個 `swift=True`,跟 `kotlin`、`csharp` 同形(file: `scripts/lumos:9011`)。
- 引擎裡仍有語言專屬判斷:`_tg_kind` 與 `_tg_sort_changes` 呼叫 `_tg_sw_snapshot`,`_tg_image_cands` 寫死 `lang="swift"`。C# 的 `.verified.` 在同樣三處也是這樣寫死的,屬於沿用先例,不列。
- `.xctestplan` 的 `"plan"` 分支是檔案格式,不是語言,不必進語言表。
- `path_test` 用 `_cs_choice_test_name`,沒有用 `_sw_choice_test_name`。這跟走訪 Swift 測試檔的既有做法一致,那支的說明也寫明 Swift 共用(file: `scripts/lumos:108432`),不列。

**2. 命名與錯誤處理:大致對齊,不一致處見 F3。**
- `_tg_sw_*` 對應 `_tg_cs_*`。
- 判讀失敗沿用 `tq/unparsable` 加 `extra` 說明,`_tg_plan_targets` 回 `None` 表示判不了,跟鄰居的 `ok` 旗標同一個思路。
- `not_run` 與 `extra` 的回傳形狀同 C#(file: `scripts/lumos:76441`、`scripts/lumos:76586`)。
- 區域 `import json as _json` 是本檔常見寫法。
- 新測試檔叫 `test_swift_tq_guard*.py`,符合既有分檔檔頭寫的 `test_<主題>.py`(file: `scripts/lumos_tests/test_083_tq_guard.py:4`)。

**3. 第二種做法:見 F1、F2,其餘對齊。**
- 抽出的 `_tg_text_parse_pair`、`_tg_text_rows_cands`、`_tg_text_side`、`_tg_text_test_file`,C# 已真的改用。grep `scripts/` 與 Systems 筆記,四個舊名沒有殘留,沒有兩套並存。
- 切引數、壓空白、配括號、條件編譯堆疊沿用 `_tg_cs_*` 與 `_rg_bracket_map`。
- 條件斷言沿用 `_tg_cond_all_inside`。Swift 的 `if` 沒有括號,套不上 `_TG_COND_IF`,所以自寫區塊掃描是合理的。
- 選擇點的 Swift 那一列仍用 `kotlin` 剝法,計劃與說明字串都寫明了,不重報。

## 固定席逐條
- **guard-kill(合約:rc 優先序、`--json` 純淨):** 不影響,diff 沒碰 guard kill 的碼。
- **lumos-cli-read(search 排除 superseded):** 不影響,沒碰 search。
- **pitfalls-code-loop:** 只改了 `_cl_say_lint_ok` 的訊息字樣,不動分級與判定。
- **bound-tests-gate:** 不影響,沒碰綁定測試的執行與擋法。
- **測試假綠形態(還原翻紅要配前置斷言):** 我這包只有主程式,沒有新的還原翻紅釘可核,測試包由別席判。
- **lumos-cli-lifecycle(re-inject 保留 sentinel 外內容):** 不影響,沒碰注入。
- **測試執行器:** 新分檔的檔頭形狀跟既有分檔一致;我沒有跑執行器。
- **loop-convergence-recording:** 不影響,沒碰審查帳。
- **只列名的其餘節點**(design-loop、reversibility-governance-ledger、arch-alignment-lens、授權與歸屬、節點範圍與索引守衛、test-quality-handbook、cochange-guard、lumos-refcheck、check-t-sentinel、check-r-guard、doctor-irreversible-hint、lumos-deinit、canary-audit、slim 三篇、core-invariant-baseline、judge-severity-gate,以及列出的各 Projects 計劃):diff 只動測試防竄改比對、剝字串入口和兩處提示字樣,沒碰它們管的行為。這組我只依名稱與 diff 範圍判斷,沒逐篇打開。

不對齊共 3 條,其中 major 0 條。最嚴重等級為輕微,blocking 0 條。
