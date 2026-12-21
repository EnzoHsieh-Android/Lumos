severity: major

## 1. 分層與依賴方向:不對齊

**對齊的部分**
- 新函式 `_tgcs_*` 放在 `_tg_*` 這一帶。形狀照 `_tg_test_file`(`scripts/lumos:69800`)、`_tg_fn_cands`(`scripts/lumos:70355`),回傳也照 `_tg_functions` 的 `(字典, 判得了嗎)`(`scripts/lumos:69077`)。
- 切方法那段先抽成中性前綴的 `_cs_test_method_spans`,不讓比對直呼 `_so_cs_functions` 的內部。做法跟 `_cs_test_method_pattern`(`scripts/lumos:6709`)一致,這點對。

**不對齊:斷言判讀直呼細節出處檢查的內部函式**
- 設計讓比對直接呼叫 `_so_cs_statements`,還替它加參數 `keep_no_value`。
- 同一份設計對切法抽了中性核心,對斷言判讀卻沒抽。
- 依賴方向跟 Kotlin 相反:
  - Kotlin 這邊是細節出處檢查去用比對的東西:`_so_file_tests` 呼叫 `_tg_functions`(`scripts/lumos:20234`),`_so_kt` 那段呼叫 `_tg_flip_cond`(`scripts/lumos:20121`)。
  - C# 這邊變成比對去用細節出處檢查的 `_so_cs_statements`(`scripts/lumos:20051`)。
- 結果是兩個功能在 C# 上互相直呼。細節出處檢查改一個參數,比對的行為跟著變。
- ⚠ 專案裡「`_so` 呼叫 `_tg`」本來就有先例,所以也可以說這是照舊例的鏡像。但鏡像之後變成雙向,而且自己的切法核心已經抽中性,斷言判讀卻不抽,前後不一致。我標 major,請編排者裁。

引句:「共用細節出處檢查的 `_so_cs_statements`(斷言樣式 `_SO_CS_CALL_PAT`」
severity: major
blocking: 是

## 2. 命名與錯誤處理:大致對齊,命名有一處不齊

**對齊的部分**
- 括號配不平時回 `tq/unparsable`,超長行抹掉並另列 `tq/too-large`,跟 `_tg_analyze` 的處理一樣(`scripts/lumos:69731`)。
- 逾時照 `_tg_test_rules` 逐函式檢查截止時間再丟 `TimeoutError`(`scripts/lumos:69836`),呼叫端記成沒跑完,同一套。
- 共用函式用 `_cs_*` 前綴,跟 `_cs_test_method_pattern` 一致。

**不對齊:`_tgcs_` 少一個底線**
- 鄰居的「功能加語言」寫法是 `_so_cs_functions`、`_so_kt_statements`(`scripts/lumos:19914`、`scripts/lumos:20313`),語言前有底線。
- `_tgcs_` 黏在一起,對應的寫法是 `_tg_cs_`。

引句:「新的 `_tgcs_test_file`(形狀照 `_tg_test_file`,切法換 C#;Kotlin 的 `_tg_test_file` 不動)」
severity: minor
blocking: 否

## 3. 第二種做法:有三處

**(a) 整套函式另開一家,而不是在原函式裡分派**
- Java 的先例是同一個函式加旗標:`_tg_functions(text, java)`(`scripts/lumos:69077`),測試檔仍歸 `kind == "test"`。
- C# 則新增一族 `_tgcs_test_file`、`_tgcs_functions`、`_tgcs_fn_cands`、`_tgcs_fn_findings`、`_tgcs_test_hits`、`_tgcs_conditional`,並新增 `kind == "cs"` 的分流。
- 同時 `_tg_test_rules` 又用第 7 欄語言分派。
- 結果是兩種分派方式並存:在 `_tg_analyze`(`scripts/lumos:69731`)依種類分流,又在規則表裡依語言分派。
- ⚠ 換語言切法確實不同,另開一族有理由。但「依種類分」和「依語言分」該擇一,建議種類維持 `test`、全部走語言欄。

引句:「`_tg_analyze` 裡 `kind == "cs"` 另一個分支,不落進正式碼那條 `_tg_main_cands`」
severity: minor
blocking: 否

**(b) 判斷是不是測試檔的口徑第三種**
- Kotlin 看路徑:`_tg_kind` 用 `_rg_is_test_path`(`scripts/lumos:68909`)。
- 選擇點的 C# 也看路徑:`_cs_choice_test_name`(`scripts/lumos:99173`)。
- 這份設計對 C# 看內容,要有測試屬性才算,而且明寫不看路徑。
- 同一專案裡 C# 的「是不是測試檔」就有路徑和內容兩種答案,前後兩種(`_tg_kind`、`_cs_choice_test_name`)還在同一份設計裡並用。
- ⚠ 存在性檢查本來就是看內容(`TEST_METHOD_RE`,`scripts/lumos:6709`),所以鄰居自己就不一致,請編排者裁。

引句:「副檔名 `.cs`(大小寫不分)、新舊兩版任一版剝掉註解與字串後」
severity: minor
blocking: 否

**(c) 「已認得副檔名」變成兩份來源**
- 現況:`_TG_SRC_EXTS` 的註解寫明它是誠實層讀的「已認得」宣告(`scripts/lumos:68905`)。
- 設計:`.cs` 不加進去,另開 `_tg_seen_exts()` 給誠實層讀。
- 結果是同一個「比對認得哪些檔」有兩份來源,而且舊註解會變成不實。
- 若維持兩份,至少要改那行註解。

引句:「`.cs` 不加進 `_TG_SRC_EXTS`:那個常數的另一個讀者是規格閘紅燈版」
severity: minor
blocking: 否

**說明表另開一份**
- 鄰居只有一份 `_TG_WHY`(`scripts/lumos:69611`),設計再加一份 `_TG_WHY_CS`,並讓 `_tg_cand` 多一個 `lang` 參數去選表。
- 這等於把說明表切成兩份。
- ⚠ 只放五條 C# 專用字樣,規模小,但仍是第二種結構。

引句:「另有 C# 版說明 `_TG_WHY_CS`(只放這幾條)」
severity: minor
blocking: 否

## 4. 落點:不對齊

- 設計 lands_in 只列 `Systems/test-guard`、`Systems/test-quality-cli`。
- 但它改了 `_so_cs_functions`、`_so_cs_statements`(抽核心、加參數)。這兩個函式的家是 `Systems/細節出處檢查`,about_code 列的就是 `scripts/lumos`。
- 專案規定「改到哪支檔的哪個功能,說明寫進它的家」,所以細節出處檢查要列進 lands_in。
- 它至少要記一句:切法與斷言判讀現在有第二個消費者(比對),改這兩個函式要連帶跑比對的測試。
- `_unseen_guard_lines`(`scripts/lumos:106323`)的家要不要列,我在圖譜裡沒查到明確的家節點。誠實層計劃(`Projects/CSharp誠實層_沒檢查要講_計劃`)當時 lands_in 了 `Systems/pitfalls-code-loop`、`Systems/test-guard` 等幾篇。⚠ 請編排者確認這句改字要落哪一篇。
- `Systems/test-quality-cli` 用來放測試品質標準文件,是合理的。

引句:「細節出處檢查照舊用它(行為不變,它的既有測試照綠)」
severity: minor
blocking: 否

不對齊共 7 條,其中 major 1 條

查證檔案:`/Users/enzo/orca/workspaces/lumos-toolchain/pinniped/scripts/lumos`、`/Users/enzo/orca/workspaces/lumos-toolchain/pinniped/docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md`。
