severity: minor

我只讀檔,沒有做實驗,所以沒建臨時目錄,也沒跑刪除指令。

## 逐條裁定 S1–S16

| 條款 | 裁定 | diff 佐證 |
|---|---|---|
| S1 | 已實作 | `CHOICE_KILL_HINTS` 與 `_choice_hint_problems`(缺、多、非空字串三種自檢),`choice_tables` 輸出 `hints`;測試 `t_choice_kill_hints_table` 含空白字串那列 |
| S2 | 已實作 | `_choice_hint_lines`、`_choice_boundary_hint` 照左右位置與型別範圍算;預期值表 S2 十二列在 `t_choice_kill_hint_line` 全有對應(含 `100 > total`、`1__000L`、全形 `７`、`count < 5`、AOR、`(無)`);`_choice_points_lines` 與兩處存活輸出的行順序正確 |
| S3 | 已實作 | `_choice_infect_elig` 涵蓋 ①–⑦;新增列(`flags[i]`、`break`/`continue`、節點跨行、`-1 < n`)在 `t_choice_infect_eligible` 與 `t_choice_infect_node_multiline` 有測試;「全部 SBR 只叫一次 guard kill」有對照 |
| S4 | 已實作 | `_InfectPrep._read` 與 `_call`;`X junk`、9MB、檔不見、紅的對不到、拿掉紅的重跑一次都在 `t_choice_infect_classify` |
| S5 | 已實作 | `_apply`、`_solo`、`_compile_why`;「嫌疑太多」走 `suspects(cap=None)` 加 `> _CHOICE_COMPILE_SOLO_MAX` 判斷,有 `t_choice_infect_compile_drop` 與 `t_choice_infect_too_many_suspects`;錯誤報在觀測式以外行的案例也有 |
| S6 | 已實作 | `_batch_gate`、`_call_gate`、`cap()`、`_compile_why`;`t_choice_infect_window` 與 `t_choice_infect_apply_out_of_time` 涵蓋 550 秒冷編譯與被砍的兩種路徑 |
| S7 | 已實作 | `_choice_infect_line`、`_CHOICE_INFECT_SHOW`、`_CHOICE_INFECT_L4*`;`cmd=False` 判讀材料不接第 4 層句也不帶指令;新列(new_sha 不同、`_CHOICE_TESTS_UNKNOWN`、`--redo`、依覆蓋判不過期)各有測試 |
| S8 | 已實作 | `no_infect` 與 `LUMOS_SKIP_CHOICE_INFECT`,run 記 `infect off`;`t_choice_infect_off` |
| S9 | 已實作 | `_choice_kill_infect`、`infect()` 的 try/except、`_infect_head_moved`、`_infect_guard` 的訊號處理、`_KillPrepAbort` 記還原失敗;`t_choice_infect_halt` 六列都有 |
| S10 | ⚠ 人工驗收,見下 | 本機可驗部分(`_choice_infect_expr` 字串形狀)有 `t_choice_infect_expr_contract` 與 `t_kotlin_str_lit_formfeed`;觀測式文字與 spec 逐字一致 |
| S11 | 已實作 | `_batches` 依 `tests` 集合分批;`t_choice_infect_attribution` |
| S12 | 已實作 | `_choice_ledger_aux`、`_CHOICE_INFECT_TYPES`、`_gov_choice_count_infect`、`_gov_choice_count_killed`、`_render_gov_choice_infect`、`_GOV_FIELD_TYPES`、`_gov_row` 白名單、關門事件分類表;`t_choice_infect_ledger` |
| S13 | 已實作 | `_choice_node_info` 用字元位移;`t_choice_infect_node_chars` |
| S14 | 已實作 | `source=_CHOICE_KILL_GATE`、`redirect_stdout`、`prep_only`;`t_choice_infect_guard_call` 驗殺傷力帳位元組不變 |
| S15 | 已實作 | `_present`、`mstate["unsure"]` 檢查、`fail(later, "跟其他觀測重疊")`;`t_choice_infect_instrument_check` 與 `t_choice_infect_crlf_apply`(CRLF 列) |
| S16 | 已實作 | `_choice_infect_tests`;`t_choice_infect_tests_pick` |

這輪 spec 改動與修補一致:
- 「節點跨行」與「嫌疑太多」都在 `_CHOICE_INFECT_WHY`,分別歸「資格」與「時間與環境」,和 spec 的原因表一致。
- 判讀材料只寫事實,不接第 4 層句、不帶指令,與 spec 〈範圍〉3 一致。
- 預期值表新增 12 列都有實作與測試,沒有找到漏的。

## 縮水

## X1 觀測那次 guard kill 沒傳 `on_row`
severity: minor
blocking: 否
引句:「`on_row` 收到的錯誤列(平台不在設定、隔離樹建不起來、執行目錄算不出)讓那個平台組的存活記 `unobserved`(平台組沒進準備)」
另一句:「`cmd_guard_kill(self.env, …, recipes_override=配方, source=_CHOICE_KILL_GATE, on_row=<收錯誤列>, prep=_InfectPrep(...), prep_only=True)`」

`_infect_guard` 沒傳 `on_row`,程式註解說明由 `_infect_run` 結尾補記涵蓋。結果等價:S14「隔離樹建不起來 → 平台組沒進準備」的測試過得去。但呼叫形狀與 spec 逐字不同,spec 沒授權省略。

## 未實作

無。

## 多做

## X2 原樹對照組編譯紅記「平台組沒進準備」
severity: minor
blocking: 否

`_InfectPrep._run` 在原樹對照組紅時(`got[0] != 0`)記「平台組沒進準備」。spec 把這個原因只定義為「`on_row` 錯誤列加沒回報補記」。這條路也沒有對應的預期值列或測試。後果:這種情況算進「時間與環境」類,不計入 RETIRE-IF 分母,方向合理,但需要 spec 補一句。

## X3 `_kill_target` 擋下記「觀測式沒套上」
severity: minor
blocking: 否

`_run` 裡 `_kill_target` 回 None 時,直接記 `unobserved(觀測式沒套上)`。spec 只把「觀測式沒套上」定義為合併呼叫前重讀目標檔發現缺編號字樣。這是防禦性行為,沒有測試。

## ⚠ 交編排者

1. **S10 人工驗收沒有紀錄。** diff 裡找不到實驗專案六支測試的重跑紀錄(Verification 筆記),只有條款與註解說「要附」。spec 標了 `[manual:]`,收尾前要補。我這輪判不了,也無法在對話裡驗證。
2. **「⑤ 非局部離開」排在「④ 運算元」前面。** spec 條列順序是 ④ 在前。例如 `x ?: return foo()` 在 spec 順序下會記「運算元不是單純…」,程式記「原版會非局部離開」。兩者都是 `unobserved` 且都屬「資格」類,只是原因字串不同,spec 沒規定誰先,所以我沒列成縮水。
3. **`_choice_hint_lines` 把建議輸入接在同一行(`;建議輸入:…`)。** spec 寫「怎麼殺掉它…與建議邊界值那幾行」,但 `_cks_after` 又說只略過三種行。程式的做法與後者一致,我判為符合,但 spec 措辭有歧義。

縮水+未實作共 1 條;最嚴重等級 minor;blocking 共 0 條
