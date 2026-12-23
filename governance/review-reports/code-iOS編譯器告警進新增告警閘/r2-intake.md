# 代碼審 r2 收貨紀錄

審的範圍:871231f4a76988c15be00e03790b9b2a4e083a7b..ed143ec649b34d0dc3b52f54a9493d13a06ea29d(快照 `r2-snapshot.patch` 由這兩版產生)。七席全到齊才開始改程式。邊界席第 3 行的總結句格式不合,退回該席自己改寫重交,存檔用重交的那一份。

資安與架構對齊兩席沒有發現,報告裡沒有引句是正常的。

## 重現

| id | 席位 | 命令或查證 | 輸出 | 判定 |
|---|---|---|---|---|
| c21 | 正確性 F1 | 環境帶 `GIT_CONFIG_COUNT`、`GIT_CONFIG_PARAMETERS`,看假的 xcodebuild 拿到什麼(`t_xcodebuild_sarif_git_env`) | 修前兩個都不見,測試紅 | HIT |
| c22 | 正確性 F2 | 第二次列程序表時丟 KeyboardInterrupt(`t_kill_run_tree_interrupted_still_kills`) | 修前只送出暫停、沒有任何結束訊號,測試紅 | HIT |
| b21 | 邊界 F1 | 讀 `_xcb_build` 的離開碼與 help、07 子檔兩處文字 | 結果檔讀不到時有寫報告也回 2,文字說做不出報告才 2 | HIT |
| b22 | 邊界 F2 | 同 c21 | 同 c21 | HIT |
| b23 | 邊界 F3 | 看 `t_lint_project_uncovered_other_command` 的案例 | 只有兩版都交、兩版都沒交,沒有只交一版 | HIT |
| i21 | 整合 F1 | 同 c21 | 同 c21 | HIT |
| i22 | 整合 F2 | 同 b21 | 同 b21 | HIT |
| i23 | 整合 F3 | 讀比對用的身分:規則、檔、那一行的文字 | 兩個開頭相同的 `#Preview` 身分相同,不限同一個 | HIT |
| s21 | 資源 F1 | 同 c22 | 同 c22 | HIT |
| s22 | 資源 F2 | 同 c21 | 同 c21 | HIT |
| g21 | 通才 F1 | 同 c21 | 同 c21 | HIT |
| g22 | 通才 F2 | 報告資料夾名用拆開寫法的 `Café`(`t_xcodebuild_sarif_build_dir_paths`) | 修前套件告警留在報告裡,測試紅 | HIT |
| g23 | 通才 F3 | 同 b21 | 同 b21 | HIT |

證據包那一筆(E69b5ea68c64f,開檔沒關)判誤報:用 `with` 開、讀完即關。

機檢:test-gap 邊界-sonnet#F3
機檢:unicode-norm 通才-sonnet#F2

## 是不是第一輪修補造成的

- c21、b22、i21、s22、g21:是。修補前沒有動環境,修補後才拿掉這兩個變數(整合、通才兩席有兩版對照)。
- c22、s21:是。先停住再殺是修補加的,修補前沒有停住這一步。
- g22:是。修補前拆開寫法的資料夾會濾掉套件告警(通才席有兩版對照)。
- b21、i22、g23、i23:是文字。那兩句是修補時新寫的。
- b23:不是。涵蓋分流在第一輪被審的版本就有,當時就缺這個案例。

## 根因分組、出處清單與選例

- G1 git 變數多清兩個(c21、b22、i21、s22、g21)。出處:`_git_foreign_env` 一處,只有 `_xcb_build` 用。
  - 原問題:兩個設定變數要傳到 xcodebuild;保留:`GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 照拿掉。
- G2 停住與結束之間沒有保底(c22、s21)。出處:`_kill_proc_group`、`_kill_freeze_tree`。
  - 原問題:列到一半被打斷,已經停住的照殺、中斷照丟;保留:沒帶標記的呼叫端只收自己那一組。
- G3 檔名寫法只轉一邊(g22)。出處:`_xcb_items` 比建置資料夾那一處。同族看過:`_xcb_macro_sites` 與 `_xcb_as_listed` 兩側都轉了;涵蓋清單照磁碟寫法,由閘比對。
  - 原問題:資料夾名是拆開寫法時套件告警不收;保留:合併寫法與純英數照舊。
- G4 只有一版交涵蓋清單沒有案例(b23)。出處:`_lint_project_collect`。程式本來就對,只補測試。
- G5 文字(b21、i22、g23、i23)。出處:help 字串、07 子檔、swift-idioms 的〈編譯器告警〉。

## 先查世界

- G1 `PRIOR-ART:` git 自己進子專案跑指令時,用同一份變數清單,但留下這兩個設定變數(v2.52.0 的 run-command.c,函式 `prepare_other_repo_env`:https://github.com/git/git/blob/v2.52.0/run-command.c )。採用同一個例外。這是同一組變數連兩輪被點,但本輪沒有重大,方向行不必填。
- G2 `PRIOR-ART:` Python 自己在 Ctrl-C 時也先給子程序收尾、再把中斷往上丟(https://bugs.python.org/issue25942 );Chromium 的 gclient 在 Ctrl-C 時補殺還活著的子程序(https://codereview.chromium.org/14759006/ )。採用同一個形狀:收尾放在 finally。沒查到有人專門寫「停住之後被打斷」這一種(查過的詞:KeyboardInterrupt、SIGSTOP、process tree cleanup interrupted)。
- G3 沿用第一輪查的:兩邊轉成同一種寫法再比(https://eclecticlight.co/2021/05/08/explainer-unicode-normalization-and-apfs/ )。
- G4、G5:測試缺口與文字,不查。

## 修補自己的驗證

改壞測試的統計在 `r2-repro.txt`。
