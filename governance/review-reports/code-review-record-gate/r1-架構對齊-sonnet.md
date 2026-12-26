severity: minor

本席只做靜態比對,沒跑測試,沒改任何檔。讀了必讀包(流程檔、重放腳本、`scripts/lumos` 的改動),並開既有函式對照。測試檔只看了命名與載入規則,圖譜筆記與手冊沒有逐篇審。

## 問 1:分層與依賴方向

**對齊。**
- `lumos ci-range` 放在 `cmd_push_range` 旁,同樣是扁平、唯讀、不寫帳的指令,也登記了 `HELP_WHEN` 與 `EVIDENCE_FREE`。
- 合併提交的母用既有的 `_merge_side_parents` 取得,沒有另寫一份。
- `--strict` 由 `cmd_code_loop` 往下傳到 `_codeloop_check_verdict`,再到 `_codeloop_guard_verdict`,方向一致,沒有跨層直呼。
- `.github/workflows/ci.yml` 的核對邏輯只在 lumos 裡,流程檔只接輸出。健檢範本沿用 `_DRIFT_CI_STEP`、`_SECEV_CI_STEP` 的寫法,也沿用 `_ci_workflow_texts`(`scripts/lumos:88247`)。
- 新測試檔 `test_pr_gate.py` 沒有編號,但 `scripts/lumos_tests/` 已有 `test_ci_all_green.py` 等同型命名,載入規則也收。

## 問 2:命名與錯誤處理

**大致對齊,有兩處不一致(第 1、2 條)。** 函式前綴(`_codeloop_`、`_cl_say_`、`_lint_`)、離開碼 0/1/2、「擋下:」加三段式訊息都跟鄰居一樣。

### 第 1 條:`ci-range` 用字典收參數,鄰居是逐個具名參數
severity: minor
blocking: 否
引句:「def cmd_ci_range(repo, a):」

- 緊鄰的 `cmd_push_range(repo, diff_range, push_remote, pushed_ref)` 逐個具名傳入,`cmd_code_loop` 也是。
- 新指令在分派處把 8 個值組成字典再傳。我用 grep 找 `cmd_*(repo, a)` 這種簽名,只有這一支。
- file: `scripts/lumos:96793`,對照 `scripts/lumos:96742`。

### 第 2 條:合併提交分類用丟例外回報「判不清」,同一區鄰居用回傳值
severity: minor
blocking: 否
引句:「raise TimeoutError("git 出錯或時間不夠,判不了兩個提交的先後")」

- `_merge_side_*`、`_codeloop_merge_side_*` 一族用 `(值, 為什麼)` 或三元組回報判不了。這次還特地把 `_merge_side_caught_up` 改成 `_codeloop_record_valid_ex` 的三元組形狀。
- 緊接著的 `_codeloop_case_*` 卻用 `TimeoutError` 當控制流,最外層接 `Exception`。
- git 出錯、帳本讀不到也丟 `TimeoutError`,名字跟原因對不上。
- file: `scripts/lumos:104188`,對照 `scripts/lumos:104046`(`_codeloop_merge_side_earlier_high` 回 `(事件, 原因)`)。

## 問 3:有沒有引入第二種做法

**沒有 major 等級的第二套做法,有兩處小重複或另一種判法(第 3、4 條)。**
- 「工具有沒有裝」改用 `/bin/sh -c 'command -v'`,跟別處的 `shutil.which`(例如 `_py_which`)不同。理由是要跟跑檢查命令的殼層一致、認得內建詞,計劃〈依據來源〉也有寫。舊判法是就地改寫,沒有兩套並存,不列發現。

### 第 3 條:「提交是否在遠端主線歷史裡」在同一份 diff 寫了兩次
severity: minor
blocking: 否
引句:「r = _lens_git(repo_root, "for-each-ref", "--format=%(objectname)", f"refs/remotes/*/{mainline}")」

- `_ci_range_pr` 就地寫了一遍:列 `refs/remotes/*/<主線>`,再逐個 `merge-base --is-ancestor`。
- `_codeloop_case_landed` 又寫了一遍,問的是同一件事。
- 兩份出錯時的處理不同:前者擋下,後者丟例外。之後改「哪些遠端參照算主線」要記得改兩處。
- file: `scripts/lumos:104207`,另一份在 `scripts/lumos:96769`。

### 第 4 條:用警告訊息裡的中文字樣判設定檔壞掉
severity: minor
blocking: 否
引句:「(w for w in _lint_new_config(repo_root)["warnings"] if "讀不了" in w), None)」

- 同一支 `_lint_decl_broken` 裡,另外兩個來源都拿結構化的錯誤欄位:`_lint_load_and_validate` 的 `parse_error` 與 `problems`,`_lint_deps_load` 的第二個回傳值。
- 只有 `config.json` 這一項去比對給人看的警告文字。那句話一改,`--strict` 的這個檢查就不會再觸發。
- file: `scripts/lumos:116778`,訊息來源在 `scripts/lumos:59989` 的 `_lint_new_config`。

## ⚠ 交編排者(不硬判,不計入條數)

- **健檢的觸發條件比鄰居寬。** `_codeloop_ci_doctor_lines` 只要專案有流程檔、沒叫 `code-loop check --diff` 就唸。
  - 鄰居都先看專案有沒有採用那道閘:漂移檢查要 `wired`(`scripts/lumos:87666`),安全證據要有資安登記(`scripts/lumos:87825`)。
  - 鄰居註解也寫過「每個專案每次 doctor 都多一行只是噪音」。
  - 不過計劃條款 S7 寫的就是「有線上流程檔卻沒接」,設計審已過,所以只提醒。
- **「擋下:」訊息沒走 `_say_block`。** `_cl_say_unjudged_block` 與 `_cl_say_merge_case` 直接 `print`,原因字串沒過 `_out_clean`。
  - `_say_block`(`scripts/lumos:28801`)的說明寫它是「單一出口」,端到端驗收那道有用。
  - 但同族的 `_cl_say_disp_block`、`_cl_say_lint_block` 也直接 `print`。鄰居本身不一致,所以不硬判。

## 表態記錄
附的記錄沒有 `status=tension` 的題,沒有四欄要查。`py-eventloop na` 不在本席範圍,沒有另外驗。

不對齊共 4 條,其中 major 0 條。

實際型號:claude-sonnet-5-6
