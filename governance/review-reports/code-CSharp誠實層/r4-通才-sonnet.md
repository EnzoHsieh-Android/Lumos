severity: minor

**1. 截止時間傳進讀設定鏈,`_json_at_ref` 沒給截止時間時單次上限從 20 秒變 10 秒,與「None 時行為不變」不符**
severity: minor
blocking: 否
引句:「r = _lens_git(repo_root, "show", f"{ref}:{rel_path}", binary=strict, timeout=timeout)」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:74025`(簽名早就有 `timeout=10`,但修前那行呼叫沒把它傳下去)
- 失敗情境:修前 `_json_at_ref` 呼叫 `_lens_git` 時沒帶 `timeout`,實際上限是 `_lens_git` 預設的 20 秒,`timeout=10` 是死參數。修後這個參數變成有效,所以 deadline 為 None 時上限也縮成 10 秒。
- 沒傳 deadline 的呼叫者(`scripts/lumos` 74096、74097 的角色鏡頭與 cochange 讀設定)在慢速或大型 repo 上,原本讀得到的 `git show` 會提早被當成讀不到。
- 讀不到會讓 review_roles 或 cochange 設定靜默退回預設。
- 兩版實證:我把 `_lens_git` 換成記錄 timeout 的替身,呼叫 `_json_at_ref(".", "HEAD", ".lumos/config.json")`。
  - 修前版本(`git show 40a011ec5:scripts/lumos`):`timeout seen: [20]`
  - 修後(工作目錄):`timeout seen: [10]`
- 現有測試沒蓋到「deadline 為 None 時上限仍是 20」。
- 修法:deadline 為 None 時不傳 `timeout`(或沿用 20),只在有 deadline 時取 `min`。
歸因:有證據的修復回歸

**2. 沒看提醒的三格共用截止時間,起算後的第一步 `_codeloop_disp_range` 沒吃截止時間**
severity: minor
blocking: 否
引句:「on_ml, rng = _codeloop_disp_range(repo_root, marker_branch, marker_sha, diff_range)」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:86607`(`deadline` 在該函式開頭就起算),`/Users/enzo/harness/lumos-csharp-port/scripts/lumos` 的 `_codeloop_disp_range` 內有 `_mainline_ref(repo_root)`(無 deadline)與 `_sp.run(["git","merge-base",…])`(完全沒 timeout)。
- 失敗情境:git 卡住(例如鎖定或網路檔案系統)時,`merge-base` 永遠不回來,`_UNSEEN_BUDGET` 擋不住,推送判定的放行小結會被這一步拖住。
- 這輪修補宣稱「截止時間一路傳到每一層」,這條呼叫鏈的前段沒有涵蓋。
- 這段是表態與盲判共用的既有函式,不在 r4 差異內。
- 我沒有實際讓 git 卡住,所以未能重現。
歸因:有證據的原有漏查(`_codeloop_disp_range` 在修前版本就是這樣,r4 差異沒碰它)

**三問回答**
1. **原問題的修復效果**:
   - 工具副本與 skip_dirs 兩條讀 git 的鏈,已沿 `_vendored_state` → `_json_at_ref`、`_choice_skip_dirs_at` → `_trusted_decl_ref` → `_lens_trusted_ref` → `_mainline_ref` → `_lens_full_sha`、`_lumos_config_at_ref` 逐層接上 `_lens_git_dl`。
   - `_unseen_prep` 的 `_vendored_skip`、skip_dirs 兩步算完會再查一次截止時間,過了就回「逾時」。
   - 我跑 `python3.14 scripts/test_lumos.py -k honest`:101 passed, 0 failed,含新測試 `t_honest_unseen_prep_deadline_and_trusted_skip` 與 `_tg_rb_entry` 訊息那條。
   - 這條鏈上我沒另外找到漏傳 deadline 的地方。
2. **正常、錯誤與相鄰路徑**:
   - `_unseen_decl` 改回傳純 frozenset 後,呼叫端 `_unseen_prep` 與 `_unseen_lint_seen` 都已同步,沒有殘留的 `decl[0]` 或 `cfg` 用法。
   - 15 處測試假函式已補 `**_k`;我用 grep 掃其餘對這批函式的替身(`_lens_full_sha`、`_mainline_ref`、`_vendored_skip`、`_json_at_ref`、`_lens_git` 等),沒有漏改的。
   - 讀可信版本只在工作目錄設定原文提到 skip_dirs 時才做,這是 `_unseen_prep` 的註解與計劃寫明的取捨(多唸、方向安全)。
   - 唯一的行為偏離是 finding 1。
3. **修前、修後結果**:
   - 工具副本拖慢(0.3 秒/支、預算 1.5 秒):修前回報的實測是 75.8 秒才回,修後測試斷言整段回逾時、總耗時低於預算加 1 秒。
   - skip_dirs:修前讀工作目錄,分支自加的 skip_dirs 會把底下的 `.cs` 扣掉;修後讀可信版本,不扣,兩支檔都計入選擇點那格(測試斷言)。
   - 兩者是我讀程式與測試斷言得出,我沒有回到修前版本重跑這兩個新測試。
   - 例外是 finding 1,我已用上面的 20 對 10 兩版比對實證。

**未驗範圍**
- 圖譜鏡頭:「這次新增的殘留」那題,固定席檔寫明算不出來,我沒去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`。
- 計劃預期值表新增的列與〈依據來源〉的兩個外部網址,我沒逐條上網核對。
- 效能與記憶體:沒有對大型輸入跑。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp誠實層/通才-sonnet` 還沒刪,我沒有執行刪除指令。

總結:最高 minor,共 2 條,blocking 0 條
