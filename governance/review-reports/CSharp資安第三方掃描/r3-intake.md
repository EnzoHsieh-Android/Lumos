# 設計審第三輪收貨(2026-12-08,六席)

六份席報告(同目錄 r3 開頭、sonnet 結尾)收回來之後的處理:每組修之前查了什麼、每條發現的重現結果、30 條各自的去向。條數照六份報告核過:正確性 3、邊界 4、整合 8、回滾 7、威脅 6、架構對齊 2,共 30 條;major 12(正F1、正F2、邊F1、邊F2、整F1、整F2、回F1、回F2、威F1、威F2、威F3、架1)、minor 18。id 是席名首字加報告內編號。

分組與處置方向是編排者定的(編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核)。實驗的原始輸出在暫存區(不保證留存),數字已存進驗證紀錄掃描工具那一篇的第八節。重現舊腳本的危險行為時,被當成「使用者真的 repo」的是臨時 repo,沒有在任何真的 repo 裡跑。

# 先查世界

第二輪把「讀設定值的自查」換成正向對照,方向沒有被這一輪推翻;被打穿的是對照的**腳本形狀**(H1):一行一行獨立的指令、固定名字的隔壁資料夾、複本只取已提交的內容。動手前先查殼層腳本「前一步失敗時不要往下做、臨時目錄怎麼取怎麼清」在手冊與通行寫法指南裡怎麼講,再逐組查。網頁內容只當資料;外部來源是讀網頁的子代理讀的,部分引句是轉述。

- PRIOR-ART:H1 對照腳本換成一整段失敗即停的區塊——(一)`set -e`(失敗即停)是殼層內建的做法,Bash 手冊與 POSIX 都有;但它有一串例外(條件式裡、`&&` 與 `||` 的左邊、管線中段的失敗不會讓殼層停),Greg's Wiki 的 BashFAQ 105 專門講不能把它當唯一的防線。採:第一句 `set -eu`,另外在寫檔與提交之前加明確的檢查(確認人在複本裡),不只靠它。(二)`cd` 失敗要處理(ShellCheck SC2164)、刪除用的變數要防空(SC2115 建議 `${var:?}`)。採:`cd` 都在失敗即停底下,清理寫成 `rm -rf "${tmp:?}"`。(三)臨時目錄用 `mktemp -d`、清理掛在 `trap … EXIT`(GNU coreutils 手冊、Bash 手冊的 trap 與訊號兩節、Greg's Wiki 的 SignalTrap、Google 的殼層寫法指南)。採:兩樣都用,另掛一個被中斷時走離開那條路的 trap。注意 POSIX.1-2024 沒有收 `mktemp`,所以區塊只保證在有這個指令的系統上能跑(macOS 與一般 Linux 都有)。(四)整段包在子殼層裡,`set -e` 與 `cd` 不會留在使用者的殼層(Bash 手冊 Command Execution Environment)。https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html ;https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html ;https://mywiki.wooledge.org/BashFAQ/105 ;https://www.shellcheck.net/wiki/SC2164 ;https://www.shellcheck.net/wiki/SC2115 ;https://www.gnu.org/software/coreutils/manual/html_node/mktemp-invocation.html ;https://www.gnu.org/software/bash/manual/html_node/Signals.html ;https://mywiki.wooledge.org/SignalTrap ;https://google.github.io/styleguide/shellguide.html ;https://www.gnu.org/software/bash/manual/html_node/Command-Execution-Environment.html
- 方向:對 — 「對照在拋棄式的複本裡做、假樣本不進真的 repo」有兩個以上獨立來源當成標準做法:GitLab 的推送保護教學叫人另開一個測試專案、用假權杖試( https://docs.gitlab.com/user/application_security/secret_detection/push_protection_tutorial/ );EICAR 測試檔的用法是放一個無害的樣本確認偵測有在作用( https://www.eicar.org/download-anti-malware-testfile/ );NIST SP 800-53 的 SI-3(6) 把「放已知無害的樣本驗證偵測機制」列成控制項( https://csf.tools/reference/nist-sp-800-53/r5/si/si-3/si-3-6/ )。腳本的寫法也有兩個以上獨立來源(Bash 手冊、ShellCheck、Google 寫法指南)。所以不換方向,只換腳本的形狀;`set -e` 的限度照 BashFAQ 105 補明確的檢查。
- PRIOR-ART:H1 套件稽核的對照——NuGet 官方文件寫鎖定模式有兩種開法(命令列旗標與 `RestoreLockedMode` 屬性),`NoWarn` 會把警告靜音;`dotnet package add` 在中央套件管理下的行為另有文件。採:還原時用 `-p:RestoreLockedMode=false` 蓋掉屬性式的鎖定;排查清單加 `NoWarn` 與屬性式鎖定;樣本用 `sed` 加進複本(中央套件管理時加在中央那支檔),不用加套件的指令(實測在中央套件管理下會失敗)。https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files ;https://learn.microsoft.com/en-us/nuget/concepts/auditing-packages ;https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-package-add
- PRIOR-ART:H2 增量掃描的範圍——git 官方文件:`A..B` 是從 B 到得了、從 A 到不了的提交;`--all` 是所有 ref;`^提交` 是排除那個提交到得了的。Pro Git 講合併請求的 ref 要自己加抓取規則才抓得到。GitHub 的文件講推上去過的秘密要當成已經外洩,跟後來有沒有從歷史拿掉無關。gitleaks 的說明文件舉的例子就是把 git 的記錄選項原樣傳進去(`--log-opts="--all commitA..commitB"`)。採:增量那一道寫成 `--all ^<上次掃到的提交>`,合併請求的 ref 另外抓,代價照實寫。https://git-scm.com/docs/gitrevisions ;https://git-scm.com/docs/git-rev-list ;https://git-scm.com/book/en/v2/GitHub-Maintaining-a-Project ;https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository ;https://github.com/gitleaks/gitleaks/blob/master/README.md
- PRIOR-ART:H2 報告帶出的東西——OSV-Scanner 的輸出文件沒有找到把路徑改成相對的選項(實測 `--help` 也沒有),所以不教沒試過的改法,只教在路徑固定的地方跑、提交前看。gitleaks 說明文件裡 `-v` 的範例輸出有秘密原文那一行。「把整份 SARIF 提交進公開 repo 等於公開弱點位置」沒有找到直接講這件事的官方來源,是照報告內容推的(寫進計劃〈依據來源〉並標 ⚠)。https://google.github.io/osv-scanner/output/ ;https://github.com/gitleaks/gitleaks/blob/master/README.md ;https://docs.github.com/en/code-security/codeql-cli/using-the-advanced-functionality-of-the-codeql-cli/sarif-output
- PRIOR-ART:H3 範本 T2——編譯器的 CS0108(成員隱藏了繼承來的成員)與 CS0101(同一個命名空間類別重名)是語言本身的規則,沒有別的做法可借;採最小的改法(常數改名、前提寫明第二份怎麼改),兩種都實跑。
- PRIOR-ART:H4 CodeQL——官方查詢說明寫 `cs/exposure-of-sensitive-information` 抓的是把私密資料寫到外部位置;查詢庫的原始碼(PrivateData.qll)是用名字比對認個資。官方文件寫不建置的擷取模式要還原得到相依才認得出呼叫的目標。採:那支查詢寫成「只能當線索」;私有來源連不上的形狀實測後寫進〈實測過的專案形狀〉。通知區各欄位的意義沒有找到官方說明,是照實測的報告讀的。https://codeql.github.com/codeql-query-help/csharp/cs-exposure-of-sensitive-information/ ;https://github.com/github/codeql/blob/main/csharp/ql/lib/semmle/code/csharp/security/PrivateData.qll ;https://docs.github.com/en/code-security/reference/code-scanning/codeql/build-options-for-compiled-languages ;https://docs.github.com/en/code-security/codeql-cli/codeql-cli-manual/database-analyze
- PRIOR-ART:H5 回退與同步——沒有外部做法可借,都是這個 repo 自己的規矩(決策紀錄的效力高於正文、回頭條件的寫法、每支檔有家);照專案的紀律區塊與 lumos 指令做。
- PRIOR-ART:H6 技能檔分檔——Anthropic 的技能文件寫法建議:本體保持在 500 行以內(「Keep the SKILL.md body under 500 lines」),細節拆到參考檔、要用的時候才讀;參考檔從本體只連一層;超過 100 行的參考檔開頭放目錄。同 repo 其他棧的做法是長東西放範本檔與型錄。採:三節半搬到一支參考檔、開頭放目錄、本體每節留指路與硬規則。本體搬完 682 行,高於那個建議(原因見去向表架1)。https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices

沒查到的三件:OSV-Scanner 把報告路徑改成相對的選項;SARIF 通知區的官方欄位說明;「公開 SARIF 的風險」的直接來源。三件都在文件裡照實寫成沒試過或照報告內容推的。

# 重現表

逐條先機械重現才折。HIT 是照席位寫的條件重現得出來;「HIT(數字不同)」是現象重現得出來、數字跟席位寫的不一樣;「讀文」是對照原文確認、沒有另外跑指令。

| id | 指令(摘要) | 輸出摘要 | 結果 |
|---|---|---|---|
| 威F1(回F1、整F1、邊F2 同) | 臨時 repo 當成真的 repo;人在子目錄、或隔壁已有同名資料夾,照第二輪的五行逐行跑 | 複製那一步失敗或下一行 `cd` 進不去,後面照跑:原 repo 多一筆訊息是 `control` 的提交(內容是假權杖);掃描印 `leaks found: 1`、結束碼 7;最後一行把隔壁那個資料夾(裡面一支筆記檔)刪掉 | HIT |
| 邊F2(套件稽核那一半) | 隔壁已有同名資料夾時 `git worktree add --detach` | `fatal: ... already exists`,後面的步驟在舊內容上跑 | HIT |
| 正F1(邊F1、回F2、整F2、威F5 同) | `Directory.Build.props` 剛改好、還沒提交,照第二輪的步驟另開工作樹、加樣本、還原 | 工作樹裡沒有那支檔;只印原本的兩條 NU1902,沒有對照要找的那一行 | HIT |
| 回F3 | 專案用屬性開鎖定模式(`CI=true` 時 `RestoreLockedMode` 是 true),複本加樣本後還原 | `error NU1004`;加 `-p:RestoreLockedMode=false` 之後是 `warning NU1901` | HIT |
| 邊F3 | 專案用 `NoWarn` 列四個稽核代號;讀排查清單的三個屬性、還原 | 三個屬性都正常;還原 0 條稽核警告 | HIT |
| 威F2 | 臨時 repo 加一份新複製的;三條分支各放過一個假權杖(沒合併的、壓成一筆合併前的、只在合併請求 ref 上的);六種掃法各一次 | 「上次到主線」2 筆 0 發現、結束碼 0;`-m --all ^上次` 5 筆 2 發現;抓合併請求的 ref 之後 7 筆 3 發現;整段 8 筆 3 發現;起點換成新的主線頭 5 筆 3 發現(沒合併的每次重掃) | HIT |
| 威F3 | 讀資安證據閘讀報告的那一段(只讀樹上的檔);最小專案的 CodeQL 報告數結果;整份與過濾後各餵閘 | 7 筆裡在宣告的三條之內的 1 筆,其餘 6 筆帶檔名行號、沒有程式片段、路徑相對;宣告規則 0 命中的那一份整份餵閘 `qualified`,過濾後也是 `qualified` | HIT |
| 威F4 | 讀 OSV-Scanner 兩份報告的路徑欄;`--help` 找相對路徑的選項;gitleaks `-v` 帶與不帶 `--redact` | SARIF 絕對路徑 4 處、JSON 1 處;沒有那個選項;不帶遮蔽 6 行秘密原文,帶了 0 行、指紋照印 | HIT |
| 威F6 | 讀〈個資與外洩〉對照表與〈秘密掃描〉抓得到什麼 | 表七列,沒有「個資本身被放進版控」;gitleaks 的規則不看種子資料與匯出檔裡的個資 | 讀文,成立 |
| 正F2 | 測試專案照範本 T2,預設與 `-p:TreatWarningsAsErrors=true` 各建置一次 | 預設 `warning CS0108`;警告當錯誤 `error CS0108`、編不過。常數改名後兩種都 0 警告、六支全過 | HIT |
| 整F3 | 同一個測試專案原樣貼第二份範本 | `error CS0101`(另有 CS0111、CS8863);測試類別改名、假驗證處理器抽成共用一支後兩種資源 12 支全過 | HIT |
| 正F3 | `codeql resolve queries` 列安全加強組;最小專案兩種寫記錄的寫法各分析一次 | 70 支,含 `cs/exposure-of-sensitive-information`;名叫 `email` 的參數報 1 筆,物件的 `Phone` 屬性不報 | HIT |
| 邊F4 | 同一個最小專案,套件來源只留連不上的,不建置的擷取模式;報告餵閘 | 結束碼 0、`executionSuccessful` true;結果 7 筆變 5 筆(SQL 注入那一筆不見);通知 34 則、error 級 1 則;呼叫認得出目標的比例 100% 變 92.6%(在執行紀錄的統計欄);餵閘 `invalid:sarif_error_notification`。席位寫的是 0 筆、通知 33 則、比例 25%(在一則通知的文字裡) | HIT(數字不同) |
| 整F5 | 在技能檔找〈實測過的專案形狀〉 | 三處(套件稽核、相依掃描、秘密掃描),CodeQL 那一節沒有 | 讀文,成立 |
| 回F6 | 讀工具算最低證據種類的那一段與手冊〈四〉 | 工具清單有靜態分析類的工具時,輸入注入與檔案處理兩類護欄的人工替代路就關了;手冊寫這時回 `missing:no_evidence`;技能檔把這個後果寫在〈登記怎麼填〉,〈誰可以跑〉沒寫 | 讀文,成立(沒有端到端跑 CodeQL 這一類) |
| 整F4 | `python3.14 scripts/lumos drift scan` | 點名本計劃那條綁 B 狀態的回頭條件:指的筆記找不到 | HIT |
| 整F6 | 讀工具的必填鍵;四種清單各餵讀清單那一層 | 必填八個(name、category、version、install_source、verify、decision_ref、budget、allowed_targets),選填 coverage_proof;八個都有的讀得進來,少 verify 被拒,類別填中文被拒,沒有 coverage_proof 讀得進來但標成覆蓋沒證明;手冊只列六項 | HIT |
| 整F7(回F7 同) | 讀〈審查鏡頭〉第一句與後面的三問;讀資安席派工範本對發現的要求 | 第一句寫引不出條號的不要標,三問沒有條號;派工範本寫四件缺一件最多是次要發現 | 讀文,成立 |
| 整F8 | `git diff 1de82654f HEAD -- <總路線那一篇>` | 多 7 行,是開頭欄位的決策 d1(後端可用安全的第三方工具);計劃〈回退〉沒提 | HIT |
| 回F4 | `grep` 新加的取圍欄輔助的呼叫處;`git diff` 主線 C# 資安計劃 | 效能證據那組有三處呼叫它;主線多了決策 d1,補的註記是四處;計劃〈回退〉寫三處、沒提 d1 與那三處呼叫 | HIT |
| 回F5 | 讀〈回退〉第三條與技能檔「登記之後要一直養」 | 回退會刪掉教怎麼重掃的那一段,而閘第 15 天起照擋 | 讀文,成立 |
| 架1 | 數技能檔本體行數 | 926 行(主線 475 行);其他棧的本體行數照席報告、沒有另數 | HIT |
| 架2 | 讀計劃開頭欄位的 `lands_in` | 兩篇,沒有 [[Systems/linter精選目錄]];正文寫了改它 | HIT |

表裡 23 列對 30 條:括號裡寫「同」的是同一個根因、同一次重現(威F1 一列含 4 條、正F1 一列含 5 條、整F7 一列含 2 條)。

# 發現去向表

| id | 席 | 嚴重度 | 組 | 處置 | 落在哪 |
|---|---|---|---|---|---|
| 正F1 | 正確性 | major | H1 | 折 | 掃描參考檔〈套件弱點稽核:正向對照、排查與選用寫法〉:複本從已暫存的內容匯出,再帶進還沒提交的改動、新檔與被忽略的 `nuget.config`;測試 |
| 正F2 | 正確性 | major | H3 | 折 | 範本檔 T2:常數改名 `SchemeName`、標題句加兩種警告設定都建置得過;測試;驗證紀錄 8.7 |
| 正F3 | 正確性 | minor | H4 | 折 | 掃描參考檔〈這份證據沒涵蓋什麼〉加一列;技能檔〈個資與外洩〉對照表記錄檔那一列與天花板改寫;型錄同一列;測試 |
| 邊F1 | 邊界 | major | H1 | 折 | 同正F1 |
| 邊F2 | 邊界 | major | H1 | 折 | 兩個對照區塊:臨時目錄用 `mktemp -d`、整段失敗即停、離開時清理;測試每道防呆各一道檢查 |
| 邊F3 | 邊界 | minor | H1 | 折 | 掃描參考檔排查清單加 `NoWarn`(並寫明 `WarningsNotAsErrors` 含這四個代號是本體教的排除、不會讓對照不中);測試 |
| 邊F4 | 邊界 | minor | H4 | 折(數字照這裡量到的寫) | 掃描參考檔〈實測到的坑〉加兩個訊號、加〈實測過的專案形狀〉;家節點 PITFALL;驗證紀錄 8.5 |
| 整F1 | 整合 | major | H1 | 折 | 秘密掃描的對照區塊(同威F1) |
| 整F2 | 整合 | major | H1 | 折 | 同正F1 |
| 整F3 | 整合 | minor | H3 | 折 | 範本檔 T2 使用前提第 4 條改寫(不能原樣貼第二次、怎麼改、要跟著改的三處);測試 |
| 整F4 | 整合 | minor | H5 | 折 | 計劃那條回頭條件改成帶日期的;drift scan 不再點名 |
| 整F5 | 整合 | minor | H4 | 折 | 掃描參考檔 CodeQL 一節加〈實測過的專案形狀〉;測試 |
| 整F6 | 整合 | minor | H5 | 折(手冊不改,另開 Issue) | 掃描參考檔工具清單改成真的鍵名與一份讀得進來的範例;測試拿範例餵工具、漂移守衛比對必填鍵;[[Issues/資安護欄手冊的工具清單欄位漏列兩個必填鍵]] |
| 整F7 | 整合 | minor | H5 | 折 | 技能檔〈審查鏡頭〉三問之前加例外句、雜湊重釘;計劃〈每樣接在哪一道〉記錄檔那一問標明人審、不擋 |
| 整F8 | 整合 | minor | H5 | 折 | 計劃〈回退〉寫明總路線的決策 d1 不跟著撤、所以回退要逐項做 |
| 回F1 | 回滾 | major | H1 | 折 | 秘密掃描的對照區塊;掃描指令的報告路徑與目標改從 repo 根算 |
| 回F2 | 回滾 | major | H1 | 折 | 同正F1 |
| 回F3 | 回滾 | minor | H1 | 折 | 對照區塊的還原帶 `-p:RestoreLockedMode=false`;排查清單加屬性式鎖定;測試 |
| 回F4 | 回滾 | minor | H5 | 折 | 計劃〈回退〉補(五)到(七):效能證據那組的三處呼叫、主線決策 d1 與第四處註記、本計劃的狀態與綁定 |
| 回F5 | 回滾 | minor | H5 | 折 | 計劃〈回退〉第三條:回退前先查有沒有專案已登記,有就留著重掃說明或先交給那個專案 |
| 回F6 | 回滾 | minor | H4 | 折 | 掃描參考檔〈誰可以跑〉直接寫出列進清單的後果與衝突(不替使用者選);計劃〈要人裁〉第 10 項補一句;測試 |
| 回F7 | 回滾 | minor | H5 | 折 | 同整F7 |
| 威F1 | 威脅 | major | H1 | 折 | 兩個對照區塊換形狀;家節點 WHY;驗證紀錄 8.1、8.2;計劃〈實務隱患〉 |
| 威F2 | 威脅 | major | H2 | 折 | 掃描參考檔增量那一道改成涵蓋所有分支、排除上次掃到的提交,合併請求的 ref 另外抓,代價與還看不到的照實寫;家節點 PITFALL;測試;驗證紀錄 8.3 |
| 威F3 | 威脅 | major | H2 | 折 | 掃描參考檔〈登記怎麼填〉:提交前讀整份、公開 repo 不建議登記、或過濾成只留宣告的規則;本體那一節的硬規則;家節點 PITFALL;測試釘過濾指令留下的規則;驗證紀錄 8.4 |
| 威F4 | 威脅 | minor | H2 | 折 | 掃描參考檔相依掃描段:報告有本機絕對路徑、在路徑固定的地方跑、提交前看;秘密掃描段:`-v` 時遮蔽照樣要帶;測試 |
| 威F5 | 威脅 | minor | H1 | 折 | 同正F1 |
| 威F6 | 威脅 | minor | H2 | 折 | 技能檔〈個資與外洩〉對照表補第八列、標沒人顧;測試 |
| 架1 | 架構對齊 | major | H6 | 折(行數目標沒到) | 新檔 `skills/csharp-idioms/security-scans.md`;本體留配方、硬規則與指路;家節點 about_code、責任句與 WHY;新測試 `t_csharp_idioms_scan_reference_split`。本體 926 行降到 682 行,派工目標約 600 行沒到:〈個資與外洩〉153 行照裁定留本體、〈效能證據怎麼留〉128 行不是這份計劃的範圍;再縮的選項列在計劃〈要人裁〉第 15 項 |
| 架2 | 架構對齊 | minor | H5 | 折 | 計劃 `lands_in` 補 [[Systems/linter精選目錄]] |

30 條全部折入,沒有放行的。

跟席位說法有出入的:

- 邊F4:席位寫 0 筆結果、通知 33 則、比例 25%(在一則通知的文字裡);這裡量到 7 筆變 5 筆、通知 34 則、比例 92.6%(在執行紀錄的統計欄)。專案大小與相依數不同,方向一樣;技能檔照這裡量到的寫,並寫明「結果變少」而不是「0 筆」。
- 威F1 等四條各寫了一種觸發條件(殘留目錄、非 repo 根);重現時兩種都中,回滾席寫的「最後一行把隔壁同名資料夾刪掉」也重現了。四條沒有出入,只是合在同一列。
- 整F6 建議的方向含「手冊補鍵名」;照裁定不改手冊,改成技能檔自己寫完整、另開 Issue。
- 架1 的行數目標沒到(見上表)。

# 順手補

席位在逐項答覆提到、或重現時撞到、沒有列成發現的,不編 id:

- 被版控忽略的 `nuget.config` 不帶進複本時,只留資料夾來源的專案對照會假通過(複本用的是預設來源)→ 區塊另外把它帶進複本(大小寫不論),測試釘住。其他被忽略的檔不帶,參考檔寫明這時對照中了不算數。
- 中央套件管理的專案:樣本的版本要加在中央那支檔;區塊讀專案的屬性判斷,改那支檔之前先確認它在複本裡。
- 原 repo 沒設提交身分時,新複製的複本裡提交會失敗 → 提交自己帶身分。
- 掃描的兩道指令從子目錄下時,相對的報告路徑會落在 repo 裡 → 路徑與目標改從 repo 根算。
- macOS 的 `mktemp -d` 不看 `TMPDIR`:檢查有沒有殘留要看系統暫存區(寫進驗證紀錄的重跑說明)。
- 樣本放在被 `.gitignore` 忽略的路徑時 `git add` 會失敗 → 區塊用 `git add -f`。

# 折完的檢查數字

- 先紅再綠:只改測試、文件還是第二輪版本時 `-k csharp_idioms` 463 過、381 紅(相依掃描、秘密掃描、污點分析三支紅得多,是因為那三節還沒搬到參考檔,前置檢查先紅);套上文件後 847 過、0 紅。
- 改壞:這一輪新增或改過的檢查共 166 種改法(針表新句子各拿掉一次、兩個對照區塊的每道防呆各拿掉或改弱一次、掃描指令與工具清單範例的形狀、分檔那一支的每一道、範本的改名與使用前提、漂移守衛新比對的鍵與代號、審查鏡頭的雜湊),每種只改文件的一處、跑對應的那一支、還原;166 種都讓預期的那一道翻紅。第一次跑有 15 種沒算成翻紅,原因都在改壞清單自己:8 種是清單裡預期的字樣抄錯(那一道其實有紅)、3 種改到別處(同一個字在那一行出現兩次,或選錯第幾個)、4 種錨點對不上沒套上;修清單後重跑都翻紅。沒有補強檢查,也沒有判成等價而放著的。前兩輪的改壞清單這一輪沒有整批重跑。改的是文件不是 Python,沒有位元組碼快取的問題;每次替換都確認次數對得上才算套上。
- 子集:csharp_idioms 847、csharp_test_templates 13、cs_skill 5、csharp_skill 24、csharp_security 19、docs_catalog 3、docs_enumeration 16、security_seat 76、readme 9、linter_catalog 6、command_index 16、cs_choice_r1fix 66,全部 0 紅。文件子集(`--suite docs`)跑了兩次:折入途中那一次 1102 過、0 紅;全部改完之後那一次 1100 過、1 支逾時(`t_claude_block_matches_template` 超過 180 秒;當時機器負載平均 40 上下),那一支單獨重跑 152 秒、2 道全過。逾時的那一支讀的是紀律區塊與範本,跟這一輪改的檔無關;沒有在負載降下來之後再整套重跑一次。
- 圖譜:改到或新增的九篇加總路線共十篇 lint 都 0 問題;refcheck 8 個對得上、0 個不存在;prose-lint 沒掃到;pitfalls --check 有節;fold-check 只有「只寫了一邊」的提醒 22 條、沒有擋;drift scan 不再點名本計劃(剩下 2 處是別篇的);doctor 0 issues;spec-gate 條款 35 條全標(綁測試 10、靠人 25)、範圍 10 項都有條款回指、依據來源 54 列、預期值表 78 列(指紋 69e94ac15ae9)、綁的 10 條都綠。
- 新區塊實跑:五種情境(repo 根且設定已提交、子目錄、隔壁有同名殘留資料夾、設定還沒提交、設定改壞)× 兩個區塊 × bash、zsh、dash。前四種套件稽核印「對照中了」、秘密掃描印結束碼 7;第五種印「對照沒中」、結束碼 0。每一格跑完原 repo 的提交數與 `git status` 不變、系統暫存區沒有殘留。第二、三種不是「停下」而是「正常跑完且原 repo 沒被動到」;「中途失敗就停」另外用故障注入驗(把 git 換成會在指定那一步失敗的假指令,兩個區塊都停在那一步、臨時目錄有清掉)。
