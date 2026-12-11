# r2 收貨紀錄(秘密掃描與套件弱點接進推送前,設計審第二輪)

2026-12-09,六席(正確性、邊界、整合、回滾、威脅、架構對齊,都是同一家模型)。42 條;席位標成 major 而且 blocking 的 17 條、minor 25 條。席報告是同目錄六份 `r2-` 開頭的檔,原樣沒動。這一輪被審的那一版凍結在 `r2-snapshot.md`。折入後的計劃在 `docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md`。

編號:正=正確性、邊=邊界、整=整合、回=回滾、威=威脅、架=架構對齊;後面是報告裡的號(a1、a2…)。

結果:42 條全部機械重現到(HIT 42、MISS 0),全部折入。沒有放行、沒有重現不到的。

## 編排者定的方向

編排者把 42 條分成 11 組(G1 到 G11)並各給一個方向,寫明「實測站不住就照實回報並改」。折入代理照做的 10 組、改了的 1 組(G5 的「筆數相等」改成「不可以少」),另有四處照實測調整了細節;都列在最後一節〈方向回報〉。每一個折入代理自己定的判斷列在計劃〈要人裁〉第 15 到 27 項,標「折入代理定、編排者依使用者『無人值守,你代簽』授權代裁,待使用者複核」。

## 逐條去向(42 列)

「怎麼重現」欄:「段」指 `r2-evidence/` 的第幾段(每段一份指令、一份輸出);「讀碼」指對照主線的程式或筆記原文,沒有東西可跑。席位的「觀察」與「判準」分開驗——觀察重現到、但判準沒有照用的,在欄裡寫明。等級欄的 ★ 是席位標成 blocking 的。類別欄是 finding-kind(這一輪被審的是設計文件,沒有程式,所以沒有 code)。

| 編號 | 席 | 等級 | 根因組 | HIT/MISS 與怎麼重現 | 類別 | 去向 | 折在計劃哪一節 |
|---|---|---|---|---|---|---|---|
| 正a1 | 正確性 | major ★ | G2 | HIT。讀快照的判定順序:第 1 步「不是提交 → 沒掃」排在第 2 步讀設定之前;讀掛鉤:逐 ref 無條件呼叫 | spec | 折 | 範圍 1〈判定的順序〉;S11、S69 |
| 正a2 | 正確性 | minor | G3 | HIT(引句太短,機械重現後才採信)。第 6 段第一項:被擋的推送之後遠端沒動,第二次推送的基準還是原來那一版、照樣被擋 | spec | 折 | 範圍 1〈設定〉「放寬什麼時候算數」;出路第 4 條;S40 |
| 正a3 | 正確性 | minor | G7 | HIT。第 7 段:把五行訊息交給 `_say_block` 印成一行;40 筆命中時 3143 字被截成兩千字、放行指令不見 | spec | 折 | 範圍 1〈擋下訊息怎麼印〉;S1、S72 |
| 正a4 | 正確性 | minor | G11 | HIT。讀碼:`t_lwt_r2_placeholder_one_core` 測的是佔位符只有一種傳法,測不到「不給新參數時行為不變」 | spec | 折 | S49 換成新測試、原測試改綁 S87 |
| 正a5 | 正確性 | minor | G4 | HIT。第 6 段第三項:遠端舊值全零或本機找不到時,兩點範圍 git 直接失敗 | spec | 折 | 範圍 1〈叫法〉;S79 |
| 邊a1 | 邊界 | major ★ | G1 | HIT。第 1 段:`diff.orderFile` 指到不存在的檔時第一輪的數法數到 0(→「沒有要掃的」放行);`log.showRoot=false` 時少算根提交。新數法都不受影響(第 2 段十種一起開) | spec | 折 | 範圍 1〈要掃哪些提交〉「lumos 自己數兩個數」;S55 |
| 邊a2 | 邊界 | major ★ | G1 | HIT。第 1 段:強制上色時工具 0 筆、離開碼 0;`format.pretty`、`log.date` 時提交欄空的、工具說 0 筆;訊息沒有任何提示 | spec | 折 | 範圍 1 的 14 個參數表;〈怎麼判讀〉多印的那一句;S54、S56 到 S60 |
| 邊a3 | 邊界 | major ★ | G3 | HIT。第 6 段第二項:開閘前切出去的分支,被推那一版、遠端舊值那一版、分岔點那一版都沒有鍵 | spec | 折 | 範圍 1〈設定〉讀三版取最嚴;S70 |
| 邊a4 | 邊界 | major ★ | G4 | HIT。第 6 段第三項(同正a5);讀掛鉤:離開碼 2 走「其他非零 → 放行」那一支 | spec | 折 | 範圍 1〈叫法〉;範圍 2〈離開碼對映〉;S79、S11 |
| 邊a5 | 邊界 | minor | G9 | HIT。第 6 段第四項:淺層複製後加一筆,集合差算 2 筆、掃出遠端早就有的 2 把;排除邊界後 1 筆、0 命中 | spec | 折 | 範圍 1〈要掃哪些提交〉「另外兩種也排除」;〈照實講的限制〉;S75 |
| 邊a6 | 邊界 | minor | G6 | HIT(觀察:快照寫問版本逾時歸沒檢查,跟掃描逾時擋下不同)。判準沒有照用:席位建議兩種逾時一致;實測版本指令約 11 毫秒(第 5 段),它不看這次推送的內容,所以維持沒檢查、加重試一次並寫明理由 | spec | 折 | 範圍 1〈版本〉;S22;〈要人裁〉第 19 項 |
| 整a1 | 整合 | major ★ | G1 | HIT。第 1 段:`diff.noprefix` 檔名少第一層、`log.abbrevCommit` 提交欄 7 碼、`diff.renames=false` 重報;第 3 段:14 個參數逐一拿掉各自壞回去 | spec | 折 | 範圍 1 的 14 個參數表;〈怎麼判讀〉提交編號要 40 碼;S54、S60 到 S63、S37 |
| 整a2 | 整合 | major ★ | G5 | HIT。第 4 段:真工具每一行開頭是時間;照字面比行首是不是 `ERR` 命中 0 行、先剝時間再比 2 行;用行首錨筆數行讀不到 | spec | 折 | 範圍 1〈怎麼判讀〉「讀工具輸出的方法只有一種」;條款前言(假工具帶時間);S4 |
| 整a3 | 整合 | major ★ | G8 | HIT。讀碼:`_gov_routes_local` 只把登記在 `_GOV_LOCAL_PAIRS` 而且不是硬擋的事件寫進本機帳;沒登記的每筆都寫進追蹤中的那一本 | spec | 折 | 範圍 1〈治理帳〉的表;S77、S6、S82 |
| 整a4 | 整合 | minor | G9 | HIT。第 7 段:只接 SIGTERM 時收到 SIGHUP,lumos 死、工具活著、收尾沒跑;同一個處理器也接 SIGHUP 就收得掉 | spec | 折 | 範圍 1〈怎麼叫工具〉`_lint_wt_begin` 那一條;S45、S41 |
| 整a5 | 整合 | minor | G11 | HIT。讀碼:`_lint_waivers_split` 回三份,`t_gov_stats_choice_dedup` 照三份解包;快照的 S52 綁的是另一支 | spec | 折 | 範圍 3(不動回傳形狀、另開一支);S83 |
| 整a6 | 整合 | minor | G11 | HIT。讀碼:檢查型錄〈資安涵蓋〉三句、技能主檔、掃描參考檔末句、bound-tests-gate 兩處寫死的閘數,快照的範圍 4 都沒列 | spec | 折 | 範圍 4;S47 |
| 整a7 | 整合 | minor | G2、G4 | HIT。兩點分開:第 1 點(掛鉤模式起點)同正a5;第 2 點(手動模式沒開時一片靜默、沒開的專案也被擋)同正a1 | spec | 折 | 範圍 1〈叫法〉〈判定的順序〉第 2 步;S69、S79 |
| 整a8 | 整合 | minor | G7 | HIT。第 7 段:6000 筆命中,工具 0.16 秒;逐筆用 git 讀行約兩分鐘(席位量到 108 秒,這次 123 秒);一個批次程序 0.09 秒 | spec | 折 | 範圍 1〈指紋〉批次讀、算進時間上限;〈擋下訊息怎麼印〉清單上限;S72、S73 |
| 整a9 | 整合 | minor | G8 | HIT。讀快照:「命中擋下連續 12 週是 0」與「同期新放行多過 5 筆」幾乎不會同時成立;REVISIT 的判準是另一個式子 | spec | 折 | RETIRE-IF 第一條;〈實務隱患〉下面的 REVISIT |
| 整a10 | 整合 | minor | G11 | HIT。讀碼:`Systems/secret-scan` 有一條綁這份計劃狀態的回頭條件,快照的落地順序沒提 | process | 折 | 範圍 4「A 的計劃」那一條末;落地順序第 3 步 |
| 整a11 | 整合 | minor | G11 | HIT。讀碼:`_lint_spawn` 的決策在 pitfalls-code-loop、`_lint_wt_begin` 的在 hook逾時預算;A 的 RETIRE-IF 有一句要刪手動步驟 | process | 折 | `lands_in` 補五篇;範圍 4「家」;〈依據來源〉;A 的計劃那一句已改 |
| 回a1 | 回滾 | major ★ | G2 | HIT(同正a1);另確認第 3 步環境變數也排在「不是提交」之後,逃生口對它無效 | spec | 折 | 範圍 1〈判定的順序〉;S69 |
| 回a2 | 回滾 | major ★ | G9 | HIT。第 6 段第五項:6 個 tag 首推新遠端,各算 4、5、6、7、8、8 筆(聯集 8、合計 38);推 tag 不產生遠端追蹤分支 | spec | 折 | 範圍 1〈時間〉總上限與狀態檔;〈要掃哪些提交〉排除掃完的頂端;S74、S84 |
| 回a3 | 回滾 | minor | G3 | HIT。第 6 段第一項(同正a2):改成 warn 之後再推,照樣照 block 判 | spec | 折 | 出路第 4 條明寫救不了這一次;掛鉤出路段;S1、S40 |
| 回a4 | 回滾 | minor | G2 | HIT。讀快照:回退第一段沒寫離開碼、讀不讀設定、帳的種類 | spec | 折 | 〈回退〉第一段;S85 |
| 回a5 | 回滾 | minor | G11 | HIT。讀快照:回退第二段「不會有任何提示」對只還原 lumos 的機器不成立;提醒句叫人更新、而更新拿到的是拿掉之後的版 | spec | 折 | 〈回退〉第二段;範圍 2〈新舊版本混用〉的提醒句;S42 |
| 回a6 | 回滾 | minor | G7 | HIT。讀碼:`_lint_waive_ack` 帶 `--all` 時不分前綴全標,問句寫「新增告警放行」 | spec | 折 | 範圍 3;S78、S44 |
| 回a7 | 回滾 | major ★ | G6 | HIT(觀察)。第 5 段:`-c` 指到少一句的設定檔 → 掃了 2 筆、沒有洩漏、離開碼 0。判準部分照用:不靠那支設定檔了(不帶 `-c`);最低版本沒有下載舊版實跑,改讀 8.19.0 的原始碼核對旗標 | spec | 折 | 範圍 1〈怎麼叫工具〉固定參數與固定環境;〈版本〉;S23;〈要人裁〉第 18、27 項 |
| 回a8 | 回滾 | minor | G2 | HIT。本機量到 lumos 啟動約 1.1 秒(席位量到 1.1 到 2.0 秒);讀掛鉤:Room 守衛與存量漂移也是逐 ref 無條件呼叫。判準沒有照用:席位建議掛鉤先用便宜的判斷跳過;設定改成看三版之後那個預判會把邊a3 的洞開回來,所以只照實寫成本 | spec | 折 | 範圍 1〈時間〉末條;範圍 2;〈實務隱患〉守衛面;〈要人裁〉第 26 項 |
| 威a1 | 威脅 | major ★ | G5 | HIT。第 4 段:把最舊那筆的物件檔移走,兩行錯誤、離開碼 0、0 命中;工具說的筆數小範圍不穩(0 或 1),疊 200 筆時穩定是 200(lumos 數 201) | spec | 折 | 範圍 1〈怎麼判讀〉筆數不可以少、先剝時間;S4、S68 |
| 威a2 | 威脅 | major ★ | G10 | HIT。第 7 段:UTF-8 與 Latin-1 報得出,UTF-16 三種都沒報 | spec | 折 | 〈摘要〉限制;〈照實講的限制〉;範圍 1〈UTF-16 的檔只提醒、不擋〉;S76 |
| 威a3 | 威脅 | major ★ | G3 | HIT。第 6 段第二項(同邊a3):只有遠端主線的本機追蹤版有那個鍵 | spec | 折 | 範圍 1〈設定〉;S70 |
| 威a4 | 威脅 | major ★ | G1 | HIT。第 1 段:`color.ui=always` → 「0 commits scanned」、離開碼 0;第 3 段:拿掉 `--no-color` 就壞回去 | spec | 折 | 範圍 1 的 14 個參數表;S54、S56、S57 |
| 威a5 | 威脅 | major ★ | G7 | HIT(引句太短,機械重現後才採信)。第 7 段:檔名 `x;touch PWNED;.env` 與帶 `$(…)`、反引號的,工具原樣回報;`_out_clean` 不加引號、`_lint_waive_cmd` 會加 | spec | 折 | 範圍 1〈擋下訊息怎麼印〉清單每一筆兩行;〈照實講的限制〉引號只對 POSIX;S71 |
| 威a6 | 威脅 | minor | G9 | HIT。第 7 段:帶 `--redact` 的報告,提交訊息那一欄有權杖原文;快照沒寫暫存資料夾的位置與權限 | spec | 折 | 範圍 1〈怎麼叫工具〉暫存資料夾;〈照實講的限制〉末條;S24 |
| 威a7 | 威脅 | minor | G8 | HIT。讀快照:回頭條件靠「線上檢查標紅」數繞過次數,而線上檢查不跑這一道;乾淨又不記帳 | spec | 折 | 〈摘要〉下面第二條 REVISIT;範圍 1〈治理帳〉乾淨也記(本機帳) |
| 架a1 | 架構對齊 | major ★ | G11 | HIT。讀碼:`_lint_spawn` 的第二個參數就是子程序的工作目錄(`_choice_sg_run` 已傳暫存資料夾);`_lint_wt_resolve_tool` 拿同一個參數判「落在專案裡」 | spec | 折 | 範圍 1〈怎麼叫工具〉(只加兩個參數、先拿專案根解路徑);〈自建的機制〉;S49、S87 |
| 架a2 | 架構對齊 | minor | G9 | HIT。讀碼:`_choice_sg_run` 已有開程序、等到上限、逾時收群組、例外也收、最後取消登記的完整一段 | spec | 折 | 範圍 1〈怎麼叫工具〉等待迴圈抽成共用;S80、S81 |
| 架a3 | 架構對齊 | minor | G8 | HIT。讀碼:新增告警閘已用 `relax-deferred`、Room 守衛已用 `skipped` | spec | 折 | 範圍 1〈治理帳〉的表(只有沒掃新立種類);S40、S77 |
| 架a4 | 架構對齊 | minor | G4 | HIT。讀碼:Room 守衛與漂移檢查把 `--diff` 左邊交給 `_push_range_start`;快照的推送模式不用它算範圍、也沒寫明 | spec | 折 | 範圍 1〈叫法〉(寫明左邊只當設定的基準、`--help` 要寫) |
| 架a5 | 架構對齊 | minor | G11 | HIT。讀快照開頭欄位:`lands_in` 只有四篇,沒有安全證據閘;選擇點呼叫端沒有 [keeps] | process | 折 | `lands_in`;S80、S81 |

## 根因分組

| 組 | 一句話 | 條目 | 統一規則 |
|---|---|---|---|
| G1 ★ | git 的設定會把工具讀到的輸出改掉 | 邊a1、邊a2、威a4、整a1 | 交給工具的 `git log` 用參數逐一釘死(14 個);lumos 自己只用底層指令;沒釘到的靠筆數對照接 |
| G2 | 判定順序:還不知道閘開沒開就先擋人 | 正a1、回a1、整a7(第 2 點)、回a8、回a4 | 先看參數、設定、環境變數,才做會擋人的事 |
| G3 ★ | 設定讀哪一版 | 威a3、邊a3、回a3、正a2 | 三版取最嚴;放寬要上了遠端主線才算數 |
| G4 | 推送前模式的起點 | 正a5、邊a4、整a7(第 1 點)、架a4 | 推送前模式不驗遠端舊值,它只當設定的基準 |
| G5 ★ | 掃了一部分卻回報乾淨 | 威a1、整a2 | 先剝色碼與時間再認錯誤行;工具的筆數不可以比 lumos 數的少 |
| G6 | 工具的版本與設定來源 | 回a7、邊a6 | 不帶 `-c`、清掉兩個環境變數;問版本逾時重試一次 |
| G7 | 印給人的東西 | 威a5、正a3、整a8、回a6 | 放行指令用既有函式產生;多行分開印、出路在前、清單有上限;批次讀檔;整批標看過不含秘密放行 |
| G8 | 治理帳與回頭條件 | 整a3、架a3、威a7、整a9 | 機器狀態與例行通過進本機帳;種類名沿用既有;回頭條件改成帳上數得出來的式子 |
| G9 | 時間與資源 | 回a2、整a4、架a2、邊a5、威a6 | 整次推送一個總上限、幾個 ref 共用狀態檔;沿用既有等待迴圈;SIGHUP;淺層邊界;暫存位置寫死 |
| G10 | UTF-16 | 威a2 | 寫成限制;帶記號的印提醒 |
| G11 | 沿用與文件落點 | 架a1、架a5、正a4、整a5、整a6、整a10、整a11、回a5 | 只加真正缺的參數;不改既有函式的回傳形狀;落點與同步清單補齊 |

標 ★ 的三組跟第一輪同類(第一輪的 A、B 組是「看起來掃過其實沒掃」,C 組是「專案設定把工具悄悄關小」,F 組是「設定讀哪一版、放寬何時生效」),而且這一輪有 major。

## 先查世界

修之前查的(2026-12-09;網頁內容只當資料;查詢字串沒有放專案名、路徑或個人資訊)。每組一行,★ 的組多一行方向。

- G1 ★ `PRIOR-ART:` git 官方把指令分成給人用的與給腳本用的兩層,後者原文「meant to be a lot more stable than Porcelain level commands, because these commands are primarily for scripted use」;`git log` 的每個輸出設定都有對應的命令列參數可以蓋掉(例:`--no-abbrev-commit` 原文「It also overrides the `log.abbrevCommit` variable.」;`-O` 原文「To cancel `diff.orderFile`, use `-O/dev/null`.」);環境變數 `GIT_CONFIG_GLOBAL`、`GIT_CONFIG_NOSYSTEM` 只管使用者層與系統層。pre-commit 框架自己呼叫 git 時每一個差異指令都明帶 `--no-ext-diff` 這類旗標,不靠使用者設定。工具的原始碼:log 參數照單一空白切、git 的錯誤輸出逐行印成錯誤行。 https://git-scm.com/docs/git-log ; https://git-scm.com/docs/git ; https://raw.githubusercontent.com/pre-commit/pre-commit/main/pre_commit/git.py ; https://raw.githubusercontent.com/gitleaks/gitleaks/v8.30.1/sources/git.go
  - `方向:對 — 外面的做法就是「自己要讀的 git 輸出,用參數把格式釘死、能用底層指令就用底層指令」,第一輪只釘了兩個是釘得不夠,不是形狀錯;環境變數那一層實測隔不掉版本庫的設定,不換過去。` 來源:https://git-scm.com/docs/git (兩層指令的說明)、https://raw.githubusercontent.com/pre-commit/pre-commit/main/pre_commit/git.py (每個呼叫明帶旗標)
- G2 `PRIOR-ART:` pre-commit 框架的單一掛鉤略過變數,原文「This allows you to skip a single hook instead of `--no-verify`ing the entire commit.」——略過與開關要在任何檢查之前生效;本工具既有的 Room 守衛 `_rg_precheck` 也是環境變數先判。 https://pre-commit.com/
- G3 ★ `PRIOR-ART:` GitHub 的程式碼擁有者檔用基準分支那一版,原文「pull requests use the version of `CODEOWNERS` from the base branch」(分支自己改掉不算數);GitHub 推送保護的開關在平台的倉庫設定裡,被推的提交改不到;GitLab 的推送保護開關在實例、群組、專案三層。 https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners ; https://docs.github.com/en/code-security/secret-scanning/enabling-secret-scanning-features/enabling-push-protection-for-your-repository ; https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/
  - `方向:對 — 外面一致的形狀是「守衛的開關不由被守的那一份內容單獨決定,看基準那一邊」;第一輪已經往這個方向走(看遠端舊值那一版),只是基準取得不夠——少了主線。補一版、取最嚴,不換形狀。` 來源:https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners 、https://docs.github.com/en/code-security/secret-scanning/enabling-secret-scanning-features/enabling-push-protection-for-your-repository
- G4 `PRIOR-ART:` git 官方:推送前掛鉤拿到的遠端值在新 ref 時是全零;pre-commit 框架在遠端值全零或本機找不到時改用「這個遠端還沒有的祖先」算範圍,不把它當錯。 https://git-scm.com/docs/githooks ; https://github.com/pre-commit/pre-commit
- G5 ★ `PRIOR-ART:` 同類工具修過同一種洞:TruffleHog 掃描途中出錯卻回離開碼 0,後來加了專用旗標 `--fail-on-scan-errors`(已合併的 PR)。GitHub 的推送保護對「沒掃完」照實寫成逾時放行、事後再掃;GitLab 原文「scan timeout occurs and GitLab accepts the push」——兩個平台都把「沒掃完」跟「乾淨」分開講。工具的原始碼:git 有錯誤輸出時只記成錯誤行,已知的幾種(改名偵測上限、自動打包)只當警告,不改離開碼。 https://github.com/trufflesecurity/trufflehog/pull/4476 ; https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/ ; https://raw.githubusercontent.com/gitleaks/gitleaks/v8.30.1/sources/git.go
  - `方向:對 — 「有錯誤就不算乾淨、另外自己對一次數」跟外面修這類洞的方向相同;第一輪壞在讀法(沒剝時間、只擋 0),不是形狀。對數那一條從「只擋 0」加嚴成「不可以少」,沒有照編排者給的「相等」(理由在〈方向回報〉)。` 來源:https://github.com/trufflesecurity/trufflehog/pull/4476 、https://raw.githubusercontent.com/gitleaks/gitleaks/v8.30.1/sources/git.go
- G6 `PRIOR-ART:` 工具官方的設定優先順序(`-c`、兩個環境變數、來源資料夾裡的設定檔,都沒有才用預設,README 原文「If none of the four options are used, then gitleaks will use the default config.」);8.19.0 那一版的原始碼裡這道閘用到的旗標與 `git` 子指令都在、設定載入也是同一個順序。 https://github.com/gitleaks/gitleaks ; https://raw.githubusercontent.com/gitleaks/gitleaks/v8.19.0/cmd/root.go ; https://raw.githubusercontent.com/gitleaks/gitleaks/v8.19.0/cmd/git.go
- G7 `PRIOR-ART:` Python 官方:`shlex.quote` 回傳可以安全放進殼層命令列的字串,但原文「only designed for Unix shells」;本工具既有的 `_lint_waive_cmd` 已經是先消毒再加引號。GitHub 推送保護的命令列說明:被擋之後要把秘密從它出現的每一筆提交裡拿掉,放行要選理由。 https://docs.python.org/3/library/shlex.html ; https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection/working-with-push-protection-from-the-command-line
- G8 `PRIOR-ART:` 本工具既有的兩本帳分流(`_GOV_LOCAL_PAIRS`:例行通過的事件只進本機帳);GitLab 的推送保護把「略過」留進稽核紀錄——要留在共用帳上的是人的決定,不是每次例行通過。 https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/
- G9 `PRIOR-ART:` Python 官方:`mkdtemp` 建的資料夾原文「readable, writable, and searchable only by the creating user ID」;pre-commit 框架在推送前階段對每個 ref 用「這個遠端還沒有的」集合差。同一次推送幾個 ref 共用狀態,借的是本工具掛鉤既有的 `--blocks-file`(只活在這次推送的檔)。 https://docs.python.org/3/library/tempfile.html ; https://github.com/pre-commit/pre-commit
- G10 `PRIOR-ART:` 微軟官方:Windows PowerShell 5.1 原文「`Out-File` and the redirection operators `>` and `>>` create UTF-16LE」;GitLab 的推送保護照實寫二進位檔不掃。 https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_character_encoding?view=powershell-5.1 ; https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/
- G11 `PRIOR-ART:` 沒有外面的東西可查——這一組是本工具自己的函式怎麼沿用、筆記落在哪一篇;依據是主線的程式與筆記原文(`_lint_spawn`、`_choice_sg_run`、`_lint_waivers_split`、[[Systems/pitfalls-code-loop]]、[[Systems/hook逾時預算]])。

## 修補因果

問題:這一輪的發現,哪些是第一輪的修補(`r2-repair.patch`)造成的?判法:看被點的那句話或那個機制,在那份差異裡是新加的(`+`)、還是修補前就有(差異裡有對應的 `-` 行,或跟那次修補無關)。

**第一輪修補造成的(32 條)**:

| 條目 | 第一輪修補加了什麼 |
|---|---|
| 正a1、回a1、整a7(第 2 點) | 新寫的八步判定順序,把「解出被推的那一筆」排第一 |
| 正a2、回a3 | 新加「同一次推送放寬照放寬前判」與「放寬從下一次推送起生效」那句 |
| 邊a3、威a3 | 新加「設定讀被推那一版、基準是遠端舊值那一版」(修補前沒寫讀哪一版) |
| 正a5、邊a4、整a7(第 1 點)、架a4 | 修補前起點不存在是「沒掃」(擋)、推送前不走 `--diff`;修補改成推送前也用 `--diff`、起點不存在是用法錯 |
| 邊a1 | 新加「lumos 用 `git log --raw` 數有內容的提交」 |
| 威a1、整a2 | 新加「`ERR` 或 `FTL` 開頭的錯誤行」與「筆數只擋 0」 |
| 邊a5 | 修補前淺層版本庫是「沒掃」;修補拿掉、改寫「不另外處理」 |
| 邊a6 | 新加問版本的 5 秒上限 |
| 回a7 | 修補前是拿掉工具的兩個環境變數;修補改成另外產生一支設定檔用 `-c` 明指 |
| 回a2 | 修補把逾時從「沒檢查」改成「沒掃、擋」,並新加「幾個 ref 各自計時」 |
| 回a8 | 修補把接法從塞進代碼審檢查改成掛鉤逐 ref 直接叫 |
| 回a4、回a5 | 新寫的兩段式回退與舊 lumos 的提醒句 |
| 回a6、整a5 | 新加 `secret:` 自成一桶、提醒行叫人跑 `--ack --all` |
| 正a3 | 新加「擋下走既有的單一出口 `_say_block`」 |
| 正a4 | 新加 S49 與它綁的測試 |
| 整a4 | 新加「收到 SIGTERM 也收尾」(只列了這一個訊號) |
| 架a1、架a2 | 新加「沿用 `_lint_spawn` 加三個選用參數」 |
| 架a3 | 新加「沒掃、沒檢查、放寬延後各用一個新種類名」 |
| 架a5、整a10、整a11(`lands_in` 那一半) | 修補把 `lands_in` 從含 pitfalls-code-loop 的清單縮成四篇、新開了帶回頭條件的家節點 |
| 威a6 | 新加〈照實講的限制〉末條「沒有秘密本體」 |
| 威a7 | 新加那條靠線上檢查標紅數繞過次數的 REVISIT |

**修補前就有、第一輪沒查到的(9 條)**:邊a2、威a4、整a1(只要用工具讀 `git log` 就有,跟第一輪改的叫法無關)、威a2(UTF-16 掃不到)、威a5(「檔名過消毒函式再印」與整行放行指令在修補前就有)、整a3(沒檢查記一筆在修補前就有)、整a8(逐筆用 git 讀行算指紋在修補前就有)、整a6(型錄與閘數那幾處修補前後都沒列)、整a9(撤除條件的式子修補只改了字)。

**判不出、兩邊各一半的(1 條)**:整a11——`lands_in` 那一半是修補造成的(上表);A 的 RETIRE-IF 那一句是 A 的計劃原本就有的,跟這次修補無關。

小結:42 條裡 32 條是第一輪修補帶進來的。原因看得出來:第一輪把範圍從五個入口縮成一個,等於整份重寫了一次(差異一千多行),新寫的句子沒有再被實測過一輪;其中 7 條(正a5 那一組、邊a5、回a7、回a2 的一部分)是修補把原本比較保守的做法(起點不存在就擋、淺層就擋、拿掉環境變數)換掉時換出來的。這一輪的對策是每一條新行為都附具體例、能跑的都跑過(`r2-evidence/`)。

## 自定的事(折入代理定、編排者依使用者「無人值守,你代簽」授權代裁,待使用者複核)

完整清單在計劃〈要人裁〉第 15 到 27 項。這裡只列跟編排者方向不同、或編排者沒有指定而折入時定下的:

1. 筆數對照是「不可以少」,不是「相等」(G5)。
2. 不加環境變數那一層隔離(G1;編排者要求評估)。
3. 不加「每次先掃已知樣本」(G6;編排者要求評估)。
4. 問版本逾時維持沒檢查,加重試一次(G6)。
5. 不在掛鉤加便宜預判(G2;編排者說「既有守衛沒這樣做就照實寫成本、不新增」,查了確實沒有)。
6. 基準那一版不再退到「跟主線的分岔點」,改成另看主線候選(G3)。
7. 沒檢查的 `skipped` 也進本機帳——跟 Room 守衛同名事件的去向不同(G8)。
8. 乾淨也記一筆(本機帳),為了讓繞過掛鉤的次數量得到(G8)。
9. UTF-16 提醒做了(G10;編排者說「便宜就做」,實測 300 支檔不到 0.1 秒)。
10. 命中清單上限 20 筆、提醒最多列 5 支檔(數字是折入代理定的)。
11. 多釘一個席位沒提到的 `--root`(`log.showRoot=false` 會讓根提交沒掃、第一輪的數法也跟著少算;折入代理實測時找到)。
12. 最低版本維持 8.19.0,依據是讀原始碼(規矩是不下載、不安裝工具,所以沒有實跑)。

## 方向回報

- **G5 推翻了編排者的「筆數相等」**:實測找到的不相等有兩向。工具少算的(物件讀不到 200 對 201、根提交沒掃、子模組被忽略 14 對 16)都是真的少掃;工具多算的(改名偵測被關掉時只改檔名的提交多算一筆)沒有少掃。把參數釘死之後 21 種提交與 25 筆一起掃兩邊都相等,但之後的 git 或工具版本只要多算一種,「相等」就會多一種擋到人的誤判,而且那種誤判沒有安全上的好處。所以定成「少了才擋、多了照實印」。編排者要相等的話改一個比較符號就好(計劃〈要人裁〉第 16 項)。
- **G1「評估環境變數層」**:評估了,不加。實測全域設定指到空檔、不讀系統層,對版本庫自己那一層的設定沒有用;逐鍵蓋掉有用但一樣是列舉。
- **G2「掛鉤便宜判斷」**:既有的兩段守衛沒有預判(查過),照編排者的方向不新增;另外多一個理由——設定看三版之後,「被推那一版沒有鍵」不代表沒開。
- **G6「查每個旗標的最低版本」**:做法是讀 8.19.0 那一版的原始碼(命令列定義那兩支檔),每個旗標與 `--log-opts` 都在。沒有下載那一版實跑。
- **G9「淺層邊界當已在遠端」**:照做。代價(推去另一個沒有那幾筆的遠端時邊界不掃)寫進限制。
- **G3 多出一個限制**:主線候選靠既有的 `_push_mainlines`,它只認遠端的預設分支、`main`、`master`;主線叫別的名字又沒設遠端預設分支的版本庫,第三版不存在,邊a3 的洞對它還在。寫進〈照實講的限制〉,條款 S70 第二列釘住這個行為。
- **回a2 多出一個限制**:推 tag 不產生遠端追蹤分支,所以只收 tag 的遠端每次推送都像新的;狀態檔只省得掉同一次推送裡的重複。寫進限制。
- **機制數量**:這一輪加了一個旗標(`--push-state`)、一個帳的種類(`not-scanned`)、本機帳兩筆登記、一個提醒(UTF-16)、一個清單上限;沒有新設定鍵。拿掉了三樣第一輪的東西(暫存設定檔與 `-c`、`_lint_spawn` 的工作目錄參數、基準退到分岔點)。每樣新增的「不加為什麼不夠」在計劃〈審計修正紀錄〉r2 段末。
