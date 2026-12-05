---
type: project
status: doing
created: 2026-12-05
updated: 2026-12-05
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/pitfalls-code-loop
  - Systems/pitfalls-lint-adapter
  - Systems/lint-declaration-health
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
  - "[[Projects/CSharp誠實層_沒檢查要講_計劃]]"
---
# CSharp檢查閘真的擋_計劃

## 白話

C# 的檢查(編譯器與分析器的告警)要整個專案一起編才跑得起來。推送前的新增告警閘現在只把「改到的那幾支檔」抽出來跑檢查命令,所以 C# 專案宣告的 `dotnet build` 命令只有兩種下場:沒帶檔案佔位,整條不跑,推送照過、只多一行提醒;硬塞檔案佔位,只編到一個專案就回報乾淨。兩種都等於 C# 的告警沒有進閘。

這一層讓 C# 的告警真的進推送前的閘:

- 宣告多一種「整專案命令」:閘把改動前、改動後兩個版本各整棵取出來、各跑一次建置,每個專案各交一份報告,再比出這次新增的告警。
- 改到的 `.cs` 檔所屬的專案沒有交報告時,講「沒檢查到」,不說乾淨。
- 宣告檢查(`lint-check`)與健檢點名哪一條命令推送時不會擋。
- 讀報告時,程式裡已經用註記關掉的告警不算。
- `Foo.Tests/` 這種 .NET 測試專案資料夾認成測試;`System.Threading.Tasks` 不再被當成 Python 的 threading。

## 為什麼

總路線第 1 層([[Projects/CSharp後端平移總路線_計劃]])。使用者 2026-12-05 裁定無人值守做完各層(原話:「無人值守，有問題就上網查，直到把所有層全部結束為止」)。2026-12-05 在 LandmarkMember 的複本上盤點與實驗,結果見〈實測〉。

PRIOR-ART: 「只擋這次新增的告警」本工具已有([[Projects/新增告警閘_計劃]]:兩版各跑一次比差集),這一層不另立判法,只多一種「怎麼跑」。整棵取出再跑沿用既有的共用隔離工作樹(代碼審修正關卡與 guard kill 在用)。每個專案各寫一份報告用 MSBuild 官方的擴充點(`CustomAfterMicrosoftCommonTargets`,命令列帶檔案路徑),不改消費專案的專案檔。已抑制的結果不算,照 SARIF 2.1.0 的 `suppressions` 欄位與 GitLab 報告轉換器的判法(有 suppressions 就略過,除非狀態是審核中或被駁回)。

RETIRE-IF: 治理帳裡 C# 專案的整專案命令連續兩個月都以環境不可用自動放行(建不起來或逾時),表示推送前跑整個建置不實用,改成只在 CI 跑;或 .NET SDK 提供官方的「只報新增告警」機制時,改用官方的。

## 實測

2026-12-05,LandmarkMember 的 `--shared` 複本(5 個專案、.NET 9):

- 原宣告沒有檔案佔位:新增告警閘回「沒檢查到」,一條都沒跑。硬塞佔位、命令只建伺服器專案:回乾淨,而共用專案實際有一條沒用到變數的告警。
- 多個專案共用同一個報告路徑時互相覆寫(建整個方案後報告裡只剩最後一個專案的 7 條)。
- 命令列直接寫 `-p:ErrorLog=…$(MSBuildProjectName)…`:變數不展開,只寫出一支字面檔名的檔。
- 用注入檔(下面〈用詞〉的報告注入檔)建整個方案:5 個專案各一份 2.1 版報告,檔名帶專案名、目標框架、專案路徑雜湊;完整重建約 4 秒。
- 全新整棵取出:取出 1 秒,還原加建置 8 秒。報告裡的檔案路徑是那棵樹底下的絕對路徑。
- 加一行 `#pragma warning disable CS0168` 之後,那兩條告警照樣出現在報告裡,多一個 `suppressions: [{"kind": "inSource"}]`。
- 建置結束後背景留著 MSBuild 節點與編譯伺服器程序;命令加 `-nodeReuse:false -p:UseSharedCompilation=false` 就不留。
- 報告格式 1.0 與 2.1 讀出的規則代號、檔名、行號完全相同;總路線寫的「1.0 讀錯規則代號」重現不出來,不做。

## 用詞

- **新增告警閘**:`lint-new --diff` 與推送判定裡的同一支判定(`_lint_new_verdict`);宣告在 `.lumos/lint.json`(副檔名 → 命令清單)。
- **檔案命令**:帶檔案佔位(`{LINT_FILES}` 或 `{LINT_FILES_CSV}`)與 `{LINT_SARIF_OUT}` 的宣告命令;閘把改到的檔抽成兩份快照各跑一次。既有行為,這一層不動。
- **整專案命令**:帶 `{LINT_SARIF_DIR}` 的宣告命令。閘把這個佔位換成一個空資料夾的絕對路徑,命令要在裡面寫一份或多份 `*.sarif`。
- **報告注入檔**:閘產生的一支 MSBuild 檔,內容固定:屬性 `LumosSarifDir` 有值時,把每個專案的 `ErrorLog` 設成 `$(LumosSarifDir)/$(MSBuildProjectName)__$(TargetFramework)__<專案檔完整路徑的 StableStringHash>.sarif,version=2.1`。宣告命令裡的 `{LINT_DOTNET_TARGETS}` 會換成這支檔的絕對路徑。
- **C# 範本命令**:`dotnet build <方案檔> -p:CustomAfterMicrosoftCommonTargets={LINT_DOTNET_TARGETS} -p:LumosSarifDir={LINT_SARIF_DIR} --no-incremental -nodeReuse:false -p:UseSharedCompilation=false --nologo -v q`。
- **兩邊**:範圍起點那一版(改動前)與終點那一版(現在)。
- **規則設定檔**:檔名是 `.editorconfig`、`.globalconfig` 或副檔名是 `.ruleset` 的檔。
- **快照**:閘把改到的檔在兩邊的內容各抽一份,放在專案的 `.lumos/lintbase-<隨機>/base/` 與 `head/`(`_lint_new_extract`);檔案命令在快照上跑,指紋也讀快照。
- **指紋**:一條告警的身分(`_lint_new_key`):規則代號、檔名、命中那幾行的程式片段;不含行號。兩邊同一個指紋各出現幾次相減,多出來的才是新增。
- **放行**:`lumos lint-waive <指紋> --note` 寫進 `.lumos/lint-waivers.json` 的逐筆紀錄,被放行的新增告警不擋。
- **沒跑到的種類**(判定結果 `undone` 每筆的 `kind`,既有):`env`(環境類:工具沒裝、跑到一半逾時、跑不出可解析的結果)→ 自動放行並記帳;`budget`(開跑前剩餘時間已不足單條保底秒數)與 `too-long`(參數太長)→ 擋。
- **冒煙**:`lint-check --smoke`,在工作目錄把每條宣告命令真跑一次看有沒有產出可解析的報告。**規則檢查**:`lumos rule-check`,專案自寫規則的檢查,同樣在工作目錄把規則命令真跑一次。
- **要掃的檔**:新增告警閘既有的口徑(`_lint_new_changed_files` 加 `_stack_changed_ok`:測試檔預設不掃,`lint_new.include_test_paths` 列了的副檔名才掃)。

## 範圍

1. **整專案命令的宣告與驗證**:
   - 新函式 `_lint_project_mode(cmd)`:命令字串含 `{LINT_SARIF_DIR}` 就是整專案命令。`_lint_gate_covers` 不動(它只回答「有沒有檔案佔位」,整專案命令對它來說是沒有)。
   - `_lintcheck_validate`:每條命令要有 `{LINT_SARIF_OUT}` 或 `{LINT_SARIF_DIR}` 其中一個(原本只認前者);同一條同時有 `{LINT_SARIF_DIR}` 與檔案佔位或 `{LINT_SARIF_OUT}` 算問題;有 `{LINT_DOTNET_TARGETS}` 卻沒有 `{LINT_SARIF_DIR}` 算問題。
   - `_lint_run_and_parse`(其他所有呼叫端共用的執行入口:冒煙、規則檢查、風險掃描、回合結束檢查)遇到整專案命令一律不開程序、回「沒跑」——那些呼叫端都在工作目錄跑,原樣送出會在工作目錄建一個字面叫 `{LINT_SARIF_DIR}` 的資料夾。
2. **新增告警閘跑整專案命令**(只在 `_lint_new_tools` 這條路,即 `lint-new --diff` 與推送判定):
   - `_lint_new_run_cmds` 先判是不是整專案命令,是就改叫新函式 `_lint_new_run_project`;這個判斷要排在既有「沒有檔案佔位就降級成只記錄不擋」那一步之前(整專案命令沒有檔案佔位,排後面會被降級、永遠跑不到)。時間預算的規則跟檔案命令相同:開跑前剩餘時間不足單條保底秒數 → 記 `budget`(擋);開跑後逾時 → 記 `env`(自動放行)。
   - 兩邊各用 `_isolated_worktree(repo_root, <那一版>, prefix="lumos-lintproj-", sweep_repo=repo_root)` 整棵取出,命令的執行目錄是那棵樹的根;結束後工作樹與暫存資料夾都收掉。起點是空樹(新專案第一次推)時不跑改動前那一邊,那一邊算 0 條告警。
   - 改動前那棵樹的規則設定檔換成現在版(現在版有的寫進去、現在版沒有的刪掉),兩次用同一份規則;專案檔與 `Directory.Build.props` 不換(換了可能讓改動前那一版建不起來)。
   - `{LINT_SARIF_DIR}` 換成暫存資料夾底下那一邊專屬的空資料夾,`{LINT_DOTNET_TARGETS}` 換成寫在暫存資料夾裡的報告注入檔;兩個值都經 shell 引號。
   - 跑完讀資料夾裡每一支 `*.sarif`:解析抽成共用函式 `_lint_sarif_claims(data, root)`(`_lint_run_and_parse` 原本的解析段搬過去、行為不變),`root` 給那棵樹的根,檔案路徑換成專案相對路徑。
   - 只留要掃的檔的告警:現在那一邊照現在路徑;改動前那一邊照舊路徑對回現在路徑(改名的檔)。指紋照舊用閘已經抽好的兩份快照內容算(內容跟那棵樹裡的同一支檔相同)。
   - 任何一邊建不出工作樹、開不了程序、開跑後逾時、資料夾裡沒有任何 `*.sarif`、有一支解析不了:這條命令記成 `env`(跟檔案命令「跑不出可解析的結果」同一類:自動放行並記帳)。命令的離開碼不看(有編譯錯誤時照樣有報告)。報告不套大小上限、整份解析——跟推送前閘對檔案命令的既有做法一致(`_LINT_SARIF_MAX_BYTES` 只管回合結束檢查;推送前閘套上限會讓大型專案超限就自動放行)。
3. **涵蓋核對**(只對帶 `{LINT_DOTNET_TARGETS}` 的整專案命令,因為這時報告檔名由閘決定):
   - 對每一支要掃、現在那一版存在的 `.cs` 檔:從它的資料夾往上找最近一個含 `*.csproj` 的資料夾(用現在那一版的檔案清單);找到的專案檔名(去副檔名)加 `__` 是現在那一邊某份報告檔名的開頭,才算有被檢查到。
   - 找不到專案檔、或那個專案沒有報告:記進判定結果的新欄位 `uncovered`(每筆:檔、原因)。
   - 判定:沒有要擋的東西而 `uncovered` 不空 → 狀態「沒檢查到」(`not-checked`),理由寫幾支檔沒被檢查;`lint-new` 指令逐行列出(最多 20 支,其餘一行「另 N 支」)。有要擋的東西時照擋,`uncovered` 照樣列。
4. **宣告提醒**(只提醒:不進問題清單、不改退出碼):
   - 新函式 `_lint_shape_advisories(config)`,每條「[副檔名 第 N 條] 代號:一句」:N1=命令沒有檔案佔位、也不是整專案命令,推送前只記錄不擋;N2=命令是 `dotnet build` 或 `dotnet msbuild` 而不是整專案命令,推送前不是不跑就是只編到改動檔,改用 C# 範本命令。同一條命令 N2 成立時不再報 N1;detekt 命令不報(它有自己的 P1)。
   - `lint-check` 文字輸出多一段、`--json` 的 `advisories` 併進去;健檢的宣告那一段多一則提醒。
   - `lint-check --smoke` 不跑整專案命令(冒煙在工作目錄跑),改印一行「整專案命令冒煙不跑,用 lumos lint-new --diff 驗」,不算問題。
5. **已抑制的結果不算**(共用解析 `_lint_sarif_claims`,所有讀報告的地方一起變):2.1 版結果帶非空的 `suppressions`、而且其中沒有任何一筆的 `status` 是 `underReview` 或 `rejected` → 略過;1.0 版結果帶非空的 `suppressionStates` → 略過。
6. **C# 測試路徑與併發型樣**:
   - `_PITFALL_DIFF_TEST_PAT` 多認一種:`.cs` 檔位在名字是「<任意>.<任意字母>Test 或 Tests」的資料夾底下(`Foo.Tests/`、`Foo.IntegrationTests/`,T 大寫、要有點)。沒有點的 `ABTests/` 不認(2026-09-12 代碼審的反例:A/B 測試功能模組)。
   - `_nodehome_in_stack_test_dir`:頂層資料夾名是 `<X>.<測試結尾>` 時,除了原本「頂層有 `<X>/` 且有同種檔」之外,另認「頂層有別的資料夾名以 `<X>.` 開頭且有同種檔」(`LandmarkMember.Tests/` 配 `LandmarkMember.Server/`)。
   - 併發型樣 `\bthreading\.` 改成前面不是點也不是識別字元才算(`System.Threading.Tasks` 不中,Python 的 `threading.Thread` 照中)。
7. **文件同步**:
   - csharp-idioms 慣例文件新增〈檢查閘接法〉:C# 範本命令、每個參數為什麼要、測試檔預設不掃與 `include_test_paths` 的開法、時間預算怎麼調。
   - linter 目錄([[Systems/linter精選目錄]])C# 那列改成現況;代碼審與推送手冊提到新增告警閘的那段補整專案命令與 `uncovered`。
   - lands_in 三篇各補:[[Systems/pitfalls-code-loop]](整專案命令怎麼跑、涵蓋核對)、[[Systems/pitfalls-lint-adapter]](兩個新佔位、已抑制不算)、[[Systems/lint-declaration-health]](驗證規則與 N1、N2)。
   - 總路線計劃第 1 層標完成,並記下「1.0 讀錯規則代號重現不出來」。

## 不做

- 回合結束檢查(`lint-new --worktree`)不跑整專案命令:那條路只跑寫死的白名單命令、預算約 19 秒,整個建置放不進去;C# 的回合結束檢查屬總路線第 4 層。
- 風險掃描(`pitfalls --diff` 不帶 `--no-lint` 時)不跑整專案命令:它在工作目錄跑,不取出兩版。
- 多目標框架的專案同一條告警每個框架各報一次:兩邊對稱,不影響差集;只有這次新增目標框架時會多報,走放行。
- `note` 級(提示)照舊算告警:要不要分級留到有實際誤擋再裁。
- 沒有位置的結果(整個專案層級的診斷)照舊不收。
- 不偵測「這次新增了抑制註記」:屬總路線第 3 層(測試防竄改)與第 4 層(規則包)。
- `_is_code_file`(風險分級用)不帶版面呼叫測試檔判法,`Foo.Tests/` 底下檔名不帶 Tests 字尾的輔助檔在分級時照舊算程式檔(偏嚴、不漏審)。
- 專案檔與 `Directory.Build.props` 不換成現在版:這次推送新加分析器套件時,改到的檔裡的既有違規會算成新增,走放行。
- 不改 LandmarkMember 本身(那個資料夾有別人未提交的改動);它內附的工具版本停在 2026-08-17,要更新工具並把宣告改成 C# 範本命令,這道閘才會在那裡生效——收尾回報給使用者決定。
- 整棵取出只有進版控的檔:子模組、LFS、沒進版控但建置需要的檔(本機密鑰設定)不處理,建不起來就落到環境不可用。

## 實務隱患

- 守衛面:動到推送前會擋的閘。檔案命令的路徑不改;整專案命令是新增的路徑,宣告裡沒有 `{LINT_SARIF_DIR}` 的專案行為不變(條款 S2 的對照案例釘住)。
- 效能:整專案命令每次推送多兩次整棵取出加兩次完整建置。實測 5 個專案共約 18 秒;大型方案可能超過預設總預算 300 秒,那時跑到一半逾時的落到環境不可用自動放行、放行小結有提醒(第 0 層做的);前一條命令把時間用光、這條開跑前就不足保底秒數的會擋(`budget`,既有規則)。專案可調 `lint_new.budget_sec`。
- 資源:建置在系統暫存區的工作樹裡留下 `obj/`、`bin/`,隨暫存資料夾一起刪;被強殺時的殘骸由 `_isolated_worktree` 的殘骸清掃(超過一天、同前綴)收。範本命令關掉常駐程序,不然 MSBuild 節點與編譯伺服器會留在背景、執行目錄指向已刪的資料夾。
- 資源:報告大小——2.1 版每個專案約 400 KB(5 個專案共約 2 MB);整份讀進記憶體解析,不套上限(理由見範圍 2 最後一條)。上百個專案的方案會到數十 MB、解析吃數百 MB 記憶體,跟推送前閘對其他工具的現況相同。
- 並行:兩個會談同時推,各自的暫存資料夾與工作樹互不相干;`git worktree add` 會在版本庫登記一筆、結束時移除並 `prune`(既有共用函式的行為)。
- 錯誤處理:整專案命令開跑後的失敗都是 `env`(自動放行並記帳),不會變成擋下;只有開跑前時間不足(`budget`)照既有規則擋。涵蓋核對只會讓狀態從乾淨變成沒檢查到,不會擋。
- 安全:宣告命令本來就由專案自己寫、閘照跑(既有信任邊界);新佔位換進去的值是閘自己建的暫存路徑,經 shell 引號。報告裡的路徑只拿來對要掃的檔,不拿來讀寫檔案。
- 相容:`_lintcheck_validate` 放寬「一定要有 `{LINT_SARIF_OUT}`」為二選一;舊版工具讀到整專案命令會報缺佔位(格式問題),不會去跑它。
- 已抑制不算會改到所有讀報告的地方:原本算進去的已抑制告警不再出現在風險掃描與新增告警裡——方向是少報,不會多擋。
- 測試路徑樣式多認一種,會讓 `Foo.Tests/` 底下的 `.cs` 從「當正式碼掃型樣、進新增告警閘」變成「當測試檔略過」(跟其他語言的測試資料夾一致);要照樣檢查測試檔的專案設 `lint_new.include_test_paths: ["cs"]`。
- 已排除:金流:只改檢查工具怎麼跑與怎麼讀報告,不碰付款或金額
- 已排除:對外送出:不呼叫外部服務;建置還原套件走專案自己的 NuGet 設定,跟平常建置相同
- 已排除:不可逆:只在暫存區建工作樹、結束時收掉;不寫專案的檔,不改帳

REVISIT:2027-01-15 查治理帳裡 C# 專案整專案命令的結果分布(乾淨、擋下、自動放行各幾次);自動放行過半就照 RETIRE-IF 改到 CI。

REVISIT:2027-01-15 看有沒有 `note` 級告警造成的擋下或放行紀錄;有就把 `note` 改成不算。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 兩版各跑一次比差集,只擋新增 | 本工具既有的新增告警閘 | [[Projects/新增告警閘_計劃]] |
| C# 沒被涵蓋的原因是快照只有改動檔、編譯起不來 | linter 目錄的實測紀錄 | [[Systems/linter精選目錄]] |
| 整棵取出再跑 | 既有共用隔離工作樹;實測取出 1 秒、建置 8 秒 | 實測 2026-12-05:LandmarkMember 複本 `git worktree add --detach` 後 `dotnet build` 整個方案,計時 |
| 每個專案各寫一份報告,不改專案檔 | MSBuild 的 `CustomAfterMicrosoftCommonTargets` 可在命令列指定一支額外匯入的檔 | https://learn.microsoft.com/en-us/visualstudio/msbuild/customize-net-builds |
| 報告檔名帶專案路徑雜湊 | MSBuild 屬性函式 `StableStringHash` | https://learn.microsoft.com/en-us/visualstudio/msbuild/property-functions |
| 報告格式指定 2.1 | 編譯器選項 `ErrorLog` 預設 1.0,`version=2.1` 出 2.1 | https://learn.microsoft.com/dotnet/csharp/language-reference/compiler-options/errors-warnings |
| 命令列的 `$(MSBuildProjectName)` 不展開、要用注入檔 | 實測 | 實測 2026-12-05:命令列 `-p:ErrorLog=…$(MSBuildProjectName).sarif` 只寫出一支字面檔名的檔;改用注入檔後 5 個專案各一份 |
| 已抑制的結果不算 | SARIF 2.1.0 `result.suppressions`;GitLab 報告轉換器略過有 suppressions 的結果,狀態是審核中或被駁回的除外 | https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html 、https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/26 |
| 編譯器把已抑制的告警照樣寫進報告 | 實測 | 實測 2026-12-05:加 `#pragma warning disable CS0168` 後報告仍有那兩條,帶 `suppressions: [{"kind":"inSource"}]` |
| 範本命令關掉常駐程序 | 實測 | 實測 2026-12-05:建置後 `pgrep` 看到 MSBuild 節點(`/nodeReuse:true`)與 VBCSCompiler 留在背景 |
| .NET 測試專案資料夾叫 `<專案>.Tests` | 微軟單元測試文件的命名慣例 | https://learn.microsoft.com/dotnet/core/testing/unit-testing-best-practices |
| 沒有點的 `ABTests/` 不認 | 2026-09-12 代碼審反例 | `scripts/lumos` 的 `_nodehome_in_stack_test_dir` 說明文字 |
| 缺佔位要點名 | 既有 detekt 宣告提醒的做法(只看字面、只提醒) | [[Projects/Android的detekt規則說實話_計劃]] |

## 驗收條款

- [S1] [scope:1] 當宣告命令只有 `{LINT_SARIF_DIR}`,`lint-check` 應 判格式健康;同一條又帶 `{LINT_FILES}` 或 `{LINT_SARIF_OUT}`、或有 `{LINT_DOTNET_TARGETS}` 卻沒有 `{LINT_SARIF_DIR}`、或兩種輸出佔位都沒有時 應 各列一個問題;把整專案命令交給共用執行入口時 應 回沒跑、不開程序、工作目錄不多出任何檔 [test:t_cs_gate_project_cmd_validate]
- [S2] [scope:2] 當 C# 專案宣告整專案命令、範圍在一支檔加一條新告警並在另一支檔的舊告警上方插一行,新增告警閘 應 擋下且只列那一條新告警;工作目錄內容跟終點不同時結果 應 不變;改名而告警沒變的檔 應 不算新增;總預算比單條保底秒數還小時 應 記成 `budget` 並擋下;現在版新增規則設定檔讓既有違規多報時 應 不算新增;改動前那一邊沒寫出任何報告時 應 判環境不可用;起點是空樹時現在那一邊的告警 應 全算新增;跑完 應 沒有殘留的工作樹登記與暫存資料夾;同一個專案改用檔案命令宣告時 應 照舊走快照路徑 [test:t_cs_gate_project_mode_blocks_new,t_cs_gate_project_mode_edges]
- [S3] [scope:3] 當整專案命令帶 `{LINT_DOTNET_TARGETS}`、改到的 `.cs` 檔所屬專案沒有報告或不屬於任何專案檔,新增告警閘 應 判沒檢查到並在 `uncovered` 列出那支檔;同時有新增告警時 應 照擋且照列;命令不帶 `{LINT_DOTNET_TARGETS}` 時 應 不做涵蓋核對;沒檢查到的檔超過 20 支時 `lint-new` 文字輸出 應 只列 20 支再一行「另 N 支」 [test:t_cs_gate_project_coverage]
- [S4] [scope:4] 當宣告有一條沒有任何佔位的 `dotnet build` 命令,`lint-check` 應 印出點名那一條的 N2 提醒且退出碼照舊;非 dotnet 的無佔位命令 應 得 N1;detekt 命令與整專案命令 應 不得 N1、N2;`--json` 的 `advisories` 應 含同樣的句子;`--smoke` 遇到整專案命令 應 不執行它並印「冒煙不跑」;健檢 應 多一則提醒 [test:t_cs_gate_lintcheck_names_missing_placeholder]
- [S5] [scope:5] 當 2.1 版報告的結果帶非空 `suppressions`,解析 應 略過那一條;其中一筆 `status` 是 `rejected` 或 `underReview` 時 應 照收;1.0 版結果帶非空 `suppressionStates` 時 應 略過;沒有這些欄位的 應 照收 [test:t_cs_gate_sarif_suppressed_skipped]
- [S6] [scope:6] 當路徑是 `LandmarkMember.Tests/Helpers/Fx.cs` 或 `Foo.IntegrationTests/A.cs`,測試路徑樣式 應 認成測試;`ABTests/Exp.cs`、`Foo.Tests/tool.py`、`Foo.tests/a.cs` 應 不靠新認法命中;頂層有 `LandmarkMember.Server/` 且含 `.cs` 時 `LandmarkMember.Tests/Helpers/Fx.cs` 應 被每支檔有家的判法認成測試、沒有任何 `LandmarkMember.` 開頭的兄弟資料夾時 應 不認;改動行是 `using System.Threading.Tasks;` 時 應 不出「共享狀態有沒有鎖保護」那一題,`threading.Thread(target=f)`(不含 `Lock(`,免得被同一條樣式的另一段命中)應 照出 [test:t_cs_gate_test_paths_and_threading]
- [S7] [scope:7] 當這次提交合併,csharp-idioms 慣例文件、linter 目錄、代碼審與推送手冊 應 提到整專案命令 [manual:推送前跑三個 grep:skills/csharp-idioms/SKILL.md 含 LINT_SARIF_DIR、linter精選目錄 含 整專案命令、代碼審與推送手冊含 uncovered;改動前三者都是 0 筆]
- [S8] [scope:2,3] 當 LandmarkMember 複本宣告 C# 範本命令、分支在共用專案加一條沒用到變數的告警,`lint-new --diff` 應 擋下並列出那一條,而主線上既有的告警 應 不列 [manual:在 --shared 複本上真跑 dotnet,結果寫成驗證紀錄連回這篇]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `{"cs": ["build -o {LINT_SARIF_DIR}"]}` | 問題 0 個 | 本計劃範圍 1 |
| S1 | `{"cs": ["build {LINT_FILES} -o {LINT_SARIF_DIR}"]}` | 問題 1 個,點名第 0 條 | 本計劃範圍 1 |
| S1 | `{"cs": ["build -p:X={LINT_DOTNET_TARGETS} > {LINT_SARIF_OUT}"]}` | 問題 1 個 | 本計劃範圍 1 |
| S1 | 共用執行入口收到整專案命令 | 回 (空清單, 沒跑);測試替身記錄開程序 0 次;工作目錄檔案清單前後相同 | 實測 2026-12-05:字面檔名會被寫進執行目錄 |
| S2 | 兩個專案;起點 `A/Foo.cs` 有一條舊告警;終點在它上方插一行,並在 `B/Bar.cs` 加一條新告警 | 擋下;新增 1 條,檔是 `B/Bar.cs` | 實測 2026-12-05:原做法上方插一行舊告警全變新增 |
| S2 | 同上,工作目錄另有沒提交的第三條告警 | 結果相同(新增 1 條) | 總路線第 1 層「檢查跑在範圍終點」 |
| S2 | `A/Old.cs` 改名成 `A/New.cs`,告警行沒變 | 新增 0 條 | 既有新增告警閘的改名對應 |
| S2 | 終點新增 `.editorconfig` 開一條規則,`A/Foo.cs` 改一行無關的字、既有違規原本就在 | 新增 0 條 | 既有新增告警閘「兩次用同一份規則」 |
| S2 | 改動前那一邊的假建置工具不寫任何報告 | 狀態 env-unavailable | 既有「跑不出可解析的結果」歸環境類 |
| S2 | 起點是空樹,終點兩支檔各一條告警 | 新增 2 條 | 既有空樹起點的處理 |
| S2 | 宣告兩條整專案命令,總預算設成比單條保底秒數還小 | 兩條都記 `budget`;擋下 | 既有規則:開跑前時間不足不用必然逾時的值去跑 |
| S2 | 任一案例跑完 | `git worktree list` 只有一筆;暫存區沒有 `lumos-lintproj-` 開頭的資料夾 | 全域規則:暫存跑完就清 |
| S3 | 三個專案,假建置工具只建前兩個;終點改第三個專案的 `C/Baz.cs`(沒有新告警) | 狀態 not-checked;`uncovered` 含 `C/Baz.cs` | 實測 2026-12-05:只建一個專案回乾淨 |
| S3 | 終點改 `tools/gen.cs`(上層沒有任何專案檔) | `uncovered` 含 `tools/gen.cs` | 本計劃範圍 3 |
| S3 | 同第一列,另在 `A/Foo.cs` 加一條新告警 | 擋下;`uncovered` 照樣含 `C/Baz.cs` | 本計劃範圍 3 |
| S3 | 命令不帶 `{LINT_DOTNET_TARGETS}` | `uncovered` 空;狀態 clean | 報告檔名不由閘決定時無從核對 |
| S4 | `{"cs": ["dotnet build App.sln"]}`(另有 `{LINT_SARIF_OUT}` 以過格式) | 輸出含「[cs 第 1 條] N2」;退出碼 0 | 實測 2026-12-05:`lint-check` 印宣告健康、不提不會擋 |
| S4 | `{"py": ["mytool --out {LINT_SARIF_OUT}"]}` | 含「[py 第 1 條] N1」 | 本計劃範圍 4 |
| S4 | detekt 無佔位命令;C# 範本命令 | 都不含 N1、N2 | detekt 已有 P1,不重複 |
| S5 | 結果帶 `suppressions: [{"kind": "inSource"}]` | 解析出 0 條 | 實測 2026-12-05 的報告形狀 |
| S5 | 結果帶 `suppressions: [{"kind": "external", "status": "rejected"}]` | 解析出 1 條 | GitLab 報告轉換器的判法 |
| S5 | 1.0 版結果帶 `suppressionStates: ["suppressedInSource"]` | 解析出 0 條 | SARIF 1.0 的同義欄位 |
| S6 | `LandmarkMember.Tests/Helpers/Fx.cs` | 樣式命中 | 微軟命名慣例 |
| S6 | `ABTests/Exp.cs` | 樣式不命中 | 2026-09-12 代碼審反例 |
| S6 | 改動行 `using System.Threading.Tasks;` | 風險掃描沒有「共享狀態有沒有鎖保護」 | 實測 2026-12-05 盤點 |
| S6 | 改動行 `t = threading.Thread(target=f)`(`.py`) | 有那一題 | 既有行為要保住;不用 `threading.Lock()` 是因為樣式另有一段認 `Lock(` |
| S7 | 合併後跑三個 grep | 三者都至少 1 筆 | 本計劃範圍 7 |
| S8 | LandmarkMember 複本、宣告 C# 範本命令;分支在共用專案的一支檔加 `int unusedProbe;` | `lint-new --diff` 退出碼 1,列出 CS0168 與那支檔;主線既有的告警一條都不列 | 實測 2026-12-05:原宣告下同樣改動回沒檢查到或乾淨 |

## 回退

整專案命令是新增的路徑:還原這次提交,宣告裡帶 `{LINT_SARIF_DIR}` 的命令會被舊版判成格式問題(缺 `{LINT_SARIF_OUT}`),推送前閘不跑它,回到這一層之前的狀態。測試總檔是錨點檔,實作時要 `lumos anchor approve`;還原時 baseline 一併還原。

## 審計修正紀錄

(設計審後填)
