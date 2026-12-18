# 第二輪配對案例(待驗範圍,不是結論)

修前 d1bd291bff67e44c94492eaca531a5adc400ec69 → 修後 17dd6b19c59a862552a66fb3fec49296b9470d58。案例只是待驗範圍;審查員自己在兩版上查證,可以補案例。

| 組 | 角色 | 待驗行為 | 出處 | 案例入口 |
|---|---|---|---|---|
| G1 | repair | git 根的資料夾名以換行結尾時,站在它的子資料夾問站錯資料夾判定,要回那個 git 根 | `_git_line` 的說明(取 git 路徑只去 git 自己加的那一個換行);`t_git_toplevel_keeps_dir_name_trailing_newline` 的結構守衛 | `t_e2e_wrong_root`(資料夾名以換行結尾那一條)、`t_git_toplevel_keeps_dir_name_trailing_newline` |
| G1 | preserve | 一般路徑(含空白、中文)的 git 根照舊認得;不是 git 專案、git 根沒有設定檔照舊不擋 | 計劃預期值表 S3 | `t_e2e_wrong_root` 其餘各條 |
| G2 | repair | 站在子資料夾跑 history,擋下訊息的「這裡」印實際路徑 | 另外五個子指令的既有寫法 | `t_e2e_wrong_root`(六支都印實際路徑那一條) |
| G2 | preserve | history 的 --last 驗證仍在最前面;在 git 根跑 history 照舊列紀錄或說還沒有紀錄 | `_e2e_history_cmd` 的說明 | `t_android_e2e` 系列裡驗 history 的測試、`t_e2e_wrong_root`(在 git 根不擋) |
| G3 | repair | 在檔案系統上認建置根抽成一支具名函式(行為不變) | 認模組那一帶的既有寫法(`_gradle_has_build`) | `t_android_build_texts_build_root`(直接呼叫的兩條) |
| G3 | preserve | 帶 nested_roots 的掃描結果(預期值表 S1 各列)、不帶時的結果(S7)都不變;設定檔是符號連結不算建置根 | 計劃預期值表 S1、S7 | `t_android_build_texts_build_root` 其餘各條、`t_lint_android_ci` |

未覆蓋:設定檔是其他特殊檔(裝置檔、socket)沒有案例,只驗了具名管道與資料夾。
