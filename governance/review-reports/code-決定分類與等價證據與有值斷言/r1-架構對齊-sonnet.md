severity: major

## 逐條不對齊

### F1 第二套控制字元判定
severity: major
blocking: 是
引句:「_CHOICE_TRIED_CTRL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")」
file: `scripts/lumos:6115`(`_PATH_SPECIAL_CATS`)與 `scripts/lumos:72538`(`_path_special_chars`)
依據: file: `scripts/lumos:102793`(`_choice_layer_str_errs`)

- 同檔已有控制字元的共用判法:`_PATH_SPECIAL_CATS`(Cc、Cf、Zl、Zp、Cs)和 `_path_special_chars`(`scripts/lumos:72538`)。
  - 顯示端另有 `_kill_esc`(`scripts/lumos:33069`)和 `_out_clean`(`scripts/lumos:27461`),也走同一組類別。
- 新碼 `_choice_tried_errs` 自寫一條字元區間 regex,範圍和共用那組不一樣。
  - 它收了 `\x7f-\x9f`、U+2028、U+2029。
  - 它漏了 Cf 類:雙向覆寫 U+202E、零寬字元、BOM。這些在共用判法裡是要擋的。
- 同一份判讀答案裡,`before`、`after`、`question`、`reason` 這幾欄走 `_choice_layer_str_errs`,只擋替身字元,不擋控制字元。`tried` 單獨多擋一套,而且標準不同。
- 之後接手的人要在 `_PATH_SPECIAL_CATS`、`_kill_esc` 和這條 regex 三套之間猜哪套算數。
- 這正是派工詞點名的「自創消毒控制字元 regex,而同檔已有 helper」。

### F2 放行路徑多了一份「加一筆放行」的手寫版
severity: minor
blocking: 否
引句:「added, err = _lint_waivers_add_many(repo_root, [{"key": key, "rule": (rule or "").strip(), "file": (file_rel or "").strip(), "reason": note.strip(),」
file: `scripts/lumos:55812`(`_lint_waivers_add`)
依據: file: `scripts/lumos:55820`(`_lint_waivers_add_many`)

- `_lint_waivers_add` 的本體就是呼叫 `_lint_waivers_add_many`,再把 `added` 空集合轉成「這個指紋已經放行過了(…)」。
- `cmd_lint_waive` 在選擇點分支裡把這段轉換原文抄了一遍:`ok, err = (not err and bool(added)), err or (None if added else "這個指紋已經放行過了(" + key + ")")`。
- 結構是對的:`_add_many` 本來就收額外欄位,`scripts/lumos:105478` 也這樣用。
- 不一致在於「已放行過」這句話現在有兩處各寫一份。`_lint_waivers_add` 沒有 extra 參數,是它沒開口,不是該繞過它。

### F3 命名前綴與位置不統一
severity: minor
blocking: 否
引句:「def _choice_layer_tried(d):」
file: `scripts/lumos:102793`(`_choice_layer_str_errs` 的 `_choice_layer_*` 慣例)
依據: file: `scripts/lumos:101651`(`_choice_tried_errs`)

- 同族的驗證函式和常數都叫 `_choice_layer_*` / `_CHOICE_LAYER_*`(例如 `_CHOICE_LAYER_FIELD_MAX`、`_choice_layer_str_errs`)。
- 新碼同一個功能混用三種前綴:
  - `_CHOICE_TRIED_*`(常數)
  - `_choice_tried_errs`、`_choice_tried_lines`、`_choice_tool_mark`
  - `_choice_layer_tried`、`_choice_layer_tried_tail`
- `_choice_tried_errs` 是 tried 欄的形狀驗證,卻放在常數區,不跟 `_choice_layer_str_errs`(`scripts/lumos:102793`)放一起。`_choice_layer_tried` 也插在 `_CHOICE_LAYER_KEYS` 與 `_CHOICE_LAYER_Q_WORDS` 之間,把原本連續的常數區切開。
- `_choice_waive_target` 的回傳 tuple 用位置索引再加兩格(`choice[7]`、`choice[8]`)。這延續既有的 `[3]` 到 `[6]` 寫法,沒有引入新做法,但欄位越來越難猜。

## 三問

1. **分層與依賴方向:對齊。**
   - `_sd_*` 新碼都放在 `_sd_*` 區塊內,依賴方向和既有一樣:`_sd_view` → `_sd_pick` / `_sd_scan`,`_sd_print` → `_sd_print_head`。
   - `_sd_handed_in` 沿用 `_choice_layer_load_result`,加 `obj_ok` 參數擴充原入口,沒有另起一套讀 JSON。
   - 寫檔沿用 `_note_audit_write_verdict`。讀檔沿用 `_sd_load`,內含 `_retro_read_bytes` 與 `_json_shallow`。
   - `_tg_*` 的提醒通道:`_lint_new_guard` 與 `cmd_test_guard` 兩個呼叫端都經過 `_tg_split_hints`。`_tg_analyze` 全檔只有這兩個呼叫端(`scripts/lumos:56118`、`71045`),沒有漏掉的。
   - 提醒欄 `guard_hints` 照 `suppressed_new` 的模式走:`_lint_new_out` 骨架、`_lint_new_wt_json`、`_lint_new_cli_extra`。
   - 繞過既有入口的只有 F2 那一處。

2. **命名與錯誤處理:大致對齊,有 F3 一條 minor。**
   - 驗證函式回「錯誤句清單,空的是合格」,和 `_choice_layer_str_errs` 一致。
   - `_sd_unpack` 回 `(結果, 結果, 原因)`,和 `_sd_handed_in` 原有的 `(…, None)` / `(None, …, why)` 一致。
   - 提醒輸出用「提醒:…(不擋…)」句式、走 `stream` 參數,和 `suppressed_new` 那幾行一致。
   - 顯示截斷寫 `_kill_esc(x)[:_CHOICE_TRIED_SHOW]`。`_choice_layer_text.show`(`scripts/lumos:101900` 一帶)也是同樣寫法,所以對齊。

3. **第二種做法:有一處,見 F1(major)。**
   - 已逐項 grep 同檔對照:
     - 顯示截斷:對齊。`_sd_*` 用 `_so_show`,`_choice_*` 用 `_kill_esc(...)[:N]`,新碼各照所在族。
     - 外來字串消毒:`_lint_waive_marks` 用 `_out_clean`,對齊。
     - NFC 正規化:`_sd_cat_norm` 用 `nfc(v).strip()`,對齊。
     - 原子寫檔:沒有新增自寫的。
     - JSON 讀檔:沒有新增自寫的。
   - 另有一個小處:`_CHOICE_TRIED_ARROW_RE` 的 `→|->` 是新概念,全檔沒有同功能的 helper,不算第二種做法。

## 固定席筆記
這次沒附固定席節點,沒有逐條可判的項目。⚠ 派工詞附的鎖檔 `.warming` 在我檢查時不存在(`No such file`)。我沒有建立或刪除它,也沒改 repo 任何檔。

總結:最高等級 major。
不對齊共 3 條,其中 major 1 條
