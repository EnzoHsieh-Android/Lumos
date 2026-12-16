severity: major

## 四問

1. **分層與依賴方向**:有一處反向。見 F1。
2. **命名、錯誤處理、離開碼、輸出方式**:結構對,有小處不一致。見 F3。
   - 錯誤一律走 `_situation_rule_say`,沿用 `擋下:` 前綴,輸出到 stderr。
   - 離開碼 0、1、2 和 `_choice_layer_record` 同義。
   - 收件逐筆退、其餘照收,同 `_choice_layer_sift`。
3. **有沒有第二種做法**:排序和併題是共用核心加各自的外殼(F1 附帶說明),不算第二種。讀清單檔和取份有逐字複製,見 F2。
   - 存檔照用 `_note_audit_write_verdict`。
   - 開資料夾和清舊檔照用 `_choice_layer_work`、`_choice_layer_prune`,只加了 `sub` 參數。
   - 引句核對照用 `_SoText.span`。
   - 讀結果檔照用 `_choice_layer_load_result`。
   - 讀分份材料照用 `_choice_layer_read_part`。
   - 排序鍵抽成 `_ask_rank`,選擇點原本的併題也改叫它。
4. **落點**:`_sd_` 區段放在 `cmd_spec_origin` 與 `_so_since` 之間,屬於 `Systems/細節出處檢查` 的家,寫法合規。只有 `_sd_merge_asks` 被規格閘那一側呼叫,落點與呼叫方向不一致,併入 F1。

### F1 選擇點那一側直接呼叫「細節出處」的函式,依賴方向反了
severity: major
blocking: no
引句:「sp["asks"], against = _sd_merge_asks(sp["asks"], decs) if decs else (sp["asks"], [])」
依據: file: `scripts/lumos:101295`(對照 `scripts/lumos:95853`、`scripts/lumos:20762`)

- 舊版的依賴只往一個方向:`_so_*` 用 `_choice_*`,例如 `_CHOICE_ASK_TOP`、`_choice_sha`、`_choice_layer_work`。選擇點區段(約 94000 行以後)完全不叫 `_so_` 或 `_SO_`。
- 這份 diff 讓 `_choice_human_lines` 直接叫 `_sd_merge_asks`,`cmd_choice_points` 直接叫 `_sd_points`。`_sd_points` 又叫 `_so_report`。兩邊變成循環依賴。
- `_choice_human_lines` 本來是純文字整理函式,推送閘也共用它。現在它得知道細節出處那邊的資料形狀(`decs` 裡的 `cover`、`said`、`g`、`rep`)。
- 選擇點的題目字典也多了一組隱性欄位:`more`、`extra`、`state`、`where`、`tail`、`kind`、`files`。這些只用 `.get` 讀,沒有集中定義。
- 既有慣例是讓選擇點這一側保持不知道細節出處,有需要時由呼叫端把結果傳進來。例如 `_choice_human_lines(rows, ctx, okc)` 的 `okc` 就是傳進來的。同樣的做法是讓 `cmd_choice_points` 先算好合併後的題目,再傳給 `_choice_human_lines`,或傳一個併題函式進去。
- `_sd_merge_asks` 內有第三套排序 `key(t)`,還有 `_sd_view` 的 `open_.sort(...)`。三處都叫 `_ask_rank`,共用核心這點是對的。但前綴鍵(`state`、`tail`、`kind`)是各寫各的,不在 `_ask_rank` 裡。
- 重現:

```
$ grep -n "_sd_[a-z_]*(" scripts/lumos   # 限於 _choice_ 開頭函式與 cmd_choice_points 之內
95853: cmd_choice_points: view["decs"], dec_notes = _sd_points(env, rr, rng, at_sha, view)
101295: _choice_human_lines: sp["asks"], against = _sd_merge_asks(sp["asks"], decs) if decs else (sp["asks"], [])
$ git show 420f5f479:scripts/lumos | awk 'NR>94000 && /_so_[a-z_]+\(|_SO_[A-Z]/' | wc -l
0
```

- 判級:這是「跨層直呼」,所以列 major。計劃在〈範圍〉4 明寫要共用,但沒寫要在 `_choice_human_lines` 內直呼。結構問題不會讓行為出錯,所以 blocking: no。

### F2 清單檔與取份各另寫一份,沒有重用
severity: minor
blocking: no
引句:「if not re.fullmatch(r"[0-9a-f]{12}", str(lid or "")):」
依據: file: `scripts/lumos:20762`(對照 `scripts/lumos:98982`、`scripts/lumos:99022`)

- 計劃寫「開資料夾與清舊檔…不複製一份」,`_choice_layer_work` 和 `_choice_layer_prune` 確實改成帶參數重用。
- 但 `_sd_list` 是 `_choice_layer_list` 的複本:編號格式、`json.loads`、型別檢查都一樣。差別是內層形狀檢查只剩外層(沒有 `_choice_layer_list_inner_ok` 那一道)。
- `_sd_part` 是 `_choice_layer_part_cmd` 的複本,只差錯誤訊息。
- `_choice_layer_list` 寫死了 `items`、`at_sha`、`rng` 欄位,所以要重用得加參數,和 `sub` 的做法一樣。
- `_sd_vault_rel` 是第三次寫同一個算式。另兩處是 `_so_report` 內的 `scripts/lumos:20181` 和新的 `scripts/lumos:20759`。
- `_sd_record` 開頭沒有像 `_choice_layer_record` 那樣先 `_choice_layer_prune`,清舊檔只在出材料時做。後果是只收答案、不重出材料時不會清。
- 不是第二種「做法」,是重複的實作,所以列 minor。

### F3 命名與輸出小處和既有不一致
severity: minor
blocking: no
引句:「def _one_line(s):」
依據: file: `scripts/lumos:21116`

- `_one_line` 放在 `_sd_` 區段,卻沒有 `_sd_` 前綴,也沒有放進公用區。同區段其他函式都有前綴。
- `_sd_flat` 和 `_SoText` 的內部 flatten 是同一件事(`"".join(text.split())`)。
- 退件輸出是逐筆印 `✗ 第 n 筆沒收:…`,結尾是 `✓ 收下…,退 n 筆`。`_choice_layer_reject` 的格式是 `退回 N 筆、其餘照記了…` 加 `  - …`。離開碼一致,字面格式不同。
- `_choice_human_asks` 的標題寫「涵蓋 N 個存活」。只有決定、沒有存活的題,N 是 0,寫法會讓人誤解。本席未實跑驗證,標 ⚠。

## 固定席

這次沒附固定席節點(派工詞寫明鏡頭計算超時),沒有筆記可以逐條回答。
可確認的影響範圍:改到 `scripts/lumos` 的 `_choice_human_lines`、`_choice_ask_groups`、`_choice_ask_why`、`_choice_human_asks`。這些改動都用 `.get` 預設值或預設參數,推送閘輸出不應變;本席沒實跑,這點沿用計劃的 `t_spec_decisions_push_unchanged`。

最高等級:major(F1,結構問題、不阻擋)。
