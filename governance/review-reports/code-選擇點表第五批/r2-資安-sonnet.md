severity: clean

**審查範圍**:`r2-snapshot.patch` 全文已讀,重點是 `_situation_rule_import_path`、`_situation_rule_has_import`、`_choice_also`。三類(提示注入、讀寫與執行越界、非刻意繞過守衛)逐類看過,沒有可利用的洞。

**① 提示注入**:已看,無。
- 消費專案的 import 文字只拿來做字串比對,不會進派工詞或 hook 附加段。
- 補進去的那一行是 `f"import {imp}"`。`imp` 來自工具鏈自己的型錄,還要過 `_situation_rule_imports_problem` 裡的 `_KILL_IMPORT_RE` fullmatch 形狀檢查。
- 檔頭或 `orig` 的外來文字沒有流進寫入內容。

**② 讀寫與執行越界**:已看,無。
- `_situation_rule_import_path` 只做 `re.split(r"\s+as\s+")` 和去空白,回傳 `(路徑, 別名)`,不碰檔案系統,也不執行或插值 shell。
- `_choice_also` 新增的 `paths` 和 `lower` 只用在比對判斷,沒有組成寫入路徑。`orig` 取自原始碼的識別字範圍,只用在 `f"{pkg}.{orig}" not in paths` 和 `p.endswith("." + orig)` 的字串運算。它沒進 regex,所以沒有 regex 注入。
- 這次改動沒有新增密鑰、信箱、下載來源或環境變數覆蓋。

**③ 非刻意繞過守衛**:已看,無。
- 你特別問的「情境題被誤判成已 import 而跳過檢查」:`_situation_rule_has_import` 改成共用拆法,條件逐項對照舊程式是等價的。舊的是 `(別名 or 路徑最後一段) == name`,新的是 `(alias or got.rsplit(".",1)[-1]) == name`。判「已 import」的範圍沒有變寬,所以情境題不會因此少做檢查。
- 選擇點補 import 這邊,最壞情況是檔頭有 `java.util.*` 這類無關萬用 import 時多補一行 import。這是筆記〈天花板〉第 6 條已承認的取捨,補的內容還是型錄固定的行。多補的 import 只會讓編譯多一條,不會讓守衛被意外走過。
- 攻擊路徑四件(誰、從哪、送什麼、拿到什麼)填不出來,沒有可報的發現。

歸因:無發現,不適用。

最嚴重 severity:clean;blocking 共 0 條
