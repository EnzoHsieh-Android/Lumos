severity: clean

我對照了 `r4-intake.md` 的 repair 與 preserve 案例,把 `scripts/lumos` 裡指定的函式讀完,再用拋棄式 repo 與派工單實跑了邊界輸入。沒找到 major 以上的問題,下面是只有 minor 都不到、不算 finding 的觀察,不列為條目。

**G4:`_sc_changed_files` 改切法**
- 檔名含 TAB 的 `scripts/hooks/a<TAB>b.py` 解析成完整路徑,不再被丟掉。
- 改名列(`0\t0\t\0舊\0新`)、含換行的檔名都解析正確。
- 二進位列:`binary = not (la.isdigit() and ld.isdigit())` 這行沒動,`-\t-` 的判法不受 `split("\t", 2)` 影響。
- 另一個呼叫端(選擇點)不受影響,`-k choice_points` 為 17 passed、0 failed。

**G1:`ensure_ascii` 改動**
- `--json` 與 `--ledger` 都用 `json.dumps` 預設 `ensure_ascii`。
- 派工單裡的孤立代理字元、U+2028、控制字元,放在字串、陣列、物件鍵或值裡:三條路都不崩,帳檔一行一筆。
- 文字輸出經 `_seat_check_line`,孤立代理字元、U+2028 都顯示成看得見的 `\uXXXX`。
- 帳檔讀回來的值與原值相等。
- 沒有下游讀 seat-check 的 JSON 或帳。我 grep 了 `scripts/lumos`、`skills/`、`Systems/`、`ARCHITECTURE.md`:只有說明文字提到,沒有程式依賴非 ASCII 原字。
- 資料狀態五問:
  - 新舊互讀:舊帳是原字、新帳是 `\uXXXX`,`json.loads` 兩種都讀得回,沒有讀端會壞。
  - 寫一半、衍生資料、時間、不可逆:這次改動沒有帶進新風險,帳是 append 逐行寫,沒有衍生檔。
- 副作用:中文引句在帳與 `--json` 裡全成 `\uXXXX`,直接 `grep` 中文會找不到,可讀性變差。這是已知取捨,不影響正確性。

**G2、G5:roster**
- `_roster_dispatch_entries` 的新規則:頂層有 auditor 而 seats 為空陣列、null 或不是陣列時,整份算一席。我逐案跟主線 a6074273 比對,結果一致。
- 唯一差異是「頂層有 auditor 且 seats 為非空陣列」時 seats 優先,主線則是 auditor 優先。這是 docstring 與計劃明寫的決定,不算回歸。
- 沒有 auditor 的扁平派工單照舊跳過。
- 印席名的四行都已經過 `_kill_esc`。

**G3:`_sc_judge`**
- 錨點清單的 `anchors` 是數字或布林時,`TypeError` 被接住,當成讀不到。
- 字串型 `anchors` 會被逐字元迭代,沒有實際危害。

**跑的測試**
- `-k seat_check`:223 passed、0 failed。
- `-k roster_flat`:14 passed、0 failed。
- `-k small_change_skips`:17 passed、0 failed。
- `-k choice_points`:最後那份輸出只印出「17 passed, 0 failed」。我沒有確認這行屬於 choice_points 還是 small_change_skips,但前面獨立跑的 small_change_skips 已經是 17 passed。

暫存目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r4-正確性-sonnet` 已用字面絕對路徑刪除,沒有留下背景程序。

最嚴重 severity:clean;blocking 共 0 條
