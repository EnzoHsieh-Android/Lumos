severity: clean

零 finding。以下是已驗與未驗範圍。

## 三問的回答

**①原問題(xd1 重跑規則太寬、xd2 每行重算守衛測試排序)的修復效果:已驗修後版本成立。**
- claim:帶 `killing_module` 的殺掉列,只有在殺掉它的測試仍是這一行現在的守衛測試時,才因「模組不在清單」而重跑。
- 判準出處:`r2-repair.patch` 裡 `_choice_kill_pick` 的 docstring,以及計劃〈選擇點端〉舊帳。
- case_source:作者的配對案例,我另外對照程式讀過。
- 修後版本(a1a067d68)的命令與結果:
  - `TMPDIR=<臨時>/tt env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_choice_kill_module_ledger`
  - 結果:`92 passed, 0 failed`。
  - 匯出時一開始漏了 `skills/` 與 `configs/`,測試因缺檔紅了 51 條。補匯出後轉綠。
- 修前版本:沒另外匯出實跑。修前的行為是只看模組、不看 `killing_test`,這點只從 diff 的減號行讀到。所以「修前確實重跑」這一半是未判定。

**②修補處的正常、錯誤與相鄰呼叫路徑:成立,我走了以下案例。**
- 帳上 `killing_test` 的格式:
  - 一般那筆 choice-kill 寫的是 `_choice_test_key(k["plat"], k["name"])`。
  - 人裁 situation-rule 寫的是 `_choice_test_key(ctx.plat, _kill_method_name(...))`。
  - 兩者都是 `<平台>:<名>`,跟 `tests_of` 回的 `_choice_test_key(*tk)` 同一個形狀。
- 舊格式(沒有平台前綴的名字):這種舊列沒有 `killing_module`,不會走進新條件,仍照舊視為已處置。
- 只給 `mods_of` 或只給 `tests_of`:`gone` 要兩個都不是 None 才算,所以照舊視為已處置。測試也有一條專驗這個。
- `killing_test` 不是字串:`_choice_disposition` 裡 `in bound` 比對 set 時已經先丟例外,所以修補沒有新增這條路徑。帳的欄位型別表也把 `killing_test` 定為 `(str,)`。
- 快取以檔為鍵:`guard["tests"]` 在 `_choice_gkeys` 之後沒有再被改(grep 沒找到對 `guard["tests"]` 或 `guard["live"]` 的賦值或增刪)。快取不會中途過期。
- `_choice_kill_group_say` 改叫 `_choice_line_tks_of(guard)`:輸出內容沒變,只是各自另建一份快取。
- `_choice_gkeys` 拿掉 `_MODULE_CMDS_WARNED` 的備份還原:
  - `_stderr_is_real()` 是 `sys.stderr is sys.__stderr__`,而 `_module_cmds_warn` 只在它為真時才記。
  - 在 `redirect_stderr` 底下本來就不會記,所以那段還原是多餘的,拿掉沒有副作用。
- 一個已知的取捨(不算 finding):殺掉它的測試只剩已完成計劃綁著時,「判反了」的出口就沒有了。這是作者在計劃裡明寫、並以測試固定下來的選擇。

**③新發現的同一案例在修前、修後:沒有新發現,不適用。**

## 變異實驗(只在匯出的複本上做,各自改壞一次再跑 `t_choice_kill_module_ledger`)

| 改壞方式 | 結果 |
|---|---|
| 拿掉 `killing_test in tests_of(x)` 那個條件 | 4 條紅 |
| `in` 改成 `not in` | 11 條紅 |
| 快取拿掉(每行重算排序) | 2 條紅 |

三個改壞都被抓到,測試判準獨立。

**未驗範圍:**
- `_module_cmds_error_why` 少接標籤的變異沒跑,該改壞是否會紅未判定。
- 三個呼叫端(殺傷力驗證錯誤列、人裁拒絕、選擇點開跑前擋下)的錯誤句,我只讀過程式,沒實跑。
- 修前版本沒匯出實跑,所以沒有修前/修後的並排結果。
- `governance/residual-index.json`、LUMOS-IMPACT 固定席節點:派工詞說鏡頭計算超時、沒附節點,我沒另外算。

**清理:** 我的臨時目錄 `/tmp/lumos-seat-work/code-選擇點與人裁依模組換指令/正確性-sonnet` 已照字面指令刪除。
