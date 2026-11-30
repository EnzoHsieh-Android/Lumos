severity: clean

已看,無可利用的洞。重點在你特別點名的 `_situation_rule_import_path` 共用:

- **提示注入(類①)**:已看,無。消費專案的 import 文字只拿去比對:`_choice_also` 與 `_situation_rule_has_import` 都只用 `_situation_rule_import_path` 拆出的「路徑、別名」做等號、`endswith`、`.*` 比對。
  - 寫回的補 import 行是 `f"import {imp}"`。`imp` 來自規則包表自己的欄位,再經 `_situation_rule_imports_problem` 用 `_KILL_IMPORT_RE` fullmatch 檢查(只收 `識別字(.識別字)+`)。
  - 消費專案的 import 文字、原寫法 `orig`、樣本檔內容、規則 message,都沒有被拼進給 AI 的提示、hook 附加段或指令。
  - 別名分隔用 `re.split(r"\s+as\s+", ..., maxsplit=1)`,沒有執行或插值。
- **讀寫與執行越界(類②)**:已看,無。
  - 測試裡唯一的 `subprocess.run([sg, "scan", "--config", ..., "src/0.kt"], cwd=str(d))` 用 list 參數,沒有 `shell=True`。
  - `d` 是測試自建的暫存目錄。寫入的 `r.yml`、`0.kt` 檔名由列號 `row['id']` 與固定字串 `neg`、`pos` 組成,不是外來可控。
  - 補丁新增內容沒有新的下載來源、環境變數覆蓋、密鑰或信箱。文字裡的網址都是文件引用,不會被程式抓取或執行。
- **非刻意一步繞過守衛(類③)**:已看,無。
  - `lower` 的判斷(`endswith("." + orig)` 或萬用 import)失敗時一律走 `return None`,也就是不補、保守的方向。
  - 別名剝除是讓比對更寬鬆,結果只是多補或少補一行 import,不會讓任何閘被走過。
  - 補 import 的結果沒有被拿去放行任何閘,沒有「照常操作就意外走過去」的路徑。

歸因:未判定(沒有發現)。

最嚴重 severity:clean;blocking 共 0 條
