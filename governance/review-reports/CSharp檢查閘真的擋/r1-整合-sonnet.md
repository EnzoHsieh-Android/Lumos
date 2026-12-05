severity: major

## 逐節

- 白話、為什麼、實測、用詞:已讀,無 finding。
- 範圍 1(宣告驗證與共用入口)、範圍 2(新增告警閘跑整專案命令)、範圍 3(涵蓋核對)、範圍 4(宣告提醒)、範圍 5(已抑制)、範圍 6(測試路徑與併發型樣)、範圍 7(文件同步)、不做、實務隱患、回退、驗收條款與預期值表:各有 finding,見下。
- 依據來源表:已讀,無 finding。

## Findings

**F1 推送前與 `lint-new` 現有的擋下和提醒文字仍然叫人加 `{LINT_FILES}`,正是計劃自己說的陷阱**

severity: major

blocking: 是。不改,C# 使用者在最常看到的畫面會被導回「硬塞佔位,只編到一個專案就回報乾淨」。

引句:「宣告檢查(`lint-check`)與健檢點名哪一條命令推送時不會擋。」

計劃只讓 `lint-check` 與健檢多講 N2。使用者在推送時、以及跑 `lint-new` 時看到的下列文字,計劃都沒提:
- file: `scripts/lumos:47052`。`_lint_new_classify` 的 not-checked 理由寫「宣告的 N 條檢查命令都沒有檔案佔位({LINT_FILES} 或 {LINT_FILES_CSV}),一條都沒跑」。只宣告舊式 `dotnet build` 的 C# 專案,推送時看到的就是這句。
- file: `scripts/lumos:44864`。`_lint_new_cli_unchecked` 同樣只指向兩種檔案佔位。
- file: `scripts/lumos:87982`。`_cl_say_lint_ok` 的「沒有檔案清單佔位、只報不擋」同樣沒提 `{LINT_SARIF_DIR}`。
- file: `scripts/lumos:4233`。健檢「宣告檔格式健康」的 ok 行寫「不含的只記錄、不擋」。C# 範本命令沒有檔案佔位卻會被真跑,這行會變成錯話。
- file: `scripts/lumos:44158`。`_lintcheck_validate` 的訊息寫「缺 {LINT_SARIF_OUT} 佔位符」。放寬成二選一之後,措辭要跟著改,計劃沒講。

撞牆步驟:消費專案宣告了舊式 `dotnet build`,推送後看到「都沒有檔案佔位」,照字面加上 `{LINT_FILES}`。結果回到實測所列的「只編到一個專案就回報乾淨」。

**F2 改動前那一邊只要有專案沒建起來,下游專案會被誤算成整批新增告警**

severity: major

blocking: 是。字面實作會在「修好一個編不過的主線」這類推送上誤擋。

引句:「命令的離開碼不看(有編譯錯誤時照樣有報告)。」

計劃的處理:
- 範圍 2 的失敗清單只有「資料夾裡沒有任何 `*.sarif`」才算環境類。
- 範圍 3 的涵蓋核對只比「現在那一邊」。
- 改動前那棵樹還換上現在版規則設定檔。

沒處理的情況:
- 改動前版本在某個專案編不過,例如主線壞了、這次推送是修復;或新規則把嚴重度設成 error。
- MSBuild 會跳過依賴它的下游專案(⚠ 我沒有實跑,依 MSBuild 的專案相依行為判斷)。
- 結果是改動前那邊少了下游專案的報告,現在那邊有。下游專案的所有既有告警比出來全是新增,推送被擋。
- 計劃只處理了「改動前那邊一份報告都沒有」,沒處理「只缺一部分專案」。

建議補一道:改動前那邊缺少的專案報告,若現在那邊有,就整個專案記成環境類或涵蓋不足,不當新增告警。

**F3 已抑制的告警一律不算,`#pragma warning disable` 變成不留紀錄的免費繞過**

severity: major

blocking: 是。這是守衛面變弱,而且沒有任何回頭條件或補償。

引句:「原本算進去的已抑制告警不再出現在風險掃描與新增告警裡——方向是少報,不會多擋。」

- 目前放行的逃生門有留痕:file: `scripts/lumos:45874` 的 `cmd_lint_waive` 要終端確認,寫入 origin,記治理帳。file: `scripts/lumos:87972` 附近另有「AI 放行還沒人看過」的提醒。
- 新做法下,在新增告警上方加一行 `#pragma warning disable CS0168`,報告帶 `suppressions: inSource`,被略過,推送乾淨通過。這些痕跡全都沒有。
- 計劃自己的實測也證實報告帶 `suppressions`。
- 作弊比對只看 Kotlin 與 Java:file: `scripts/lumos:86741`。`scripts/lumos` 裡也找不到任何 `pragma` 或 `SuppressMessage` 的偵測。
- 「不偵測這次新增了抑制註記」被推給總路線第 3、4 層,但計劃沒有任何 `REVISIT:`。現有兩條 REVISIT 只涵蓋 `note` 級與帳的分布,違反鐵則 4「承認風險要附回頭看的條件」。
- 最低限度的補救:解析時數出被略過的條數,至少在 `lint-new` 輸出與放行小結印一行「N 條已抑制不算」,並補一條綁事件的 REVISIT。

**F4 `uncovered` 只規劃在 `lint-new` 文字輸出,推送路徑的讀者和 JSON 沒接**

severity: minor

blocking: 否。資訊不會丟,只是少了細節。

引句:「有要擋的東西時照擋,`uncovered` 照樣列。」

- 推送時的擋下訊息 `_cl_say_lint_block`(file: `scripts/lumos:87887`)與 `_lint_new_block_bits`(file: `scripts/lumos:47006`)不會列 `uncovered`。
- 放行小結 `_cl_say_lint_ok`(file: `scripts/lumos:87972`)對 not-checked 只印「跑了 N 條檢查命令…★這次改動沒有被檢查★」,既不列檔也不印 reason。同一行還寫「跑了 1 條」又說沒檢查,讀起來自相矛盾。
- 若實作者另加列檔的行,必須以「提醒」開頭。file: `scripts/hooks/pre-push:36` 的 `_cl_ok_forward_re` 在放行路徑只轉印含「提醒」等字的行,否則整行被吞。
- `lint-new --diff --json` 走 `_lint_new_wt_json`(file: `scripts/lumos:45587`)。它只輸出固定鍵,沒有 `uncovered`。
- 計劃新增的 not-checked 出口若不寫 `unchecked_kind`,JSON 會落成 `failed`。file: `scripts/lumos:45080` 的註解明文要求每個 not-checked 出口自己寫種類。計劃沒提。
- `_lint_new_cli_unchecked`(file: `scripts/lumos:44853`)沒有 `uncovered` 的列印段,計劃只說「逐行列出」,沒指定放在哪。

**F5 「沒看的檔」那一格仍以副檔名層級判定,跟新的檔級 `uncovered` 並存卻互相矛盾**

severity: minor

blocking: 否。

引句:「找不到專案檔、或那個專案沒有報告:記進判定結果的新欄位 `uncovered`(每筆:檔、原因)。」

- file: `scripts/lumos:86745` 的 `_unseen_lint_seen` 把「宣告了命令的副檔名」整批當成 lint 看過。
- file: `scripts/lumos:86774` 在放行時據此算「沒看的檔」。
- C# 專案宣告了範本命令後,`tools/gen.cs` 被 `uncovered` 判為沒檢查,卻不會出現在「沒被看過的檔」清單。同樣的問題也存在於只宣告舊式 `dotnet build` 的專案。
- 計劃沒說兩套誠實機制以誰為準,也沒列這個讀者。

**F6 冒煙跳過整專案命令後仍印「冒煙通過」**

severity: minor

blocking: 否。

引句:「`lint-check --smoke` 不跑整專案命令(冒煙在工作目錄跑)」

- file: `scripts/lumos:45657` 附近,無問題時印「✓ lint-check: …宣告健康(冒煙通過)」。
- 只宣告了範本命令的 C# 專案,冒煙一條都沒跑,仍會印這行綠勾。
- 跳過那行說明也只在跳過時印,沒與「冒煙通過」那句合併。

**F7 文件同步清單漏掉會互相矛盾的舊指引**

severity: minor

blocking: 否。

引句:「csharp-idioms 慣例文件新增〈檢查閘接法〉:C# 範本命令、每個參數為什麼要、測試檔預設不掃與 `include_test_paths` 的開法、時間預算怎麼調。」

- file: `skills/csharp-idioms/SKILL.md:119` 現在仍教人宣告 `dotnet build -p:ErrorLog=...`,並說 `pitfalls --diff` 會自動吃進審查 manifest。這正是 N2 要點名的形狀。
- 計劃只說「新增」一節,沒要求改掉或刪掉那一行。S7 的 grep 驗收只驗新字樣出現,驗不到舊指引被移除。
- file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:79` 與 `:96` 有「沒東西可編」的舊敘述,計劃只說「C# 那列改成現況」,第 96 行的段落沒點名。
- 指令速查 file: `skills/lumos-project-notes/commands/04-自檢與健康.md:18`(`lint-check` 那列)沒進清單,N1、N2 和冒煙跳過都會讓它的描述過時。
- file: `skills/lumos-project-notes/reference.md:85` 寫 Roslyn「直接接」,也沒進清單。

**F8 N1 會對本工具自己文件推薦的宣告永遠點名**

severity: minor

blocking: 否。

引句:「N1=命令沒有檔案佔位、也不是整專案命令,推送前只記錄不擋;」

- file: `skills/python-idioms/SKILL.md:214` 與 `:216` 的 bandit、ruff 範本,file: `skills/java-idioms/SKILL.md:231` 的 spotbugs 範本,以及 `lumos sqlfluff-sarif` 與 `lumos stylelint-sarif` 的用法說明(file: `scripts/lumos:69795`、`:69829`),都沒有檔案佔位。
- 照這些文件接好的專案,每次 `lumos doctor` 與 `lumos lint-check` 都會多一則 N1。N1 只有「代號:一句」,計劃沒規定修法。
- 另外,C# 與 Android 以外的使用者拿到這則提醒,不一定有「改用整專案命令」可做。

**F9 REVISIT 與 RETIRE-IF 的度量用的治理帳資料並不存在**

severity: minor

blocking: 否。

引句:「查治理帳裡 C# 專案整專案命令的結果分布(乾淨、擋下、自動放行各幾次);自動放行過半就照 RETIRE-IF 改到 CI。」

- 乾淨的結果不寫帳。
- 自動放行的帳(`_gate_failopen`)原因是通用句。file: `scripts/lumos:47035` 是「N 條命令跑不出可解析的結果」,分不出是整專案命令還是檔案命令,也分不出是不是 C#。
- 計劃沒有新增事件種類或標記。「連續兩個月都自動放行」這個撤除條件無法從現有帳算出。

**F10 整專案命令失敗時沒有任何診斷資訊**

severity: minor

blocking: 否。

引句:「任何一邊建不出工作樹、開不了程序、開跑後逾時、資料夾裡沒有任何 `*.sarif`、有一支解析不了:這條命令記成 `env`」

- file: `scripts/lumos:46200` 的 `_lint_spawn` 在 shell 模式把標準輸出與標準錯誤都丟到 DEVNULL。
- 五種原因全記成同一個 `env`,`detail` 是通用句「這條命令跑不出可解析的結果(工具沒裝/逾時/拉不到規則)」。
- `dotnet restore` 失敗、`global.json` 指定的 SDK 不存在這類最常見的失敗,使用者得到的只有一句「工具沒裝」,而且會被自動放行。
- 計劃沒有要求把建置輸出尾端或 `_isolated_worktree` 的 `wt.err` 放進 `detail`。

**F11 把宣告換成範本命令後,風險掃描會失去原本拿得到的 C# 告警**

severity: minor

blocking: 否。

引句:「風險掃描(`pitfalls --diff` 不帶 `--no-lint` 時)不跑整專案命令:它在工作目錄跑,不取出兩版。」

- 舊宣告 `dotnet build -p:ErrorLog={LINT_SARIF_OUT}` 沒有檔案佔位,`scripts/lumos:69599` 目前會在工作目錄真跑它,並把告警帶進審查材料。
- 遷移到範本命令後,範圍 1 讓 `_lint_run_and_parse` 回「沒跑」,那些告警在審查材料中消失,只剩 `lint_skipped`。
- 這是遷移的退步,計劃沒有說明或給出取捨理由。

**F12 規則設定檔另立一份清單,跟既有設定檔清單分家**

severity: minor

blocking: 否。

引句:「**規則設定檔**:檔名是 `.editorconfig`、`.globalconfig` 或副檔名是 `.ruleset` 的檔。」

- file: `scripts/lumos:46723` 的 `_LINT_CONFIG_GLOBS` 是既有的「設定檔取現在版」清單,不含 `.editorconfig`、`.globalconfig`、`.ruleset`。
- 計劃沒說是擴充這份清單,還是新增第二份。第二份清單日後容易漂移。

## 實務隱患逐類

- 併發:無。兩個會談各自建暫存資料夾與工作樹,`-nodeReuse:false` 關掉常駐程序。`git worktree add` 對同一個版本庫的登記是既有行為。
- 效能:計劃已承認每次推送多兩次完整建置,並用 `budget` 與 `env` 處理;我沒有新增隱患。
- 資源釋放:收尾由 `_isolated_worktree` 負責,已讀無隱患。
- 回滾路徑:還原提交會讓舊版把帶 `{LINT_SARIF_DIR}` 的命令判成格式問題,推送前閘不跑它。我讀 `_lint_new_run_cmds`(file: `scripts/lumos:47305`)確認舊版是歸入 `report_only`,計劃的說法屬實。
- 守衛面(新舊版工具混用、舊宣告、舊帳):
  - 舊版讀新宣告只報格式問題。
  - 舊宣告在新版行為不變。
  - 但新舊並存時,新版把「已抑制」整批略過會改掉舊帳的比對基準,即 F3。
  - 舊帳(`lint-waivers.json` 的指紋)與新路徑的指紋形狀相同,沿用不受影響。
- 資安:新增隱患是「閘會執行被推送那棵樹的建置腳本」。依本專案單人自用的威脅模型,我判為放行,不列 finding。

## 計劃牽連的節點

- `Systems/pitfalls-code-loop`:會被 F4、F5 影響到推送路徑的輸出,其餘不破壞。
- `Systems/pitfalls-lint-adapter`:不破壞既有合約。已抑制不算屬於行為改變,見 F3。
- `Systems/lint-declaration-health`:放寬佔位驗證與新增 N1、N2 不破壞合約,但摘要文字要同步改,見 F1、F8。
- `Systems/linter精選目錄`:不破壞合約,但文字更新範圍要含第 79、96 行,見 F7。

最嚴重為 major,共 3 條 blocking(F1、F2、F3)。
