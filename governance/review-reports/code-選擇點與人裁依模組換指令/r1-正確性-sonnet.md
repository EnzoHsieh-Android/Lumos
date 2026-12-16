severity: clean

逐 hunk 讀完 `r1-pack-lumos-a.patch`(只動 `scripts/lumos`)。沒有找到能走出錯誤行為的具體輸入,所以沒有 finding。三支測試實跑全過:`t_guard_kill_shared_tree` 44 項、`t_module_cmd_index_gaps` 20 項、`t_guard_kill_dirty_gov_only` 13 項。

## 逐項走過的路徑,都沒出錯

- **`_KillTrees` 收樹**
  - 建樹失敗:`iw.ok` 為假,下一組走 `use()` 時重開,不留殘樹。
  - 提早 return:`return 2`、`_KillHalt`、丟例外、`KeyboardInterrupt` 都經過 `finally: trees.close_all()`。
  - 同一棵樹不會被收兩次:`close()` 先 `pop` 再收。
  - 某棵樹收的時候丟例外:`close_all` 用 `finally` 遞迴,其餘照收。
- **平台交錯**:`last_of` 以走訪位置算,先開的樹留到該平台最後一組。最後一組是錯誤列(同名或表有錯,沒走 `use`)時,由下一輪開頭的 `close_done` 補收。
- **沿用的乾淨判斷**:`_dirty_non_bookkeeping(樹) == []` 把 `None` 和非空都當不乾淨,等於另開新樹。
  - 平台根那一次呼叫帶 `untracked=True`,樹那一次不帶,兩次語意分得開。
  - `mstate` 跟著樹走,換樹才新開。
  - 基準 `baselines` 每組新建,沒有拿到上一組殘留的路徑。
  - 共用 scratch 裡的 `lumos-cov-out.json` 在 `_analyze` 先 `unlink`,不會讀到上一組的舊檔。
- **分組鍵**
  - `_KILL_SAME_NAME` 是 `object()`,只當 `groups` 的鍵,不進 `_kill_gkey_sort`。
  - 所有 `_kill_gkey_sort` 的呼叫端都已排除 `g is None` 的拒絕項,混排不會比出 `TypeError`。
- **gkey 改名一致**:`_KillPrep`、`_KillCompile`、`_KillCovBase`、`_KillMerge` 這幾組字典(`cstate`、`state`、`hk_of`、`plats`、`streak`、`cool`、`kinds`、`whys`、`survived`、`init_off`、`isolated`)寫入端全改成 gkey,沒有漏改。讀取端在另一包(`on_prep`、`merge_fields`、`module_groups`),不在這一包審。
- **快取檔名**:`_cache_path` 在無模組組的雜湊輸入逐字不變,舊快取仍可用。模組組多接一格模組資料夾,不會拿到另一條指令量的基準。
- **索引缺口**
  - `os.walk(onerror=None)` 與舊行為相同。
  - `gaps` 在建索引前先建空串,建到一半丟 `OSError` 時是部分缺口加空索引,走既有退路。
  - 相對平台根時 `ex.filename` 也是相對路徑,`relpath` 結果正確。
  - 取不到絕對路徑只回錯誤,不穿出例外。
- **人裁事前檢查**:`_situation_rule_test_entry` 呼叫的 `_kill_module_group`,跟引擎是同一支,取根函式也一樣。
  - 同名跨模組、索引不完整、表有錯都在事前拒絕,訊息開頭是 `_MODULE_CMDS_TAG`。
  - `module` 一路傳到 `_situation_rule_android_cmd_problem` 和 `_platform_cmd_key`。
- **治理帳**:新欄位 `killing_module`、`modules`、`module_merge_kind`、`module_groups`、`cross_left` 都有型別登記,舊讀者看到未知欄位的行為不在這一包。
- **模組結果資料夾**:`_choice_module_base` 與覆蓋資料檔位置(`_choice_cov_exec_path`)共用,模組組不看指令裡的 `-p`,兩處一致。

## 固定席逐條判定

- `LUMOS-LENS` 這次沒附固定席節點(鏡頭計算超時),沒有節點可逐條判。
- 這份 diff 的實質行為變更落在殺傷力引擎、組鍵、共用隔離樹、模組指令表查法、人裁事前檢查。能對到的既有合約,我只能從程式與計劃筆記判斷,沒有圖譜節點原文可對。我看不出它破壞「選擇點和人裁借引擎」的既有行為。
- 沒有新增殘留:patch 只有 `scripts/lumos` 一個檔,沒動 `governance/residual-index.json`。這一包沒有新增殘留決策。

## 角色鏡頭

`LUMOS-ROLE-CARDS: on`,但尾端沒附卡,略過。

共 0 條,blocking 0 條,max severity clean。
