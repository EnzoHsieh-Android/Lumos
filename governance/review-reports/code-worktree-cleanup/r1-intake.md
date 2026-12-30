# r1 收貨

七席全部交回才收;`git reflog` 與 `git status` 沒有席位動過。引句:整合席 F2 一句是改寫過的、錨不到,下面另行重現後採信;其他全數錨定。
模型核對:七席逐字稿的回答都是 claude-sonnet-5-6。沒派外家,結論只代表單一家族視角。

## 重現表

| 編號 | 誰報的 | 一句 | 重現 |
|---|---|---|---|
| a1 | 資安 F1、邊界 F1、架構對齊 F1、整合 F3 | 帶著 GIT_DIR 清殘骸時問到目前這個 repo:別人上鎖的樹被刪、自家登記沒解除 | HIT,`t_wtclean_sweep_asks_the_right_repo` 修前 6 條紅 |
| a2 | 邊界 F5 | 鎖讀不到時當成沒上鎖 | HIT,同上那支「鎖讀不到」 |
| b1 | 資源 F1、通才 F1、邊界 F2、整合 F5 | 舊 git 收不掉上鎖的樹,每跑一次多一筆 | HIT,自己另編 git 2.17.1 實跑也中;修前 `t_wtclean_old_git_still_works` 紅 |
| c1 | 資安 F2、邊界 F3、通才 F2、正確性 F1 | 原文守衛漏:執行檔放變數、清單交給包一層的函式、整串字帶路徑、JS 陣列 | HIT,新考題修前漏 9 種 |
| c2 | 正確性 F3 | shell 裡逐筆移除不擋、換行接續漏 | HIT |
| c3 | 整合 F1、正確性 F2、邊界 F4 | 守衛沒掃安裝腳本與精簡版 | HIT,前置斷言列出缺的檔 |
| d1 | 正確性 F4 | 清殘骸認「初始化中」鎖的分支沒測試 | HIT,拿掉照綠 |
| d2 | 正確性 F5、整合 F4 | git 的「初始化中」有翻譯,中文語系永遠不收 | HIT,對過 git v2.51 的兩份中文 po 檔 |
| e1 | 資源 F2 | 照保留標記的話刪資料夾,登記會留著 | HIT(讀碼確認) |
| e2 | 架構對齊 F2 | 自己開 subprocess,沒用既有的 git 包裝 | HIT |
| f1 | 整合 F2 | 原本停在別的分支已有的提交時,救回步驟停錯地方 | HIT:舊步驟停在主線最新、撈不到東西;指定原提交後狀態乾淨 |
| f2 | 整合 F6 | 三篇計劃還寫著整批清理 | HIT |
| f3 | 架構對齊 F3 | 新筆記沒登記自己管主程式 | HIT |
| f4 | 架構對齊 F4 | 沒有計劃筆記、驗證紀錄沒掛系統 | HIT;處置見下 |

證據包那一筆(`Ecf8ba2b6cebf`)七席都判誤報:那是說明文字裡的「鎖」,且併發類在本 repo 範圍外。

## 先查世界

- a 組 PRIOR-ART:git 的 githooks 文件要掛鉤碰別的 repo 前先清 `git rev-parse --local-env-vars` 列的變數,專案已有 `_git_foreign_env`,直接接上。https://git-scm.com/docs/githooks
- b 組 PRIOR-ART:git 2.17.1 原始碼的 remove_worktree 遇到鎖一律拒絕,而且只收全名 --force;採用「移除不成 → 解鎖 → 再移除」。https://mirrors.edge.kernel.org/pub/software/scm/git/
- c 組 PRIOR-ART:查 semgrep 與 datadog 的 subprocess 規則,都從「認出呼叫」出發,semgrep 2022 年拿掉了對包一層函式的實驗支援;我們的情形剛好相反(字很少見、認呼叫會漏),所以改成看子指令字樣加放行清單,不認執行檔。https://semgrep.dev/docs/cheat-sheets/python-command-injection https://docs.datadoghq.com/security/code_security/static_analysis/static_analysis_rules/

## 修法(依根因)

- a:一條規則——是工作樹、但判不出是自己的或讀不到鎖,就不動;問之前拿掉那組變數。
- b:收尾集中成一支「解除登記」;2.17 以前解了鎖留著,git 自己回收得掉。
- c:不再要求先認出 git;字串會把 f 字串與加號接起來看;檔案清單問 git,不列資料夾名單。
- d:三個字都認,逐個有測試。
- f4:這次是修 bug,沒有另立計劃;把「借用了什麼、什麼時候撤、每個機制的出處」寫進系統筆記的〈依據來源〉,驗證紀錄補掛系統。代裁,待複核。

## 修補自己的驗證

改壞 22 處(收尾 15、守衛 7),跑對應的測試。第一次有 3 處沒紅:解鎖後不再移除、用縮寫 -f、清殘骸後不解除資料夾已不在的。補 `t_wtclean_vanished_leftovers` 後三處都紅,全部 22 處會紅。
真的 2.17.1:正常三次、強殺殘骸(資料夾在與不在)都收乾淨,使用者的登記照常能用。

機檢:test-gap 正確性-sonnet#F4,資源-sonnet#F1
機檢:dup-impl 架構對齊-sonnet#F2
