preflight-4: ran

# r1 收貨紀錄:實驗回饋小修第二批

## 前掃(2026-12-01,sonnet 一席,唯讀)

①未定義的詞、②壞引用、③範圍矛盾、存在類命中直接修計劃真檔,不算 findings。語意類命中逐條列在下面(修改前→後)。動到核心裁定的:無。

### 語意類命中(修改前 → 修改後)

1. 範圍 1 改名的處理
   - 前:新路徑與舊路徑任一在 `_vendored_skip` 裡就濾。
   - 後:只看新路徑。原因是從工具檔改名成自己的檔時,舊路徑是工具檔,照原寫法會讓自己的程式躲過兩道閘,跟 `_sc_changed_files` 註解擔心的「搬進去就躲掉」是同一種。S2 條款與預期值表補上改名那一列。
2. 範圍 1 新增告警閘的位置
   - 前:寫「`lint-new` 主流程那一處」。
   - 後:改成「`_lint_new_tools` 裡 `pairs_all`」。`--worktree` 模式與作弊比對不走這條路,列進〈不做〉。
3. 範圍 2 挑席的規則
   - 前:檔名等於 `r<輪>-<席名>`,或以 `-<席名>` 結尾。
   - 後:分三步。①`--seat` 完全相等;②檔名完全等於 `<round>-<席名>`;③以 `-<席名>` 結尾的席裡取最長的,最長的不只一席就算對不上。
   - 另外補:`seats` 形狀錯回 rc2;挑到那席的材料照最外層同一套驗證;`seat`、`lens` 欄與越界帳填挑到那席的值。
   - 原因:`round` 欄本身就含 r;席名 `sonnet` 與 `正確性-sonnet` 並存時,舊寫法會誤判成對上兩席;越界帳的 seat 原本會是 null。
4. 範圍 3 `minSdk`/`maxSdk`
   - 前:〈為什麼〉說「範圍空才不跑」,範圍卻寫「出現參數就報」。
   - 後:〈白話〉寫明單邊寫法靠逐行文字判不出範圍空不空,所以保守當候選。
5. 範圍 4 主線提示
   - 前:寫「原訊息照舊」又寫「改成點名 lint-waive」,兩句自相矛盾,也沒寫改法。
   - 後:`_choice_range` 多一個選填參數,指定提示裡的指令。choice-points 的提示一字不改;lint-waive 的提示點名 `lint-waive … --diff`。`--diff` 和 `--list`/`--ack` 一起用回 rc2。傳遞鏈寫明 `cmd_lint_waive` → `_lint_waive_prep` → `_choice_waive_target`。
6. 〈不做〉補 `_test_suite_for_range`:這支只決定跑哪些測試,不影響小改動閘過不過。

### 前掃驗過屬實、沒改的

- `_vendored_skip` 的判法,以及它在工具鏈本 repo 回空集合。
- `_small_change_check` 與 `_sc_changed_files` 的關係,和 `_sc_changed_files` 的另一個呼叫端 `_choice_push_files`。
- `_TG_SKIP_ANN_RE` 只在 `_tg_test_hits` 逐行比。
- `seat-check` 現在沒有 `--seat`、`lint-waive` 現在沒有 `--diff`。
- 空樹當起點時,`_choice_compute` 整條鏈不會失敗(推送閘本來就會餵空樹)。前提是 7 碼前綴要先收成完整的 40 碼。
