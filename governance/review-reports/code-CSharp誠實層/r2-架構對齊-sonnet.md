severity: major

三問都以 `scripts/lumos` 的鄰居為準。鎖檔 `…659746.json.warming` 在 `/Users/enzo/.cache/lumos/dispatch-lens/` 下不存在,所以沒有鎖要處理,照派工詞審查。

## 發現

### 1. 截止時間自己換算剩餘秒數,沒用既有的 `_git_timeout`
severity: major
blocking: 是
引句:「left = None if deadline is None else deadline - time.monotonic()」
佐證:`scripts/lumos:72928`(`_git_timeout(deadline, cap=20)`)、`scripts/lumos:72936`(`_lens_git_dl`)、`scripts/lumos:9985`(`_secev_git_left`)
說明:專案裡「單次 git 的逾時取剩餘預算」已有一套,就是 `_git_timeout`。`_lens_git_dl` 與 `_secev_git_left` 都建在它上面,`_secev_git_left` 的文件還特地說「六處複製」是被點過的問題。這份 diff 在兩處各自重寫:
- `_sc_numstat`:`left = … deadline - time.monotonic()`,再判 `left <= 0`。
- `_unseen_prep`:同樣的算式出現兩次,還有 `timeout=left if left is not None else 20`,這就是 `_git_timeout(deadline)` 的展開。

接手的人會在 `_git_timeout` 與手算兩套之間猜。兩者行為也不完全相同:`_git_timeout` 有 cap,手算版沒有。

### 2. 沒看的檔流程為了吞掉 `load_platforms` 的警告,自己暫存並還原全域集合
severity: minor
blocking: 否
引句:「warned = set(_PLATFORM_ROOT_WARNED)」
佐證:`scripts/lumos:6502`(`_PLATFORM_ROOT_WARNED` 的宣告與用法)、`scripts/lumos:6515`(`load_platforms` 自己讀 `.lumos/config.json`)
說明:既有呼叫端取宣告的副檔名時,直接用 `load_platforms` 或 `load_test_profile` 的回傳,例如 `scripts/lumos:38326`、`scripts/lumos:38470`、`scripts/lumos:82152`,沒有人吞 stderr 或動 `_PLATFORM_ROOT_WARNED`。
`_unseen_decl_cfg` 又自己讀一次 `.lumos/config.json`,再把物件交給 `load_platforms(cfg=…)`,這是第二條讀設定的路。
但專案裡手讀 `.lumos/config.json` 的地方本來就多(`scripts/lumos:6265`、`6428`、`12970`),沒有單一讀取器,所以這點只列 minor。

### 3. 收尾掛勾從外面直接改屬性,類別又回頭寫函式屬性
severity: minor
blocking: 否
引句:「self.on_ok = lambda: setattr(_codeloop_guard_verdict, "last_unseen",」
佐證:`scripts/lumos:86901`(`last_arch` 由判定函式本體在通過路徑上直接寫)、`scripts/lumos:86980`(`last_e2e` 由各自的 step 函式內寫)
說明:
- 既有的 `last_*` 都由判定函式或它的 step 函式寫。`_CodeloopKg` 原本只依賴 `_codeloop_kg_finish`,這次它的 lambda 向上寫判定函式的屬性,依賴方向多了一條。
- `arm_unseen` 說是設掛勾的唯一入口,但判定函式裡另有一處直接 `kg.on_ok = None` 取消。設與取消走兩種寫法。

結構本身可行(`fin` 是唯一出口,比逐一補在每條 return 更穩),所以不到 major。

## 三問

1. 分層與依賴方向:大致對齊,有一處例外。
   - `_unseen_prep` 呼叫 `_sc_changed_files`、`_nodehome_list`(`scripts/lumos:51733`)、`_vendored_skip`(`scripts/lumos:37650`)、`_choice_skip_dirs_config`(`scripts/lumos:80813`),都是重用既有函式。
   - `_codeloop_unseen_step` 沿用 `_codeloop_disp_range`(`scripts/lumos:79327`),命名也跟 `_codeloop_security_step`、`_codeloop_e2e_step` 一致。
   - `_sc_changed_files` 加選填 `deadline=None`,舊呼叫端(`scripts/lumos:17296`、`85473`)不用改。
   - 例外見發現 3,以及發現 1 裡 `_sc_numstat` 自己處理逾時。

2. 命名與錯誤處理:對齊。
   - 預算常數 `_UNSEEN_BUDGET` 與 `_DISP_BUDGET`(`scripts/lumos:77889`)寫法相同。
   - `_unseen_files` 把例外收成 error 文字、不往外丟,跟 `_codeloop_merge_side_lookup`(`scripts/lumos:78485`)的「任何例外都收成判不了」是同一套。
   - 檔名與副檔名進輸出都過 `_kill_esc`,跟 `scripts/lumos:81743` 的 `_choice_points_lines` 一致。
   - `_cl_say_unseen` 的印法與縮排跟 `_cl_say_lint_ok` 一致。
   - 有一個小地方列為 ⚠:`cmd_choice_points` 的新提醒行印 stdout,同函式裡既有的 `提醒:` 行走 stderr。但同一函式的「沒檢查到:」行 stdout、stderr 都有,鄰居本身不一致,不硬判。

3. 第二種做法:截止時間有(發現 1),讀設定與吞警告有一點(發現 2)。
   - memo dict 沒有引入新做法。`scripts/lumos:78485` 的 `cache["side"]` 加 `if "side" not in cache` 就是同一寫法,`_tg_class_has_body` 還有名叫 `memo` 的參數。唯一差別是參數名 `memo` 與 `cache`,不列。
   - 沒另寫 git 讀取或檔案清單函式,新碼走既有的 `_nodehome_list` 與 `_vendored_skip`。
   - 用 `_testmap_ext("_" + e)` 補前綴來取副檔名,是小技巧,沒有第二套實作,不列。

總結:不對齊共 3 條,其中 major 1 條
