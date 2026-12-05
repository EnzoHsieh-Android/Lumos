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

- 多一支宣告檔放「整專案命令」:閘把改動前、改動後兩個版本各整棵取出來、各跑一次,再比出這次新增的告警。
- 命令可以順便交一份「這份報告看了哪些檔」的清單;改到的檔不在清單裡,就講「沒檢查到」,不說乾淨,也不把它的告警算成新增。
- C# 專屬的細節(怎麼叫 `dotnet build`、怎麼讓每個專案各交一份報告與清單)放在一支獨立的轉接指令 `lumos dotnet-sarif`,閘本身不認識任何語言。
- 程式裡用註記關掉的告警不算告警,但「這次新關掉幾條」會印出來讓人看到。
- `System.Threading.Tasks` 不再被當成 Python 的 threading。

## 為什麼

總路線第 1 層([[Projects/CSharp後端平移總路線_計劃]])。使用者 2026-12-05 裁定無人值守做完各層(原話:「無人值守，有問題就上網查，直到把所有層全部結束為止」)。2026-12-05 在 LandmarkMember 的複本上盤點與實驗,結果見〈實測〉。

PRIOR-ART: 「只擋這次新增的告警」本工具已有([[Projects/新增告警閘_計劃]]:兩版各跑一次比差集),這一層不另立判法,只多一種「怎麼跑」。整棵取出沿用既有的共用隔離工作樹(代碼審修正關卡與 guard kill 在用)。另開一支宣告檔沿用依賴掃描 `.lumos/lint-deps.json` 的先例(不同跑法的命令不塞進 `.lumos/lint.json`)。語言專屬的接法放轉接指令,沿用 `lumos dart-sarif`、`lumos sqlfluff-sarif` 的先例。每個專案各寫一份報告用 MSBuild 官方的擴充點(`CustomAfterMicrosoftCommonTargets`);「看了哪些檔」用 MSBuild 的 `Compile` 項目清單寫出。已抑制的結果分開處理,照 SARIF 2.1.0 的 `suppressions` 欄位與 GitLab 報告轉換器的判法。

RETIRE-IF: 治理帳裡新增告警閘的自動放行事件、原因含「整專案命令」的,連續兩個月每月都有、而且占同期整專案命令事件(含 `uncovered`、`suppressed-new` 與擋下)的多數,表示推送前跑整個建置不實用,改成只在 CI 跑;或 .NET SDK 提供官方的「只報新增告警」機制時,改用官方的。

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
- **報告資料夾**:閘替每一邊各建的一個空資料夾,絕對路徑換進 `{LINT_SARIF_DIR}`。命令要在裡面寫一份或多份 `*.sarif`。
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
   - 整專案宣告檔不是合法 JSON 或頂層不是物件:`lint-check` 照 `.lumos/lint.json` 壞掉時的既有處理(退出碼 2、`--json` 同形狀);新增告警閘照依賴宣告讀不了的既有處理(整道記環境不可用;`.lumos/lint.json` 的檔案命令也一起不跑——跟依賴宣告壞掉時相同)。
2. **新增告警閘跑整專案命令**(只在 `_lint_new_tools`,即 `lint-new --diff` 與推送判定;回合結束檢查那條路不讀整專案宣告檔):
   - `_lint_new_tools` 在檔案命令跑完之後,呼叫新函式 `_lint_new_run_projects(repo_root, proj, ctx, cfg, out, budget_end)`。`proj` 是整專案宣告;`ctx` 帶 `base_ref`、`head_ref`、改名對照 `pairs`、`base_files`、`head_files`(都是 `_lint_new_tools` 手上已有的)。`_lint_new_run_cmds` 的簽名與回合結束檢查那個呼叫端都不動。
   - 一條整專案命令只在要掃的檔裡有它那個副檔名時才跑。「這次改動的副檔名沒有對應的檢查工具宣告」那個早退,改成檔案命令與整專案命令都對不上才早退。
   - 順序:先改動前、再現在;一次只取出一棵樹,用完收掉再取下一棵(磁碟峰值一棵樹加一份建置輸出,位置是系統暫存資料夾)。起點是空樹時不跑改動前那一邊。
   - 時間(判法跟檔案命令相同,不另立一套):每一邊在取出之前、以及取出之後開程序之前,各看一次剩餘預算,不足 `per_cmd_floor_sec` 就不跑、整條記 `budget`(擋);開跑後逾時記 `env`(自動放行)。兩種的 `detail` 都寫「可調 lint_new.budget_sec」。`_cl_say_lint_next`(擋下後印下一步的那支)對 `budget` 多印一行同樣的指引——目前它對 `budget` 什麼出口都沒印。
   - 取出:`_isolated_worktree(repo_root, <那一版>, prefix="lumos-lintproj-", sweep_repo=repo_root)`;命令的執行目錄是那棵樹的根。`_isolated_worktree` 本身補一處:建樹那一步被例外打斷時(現在只刪暫存資料夾),多跑一次 `git worktree remove -f -f <樹>` 與 `git worktree prune`——建到一半被殺的樹,登記會留著「初始化中」的鎖,單一個 `--force` 與 `prune` 都收不掉(實測)。這個補強對它既有的兩個使用者也生效(只在例外路徑多兩個 git 呼叫)。
   - 開程序沿用 `_lint_spawn`,加一個關鍵字參數 `log_path=None`:給了就把標準輸入接到空裝置、標準輸出與錯誤輸出寫進那支檔(放在暫存資料夾);沒給時行為不變。這是第三種輸出接法,寫進它的說明文字。逾時用既有的 `_kill_proc_group` 整組殺。
   - 中斷:整段 `_lint_new_run_projects` 包在既有的 `_situation_rule_signals()` 裡(不另寫處理器):第一個 SIGTERM、SIGHUP、Ctrl-C 轉成 `KeyboardInterrupt`,第二個強制結束。`KeyboardInterrupt` 不是 `Exception`,推送判定外層那個「出例外就放行」的 `except Exception`(`_codeloop_lint_new_step`)接不到它,所以被中斷不會變成放行。
   - 收尾:自己的 try/finally——不論正常結束、逾時、例外,都對命令的程序群組補一次整組強殺(群組已不在就略過),再讓工作樹收掉。收程序的保證是整組強殺,不靠命令自己關常駐程序。
   - 佔位:`{LINT_SARIF_DIR}` 換成暫存資料夾底下那一邊專屬的空資料夾,`{LUMOS}` 照〈用詞〉,都加 shell 引號;辨認與替換照檔案命令換 `{LINT_SARIF_OUT}` 的同一種做法(字面替換加 shell 引號),不另寫解析器。
   - 讀報告:資料夾裡的 `*.sarif` 照檔名順序一份一份讀,每份解析完立刻過濾、丟掉其餘再讀下一份。解析抽成共用函式 `_lint_sarif_claims(data, root, skip_levels=())`(`_lint_run_and_parse` 原本的解析段搬過去),`root` 給那棵樹的根。整專案命令傳 `skip_levels=("note", "none")`:這兩級的結果不收(範圍 5);檔案命令與其他呼叫端不傳,行為不變。過濾後留兩種:①落在要掃的檔的結果(全部等級);②`error` 級、落在「不是這次改到、但副檔名相同、照既有口徑不算測試檔」的檔的結果(見下一條)。
   - 對檔:現在那一邊照現在路徑;改動前那一邊照舊路徑對回現在路徑(用 `pairs`)。指紋照舊用兩份快照內容算。
   - **連帶的編譯錯誤**(①之外的那一種):改了一支檔的簽章,沒改到的另一支檔編不過——錯誤落在沒改的檔上,只留要掃的檔就會漏掉。這一組另外比:身分用(規則代號、檔路徑、訊息文字)算(那些檔不在快照裡,不讀內容),現在比改動前多出來的算新增告警(照擋、照樣能逐筆放行)。只在那支檔兩邊都被涵蓋清單列到時才比;任一邊沒有涵蓋清單時,改成兩邊都至少有一份報告才比。`warning` 級的連帶告警不比(〈不做〉)。
   - 記錄:跑成功的命令記進判定結果的 `ran`(跟檔案命令一樣;混合宣告時不會被誤判成「一條都沒跑」)。
   - 記 `env` 的情況(`detail` 以「整專案命令」開頭,帶原因與紀錄檔最後一行非空白文字——只讀檔尾 8 KB、經 `_kill_esc`、截到 200 字):建不出工作樹(帶 `wt.err`)、開不了程序、開跑後逾時、現在那一邊沒有任何 `*.sarif`、任一邊有一份報告解析不了。命令的離開碼不看。自動放行的理由句在有這種 `env` 時加一段「其中整專案命令 N 條」。報告不套大小上限(`_LINT_SARIF_MAX_BYTES` 只管回合結束檢查;推送前閘套上限會讓大型專案超限就自動放行)。
   - 改動前那一邊沒有任何 `*.sarif`:現在那一邊有涵蓋清單 → 不記 `env`,交給範圍 3(改動前就存在的檔都判成沒檢查到;這次才新增的檔照樣比);現在那一邊沒有涵蓋清單 → 記 `env`。
   - 留帳:判定結果的 `events`(推送判定會把它寫進治理帳的那一欄,每筆是種類加說明)在 `uncovered` 不空時加一筆 `("uncovered", "N 支")`、`suppressed_new` 不空時加一筆 `("suppressed-new", "N 條")`;兩種都不加進擋放統計用的 `_LINT_NEW_COUNTED_KINDS`。
3. **涵蓋核對**(現在那一邊有至少一份涵蓋清單時才做):
   - 每一邊的「看過的檔」= 那一邊所有涵蓋清單的聯集,絕對路徑以那棵樹的根換成專案相對路徑(符號連結照 `_lint_sarif_claims` 既有的真實路徑退回處理)。
   - 對每一支要掃的檔(只看這條命令那個副檔名的):現在那一邊沒看過它 → 記進 `uncovered`,原因「現在那一版沒有報告涵蓋它」;它在改動前就存在(有舊路徑)、起點不是空樹、而改動前那一邊沒看過它 → 記進 `uncovered`,原因「改動前那一版沒有報告涵蓋它,比不出新增」。記進 `uncovered` 的檔,兩邊的告警都不進比對。
   - 判定結果骨架 `_lint_new_out` 多兩個鍵 `uncovered`(每筆 `{file, why}`)與 `suppressed_new`(範圍 4)。`_lint_new_classify`:沒有要擋的東西、也沒有環境類、而 `uncovered` 不空 → 狀態 `not-checked`,`unchecked_kind` 寫「刻意不查」那一種(`_LINT_WT_DELIBERATE`,同 `sep_emptied` 那一格),理由「N 支改到的檔沒有被報告涵蓋——這次改動有檔沒被檢查」。
   - 輸出(逐支點名要改的函式):`lint-new` 文字輸出不論擋不擋都逐行列 `uncovered`(最多 20 支,其餘一行「另 N 支」)——擋下與只報不擋走 `_lint_new_cli_items`、沒檢查到走 `_lint_new_cli_unchecked`,兩支都要印;`--json` 的欄位是 `_lint_new_wt_json` 裡寫死的清單,在那裡加 `uncovered` 與 `suppressed_new` 兩欄(回合結束檢查共用這支,它那條路兩欄恆為空清單),並同步改測試裡假工具輸出 `_slh_lint_json` 的鍵(`t_stop_lint_hook` 會比對鍵集合);推送判定擋下時在既有擋下理由後面加一句「另有 N 支檔沒被檢查」(`_lint_new_block_bits`、`_cl_say_lint_block`);放行時沿用第 0 層的「提醒:…這次改動沒有被檢查」那一行(不另加行)。
4. **已抑制的結果**:
   - `_lint_sarif_claims` 認出已抑制:2.1 版結果帶非空的 `suppressions`、而且其中沒有任何一筆的 `status` 是 `underReview` 或 `rejected`;1.0 版結果帶非空的 `suppressionStates`。認出的結果照樣回傳,多一個欄位 `suppressed: True`。
   - `_lint_run_and_parse` 與 `_lint_new_run_one` 各加關鍵字參數 `keep_suppressed=False`:預設把已抑制的丟掉(冒煙、規則檢查、風險掃描、回合結束檢查因此不再看到它們);只有 `_lint_new_tools` 那條路傳 `True`。分流在 `_lint_new_tools` 裡、呼叫 `_lint_new_diff_claims` 之前做(先把帶 `suppressed` 的挑出去另比),`_lint_new_diff_claims` 的參數與回傳形狀不變。
   - 新增告警閘(檔案命令與整專案命令都一樣):已抑制的不進新增告警的比對;另外把兩邊已抑制的用同一套指紋比一次,現在多出來的記進 `suppressed_new`(每筆 `{file, line, rule}`)。只提醒、不擋、不用放行:`lint-new` 印一行「提醒:這次新增 N 條被程式內註記關掉的告警」再逐行列(最多 20 條);推送判定放行小結印同一行提醒(只有條數;以「提醒:」開頭,過得了推送前掛鉤的轉印樣式),擋下時列在擋下訊息後面。
5. **`note` 級不擋(只限整專案命令)**:理由與做法見範圍 2 的讀報告那一條;要讓某條建議級規則進閘,在專案的 `.editorconfig` 把它的嚴重度調成 warning(.NET 的標準做法)。
6. **轉接指令 `lumos dotnet-sarif`**(照 `cmd_dart_sarif` 的擺法,不載知識圖譜):
   - 參數與它跑的命令照〈用詞〉。`dotnet` 的輸出原樣轉到標準錯誤。
   - 離開碼照 `cmd_dart_sarif` 的慣例(失敗一律回 2、標準錯誤以「擋下:」開頭):`--out-dir` 的絕對路徑含逗號或分號 → 不跑,回 2;找不到 `dotnet` 執行檔 → 回 2;跑完資料夾裡一份 `*.sarif` 都沒有 → 回 2;至少有一份 → 回 0(不管 `dotnet` 的離開碼,有編譯錯誤照樣有報告)。
7. **宣告提醒與既有文字**:
   - 新函式 `_lint_shape_advisories(config, proj)`:`.lumos/lint.json` 的某條命令字面符合 `dotnet` 或 `dotnet.exe` 後面接 `build` 或 `msbuild`(正則,`cd x && dotnet build`、`sh -c "dotnet build …"` 都中),而整專案宣告檔沒有那個副檔名的命令 → 一則「[副檔名 第 N 條] N2:dotnet 建置要整個專案一起編,推送前這條不是不跑就是只編到改動檔;把它寫進 .lumos/lint-project.json(範本見 csharp-idioms 的〈檢查閘接法〉)」。只提醒:不進問題清單、不改退出碼;`lint-check` 文字輸出多一段、`--json` 的 `advisories` 併進去;健檢多一則。
   - 同一支函式再出一種「N3」:整專案宣告檔有命令、專案裡有內附的工具(`scripts/lumos` 是一般檔)、而那支檔的內容找不到 `lint-project.json` 這個字串 → 一則「N3:專案內附的工具看不懂 .lumos/lint-project.json(舊版),CI 或用內附版本跑的人不會跑整專案命令;先更新內附的工具」。新版工具在本機看得到內附副本,這個訊號不必靠舊版配合。
   - 既有四處提到「加檔案佔位」的文字補上另一條路「要整個專案一起編的工具改寫進 .lumos/lint-project.json」:`_lint_new_classify` 的沒檢查到理由、`_lint_new_cli_unchecked` 的沒跑原因、`_cl_say_lint_ok` 的只報不擋那句、健檢「宣告檔格式健康」那句。
8. **併發型樣**:`_PITFALL_DIFF_PATTERNS` 併發那一列有三段,改兩段:`\bthreading\.` 改成前面不是點也不是識別字元才算(`System.Threading.Tasks` 不中,Python 的 `threading.Thread` 照中);`global\s+\w+` 改成後面接的不是 `using` 才算(C# 的 `global using System.Threading.Tasks;` 不中,Python 的 `global counter` 照中)。`Lock(` 那一段不動。
9. **第 0 層「沒看的檔」那一格**:`_unseen_lint_seen` 把整專案宣告檔有命令的副檔名也算成新增告警閘看得懂的(否則宣告了 C# 範本的專案,每次推送都被唸「新增告警閘沒看 .cs」)。
10. **文件同步**:
   - csharp-idioms 慣例文件:新增〈檢查閘接法〉(C# 範本宣告、每個參數為什麼要、建議級不擋與怎麼調嚴重度、測試檔預設不掃與 `include_test_paths`、時間預算怎麼調、專案自己設了 `CustomAfterMicrosoftCommonTargets` 會被蓋掉、工具要先更新再加宣告);把原本教人在 `.lumos/lint.json` 宣告 `dotnet build -p:ErrorLog=...` 的那一行改掉。
   - linter 目錄([[Systems/linter精選目錄]])C# 那列與下方「沒東西可編」那段改成現況;技能參考文件裡 Roslyn「直接接」那列改成指向新接法;指令速查的 `lint-check` 那列、代碼審與推送手冊提到新增告警閘的那段補整專案宣告檔、`uncovered`、`suppressed_new`。
   - 新頂層指令要補的索引(漏了 `t_command_index_complete` 會紅):指令手冊安裝維運那一頁列轉接指令的那一列、技能參考文件的頂層指令清單與總數、主程式的 `HELP_WHEN`;另改 `lint-new` 與 `lint-check` 的說明字串(`--json` 多兩欄、兩支宣告檔)、代碼審手冊寫「rc3 是沒檢查到——先裝好工具」那一句(沒被報告涵蓋也是 rc3,原因不是沒裝工具)、`docs/指令參考.md` 的新增告警段。
   - lands_in 三篇:[[Systems/pitfalls-lint-adapter]](整專案宣告檔、報告資料夾與涵蓋清單的約定、轉接指令、已抑制與 `note` 的處理、怎麼跑)、[[Systems/pitfalls-code-loop]](`uncovered` 與 `suppressed_new` 怎麼進判定與輸出)、[[Systems/lint-declaration-health]](兩支宣告檔的驗證與 N2)。
   - 總路線計劃:第 1 層標完成;記下「1.0 讀錯規則代號重現不出來」;把「認 C# 測試路徑」移到第 3 層,改成看專案檔內容(有沒有參照測試框架)來認測試專案,不看資料夾名。

## 不做

- C# 測試路徑的認法(`Foo.Tests/` 當測試):移到總路線第 3 層。設計審第一輪指出只看資料夾名會把 `Shop.ABTests/` 這類正式模組當測試、而且那個樣式有十多個消費端會一起變窄;第 3 層本來就要認 C# 測試專案,到時用專案檔內容判。在那之前 `Foo.Tests/` 底下的檔照舊當正式碼掃(偏嚴、不漏)。
- 改動前那棵樹不換成現在版的規則設定:這次推送調嚴規則時,改到的檔裡的既有違規會算成新增,走放行。換設定會讓改動前那一版在新規則下編不過、連帶下游專案沒有報告。
- 回合結束檢查(`lint-new --worktree`)與風險掃描(`pitfalls --diff` 不帶 `--no-lint`)不跑整專案命令:前者預算約 19 秒,後者在工作目錄跑、不取出兩版。專案原本寫在 `.lumos/lint.json` 的 `dotnet build` 命令可以留著給風險掃描用(會多一則 N2 提醒直到整專案宣告檔也有那個副檔名)。
- 只改專案檔、`Directory.Build.props` 或規則設定檔、沒改任何 `.cs` 的推送:閘照舊回「沒有要掃的檔」,不跑建置。
- 多目標框架的專案同一條告警每個框架各報一次:兩邊對稱,不影響差集;只有這次新增目標框架時會多報,走放行。
- 沒有位置的結果(整個專案層級的診斷)照舊不收。
- 專案自己用 `CustomAfterMicrosoftCommonTargets` 掛了額外步驟的:轉接指令會蓋掉它(實測),那些步驟在閘的建置裡不跑;寫進慣例文件,不處理。
- 舊版工具(本機、專案內附、CI 任一處)遇到整專案宣告檔會整支忽略、不報錯也不跑:要先更新工具再加宣告;沒有機械檢查版本是否夠新。
- 不改 LandmarkMember 本身(那個資料夾有別人未提交的改動);它內附的工具版本停在 2026-08-17,要更新工具並加上 C# 範本宣告,這道閘才會在那裡生效——收尾回報給使用者決定。
- `warning` 級的連帶告警(改了甲檔、沒改的乙檔多一條告警,例:把方法標成過時)不比:乙檔不在快照裡、要比就得把兩邊所有檔的告警都留在記憶體;只比 `error` 級。
- 專案檔寫的路徑大小寫跟版控裡的不同(例:專案檔寫 `src/FOO.cs`、版控是 `Src/Foo.cs`,macOS 編得過):報告與涵蓋清單照專案檔的寫法,對不上版控路徑,那支檔每次都判沒檢查到。不處理;把專案檔的大小寫改對即可。
- 檔名含百分號加兩位十六進位(例 `a%41.cs`):MSBuild 會把它解成別的字元,報告裡的路徑對不到檔,落到沒檢查到。不處理。
- `git worktree add` 本身不設逾時:版本庫卡住時推送會等(工具裡其他 git 呼叫也都不設);取出花掉的時間由取出後那一次預算檢查接住。
- 整棵取出只有進版控的檔:子模組、LFS、沒進版控但建置需要的檔不處理,建不起來就落到環境不可用或沒檢查到。

## 實務隱患

- 守衛面:動到推送前會擋的閘。沒有整專案宣告檔的專案,只有三處行為會變:已抑制的結果不再算告警(範圍 4)、`threading` 型樣(範圍 8)、四處文字(範圍 7);檔案命令怎麼跑不變(條款 S2 的對照案例釘住)。
- 守衛面:已抑制不算之後,「在新告警上方加一行關閉註記」不會被擋,但會出現在 `suppressed_new` 的提醒裡(範圍 4);要不要升成擋下見 REVISIT。
- 效能:整專案命令每次推送多兩次整棵取出加兩次完整建置。實測 5 個專案共約 18 秒。單邊建置超過總預算一半的專案,第二邊會逾時落到環境不可用(自動放行、放行小結有提醒、`detail` 指向 `lint_new.budget_sec`);第二邊開跑前剩餘時間不足保底秒數則擋(`budget`)。
- 資源:一次只有一棵樹;建置輸出在那棵樹裡、隨暫存資料夾一起刪;位置是系統暫存資料夾(Linux 上若是記憶體型磁碟,一棵樹加建置輸出會吃記憶體;空間不足落到環境不可用)。收到終止訊號後若對話工具只給一兩秒寬限就強殺,大專案的樹來不及刪(實測 4.8 萬檔約 3.7 秒),程序群組已先收掉、樹留給一天後的清掃。被強殺(SIGKILL、斷電)時收尾跑不到:樹與登記留在暫存區,由下一次整專案命令開跑前的殘骸清掃(同前綴、超過一天)收;清掃只收資料夾,那種情況下還活著的建置程序不會被收(範本命令已關掉常駐程序,建置自己會結束)。別的版本庫留下的同前綴殘骸,清掃只刪資料夾,它的工作樹登記要等那個版本庫自己 `prune`。
- 資源:報告一份一份解析、只留要掃的檔的告警;2.1 版每個專案約 400 KB(實測,多數是規則表),單份報告解析時約吃檔案大小 8 倍記憶體(既有註解的量測),峰值是最大那一份。
- 並行:兩個會談同時推,各自的暫存資料夾與工作樹互不相干(`git worktree add` 對同一個版本庫並行是既有用法)。
- 錯誤處理:整專案命令開跑後的失敗都是 `env`(自動放行並記帳);開跑前時間不足是 `budget`(擋)。涵蓋核對只會讓狀態從乾淨變成沒檢查到,不會擋。訊號處理器只在跑整專案命令期間換上,離開時還原成原本的。
- 安全:宣告命令本來就由專案自己寫、閘照跑(既有信任邊界);新佔位換進去的值是閘自己建的暫存路徑與工具自己的路徑,加 shell 引號。暫存路徑含逗號或分號時轉接指令回 2,閘記 `env`、`detail` 帶它印的原因。涵蓋清單裡的路徑只拿來跟要掃的檔比對,不拿來讀寫檔案。
- 相容:整專案宣告檔是新檔,舊版工具忽略它;`.lumos/lint.json` 的驗證只多擋一種新寫法(含 `{LINT_SARIF_DIR}`),既有宣告不受影響。
- 已排除:金流:只改檢查工具怎麼跑與怎麼讀報告,不碰付款或金額
- 已排除:對外送出:不呼叫外部服務;建置還原套件走專案自己的 NuGet 設定,跟平常建置相同
- 已排除:不可逆:只在暫存區建工作樹、結束時收掉;不寫專案的檔,不改帳

REVISIT:2027-01-15 在治理帳搜新增告警閘自動放行事件裡含「整專案命令」的筆數,並在有 C# 範本宣告的專案手跑一次 `lumos lint-new --diff`;自動放行占多數就照 RETIRE-IF 改到 CI。

REVISIT:2027-01-15 在治理帳數 `suppressed-new` 事件的筆數、抽看有沒有被拿來繞過新告警;有就升成擋下加放行,或交給總路線第 3 層的作弊比對。

REVISIT:2027-01-15 只改專案檔或規則設定檔、沒改 `.cs` 的推送目前不跑建置;看這段期間有沒有因此漏掉的新告警(在有 C# 範本宣告的專案翻這類提交、手跑整個建置比對),有就讓這類檔也觸發整專案命令。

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
| 以檔為單位核對兩邊有沒有被看過 | 上游編譯失敗時下游專案沒有報告 | 實測 2026-12-05:Lib 有 CS0103、App 參照 Lib,報告資料夾只有 Lib 的報告與清單 |
| `note` 級不擋 | 建議級的違規不出現在命令列建置輸出;要它進建置就把嚴重度調成 warning | https://learn.microsoft.com/visualstudio/code-quality/use-roslyn-analyzers 、https://learn.microsoft.com/dotnet/fundamentals/code-analysis/configuration-options ;實測 2026-12-05:預設專案的報告有 CA1822 `note` |
| 已抑制的結果分開處理 | SARIF 2.1.0 `result.suppressions`;GitLab 報告轉換器略過有 suppressions 的結果、狀態是審核中或被駁回的除外;GitHub 的 dismiss-alerts 動作把有 suppressions 的結果另外處理 | https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html 、https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/26 、https://github.com/advanced-security/dismiss-alerts |
| 編譯器把已抑制的告警照樣寫進報告 | 實測 | 實測 2026-12-05:加 `#pragma warning disable CS0168` 後報告仍有那兩條,帶 `suppressions: [{"kind":"inSource"}]` |
| 轉接指令關掉常駐程序;收程序靠整組強殺 | 實測 | 實測 2026-12-05:建置後 `pgrep` 看到 MSBuild 節點與 VBCSCompiler 留在背景;設計審 r1 資源席實測整組強殺後無殘留 |
| 中斷時先收程序再收樹、第二次訊號不吞 | 代碼審迴圈手冊〈中斷處理照兩段式〉 | `skills/lumos-code-loop/SKILL.md` |
| 暫存路徑含逗號或分號就不跑 | MSBuild 屬性值含分號被拒、`ErrorLog` 路徑的逗號被當選項分隔 | 設計審 r1 邊界席實測(卷證 `governance/review-reports/CSharp檢查閘真的擋/r1-邊界-sonnet.md` Finding 3) |
| 中斷照既有兩段式、不另寫處理器 | 業界做法:第一個訊號溫和收尾、第二個強制結束(Pressly 的 Go CLI 函式庫、Lodestar);本工具已有 `_situation_rule_signals` | https://pressly.github.io/cli/graceful/ 、https://cdn.jsdelivr.net/npm/@chainsafe/lodestar@1.42.0/src/util/process.ts |
| 建到一半被殺的樹要 `remove -f -f` | 實測 | 實測 2026-12-05:設計審 r2 資源席對 `git worktree add` 送 SIGKILL 後登記鎖在「初始化中」,`prune` 與單一 `--force` 都收不掉 |
| 報告檔名裡的專案名要消毒 | 實測 | 實測 2026-12-05:專案名 `A,B 專` 不消毒時編譯器報 CS2046;用屬性函式正則取代後報告與清單正常寫出 |
| 連帶的編譯錯誤也要比 | 整專案建置看得到改動檔造成別檔編不過,只留改動檔會漏 | 設計審 r2 正確性席 Finding 1(卷證 `governance/review-reports/CSharp檢查閘真的擋/r2-正確性-sonnet.md`) |
| 內附工具是舊版要點名(N3) | pre-commit 用設定裡的最低版本欄位讓舊版明講要更新;舊版 lumos 讀不到新檔、做不到,改由新版去看內附副本 | https://pre-commit.com/ 、https://redirect.github.com/espressif/esp-idf/commit/09ba070b7e7a6ec9a7e7fcfcf5f3ef0d95752149 |
| 推送前跑整個建置、同一道也在 CI 跑 | 業界多數建議掛鉤要快、重的檢查放 CI;本工具同一支判定兩處都跑,慢的專案靠時間預算與 RETIRE-IF 收 | https://dev.to/jameson/pre-push-hooks-42g5 、https://blog.codacy.com/pre-commit-vs-ci-quality-gates-when-fast-shipping-moves-the-checks-upstream |
| dotnet 命令沒進整專案宣告要點名 | 既有 detekt 宣告提醒的做法(只看字面、只提醒) | [[Projects/Android的detekt規則說實話_計劃]] |

## 驗收條款

- [S1] [scope:1] 當整專案宣告檔的命令只有 `{LINT_SARIF_DIR}`,`lint-check` 應 判格式健康;缺 `{LINT_SARIF_DIR}`、帶檔案佔位、帶 `{LINT_SARIF_OUT}`、`{LINT_SARIF_DIR}` 單獨包引號時 應 各列一個問題;`.lumos/lint.json` 的命令含 `{LINT_SARIF_DIR}` 時 應 列一個問題;把含 `{LINT_SARIF_DIR}` 的命令交給共用執行入口時 應 回沒跑、不開程序;`--smoke` 遇到整專案命令 應 不執行並印「冒煙不跑」 [test:t_cs_gate_project_decl_validate]
- [S2] [scope:2] 當專案宣告整專案命令、範圍在一支檔加一條新告警並在另一支檔的舊告警上方插一行,新增告警閘 應 擋下且只列那一條新告警,那條命令 應 記在跑過的清單裡;工作目錄內容跟終點不同時結果 應 不變;改名而告警沒變的檔 應 不算新增;起點是空樹時現在那一邊的告警 應 全算新增;跑完 應 沒有殘留的工作樹登記與暫存資料夾;同一個專案改用檔案命令宣告時 應 照舊走快照路徑、不建工作樹 [test:t_cs_gate_project_mode_blocks_new]
- [S3] [scope:3] 當現在那一邊有涵蓋清單,而改到的檔不在現在那一邊的清單裡、或它改動前就存在卻不在改動前那一邊的清單裡,新增告警閘 應 判沒檢查到、在 `uncovered` 列出那支檔與原因,而且它的告警 應 不算新增;用連結編進別的專案的檔出現在清單裡時 應 算有涵蓋;同時另有新增告警時 應 照擋且照列;兩邊都沒有任何涵蓋清單時 應 不做核對;沒檢查到的檔超過 20 支時 `lint-new` 文字輸出 應 只列 20 支再一行「另 N 支」 [test:t_cs_gate_project_coverage]
- [S4] [scope:2] 當總預算在第一邊開跑前就不足保底秒數,整專案命令 應 記 `budget` 並擋下、`detail` 與擋下後的下一步指引 應 提到 `lint_new.budget_sec`;第一邊跑完後剩餘時間不足保底秒數時 應 同樣記 `budget`;命令開跑後逾時 應 記 `env` 且 `detail` 以「整專案命令」開頭並提到 `lint_new.budget_sec`;現在那一邊沒有任何報告、或有一份報告不是合法 JSON 時 應 記 `env`,`detail` 帶紀錄檔最後一行;改動前那一邊沒有報告而現在那一邊也沒有涵蓋清單時 應 記 `env` [test:t_cs_gate_project_budget_and_failures]
- [S5] [scope:2] 當整專案命令還在跑、走推送判定那條路的程序收到 SIGTERM 或 SIGINT,命令的整個程序群組 應 被收掉、工作樹登記與暫存資料夾 應 不殘留、程序 應 以非零離開而且治理帳 應 沒有「出例外放行」的事件;隔離工作樹在建樹那一步被例外打斷時 應 不留下鎖住的登記 [test:t_cs_gate_project_interrupt_cleanup]
- [S6] [scope:4,5] 當報告的結果帶非空 `suppressions`(沒有任何一筆狀態是審核中或被駁回)或 1.0 版的非空 `suppressionStates`,新增告警閘 應 不把它算成新增告警,而這次才出現的那幾條 應 列在 `suppressed_new` 並印一行提醒、不擋;其中一筆狀態是 `rejected` 時 應 照一般告警算;共用執行入口預設 應 不回傳已抑制的結果;整專案命令的報告裡 `note` 級的新結果 應 不算新增,檔案命令的 `note` 級 應 照舊算;回合結束檢查 應 不把已抑制的結果算成新增 [test:t_cs_gate_suppressed_and_levels]
- [S7] [scope:6] 當執行轉接指令,它 應 在指定資料夾寫出含 `ErrorLog` 與 `.covered` 步驟的注入檔,並用〈用詞〉列的參數呼叫 `dotnet build`;注入檔裡報告檔名用的專案名 應 經過消毒;資料夾路徑含逗號或分號時 應 不呼叫 `dotnet` 並回 2;跑完沒有任何報告時 應 回 2、有報告時 應 回 0;沒給 `--project` 時 應 被參數檢查拒絕;整專案命令裡的 `{LUMOS}` 應 換成能執行這支工具的命令 [test:t_cs_gate_dotnet_sarif_bridge]
- [S8] [scope:7] 當 `.lumos/lint.json` 有一條 `dotnet build` 命令而整專案宣告檔沒有那個副檔名,`lint-check` 應 印出點名那一條的 N2 提醒且退出碼照舊,`--json` 的 `advisories` 應 含同一句,健檢 應 多一則;整專案宣告檔有那個副檔名時 應 不印;整專案宣告檔有命令而專案內附的工具內容沒有 `lint-project.json` 字樣時 應 印 N3;沒檢查到的理由與只報不擋那句 應 提到 `.lumos/lint-project.json` [test:t_cs_gate_advisory_and_messages]
- [S9] [scope:8] 當改動行是 `using System.Threading.Tasks;`,風險掃描 應 不出「共享狀態有沒有鎖保護」那一題;改動行是 `global using System.Threading.Tasks;` 時 應 同樣不出;改動行是 `threading.Thread(target=f)` 或 `global counter` 時 應 照出 [test:t_cs_gate_threading_pattern]
- [S10] [scope:9] 當專案只在整專案宣告檔宣告了 `cs`,第 0 層「沒看的檔」的新增告警閘那一格 應 不把 `.cs` 算成沒看 [test:t_cs_gate_unseen_counts_project_decl]
- [S13] [scope:2] 當這次只改甲檔、現在那一邊的報告在沒改到的乙檔多一條 `error` 級結果(兩邊的涵蓋清單都列了乙檔),新增告警閘 應 擋下並列出乙檔那一條;乙檔那條在改動前就有時 應 不算新增;乙檔不在改動前那一邊的涵蓋清單時 應 不比;乙檔多的是 `warning` 級時 應 不算新增;推送判定在有沒檢查到的檔或新增抑制時,判定結果的 `events` 應 各多一筆 [test:t_cs_gate_project_cross_file_errors]
- [S11] [scope:10] 當這次提交合併,csharp-idioms 慣例文件、linter 目錄、代碼審與推送手冊 應 提到整專案宣告檔,csharp-idioms 應 不再教人在 `.lumos/lint.json` 宣告 `-p:ErrorLog` [manual:推送前跑四個 grep:skills/csharp-idioms/SKILL.md 含 lint-project.json、linter精選目錄 含 lint-project.json、代碼審與推送手冊含 uncovered,三者改動前都是 0 筆;skills/csharp-idioms/SKILL.md 的 dotnet build -p:ErrorLog 從 1 筆變 0 筆;另跑 -k t_command_index_complete 是綠的]
- [S12] [scope:2,3,6] 當 LandmarkMember 複本加上 C# 範本宣告、分支在共用專案加一條沒用到變數的告警,`lint-new --diff` 應 擋下並列出那一條,而主線上既有的告警 應 不列 [manual:在 --shared 複本上真跑 dotnet,結果寫成驗證紀錄連回這篇]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 整專案宣告檔 `{"cs": ["build -o {LINT_SARIF_DIR}"]}` | 問題 0 個 | 本計劃範圍 1 |
| S1 | `{"cs": ["build {LINT_FILES} -o {LINT_SARIF_DIR}"]}` | 問題 1 個,`stack` 是 `project:cs` | 本計劃範圍 1 |
| S1 | `{"cs": ["build -o '{LINT_SARIF_DIR}'"]}` | 問題 1 個 | 設計審 r1 邊界席 Finding 3 |
| S1 | `.lumos/lint.json` 寫 `{"cs": ["build -o {LINT_SARIF_DIR} > {LINT_SARIF_OUT}"]}` | 問題 1 個,訊息含 `lint-project.json` | 本計劃範圍 1 |
| S1 | 共用執行入口收到含 `{LINT_SARIF_DIR}` 的命令 | 回 (空清單, 沒跑);測試替身記錄開程序 0 次 | 實測 2026-12-05:字面檔名會被寫進執行目錄 |
| S2 | 兩個專案;起點 `A/Foo.cs` 有一條舊告警;終點在它上方插一行,並在 `B/Bar.cs` 加一條新告警 | 擋下;新增 1 條,檔是 `B/Bar.cs`;`ran` 含那條命令 | 實測 2026-12-05:原做法上方插一行舊告警全變新增;設計審 r1 回滾席 F6 |
| S2 | 同上,工作目錄另有沒提交的第三條告警 | 結果相同(新增 1 條) | 總路線第 1 層「檢查跑在範圍終點」 |
| S2 | `A/Old.cs` 改名成 `A/New.cs`,告警行沒變 | 新增 0 條 | 既有新增告警閘的改名對應 |
| S2 | 起點是空樹,終點兩支檔各一條告警 | 新增 2 條 | 既有空樹起點的處理 |
| S2 | 任一案例跑完 | `git worktree list` 只有一筆;暫存區沒有這次建的 `lumos-lintproj-` 資料夾 | 全域規則:暫存跑完就清 |
| S3 | 三個專案,假建置工具只替前兩個寫報告與清單;終點改第三個專案的 `C/Baz.cs`(沒有新告警) | 狀態 not-checked;`uncovered` 含 `C/Baz.cs`,原因含「現在那一版」 | 實測 2026-12-05:只建一個專案回乾淨 |
| S3 | 改動前那一邊假建置工具不替 `B` 寫報告(模擬上游編不過),現在那一邊都有;終點改 `B/Bar.cs`,它有 3 條兩邊都在的舊告警 | 新增 0 條;`uncovered` 含 `B/Bar.cs`,原因含「改動前那一版」 | 設計審 r1 正確性席 Finding 2、邊界席 Finding 1、整合席 F2;實測 2026-12-05 |
| S3 | `Shared/X.cs` 不在任何專案資料夾下,但出現在專案 `A` 的清單裡 | 不進 `uncovered` | 設計審 r1 邊界席 Finding 7;實測 2026-12-05 清單含連結進來的檔 |
| S3 | 兩個同名專案 `a/Core`、`b/Core`,只有 `b/Core` 有報告與清單;終點改 `a/Core/K.cs` | `uncovered` 含 `a/Core/K.cs` | 設計審 r1 邊界席 Finding 2 |
| S3 | 假建置工具只寫報告、不寫任何清單 | `uncovered` 空;狀態 clean | 涵蓋清單是選配 |
| S3 | 第一列的情況,另在 `A/Foo.cs` 加一條新告警 | 擋下;`uncovered` 照樣含 `C/Baz.cs` | 本計劃範圍 3 |
| S4 | 一條整專案命令,總預算 1 秒、保底 30 秒 | `undone` 一筆 `budget`,`detail` 含 `lint_new.budget_sec`;擋下;假建置工具執行 0 次;擋下後的下一步指引含 `lint_new.budget_sec` | 既有規則:不用必然逾時的值去跑;設計審 r2 整合席 Finding 2、回滾席 F4 |
| S4 | 假建置工具第一邊睡到剩餘時間低於保底秒數才結束 | `undone` 一筆 `budget`;假建置工具只執行 1 次 | 設計審 r1 資源席 Z1 |
| S4 | 假建置工具睡得比預算久 | `undone` 一筆 `env`,`detail` 以「整專案命令」開頭、含 `lint_new.budget_sec` | 設計審 r1 資源席 Z1、整合席 F10 |
| S4 | 假建置工具在標準錯誤印 `RESTORE-FAILED-XYZ` 後不寫報告 | `env`;`detail` 含 `RESTORE-FAILED-XYZ` | 設計審 r1 整合席 F10 |
| S5 | 子程序跑推送判定那一步(`_codeloop_lint_new_step`),假建置工具睡 60 秒並寫下自己的程序編號;對子程序送 SIGTERM | 2 秒內假建置工具的程序不存在;`git worktree list` 一筆;暫存資料夾不在;子程序離開碼不是 0;治理帳沒有新增告警閘「出例外放行」的事件 | 設計審 r1 資源席 Z2、Z3;r2 整合席 Finding 1、資源席 Finding 3 |
| S5 | 把 `subprocess.run` 換成「先真的開 `git worktree add`、再丟 `KeyboardInterrupt`」的替身,進 `_isolated_worktree` | 例外照樣往外丟;之後 `git worktree list` 只有一筆、`.git/worktrees` 底下沒有殘留 | 設計審 r2 資源席 Finding 2(實測鎖住的登記) |
| S6 | 現在那一邊多一條帶 `suppressions: [{"kind": "inSource"}]` 的結果 | 新增 0 條;`suppressed_new` 1 筆;不擋;輸出含「提醒:這次新增 1 條被程式內註記關掉的告警」 | 實測 2026-12-05 的報告形狀;設計審 r1 回滾席 F3、整合席 F3、邊界席 Finding 12 |
| S6 | 同上但 `suppressions: [{"kind": "external", "status": "rejected"}]` | 新增 1 條;`suppressed_new` 空 | GitLab 報告轉換器的判法 |
| S6 | 1.0 版結果帶 `suppressionStates: ["suppressedInSource"]`,交給共用執行入口(預設參數) | 回傳 0 條 | SARIF 1.0 的同義欄位 |
| S6 | 整專案命令,現在那一邊多一條 `level: note` 的結果 | 新增 0 條 | 設計審 r1 正確性席 Finding 1;實測 2026-12-05 |
| S6 | 檔案命令,現在那一邊多一條 `level: note` 的結果 | 新增 1 條 | 既有行為要保住 |
| S6 | 回合結束檢查(`lint-new --worktree`),工作目錄的報告多一條帶 `suppressions` 的結果 | 新增 0 條 | 設計審 r2 正確性席 Finding 3 |
| S7 | PATH 上放一支假 `dotnet`(記下參數);跑 `dotnet-sarif --project App.sln --out-dir <資料夾>` | 假 `dotnet` 收到 `build App.sln`、`-p:CustomAfterMicrosoftCommonTargets=`、`-p:LumosSarifDir=`、`--no-incremental`、`-nodeReuse:false`、`-p:UseSharedCompilation=false`;注入檔含 `ErrorLog`、`StableStringHash`、`.covered` | 實測 2026-12-05 的命令與注入檔 |
| S7 | `--out-dir` 是 `<暫存>/a;b` | 回 2;假 `dotnet` 執行 0 次 | 設計審 r1 邊界席 Finding 3 |
| S7 | 假 `dotnet` 不寫報告 / 寫一份報告 | 回 2 / 回 0 | 本計劃範圍 6;設計審 r2 架構對齊席(離開碼照 dart-sarif) |
| S7 | 讀轉接指令寫出的注入檔 | 含對專案名做正則取代的那一段(`Regex`、`Replace`) | 實測 2026-12-05:專案名含逗號不消毒會 CS2046;設計審 r2 邊界席 Finding 1 |
| S7 | 不帶 `--project` | 參數檢查拒絕、離開碼 2 | 設計審 r2 邊界席 Finding 4 |
| S8 | `.lumos/lint.json` 是 `{"cs": ["cd src && dotnet build App.sln -p:ErrorLog={LINT_SARIF_OUT}"]}`,沒有整專案宣告檔 | 輸出含「[cs 第 1 條] N2」;退出碼 0 | 實測 2026-12-05:`lint-check` 印宣告健康、不提不會擋;設計審 r1 正確性席 Finding 6 |
| S8 | 同上,整專案宣告檔有 `cs` | 不含 N2 | 本計劃範圍 7 |
| S8 | 整專案宣告檔有 `cs`;專案的 `scripts/lumos` 是一支內容只有 `# old` 的檔 | 輸出含「N3」 | 設計審 r2 回滾席 F2 |
| S8 | 同上,但 `scripts/lumos` 內容含 `lint-project.json` | 不含 N3 | 本計劃範圍 7 |
| S9 | 改動行 `using System.Threading.Tasks;` | 沒有「共享狀態有沒有鎖保護」 | 實測 2026-12-05 盤點 |
| S9 | 改動行 `global using System.Threading.Tasks;` | 沒有那一題 | 設計審 r2 整合席 Finding 3 |
| S9 | 改動行 `    global counter`(`.py`) | 有那一題 | 既有行為要保住 |
| S9 | 改動行 `t = threading.Thread(target=f)`(`.py`) | 有那一題 | 既有行為要保住;不用 `threading.Lock()` 是因為樣式另有一段認 `Lock(` |
| S10 | 測試平台宣告 csharp-xunit;只有整專案宣告檔 `{"cs": […]}`;範圍改一支 `.cs` | 沒看提醒行不含「新增告警閘」那一格 | 設計審 r1 整合席 F5 |
| S13 | 兩邊的假建置工具都把 `Lib/Foo.cs`、`Lib/Bar.cs` 寫進涵蓋清單;範圍只改 `Lib/Foo.cs`;現在那一邊的報告在 `Lib/Bar.cs` 多一條 `level: error`、規則 CS1501 | 擋下;新增 1 條,檔是 `Lib/Bar.cs` | 設計審 r2 正確性席 Finding 1 |
| S13 | 同上,但改動前那一邊的報告在 `Lib/Bar.cs` 也有同規則同訊息的那一條 | 新增 0 條 | 本計劃範圍 2 |
| S13 | 第一列,但改動前那一邊的涵蓋清單沒有 `Lib/Bar.cs` | 新增 0 條 | 本計劃範圍 2(改動前沒看過就比不出新增) |
| S13 | 第一列,但那一條是 `level: warning` | 新增 0 條 | 本計劃〈不做〉 |
| S13 | 一次判定同時有 2 支沒檢查到的檔與 1 條新增抑制 | `events` 含 `("uncovered", "2 支")` 與 `("suppressed-new", "1 條")` | 設計審 r2 整合席 Finding 6 |
| S11 | 合併後跑四個 grep | 前三個至少 1 筆、第四個 0 筆 | 本計劃範圍 10;設計審 r1 整合席 F7 |
| S12 | LandmarkMember 複本、加 C# 範本宣告;分支在共用專案的一支檔加 `int unusedProbe;` | `lint-new --diff` 退出碼 1,列出 CS0168 與那支檔;主線既有的告警一條都不列 | 實測 2026-12-05:原宣告下同樣改動回沒檢查到或乾淨 |

## 回退

還原這次提交:整專案宣告檔對舊版工具是不認得的檔,整支忽略——不報格式問題、不在工作目錄亂跑、推送前健檢不受影響。但還原之後,已經加了整專案宣告的消費專案 C# 告警就不進閘了,而且舊版不會出任何訊息;所以還原當下要多做兩步:①通知有整專案宣告的消費專案,若它已把 `.lumos/lint.json` 的 `dotnet build` 那一行刪掉,把那一行補回去(補回去之前 C# 完全沒被檢查);②被強殺留下的殘骸舊版不會清,手動刪系統暫存資料夾裡 `lumos-lintproj-` 開頭的資料夾,並在有跑過的版本庫各跑一次 `git worktree prune`。不用宣告就生效的三處(已抑制不算、`threading` 型樣、四處文字)隨同一個提交還原,還原後已抑制的結果恢復算告警(方向是變嚴)。放行紀錄與治理帳的格式這一層沒改,新舊版互讀無礙。後面幾層若已建在這一層的函式上(`_lint_sarif_claims`、整專案宣告檔),要先還原後面那幾層再還原這一層。測試總檔是錨點檔,實作與還原都要 `lumos anchor approve`。

## 審計修正紀錄

r1(2026-12-05,6 席):52 條/blocking 18/沒過——核心形狀要改:兩邊報告不對稱會誤擋、涵蓋核對比名字會誤判、建議級會誤擋、已抑制變成無痕繞道、中斷時不收程序、新宣告讓舊版工具擋住推送、核心寫死 C# 細節。
席報告在 `governance/review-reports/CSharp檢查閘真的擋/`(r1-*.md),收貨與先查世界在同資料夾的 r1-intake.md。

r2(2026-12-05,6 席):32 條/blocking 12/沒過——形狀站住了,缺的是邊角:中斷會變成放行、取樹被打斷留下鎖住的登記、改動檔造成別檔編不過會漏、專案名含逗號建不起來、`global using` 仍被當成併發、退版後無聲失效沒寫補救、輸出接線沒點名函式。
席報告在同資料夾(r2-*.md),收貨與先查世界在 r2-intake.md。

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

