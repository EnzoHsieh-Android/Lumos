---
type: project
status: done
created: 2026-12-05
updated: 2026-12-05
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/pitfalls-code-loop
  - Systems/pitfalls-lint-adapter
  - Systems/lint-declaration-health
  - Systems/guard-kill
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
  - "[[Projects/CSharp誠實層_沒檢查要講_計劃]]"
---
# CSharp檢查閘真的擋_計劃

## 白話

C# 的檢查(編譯器與分析器的告警)要整個專案一起編才跑得起來。推送前的新增告警閘現在只把「改到的那幾支檔」抽出來跑檢查命令,所以 C# 專案宣告的 `dotnet build` 命令只有兩種下場:沒帶檔案佔位,整條不跑,推送照過、只多一行提醒;硬塞檔案佔位,只編到一個專案就回報乾淨。兩種都等於 C# 的告警沒有進閘。

這一層讓 C# 的告警真的進推送前的閘:

- 多一支宣告檔放「整專案命令」:閘把改動前、改動後兩個版本各整棵取出來、各跑一次,再比出這次新增的告警。
- 命令可以順便交一份「這份報告看了哪些檔」的清單;改到的檔不在清單裡,就講「沒檢查到」,不說乾淨,也不把它的告警算成新增。
- C# 專屬的細節(怎麼叫 `dotnet build`、怎麼讓每個專案各交一份報告與清單)放在一支獨立的轉接指令 `lumos dotnet-sarif`,閘本身不認識任何語言。
- 整專案命令的報告裡,程式用註記關掉的告警不算告警,但「這次新關掉幾條」會印出來讓人看到。
- `System.Threading.Tasks` 不再被當成 Python 的 threading。

## 為什麼

總路線第 1 層([[Projects/CSharp後端平移總路線_計劃]])。使用者 2026-12-05 裁定無人值守做完各層(原話:「無人值守，有問題就上網查，直到把所有層全部結束為止」)。2026-12-05 在 LandmarkMember 的複本上盤點與實驗,結果見〈實測〉。

PRIOR-ART: 「只擋這次新增的告警」本工具已有([[Projects/新增告警閘_計劃]]:兩版各跑一次比差集),這一層不另立判法,只多一種「怎麼跑」。整棵取出沿用既有的共用隔離工作樹(代碼審修正關卡與 guard kill 在用)。另開一支宣告檔沿用依賴掃描 `.lumos/lint-deps.json` 的先例(不同跑法的命令不塞進 `.lumos/lint.json`)。語言專屬的接法放轉接指令,沿用 `lumos dart-sarif`、`lumos sqlfluff-sarif` 的先例。每個專案各寫一份報告用 MSBuild 官方的擴充點(`CustomAfterMicrosoftCommonTargets`);「看了哪些檔」用 MSBuild 的 `Compile` 項目清單寫出。已抑制的結果分開處理,照 SARIF 2.1.0 的 `suppressions` 欄位與 GitLab 報告轉換器的判法。

RETIRE-IF: 治理帳裡新增告警閘的自動放行事件、原因含「整專案命令」的,連續兩個月每月都有、而且筆數多過同期 `uncovered` 與 `suppressed-new` 兩種事件的合計(擋下事件在帳上分不出是不是整專案命令造成的,不拿來當分母),表示推送前跑整個建置不實用,改成只在 CI 跑;或 .NET SDK 提供官方的「只報新增告警」機制時,改用官方的。

## 實測

2026-12-05,LandmarkMember 的 `--shared` 複本(5 個專案、.NET 9)與自建的兩個專案小方案:

- 原宣告沒有檔案佔位:新增告警閘回「沒檢查到」,一條都沒跑。硬塞佔位、命令只建伺服器專案:回乾淨,而共用專案實際有一條沒用到變數的告警。
- 多個專案共用同一個報告路徑時互相覆寫。命令列直接寫 `-p:ErrorLog=…$(MSBuildProjectName)…`:變數不展開。
- 用注入檔(〈用詞〉)建整個方案:5 個專案各一份 2.1 版報告;完整重建約 4 秒。全新整棵取出:取出 1 秒,還原加建置 8 秒。報告裡的檔案路徑是那棵樹底下的絕對路徑。
- 注入檔加一個排在編譯前的步驟、把 `Compile` 項目清單寫成檔:清單含用連結編進來的別處的檔(`..\Shared\S.cs`),不含被 `Compile Remove` 排除的檔,另含 `obj/` 底下自動產生的檔;檔頭有 BOM。
- 上游專案有編譯錯誤時:上游照樣有報告與清單(編譯前就寫了清單),下游專案完全沒有報告也沒有清單。
- 預設設定的專案,報告裡除了 `warning` 級,還有 `note` 級的結果(例 CA1822、CA1050);`dotnet build` 的輸出不印這些。
- 加一行 `#pragma warning disable CS0168` 之後,那兩條告警照樣出現在報告裡,多一個 `suppressions: [{"kind": "inSource"}]`。
- 建置結束後背景留著 MSBuild 節點與編譯伺服器程序;加 `-nodeReuse:false -p:UseSharedCompilation=false` 就不留。
- 屬性值含分號時 MSBuild 直接拒收(`MSB1006`);`ErrorLog` 的路徑含逗號時編譯器把逗號後面當成選項。
- 報告格式 1.0 與 2.1 讀出的規則代號、檔名、行號完全相同;總路線寫的「1.0 讀錯規則代號」重現不出來,不做。

## 用詞

- **新增告警閘**:`lint-new --diff` 與推送判定裡的同一支判定(`_lint_new_verdict`)。
- **檔案命令**:`.lumos/lint.json` 裡帶檔案佔位(`{LINT_FILES}` 或 `{LINT_FILES_CSV}`)與 `{LINT_SARIF_OUT}` 的宣告命令;閘把改到的檔抽成兩份快照各跑一次。既有行為,這一層不動。
- **快照**:閘把改到的檔在兩邊的內容各抽一份,放在專案的 `.lumos/lintbase-<隨機>/base/` 與 `head/`(`_lint_new_extract`);檔案命令在快照上跑,指紋也讀快照。
- **指紋**:一條告警的身分(`_lint_new_key`):規則代號、檔名、命中那幾行的程式片段;不含行號。兩邊同一個指紋各出現幾次相減,多出來的才是新增。
- **放行**:`lumos lint-waive <指紋> --note` 寫進 `.lumos/lint-waivers.json` 的逐筆紀錄,被放行的新增告警不擋。
- **沒跑到的種類**(判定結果 `undone` 每筆的 `kind`,既有):`env`(環境類:工具沒裝、跑到一半逾時、跑不出可解析的結果)→ 自動放行並記帳;`budget`(開跑前剩餘時間已不足單條保底秒數 `per_cmd_floor_sec`)與 `too-long` → 擋。
- **兩邊**:範圍起點那一版(改動前)與終點那一版(現在)。
- **整專案宣告檔**:`.lumos/lint-project.json`,形狀 `{"<副檔名>": ["<命令>", …]}`(副檔名不帶點、小寫,同 `.lumos/lint.json` 的鍵)。舊版工具不認得這支檔,會整支忽略。
- **整專案命令**:整專案宣告檔裡的命令。必有 `{LINT_SARIF_DIR}`;不准有檔案佔位與 `{LINT_SARIF_OUT}`;可以有 `{LUMOS}`。
- **報告資料夾**:閘替每條整專案命令、每一邊各建一個空資料夾(兩條命令、兩邊就是四個),絕對路徑換進 `{LINT_SARIF_DIR}`。命令要在裡面寫一份或多份 `*.sarif`。
- **涵蓋清單**:報告資料夾裡跟某份報告同名、副檔名換成 `.covered` 的文字檔(`Foo.sarif` 配 `Foo.covered`),一行一個那份報告看過的檔的絕對路徑(UTF-8,檔頭 BOM 可有可無)。選配:命令不寫,閘就不做涵蓋核對。沒有同名報告的清單不算數。
- **`{LUMOS}`**:換成「跑這次閘的 Python 執行檔 加 這支 lumos 主程式」的絕對路徑(各自加 shell 引號)。兩邊都用同一支工具,不用那棵樹裡內附的版本。
- **轉接指令**:`lumos dotnet-sarif --project <方案檔或專案檔> --out-dir <資料夾> [-- <額外的 dotnet build 參數>]`(`--project` 必填:資料夾裡有兩支方案檔或專案檔時 `dotnet build` 會直接失敗)。不載知識圖譜。它在 `<資料夾>` 寫一支注入檔,再跑 `dotnet build <方案檔或專案檔> -p:CustomAfterMicrosoftCommonTargets=<注入檔> -p:LumosSarifDir=<資料夾> --no-incremental -nodeReuse:false -p:UseSharedCompilation=false --nologo -v q <額外參數>`。
- **注入檔**:轉接指令寫出的 MSBuild 檔,內容固定:屬性 `LumosSarifDir` 有值時,把每個專案的 `ErrorLog` 設成 `<資料夾>/<消毒過的專案名>__<目標框架>__<專案檔完整路徑的 StableStringHash>.sarif,version=2.1`(消毒=專案名裡英數、底線、點、連字號以外的字元一律換成底線,用 MSBuild 屬性函式裡的正則取代;專案名含逗號時不消毒會讓編譯器把逗號後面當選項),並在編譯前把 `Compile` 項目的完整路徑寫進同名的 `.covered`。
- **C# 範本宣告**:`.lumos/lint-project.json` 寫 `{"cs": ["{LUMOS} dotnet-sarif --project <方案檔> --out-dir {LINT_SARIF_DIR}"]}`。
- **要掃的檔**:新增告警閘既有的口徑,而且是抽快照、剔掉太大的檔之後剩下的那些(`head_files` 的鍵;測試檔預設不掃,`lint_new.include_test_paths` 列了的副檔名才掃)。
- **整專案佔位**:常數 `_LINT_PROJECT_DIR_TOKEN = "{LINT_SARIF_DIR}"`;「這條命令是不是整專案命令」只由 `_lint_is_project_cmd(cmd)` 一支回答(含這個佔位就是),其他地方不各自比字面。
- **冒煙**:`lint-check --smoke`,在工作目錄把每條宣告命令真跑一次看有沒有產出可解析的報告。

## 範圍

1. **整專案宣告檔的讀取與驗證**:
   - 新函式 `_lint_project_load(repo_root)` 回 `({副檔名: [命令…]}, 錯誤訊息或 None)`;沒有檔回空。寫法照 `_lint_deps_load`。讀工作目錄那一份(跟 `.lumos/lint.json` 相同)。
   - 新函式 `_lintproject_validate(config)` 回問題清單(每項 `{stack, issue}`,`stack` 寫 `project:<副檔名>`):頂層要是物件、值要是非空清單、命令要是非空字串、必有 `{LINT_SARIF_DIR}`、不准有 `{LINT_FILES}`、`{LINT_FILES_CSV}`、`{LINT_SARIF_OUT}`、`{LINT_SARIF_DIR}` 與 `{LUMOS}` 不准單獨包在一對引號裡(換進去的值已加過 shell 引號;同 `_lint_csv_quoted_alone` 的理由)。
   - `_lintcheck_validate`(管 `.lumos/lint.json`)多一條:命令含 `{LINT_SARIF_DIR}` 算問題,訊息指向整專案宣告檔。其餘不變(仍然必有 `{LINT_SARIF_OUT}`)。
   - `lint-check` 與健檢宣告那一段:兩支宣告檔都讀、問題併成一份;只有整專案宣告檔的專案也算「有宣告」。`lint-check --smoke` 不跑整專案命令,印一行「整專案命令 N 條冒煙不跑(要整棵取出兩版才跑得起來),用 lumos lint-new --diff <起點>..HEAD 驗」;宣告全是整專案命令時收尾句寫「格式通過」,不寫「冒煙通過」。
   - `_lint_run_and_parse`(冒煙、規則檢查、風險掃描、回合結束檢查共用的執行入口)遇到含 `{LINT_SARIF_DIR}` 的命令不開程序、回「沒跑」(防有人把整專案命令誤寫進 `.lumos/lint.json`)。
   - `_lint_new_declared` 不動(回合結束檢查也叫它,改寬會讓只有整專案宣告的專案在回合結束時拿到「這回合改的副檔名沒有對應的檢查工具宣告」這句錯話);`lint-new --diff` 與推送判定那條路(`_lint_new_verdict`、`_lint_new_tools`)的「有沒有宣告」另用 `_lint_new_declared(repo_root) or 整專案宣告檔有任何命令` 判。回合結束檢查對只有整專案宣告的專案照舊回「沒有宣告」(`no-config`),這是現況、不改。
   - 整專案宣告檔不是合法 JSON 或頂層不是物件:`lint-check` 照 `.lumos/lint.json` 壞掉時的既有處理(退出碼 2、`--json` 同形狀);新增告警閘只把整專案這一段記成一筆 `env`(`detail`「整專案命令:.lumos/lint-project.json 讀不了」),`.lumos/lint.json` 的檔案命令照跑——新加的選配檔壞掉,不該連帶停掉別的語言原本在跑的檢查。
   - `lint-check` 與健檢印問題時,標頭寫明是哪一支宣告檔(現在三處標頭與健檢兩處都寫死 `.lumos/lint.json`);只有整專案宣告檔的專案,綠勾那句寫 `.lumos/lint-project.json`。
   - `_lintproject_validate` 判「有沒有檔案佔位」時呼叫既有的 `_lint_gate_covers(cmd)`,自己不寫檔案佔位的字面(有一支測試守著「只有名單內的函式可以提到檔案佔位字面」)。
2. **新增告警閘跑整專案命令**(只在 `_lint_new_tools`,即 `lint-new --diff` 與推送判定;回合結束檢查那條路不讀整專案宣告檔):
   - `_lint_new_tools` 在檔案命令跑完之後,呼叫新函式 `_lint_new_run_projects(repo_root, proj, ctx, cfg, out, budget_end)`。`proj` 是整專案宣告;`ctx` 帶 `base_ref`、`head_ref`、改名對照 `pairs`、`base_files`、`head_files`(都是 `_lint_new_tools` 手上已有的),另加 `deleted`(這次刪掉的檔的舊路徑)。`_lint_new_run_cmds` 的簽名與回合結束檢查那個呼叫端都不動。
   - 觸發:某個副檔名的整專案命令,在「要掃的檔」或「這次刪掉的檔」裡有那個副檔名時才跑(刪掉一支檔害沒改的檔編不過,跟改簽章是同一種事)。哪支檔屬於哪個副檔名用既有的 `_lint_new_cmd_targets` 判(把整專案宣告餵給它,跟檔案命令同一套),不另寫比副檔名的程式;刪掉的檔在現在那一版讀不到內容,只照檔名的副檔名判。`_lint_new_changed_files` 現在遇到刪除直接跳過,改成另外回傳刪除清單(它的既有回傳值不變,多一個選填的收集參數)。「沒有要掃的檔」與「這次改動的副檔名沒有對應的檢查工具宣告」兩個早退,在有整專案命令要跑時都不早退。
   - 順序:先改動前、再現在;一次只取出一棵樹,用完收掉再取下一棵(磁碟峰值一棵樹加一份建置輸出,位置是系統暫存資料夾)。起點是空樹時不跑改動前那一邊。同一個副檔名有多條命令時,同一棵樹裡照宣告順序逐條跑,每條命令各有自己的空報告資料夾。
   - 時間(判法跟檔案命令相同,不另立一套):每條命令在每一邊開跑前(取出之後)看一次剩餘預算,取出之前也看一次;不足 `per_cmd_floor_sec` 就不跑、那條記 `budget`(擋)。開跑後逾時記 `env`(自動放行)。兩種的 `detail` 都寫「可調 lint_new.budget_sec」。`_cl_say_lint_next`(擋下後印下一步的那支)對 `budget` 多印一行同樣的指引。
   - **一條命令在任一邊記了 `env`,它就到此為止**:另一邊不再跑它、不再替它記別的(跟檔案命令「一邊失敗就整條記環境類」相同)。否則第一邊逾時用光預算、第二邊會被判成 `budget` 而擋下,跟「逾時是自動放行」矛盾。
   - 取出:`_isolated_worktree(repo_root, <那一版>, prefix="lumos-lintproj-", sweep_repo=repo_root)`;命令的執行目錄是那棵樹的根。`_isolated_worktree` 本身補一處:建樹那一步被例外打斷時(現在只刪暫存資料夾),多跑一次 `git worktree remove -f -f <樹>` 與整批清理(2026-12-28 起拿掉整批清理,只解除自己那一筆,見 [[Systems/暫存工作樹收尾]])——建到一半被殺的樹,登記會留著「初始化中」的鎖,單一個 `--force` 與 `prune` 都收不掉(實測;資料夾先刪掉再跑 `remove -f -f` 也收得掉)。這個補強對它既有的使用者也生效(只在例外路徑多兩個 git 呼叫),說明寫進那支函式的家 [[Systems/guard-kill]]。
   - 開程序:用既有的 `_kill_run(命令, 樹的根, 逾時)`,不用 `_lint_spawn`、不替它加參數。`_kill_run` 已經做到這一層要的每一件事:開在自己的程序群組、登記進 `_KILL_RUN_LIVE`(第二個終止訊號強制結束前會照這張表收程序群組)、逾時與 `KeyboardInterrupt` 時整組強殺、回傳輸出尾段與有沒有逾時。命令字串包成 `( <命令> ) </dev/null`(標準輸入接空裝置,建置工具不會卡在等輸入)。
   - 中斷:整段 `_lint_new_run_projects` 包在既有的 `_situation_rule_signals(force_rc=130, debounce=2.0)` 裡(不另寫處理器):第一個 SIGTERM、SIGHUP、Ctrl-C 轉成 `KeyboardInterrupt`——它不是 `Exception`,推送判定外層那個「出例外就放行」的 `except Exception`(`_codeloop_lint_new_step`)接不到,所以被中斷不會變成放行;第二個訊號強制結束,離開碼 130(預設的 2 會被推送前掛鉤當成「工具出錯、放行」);兩秒內連到的同號訊號算同一個(對話工具逾時常在幾毫秒內送兩個)。
   - 佔位:`{LINT_SARIF_DIR}` 換成那條命令那一邊專屬的空資料夾,`{LUMOS}` 照〈用詞〉,都加 shell 引號;辨認與替換照檔案命令換 `{LINT_SARIF_OUT}` 的同一種做法(字面替換加 shell 引號),不另寫解析器。
   - 讀報告:一條命令跑完就讀它的資料夾:`*.sarif` 照檔名順序一份一份讀,每份解析完立刻過濾、丟掉其餘再讀下一份。解析抽成共用函式 `_lint_sarif_claims(data, root, skip_levels=(), split_suppressed=False)`(`_lint_run_and_parse` 原本的解析段搬過去;它不帶新參數呼叫,行為不變)。每條結果多帶一個 `level`:讀 SARIF 結果的 `level`,沒寫就當 `warning`(2.1 與 1.0 的預設都是它)。整專案命令傳 `skip_levels=("note", "none")`(範圍 5)與 `split_suppressed=True`(範圍 4)。過濾後留三種:①落在要掃的檔的結果;②`error` 級、落在不是這次改到的檔的結果(測試路徑也留:編不過不分是不是測試;不分副檔名:Razor 頁面的錯誤報在 `.cshtml`、`.razor`,套件與專案檔的錯誤報在 `.csproj`);③`error` 級、沒有檔案位置的結果(真的編譯器對「找不到原始檔」「沒有進入點」不給位置;檔名欄寫「(專案層級,沒有檔案位置)」、訊息裡取出樹的路徑先拿掉,當連帶的編譯錯誤比)。整專案命令這條路解析出來的訊息,不論有沒有位置,取出樹的路徑都先拿掉再截字。解析函式多一個只有整專案命令會給的參數 `locless=True`,檔案命令照舊不收沒有位置的結果。
   - 對檔:現在那一邊照現在路徑;改動前那一邊照舊路徑對回現在路徑(用 `pairs`)。指紋照舊用兩份快照內容算。同一副檔名多條命令的結果併在一起比(同一條結果被兩條命令各報一次時,兩邊都各多一次,差集不變)。
   - **連帶的編譯錯誤**(②那一種):改了或刪了一支檔,沒改到的另一支檔編不過——錯誤落在沒改的檔上。這一組另外比:身分用(規則代號、檔路徑、訊息文字)算(那些檔不在快照裡,不讀內容),現在比改動前多出來的算新增告警(照擋、照樣能逐筆放行)。**統一規則(代碼審第二輪改)**:現在那一版的 `error` 一律進比對,只有改動前的報告裡同一條也在才抵掉——不看涵蓋清單列了沒、不看落在哪種副檔名的檔、不看有沒有位置;起點是空樹(改動前那邊沒跑)或改動前那邊一份報告都沒有時,全算新增。原本逐情況判「比不比得出來」(兩邊清單都列到才比、兩邊都有報告才比、這次才新增又不掃的檔不比),連兩輪代碼審各從一種沒列到的情況把編不過的提交判成乾淨,所以改成證明不了改動前就在的一律算新增。代價:上游專案在改動前編不過、下游專案因此沒被編到,這次修好上游後下游原有的錯誤會被算成新增(要逐筆放行或一起修)。例外只有一種:改動前沒有任何報告、現在那邊也沒有涵蓋清單時,整條命令照舊記成環境類(沒檢查到)。`warning` 級的連帶告警不比(〈不做〉)。改動前那一邊的路徑照改名對照換成現在的路徑,對照表收這次所有改到的檔(含不掃的測試檔)。**觸發**:這次改到、刪掉的檔、改名前的舊路徑裡有那個副檔名就跑整專案命令(`.cs` 改名成別的副檔名等於專案少一支原始檔),不掃的檔(測試路徑底下的)也算——只改測試檔也可能讓測試專案編不過。整專案宣告檔讀不了時,這次有任何改動就記一筆環境類,不回「沒有要掃的檔」。
   - 記錄:兩邊都跑完(起點是空樹時只有一邊)的命令記進判定結果的 `ran`(混合宣告時不會被誤判成「一條都沒跑」)。
   - 記 `env` 的情況(`detail` 以「整專案命令」開頭,帶原因與 `_kill_run` 回傳的輸出尾段最後一行非空白文字,經 `_kill_esc`、截到 200 字):整專案宣告檔讀不了、建不出工作樹(帶 `wt.err`)、開不了程序、開跑後逾時、現在那一邊沒有任何 `*.sarif`、任一邊有一份報告解析不了。命令的離開碼閘不看(建置成敗由轉接指令自己看、寫進報告,見範圍 6)。自動放行的理由句在有這種 `env` 時加一段「其中整專案命令 N 條」。報告不套大小上限(`_LINT_SARIF_MAX_BYTES` 只管回合結束檢查;推送前閘套上限會讓大型專案超限就自動放行)。
   - 改動前那一邊沒有任何 `*.sarif`:不當場記、照樣去跑現在那一邊,跑完才判(「任一邊記了 `env` 就到此為止」指的是逾時、開不了程序、報告解析不了這幾種當場就知道的失敗)。現在那一邊有涵蓋清單 → 不記 `env`,交給範圍 3(改動前就存在的檔都判成沒檢查到;這次才新增的檔照樣比);現在那一邊沒有涵蓋清單 → 記 `env`。
   - 留帳:判定結果的 `events`(推送判定會把它寫進治理帳的那一欄,每筆是種類加說明)在 `uncovered` 不空時加一筆 `("uncovered", "N 支")`、`suppressed_new` 不空時加一筆 `("suppressed-new", "N 條")`;兩種都不加進 `_LINT_NEW_COUNTED_KINDS`(那張表數的是「放行了幾次」,這兩種是提醒不是放行)。
3. **涵蓋核對**(現在那一邊有至少一份涵蓋清單時才做):
   - 每一邊的「看過的檔」= 那一邊、這個副檔名**所有整專案命令**的涵蓋清單聯集(一支檔被任一條命令看過就算看過;記了 `env` 的命令不算在內),絕對路徑以那棵樹的根換成專案相對路徑(符號連結照 `_lint_sarif_claims` 既有的真實路徑退回處理)。
   - 對每一支要掃的檔(只看這個副檔名的):現在那一邊沒看過它 → 記進 `uncovered`,原因「現在那一版沒有報告涵蓋它」;它在改動前就存在(有舊路徑)、起點不是空樹、而改動前那一邊沒看過它的舊路徑(改名的檔用 `pairs` 換回舊路徑再查) → 記進 `uncovered`,原因「改動前那一版沒有報告涵蓋它,比不出新增」。記進 `uncovered` 的檔,兩邊的告警都不進比對。
   - 判定結果骨架 `_lint_new_out` 多兩個鍵 `uncovered`(每筆 `{file, why}`)與 `suppressed_new`(範圍 4)。`_lint_new_classify`:沒有要擋的東西、也沒有環境類、而 `uncovered` 不空 → 狀態 `not-checked`,`unchecked_kind` 寫「刻意不查」那一種(`_LINT_WT_DELIBERATE`,同 `sep_emptied` 那一格),理由「N 支改到的檔沒有被報告涵蓋——這次改動有檔沒被檢查」。
   - 輸出(逐支點名要改的函式):`lint-new` 文字輸出不論擋不擋都逐行列 `uncovered`(最多 20 支,其餘一行「另 N 支」)——擋下與只報不擋走 `_lint_new_cli_items`、沒檢查到走 `_lint_new_cli_unchecked`,兩支都要印;`--json` 的欄位是 `_lint_new_wt_json` 裡寫死的清單,在那裡加 `uncovered` 與 `suppressed_new` 兩欄(回合結束檢查共用這支,它那條路兩欄恆為空清單),並同步改測試裡假工具輸出 `_slh_lint_json` 的鍵(`t_stop_lint_hook` 會比對鍵集合);推送判定擋下時在既有擋下理由後面加一句「另有 N 支檔沒被檢查」(`_lint_new_block_bits`、`_cl_say_lint_block`);放行時印的是 `_cl_say_lint_ok` 的沒檢查到那一行,在它的括號說明裡加「N 支檔沒被報告涵蓋」(現在只會印「跑了幾條檢查命令」,看不出原因)。
4. **已抑制的結果(只限整專案命令的報告)**:
   - `_lint_sarif_claims` 在 `split_suppressed=True` 時認出已抑制:2.1 版結果帶非空的 `suppressions`、而且其中沒有任何一筆的 `status` 是 `underReview` 或 `rejected`;1.0 版結果帶非空的 `suppressionStates`。認出的結果照樣回傳,多一個欄位 `suppressed: True`。不帶這個參數時(檔案命令、冒煙、規則檢查、風險掃描、回合結束檢查)完全不看這兩個欄位,行為跟現在一樣。
   - 為什麼只限整專案命令:這個處理是為編譯器「已抑制的照樣寫進報告」而加的;對所有工具一律生效的話,沒有整專案宣告的專案也會變,本機新版與 CI 舊版對同一個提交會得出相反結論,而且沒有任何訊號(N3 只在有整專案宣告檔時才響)。
   - `_lint_new_run_projects` 裡:已抑制的不進新增告警的比對;另外把兩邊已抑制的用同一套指紋比一次,現在多出來的記進 `suppressed_new`(每筆 `{file, line, rule}`)。只提醒、不擋、不用放行。輸出(逐支點名):`lint-new` 文字輸出在 `_lint_new_cli_items` 與 `_lint_new_cli_unchecked` 印一行「提醒:這次新增 N 條被程式內註記關掉的告警」再逐行列(最多 20 條);推送判定放行時 `_cl_say_lint_ok` 印同一行提醒(只有條數;以「提醒:」開頭,過得了推送前掛鉤的轉印樣式),擋下時 `_cl_say_lint_block` 列在擋下訊息後面。
5. **`note` 級不擋(只限整專案命令)**:理由與做法見範圍 2 的讀報告那一條;要讓某條建議級規則進閘,在專案的 `.editorconfig` 把它的嚴重度調成 warning(.NET 的標準做法)。
6. **轉接指令 `lumos dotnet-sarif`**(照 `cmd_dart_sarif` 的擺法,不載知識圖譜):
   - 參數與它跑的命令照〈用詞〉。`dotnet` 的輸出原樣轉到標準錯誤。
   - 離開碼照 `cmd_dart_sarif` 的慣例(失敗一律回 2、標準錯誤以「擋下:」開頭):`--out-dir` 的絕對路徑含逗號、分號或百分號 → 不跑,回 2(百分號加兩位十六進位會被 MSBuild 解成別的字元,報告寫到別的資料夾);找不到 `dotnet` 執行檔 → 回 2;這次建置沒有寫出任何編譯器報告 → 回 2(資料夾裡上次留下的舊報告不算);至少寫出一份 → 回 0。
   - 建置工具自己的錯誤(編譯器還沒跑就失敗:建置前的自訂步驟報錯、外部命令失敗、SDK 的步驟報錯)不會寫進編譯器的報告。轉接指令另外叫建置工具寫一份只記錯誤的紀錄檔(`-flp9:LogFile=…;ErrorsOnly`),把編譯器報告裡還沒有的錯誤(比代號、檔、行;只跟 `error` 級的比)合成一份報告 `lumos-build-errors.sarif` 放進同一個資料夾:來源檔在專案樹裡的帶檔案位置,不是檔案或在樹外的(SDK 的步驟檔)收成沒有位置的專案層級錯誤、訊息前面補專案檔與來源檔名。建置離開碼不是 0、而編譯器報告與紀錄檔裡都沒有 `error` 時補一條通用的 `LUMOS-BUILD-FAILED`。閘照一般的 `error` 比對(改動前同一條也在才抵掉),不用改。
   - 這次一份編譯器報告都沒有時(被所有專案依賴的底層專案在編譯前失敗,整個方案沒有任何專案編得到;或還原套件失敗):離開碼照舊回 2,但建置工具有回報錯誤或離開碼不是 0 時合成檔照寫,旁邊另交一份同名的空涵蓋清單 `lumos-build-errors.covered`(意思是這次什麼檔都沒被編到)。閘不看離開碼、只讀資料夾:現在那一版才有的建置錯誤會擋下;兩邊都有同一條時抵掉,改到的檔因為那份空清單列成沒檢查到(不會說成乾淨)。建置離開碼是 0 而沒有任何報告時什麼都不寫,閘照舊記環境類。開跑前先清掉資料夾裡上次留下的紀錄檔、合成檔與空清單(只刪這三個固定檔名)。
7. **宣告提醒與既有文字**:
   - 新函式 `_lint_shape_advisories(config, repo_root)`(簽名照鄰居 `_lint_detekt_advisories`;整專案宣告它自己用 `_lint_project_load(repo_root)` 讀;提醒文字照鄰居放在一張代號對文字的表、印法走既有印提醒的那一段):`.lumos/lint.json` 的某條命令字面符合 `dotnet` 或 `dotnet.exe` 後面接 `build` 或 `msbuild`(正則,`cd x && dotnet build`、`sh -c "dotnet build …"` 都中),而整專案宣告檔沒有那個副檔名的命令 → 一則「[副檔名 第 N 條] N2:dotnet 建置要整個專案一起編,推送前這條不是不跑就是只編到改動檔;把它寫進 .lumos/lint-project.json(範本見 csharp-idioms 的〈檢查閘接法〉)」。只提醒:不進問題清單、不改退出碼;`lint-check` 文字輸出多一段、`--json` 的 `advisories` 併進去;健檢多一則。
   - 同一支函式再出一種「N3」:整專案宣告檔有命令、專案裡有內附的工具(`scripts/lumos` 是一般檔)、而那支檔的內容找不到 `lint-project.json` 這個字串 → 一則「[專案] N3:專案內附的工具看不懂 .lumos/lint-project.json(舊版),CI 或用內附版本跑的人不會跑整專案命令;先更新內附的工具」。新版工具在本機看得到內附副本,這個訊號不必靠舊版配合。
   - 既有四處提到「加檔案佔位」的文字補上另一條路「要整個專案一起編的工具改寫進 .lumos/lint-project.json」:`_lint_new_classify` 的沒檢查到理由、`_lint_new_cli_unchecked` 的沒跑原因、`_cl_say_lint_ok` 的只報不擋那句、健檢「宣告檔格式健康」那句。
8. **併發型樣**:`_PITFALL_DIFF_PATTERNS` 併發那一列有三段,改兩段:`\bthreading\.` 改成前面不是點也不是識別字元才算(`System.Threading.Tasks` 不中,Python 的 `threading.Thread` 照中);`global\s+\w+` 改成後面接的不是 `using` 這個完整的字才算(樣式 `global\s+(?!using\b)\w+`;Python 的 `global using_count` 照中;C# 的 `global using System.Threading.Tasks;` 不中,Python 的 `global counter` 照中)。`Lock(` 那一段不動。
9. **第 0 層「沒看的檔」那一格**:`_unseen_lint_seen` 把整專案宣告檔有命令的副檔名也算成新增告警閘看得懂的(否則宣告了 C# 範本的專案,每次推送都被唸「新增告警閘沒看 .cs」)。
10. **文件同步**:
   - csharp-idioms 慣例文件:新增〈檢查閘接法〉(C# 範本宣告、每個參數為什麼要、建議級不擋與怎麼調嚴重度、測試檔預設不掃與 `include_test_paths`、時間預算怎麼調、專案自己設了 `CustomAfterMicrosoftCommonTargets` 會被蓋掉、工具要先更新再加宣告);把原本教人在 `.lumos/lint.json` 宣告 `dotnet build -p:ErrorLog=...` 的那一行改掉。
   - linter 目錄([[Systems/linter精選目錄]])C# 那列與下方「沒東西可編」那段改成現況;技能參考文件裡 Roslyn「直接接」那列改成指向新接法;指令速查的 `lint-check` 那列、代碼審與推送手冊提到新增告警閘的那段補整專案宣告檔、`uncovered`、`suppressed_new`。
   - 新頂層指令要補的索引(漏了 `t_command_index_complete` 會紅):指令手冊安裝維運那一頁列轉接指令的那一列、技能參考文件的頂層指令清單與總數、主程式的 `HELP_WHEN`;另改 `lint-new` 與 `lint-check` 的說明字串(`--json` 多兩欄、兩支宣告檔)、代碼審手冊寫「rc3 是沒檢查到——先裝好工具」那一句(沒被報告涵蓋也是 rc3,原因不是沒裝工具)(這句在代碼審手冊入口頁,不在指令速查那一頁)、`docs/指令參考.md` 與英文版 `docs/command-reference.md` 提到 `lint_new` 設定的那一列(兩份成對維護)。
   - lands_in 三篇:[[Systems/pitfalls-lint-adapter]](它的負責範圍那一句補上第三支宣告檔與第四支轉接指令;整專案宣告檔、報告資料夾與涵蓋清單的約定、轉接指令、已抑制與 `note` 的處理、怎麼跑)、[[Systems/pitfalls-code-loop]](`uncovered` 與 `suppressed_new` 怎麼進判定與輸出、併發型樣的兩段改法、第 0 層「沒看的檔」那一格怎麼算整專案宣告)、[[Systems/lint-declaration-health]](兩支宣告檔的驗證與 N2)。
   - 總路線計劃:第 1 層標完成;記下「1.0 讀錯規則代號重現不出來」;把「認 C# 測試路徑」移到第 3 層,改成看專案檔內容(有沒有參照測試框架)來認測試專案,不看資料夾名。

## 不做

- C# 測試路徑的認法(`Foo.Tests/` 當測試):移到總路線第 3 層。設計審第一輪指出只看資料夾名會把 `Shop.ABTests/` 這類正式模組當測試、而且那個樣式有十多個消費端會一起變窄;第 3 層本來就要認 C# 測試專案,到時用專案檔內容判。在那之前 `Foo.Tests/` 底下的檔照舊當正式碼掃(偏嚴、不漏)。
- 改動前那棵樹不換成現在版的規則設定:這次推送調嚴規則時,改到的檔裡的既有違規會算成新增,走放行。換設定會讓改動前那一版在新規則下編不過、連帶下游專案沒有報告。
- 回合結束檢查(`lint-new --worktree`)與風險掃描(`pitfalls --diff` 不帶 `--no-lint`)不跑整專案命令:前者預算約 19 秒,後者在工作目錄跑、不取出兩版。專案原本寫在 `.lumos/lint.json` 的 `dotnet build` 命令可以留著給風險掃描用(會多一則 N2 提醒直到整專案宣告檔也有那個副檔名)。
- 只改專案檔、`Directory.Build.props`、規則設定檔或 Razor 頁面(`.cshtml`、`.razor`)、沒改也沒刪任何 `.cs` 的推送:閘照舊不跑建置、放行(印的理由是「這次改動的副檔名沒有對應的檢查工具宣告」)。
- 改動前那一版本身有語法錯誤(編譯器遇到語法錯誤時不跑分析器,那個專案改動前的告警整批不在報告裡):現在那一版修好後,同專案改到的檔的既有告警會算成新增,走放行。範圍起點通常是主線、通常編得過。
- 連帶編譯錯誤的身分含訊息文字:本機與 CI 的編譯器訊息語言不同時,在一邊做的放行在另一邊對不上(沒有實測過訊息會不會隨語言變)。
- 收尾(刪樹)進行中又收到第一個終止訊號:刪到一半的樹與登記留給一天後的清掃。
- 多目標框架的專案同一條告警每個框架各報一次:兩邊對稱,不影響差集;只有這次新增目標框架時會多報,走放行。
- 沒有位置的結果只收 `error` 級(範圍 2 第③種、S14);`warning` 以下的不收,檔案命令照舊整類不收。
- 機器環境壞掉(沒網路、還原套件失敗)只發生在現在那一版的那一次建置時,建置錯誤會被當成這次新增而擋下(訊息裡看得到是還原失敗,重跑即可);不另外猜是不是環境。兩邊都壞時抵掉、列成沒檢查到。
- 建置錯誤的訊息裡帶每次都不同的字串(暫存檔名、亂數編號、時間)時,改動前就有的同一條兩邊對不起來、會被當成新增,放行的指紋也每次不同(代碼審第四輪資安席用 .NET 9 重現):不猜哪一段是亂數;把那個建置步驟的訊息改成固定文字,或先修好那個建置錯誤。
- 一條宣告命令裡串兩次轉接指令、寫進同一個報告資料夾(`… && …`):第二次開跑前會清掉第一次合成的建置錯誤檔(固定檔名)。不處理;兩個方案寫成兩條命令,各有自己的資料夾。
- 從 PATH 上找不到 `dotnet` 的環境推送(有些圖形介面的版控程式只帶系統預設的 PATH):整條記成環境不可用、只提醒不擋,跟其他檢查工具沒裝時同一個待遇;寫進慣例文件。
- 改動前那一版的樹也會被建置,所以舊提交裡的建置腳本(專案檔裡的自訂步驟)會在推送的人的機器上執行;跟直接在那個提交上跑 `dotnet build` 相同,寫進慣例文件、不另外隔離。
- 專案自己用 `CustomAfterMicrosoftCommonTargets` 掛了額外步驟的:轉接指令會蓋掉它(實測),那些步驟在閘的建置裡不跑;寫進慣例文件,不處理。
- 舊版工具(本機、專案內附、CI 任一處)遇到整專案宣告檔會整支忽略、不報錯也不跑:要先更新工具再加宣告;沒有機械檢查版本是否夠新。
- 不改 LandmarkMember 本身(那個資料夾有別人未提交的改動);它內附的工具版本停在 2026-08-17,要更新工具並加上 C# 範本宣告,這道閘才會在那裡生效——收尾回報給使用者決定。
- `warning` 級的連帶告警(改了甲檔、沒改的乙檔多一條告警,例:把方法標成過時)不比:乙檔不在快照裡、要比就得把兩邊所有檔的告警都留在記憶體;只比 `error` 級。
- 專案檔寫的路徑大小寫跟版控裡的不同(例:專案檔寫 `src/FOO.cs`、版控是 `Src/Foo.cs`,macOS 編得過):報告與涵蓋清單照專案檔的寫法,對不上版控路徑,那支檔每次都判沒檢查到。不處理;把專案檔的大小寫改對即可。
- 檔名含百分號加兩位十六進位(例 `a%41.cs`):MSBuild 會把它解成別的字元,報告裡的路徑對不到檔,落到沒檢查到。不處理。
- `git worktree add` 本身不設逾時:版本庫卡住時推送會等(工具裡其他 git 呼叫也都不設);取出花掉的時間由取出後那一次預算檢查接住。
- 整棵取出只有進版控的檔:子模組、LFS、沒進版控但建置需要的檔不處理,建不起來就落到環境不可用或沒檢查到。

## 實務隱患

- 守衛面:動到推送前會擋的閘。沒有整專案宣告檔的專案,判定會變的只有併發型樣(範圍 8);另有四處不影響擋不擋的變動:幾處文字(範圍 1、7)、`lint-new --json` 多兩個恆為空的欄位、`.lumos/lint.json` 的驗證多擋一種新寫法、隔離工作樹在建樹被打斷時多做一次清理;檔案命令怎麼跑不變(條款 S2 的對照案例釘住)。
- 守衛面:已抑制不算之後,「在新告警上方加一行關閉註記」不會被擋,但會出現在 `suppressed_new` 的提醒裡(範圍 4);要不要升成擋下見 REVISIT。
- 效能:整專案命令每次推送多兩次整棵取出加兩次完整建置。實測 5 個專案共約 18 秒。時間不夠時有三種結果,都指向 `lint_new.budget_sec`:某一邊開跑後逾時 → 那條命令記環境不可用(自動放行、放行小結有提醒),另一邊不再跑;第一邊跑完、第二邊開跑前剩餘時間不足保底秒數 → 擋(`budget`);第二邊開跑後逾時 → 環境不可用。建置時間剛好落在邊界附近的專案會時擋時放,把預算調到單邊建置時間的三倍以上就不會。
- 資源:一次只有一棵樹;建置輸出在那棵樹裡、隨暫存資料夾一起刪;位置是系統暫存資料夾(Linux 上若是記憶體型磁碟,一棵樹加建置輸出會吃記憶體;空間不足落到環境不可用)。收到終止訊號後若對話工具只給一兩秒寬限就強殺,大專案的樹來不及刪(實測 4.8 萬檔約 3.7 秒),程序群組已先收掉、樹留給一天後的清掃。被強殺(SIGKILL、斷電)時收尾跑不到:樹與登記留在暫存區,由下一次整專案命令開跑前的殘骸清掃(同前綴、超過一天)收;清掃只收資料夾,那種情況下還活著的建置程序不會被收(範本命令已關掉常駐程序,建置自己會結束)。清掃不看資料夾是誰的(Linux 多人共用的暫存區裡會動到別人超過一天的同前綴殘骸;既有行為)。別的版本庫留下的同前綴殘骸,清掃只刪資料夾,它的工作樹登記要等那個版本庫自己 `prune`。
- 資源:報告一份一份解析、只留要掃的檔的告警;2.1 版每個專案約 400 KB(實測,多數是規則表),單份報告解析時約吃檔案大小 8 倍記憶體(既有註解的量測),峰值是最大那一份。
- 並行:兩個會談同時推,各自的暫存資料夾與工作樹互不相干(`git worktree add` 對同一個版本庫並行是既有用法)。
- 錯誤處理:整專案命令跑不出結果的各種情況(清單見範圍 2)都是 `env`(自動放行並記帳);只有開跑前時間不足是 `budget`(擋)。涵蓋核對只會讓狀態從乾淨變成沒檢查到,不會擋。訊號處理器只在跑整專案命令期間換上,離開時還原成原本的。
- 安全:宣告命令本來就由專案自己寫、閘照跑(既有信任邊界);新佔位換進去的值是閘自己建的暫存路徑與工具自己的路徑,加 shell 引號。暫存路徑含逗號、分號或百分號時轉接指令回 2,閘記 `env`、`detail` 帶它印的原因。涵蓋清單裡的路徑只拿來跟要掃的檔比對,不拿來讀寫檔案。
- 相容:整專案宣告檔是新檔,舊版工具忽略它;`.lumos/lint.json` 的驗證只多擋一種新寫法(含 `{LINT_SARIF_DIR}`),既有宣告不受影響。
- 已排除:金流:只改檢查工具怎麼跑與怎麼讀報告,不碰付款或金額
- 已排除:對外送出:不呼叫外部服務;建置還原套件走專案自己的 NuGet 設定,跟平常建置相同
- 已排除:不可逆:只在暫存區建工作樹、結束時收掉;不寫專案的檔,不改帳

REVISIT:2027-01-15 在治理帳搜新增告警閘自動放行事件裡含「整專案命令」的筆數與 `uncovered` 事件的筆數,並在有 C# 範本宣告的專案手跑一次 `lumos lint-new --diff`;自動放行占多數就照 RETIRE-IF 改到 CI。

REVISIT:2027-01-15 在治理帳數 `suppressed-new` 事件的筆數、抽看有沒有被拿來繞過新告警;有就升成擋下加放行,或交給總路線第 3 層的作弊比對。

REVISIT:2027-01-15 只改專案檔、規則設定檔或 Razor 頁面(`.cshtml`、`.razor`)、沒改 `.cs` 的推送目前不跑建置(代碼審第三輪資安席再點一次 Razor 頁面);看這段期間有沒有因此漏掉的新告警或編譯錯誤(在有 C# 範本宣告的專案翻這類提交、手跑整個建置比對),有就讓整專案宣告可以另外列「也會觸發」的副檔名。

REVISIT:2027-01-15 收尾刪樹的那一小段時間收到第一個終止訊號時,樹與登記留到一天後的清掃(代碼審第三輪資源席提的、這次放行);在治理帳與暫存資料夾看有沒有累積的 `lumos-lintproj-` 殘骸,有就把收尾也包進忽略訊號的區段。

REVISIT:2027-01-15 檔案命令的宣告檔(`.lumos/lint.json`)的鍵形狀要不要跟整專案宣告檔一樣驗(代碼審第二輪架構對齊席提的、這次放行);看這段期間有沒有人把鍵寫成 `.cs` 或大寫而整條不跑,有就補驗。

REVISIT:2027-01-15 在治理帳翻新增告警閘擋下後被放行的紀錄,看有沒有「上游修好後下游原有的編譯錯誤被算成新增」這種誤擋;一個月超過三次就把連帶錯誤的比對改成先看改動前那個專案有沒有被編到。

REVISIT:[when-status:Projects/CSharp後端平移總路線_計劃=done][by:2027-03-01] 第 3 層有沒有把 C# 測試專案的認法做掉(看專案檔內容);沒有就在這裡補。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 兩版各跑一次比差集,只擋新增 | 本工具既有的新增告警閘 | [[Projects/新增告警閘_計劃]] |
| C# 沒被涵蓋的原因是快照只有改動檔、編譯起不來 | linter 目錄的實測紀錄 | [[Systems/linter精選目錄]] |
| 整棵取出再跑 | 既有共用隔離工作樹;實測取出 1 秒、建置 8 秒 | 實測 2026-12-05:LandmarkMember 複本 `git worktree add --detach` 後 `dotnet build` 整個方案,計時 |
| 另開一支宣告檔 | 依賴掃描的宣告另放 `.lumos/lint-deps.json` 的先例;舊版工具對 `.lumos/lint.json` 的未知寫法會報格式問題並讓推送前健檢變紅 | 設計審 r1 回滾席 F1(卷證 `governance/review-reports/CSharp檢查閘真的擋/r1-回滾-sonnet.md`) |
| 語言專屬接法放轉接指令 | 既有 `lumos dart-sarif`、`lumos sqlfluff-sarif`、`lumos stylelint-sarif` | `scripts/lumos` 的 `cmd_dart_sarif` |
| 每個專案各寫一份報告,不改專案檔 | MSBuild 的 `CustomAfterMicrosoftCommonTargets` 可在命令列指定一支額外匯入的檔 | https://learn.microsoft.com/en-us/visualstudio/msbuild/customize-net-builds |
| 報告檔名帶專案路徑雜湊 | MSBuild 屬性函式 `StableStringHash` | https://learn.microsoft.com/en-us/visualstudio/msbuild/property-functions |
| 報告格式指定 2.1 | 編譯器選項 `ErrorLog` 預設 1.0,`version=2.1` 出 2.1 | https://learn.microsoft.com/dotnet/csharp/language-reference/compiler-options/errors-warnings |
| 涵蓋清單用 `Compile` 項目寫出 | MSBuild 的 `WriteLinesToFile` 工作把項目清單寫成檔;實測清單含連結進來的檔、不含被排除的檔 | https://learn.microsoft.com/en-us/visualstudio/msbuild/writelinestofile-task ;實測 2026-12-05:兩個專案的小方案,注入檔加編譯前步驟寫出清單 |
| 現在那一版的 `error` 不套「只看改到的檔」的過濾,只用改動前的同一條抵掉 | 差異式檢查工具預設只報改到的行,但另外提供「不過濾」模式加失敗門檻給要擋全部結果的情況;編譯器把 Razor 頁面的錯誤對應回 `.cshtml` 的位置 | https://github.com/reviewdog/reviewdog/blob/master/CHANGELOG.md 、https://lornajane.net/posts/2024/reviewdog-filter-settings-with-github-actions 、https://source.dot.net/Microsoft.CodeAnalysis/CommandLine/SarifV1ErrorLogger.cs.html ;實測 2026-12-05:代碼審 r2 資安席 .NET 9 Razor Pages |
| 以檔為單位核對兩邊有沒有被看過 | 上游編譯失敗時下游專案沒有報告 | 實測 2026-12-05:Lib 有 CS0103、App 參照 Lib,報告資料夾只有 Lib 的報告與清單 |
| `note` 級不擋 | 建議級的違規不出現在命令列建置輸出;要它進建置就把嚴重度調成 warning | https://learn.microsoft.com/visualstudio/code-quality/use-roslyn-analyzers 、https://learn.microsoft.com/dotnet/fundamentals/code-analysis/configuration-options ;實測 2026-12-05:預設專案的報告有 CA1822 `note` |
| 已抑制的結果分開處理 | SARIF 2.1.0 `result.suppressions`;GitLab 報告轉換器略過有 suppressions 的結果、狀態是審核中或被駁回的除外;GitHub 的 dismiss-alerts 動作把有 suppressions 的結果另外處理 | https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html 、https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/26 、https://github.com/advanced-security/dismiss-alerts |
| 編譯器把已抑制的告警照樣寫進報告 | 實測 | 實測 2026-12-05:加 `#pragma warning disable CS0168` 後報告仍有那兩條,帶 `suppressions: [{"kind":"inSource"}]` |
| 開程序用 `_kill_run`、不擴充 `_lint_spawn` | 第二個終止訊號強制結束時只收登記在 `_KILL_RUN_LIVE` 的程序群組;`_kill_run` 已登記、已處理逾時與中斷 | 設計審 r3 資源席 Finding 1、正確性席 Finding 4(卷證 `governance/review-reports/CSharp檢查閘真的擋/r3-資源併發-sonnet.md`) |
| 刪檔也觸發整專案命令 | 刪掉一支檔會讓沒改的檔編不過;三席各自獨立指出 | 設計審 r3 正確性席 Finding 1(卷證 `governance/review-reports/CSharp檢查閘真的擋/r3-正確性-sonnet.md`) |
| 已抑制的處理只限整專案命令 | 對所有工具生效時,新舊版工具對同一個提交結論相反而沒有訊號 | 設計審 r3 回滾席 F1(卷證 `governance/review-reports/CSharp檢查閘真的擋/r3-回滾-sonnet.md`) |
| 第二個訊號的離開碼 130、兩秒內同號訊號算一個 | 推送前掛鉤把離開碼 2 當成工具出錯而放行;對話工具逾時會在幾毫秒內連送兩個同號訊號(`_situation_rule_signals` 的說明文字記了這個坑) | `scripts/hooks/pre-push`、`scripts/lumos` 的 `_situation_rule_signals` |
| 一條命令任一邊跑不出結果就整條算環境類、另一邊不跑 | 檔案命令既有的判法(`_lint_new_run_one` 一邊失敗就回環境類) | `scripts/lumos` 的 `_lint_new_run_one` |
| 轉接指令關掉常駐程序;收程序靠整組強殺 | 實測 | 實測 2026-12-05:建置後 `pgrep` 看到 MSBuild 節點與 VBCSCompiler 留在背景;設計審 r1 資源席實測整組強殺後無殘留 |
| 中斷時先收程序再收樹、第二次訊號不吞 | 代碼審迴圈手冊〈中斷處理照兩段式〉 | `skills/lumos-code-loop/SKILL.md` |
| 暫存路徑含逗號、分號或百分號就不跑 | MSBuild 屬性值含分號被拒、`ErrorLog` 路徑的逗號被當選項分隔、百分號加兩位十六進位被解成別的字元(設計審 r3 邊界席實測) | 設計審 r1 邊界席實測(卷證 `governance/review-reports/CSharp檢查閘真的擋/r1-邊界-sonnet.md` Finding 3) |
| 中斷照既有兩段式、不另寫處理器 | 業界做法:第一個訊號溫和收尾、第二個強制結束(Pressly 的 Go CLI 函式庫、Lodestar);本工具已有 `_situation_rule_signals` | https://pressly.github.io/cli/graceful/ 、https://cdn.jsdelivr.net/npm/@chainsafe/lodestar@1.42.0/src/util/process.ts |
| 建到一半被殺的樹要 `remove -f -f` | 實測 | 實測 2026-12-05:設計審 r2 資源席對 `git worktree add` 送 SIGKILL 後登記鎖在「初始化中」,`prune` 與單一 `--force` 都收不掉 |
| 報告檔名裡的專案名要消毒 | 實測 | 實測 2026-12-05:專案名 `A,B 專` 不消毒時編譯器報 CS2046;用屬性函式正則取代後報告與清單正常寫出 |
| 連帶的編譯錯誤也要比 | 整專案建置看得到改動檔造成別檔編不過,只留改動檔會漏 | 設計審 r2 正確性席 Finding 1(卷證 `governance/review-reports/CSharp檢查閘真的擋/r2-正確性-sonnet.md`) |
| 內附工具是舊版要點名(N3) | pre-commit 用設定裡的最低版本欄位讓舊版明講要更新;舊版 lumos 讀不到新檔、做不到,改由新版去看內附副本 | https://pre-commit.com/ 、https://redirect.github.com/espressif/esp-idf/commit/09ba070b7e7a6ec9a7e7fcfcf5f3ef0d95752149 |
| 推送前跑整個建置、同一道也在 CI 跑 | 業界多數建議掛鉤要快、重的檢查放 CI;本工具同一支判定兩處都跑,慢的專案靠時間預算與 RETIRE-IF 收 | https://dev.to/jameson/pre-push-hooks-42g5 、https://blog.codacy.com/pre-commit-vs-ci-quality-gates-when-fast-shipping-moves-the-checks-upstream |
| 建置工具自己的錯誤另讀只記錯誤的紀錄檔、建置離開碼不是 0 不能判乾淨 | MSBuild 命令列參考:檔案紀錄器參數 `LogFile`、`ErrorsOnly`(官方例子 `-flp1:logfile=errors.txt;errorsonly`);編譯器的 ErrorLog 只收編譯器與分析器的診斷。同類工具:CodeQL 文件寫明建置沒成功時掃到的行數會少、要查。本機 .NET 9 實測紀錄檔格式 | https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-command-line-reference 、https://github.com/dotnet/msbuild/blob/main/src/Build/Logging/FileLogger.cs 、https://docs.github.com/en/enterprise-cloud@latest/code-security/reference/code-scanning/troubleshoot-analysis-errors ;卷證 `governance/review-reports/code-CSharp檢查閘真的擋/r3-intake.md` |
| dotnet 命令沒進整專案宣告要點名 | 既有 detekt 宣告提醒的做法(只看字面、只提醒) | [[Projects/Android的detekt規則說實話_計劃]] |

## 驗收條款

- [S1] [scope:1] 當整專案宣告檔的命令只有 `{LINT_SARIF_DIR}`,`lint-check` 應 判格式健康;缺 `{LINT_SARIF_DIR}`、帶檔案佔位、帶 `{LINT_SARIF_OUT}`、`{LINT_SARIF_DIR}` 單獨包引號時 應 各列一個問題;`.lumos/lint.json` 的命令含 `{LINT_SARIF_DIR}` 時 應 列一個問題;把含 `{LINT_SARIF_DIR}` 的命令交給共用執行入口時 應 回沒跑、不開程序;`--smoke` 遇到整專案命令 應 不執行並印「冒煙不跑」;整專案宣告檔有問題時 `lint-check` 的標頭 應 寫 `.lumos/lint-project.json` [test:t_cs_gate_project_decl_validate]
- [S2] [scope:2] 當專案宣告整專案命令、範圍在一支檔加一條新告警並在另一支檔的舊告警上方插一行,新增告警閘 應 擋下且只列那一條新告警,那條命令 應 記在跑過的清單裡;工作目錄內容跟終點不同時結果 應 不變;改名而告警沒變的檔 應 不算新增;起點是空樹時現在那一邊的告警 應 全算新增;跑完 應 沒有殘留的工作樹登記與暫存資料夾;同一個專案改用檔案命令宣告時 應 照舊走快照路徑、不建工作樹 [test:t_cs_gate_project_mode_blocks_new]
- [S3] [scope:3] 當現在那一邊有涵蓋清單,而改到的檔不在現在那一邊的清單裡、或它改動前就存在卻不在改動前那一邊的清單裡,新增告警閘 應 判沒檢查到、在 `uncovered` 列出那支檔與原因,而且它的告警 應 不算新增;用連結編進別的專案的檔出現在清單裡時 應 算有涵蓋;同時另有新增告警時 應 照擋且照列、擋下理由 應 含「另有 N 支檔沒被檢查」;兩邊都沒有任何涵蓋清單時 應 不做核對;同一個副檔名有兩條整專案命令、一支檔只被其中一條的清單列到時 應 算有涵蓋而且它的新告警 應 照擋;改名的檔 應 用舊路徑查改動前那一邊的清單;放行小結 應 寫出幾支檔沒被報告涵蓋;沒檢查到的檔超過 20 支時 `lint-new` 文字輸出 應 只列 20 支再一行「另 N 支」 [test:t_cs_gate_project_coverage]
- [S4] [scope:2] 當總預算在第一邊開跑前就不足保底秒數,整專案命令 應 記 `budget` 並擋下、`detail` 與擋下後的下一步指引 應 提到 `lint_new.budget_sec`;第一邊跑完後剩餘時間不足保底秒數時 應 同樣記 `budget`;命令開跑後逾時 應 記 `env` 且 `detail` 以「整專案命令」開頭並提到 `lint_new.budget_sec`,而且另一邊 應 不再跑那條命令、也不多記 `budget`;整專案宣告檔不是合法 JSON 時 應 只記一筆整專案的 `env`、檔案命令 應 照跑;現在那一邊沒有任何報告、或有一份報告不是合法 JSON 時 應 記 `env`,`detail` 帶命令輸出的最後一行;改動前那一邊沒有報告而現在那一邊也沒有涵蓋清單時 應 記 `env` [test:t_cs_gate_project_budget_and_failures]
- [S5] [scope:2] 當整專案命令還在跑、走推送判定那條路的程序收到 SIGTERM 或 SIGINT,命令的整個程序群組 應 被收掉、工作樹登記與暫存資料夾 應 不殘留、程序 應 以 130 離開、只印一行說明不吐錯誤堆疊,而且治理帳 應 沒有「出例外放行」的事件;間隔超過兩秒再送第二個訊號時 程序 應 以 130 離開而且命令的程序群組 應 已被收掉;隔離工作樹在建樹那一步被例外打斷時 應 不留下鎖住的登記 [test:t_cs_gate_project_interrupt_cleanup]
- [S6] [scope:4,5] 當整專案命令的報告的結果帶非空 `suppressions`(沒有任何一筆狀態是審核中或被駁回)或 1.0 版的非空 `suppressionStates`,新增告警閘 應 不把它算成新增告警,而這次才出現的那幾條 應 列在 `suppressed_new` 並印一行提醒、不擋;其中一筆狀態是 `rejected` 時 應 照一般告警算;檔案命令的報告帶 `suppressions` 的結果 應 照舊算成告警;整專案命令的報告裡 `note` 級的新結果 應 不算新增、沒寫 `level` 的結果 應 當成 `warning`,檔案命令的 `note` 級 應 照舊算;`lint-new --json` 應 帶 `suppressed_new` 與 `uncovered` 兩欄的內容 [test:t_cs_gate_suppressed_and_levels]
- [S7] [scope:6] 當執行轉接指令,它 應 在指定資料夾寫出含 `ErrorLog` 與 `.covered` 步驟的注入檔,並用〈用詞〉列的參數呼叫 `dotnet build`;注入檔裡報告檔名用的專案名 應 經過消毒;資料夾路徑含逗號、分號或百分號時 應 不呼叫 `dotnet` 並回 2;跑完沒有任何報告時 應 回 2、有報告時 應 回 0;沒給 `--project` 時 應 被參數檢查拒絕;整專案命令裡的 `{LUMOS}` 應 換成能執行這支工具的命令 [test:t_cs_gate_dotnet_sarif_bridge]
- [S8] [scope:7] 當 `.lumos/lint.json` 有一條 `dotnet build` 命令而整專案宣告檔沒有那個副檔名,`lint-check` 應 印出點名那一條的 N2 提醒且退出碼照舊,`--json` 的 `advisories` 應 含同一句,健檢 應 多一則;整專案宣告檔有那個副檔名時 應 不印;整專案宣告檔有命令而專案內附的工具內容沒有 `lint-project.json` 字樣時 應 印 N3;沒檢查到的理由與只報不擋那句 應 提到 `.lumos/lint-project.json` [test:t_cs_gate_advisory_and_messages]
- [S9] [scope:8] 當改動行是 `using System.Threading.Tasks;`,風險掃描 應 不出「共享狀態有沒有鎖保護」那一題;改動行是 `global using System.Threading.Tasks;` 時 應 同樣不出;改動行是 `threading.Thread(target=f)`、`global counter` 或 `global using_count` 時 應 照出 [test:t_cs_gate_threading_pattern]
- [S10] [scope:9] 當專案只在整專案宣告檔宣告了 `cs`,第 0 層「沒看的檔」的新增告警閘那一格 應 不把 `.cs` 算成沒看 [test:t_cs_gate_unseen_counts_project_decl]
- [S13] [scope:2] 當這次只改甲檔、現在那一邊的報告在沒改到的乙檔多一條 `error` 級結果,新增告警閘 應 擋下並列出乙檔那一條;乙檔那條在改動前就有時 應 不算新增;乙檔多的是 `warning` 級時 應 不算新增;乙檔在測試資料夾底下時 應 照樣算;這次只刪一支檔、沒改別的檔時整專案命令 應 照跑而且乙檔因此多出的 `error` 應 擋下;推送判定在有沒檢查到的檔或新增抑制時,判定結果的 `events` 應 各多一筆;這次只改了測試路徑底下的檔時整專案命令 應 照跑而且那支檔多出的 `error` 應 擋下;不掃的檔改了名、舊的 `error` 還在時 應 不算新增,改名後才多出的 `error` 應 擋下;改到的檔沒被任何報告涵蓋、而現在那一邊有一條 `error` 級結果就落在它上面時 應 擋下並列出那一條(那支檔 應 仍列成沒檢查到),改動前那一邊也有同一條時 應 不算新增,落在它上面的是 `warning` 級時 應 不算新增 [test:t_cs_gate_project_cross_file_errors]
- [S14] [scope:2] 當現在那一邊的報告多一條沒有檔案位置的 `error` 級結果,新增告警閘 應 擋下並列出那一條;那一條改動前就有(訊息只差在取出樹的路徑)時 應 不算新增;沒有位置的 `warning` 級結果 應 不收;檔案命令的解析 應 照舊不收沒有位置的結果;整專案宣告檔的鍵不是小寫、不帶點的副檔名時 `lint-check` 應 列一個問題 [test:t_cs_gate_project_locless_errors]
- [S15] [scope:2] 當現在那一邊的報告多一條 `error` 級結果而改動前的報告裡沒有同一條,新增告警閘 應 擋下並列出那一條,不論它落在別的副檔名的檔、涵蓋清單沒列到的檔、這次才新增又不掃的檔,也不論起點是空樹或改動前那邊沒有任何報告;兩邊都有同一條(訊息只差在取出樹的路徑)時 應 不算新增;只把一支該副檔名的檔改名成別的副檔名時整專案命令 應 照跑;整專案宣告檔讀不了而這次只刪檔或只改測試檔時判定 應 記一筆環境類而不是「沒有要掃的檔」;新增清單印出的檔名、規則代號、訊息 應 先把控制字元換成看得見的寫法;暫存資料夾路徑含空白時整專案命令 應 照樣拿得到報告資料夾 [test:t_cs_gate_project_error_unified]
- [S16] [scope:6] 當建置工具回報一條編譯器報告裡沒有的錯誤(建置前的自訂步驟、外部命令、SDK 的步驟),轉接指令 應 把它合成進報告資料夾的 `lumos-build-errors.sarif`,來源檔在專案樹裡的 應 帶檔案位置、其餘 應 收成沒有位置的錯誤;編譯器報告裡已經有同代號、同檔、同行的 `error` 時 應 不重複;建置離開碼不是 0 而哪裡都沒有 `error` 時 應 補一條 `LUMOS-BUILD-FAILED`;這次沒有寫出任何編譯器報告時 應 回 2,而建置工具有回報錯誤或離開碼不是 0 時合成檔 應 照寫並另交一份空的涵蓋清單;上次留下的舊報告、舊紀錄檔、舊合成檔 應 不算這次的;合成檔寫不進去時 應 回 2;接上新增告警閘後,現在那一版才有的建置錯誤 應 擋下(一份編譯器報告都沒有時也一樣)、兩邊都有的 應 不算新增,兩邊都沒有編譯器報告時改到的檔 應 列成沒檢查到而不是乾淨;紀錄檔每一行行首的節點編號 應 先去掉再解析(看不懂格式的行也一樣);同名的舊報告被這次建置覆寫時 應 算這次寫出的;報告資料夾路徑含等號時 應 照跑但不叫建置工具寫紀錄檔,而且建置離開碼不是 0 時 應 補一條 `LUMOS-BUILD-FAILED`(編譯器報告裡已經有 `error` 也補);紀錄檔的一行超過長度上限時 應 只看開頭那一段 [test:t_cs_gate_dotnet_build_errors]
- [S11] [scope:10] 當這次提交合併,csharp-idioms 慣例文件、linter 目錄、代碼審與推送手冊 應 提到整專案宣告檔,csharp-idioms 應 不再教人在 `.lumos/lint.json` 宣告 `-p:ErrorLog` [manual:推送前跑六個 grep(第六個:docs/command-reference.md 含 lint-project.json,改動前 0 筆);前五個:skills/csharp-idioms/SKILL.md 含 lint-project.json、linter精選目錄 含 lint-project.json、代碼審與推送手冊含 uncovered、skills/lumos-code-loop/SKILL.md 含「沒被報告涵蓋」,四者改動前都是 0 筆;skills/csharp-idioms/SKILL.md 的 dotnet build -p:ErrorLog 從 1 筆變 0 筆;另跑 -k t_command_index_complete 是綠的]
- [S12] [scope:2,3,6] 當 LandmarkMember 複本加上 C# 範本宣告、分支在共用專案加一條沒用到變數的告警,`lint-new --diff` 應 擋下並列出那一條,而主線上既有的告警 應 不列 [manual:在 --shared 複本上真跑 dotnet,結果寫成驗證紀錄連回這篇]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 整專案宣告檔 `{"cs": ["build -o {LINT_SARIF_DIR}"]}` | 問題 0 個 | 本計劃範圍 1 |
| S1 | `{"cs": ["build {LINT_FILES} -o {LINT_SARIF_DIR}"]}` | 問題 1 個,`stack` 是 `project:cs` | 本計劃範圍 1 |
| S1 | `{"cs": ["build -o '{LINT_SARIF_DIR}'"]}` | 問題 1 個 | 設計審 r1 邊界席 Finding 3 |
| S1 | `.lumos/lint.json` 寫 `{"cs": ["build -o {LINT_SARIF_DIR} > {LINT_SARIF_OUT}"]}` | 問題 1 個,訊息含 `lint-project.json` | 本計劃範圍 1 |
| S1 | 整專案宣告檔 `{"cs": ["build"]}`(缺 `{LINT_SARIF_DIR}`) | 問題 1 個 | 本計劃範圍 1 |
| S1 | 整專案宣告檔 `{"cs": ["build -o {LINT_SARIF_DIR} > {LINT_SARIF_OUT}"]}` | 問題 1 個 | 本計劃範圍 1 |
| S1 | 整專案宣告檔有 1 條合法命令,跑 `lint-check --smoke` | 輸出含「冒煙不跑」;假建置工具執行 0 次;收尾句是「格式通過」 | 設計審 r1 整合席 F6 |
| S1 | 整專案宣告檔有 1 個問題、`.lumos/lint.json` 不存在,跑 `lint-check` | 問題標頭那一行含 `.lumos/lint-project.json` | 設計審 r3 整合席 finding 3 |
| S1 | 共用執行入口收到含 `{LINT_SARIF_DIR}` 的命令 | 回 (空清單, 沒跑);測試替身記錄開程序 0 次 | 實測 2026-12-05:字面檔名會被寫進執行目錄 |
| S2 | 兩個專案;起點 `A/Foo.cs` 有一條舊告警;終點在它上方插一行,並在 `B/Bar.cs` 加一條新告警 | 擋下;新增 1 條,檔是 `B/Bar.cs`;`ran` 含那條命令 | 實測 2026-12-05:原做法上方插一行舊告警全變新增;設計審 r1 回滾席 F6 |
| S2 | 同上,工作目錄另有沒提交的第三條告警 | 結果相同(新增 1 條) | 總路線第 1 層「檢查跑在範圍終點」 |
| S2 | `A/Old.cs` 改名成 `A/New.cs`,告警行沒變 | 新增 0 條 | 既有新增告警閘的改名對應 |
| S2 | 起點是空樹,終點兩支檔各一條告警 | 新增 2 條 | 既有空樹起點的處理 |
| S2 | 任一案例跑完 | `git worktree list` 只有一筆;暫存區沒有這次建的 `lumos-lintproj-` 資料夾 | 全域規則:暫存跑完就清 |
| S2 | 同一個兩專案的版本庫,宣告改成 `.lumos/lint.json` 的檔案命令(假工具照檔案佔位寫單一報告) | 結果跟改動前的程式相同(新增 1 條);過程中 `git worktree list` 始終只有一筆 | 守衛面:檔案命令路徑不變 |
| S3 | 三個專案,假建置工具只替前兩個寫報告與清單;終點改第三個專案的 `C/Baz.cs`(沒有新告警) | 狀態 not-checked;`uncovered` 含 `C/Baz.cs`,原因含「現在那一版」 | 實測 2026-12-05:只建一個專案回乾淨 |
| S3 | 改動前那一邊假建置工具不替 `B` 寫報告(模擬上游編不過),現在那一邊都有;終點改 `B/Bar.cs`,它有 3 條兩邊都在的舊告警 | 新增 0 條;`uncovered` 含 `B/Bar.cs`,原因含「改動前那一版」 | 設計審 r1 正確性席 Finding 2、邊界席 Finding 1、整合席 F2;實測 2026-12-05 |
| S3 | `Shared/X.cs` 不在任何專案資料夾下,但出現在專案 `A` 的清單裡 | 不進 `uncovered` | 設計審 r1 邊界席 Finding 7;實測 2026-12-05 清單含連結進來的檔 |
| S3 | 兩個同名專案 `a/Core`、`b/Core`,只有 `b/Core` 有報告與清單;終點改 `a/Core/K.cs` | `uncovered` 含 `a/Core/K.cs` | 設計審 r1 邊界席 Finding 2 |
| S3 | `{"cs": [命令甲, 命令乙]}`;命令甲的清單有 `Backend/A.cs`、命令乙的沒有;終點在 `Backend/A.cs` 加一條新告警 | 擋下、新增 1 條;`uncovered` 空 | 設計審 r3 正確性席 Finding 3、邊界席 Finding 3 |
| S3 | `A/Old.cs` 改名成 `A/New.cs`;改動前那一邊的清單只有 `A/Old.cs`、現在那一邊有 `A/New.cs` | `uncovered` 空 | 設計審 r3 正確性席 Finding 6 |
| S3 | 第一列的情況走推送判定 | 放行小結那一行含「1 支檔沒被報告涵蓋」 | 設計審 r3 整合席 finding 2 |
| S3 | 現在那一邊有 23 支改到的檔不在清單裡,跑 `lint-new --diff` 的文字輸出 | 逐行列 20 支,再一行含「另 3 支」 | 本計劃範圍 3 |
| S3 | 第六列(另有新增告警而擋下)走推送判定 | 擋下理由含「另有 1 支檔沒被檢查」 | 設計審 r3 整合席 finding 8 |
| S3 | 假建置工具只寫報告、不寫任何清單 | `uncovered` 空;狀態 clean | 涵蓋清單是選配 |
| S3 | 第一列的情況,另在 `A/Foo.cs` 加一條新告警 | 擋下;`uncovered` 照樣含 `C/Baz.cs` | 本計劃範圍 3 |
| S4 | 一條整專案命令,總預算 1 秒、保底 30 秒 | `undone` 一筆 `budget`,`detail` 含 `lint_new.budget_sec`;擋下;假建置工具執行 0 次;擋下後的下一步指引含 `lint_new.budget_sec` | 既有規則:不用必然逾時的值去跑;設計審 r2 整合席 Finding 2、回滾席 F4 |
| S4 | 假建置工具第一邊睡到剩餘時間低於保底秒數才結束 | `undone` 一筆 `budget`;假建置工具只執行 1 次 | 設計審 r1 資源席 Z1 |
| S4 | 假建置工具(改動前那一邊)睡得比預算久 | `undone` 只有一筆 `env`(沒有 `budget`),`detail` 以「整專案命令」開頭、含 `lint_new.budget_sec`;假建置工具只執行 1 次;不擋 | 設計審 r1 資源席 Z1、整合席 F10;r3 資源席 Finding 2 |
| S4 | `.lumos/lint-project.json` 內容是 `{"cs": [` (壞 JSON),`.lumos/lint.json` 有一條 `.py` 的檔案命令,範圍在 `.py` 加一條新告警 | 擋下、新增 1 條;`undone` 另有一筆整專案的 `env` | 設計審 r3 回滾席 F3 |
| S4 | 假建置工具(兩邊都)在標準錯誤印 `RESTORE-FAILED-XYZ` 後不寫報告 | `env`;`detail` 含 `RESTORE-FAILED-XYZ`;假建置工具執行 2 次(改動前沒報告不當場判) | 設計審 r1 整合席 F10 |
| S4 | 假建置工具在現在那一邊寫一份內容是 `{oops` 的報告 | `env`;`detail` 以「整專案命令」開頭 | 本計劃範圍 2 |
| S4 | 改動前那一邊不寫報告;現在那一邊寫報告但不寫清單 | `env` | 本計劃範圍 2 |
| S4 | 改動前那一邊不寫報告;現在那一邊寫報告與清單;範圍改一支改動前就存在的檔 | 沒有 `env`;`uncovered` 含那支檔,原因含「改動前那一版」 | 本計劃範圍 2、3 |
| S5 | 子程序跑推送判定那一步(`_codeloop_lint_new_step`),假建置工具睡 60 秒並寫下自己的程序編號;對子程序送 SIGTERM | 2 秒內假建置工具的程序不存在;`git worktree list` 一筆;暫存資料夾不在;子程序離開碼 130、標準錯誤沒有 `Traceback`;治理帳沒有新增告警閘「出例外放行」的事件 | 設計審 r1 資源席 Z2、Z3;r2 整合席 Finding 1、資源席 Finding 3 |
| S5 | 同第一列,等第一個 SIGTERM 的提示印出後隔 2.5 秒再送第二個 SIGTERM(假建置工具與替身讓收尾卡住) | 子程序離開碼 130;假建置工具的程序不存在 | 設計審 r3 資源席 Finding 1、正確性席 Finding 4、整合席 finding 5 |
| S5 | 同第一列,送的是 SIGINT | 同第一列 | 本計劃範圍 2(三種訊號同一套) |
| S5 | 把 `subprocess.run` 換成「先真的開 `git worktree add`、再丟 `KeyboardInterrupt`」的替身,進 `_isolated_worktree` | 例外照樣往外丟;之後 `git worktree list` 只有一筆、`.git/worktrees` 底下沒有殘留 | 設計審 r2 資源席 Finding 2(實測鎖住的登記) |
| S6 | 現在那一邊多一條帶 `suppressions: [{"kind": "inSource"}]` 的結果 | 新增 0 條;`suppressed_new` 1 筆;不擋;輸出含「提醒:這次新增 1 條被程式內註記關掉的告警」 | 實測 2026-12-05 的報告形狀;設計審 r1 回滾席 F3、整合席 F3、邊界席 Finding 12 |
| S6 | 同上但 `suppressions: [{"kind": "external", "status": "rejected"}]` | 新增 1 條;`suppressed_new` 空 | GitLab 報告轉換器的判法 |
| S6 | 整專案命令的報告是 1.0 版,現在那一邊多一條帶 `suppressionStates: ["suppressedInSource"]` 的結果 | 新增 0 條;`suppressed_new` 1 筆 | SARIF 1.0 的同義欄位 |
| S6 | 檔案命令,現在那一邊多一條帶 `suppressions: [{"kind": "inSource"}]` 的結果 | 新增 1 條;`suppressed_new` 空 | 設計審 r3 回滾席 F1(已抑制的處理只限整專案命令) |
| S6 | 整專案命令,現在那一邊多一條沒有 `level` 欄位的結果 | 新增 1 條 | SARIF 規格:`level` 預設 warning;設計審 r3 正確性席 Finding 7 |
| S6 | 第一列的情況跑 `lint-new --diff … --json` | JSON 的 `suppressed_new` 有 1 筆、`uncovered` 是空清單 | 設計審 r3 整合席 finding 8 |
| S6 | 整專案命令,現在那一邊多一條 `level: note` 的結果 | 新增 0 條 | 設計審 r1 正確性席 Finding 1;實測 2026-12-05 |
| S6 | 檔案命令,現在那一邊多一條 `level: note` 的結果 | 新增 1 條 | 既有行為要保住 |
| S7 | PATH 上放一支假 `dotnet`(記下參數);跑 `dotnet-sarif --project App.sln --out-dir <資料夾>` | 假 `dotnet` 收到 `build App.sln`、`-p:CustomAfterMicrosoftCommonTargets=`、`-p:LumosSarifDir=`、`--no-incremental`、`-nodeReuse:false`、`-p:UseSharedCompilation=false`;注入檔含 `ErrorLog`、`StableStringHash`、`.covered` | 實測 2026-12-05 的命令與注入檔 |
| S7 | `--out-dir` 是 `<暫存>/a;b` | 回 2;假 `dotnet` 執行 0 次 | 設計審 r1 邊界席 Finding 3 |
| S7 | `--out-dir` 是 `<暫存>/a,b` | 回 2;假 `dotnet` 執行 0 次 | 設計審 r1 邊界席 Finding 3 |
| S7 | 整專案命令 `{LUMOS} --version > {LINT_SARIF_DIR}/v.txt`(假的,只驗替換) | 兩邊的報告資料夾裡 `v.txt` 都有內容(命令真的執行到這支工具) | 本計劃〈用詞〉 |
| S7 | `--out-dir` 是 `<暫存>/p%20q` | 回 2;假 `dotnet` 執行 0 次 | 設計審 r3 邊界席 Finding 4(實測報告會寫到別的資料夾) |
| S7 | 假 `dotnet` 不寫報告 / 寫一份報告 | 回 2 / 回 0 | 本計劃範圍 6;設計審 r2 架構對齊席(離開碼照 dart-sarif) |
| S7 | 讀轉接指令寫出的注入檔 | 含對專案名做正則取代的那一段(`Regex`、`Replace`) | 實測 2026-12-05:專案名含逗號不消毒會 CS2046;設計審 r2 邊界席 Finding 1 |
| S7 | 不帶 `--project` | 參數檢查拒絕、離開碼 2 | 設計審 r2 邊界席 Finding 4 |
| S8 | `.lumos/lint.json` 是 `{"cs": ["cd src && dotnet build App.sln -p:ErrorLog={LINT_SARIF_OUT}"]}`,沒有整專案宣告檔 | 輸出含「[cs 第 1 條] N2」;退出碼 0 | 實測 2026-12-05:`lint-check` 印宣告健康、不提不會擋;設計審 r1 正確性席 Finding 6 |
| S8 | 同上,整專案宣告檔有 `cs` | 不含 N2 | 本計劃範圍 7 |
| S8 | 整專案宣告檔有 `cs`;專案的 `scripts/lumos` 是一支內容只有 `# old` 的檔 | 輸出含「N3」 | 設計審 r2 回滾席 F2 |
| S8 | 同上,但 `scripts/lumos` 內容含 `lint-project.json` | 不含 N3 | 本計劃範圍 7 |
| S8 | 第一列的情況跑 `lint-check --json` 與健檢 | `advisories` 含同一句;健檢輸出多一則含「N2」 | 既有 detekt 提醒的三個出口 |
| S8 | 宣告只有沒帶檔案佔位的 `.lumos/lint.json` 命令,跑新增告警閘 | 沒檢查到的理由含 `.lumos/lint-project.json` | 設計審 r1 整合席 F1 |
| S9 | 改動行 `using System.Threading.Tasks;` | 沒有「共享狀態有沒有鎖保護」 | 實測 2026-12-05 盤點 |
| S9 | 改動行 `global using System.Threading.Tasks;` | 沒有那一題 | 設計審 r2 整合席 Finding 3 |
| S9 | 改動行 `    global counter`(`.py`) | 有那一題 | 既有行為要保住 |
| S9 | 改動行 `    global using_count`(`.py`) | 有那一題 | 設計審 r3 邊界席 Finding 2 |
| S9 | 改動行 `t = threading.Thread(target=f)`(`.py`) | 有那一題 | 既有行為要保住;不用 `threading.Lock()` 是因為樣式另有一段認 `Lock(` |
| S10 | 測試平台宣告 csharp-xunit;只有整專案宣告檔 `{"cs": […]}`;範圍改一支 `.cs` | 沒看提醒行不含「新增告警閘」那一格 | 設計審 r1 整合席 F5 |
| S13 | 兩邊的假建置工具都把 `Lib/Foo.cs`、`Lib/Bar.cs` 寫進涵蓋清單;範圍只改 `Lib/Foo.cs`;現在那一邊的報告在 `Lib/Bar.cs` 多一條 `level: error`、規則 CS1501 | 擋下;新增 1 條,檔是 `Lib/Bar.cs` | 設計審 r2 正確性席 Finding 1 |
| S13 | 同上,但改動前那一邊的報告在 `Lib/Bar.cs` 也有同規則同訊息的那一條 | 新增 0 條 | 本計劃範圍 2 |
| S15 | S13 第一列,但改動前那一邊的涵蓋清單沒有 `Lib/Bar.cs`;另一次改成現在那一邊的涵蓋清單沒有它 | 兩次都擋下;新增 1 條 | 代碼審 r2 統一規則(改動前的報告沒有那條 `error` 就算新增) |
| S13 | 第一列,但那一條是 `level: warning` | 新增 0 條 | 本計劃〈不做〉 |
| S13 | 第一列,但 `Lib/Bar.cs` 換成 `tests/Lib.Tests/BarTests.cs` | 擋下;新增 1 條 | 設計審 r3 正確性席 Finding 2 |
| S13 | 範圍只刪 `Lib/Helper.cs`(沒改任何別的檔);現在那一邊的報告在 `App/Program.cs` 多一條 `level: error`(兩邊清單都有它) | 假建置工具兩邊各執行 1 次;擋下;新增 1 條,檔是 `App/Program.cs` | 設計審 r3 正確性席 Finding 1、邊界席 Finding 1、整合席 finding 1 |
| S13 | 範圍只改 `tests/Lib.Tests/BarTests.cs`(預設不掃);現在那一邊的報告在它上面多一條 `level: error` | 假建置工具兩邊各執行 1 次;擋下;新增 1 條 | 代碼審 r1 資安席 s1、整合席 i1 |
| S13 | 不掃的測試檔改名(內容不變),改動前那一邊在舊路徑、現在那一邊在新路徑各有同一條 `error`;有涵蓋清單與沒有各一次 | 新增 0 條 | 代碼審 r1 通才席 g4 |
| S13 | 同上,但那條 `error` 只有現在那一邊有 | 擋下;新增 1 條,檔是新路徑 | 代碼審 r1 通才席 g4 |
| S14 | 現在那一邊的報告多一條沒有 `locations` 的 `level: error`(規則 CS5001);2.1 版與 1.0 版各一次 | 擋下;新增 1 條,規則 CS5001,檔名欄含「專案層級」 | 代碼審 r1 正確性席 c1、邊界席 b1(本機 dotnet 9 實測 CS5001、CS2001 的結果沒有 `locations`) |
| S14 | 兩邊都有同一條沒有位置的 `error`,訊息含各自取出樹的絕對路徑 | 新增 0 條;狀態 clean | 同上(兩邊在不同的暫存樹裡跑) |
| S14 | 沒有位置的那一條是 `level: warning` | 新增 0 條 | 本計劃〈不做〉(只比 `error` 級) |
| S14 | 不帶 `locless` 呼叫解析函式,餵一份只有一條沒位置 `error` 的報告 | 回空清單 | 本計劃範圍 2(檔案命令行為不變) |
| S14 | 整專案宣告檔的鍵寫成 `.cs`、`CS` | `lint-check` 的問題清單含「鍵要是小寫、不帶點的副檔名」 | 代碼審 r1 邊界席 b3 |
| S15 | 範圍只改 `Lib/Foo.cs`;現在那一邊的報告在沒改的 `Lib/Pages/Index.cshtml` 多一條 `level: error`(規則 CS0103);有涵蓋清單與沒有各一次 | 擋下;新增 1 條,檔是那支 `.cshtml` | 代碼審 r2 資安席 s1(.NET 9 Razor Pages 實測:錯誤報在 `.cshtml`) |
| S15 | 同上,但兩邊都有那一條 | 新增 0 條;狀態 clean | 代碼審 r2 資安席 s1(.NET 9 Razor Pages 實測:錯誤報在 `.cshtml`) |
| S15 | 起點是空樹;現在那一邊的報告有一條沒有位置的 `error`、或不掃的測試檔上的 `error`、或 `.cshtml` 上的 `error`,各一次 | 三次都擋下並列出那一條;假建置工具只在現在那一邊執行 1 次 | 代碼審 r2 邊界席 b1 |
| S15 | 改動前那一邊沒有任何報告、現在那一邊有涵蓋清單;現在那一邊多一條沒有位置的 `error`、或沒改的檔上的 `error` | 擋下;新增 1 條 | 代碼審 r2 邊界席 b1 |
| S15 | 改動前那一邊沒有任何報告、現在那一邊也沒有涵蓋清單 | 新增 0 條;狀態不是 clean;有一筆整專案的環境類 | 本計劃範圍 2(整條命令比不出來) |
| S15 | 這次新增 `tests/Lib.Tests/NewTests.cs`(不掃),現在那一邊在它上面有一條 `error` | 擋下;新增 1 條 | 代碼審 r2 統一規則 |
| S15 | 兩邊在 `.cshtml` 上都有同一條 `error`,訊息含各自取出樹的絕對路徑 | 新增 0 條;狀態 clean | 代碼審 r2 修補(訊息去路徑不分有沒有位置) |
| S15 | 範圍只把 `Lib/Old.cs` 改名成 `Lib/Old.txt`(內容不變);現在那一邊在 `Lib/Bar.cs` 多一條 `error` | 假建置工具兩邊各執行 1 次;擋下;新增 1 條 | 代碼審 r2 正確性席 c1 |
| S15 | `.lumos/lint-project.json` 內容是 `{oops`;範圍只刪 `Lib/Bar.cs`、或只改 `tests/Lib.Tests/BarTests.cs` | 狀態不是 no-files、沒有擋下;環境類紀錄恰一筆且帶 `project` 欄位 | 代碼審 r2 邊界席 b2 |
| S15 | 新增清單的一條結果,檔名、規則代號、訊息各自含 ESC 字元 | 文字輸出與擋下訊息那一行不含 ESC、含 `\u001b` | 代碼審 r2 資安席 s2、邊界席 b3 |
| S15 | 暫存資料夾名字含空白;範圍在一支檔加一條 CS0219 | 擋下;新增 1 條;沒有殘留 | 代碼審 r2 通才席 g1 |
| S16 | 假 `dotnet`:離開碼 1、編譯器報告是空的、紀錄檔一行 `   3:6><樹>/B/B.csproj(2,51): error : prebuild failed`(檔頭 BOM) | 回 0;合成報告 1 條:代號 `MSBUILD`、檔 `B/B.csproj`、行 2、訊息 `prebuild failed`;假 `dotnet` 收到 `-flp9:LogFile=<資料夾>/lumos-build-errors.log;ErrorsOnly;Encoding=UTF-8` | 代碼審 r3 邊界席 b1(.NET 9 重現);本機 .NET 9 實測的紀錄檔格式 |
| S16 | 紀錄檔一行 `<樹>/A/C.cs(1,56): error CS0029: … [<樹>/A/A.csproj]`;編譯器報告裡有同代號、同檔、同行的 `error` / 只有 `warning` 級的同一條 / 行號、檔、代號不同的另一條 | 不寫合成檔 / 合成 1 條 / 合成 1 條(訊息不含結尾的專案檔) | 本計劃範圍 6(去重只跟 `error` 級比:寧可重複,不讓失敗的建置只剩警告) |
| S16 | 紀錄檔 `MSBUILD : error MSB1011: …` 與 `CSC : error CS5001: … [<樹>/A/A.csproj]`;另一次來源檔是 SDK 的 targets(在樹外) | 都收成沒有位置的錯誤;訊息分別是 `MSBUILD: …`、`[A/A.csproj] CSC: …`、`[B/B.csproj] Microsoft.Common.CurrentVersion.targets: …` | 本計劃範圍 6(樹外的路徑兩邊對不齊) |
| S16 | 離開碼 1、紀錄檔是空的或沒寫;編譯器報告沒有 `error` / 有一條 `error` / 只有 `warning` | 補 1 條 `LUMOS-BUILD-FAILED` / 不補 / 補 1 條 | 代碼審 r3 邊界席 b1 的建議(建置失敗不能判乾淨) |
| S16 | 同一條錯誤在紀錄檔出現三次;一行看不懂格式但含 `Error` 字樣、一行不含 | 合成 1 條;看不懂的那行收成 `LUMOS-BUILD-ERROR`、不含的不收 | 本計劃範圍 6 |
| S16 | 這次沒寫任何編譯器報告、紀錄檔有一條建置錯誤 | 回 2、標準錯誤有「擋下:」;合成檔有那一條;另有一份空的 `lumos-build-errors.covered` | 2026-12-05 在 LandmarkMember 複本重現:底層專案編譯前失敗時整個方案沒有報告、被歸成環境問題 |
| S16 | 資料夾裡只有上次留下的舊報告(裡面有 `error`)、這次沒寫報告、離開碼 1;另一次離開碼 0、沒有報告也沒有錯誤紀錄;另一次合成檔的檔名被資料夾佔住 | 回 2、合成檔是通用那一條 / 回 2、資料夾裡沒有任何報告 / 回 2、標準錯誤有「擋下:」 | 代碼審 r3 資源席 r2;本計劃範圍 6 |
| S16 | 這次有編譯器報告、資料夾裡有上次留下的空涵蓋清單 | 回 0;那份空清單被清掉 | 本計劃範圍 6(不然有編到的檔會被說成沒檢查到) |
| S16 | 紀錄檔兩行:`LINK : fatal error LNK1104: …`、`CSC : command line error CS2001: …` | 代號分別是 `LNK1104`、`CS2001`,不落到 `LUMOS-BUILD-ERROR` | MSBuild 訊息格式(error 前面可以有子類別字樣) |
| S16 | 資料夾裡有上次留下的合成檔與紀錄檔,這次建置成功 | 回 0;沒有合成檔 | 代碼審 r3 資源席 r2(舊檔不算這次的) |
| S16 | 暫存版本庫宣告 `{LUMOS} dotnet-sarif …`、PATH 上是假 `dotnet`:只有現在那一版建置前失敗 / 兩邊都失敗 / 現在那一版離開碼 1 而沒有任何錯誤紀錄 | 擋下、新增 1 條落在 `B/B.csproj` / 新增 0 條、狀態 clean / 擋下、新增的是 `LUMOS-BUILD-FAILED` | 代碼審 r3 邊界席 b1 |
| S16 | 同上,但現在那一版一份編譯器報告都沒有、紀錄檔有那條建置錯誤;另一次兩邊都沒有編譯器報告、錯誤相同 | 擋下、新增 1 條落在 `B/B.csproj` / 新增 0 條、狀態不是 clean、`uncovered` 列出改到的那支檔 | 2026-12-05 LandmarkMember 複本實測;本計劃範圍 6 |
| S13 | 範圍只改 `Lib/Foo.cs`;現在那一邊的涵蓋清單沒有它、報告在它上面有一條 `level: error`、規則 GEN001;另一次是只有改動前那一邊的清單沒有它 | 兩次都擋下;新增 1 條,檔是 `Lib/Foo.cs`;`uncovered` 仍列出它 | 代碼審 r4 資安席 s1(.NET 9 重現:建置前步驟把錯誤報在改到的檔上,只回沒檢查到就放行) |
| S13 | 同上第一種,但兩邊的清單都沒有它、兩邊都有那一條 / 那一條是 `level: warning` / 那一條已被抑制 | 三次都新增 0 條、不擋;`uncovered` 列出它 | 本計劃範圍 2(統一規則只管 `error` 級) |
| S16 | 紀錄檔一行 `tool.sh : error 5: weird failure [<樹>/lib/lib.csproj]`(代號是純數字,落到看不懂的行),行首分別是 `   2:6>`、`2:7>`、`     5>`、沒有 | 四次得到同一條 `LUMOS-BUILD-ERROR`,訊息裡沒有節點編號;同一份紀錄檔裡兩行只差編號時只收 1 條;行中間的 `step 3>` 原樣留著 | 代碼審 r4 整合席 i1、邊界席 b1(.NET 9 重現:編號每次建置不同,改動前就有的被當成新增) |
| S16 | 來源座標寫成 `(7)`、`(7,3)`、`(7-9)`、`(7,3-8)`、`(7,3,9,8)` | 五次都是檔 `A/C.cs`、行 7 | MSBuild 訊息格式的五種座標寫法(learn.microsoft.com/visualstudio/msbuild/msbuild-diagnostic-format-for-tasks) |
| S16 | 行尾的專案檔是 `[<樹>/A/A.csproj::TargetFramework=net9.0]`;另一次同一條兩個框架各印一行 | 訊息只剩錯誤本身 / 只收 1 條 | 代碼審 r4 通才席 g3(真的 .NET 9 多目標框架輸出) |
| S16 | 報告資料夾裡先放一份跟這次同名的舊報告:這次建置覆寫成不同內容 / 覆寫成相同內容 / 這次沒重寫而且離開碼 1 | 回 0 / 回 0 / 回 2、合成檔是通用那一條 | 代碼審 r4 通才席 g1、資源席 r1、邊界席 b4 |
| S16 | 這次的編譯器報告內容是 `{"runs": 5}`、紀錄檔有一條建置錯誤 | 回 0、合成 1 條、沒有 Python 錯誤堆疊 | 代碼審 r4 架構對齊席 a1 |
| S16 | `--out-dir` 的資料夾名以 `o=eq` 開頭:離開碼 1、編譯器報告是空的 / 離開碼 1、編譯器報告有一條 `error` / 離開碼 0 | 三次都回 0、假 `dotnet` 沒收到紀錄檔參數、標準錯誤有一行「提醒:」;合成檔依序是 1 條 `LUMOS-BUILD-FAILED` / 1 條 `LUMOS-BUILD-FAILED` / 沒有 | 代碼審 r4 資安席 s4、邊界席 b3(等號讓紀錄檔寫到別處);差異審兩席(整條不跑會讓閘當成環境問題放行,.NET 9 重現) |
| S16 | 紀錄檔一行是 `tool`、四萬個空白、`broke with an error`;另一行是標準格式、訊息比長度上限多 500 字 | 第一行不收(只看開頭那一段,裡面沒有 error 字樣);第二行認得代號、檔、行,訊息截在上限 | 代碼審 r4 通才席、資源席、差異審資安席各自量到那條正則在長空白上是平方級 |
| S13 | 一次判定同時有 2 支沒檢查到的檔與 1 條新增抑制 | `events` 含 `("uncovered", "2 支")` 與 `("suppressed-new", "1 條")` | 設計審 r2 整合席 Finding 6 |
| S11 | 合併後跑四個 grep | 前三個至少 1 筆、第四個 0 筆 | 本計劃範圍 10;設計審 r1 整合席 F7 |
| S12 | LandmarkMember 複本、加 C# 範本宣告;分支在共用專案的一支檔加 `int unusedProbe;` | `lint-new --diff` 退出碼 1,列出 CS0168 與那支檔;主線既有的告警一條都不列 | 實測 2026-12-05:原宣告下同樣改動回沒檢查到或乾淨 |

## 回退

還原這次提交。整專案宣告檔對舊版工具是不認得的檔,整支忽略——不報格式問題、不在工作目錄亂跑、推送前健檢不受影響。**還原等於 C# 告警回到這一層之前的狀態:沒有進閘**(舊做法在 `.lumos/lint.json` 寫 `dotnet build` 本來就不是不跑、就是只編到一個專案,把那一行補回去並不會恢復檢查),而且舊版不會出任何訊息。所以還原當下要做兩步:①通知有整專案宣告的消費專案「C# 告警暫時沒有進閘」;②被強殺留下的殘骸舊版不會清,手動刪系統暫存資料夾裡 `lumos-lintproj-` 開頭的資料夾,並在有跑過的版本庫看 `git worktree list`,對殘留的那一筆跑 `git worktree remove -f -f <路徑>`(2026-12-28 改:不要用 git 的整批清理,會連使用者資料夾剛好不在的工作區一起清掉,見 [[Systems/暫存工作樹收尾]])。不用宣告就生效的只有併發型樣與幾處文字,隨同一個提交還原。放行紀錄與治理帳的格式這一層沒改(只多兩種事件名,舊版讀帳不看種類名單),新舊版互讀無礙。後面幾層若已建在這一層的函式上(`_lint_sarif_claims`、整專案宣告檔),要先還原後面那幾層再還原這一層。測試總檔是錨點檔,實作與還原都要 `lumos anchor approve`。

## 審計修正紀錄

r1(2026-12-05,6 席):52 條/blocking 18/沒過——核心形狀要改:兩邊報告不對稱會誤擋、涵蓋核對比名字會誤判、建議級會誤擋、已抑制變成無痕繞道、中斷時不收程序、新宣告讓舊版工具擋住推送、核心寫死 C# 細節。
席報告在 `governance/review-reports/CSharp檢查閘真的擋/`(r1-*.md),收貨與先查世界在同資料夾的 r1-intake.md。

r2(2026-12-05,6 席):32 條/blocking 12/沒過——形狀站住了,缺的是邊角:中斷會變成放行、取樹被打斷留下鎖住的登記、改動檔造成別檔編不過會漏、專案名含逗號建不起來、`global using` 仍被當成併發、退版後無聲失效沒寫補救、輸出接線沒點名函式。
席報告在同資料夾(r2-*.md),收貨與先查世界在 r2-intake.md。

r3(2026-12-05,6 席):35 條/blocking 11/已到三輪上限——這一輪的重大問題:只刪檔的推送不跑建置、連按兩次中斷時建置程序沒人收、一邊逾時後另一邊被誤判成擋、測試專案裡的連帶編譯錯誤被濾掉、多條命令時涵蓋怎麼算沒定、已抑制的處理對所有工具生效會讓新舊版結論相反、退版步驟寫了一個恢復不了檢查的動作、新宣告檔壞掉連帶停掉別的語言。全部折入;其中兩項是把機制縮小(已抑制只限整專案命令、開程序改用既有函式而不擴充另一支)。
席報告在同資料夾(r3-*.md),收貨與先查世界在 r3-intake.md。

代碼審(編號 code-CSharp檢查閘真的擋,卷證在 `governance/review-reports/code-CSharp檢查閘真的擋/`)跑了四輪,第四輪是到上限後加開的:
r4(2026-12-05,8 席,含一席上網查官方規格的世界鏡頭):14 條/blocking 3——建置紀錄裡看不懂格式的錯誤行留著每次不同的節點編號(改動前就有的被當成新增)、改到的檔沒被涵蓋時落在它上面的 `error` 被丟掉(只回沒檢查到)、同名舊報告被覆寫的判法沒有測試。全部折入;世界鏡頭席查證後認為「讀建置工具的錯誤清單加離開碼」的方向是對的。
r4 修補的差異另派兩席全新的審查員看(正確性、資安;不是帳上正式的一輪,報告在卷證的 r4d-*.md、收貨在 r4-delta-intake.md):兩席各自指出同一條——r4 把等號加進「路徑含這些字元就不跑」之後,系統暫存區路徑含等號時整道閘變成沒檢查到而放行。改成照跑、只是不寫建置紀錄檔,建置失敗時補通用那一條;另加單行長度上限。

r1 折入的機制各寫一行「不加它的最小解為什麼不夠」:
- 整專案宣告檔(新檔):寫在 `.lumos/lint.json` 的話,舊版工具把它當格式問題、推送前健檢變紅,而且舊版風險掃描會在工作目錄直接跑整個建置。
- 涵蓋清單:只看「有沒有報告」分不出同名專案、連結進來的檔、被排除的檔;以專案名比對在這三種都會判錯。
- `lumos dotnet-sarif` 與 `{LUMOS}`:注入檔與 MSBuild 參數放核心會讓閘第一次認識特定語言;放宣告字面則每個專案都要自己抄一份注入檔。`{LUMOS}` 不加的話改動前那一邊會跑到那棵樹內附的舊版工具。
- `suppressed_new`:只把已抑制的丟掉會留下不留痕的繞道;照舊算告警則改到已抑制那幾行就被誤擋。
- `skip_levels`:不加,預設設定的 .NET 專案每次新增方法都可能被命令列看不到的建議擋下。
- 訊號處理與 `log_path`:不加,被中斷時建置程序變孤兒、失敗時使用者只看到「工具沒裝」。

r2 折入的機制各寫一行「不加它的最小解為什麼不夠」:
- 連帶的編譯錯誤另比一組:不加,改甲檔讓乙檔編不過時閘判乾淨;把所有檔的全部告警都拿來比則要把兩邊整份報告留在記憶體,所以只收 `error` 級。
- N3 提醒:不加,本機新版、CI 用內附舊版時兩邊結論不同而沒有任何訊息;舊版改不了,只能由新版去看內附副本。
- `events` 兩種:不加,兩條回頭條件要數的次數沒有地方記。
- `_isolated_worktree` 補 `remove -f -f`:不加,每次在取樹時被中斷就多一筆永遠清不掉的登記。

r3 折入沒有新增機制;拿掉兩樣:`_lint_spawn` 的 `log_path` 參數(改用既有的 `_kill_run`)、`_lint_run_and_parse` 與 `_lint_new_run_one` 的 `keep_suppressed` 參數(已抑制的處理縮到只在整專案命令)。`ctx` 多帶的刪除清單是觸發條件要用的資料,不是新機制。

