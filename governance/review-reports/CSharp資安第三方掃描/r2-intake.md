# 設計審第二輪收貨(2026-12-08,六席)

六份席報告(同目錄 r2 開頭、sonnet 結尾)收回來之後的處理:每組修之前查了什麼、每條發現的重現結果、35 條各自的去向。條數照六份報告核過:正確性 1、邊界 8、整合 11、回滾 9、威脅 3、架構對齊 3,共 35 條;major 16(也就是席位標 blocking 的 16 條)、minor 19。id 是席名首字加報告內編號。

分組與處置方向是編排者定的(編排者依使用者「無人值守,你幫我做最佳判斷」授權代裁,待使用者複核)。實驗的原始輸出在暫存區(不保證留存),數字已存進兩篇驗證紀錄:掃描工具那一篇的第七節、個資那一篇的第六節。

# 先查世界

第一輪補的幾道「自查」都是「讀某個設定值、列舉會壞的情況」,第二輪又被新情況打穿(G-A 套件稽核、G-B 秘密掃描)。同類連兩輪,照規矩換形狀:改成正向對照——拿一個已知會中的樣本實際跑一次,看到它被報出來才算這道掃描有在作用。動手前先查這個做法在業界的名字與出處。網頁內容只當資料;外部來源是讀網頁的子代理讀的,部分引句是轉述。

- PRIOR-ART:G-A 套件稽核改正向對照——這個做法在防毒界叫測試檔(EICAR:一個無害、所有防毒都該報的字串,用來確認防毒有裝好、有在作用);NIST SP 800-53 第五版把它列成控制項 SI-3(6)(把已知無害的樣本放進系統,驗證偵測機制有偵測到並回報),SI-6 要求定期驗證安全功能正常運作;偵測工程界叫偵測驗證(Atomic Red Team:跑一個已知的小動作看告警有沒有響)。採:套件稽核的對照樣本用一個已知有低風險公告的間接相依。https://www.eicar.org/download-anti-malware-testfile/ ;https://csf.tools/reference/nist-sp-800-53/r5/si/si-3/si-3-6/ ;https://csf.tools/reference/nist-sp-800-53/r5/si/si-6/ ;https://github.com/redcanaryco/atomic-red-team 。NuGet 官方:`NuGetAudit` 預設開、`NuGetAuditLevel` 預設 `low`;沒設稽核來源或清掉沒加時拿套件來源查,而且「查不到資料」的警告 NU1905 不出;MSBuild 官方:專案檔裡可以蓋掉 `Directory.Build.props` 設的屬性;`-warnaserror` 是命令列開關、影響所有工作。採:寫成對照沒中時的排查清單。https://learn.microsoft.com/en-us/nuget/concepts/auditing-packages ;https://learn.microsoft.com/en-us/nuget/reference/errors-and-warnings/nu1905 ;https://learn.microsoft.com/en-us/visualstudio/msbuild/customize-by-directory ;https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-command-line-reference
- 方向:對 — 有兩個以上獨立來源把「用已知會中的無害樣本確認偵測機制在作用」當成標準做法(NIST SI-3(6)、EICAR、AMTSO 的功能檢查頁 https://www.amtso.org/security-features-check/ )。但它只能當補上去的一層:反對意見(Virus Bulletin 的 Abrams 一文 https://www.virusbulletin.com/uploads/pdf/magazine/2018/VB99-Abrams.pdf 、ESET 的說明 https://www.eset.com/blog/en/simulation-testing-and-the-eicar-test-file )指出樣本中了只證明那條規則在那個位置生效,不證明別的抓得到。所以技能檔每個對照後面都寫「只證明到哪裡」,讀屬性的自查留著當排查清單,沒實跑過的專案形狀不寫保證句。
- PRIOR-ART:G-B 秘密掃描改正向對照、加 `-m`——GitLab 官方文件教人推一個假權杖確認推送保護有在作用。採:臨時複本放一個當場產生的假權杖、用專案同一份設定掃。https://docs.gitlab.com/user/application_security/secret_detection/push_protection_tutorial/ 。gitleaks 的原始碼與說明:預設跑 `git log -p -U0 --full-history --all --diff-filter=tuxdb`,自己給 `--log-opts` 之後只剩 `git log -p -U0` 加你給的;`commits scanned` 數的是有差異被掃到的提交;設定檔用 `[extend] useDefault = true` 才沿用預設規則;行內註解 `gitleaks:allow` 放行那一行。git 官方:列歷史時合併提交預設不印差異,`-m` 對每個父提交各印一份,`--remerge-diff`(2.36 起)只印合併時新寫進去的。採:兩道指令帶 `-m`、第一道自己加 `--all`;筆數只擋 0 筆;沒有 `[extend]` 算沒檢查;掃前列出行內放行。https://github.com/gitleaks/gitleaks/blob/master/README.md ;https://github.com/gitleaks/gitleaks/blob/master/sources/git.go ;https://git-scm.com/docs/git-log
- 方向:對 — 來源同上(NIST SI-3(6)、GitLab 的假權杖教學)。子代理提醒的三點都照做:樣本要走跟正式掃描同一條路(同一份設定、同一種指令);樣本不能被放行機制吃掉(所以叫讀者把樣本放在最在意的那種檔再做一次);合併提交那條路要另外確認(技能檔照實寫 `-m` 的實測,對照指令也帶 `-m`)。
- PRIOR-ART:G-C 相依掃描——OSV-Scanner 官方的結束碼表:0 沒有弱點、1 有弱點、1 到 126 留給弱點結果相關的錯誤、127 一般錯誤、128 沒找到套件、129 到 255 保留。採:只有 0 與 1 算掃完。https://google.github.io/osv-scanner/output/ 。校準樣本同一趟重掃就是這道掃描的正向對照(同 G-A 的出處)。維護成本與撤回查的是本 repo 的資安證據閘程式與測試建構器,沒有外部做法可借。
- 方向:對 — 相依掃描本來就有校準樣本,只是第一輪沒叫人每次同一趟重掃;把它當正向對照不用加新東西。閘分不出連線失敗的報告是閘的洞,這份設計不改閘,另開 Issue。
- PRIOR-ART:G-D 個資與範本——CodeQL 兩支查詢的官方說明頁(都寫明是啟發式、看動作方法有沒有授權檢查)。https://codeql.github.com/codeql-query-help/csharp/cs-web-insecure-direct-object-reference/ ;https://codeql.github.com/codeql-query-help/csharp/cs-web-missing-function-level-access-control/ 。個資放查詢字串是弱點分類 CWE-598;ASP.NET Core 的請求開始記錄把完整網址寫進訊息(原始碼 `HostingRequestStartingLog.cs`);EF Core 官方 API 文件寫敏感資料記錄只該在開發時開。https://cwe.mitre.org/data/definitions/598.html ;https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.dbcontextoptionsbuilder.enablesensitivedatalogging 。驗證方案:官方 API 文件寫 `DefaultScheme` 是其他預設的後備,明設的 `DefaultAuthenticateScheme` 優先。https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.authentication.authenticationoptions.defaultscheme 。xUnit 3 的新執行平台:官方文件寫這個模式下 VSTest 的選項(例如 `--logger`)被安靜忽略。https://xunit.net/docs/getting-started/v3/microsoft-testing-platform ;https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-with-dotnet-test 。採:全部照實寫進技能檔與範本檔,能實跑的都實跑過。
- PRIOR-ART:G-E 文件同步與回頭條件——沒有外部做法可借;查的是本 repo:條件式回頭條件的寫法(`skills/lumos-project-notes/commands/03-寫回圖譜.md`)、`scripts/lumos` 裡健檢怎麼判條件式的期限、`lumos impact --file README.md`、有沒有測試釘技能檔的 description。
- PRIOR-ART:G-F 架構小項——沒有外部做法可借;照本 repo 既有的輔助函式(效能證據那幾支測試用的取節、取圍欄)與守門函式 `_need_src`。

# 重現表

每條發現先機械重現才折(多席一致的也重跑了代表例)。結果:回F7 的後半 MISS(列 refuted)、威F3 只部分成立、邊F7 有一句跟實測不符(照實測寫),表尾四條是讀文確認、沒另跑,其餘都 HIT。指令都在臨時目錄的最小專案或臨時 repo 上跑。

| id | 指令(摘要) | 輸出摘要 | 結果 |
|---|---|---|---|
| 邊F2(威F1 同) | 開全部模式的專案,`NuGetAudit` 設 `false`、`NuGetAuditLevel` 設 `critical` 各一次;`dotnet msbuild -getProperty:NuGetAuditMode` 與 `dotnet restore` | 兩種都印 `all`、還原 0 條稽核警告 | HIT |
| 邊F3 | `nuget.config` 清掉來源、只留資料夾來源;還原與 `dotnet list package --vulnerable` | 0 條警告、結束碼 0;印 `has no vulnerable packages given the current sources`。加 `<auditSources>` 指官方來源後 NU1903 回來 | HIT |
| 整F3 | `TreatWarningsAsErrors` 只在 Release 條件下設;讀屬性;`dotnet build -c Release` | 讀屬性印 `false`(帶 `-p:Configuration=Release` 才印 `true`);建置 `error NU1903`、結束碼 1;加四個代號的排除後回到警告 | HIT |
| 回F2(洞 A) | 專案檔沒設警告當錯誤;`dotnet restore -warnaserror` 與 `-p:TreatWarningsAsErrors=true` | 兩種都 `error NU1903`、結束碼 1,讀屬性印 `false`;設定檔有排除時兩種都維持警告 | HIT |
| 回F2(洞 B;邊F8 同) | 設定檔排除了四個代號,專案檔寫 `<WarningsNotAsErrors>CS1591</WarningsNotAsErrors>` | `error NU1903`;改成 `$(WarningsNotAsErrors);CS1591` 回到警告 | HIT |
| 整F4 | 警告當錯誤加 `AnalysisModeSecurity=All`,`.editorconfig` 把 CA5350 設成 `warning`;`dotnet build` | `error CA5350`、結束碼 1;加 `<WarningsNotAsErrors>$(WarningsNotAsErrors);CA5350</WarningsNotAsErrors>` 回到警告、結束碼 0 | HIT |
| 回F8 | 臨時 repo(警告當錯誤加全部模式、沒排除)新加一行會報 CA5350 的程式;`lumos lint-new --diff` | 結束碼 3:1 支改到的檔沒有被報告涵蓋(not-checked),那一條沒被擋。加排除後同類改動結束碼 1 被擋下 | HIT |
| 整F1(回F1、邊F4 同) | 5 筆提交(1 筆合併、1 筆空的);預設掃與 `--log-opts="--all -m"`;權杖只放在解衝突的合併提交裡 | 預設 3 筆提交、帶 `-m` 4 筆;合併裡的權杖預設掃法說沒有洩漏、結束碼 0,帶 `-m` 報 2 筆;`--remerge-diff` 報 1 筆 | HIT |
| 邊F5 | repo 自帶沒有 `[extend]` 的設定檔;掃 | 沒有洩漏、結束碼 0;補上 `[extend]` 與 `useDefault = true` 後報出 | HIT |
| 威F2 | 兩個權杖,其中一行帶 `// gitleaks:allow`;掃;`git grep -n 'gitleaks:allow'` | 只報一個;`git grep` 列得到那一行。那一行刪掉後 `git grep` 0 筆、`git log -S` 列 2 筆提交,重掃仍不報被放行的那個 | HIT |
| 整F2 | 第一輪的自訂規則對 15 行一般寫法(含席位舉的三行) | 中 6 行以上。收窄後 0 筆,正樣本全中 | HIT |
| 整F5 | 餵閘:秘密管理類護欄(部署與審查),工具清單不列與列 gitleaks | 不列:護欄層沒有錯(註:走了類別表替代欄);列了:護欄層 `insufficient_required_evidence`(註:最低種類還缺 secret_scan) | HIT |
| 邊F1 | `HTTPS_PROXY=http://127.0.0.1:9` 跑兩道 OSV 指令,鎖檔帶 `CVE-2024-21907`;把報告照技能檔的填法餵閘 | 兩道結束碼 127、報告照寫、SARIF 0 筆;餵閘相依掃描那一項 `qualified`(連得上的那份是 `failed:finding_unresolved`) | HIT(另開 Issue) |
| 整F10 | 只有專案參考的專案開鎖檔;兩支都給、只給空的那支 | 產生沒有套件的鎖檔;兩支都給結束碼 0;只給空的結束碼 128、不產生報告 | HIT |
| 回F3 | 用測試總檔的建構器造最小專案:相依掃描證據合格、人簽那項走例外;把「今天」設成抓取後第 9、14、15、31 天 | 第 9、14 天 `excepted` 不擋;第 15、31 天 `stale:vulndb_stale`、整條 `unsound`、擋 | HIT |
| 回F4 | 同上建構器:登記進主線後在分支拿掉必要證據與那一項、或把護欄降成候選,都沒有修訂核可 | `missing:evidence_ref_removed`、擋;`missing:control_removed_unapproved`、擋;對照(不動)`excepted` 不擋 | HIT |
| 正F1 | `codeql resolve queries` 列兩個查詢組;最小 API 專案與 MVC 控制器樣本各分析一次 | 安全加強組 70 支含那兩支(精確度中),預設組 59 支不含;最小 API 0 筆;控制器樣本只有完全沒掛授權的刪除動作被兩支各報一筆,掛了授權但沒比對擁有者的三個動作都沒報 | HIT |
| 威F3 | `dotnet new web`,打 `GET /?email=…&nid=…`,讀主控台記錄 | 範本附的設定(`Microsoft.AspNetCore` 是 `Warning`):0 行含個資;拿掉那一行(`Information`):`Request starting … /?email=ming@example.com&nid=A123456789` 原文 | 部分成立:要記錄層級是 `Information` 才印;範本專案預設不印。照實寫進技能檔。`EnableSensitiveDataLogging` 沒實跑,照官方文件寫 |
| 邊F6 | 專案明設 `DefaultAuthenticateScheme` 加自訂處理器,跑範本 T2 | 六支全紅在建立那一步(期望 `Created`、實際 `Unauthorized`);測試端一併覆寫三個預設方案後六支全過 | HIT |
| 邊F7 | xunit.v3 3.0.0:走 VSTest 與開新執行平台各跑一次,帶 `--logger "junit;LogFilePath=r.xml"` | 走 VSTest 有報告、訊息同 xUnit 2;新執行平台不產生報告、沒有提示 | HIT。席位另說平台自己的 `--report-junit` 也沒產生,實測有產生(在輸出資料夾的 `TestResults` 底下,測試名形狀不同);照實測寫 |
| 整F6(回F7 前半同) | 讀條件式回頭條件的判法:`when-file` 判的是檔在不在樹上 | B 計劃的筆記一建立條件就成立,不是等它落地 | HIT |
| 回F7 後半 | 讀 `scripts/lumos` 判條件式回頭條件的那一段,並在行程內造一條過期的 `[by:]` 跑健檢的那一項 | 健檢把條件式的 `[by:]` 當期限判,到期會列出來唸 | MISS:席位說 `[by:]` 沒有機器執行,不成立。列 refuted,不另補帶日期的回頭條件 |
| 整F8 | `lumos impact --file README.md`;在測試總檔找釘 README 那一句與技能檔 description 的測試 | README 沒有直接關聯的筆記;兩處都沒有測試釘 | HIT |
| 整F9 | 讀型錄〈資安涵蓋〉 | 沒有任何一列提 CodeQL | HIT |
| 回F9 | 讀 [[Systems/linter精選目錄]] | 兩句過期說法還在(SecurityCodeScan 可選、OSV-Scanner 未實跑) | HIT |
| 整F11 | 讀 [[Systems/每輪修補差異派工]] 的職責句與 [[Systems/pitfalls-code-loop]] 的 about_code | 職責句沒提資安席;後一篇的 about_code 只有 `scripts/lumos`,沒有管派工範本那支檔 | HIT(處置見去向表) |
| 架1、架2 | 讀測試總檔新加的三支輔助與 `t_csharp_idioms_security_seat_lens_wired`、漂移守衛那一支 | 三支輔助跟效能證據那組既有的同形;守門自己丟例外、找根目錄有兩種寫法 | HIT |
| 回F5、回F6、整F7、架3 | 讀文(計劃〈回退〉、範本破壞測試一節、技能檔〈審查鏡頭〉) | 所指的缺漏都在 | 讀文成立,沒另跑 |

# 發現去向表

35 條:折 33 條(其中回F7 只折前半、後半 refuted;威F3 照部分成立的實情折)、accepted 2 條(整F11、架3,都是 minor、附理由)。major 16 條全部折入。

| id | 原席 | severity | 根因組 | 去向 | 改了哪支檔 |
|---|---|---|---|---|---|
| 正F1 | 正確性 | minor | G-D | 折 | 技能檔(CodeQL 沒涵蓋表、個資節開頭與對照表)、範本檔、型錄、測試、計劃、驗證紀錄(掃描) |
| 邊F1 | 邊界 | major | G-C | 折(另開 Issue) | 技能檔(相依掃描段)、測試、計劃、驗證紀錄(掃描)、家節點、新 Issue |
| 邊F2 | 邊界 | major | G-A | 折 | 技能檔(套件稽核段)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 邊F3 | 邊界 | major | G-A | 折 | 同上 |
| 邊F4 | 邊界 | major | G-B | 折 | 技能檔(秘密掃描段)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 邊F5 | 邊界 | major | G-B | 折 | 同上 |
| 邊F6 | 邊界 | minor | G-D | 折 | 範本檔(T2 使用前提)、測試、計劃、驗證紀錄(個資) |
| 邊F7 | 邊界 | minor | G-D | 折 | 範本檔(T2 框架限制)、測試、計劃、驗證紀錄(個資) |
| 邊F8 | 邊界 | minor | G-A | 折 | 技能檔(套件稽核段)、測試、驗證紀錄(掃描)、家節點 |
| 整F1 | 整合 | major | G-B | 折 | 技能檔(秘密掃描段)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 整F2 | 整合 | major | G-B | 折 | 技能檔(自訂規則)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 整F3 | 整合 | major | G-A | 折 | 技能檔(套件稽核段)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 整F4 | 整合 | major | G-A | 折 | 技能檔(資安分析器配方)、測試、主線計劃(同句加註)、驗證紀錄(掃描) |
| 整F5 | 整合 | major | G-B | 折 | 技能檔(秘密掃描段)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 整F6 | 整合 | minor | G-E | 折 | 計劃(B 那條回頭條件改用 when-status) |
| 整F7 | 整合 | minor | G-D | 折 | 技能檔(審查鏡頭、天花板)、資安席派工範本、測試、計劃、派工範本的家節點 |
| 整F8 | 整合 | minor | G-E | 折 | README.md、README.en.md、技能檔 description、測試 |
| 整F9 | 整合 | minor | G-E | 折 | 型錄、測試 |
| 整F10 | 整合 | minor | G-C | 折 | 技能檔(相依掃描段)、測試、驗證紀錄(掃描) |
| 整F11 | 整合 | minor | G-E | accepted(附理由) | 計劃〈審計修正紀錄〉。理由:[[Systems/每輪修補差異派工]] 的職責句是別的計劃定的,這次不改;編排者指的替代做法(把那行 WHY 搬到 [[Systems/pitfalls-code-loop]])查了不成立——那一篇的 about_code 沒有管派工範本那支檔,搬過去會違反「節點只講自己家的檔」。所以那行 WHY 留在原處 |
| 回F1 | 回滾 | major | G-B | 折 | 同整F1 |
| 回F2 | 回滾 | major | G-A | 折 | 技能檔(套件稽核段)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 回F3 | 回滾 | major | G-C | 折 | 技能檔(相依掃描段)、測試(含漂移守衛)、計劃、驗證紀錄(掃描)、家節點 |
| 回F4 | 回滾 | major | G-C | 折 | 技能檔(相依掃描段)、測試、計劃(〈回退〉〈實務隱患〉)、驗證紀錄(掃描)、家節點 |
| 回F5 | 回滾 | minor | G-E | 折 | 計劃(〈回退〉) |
| 回F6 | 回滾 | minor | G-D | 折 | 範本檔(破壞測試一節)、測試 |
| 回F7 | 回滾 | minor | G-E | 前半折、後半 refuted | 計劃(同整F6)。後半怎麼試的見重現表 |
| 回F8 | 回滾 | minor | G-A | 折 | 技能檔(套件稽核段)、測試、驗證紀錄(掃描) |
| 回F9 | 回滾 | minor | G-E | 折 | [[Systems/linter精選目錄]](正文兩句)、計劃(拿掉那條延後的回頭條件) |
| 威F1 | 威脅 | major | G-A | 折 | 同邊F2 |
| 威F2 | 威脅 | major | G-B | 折 | 技能檔(秘密掃描段)、測試、計劃、驗證紀錄(掃描)、家節點 |
| 威F3 | 威脅 | minor | G-D | 折(照部分成立的實情) | 技能檔(常見的坑、天花板)、測試、計劃、驗證紀錄(個資) |
| 架1 | 架構對齊 | minor | G-F | 折 | 測試(三支新輔助併進效能證據那組既有的) |
| 架2 | 架構對齊 | minor | G-F | 折 | 測試(改用 `_need_src`、找根目錄統一) |
| 架3 | 架構對齊 | minor | G-F | accepted(附理由) | 計劃〈審計修正紀錄〉。理由:C# 的〈個資與外洩〉沒有 R 編號,派工範本那一行照其他棧寫條號寫不出來,維持用節名 |

# 順手補

威脅席與邊界席在「逐項答覆」提到、沒有列成發現的精度缺口,不編 id:

- 相依掃描的報告不看鎖檔以外的東西(共用框架與執行階段、容器映像、前端函式庫、直接引用的 DLL)→ 技能檔相依掃描段〈限制〉加一條。
- T2「沒試過的」補匯出、搜尋、檔案下載 → 範本檔。
- 遮罩好例用的 `StarRedactor` 套件沒附,照抄編不過 → 技能檔在那段程式後面加一句怎麼寫。
- `.gitleaksignore` 要目標是 repo 根才讀得到(實測:從子目錄下指令、目標寫 `.` 時放行失效)→ 技能檔秘密掃描段。
- 中央套件管理下「專案檔」的措辭 → 技能檔兩處補一句(對照樣本的版本寫在中央那支;改中央那支也算改相依,要跟鎖檔同一個提交;實測)。
- 消費專案自帶的 lumos 比技能檔舊時兩邊不同步 → 技能檔相依掃描段加一句先更新工具。

# 折完的檢查數字

- 先紅再綠:只改測試、文件還是第一輪版本時 `-k csharp_idioms` 527 過、130 紅;套上文件後 662 過、0 紅。
- 改壞:共 509 種(第二輪新增的檢查 141 種、沿用第一輪清單 368 種),每種各跑一次 `-k csharp_idioms`,509 種都讓預期的那一道翻紅。其中 2 種第一次沒紅、補強後重跑翻紅:自訂規則少認一種前置欄位(補一行前面只有 Uid 的正樣本)、排除那段搬到選用標題之後(那道檢查改成找圍欄裡那一行)。沒有判成等價而放著的。
- 子集:csharp_idioms 662、csharp_test_templates 13、cs_skill 5、csharp_skill 24、csharp_security 19、docs_catalog 3、docs_enumeration 16、security_seat 76、templates_ 420、cs_choice_r1fix 66、readme 9、linter_catalog 6、command_index 16、docs_dont_hardcode 2,文件子集(`--suite docs`)1102,全部 0 紅。
- 圖譜:改到的八篇 lint 都 0 問題;refcheck 7 個對得上;prose-lint 沒掃到;pitfalls --check 有節;fold-check 只有「只寫了一邊」的提醒 19 條(改動前 15 條)、沒有擋;doctor 0 issues。

