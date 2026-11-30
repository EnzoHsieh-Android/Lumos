severity: clean

已看三類,沒有能被利用的洞。

**①提示注入:已看,無。**
- 在 `_choice_also` 裡,消費專案檔頭的 import 文字只拿來比對。比對用的是 `paths` 和 `lower` 這兩個清單,看 `f"{pkg}.{orig}"` 在不在裡面、或某個 import 路徑是否以 `.{orig}` 結尾。
- 實際寫進壞法程式的補行是 `_situation_rule_imports_problem(text, new, [f"import {imp}"])` 組出來的。`imp` 來自規則表 `row["import"]`,是工具鏈自己的常數,不是消費專案的文字。
- 所以消費專案的檔頭文字不會進到補的 import 行,也不會進到給 AI 的派工詞。
引句:「also, why = _situation_rule_imports_problem(text, new, [f"import {imp}"])」

**②讀寫與執行越界:已看,無。**
- diff 沒有新增檔案路徑組合、子程序呼叫、shell 插值、下載網址或環境變數讀取。
- `_choice_also` 的輸入只有檔案文字、位元組偏移和規則列。輸出只是一段要補的文字,寫入位置沿用既有的插入點邏輯。
- 新的 `re.split(r"\s+as\s+", ...)` 只吃單行 import 文字,沒有可利用的路徑。
- 樣本 `choice-batch5.kt` 和 `api.yml` 是 ast-grep 的規則與靜態樣本,不會被執行。
- 我在 diff 裡沒找到密鑰或信箱。

**③非刻意的一步繞過:已看,無。**
- 這次改的是「何時補 import」的判斷:原寫法與兄弟寫法在不同套件時,檔頭沒有明確 import 就回 None 不補。這個方向保守,不補只會讓壞法少一個候選,不會放過守衛。
- 這次 diff 也沒新增 `LUMOS_SKIP_*` 之類的跳過旗標。
- 我沒讀 `_situation_rule_imports_problem` 與 `_situation_rule_header_scan` 的本體,它們是 diff 之外的既有函式。

最嚴重 severity:clean;blocking 共 0 條
