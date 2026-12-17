severity: minor

鎖檔 `.warming` 不存在,沒有要處理的鎖,照派工詞審查。沒有附加的圖譜節點段;「目標架構」那行只有開關(`LUMOS-ARCH-TARGET: on`),沒有逐條規則。凍結 patch 與 repo 的 64988ca67 內容一致。我只讀碼和對照,沒有跑測試,也沒有建臨時目錄。

### F1 選擇點入口同一段裡兩種印警告的寫法,deadline 也不一致
severity: minor
blocking: 否 命名與日誌跟鄰居不一致,但結構對
- 位置:`scripts/lumos` 的 `_choice_changed`。
- 問題:新加的 `source_sets` 警告走 `_srcset_decl_warn_once`(去重)。緊接著的 `choice.skip_dirs` 警告還是直接 `print(f"提醒:{w}")`。同一函式、相鄰兩個迴圈、同樣讀可信版本的宣告,卻有兩種輸出法。
- 重現:一次推送前檢查多次經過 `_choice_changed`,`skip_dirs` 的警告重複印,`source_sets` 的只印一次。
- deadline 不一致:`_srcset_decl_at(repo_root, rng, deadline=deadline)` 有傳逾時,`_choice_skip_dirs_at(repo_root, rng)` 沒傳。
- 另外 `_srcset_decl_warn_once` 的鍵只有訊息字串;`_module_cmds_warn_once` 的鍵含專案根與平台。同一次執行處理兩個專案時,第二個專案的同句警告會被吃掉。
- 對照:`_module_cmds_warn_once`(`scripts/lumos:7218`)。
- 引句:「skip_dirs, warns = _choice_skip_dirs_at(repo_root, rng)」

### F2 宣告的讀取與共用檢查放在選擇點區塊,但六個入口裡只有一個是選擇點
severity: minor
blocking: 否 落點不貼用途,結構沒錯
- 位置:`_config_dir_segs`、`_SRCSET_DECL_*` 常數、`_TRUSTED_REF_WHY_SRCSET`、`_srcset_decl_item`、`_srcset_decl_config`、`_srcset_declared`、`_srcset_decl_from`、`_srcset_decl_at`、`_srcset_decl_warn_once`,全放在 `_choice_skip_hit` 後面(約 95486 到 95620)。
- 消費者:`_review_roles`(49290)、`_kt_situation_segments`(49842)、`cmd_home_check`(61985)、`_pitfall_diff_collect`(81404)、`_scan_test_path`、`_nodehome_*`,大多在更前面的區塊。只有 `_choice_changed` 是選擇點。
- 兩個分組沒對上:
  - 既有的 `_srcset_name_kind`、`_srcset_hit`、`_srcset_sure_test` 在 94872 到 94916;新的宣告函式同前綴,卻隔了約 600 行放在 skip_dirs 旁邊。
  - 讀可信版本的家族(`_trusted_decl_ref`、`_TRUSTED_REF_WHY`、`_TRUSTED_REF_WHY_ROLE`)在 79330 附近;`_TRUSTED_REF_WHY_SRCSET` 跟著 `_TRUSTED_REF_WHY_SKIP` 放在選擇點區塊。
- 這與 `_choice_skip_dirs_at` 被 103905 重用的現況同型,算既有慣例的延伸,不升級。
- 引句:「_TRUSTED_REF_WHY_SRCSET = {」

### F3 宣告有兩條傳遞載體:選填參數與版面第四格,並重造版面字面值
severity: minor
blocking: 否 程式說明寫了理由、我查證成立,不算第二種做法
- 位置:`_nodehome_layout` 與 `_nodehome_layout_decl`、`_choice_changed`、`_scan_test_path` 等一串 `srcset_decl=()` 參數。
- 同一功能兩種載體:
  - `_scan_test_path`、`_kt_sit_path_ok`、`_nodehome_required`、`_nodehome_route_tests` 走選填參數。
  - `_nodehome_is_test`、`_choice_is_test` 走版面第四格。
- 理由寫在 `_nodehome_layout` 的 docstring:這兩支的每個呼叫點已在傳版面,不用再改簽名。我查過 `_nodehome_is_test`、`_choice_is_test` 的呼叫端確實都傳版面,成立。
- 為什麼不放進 `cfg`:`cmd_home_check` 的註解與 `_nodehome_worktree_homes` 的 docstring 寫明 cfg 讀被檢查的版本、宣告讀主線可信版本。我核對 `cmd_home_check`:cfg 來自 `reader(".lumos/config.json")`,讀 `tip_where`;宣告讀 `base_where`。站得住。
- 仍有兩處不貼合:
  - 版面本來只裝「從檔案樹算出的東西」,現在多裝一份設定。`_nodehome_layout_decl` 用 `len(layout) > 3` 判斷,與第三格 `kmp_exts` 的做法相同,算延續。
  - `_choice_changed` 的退路寫成 `({}, {}, {}, srcset_decl)`,重寫了版面的形狀。
  - 另有四個 `_nodehome_layout(` 呼叫點(71175、74400、97698、103909)沒傳宣告,是計劃〈不做〉的範圍。預設 `()` 讓以後漏傳不會報錯,只會靜默失效,但這與 `cfg` 的既有風險同型。
- 引句:「return top_exts, main_exts, kmp_exts, tuple(srcset_decl or ())」

### F4 讀可信版本時「git 失敗」警告的條件與姊妹函式不同
severity: minor
blocking: 否 錯誤處理與鄰居不一致,結構對
- 位置:`_srcset_decl_from`。
- 差異:`_choice_skip_dirs_at` 在 `state == "git-failed"` 時無條件回 `_CHOICE_SKIP_GIT_FAIL`。`_srcset_decl_from` 改成「工作目錄設定原文提到 source_sets 才回」,沒用這功能的專案不出聲。
- 這比鄰居更合理,但等於同一族讀取有兩種噪音規則。
- 同一函式還多處理 `_EMPTY_TREE_SHA`,鄰居只擋全零 sha。程式說明未點明這是刻意修正鄰居。
- 對照:`_choice_skip_dirs_at`(`scripts/lumos:95451`)。
- 引句:「git_fail = [_SRCSET_DECL_GIT_FAIL] if _srcset_decl_in_worktree(root) else []」

## 四問

1. **分層與依賴方向:對齊。**
   - 宣告由入口讀一次再往下傳,沒有深層函式自己去讀 git(對照 `_review_roles` 讀一次再傳 `rules`)。
   - `_scan_test_path`、`_nodehome_is_test` 只吃參數或版面,不跨層呼叫讀取函式。
   - `_review_role_changed_files` 刻意不讀宣告,理由寫進 docstring(目標架構清單共用同一支)。
   - `_config_dir_segs` 在 `_choice_skip_dir_ok` 之前,由它呼叫,方向單向。
   - 唯一的疑點是 F3 的雙載體。

2. **命名與錯誤處理:大致對齊,有 F1、F4 兩條不齊。**
   - `_srcset_decl_config` 的回傳形狀 `(decl, warnings)`、「任一項壞整鍵不用」、警告只寫第幾項加固定原因,與 `_choice_skip_dirs_config`、`_arch_targets_config` 一致。
   - 新增的長度上限在建構時擋掉。
   - 警告不回填值有測試覆蓋(`zzsecretdir` 那組)。
   - 常數 `_SRCSET_DECL_{TAIL,SHAPE,WHY_MIN,GIT_FAIL}` 對應 `_CHOICE_SKIP_*`;`_SRCSET_DECL_MAX` 與 `_SRCSET_DECL_WHY_MAX` 在鄰居沒有對應(鄰居沒有上限,新增是強化)。
   - `_srcset_decl_item` 回傳「元組或錯誤字串」的混合型別,鄰居是內聯檢查。這是為了壓複雜度拆出來,屬局部形狀,不列。

3. **有沒有引入第二種做法:沒有達到 major 的。**
   - `_srcset_decl_warn_once` 與 `_module_cmds_warn_once` 同樣用 `_stderr_is_real` 的「收聲那次照印不記」規則,程式說明點名,算複用既有第二套去重。
   - 但 F1 顯示它與 `_choice_changed` 的直接 `print` 並存。
   - 比對方式「段數最多的先看」與目標架構的「第一條命中」不同。我核對 `_srcset_declared` 的 docstring,有寫刻意原因(整個模組是測試、其中一資料夾是正式碼,答案不該看誰寫在前面),成立。
   - `_glob_first_match` 與 `<dir>/**` 樣式沿用 `_choice_skip_hit`,沒另造比對。
   - 第三處同形檢查:`_arch_tpl_scope_error`(80216)也串了 `_config_glob_error`、`_path_special_chars`、`*?[`,但它逐步回不同原因字串,抽不進 `_config_dir_segs`,不列。
   - `_arch_targets_config` 的 path 檢查有「至少兩段」等額外限制,也不能併。
   - 測試輔助:`_srcd_git_repo` 與 `_srcd_commit` 重用 `_e2e_tgit`,每支檔有家的測試重用 `_nh_repo`,清理走 `_ck_cleanup`,沒重造輪子。
   - `_srcd_git_repo` 自建 `mkdtemp` 加 `git init`,與該檔其他主題各自建專案的做法一致。

4. **落點是否合理:部分不齊,見 F2。**
   - 常數放在使用它們的函式之前,與選擇點區塊同形。
   - `_config_dir_segs` 緊貼 `_choice_skip_dir_ok` 之前,抽法乾淨,既有十二個輸入的答案不變有測試鎖住。
   - 其餘落點問題只有 F2。

不對齊共 4 條,其中 major 0 條。

最嚴重等級:minor;blocking 共 0 條。
