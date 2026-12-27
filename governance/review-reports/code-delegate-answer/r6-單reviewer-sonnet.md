severity: major

## F1 交給 AI 之後,人讀版的工具清單整份不見,所有 `t_handed` 測試照樣全綠

severity: major
blocking: 是
引句:「extra = [ln for ln in seen[1][2].splitlines() if ln not in seen[0][2].splitlines()]」
file: `scripts/lumos_tests/test_handed_to_ai.py:231`
依據: repro: 在臨時副本把 `_so_print` 改壞,再跑 `python3.14 scripts/test_lumos.py -k t_handed --serial`
```
改壞:  _so_print_items(rep, stem, show_all)
   →   if not rep["handed"]:
           _so_print_items(rep, stem, show_all)
修後(3394a9c17)    :98 passed, 0 failed
   單跑 t_handed_tool_list_untouched:4 passed, 0 failed
修前(b6e8298f5,配修前測試檔),同一改壞:132 passed, 3 failed
   紅:t_handed_item_all_marked、t_handed_item_decision、t_handed_item_marked
```
歸因:有證據的修復回歸。同一個改壞,刪除前的測試會紅,刪除後不紅。

失敗場景:
- 這支測試只算「交給 AI 之後**多出**哪些行」,沒檢查哪些行**不見了**。清單整段消失時,多出的行仍剛好是那三行。
- 有人日後把「交給 AI 那一段另外印」寫成取代工具清單,問人的 AI 就完全看不到該問的題。
- 它的說明寫「跟同一題還是待人時一個字都不差」,S6 也要求一題不少,但這句只有機讀版守住。另一個改壞(機讀版少一題)確實會紅兩條。

建議:改成比整串,例如 `after[:len(before)] == before and len(after) == len(before) + 3`。

## F2 手冊沒講:重複的題佔滿五題時要怎麼往下問

severity: minor
blocking: 否
引句:「工具不對這兩份,清單還是會列它,先不用再拿去問人,回報時講這一題已經交給 AI 先做。」
file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:77`
依據: repro: 臨時副本加一支探針測試:7 個寫死的值,5 題交給 AI,再看 `spec-origin`
```
五次登記 rc 全是 0
先問的:41 42 43 44 45   其餘:46 47
印出:「動工前先問人這 5 題」「這批答完再問下一批」
```
歸因:有證據的修復回歸。修前標了交給 AI 的題不佔名額,後面的題會補上來;修後清單完全不動。

失敗場景:
- 前五題剛好都是已交給 AI 的事。照手冊不去問,又不准代填回答,「這批答完」永遠不會發生,重跑也還是同樣五題。
- 第 6 題以後要加 `--all` 才看得到。手冊第 70 行只在「寫死的值、人要換別的」那個情況教了 `--all`。
- 只重複一兩題時,只是少問一兩個名額,下一批仍會推進。計劃〈已知限制〉有寫「佔一個名額」,但沒寫怎麼往下走。

建議:那一句後面補「這一批扣掉它之後沒題可問,就加 `--all` 接著問其餘的」。

---

## 逐項回答

臨時目錄裡放了三版 `scripts/lumos`(`git show` 取出),`cmp` 確認修後那份等於工作目錄那份。用完已照指定指令刪掉。`git status` 只剩派工前就有的未追蹤檔。

### (甲) 被刪的東西

用 AST 比對修前修後,只在修前存在的定義有 10 個。另用 `git grep` 掃名字與字串(排除 `governance/` 與帳本)。

| 名字 | 刪之前誰在用 | 那個用途還要不要 | 殘留引用 |
|---|---|---|---|
| `_pq_item_problems` | `_pq_handed_problems` | 不要 | 無 |
| `_pq_item_marks` | `_so_handed_view` | 不要 | 無 |
| `_pq_item_refuse` | `cmd_question_add`、`cmd_question_set` | 不要 | 無 |
| `_PQ_ITEM_ID_RE` | 上面第 1、3 支 | 不要 | 無 |
| `_pq_as_written` | `_pq_fmt`、`_pq_item_refuse` | `_pq_fmt` 要去空白,已寫回 `v.strip()`,跟主線逐字同 | 無 |
| `_so_mark` | `_so_report`、`_sd_view` | 不要 | 無 |
| `_so_ask_split` | 同上 | 切前五題要,已還原成主線的 `[:_CHOICE_ASK_TOP]` | 無 |
| `_so_listed` | `_pq_item_refuse`、`_so_report` | 不要 | 無 |
| `_so_handed_note` | `_so_item_line`、`_sd_question` | 不要 | 無 |
| `_so_ask_heads` | `_so_print_items`、`_sd_print` | 印標題與編號要,已還原成主線寫法 | 無 |
| 旗標 `--item`、`args.q_item`、參數 `item=` | `main()`、手冊 03 與 05、計劃 | 不要 | 無 |
| `_PQ_KEYS`、`_PQ_LABEL` 的 `item` | 讀寫欄位 | 不要;修前版本沒合過主線 | 無 |
| 參數 `qs`(兩支規則函式)、`marks`(`_sd_view`) | `_pq_handed`、健檢、`_pq_commit`;`_so_report` | 不要 | 呼叫端都改了;`test_138` 的 `_sd_view` 呼叫是五個參數,相符 |
| `_so_handed_view` 的 `rep` 參數與四元回傳 | 只有 `_so_report` | 改成兩元,相符 | 無 |
| 字典鍵 `unmarked`、題上的 `handed`、`handed[].item`、`item_problem` | 印字與 `--json` | 不要 | `scripts`、`skills`、`hooks` 沒有讀的人 |
| 印出的字:`item` 的三種擋下訊息、「已交給 AI 先做」、「已經交給 AI 先做的 N 題」、「沒標成交給 AI」、「就是工具清單的」、「人回過了」、「清單上現在沒有這一題」 | 上述函式與舊測試 | 不要 | 只剩計劃第 78、238 行的歷史敘述 |
| 7 支 `t_handed_item_*`、`t_handed_push_counts_all`、`_hd_marks`、S2 兩列 | 條款 S2、S6 的 `[test:]` | 見(丁) | 條款已改掉;舊名只在歷史帳裡 |

### (乙) 主線原有行為

- **工具清單函式**:`_so_*`、`_sd_*`、`_pq_fmt` 裡有 154 個定義跟主線逐字相同,含全部 `_sd_*`、`_so_item_line`、`_so_print_items`、`_so_print_rest`。
- **有差異的 10 支**:`_so_basis_atoms`、`_so_claims`、`_so_claims_report`、`_so_gate_line`、`_so_jsonable`、`_so_print`、`_so_quote_head`、`_so_quote_rows`、`_so_quotes`、`_so_report`。差異全是「交給 AI 的原話不算人說的」與另外印那一段,跟 `item` 無關。
- **`scripts/lumos` 對主線的刪除行**(`diff -U3` 逐行看過):
  - 狀態、欄位、標籤、參數列表、說明字串、呼叫式:都是原行加上新值。
  - `_SO_QHEAD_PAT` 與讀不懂的提示:多認「交給AI」標頭。
  - `_door_keyword_hits` 裡那幾行:原樣搬進 `_door_line_scans`,兩邊運算式相同。
  - 規格閘擋阻塞那行:多併一個 `broken`。
  - `_so_gate_line` 兩行:改成扣掉交給 AI 的原話後再判「還沒放原話」。
  - `pitfalls --stage`:多列一種狀態。
- **手冊、筆記、測試的刪除行**:都是改寫成含「交給AI」的版本;`test_051` 是指紋釘值更新。
- 沒找到這次刪除誤刪主線行為的地方。
- 未驗:沒有拿主線與修後兩版在同一個專案上實跑比輸出,這一項靠原始碼逐字比。

### (丙) 前幾版的防護

把修後的 `test_handed_to_ai.py` 拿去跑兩版:修前 `98 passed, 0 failed`,修後 `98 passed, 0 failed`。

| 防護 | 涵蓋它的測試 |
|---|---|
| 寫入前整份讀懂、被擋時計劃不變;不可逆、阻塞、改不回來的字 | `t_handed_refuses` |
| 手改的不合格寫法由健檢與規格閘擋 | `t_handed_hand_edited` |
| 交給 AI 的原話裡的值不算人說的 | `t_handed_is_not_consent`、`t_handed_old_reader` |
| 清單讀不懂時講出來 | `t_handed_unreadable_list` |
| 改口後留紀錄 | `t_handed_change_of_mind` |

沒有跟著 `item` 被拆掉的防護。`_pq_commit` 仍是拿寫出後重新解析的那一題判規則,所以少了 `_pq_as_written` 不會讓「先查再去空白」的問題回來。

### (丁) 被刪的測試守過、現在還在的行為

| 行為 | 現在誰守 | 改壞結果 |
|---|---|---|
| 類別先佔名額 | `t_sd_category_order` | 紅(4 passed, 5 failed) |
| 推送前數「動工前問過 N 題」 | `t_spec_decisions_unconfirmed` | 紅(12 passed, 1 failed) |
| 機讀版工具清單不少題 | `t_handed_tool_list_untouched` | 紅(2 passed, 2 failed) |
| **人讀版**工具清單照印 | 交給 AI 的情境下沒有測試 | **照綠,見 F1** |

`t_spec_decisions_push_unchanged` 在我的副本跑紅,是因為副本沒帶 `skills/` 目錄,不算結論。

### (戊) 手冊與筆記

- `skills/` 與 `docs` 裡沒有地方還在教 `item`、`--item`、標註或不佔名額。計劃第 78 行是歷史裁定原文,同檔〈改掉的裁定〉已交代。
- 「同一件事會在工具清單照常再列一次」在手冊 05 的第 77、108 行、計劃〈已知限制〉、`Systems/lumos-cli-write` 都有講。缺的只有 F2 那一步。
- `lumos-cli-write` 拿掉的那條 PITFALL,教訓保留在新的 WHY 的 `[因:]` 裡。

### 固定席

- 帶合約的幾篇(search 排除作廢、處置閘第五步、綁定測試閘、guard kill、re-inject、測試假綠形態):這次刪除沒碰它們的函式,不會破壞。新測試有前置斷言(兩份清單都有題可比)。
- 其餘超出上限只列名的節點:改動只在待決問題與出處報告這一區,我沒有逐篇打開。

### 跟這次刪除無關、順帶看到

治理帳裡這份計劃最後一筆 `spec-gate` 紀錄停在 08:41,列的還是舊測試名;也找不到它的 `expected-signed` 簽核。這份計劃風險高,推送前可能被擋。我沒跑推送閘(它會寫帳),所以未驗。

最高等級:major
