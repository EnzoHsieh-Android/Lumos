severity: clean

我沒找到會讓沒規整或超長的條款號走到 `int(c[1:])` 的路徑,所以這一包沒有 finding(字母 C 沒編號)。

## 追溯:三處排序的條款號從哪來

三處的條款號都由 `clause_bindings` 產生,在那裡做 `int(...)` 再寫成 `f"S{cid}"`。超過 4300 位時,`clause_bindings` 自己就丟 `ValueError`,走不到下游排序。

- **`_scope_cover`**:
  - 呼叫端只有 `_spec_gate_scope_part` 與 `_spec_gate_push_scope`,rows 都來自 `_scope_rows`,也就是 `_clause_rows_noindex`。
  - 超長時 `_scope_rows` 接住例外回 `([], "ValueError")`,下游不會拿到 rows。
  - 只有測試會自己傳 rows,產品碼沒有這條路。
- **`_spec_trace_scope`**:rows 同樣來自 `_clause_rows_noindex`,外層另有 `except Exception`。
- **`_choice_scope_hint`**:
  - `sc` 來自 `_choice_plan_view` 的 `scope` 鍵,而 view 的條款列也是 `clause_bindings` 產的。
  - 路一用的 `cid` 是帳上的 `"S"+…`,先經 `cid not in v["clauses"]` 過濾,沒規整的條款號進不了 `int(c[1:])`。
  - 超長時 `ctx.view` 丟例外,由 `_choice_scope_fill` 的 `except Exception` 接住。

## 實跑(Python 3.14,直接呼叫函式)

| 輸入 | 結果 |
|---|---|
| 4300 位 `9` | `S99…9`,`_scope_cover` 與 `_spec_trace_scope` 都正常 |
| 4301 位 | `_scope_rows` 回 `ValueError`;`_spec_trace_scope` 回原因字串;`_choice_plan_view` 丟 `ValueError`(由 fill 接住) |
| 前導 0 湊成 5001 位 | 同上 |
| 4300 個 0 加 7 | 同上 |
| 一條 `S1` 加一條 4401 位 | 同上 |
| 全形 `S９`、阿拉伯數字 `S٣` | 規整成 `S9`、`S3`,排序正常 |

## 四處不帶 traceback

- **規格閘**:`t_spec_gate_scope_huge_clause_no` 實跑 4 項全過。印「判不了範圍覆蓋(讀條款丟 ValueError)」,rc 1,沒有 traceback。
- **推送前**:`_spec_gate_push_scope` 回「讀條款丟 ValueError,判不了範圍覆蓋」並擋下,不丟例外。
- **spec-trace**:
  - 4301 位的 CLI 仍有 traceback(rc 1,人讀版與 `--json` 都一樣),這是 r6 已代裁不擴的 `cmd_spec_trace` 開頭轉整數那一處,不報。
  - 範圍欄函式本身不崩。4300 位時 CLI 正常,rc 0。
- **選擇點**:範圍提示由 `_choice_scope_fill` 整段接住。

## 配對案例驗收(r7-intake.md)

- **G1 repair**:拿掉 `_clause_id_key`、三處改回 `int(c[1:])`,上面的實跑證明規整與超長處理成立。排序的翻紅釘在 `t_spec_gate_scope_huge_clause_no`:S10、S7、S9 必須排成 S7、S9、S10,它與 spec-trace 範圍欄那條斷言能擋掉改回字串排序。我自己沒做變異,依據是編排者在複本的變異紀錄。
- **G1 preserve**:超長條款號時規格閘印「判不了」、推送前擋下,行為與 r6 相同,測試通過。

圖譜鏡頭只有固定席節點,沒有對應殘留。這份改動沒碰節點宣稱的行為或合約,各節點牽連的是 `scripts/lumos` 與 `scripts/test_lumos.py` 這兩支檔,範圍回指新增的是獨立函式。殘留項的鏡頭計算超時、沒有內容可答,所以我沒回答殘留問答那一條。臨時目錄已刪。

最嚴重 severity:clean;blocking 共 0 條
