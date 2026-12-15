severity: major

我查了 `scripts/lumos` 的鄰居寫法和測試對照。整體跟既有做法一致,只有一條可能算「第二種做法」,我標 ⚠ 交編排者判。

## 三問

**1. 分層與依賴方向:對齊**
- 新函式 `_summary_without_superseded` 放在 `_note_summary_entries` 正下方(`scripts/lumos:4936`、`:4950`)。它呼叫 `_note_summary_entries(n, cont)`、`_ns_superseded` 和 `parse_frontmatter`,都是既有共用函式。
- `cont` 這個選用參數是從 `_note_summary_entries` 一路傳進既有的 `_ns_summary_logical(text, cont)`(`:60720`)。那個參數原本就在,所以沒有第二套續行判法。
- `_context_view` 緊貼 `cmd_context`(`:35018`、`:35029`)。`extract_contracts`(`:6503`)和 `extract_planned`(`:6487`)沒有被改動。
- 沒有跨層直呼。呼叫方向是 `cmd_context` 呼叫 `_context_view`,再呼叫 `_summary_without_superseded`,最後呼叫既有的共用函式。
- 呼叫點(`:103327`)和子指令定義(`:101653`)都接了旗標,跟 `search` 的 `:103349`、`query` 的 `:103497` 同形。

**2. 命名與錯誤處理:對齊**
- 旗標名 `--include-superseded` 和參數名 `include_superseded=False` 跟 `cmd_search`(`:6134`)、`cmd_query`(`:35516`)一致。
- 提示句沿用 `cmd_search` 的寫法 `(已隱藏 N 筆作廢結果;要看的話加 --include-superseded)`(`:6377`),只把單位換成「條」。
- 提示印在 stderr,跟 `:6377` 和 `:35554` 同一個輸出流。
- `_ns_superseded(entry.partition(":")[2])` 的用法跟 `:5013`、`:5283`、`:95827` 一致。
- 函式內 `import copy as _copy` 跟檔內 `import json as _json` 這類寫法同形。
- 測試用 `mkvault` / `write` / `run` / `check`,隱藏提示走 stderr、不污染 stdout 的斷言,跟 `t_search_forget_superseded`(`scripts/test_lumos.py:4320`)同型。
- 測試函式放在 `t_search_forget_superseded` 前面,位置也貼著鄰居。

**3. 第二種做法:有一條 ⚠**
- 續行接回和判作廢都重用既有函式,沒有新寫解析。
- 在「拿掉作廢條目」這件事上,專案原本的做法是先抽出合約文字,再在呼叫點過濾:`scripts/lumos:80579` 是 `invs = [x for x in invs if not _ns_superseded(x)]`,`:82833` 也是在迴圈裡判。
- 這次改成先複製一份 Note,把 `fields["summary"]` 換成過濾後的字串,再讓未改動的 `extract_contracts` 去讀它。
- 我 grep 了整支 `scripts/lumos`,沒有其他地方用 `copy.copy(Note)` 再換欄位。`Note` 用 `__slots__`,既有建構都是 `Note()` 加逐欄賦值(`:634`、`:903`、`:990`)或 `_note_from_text`。

## 發現

### 複製 Note 換摘要欄位:專案裡沒有的做法 ⚠
severity: major
blocking: 是
引句:「view.fields = {**n.fields, "summary": summ}」
依據: file: `scripts/lumos:80579`(既有做法是抽取後在呼叫點用 `_ns_superseded` 過濾)、file: `scripts/lumos:82833`(同樣在呼叫點判作廢)、file: `scripts/lumos:634`(`Note` 的建構都是 `Note()` 加逐欄賦值)

這是「複製一份筆記換欄位」的新技巧,同檔沒有先例。

計劃筆記說明了不得不這樣做的理由:`extract_contracts` 有二十幾處呼叫,而且合約抽取只看條目的第一個實體行,漏看續行上的作廢標記。這是真的理由。但這仍然是專案裡第二種「從合約中拿掉作廢條目」的做法。

我判 major 是因為它符合「引入第二種做法」的錨,但屬 ⚠ 邊界:取捨有書面理由,而且 `_summary_without_superseded` 本身是重用既有函式組出來的。請編排者裁定要不要放行並記入計劃。

不對齊共 1 條,其中 major 1 條

我沒有建任何暫存目錄,也沒有要刪的檔案。
