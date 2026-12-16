severity: major

## 架構對齊席報告(第 3 輪,架構對齊-sonnet)

這份 diff 在結構上大致照鄰居的做法。我只找到一處引入了第二種做法。

### F1 規格閘的「是不是新計劃」自己再算一份,沒用專案裡那支共用的判斷
severity: major
blocking: no
引句:「day = _plan_effective_day(rr, _plan_sources_prel(env, rr, rel), n.fields.get("created") if n is not None else None)」
依據: repro: 在沒有 git 歷史、沒有 created 的計劃上,設 `LUMOS_SPEC_ORIGIN_SINCE=2999-01-01`,把 `_so_gate_line` 的判斷式與 `_plan_sources_is_new` 各算一次(用 `python3.14 -I` 在實驗目錄內載入 `scripts/lumos` 呼叫)
```
[lumos] 〈需求原話〉生效日被環境變數覆寫為 2999-01-01(LUMOS_SPEC_ORIGIN_SINCE;原本是 2026-12-16)
day None
so_gate 會印提醒: True
is_new: False
```
- 對照的鄰居:`_plan_sources_is_new(env, rr, rel, head=None, since=None)`(`scripts/lumos:15983`)。它的說明寫著「★「是不是新計劃」只有這一份★」,而且有 `since=` 參數,就是給不同生效日的功能借用。
  - `scripts/lumos:16273` 和 `scripts/lumos:16325` 的範圍覆蓋用 `since=_scope_cover_since()`。
  - 計劃依據來源也呼叫同一支(`scripts/lumos:16352`、`scripts/lumos:18662`)。
- 新碼 `_so_gate_line`(`scripts/lumos:20214` 附近)沒有借用,而是自己抄了一次「取 created、呼叫 `_plan_effective_day`、比生效日」。
- 兩邊在讀不出日期時的規則不同:
  - 共用版把 None 當成今天,再比生效日。
  - 新碼把 None 直接當成「在生效日之後」。
  - 同一份計劃,生效日設在未來時,共用版判舊計劃、不提醒,新碼照樣印提醒。
- 共用版在 `created` 已不早於生效日時會跳過 git 查詢,新碼每次都查。
- 現在生效日是 2026-12-16、今天也是 12-16,兩邊的結果碰巧一樣。要等日期往後走,或有人設環境變數,才會分岔。
- 測試 S16 只測了「設成 9999-12-31 時不印」,而那個案例是有 `created` 的,走不到 None 這一條分支。
- 歸因:有證據的原有漏查。這幾行在 `r2-repair.patch` 裡只出現在沒被改動的上下文。
- 建議改法:`_plan_sources_is_new(env, rr, rel, since=_so_since())`。

⚠ 另一處我判為合理,不列發現:`_SO_WIDE` 自己做全形轉半形。鄰居用 `unicodedata.normalize("NFKC")`(`scripts/lumos:10299`、`scripts/lumos:14007`)。但 NFKC 會改變字串長度,而 `_SoText.span` 靠位置對齊,所以它的註解寫了「一對一,位置不變」。這是有理由的另一套做法。

## 三問

1. **分層與依賴方向:一致。**
   - 新碼放在 `_spec_gate_push_check` 後、`cmd_spec_trace` 前,和範圍覆蓋、上層欄那批「附帶資訊」放同一區。
   - 規格閘只多呼叫 `_so_gate_line`,spec-trace 只多呼叫 `_so_trace_origin` 與 `_so_trace_tail`。
   - 這兩處都用 try/except 包住,不改回傳碼,寫法同 `_spec_trace_parents`(`scripts/lumos:20284` 附近)。
   - 條款、表格、分節都借用既有函式:`_clause_rows_noindex`、`_h2_section_lines`、`_expected_table_lines`、`_expected_split_cells`、`_plan_sources_uncomment`、`_plan_src_day_ok`。
   - 讀檔借用 `_retro_read_bytes`、`_nodehome_cat_blobs_capped`、`_TG_MAX_*`。
   - C# 函式用全庫的 `TEST_METHOD_RE` 與 `_cs_test_attr_pattern`。
   - Kotlin 函式用 `_tg_functions`。
   - 自寫 `_so_cs_functions` 有理由:`_tg_kind` 與 `_tg_functions(text, java)` 只管 Kotlin 與 Java(`scripts/lumos:66280`、`scripts/lumos:66448`),C# 沒有現成的函式切分。
   - 寫回計劃借用 `_vault_write_lock`、`_situation_rule_read`、`_situation_rule_write`,沒有另寫原子寫入,錯誤回傳也照 `(原因, 動了沒)` 轉成 rc 1 或 2。
   - 指令登記的三處都有:`HELP_WHEN`、argparse(`sor_` 前綴,避開 signoff 已用的 `so_ref`)、分派段。INDEX 與指令參考也已補上。
2. **命名與錯誤處理:一致。**
   - 找不到節點的訊息逐字同 `cmd_spec_trace`(`scripts/lumos:20252`)。
   - 拒絕與錯誤走 stderr,用 `擋下:` 開頭、回 2;人讀版、`--json` 與成功訊息走 stdout。
   - JSON 用 `ensure_ascii=False`,`json` 是模組層 import(`scripts/lumos:80766`)。鄰居有些函式內再 import 一次,這不算不一致。
   - 終端消毒借用 `_scope_show`,也就是 `_kill_esc(hidden=True, wide=True)`。
   - 環境變數覆寫生效日的 `_so_since`,寫法同 `_plan_sources_since`,覆寫時往 stderr 講一次。
   - 小處:鎖拿不到時(`RuntimeError`)`_so_answer` 沒接。`cmd_situation_rule` 有接(`scripts/lumos:92725`),但其他十幾個 `_vault_write_lock` 呼叫端也都沒接,鄰居本身不一致。我不列。
3. **第二種做法:有一處,見 F1。**
   - 其餘自寫小工具(`_so_deadline`、`_so_late`、`_so_who_is_ai`、`_so_unescape`)都查過,專案裡沒有同功能的現成版本。
   - 逾時檢查在鄰居是各處內嵌的 `_t.monotonic()`(`scripts/lumos:10624`、`scripts/lumos:48325`),沒有共用函式可借。
   - `_pq_yaml_unescape` 是解 YAML 跳脫,不是程式字串跳脫,不同功能。

跑過什麼:讀完 `r3-pack-甲.patch` 全文(只含 `scripts/lumos`);用 grep 對照鄰居函式與行號;重複定義檢查沒有新增衝突;F1 在實驗目錄用 `python3.14 -I` 載入 `scripts/lumos` 實際呼叫兩條路徑。實驗目錄已用指定的那一行刪除。

不對齊共 1 條,其中 major 1 條

最高等級:major

## 固定席

- `lumos-cli-read.md`:這份改動沒碰 search 的排除邏輯,不受影響。
- `guard-kill.md`:不受影響。
- `pitfalls-code-loop.md`:不受影響。
- `bound-tests-gate.md`:不受影響。新碼只讀測試檔,不跑綁定測試,也不改任何閘的回傳碼。
- `lumos-cli-lifecycle.md`:不受影響。沒碰 re-inject 與 sentinel 區塊。
- `測試假綠形態.md`:不直接影響。`t_spec_origin_` 的測試要自己守住「現場有走到被測分支」。F1 這條分支(日期為 None)目前沒有案例走到。
- `design-loop.md`:不受影響。處置閘的判斷沒動。
- `loop-convergence-recording.md`:不受影響。

整份最高等級:major(F1,blocking: no)
