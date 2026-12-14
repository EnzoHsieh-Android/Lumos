severity: major

我只對照了你列出的鄰居,沒有掃整份 `scripts/lumos`。下面的行號都是 `/Users/enzo/harness/lumos-toolchain-multimodule-scope/scripts/lumos` 的行號。

**1. 分層與依賴方向:大致對齊**
- 新函式都放進各自那一塊的前綴裡:`_e2e_gate_modules` 和 `_e2e_gate_changed` 屬於 `_e2e_gate_*`,`_lint_new_module_gaps` 和 `_lint_new_fill_module_gaps` 屬於 `_lint_new_*`。
- 共用的認模組函式用 `_gradle_*` 前綴,兩塊只呼叫這個中立前綴,沒有互相直呼對方內部。這點跟鄰居一致。鄰居 `_gradle_module_candidate` 在 file: `scripts/lumos:89920` 的選擇點/殺傷力區段,不屬於這兩塊。
- `_e2e_gate_modules` 放在 `_e2e_gate_fps` 開頭的 `_e2e_cfg_err` 之後(file: `scripts/lumos:55332-55340`),順序合理。
- `_lint_new_fill_module_gaps` 在 `_lint_new_classify` 之前呼叫,跟 `_lint_new_run_cmds` 到 classify 的既有流程相容(file: `scripts/lumos:51498`、`scripts/lumos:50937`)。
- 分層沒有不對齊。落點問題在第 4 問。

**2. 命名與錯誤處理:有兩處不對齊**
- 函式名跟 `_e2e_gate_*`、`_lint_new_*`、`_gradle_*` 的前綴一致。`non_app_dirs` 跟 `app_dirs`、`exclude` 同為 snake_case。`uncovered_modules` 是 data 型的 kwarg,走 `_e2e_gate_out` 的 `clean` 清理(file: `scripts/lumos:55020-55030`),可以。
- e2e 側 git 失敗直接 `_e2e_gate_block`,跟 file: `scripts/lumos:55178` 一致,對齊。
- lint 側列樹失敗只往 `warnings` 加一句,結論仍是 `clean`(見 d4)。
- 同一個概念(改到的檔沒被涵蓋)在 lint 側新起 `module_gaps`,既有的叫 `uncovered`(見 d1)。

**3. 第二種做法:有三處**

d1(major)
severity: major
blocking: 是
新增 `module_gaps` 這個「沒被涵蓋」的概念,既有的 `uncovered` 已經能表達。`uncovered` 是 `[{file, why}]`,在 classify 裡有一格 `elif out.get("uncovered")`,同樣判 `not-checked`、同樣用 `_LINT_WT_DELIBERATE`。下游也都已接好:
- `_cl_say_lint_ok` 的小項;
- `lint-new` 指令印出的 `reason`;
- `events`。

計劃另開 `module_gaps` 字典、另加一格 classify、另改推送前摘要,等於這個狀態有兩套寫法,接手的人要猜該看哪一個。更一致的做法是把「命令沒掃到的模組」記成 `uncovered` 的 `{file, why}`。計劃的〈不做〉只排除了涵蓋清單那條路,沒有說明為什麼不能復用 `uncovered`。
引句:「`_lint_new_classify` 在「一條都沒跑」那一格之後、「沒被報告涵蓋」那一格之前加一格」
file: `scripts/lumos:50964-50967` 既有 `uncovered` 那格;`scripts/lumos:50989-50991` 骨架;`scripts/lumos:98720` 摘要小項;`scripts/lumos:51396-51405` 逐檔記 `{file, why}`。

d2(major,⚠ 交編排者)
severity: major
blocking: 是
新的略過設定鍵 `non_app_dirs`,而既有的 `exclude` 有部分能表達。`exclude` 的語意是「`app_dirs` 底下扣掉的子路徑」,寫進 `exclude` 的資料夾本來就是設定明寫的略過。計劃自己的步驟 2 也把「被 `exclude` 扣掉的」當成設定明寫。把模組同時列進 `app_dirs` 和 `exclude`,用現有兩個鍵就能表達「這個模組明寫不進 App」。
- 計劃的〈依據來源〉沒有任何一列說明為什麼不用 `exclude`。
- 兩者有一個實質差異:一旦寫了 `exclude`,預設的單元測試目錄排除就失效(`"exclude" not in e2e`,file: `scripts/lumos:53966`)。這可能是新鍵的真理由,但計劃沒寫。
- 要麼寫明否決理由,要麼用 `exclude`。這一點判不準是不是「專案本來就有同功能」,所以標 ⚠ 請編排者裁。
引句:「實機驗收設定多一個選填鍵 `e2e.non_app_dirs`(字串清單):明寫「這些資料夾不進 App,改了不用驗」。」
file: `scripts/lumos:53950-53968` `_e2e_scope_dirs` 與 `_e2e_scope_hit` 的 `exclude` 處理;`scripts/lumos:53654-53665` `_e2e_paths_err` 已經檢查 `exclude` 路徑。

d3(major)
severity: major
blocking: 是
自己用 `git ls-tree -r --name-only -z` 列整棵樹,而專案已有列樹函式:
- `_nodehome_list`(file: `scripts/lumos:56550`)回所有路徑與一般檔模式;
- `_drift_list`(file: `scripts/lumos:69905`)加了快取;
- `_drift_oids`(file: `scripts/lumos:69928`)回內容編號。

專案這條規矩有明文。`_plan_tree` 的 docstring 寫「★不另寫 ls-tree★」,並記載它曾被審查點成「專案第四份 ls-tree 解碼」(file: `scripts/lumos:15652-15653`)。`_gradle_build_dirs_at` 會成為又一份,而且少了 NFC 正規化、非 UTF-8 檔名處理與快取。
計劃只引了 `_e2e_tree_json`,那是單檔讀取,不是整樹列舉,借用對象選錯。`_gradle_build_dirs_at` 應改成包 `_drift_list`(或 `_nodehome_list`)後過濾檔名。

**4. 落點:不對齊**

d5(minor)
severity: minor
blocking: 否
〈範圍〉第 1 項(程式碼)與第 7 項(筆記同步)要把共用認模組函式放進 `lands_in` 列的兩篇之一。
- 現況:`android-e2e-acceptance` 管 `scripts/lumos`、範本腳本和 SKILL.md,0 行 KEY(150 行)。`pitfalls-lint-adapter` 只管 `scripts/lumos`(178 行)。
- 兩篇的負責範圍分別是實機驗收和新增告警閘 lint 轉接。`_gradle_*` 認模組函式既不屬於 e2e,也不屬於 lint,而且 `_gradle_module_candidate` 原本的家(選擇點/殺傷力一帶)不在 `lands_in` 裡。
- 計劃已說這個函式之後還會給 [[Issues/多模組專案只能設一條測試指令]] 用。放進任一篇都會變成另一塊要去鄰居的筆記找它,這正是第 1 問要避免的。
- 建議:要嘛由 `_gradle_module_candidate` 現有的家收,要嘛另開一篇小的 Systems 筆記(例如 gradle 模組認法)管這三支函式,兩篇各用 `[[連結]]` 指它。
- 計劃沒交代,所以列為 minor。
引句:「兩篇 Systems 各加一條 WHY」
file: `scripts/lumos:89920` `_gradle_module_candidate` 的現址;`docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:8-11`、`docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:58-59` 的 `about_code`。

**其餘不對齊(minor)**

d4(minor)
severity: minor
blocking: 否
lint 側列樹失敗的處理跟鄰居不同。計劃只往 `out["warnings"]` 加一句,留空 `module_gaps`,結論仍是 `clean`。鄰居對「環境讀不出來」的處理是歸 `undone` 的 `env`,走 `autopass` 並記帳,結論是 `env-unavailable`(file: `scripts/lumos:50937-50950`)。同一道閘裡,同樣是 git/工具讀不出的失敗,結論卻不同。
引句:「列樹失敗時 `module_gaps` 留空、`out["warnings"]` 加一句「列不出檔案樹,沒有比對寫死路徑的命令漏了哪些模組」。」
file: `scripts/lumos:50937-50950` `_lint_new_classify` 對 env 失敗的歸類。

d6(minor)
severity: minor
blocking: 否
`_lint_new_module_gaps` 的「切不動就略過這條」跟既有 shlex 用法不同。`_lint_new_cli_missing` 在 `ValueError` 時退回 `cmd.split()`(file: `scripts/lumos:47045-47055`),而 `_lint_wt_argv` 直接用 `shlex.split`(file: `scripts/lumos:47438-47455`),因為它吃的是白名單重組過的命令。計劃吃的是宣告的原字串,比較接近 `_lint_new_cli_missing`,卻選了不同的失敗處理。
引句:「用 `shlex.split` 切命令(切不動就略過這條)」

d7(minor)
severity: minor
blocking: 否
`report_only_targets` 與 `report_only` 是兩份平行紀錄(命令字串清單加 `(命令, 檔)` 清單)。結構可接受,因為計劃是為了不動既有四處讀法。但同一批命令放兩個鍵,之後加鍵要記得兩邊同步。這跟 `_lint_new_out` 註解「兩邊跟」的前例同類(file: `scripts/lumos:50983-50984`)。
引句:「`report_only` 原欄位照舊只放命令字串」

總結:這輪最高等級是 major,不對齊共 7 條,其中 major 3 條
