severity: clean

這輪修補沒有發現跟既有做法不一致的地方,不對齊共 0 條。我對照的是修後版本 `b41b9308` 的 `scripts/lumos` 和修前版本 `1ba1e1a2`,沒改 repo 任何檔。

## 三問

**1. 分層與依賴方向:一致。**
- `cmd_lint_waive`(`scripts/lumos:54478` 一帶)原本遇到選擇點就直接呼叫 `_lint_waivers_add_many`。現在一律走 `_lint_waivers_add(..., extra=...)`(`scripts/lumos:55823`),再由它呼叫 `_add_many`(`scripts/lumos:55825`)。這是回到既有入口,不是新繞路。
- 「已放行過」的錯誤訊息仍由 `_lint_waivers_add` 統一產生,跟其他呼叫端同一句。
- `extra` 放在 `{**extra, key, …}` 前面,所以 `key`、`rule` 不會被覆蓋。
- `_sd_*` 的呼叫鏈是 `_sd_unpack` → `_sd_handed_in` → `_sd_record` → `_sd_load` / `_sd_scan`,方向沒變。`_sd_unpack` 的呼叫端只有 `_sd_handed_in`(`scripts/lumos:21543`),四元組全部同步改完。
- `_tg_presence_only` 新加的檢查用 `_tg_strip(f["raw"])`,跟同函式後一行的 `_tg_strip(..., keep_strings=True)` 同一入口。

**2. 命名與錯誤處理:一致,舊前綴沒有漏改。**
- 我 grep 了 `b41b9308` 的 `scripts/lumos` 和 `git grep` 整棵樹。`_CHOICE_TRIED_*`、`_choice_tried_*`、`_choice_tool_mark` 只還出現在 `governance/review-reports/` 底下的 r1 卷證和快照裡。那些是歷史紀錄,不算漏改。
- 改名後跟 `_choice_layer_tried`、`_choice_layer_tried_tail`、`_CHOICE_LAYER_*` 同前綴。
- `_choice_layer_tried_errs` 仍回「錯誤句清單,空的是合格」,跟原本及 `_choice_layer_rule_errs` 一樣。
- `_sd_handed_in` 新增的拒收訊息沿用同函式 `bad` 分支的「整份沒收(原本的清單沒有動):」句式。
- `_sd_unpack` 的 `part` 檢查用 `type(part) is int`,跟 `_sd_load` 對 `made` 的寫法一樣。

**3. 第二種做法:沒有引入。**
- `_choice_layer_tried_errs` 把自寫的 `_CHOICE_TRIED_CTRL_RE` 和 `_SECINV_SURROGATE_RE` 兩道,換成同檔既有的 `_path_special_chars`(`scripts/lumos:72556`)。它預設 `surrogate=True`,類別含 Cc、Cf、Zl、Zp、Cs(`scripts/lumos:6115`)。
- 比原本的 `[\x00-\x1f\x7f-\x9f\u2028\u2029]` 寬,多了 Cf 和 Cs,這是刻意的收緊。語意沒有變窄,所以「改用既有 helper」成立,語意也夠用。
- 切段用 `re.sub(r"\s","",x)`,跟同函式後面的 `k = re.sub(r"\s","",t)` 同一寫法。
- `_choice_layer_tried_lines` 拿掉 `[:_CHOICE_TRIED_SHOW]`,收件時已限 300 字,常數一併刪除,沒有留下孤兒常數。
- `_TG_PRESENT_OTHER` 是模組層 `re.compile`,同檔 `_TG_TRY`、`_TG_CATCH`、`_TG_THROW` 也是這樣寫。`_TG_PRESENT_INFIX` 的 `should(?:[A-Z]\w*)?` 擴充沿用原本的 regex 判斷,沒有另起一套。

## 修補三問(架構面)

1. **原問題的修復證據**:r1 點的兩種不一致都已解掉。
   - 前綴不一致:grep 後版本零殘留。
   - 自寫消毒:`_path_special_chars` 已取代 `_CHOICE_TRIED_CTRL_RE` 和 `_SECINV_SURROGATE_RE`(見上面 Q3)。
   - 我沒有跑程式或測試。
2. **修補處相鄰呼叫路徑**:仍跟鄰居一致。
   - `_choice_layer_tried_lines` 的三個呼叫端(`cmd_choice_points`、`_choice_kill_survivor_rows`、`_choice_human_lines`)都已改成新名。
   - `_choice_layer_rule_errs` 也同步改名。
   - `_choice_waive_target` 的 `st["doc"]` 直取是安全的:`scripts/lumos:101901` 回傳的 dict 一定有 `doc` 鍵,`_choice_layer_tool_mark` 同函式也直取 `st["pending"]`。
3. **新發現的不一致在修前是否已存在**:無新發現,不適用。

## 固定席筆記

- 這次沒附固定席節點,沒有可逐條判的筆記。

## ⚠ 交編排者(判不準,不計入 finding)

- `_sd_load` 對 `scans` 的驗證從「類名清單」改成 `{"part","none"}` 物件,不收 r1 版寫出的清單格式。
- 我查過 `main` 的 `scripts/lumos` 沒有 `"scans"`,所以這個格式沒上線過,不需要相容層。
- 這屬於相容性判斷,不是架構一致性,請你確認開發分支有沒有人手上留著 r1 格式的 `.before.json` / `.after.json`。

不對齊共 0 條,其中 major 0 條
總結:最高等級 clean。
