severity: minor

這份 diff 的結構對齊既有做法,沒有跨層直呼,也沒有第二套型錄讀法或第二種等級表放法。不對齊共 3 條,都是 minor,major 為 0。

## 問一:分層與依賴方向
已讀,對齊。
- 等級表 `CHOICE_TIERS` 放在 `configs/ast-grep/kotlin-android/check.py:1396`,緊鄰 `CHOICE_CATEGORIES`(`check.py:1393`)。
- 它由 `choice_tables` 放進回傳的表(`check.py:1499`,跟 `"categories"` 同一處)。
- `scripts/lumos` 照舊只經 `_choice_tables`(`scripts/lumos:78814`)呼叫 `mod.choice_tables(text)` 取得等級表,再從 `tables` 傳進 `_choice_pick`。
- 型錄 Markdown 只多一段說明散文,「表格不加等級欄」。lumos 沒有直接讀型錄去解析等級。
- `_choice_pick_iter` 和 `_choice_pick` 都用選用 keyword 參數 `tiers=None` 往下傳,跟既有的 `skip=None`、`ctx=None` 一致。
- `_choice_disposition` 的新參數 `new_sha=None` 是 keyword 選用,既有三個位置參數不動,舊呼叫端(`scripts/test_lumos.py:144673`、`145298`)不用改。
- 五個呼叫端的取法:
  - choice-points 走 `_choice_ledger_status` 既有的 `new_sha_of` 字典(`scripts/lumos:79571`)。
  - choice-kill、存活清單、`--reach-only`、推送閘四處走新 helper `_choice_x_new_sha`(`scripts/lumos:80087`、`81418`、`82203`、`82411`)。
  - 這兩條路徑在 A2 另論。

## 問二:命名與錯誤處理
- `_choice_tier_problems` 的命名和位置跟 `_choice_retired_problems`(`check.py:1570`)同族,放在 `choice_tables` 之後。
- 回報形狀是 `(tag, 原因)` 二元組,tag 用 `f"<{CHOICE_TITLE}>"`,跟 `_choice_rules_match` 一致。
- 有問題時由 `choice_tables` 的 `probs` 回傳,lumos 的 `_choice_tables` 整張表判壞(`scripts/lumos:78814` 的 `if probs`),跟「列的類別不在詞表內」同一處理方式。
- 測試用 monkeypatch 模組常數 `kp.CHOICE_TIERS`,既有測試有先例(`scripts/test_lumos.py:132338` 的 `kp._API_MIN_NAMES`)。

## A1 lumos 端對壞等級值另寫一套「降到第 3 級」的處理
severity: minor
blocking: 否(結構對,只是同一個錯誤在兩層有兩種處置,不致錯)
引句:「lv = {c: (tiers.get(c) if type(tiers.get(c)) is int and tiers.get(c) in (1, 2, 3) else 3) for c in cats}」
1. `check.py` 的 `_choice_tier_problems`(`check.py:1529` 起)規定等級值壞了就整張表判壞,lumos 根本不會拿到壞值。
2. `_choice_pick_iter` 又自己驗一次,壞值靜默當第 3 級。邊界檢查在兩層各寫一份,處置還不同:一個擋、一個降級。
3. 專案既有做法是自檢層把關、挑法層信任表。例如 `_choice_excluded` 和 `row["candidates"]` 都不重驗,`_choice_row` 的類別/錨點/型別前提也只在 `check.py:1438` 驗一次。
4. 這是防呆而且不可達,風險低,所以只列 minor。要對齊就刪掉這層驗證,直接 `tiers.get(c, 3)`;或在註解寫明它只為「測試直接傳 tiers」而存在。

## A2 「這一行挑到的 new_sha」有兩種取法並存
severity: minor
blocking: 否
引句:「return x["mutant"]["identity"]["new_sha"] if x["status"] == "mutant" else None」
1. 新 helper `_choice_x_new_sha`(`scripts/lumos:79811`)用 `x["status"] == "mutant"` 判斷,而且不防 identity 為 None。
2. 鄰居的取法是 `x["mutant"] is not None and x["mutant"].get("identity")`,見 `scripts/lumos:79691` 的 `nsha`,以及 `_choice_layer_survivors` 在 `scripts/lumos:81418` 先判 `x["mutant"].get("identity")`。
3. 同一個值現在有兩種防呆條件,choice-points 走字典、其餘四處走 helper。
4. 目前 `status == "mutant"` 時 identity 必有值(不唯一的行 status 是 `not_unique`),所以不會錯。
5. 要對齊的話,`79691` 的 `nsha` 也改成用這個 helper,或兩處用同一個條件。

## A3 取表鍵的寫法與 docstring 沒跟上
severity: minor
blocking: 否
引句:「tiers=tables.get("tiers"))」
1. 旁邊的 `tables["categories"]`(同一行)用方括號直取,新鍵 `tiers` 用 `.get`,為的是相容舊規則包或測試表沒有這個鍵,見 `scripts/test_lumos.py:149365` 的 `t_choice_pick_no_tiers_unchanged`。這個容錯有意圖,但 `_choice_tables` 的 docstring(`scripts/lumos:78814`)仍寫回傳表是 `{"choice", "arid", "categories"}`,沒列 `tiers`。
2. 這個 docstring 在 diff 外,本材料沒有它的引句,所以掛在這行。
3. 鄰居慣例是回傳鍵清單寫在 docstring。要對齊就補上 `tiers`,並註明它可缺、缺就是不分級。

不對齊共 3 條,其中 major 0 條

最嚴重:minor
blocking 條數:0
