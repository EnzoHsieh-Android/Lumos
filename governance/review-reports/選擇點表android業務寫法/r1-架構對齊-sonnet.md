severity: major

審的是 `r1-snapshot.md`(計劃全文)。對照的是第三批計劃、`api.yml` 的 C-51 到 C-55、型錄 C-37 與 C-50 到 C-55、`scripts/lumos` 的 `_choice_also`(79524 行起)。我沒有改任何檔。

## 1. 分層與依賴方向:對齊
- 新規則進 `configs/ast-grep/kotlin-choice/rules-choice/api.yml`,樣本另開新檔。這跟第三批一樣(第三批計劃範圍 2 寫「補第三批各條…樣本寫進新檔 `samples/choice-batch3.kt`」)。
- 列舉常數各列照 C-51 的 `navigation_suffix` 加 `not: {not: inside: …}` 寫法,見 `api.yml:637-651`。全部外包雙重否定,用的是第三批的判準「往下找或往上超過兩層才包」。
- 產壞法的呼叫鏈不變。`_choice_pick_iter` 呼叫 `_choice_also`(`scripts/lumos:79580`),`_choice_also` 呼叫 `_situation_rule_header_scan` 和 `_situation_rule_imports_problem`。這份只動 `_choice_also` 一支函式,沒有跨層直呼,也沒有新增錨點或類別。這跟第三批範圍 3 動 `_choice_also` 補 `(s, e)` 的做法一致。
- `rememberSaveable` 那列的錨點是「運算元起始」,而且「需補的 import」欄不是(無)。它會走第三批加的 `s, e` 分支(`scripts/lumos:79532`)。這在既有路徑內。

## 2. 命名與錯誤處理:不對齊(命名)
前例的命名:
- 樣本檔:`choice-batch2.kt`、`choice-batch3.kt`、第四批計劃的 `choice-batch4.kt`。
- 測試名:`t_choice_points_batch3_scope`、`t_choice_samples_batch3`、`t_choice_table_batch3`、`t_choice_points_batch3_stable`、`t_choice_rule_shape_batch3`(`test_lumos.py:149096-149799`)。
- 規則 id 等於列號(`api.yml` 的 `id: C-5x`)。

這份改用 `choice-android.kt` 和 `t_choice_*_android*`,跟前例的「批次序號」格式不同。

引句:「樣本寫進新檔 `samples/choice-android.kt`」

severity: minor
blocking: 否

- 測試名的詞序也跟前例不同。第三批的規則輸出測試叫 `t_choice_scope_rule_output`,這份叫 `t_choice_rule_output_android`;形狀測試前例是 `t_choice_rule_shape_batch3`,這份是 `t_choice_rule_shape_android`。後綴本身是「批次」還是「主題」尚未統一。
- 這份的檔名、測試名和標題都不用「第N批」,而第四批尚未上線。計劃有寫下一批「接在已上線列號之後」,但沒有說明為什麼命名不用批次號。

其餘欄位沒有不對齊:型錄 16 列欄位(類別 API、錨點、候選、需補的 import、對應決策表、為什麼行為不同、出處)、列號從 C-56 起、〈回退〉以 `已撤列號:` 為準,都與第三批相同。

⚠ 不計入條數,也不是架構問題:PRIOR-ART 寫「17 列各自的官方出處」,而〈白話〉與範圍 1 都是 16 列。

## 3. 第二種做法:不對齊
`_choice_also` 目前只有一個來源。它拿型錄「需補的 import」欄,用 `imp.rsplit(".", 1)[0]` 得到套件,再要求檔頭 import 的是同一個套件下的原寫法(`scripts/lumos:79538-79541`)。第一批到第三批的所有列,原寫法與候選都在同一個套件裡,所以這個假設一直成立。

這份在函式裡另立一張「原寫法名 → 原寫法套件」的小表,表內只有一項 `rememberSaveable` → `androidx.compose.runtime.saveable`。這樣原寫法的套件有兩個來源:型錄欄(用候選的套件推)和程式內的小表。小表也不是型錄裡的欄位,型錄讀表者(check.py)看不見它。第一批到第三批沒有任何同類先例。

引句:「`_choice_also` 加一份「原寫法名 → 原寫法套件」的小表(只放 `rememberSaveable` → `androidx.compose.runtime.saveable`,型錄不另立欄位)」

severity: major
blocking: 是

型錄「需補的 import」欄是這個專案放 import 資訊的地方,而且有 check.py 讀它。計劃至少要說明:為什麼不擴欄位,或不讓欄位同時帶原寫法的套件。也要說明這張表以後再有「原寫法和候選套件不同」的列時放哪裡。

## 4. 落點合不合理:大致合理,有一處缺口
- `Systems/kotlin規則包` 該寫進既有那篇。範圍 5 要補的 `about_code`、WHY、雙重否定同族清單、`verified_by`,第三批也是寫進這一篇。不需要另開。
- `Systems/規格閘` 列在 `lands_in`,而且它確實是 `scripts/lumos` 的家(`規格閘.md:9`)。範圍 3 改的 `_choice_also` 就落在它管的檔裡。
- 但範圍 5「文件」一節只列 `Systems/kotlin規則包`、型錄、第四批計劃的號碼和 Verification,沒有任何一行寫進 `Systems/規格閘`。第三批範圍 6 則明列「Systems/規格閘:WHY 裡列舉錨點的那句補…」。

引句:「補一條 WHY(這批收 Android 框架的業務選擇、翻案 `rememberSaveable` 的理由)」

severity: minor
blocking: 否

這一行只講 kotlin規則包。`_choice_also` 改動的 WHY(為什麼要認得不同套件的原寫法)應寫進 `Systems/規格閘`。否則 `lands_in` 列了它,內文卻沒有要寫什麼進去。

不對齊共 3 條,其中 major 1 條
