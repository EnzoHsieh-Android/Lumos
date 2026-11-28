severity: clean

## 資源席(R)報告

我沒建實驗複本,所以沒有要刪的目錄。我讀了 r1-snapshot.patch 全文,也在 `/Users/enzo/harness/lumos-t69` 對照了呼叫端。我只跑了一個單獨的計時,沒跑任何測試。

**表態記錄的檢驗**
- 「py-hotpath na:不是熱路徑」這句不精確。`_choice_pick_iter` 是每一個改到的行各跑一次,大檔有上千行。不過分級改動的額外成本小到可以忽略(見 R1 到 R3),結論不影響。
- 其餘幾題(事件迴圈、並行、外呼、記憶體)和這次改動無關,我沒有反駁。

**R1 分級串接與每級打亂的計算量:已讀,無 finding**
- 位置:`scripts/lumos:79358` 的 `_choice_pick_iter`。
- 每行最多多建 3 個 `random.Random(seed)`(每級一個),外加一個 `lv` 小字典。類別最多 7 個。
- 我實測 `Random(seed).shuffle` 的單次成本約 7.6µs(`python3.14`,10 萬次共 0.77 秒)。大檔上千行、每行 3 次也只是毫秒級。
- 候選產生與 `_choice_identity` 的次數沒變,產出的壞法集合和舊挑法相同,只是順序不同。所以每行打亂以外的工作量沒增加。
- 全部候選都被跳過時,產生器在 `_choice_line_pick` 裡會被完整走兩遍。舊程式本來就這樣,這次沒有惡化。

**R2 型錄讀取與等級自檢是否每次重算:已讀,無 finding**
- `_choice_tier_problems` 只比對 7 個鍵,放在 `choice_tables` 內(check.py 新增的 `choice_tables` 呼叫處)。
- 每個指令或推送前那一道各讀一次型錄,`_choice_tables()` 在 `scripts/lumos:78813` 起,呼叫點只有 5 處且各自在不同指令入口。沒有逐行或逐檔重算。
- 多出來的 `dict(CHOICE_TIERS)` 只有 7 個元素。

**R3 new_sha 比對在推送前熱路徑多讀帳:已讀,無 finding**
- `_choice_disposition(evs, waived, bound, new_sha=…)` 只比對已在記憶體裡的 `evs[-1]`,沒有新增讀帳或索引建立。帳的索引 `idx` 仍然每個指令只建一次。
- `_choice_x_new_sha` 是常數時間的字典取值。五個呼叫端的成本都是每行 O(1)。
- 取值的安全性:status 是 `mutant` 時,`identity` 一定非 None,因為 `_choice_line_pick` 只在 `mut["identity"]` 為真時才標 `mutant`。`not_unique` 和其他狀態回 None,不會 KeyError 或 TypeError。
- `_choice_ledger_status` 裡的 `(new_sha_of or {}).get(k)` 在每個鍵上會重建一個空字典,只在 `new_sha_of` 為空時發生,是 O(1),可忽略。

**R4 記憶體(候選清單複製):已讀,無 finding**
- 新增的 `order`、`grp`、`lv` 都是每行、每次呼叫的區域小清單,不長存。
- `ent["more"] = pick` 的閉包會持有該行的 `live` 節點清單。這是舊行為,新增的 `tiers=tables.get("tiers")` 只是共用同一個字典的參照,沒有複製。

**測試**
- 我掃了新增的測試,沒有大迴圈或暴力列舉種子。S2 等案例是 10 個行指紋乘固定幾個輸入,假命中不呼叫 ast-grep,成本很小。

最嚴重:clean
blocking 條數:0
