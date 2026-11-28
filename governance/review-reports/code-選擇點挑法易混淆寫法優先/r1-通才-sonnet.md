severity: minor

審查範圍:`702672534344426f045ffdd0b72e0be3ff3779bc..6aba2f80d`,主程式 `scripts/lumos`、型錄檢查 `configs/ast-grep/kotlin-android/check.py` 與測試 diff 全讀。我沒有在複本裡改壞或跑測試,所以兩條都沒有翻紅重現,標 ⚠ 且最多 minor。

## G1 依覆蓋判的存活免比 new_sha,但五個呼叫端裡有四個不比覆蓋指紋,換挑法後會沿用舊壞法的存活
severity: minor
blocking: 否 這是目前行為尚屬保守方向(多擋不漏擋)的判法不一致,⚠ 未實跑翻紅,只能 minor
引句:「    if v == "survived" and new_sha is not None and last.get("via") != "cov" and last.get("new_sha") != new_sha:」
1. 前提:帳上最新一筆是 `via == "cov"` 的存活,記的是舊壞法 A(分級前挑到的)。分級後這行挑到 B。
2. `_choice_disposition` 的 docstring 說免比 new_sha 的理由是「覆蓋指紋本來就含壞法內容」。
3. `_choice_kill_pick` 確實會比 `cov_sha`(`evs[-1].get("cov_sha") == cs`),不同就重跑,這條路沒問題。
4. 其餘幾個呼叫端沒有比 `cov_sha`:
   - `_choice_ledger_status`(choice-points)
   - `_choice_layer_survivors`
   - `_choice_reach_only`
   - `_choice_push_judge`(推送前閘)
5. 這四處對這種行回「survived」,把 A 的存活當成 B 的存活:
   - 推送閘會歸入「存活」子原因來擋。
   - choice-points 顯示「存活」。
   - 這是 docstring 想擋掉的「帳上判的是另一個壞法」,在 cov 這條路上還在。
6. 方向是多擋、不是漏擋。重跑 choice-kill 就會覆寫,只是擋的理由不精確。
7. docstring 寫「五個呼叫端……四處判法一致」,「五」與「四」數字對不上。
8. 重現思路:在 `t_choice_kill_rerun_rules` 風格的合成資料裡,放一筆 `via:"cov"`、`new_sha:"a"*16` 的存活,行挑到 `"n"*16`,呼叫 `_choice_push_judge`。預期回 `survivors` 非空;若條款本意是「換壞法一律當沒紀錄」,這裡就是缺口。要不要把 cov 也納入比對是規格取捨,請對照計劃 S9 的原文。

## G2 等級值驗證在 check.py 與 lumos 各寫一份
severity: minor
blocking: 否 只是重複驗證、不致錯
引句:「        lv = {c: (tiers.get(c) if type(tiers.get(c)) is int and tiers.get(c) in (1, 2, 3) else 3) for c in cats}」
1. `check.py` 的 `_choice_tier_problems` 已保證 `CHOICE_TIERS` 鍵齊全、值只有 int 1 到 3,否則整張表判壞、`choice_tables` 回 probs 而 lumos 不用這張表。
2. `_choice_pick_iter` 又重做一次同樣的型別與範圍判斷,每個類別呼叫 `tiers.get(c)` 三次。
3. 成本是同一條規則兩處要一起改。以後等級範圍改成 1 到 4,漏改 lumos 那份會讓第 4 級靜默掉到第 3 級,這正是 check.py 自檢想防的靜默落級。
4. 較簡的寫法:通過 `choice_tables` 自檢的表,lumos 端直接信任,只留 `tiers.get(c, 3)`。若要保留防呆,抽成共用小函式。
5. 影響只在維護面。

## 已讀,無 finding
- **分級串接**:
  - 沒傳 `tiers`(None 或空字典)時走原本單次洗牌,行為不變。
  - 每級用同一個種子各自洗牌、依第 1 到第 3 級串接。
  - 上一級的候選全被型別前提、編輯產不出或跳過集合排除時,迴圈會自然往下一級取。
  - `tiers.get(c)` 是 `bool` 時被 `type(...) is int` 擋下,落第 3 級。
- **`_choice_disposition` 的 new_sha 判法**:
  - 只有最新一筆是 survived、非 cov 的才比。
  - 帳上缺 `new_sha` 欄位算不同,即強制重跑一次,與條款〈缺欄位也算不同〉一致,不是「舊帳被當相同」。
  - 殺掉、放行、過期、`no_result` 不比,符合「殺掉與放行不比壞法、只有存活比」。
  - `new_sha=None`(not_unique 行、無 identity)時不比,不會誤判。
- **`_choice_x_new_sha`**:
  - 真實路徑下 `_choice_line_pick` 只在 `identity` 非空時才標 `mutant`,所以 `x["mutant"]["identity"]["new_sha"]` 不會 KeyError。
  - 合成資料需帶 identity,測試已補。
- **`_choice_push_stale_tests`、`_choice_ledger_aux` 等其他讀帳處**:這兩處讀的是 killed 或已帶 `new_sha` 比對的事件,沒有漏掉 survived 的另一條判讀路。
- **`_choice_tier_problems`**:
  - 少鍵、多鍵、`type(v) is not int`(布林 True 擋得掉)、範圍 1 到 3 都有覆蓋。
  - 鍵名取自 `CHOICE_CATEGORIES`。
  - 問題格式與既有 `choice_tables` 回傳的 `(標籤, 原因)` 相同。
- **效能**:自檢與分級串接都是常數級、每次呼叫一次。
- **表態記錄**:`py-*` 五題 na 的宣稱我讀完看不出反證。
- **慣例**:沒有逐字可引的違規。

最嚴重:minor
blocking 條數:0
