severity: minor

我逐檔看了這份 diff 的程式、測試、筆記、手冊和放行檔,重點放在 `r4-repair-review.patch` 這輪修補。兩個點名問題的結論都是沒有洞。

**seat-check 的輸出路徑:已看,無洞**
- 文字寫出全部走 `_seat_check_line`,整行先過 `_kill_esc`。這包括 stdout 的摘要、unreported、out_of_scope、讀不到的材料,以及 stderr 的兩種「擋下」訊息和 ledger 寫不進去的訊息。
- `--json` 和 `--ledger` 改用 `json.dumps` 預設的 ensure_ascii,所以 ESC、C1 控制字元、U+2028 和孤立代理字元在巢狀值裡都變成 `\uXXXX`。
- `cmd_seat_check` 裡剩下的裸 `print` 只有兩句固定字串,沒有外來字串。
- `--seat` 的值只會經過 `_SeatPickError` 的訊息出去,而那條已走整行跳脫。
- 材料路徑的相對退回(派工單所在目錄)是舊有的讀檔面,輸出只含報告裡的引句,材料內容不會洩漏。

**`_sc_changed_files` 改成 `split("\t", 2)`:已看,無洞**
- 路徑含 TAB 時,舊寫法會讓切出來的欄位超過三個,走到 `else: continue`,那支檔就從裁判檔判斷裡消失。新寫法把第三欄以後整段當路徑,這個洞補上了。
- 改名項(第三欄空、下兩個 NUL 欄位是舊路徑和新路徑)的分支沒變。
- `_sc_judge` 同時看新舊路徑,`_vendored_has_names` 的預濾也是比 `_posix_norm` 後的名字。
- 「這次才新增且原封不動」的豁免要求終點原封不動而且起點沒有這支檔。自訂的 `scripts/hooks/` 檔不是工具檔名,照舊被點名,所以一般操作走不過去。

**其他面都已看,無**
- 提示注入:席名、材料、引句進輸出前都經跳脫。`lint-waive --diff` 的值先過 `_lens_range_ok`,`_lens_full_sha` 用 `--end-of-options`,git 不會把它當旗標。
- 讀寫越界與執行:`_range_start_sha` 只回完整 sha 或固定的空樹常數,沒有 shell 插值。新增的 `--diff` 和 `--seat` 不寫 repo 外。這份 diff 沒有安裝腳本、下載網址或密鑰、信箱的改動。
- `@Config` 跳過候選的改動只是正規式切分,沒有安全面。已知漏報和多報在計劃的〈天花板〉裡有記,屬產品行為。
- 環境變數:`_sc_judge` 和 `_vendored_skip` 沒有新增 `LUMOS_SKIP_*` 或 `PYTHONPATH` 的讀取。

## S1 roster 印出時有幾處外來字串沒跳脫
severity: minor
blocking: 否
攻擊路徑:推論,四件填不齊。
- 誰:替審查迴圈建卷證的使用者本人或 AI。
- 從哪:`lumos loop status --roster`。
- 送什麼:檔名帶控制字元的 `rN-dispatch*.json`,或帳本裡帶控制字元的編排者欄位。
- 拿到什麼:`_roster_dispatch_entries` 的「派工快照 {f.name} 壞掉」提醒,以及 `_roster_observe` 的「編排者不一致」行,會把這些字元原樣印到終端。
- 評估:席名的三個出口這輪已補 `_kill_esc`,漏的是檔名和編排者欄位。這兩個值都是使用者本機自己的檔名或自己寫的帳,不是外來可控文字,所以不到③那種一步繞過守衛。

引句:「print(f"[roster] 提醒:派工快照 {f.name} 壞掉或格式不對,跳過不算")」

最嚴重 severity:minor;blocking 共 0 條

座位暫存目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r4-資安-sonnet/` 一開始就不存在,我沒有建立任何暫存,也就沒有東西要刪。
