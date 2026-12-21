severity: minor

我逐 hunk 讀完 diff，並實際追過三條路徑：記回答 g- 題號、讀回〈需求原話〉、列決定的材料與印出。結果是兩條 minor 的發現，沒有 major 或 blocker。`-k spec_restate`（19 項）與 `-k spec_decisions_basis`（21 項）都全過。我的暫存目錄已刪。

## 發現

### F1 — 註解掉的「## 用自己的話重述」照樣被當成有寫
severity: minor
blocking: 否
file: `scripts/lumos:21772`（`_sd_restate`）
引句:「lines, got = _h2_section_lines(text, _SD_RS_H2_RE), {}」
依據: repro: 在計劃裡把整節放進 `<!-- … -->` 後呼叫 `_sd_restate`

- **輸入**：計劃有 `## 需求原話` 與 Q1，重述兩行整段包在 `<!--`、`-->` 之間。
- **執行路徑**：`_h2_section_lines` 用 `_note_lines`，不剝 HTML 註解。同一份計劃的〈需求原話〉另外用 `_plan_sources_uncomment` 處理，註解掉的原話不算數；重述這條路徑沒有走這一步。
- **實測輸出**：`{'id': 'g-48ee72d6', 'goal': '匯出報表', 'problem': '手動複製太慢', 'missing': [], 'has': True, 'state': 'open', …}`
- **後果**：註解裡的重述被當成 AI 真的寫了，會印出來請人確認、給出 g- 題號。「沒寫重述」的提醒（spec-origin 與規格閘那兩處）也不會出。
- **範圍**：只提示、不擋，所以定 minor。fence 內的行 `_visible_lines` 有排除，只有 HTML 註解漏掉。

### F2 — 舊清單的題被標成「AI 定的」，其實是當時沒問依據
severity: minor
blocking: 否
file: `scripts/lumos:21713`（`_sd_basis_lines`，由 `_sd_print_one` 與 `_sd_view` 的 `with_basis` 帶入）
引句:「return [f"依據:沒有({_sd_basis_label('', rep)})"]」
依據: repro: `m._sd_basis_lines({…沒有 basis 欄的舊列…}, rep)` 輸出 `['依據:沒有(AI 定的)']`

- **輸入**：動工前那份（before）是升級前列的，沒有 basis/changed 欄；寫完後那份（after）是升級後列的，有依據。
- **執行路徑**：`with_basis` 只看 `cur`（after 那份）。`unconfirmed`（動工前問過、沒人答的題）的列來自 before 那份，也用同一個 `with_basis=True` 印。
- **後果**：那些列印成「依據:沒有(AI 定的)」。事實是當時沒要求這個欄位，不是 AI 寫不出來。標頭的「寫得出依據的 N 個、寫不出的(AI 定的)M 個」只算 `cur`，也跟這幾題對不上。
- **方向**：錯在保守的一邊（多問人），不會少問，所以只是 minor。

## 逐項核對本案鏡頭（走過、判無問題）

- **`_so_answer_target` 兩個新分支**
  - 現行重述題號走 `[[]]`，`_so_answer_refuse` 只要 `len(hit)==1` 就放行。
  - 舊 g- 題號回 `[]`，被擋成「不在這次的清單裡」，計劃不動（`t_spec_restate_answer` 有釘）。
  - `qid.startswith("g-")` 只擋 g-，v-/d- 的「改口照上次問的再記」路徑沒被碰到。
  - `--asked` 路徑經 `_sa_match` 也會放行 g- 題號，是無害的邊角。
- **標頭正則放寬成 `[vdg]`**
  - 其他讀 `answer["item"]` 的地方：`_sd_answers` 只被 `_sd_view`、`_sd_asked`、治理統計（約 22848 行）用，查表時用的是 d-/v- 題號，g- 不會被誤當決定。
  - `_so_human_source`、`_so_agreed_source` 用的是 `values`，g- 的 `values=[]`，不會變成寫死值的回答。
  - 人的回答原文照舊進「人說過」的來源，跟 v-/d- 的既有行為一致。
- **封存句與兩節**
  - 封存那一句沒動（`_SD_ASK` 未改，新段用獨立的 `_SD_BASIS`，兩個時間點的測試各釘 sha）。
  - `_sd_asked` 對 g- `continue`，不進〈已經問過的題〉。
  - g- 不在 docs 清單的 `by` 裡，不進 `_sd_tail` 的 left，也不進 known（`t_spec_restate_answer` S4 釘）。
- **`_sd_basis_label` 編號正則**
  - `Q10` 與 `Q1` 各自分出來。
  - `S1a` 取到 S1，`DS9` 被前置字母擋掉。
  - 7 位數字整個不匹配，超過 10 個編號截斷。
  - 全形 `Ｑ１`、小寫 `q1`、`Q01` 會落到「AI 說原本就這樣,沒核對」，這是保守的錯誤方向，不報。
  - `rep["claims"]` 沒那一條時回「引的編號不在計劃裡」。claim 的 state 只有 human/before/agreed/ai，`_SO_STATE_ZH` 鍵齊全，不會 KeyError。
  - 被判不算數的原話編號（不在 `rep["quotes"]`）標「引的編號不在計劃裡」。
- **選擇點那份**：`_sd_merge_asks` 呼叫 `_sd_more(d["g"], d["rep"])`（約 21909 行），`basis` 預設 False，輸出沒被改到。
- **重述邊界**
  - 全形冒號、行尾空白可以解析。
  - 同一行 key 重複時只取第一個。
  - 節出現兩次時取第一節。
  - 兩行缺一行時回 `missing` 且不給題號。
  - 原話全是回答或同意時，印「沒有可以對照的原話」那一句。
  - 只有 `_so_print_capped` 的 lambda 外面再縮兩格，造成雙層縮排，只是外觀，不報。
- **回答寫回**：`_sd_restate_text` 把方括號、`<`、`>`、反引號換成全形，並壓成一行，寫進計劃的那一行不會被讀成註解、條款或原話。
- **新舊互讀**：`_sd_row_ok` 用 `r.get(k, "")`，舊清單沒有 basis 欄照讀；舊版程式讀新清單會忽略多的欄位。
- **測試品質**：重述與依據的測試有前置斷言（S1 的 `bare["ask"]`）、有翻紅對象（舊題號、g- 混進已問過、封存句 sha、601 字、S8 拿掉兩欄後的對照），不是把實作抄一次。

## 圖譜固定席

- `lumos-cli-read` 的 `search` 預設排除 superseded：這份 diff 沒碰 `search` 與濾網，不影響。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`design-loop`、`測試假綠形態` 的合約都在另一條路徑：綁定測試閘、kill 的 rc 優先序、re-inject、處置閘第五步、「還原翻紅釘要配前置斷言」。diff 只動 spec-origin 的 `_so_`、`_sd_` 段和測試。
  - 新測試 `t_spec_restate_print` 的 S1 有「★前置★」斷言，符合假綠形態那條合約。
  - 改動的既有測試（`t_spec_decisions_before_material` 等）斷言是更新，不是移除。
- `pitfalls-code-loop`、`loop-convergence-recording` 是 RISK 節點，這份 diff 沒碰 pitfalls 與迴圈記帳程式，不影響。
- 其餘「超出上限、只列名」的節點，我沒能逐篇判斷。
