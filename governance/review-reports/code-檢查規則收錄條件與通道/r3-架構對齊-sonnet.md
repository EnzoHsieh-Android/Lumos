severity: clean

**第一問:分層與依賴方向。一致。**

- `_secev_root_commits` 是從 `_secev_project_id` 抽出來的。它放在原函式旁邊,簽名是 `(repo_root, tip, deadline=None)`,照樣走 `_secev_git`,原函式改成呼叫它。對照 file: `scripts/lumos:11460`、`scripts/lumos:11466`。
- `_fr_project_id` 呼叫 `_secev_*` 的做法修前就有(原本呼叫 `_secev_project_id`),這次只是換成抓整組根提交。退路仍走 `_lens_git`,回傳仍是「種類加值」的 tuple。對照 file: `scripts/lumos:55873`。
- `_fr_print_cands`、`_fr_print_registered`、`_fr_print_pending` 多收一個 `repo_root`,放在第一個參數,由同一群的 `cmd_finding_rules_*` 往下傳,沒有跨層直呼。對照 file: `scripts/lumos:55737`、`scripts/lumos:56001`、`scripts/lumos:56332`。
- 舊格式報告先縮短長空白,是在 `_fr_legacy_text` 這個轉接層做記憶體內的前處理,沒有改到共用的 `normalize_report_text`。對照 file: `scripts/lumos:55314`。

**第二問:命名與錯誤處理。一致。**

- 新函式名 `_secev_root_commits`、`_fr_repo_flag` 跟各自那一群的前綴一致。`_fr_repo_flag` 的形狀(回傳帶前導空白的字串、直接接在指令後面)和鄰居 `_fr_also_flags` 相同,file: `scripts/lumos:55989`。
- 引號用的是 `_sh_quote`,file: `scripts/lumos:479`。
- 問不到根提交時回空清單,再退回下一種識別法,跟原本一樣。
- `_anchor_repo_root` 失敗時仍是印「擋下」到 stderr 後回 None,file: `scripts/lumos:46698`。
- 擋下訊息仍走 `_fr_err`,輸出仍走 `_fr_out`;記帳方式沒有改。
- 「審查出處不用帶 --from」那個檢查只是往後移,錯誤的回傳形狀不變。

**第三問:有沒有第二種做法。沒有算數的。**

逐支搜過同類既有函式:

- 抓根提交:全檔只有 `_secev_root_commits` 用 `--max-parents=0`,沒有重複。
- 長空白前處理、`expandtabs(4)`:沒找到同功能的共用函式;`expandtabs` 的用法跟別處一致。
- `_cwd_repo_root` 與 `_fr_repo_flag`:見下面兩條 ⚠。

⚠ **一:`_cwd_repo_root` 跟既有函式功能重疊。交編排者判,不算發現。**

- 引句:「def _cwd_repo_root():」
- 不帶參數的 `_cochange_repo_root(None)` 做的是同一件事:從目前目錄往上找第一個有 `.git` 的資料夾,沒有就回 None。file: `scripts/lumos:84828`。
- `_secinv_repo_root(Path.cwd())` 也等效,file: `scripts/lumos:8397`。
- `_enforcement_root` 走同一個迴圈,但找不到時退回目前目錄,file: `scripts/lumos:48785`。另有幾處指令是把同一段迴圈直接寫在函式裡。
- 不判 major 的理由:它是把 `_anchor_repo_root` 原本內嵌的迴圈抽成有名字的函式,判法沒變,整份檔裡的實作份數沒有增加。若編排者照「檔案裡已有同功能的就算」從嚴,可以讓 `_cochange_repo_root` 的無參數分支改呼叫 `_cwd_repo_root()`,收成一份。
- 歸因:修補新抽的;重複的那幾份修前就有。

⚠ **二:`_fr_repo_flag` 接 `--repo` 的方式。只是提請留意,不算發現。**

- 引句:「return "" if same else " --repo " + _sh_quote(str(repo_root))」
- 它只在目前目錄找不到同一個專案時才接 `--repo`。檔內其他會印 `--repo` 的地方多半一律接(file: `scripts/lumos:13151`、`scripts/lumos:31514`、`scripts/lumos:97061`),更多指令則完全不接。條件式省略在檔內我沒找到先例。引號方式與 `_fr_also_flags` 相同,結構沒有問題。
- 另有一支 `_codeloop_path_arg`,遇到路徑帶控制字元會改印佔位字,file: `scripts/lumos:96966`。這裡沒用它,而 `_fr_out` 印出時會消毒,極端路徑下印出的指令可能指到別的字串。多數既有指令也只用 `_sh_quote`,所以我不列為不一致。
- 歸因:修補新寫。

不對齊共 0 條,其中 major 0 條
===報告結束===
