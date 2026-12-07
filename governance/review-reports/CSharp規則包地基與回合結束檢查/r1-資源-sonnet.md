severity: major

資源與時間席(資源-sonnet)審完,範圍是回合結束鉤子的預算與逾時、大專案掃描、輸出上限、殘留與暫存、50 支改檔的路徑。

白話先講:鉤子逾時或 ast-grep 掛掉時,系統是放行並記一筆失敗,不會誤擋,這點 spec 寫得對。我找到的洞在別處:哪些檔會被算進「這一回合」,以及這些檔沒被檢查時使用者看不看得到。

## Findings

### F1 預設的 `dotnet new` 專案沒有 .gitignore,`obj/`、`bin/` 的建置產物被當成改動檔
severity: major

blocking: 是。照 spec 字面實作(不改 `_stack_changed_ok` 與鉤子),AI 在新建專案的那一回合會漏檢或被誤擋,而 spec 沒有任何一處提醒。

引句:「不改鉤子逾時與三態分類。」

- spec 段落:〈不做〉、〈實務隱患〉的「沒檢查卻以為有檢查」與「誤報」。
- 問題:`obj/`、`bin/`、`*.g.cs`、`Migrations/` 一個字都沒提。
- 實測:我建了一個臨時 git 專案,跑 `dotnet new console` 加 `dotnet build`,沒有 .gitignore。
  - `_lint_wt_pairs` 回了 21 支「改過的檔」,其中 4 支是 `.cs`:`App/obj/Debug/net9.0/App.AssemblyInfo.cs`、`App.GlobalUsings.g.cs`、`.NETCoreApp,Version=v9.0.AssemblyAttributes.cs`,外加 `Program.cs`。
  - 這 21 支全部算進 50 支上限。一個稍大的方案建一次就會超過,整回合變成 deliberate「沒檢查」。
  - 它們也會被送去掃。
  - 讀碼推得的後果:`_lint_new_oversize` 對所有 pairs 判大小。同一回合若有 `.cs` 被改,又有超過 5MB 或 60000 行的建置產物(例如自含發行的 dll),閘會判 blocked「N 支檔太大沒被檢查」。這一條我沒有實跑。
- 佐證:
  - file: `scripts/lumos:70503`(`_stack_changed_ok` 沒有排除 obj、bin、`*.g.cs`、Migrations)。
  - file: `scripts/lumos:84428`(`_CS_GENERATED` 只給第 2 層的選擇點用)。
  - file: `scripts/lumos:46488`(上限在讀內容之前判)。
- 建議:二選一。
  - (a) 在範圍 4 或技能檔明寫「專案要先有 .gitignore 排除 obj、bin」,並補一支測試。
  - (b) 讓 C# 在這條路徑排除產生碼。
- 現在的 spec 兩者都沒有。

### F2 50 支上限算的是所有非跳過副檔名的改動檔,不是 `.cs`
severity: minor

blocking: 否。上限本身是既有行為,錯的是文件與條款的措辭。

引句:「當回合改到超過 50 支 `.cs` 時,結果 應 為 not-checked、類別 deliberate。」

- spec 段落:S9「回合改到超過 50 支 `.cs`」、範圍 5 技能檔「超過 50 支不檢查」、T6(60 支 `.cs`)。
- 實測:3 支 `.cs` 加 50 支 `.ts` 的 git 專案,`_lint_wt_pairs` 回 `('deliberate', '這回合改了太多檔(53 支,超過 50 支),留給推送前閘')`,pairs 為空。
- 只有 `.md`、`.json`、`.csv` 等少數副檔名不計。`.csproj`、`.cshtml`、`.razor`、`.ts`、`.yml`、`.resx` 都計入。
- 後果:前後端同 repo 的 ASP.NET 專案,一回合改 3 支 C# 加 50 支前端檔,C# 整回合沒被檢查。這屬於「沒檢查卻以為有檢查」,但 spec 沒列。
- 佐證:file: `scripts/lumos:46488`,計數發生在語言過濾(`_lint_new_cmd_targets`)之前。
- 建議:S9 與技能文件寫成「這回合改的檔(不分語言)超過 50 支」。
- deliberate 只印 stderr、不記事件(`_unchecked_kind` 回 None)。
  - 佐證:file: `scripts/hooks/claude/stop-lint-hook.py:404`。

### F3 技能檔 `lint.json` 範本沒指定檔案佔位符,逗號路徑會被擋
severity: minor

blocking: 否。

引句:「`lint.json` 的 `cs` 範本(路徑用 `$HOME/harness/lumos-toolchain/…`)」

- spec 段落:範圍 5、S12。
- 問題:範本只說「`cs` 範本」,沒寫用 `{LINT_FILES}` 還是 `{LINT_FILES_CSV}`。
  - S12 只驗白名單放行,驗不到佔位符。
  - Kotlin 的 detekt 範本用 CSV,但 ast-grep 吃空白分隔的多檔參數,不需要 CSV。
- 實測:C# 的建置產物本來就有逗號路徑,例如 `obj/Debug/net9.0/.NETCoreApp,Version=v9.0.AssemblyAttributes.cs`。
- 讀碼:CSV 版會把含逗號或分號的檔記成 separator 類的 oversize,擋下並要求逐檔 waive。
- 佐證:file: `scripts/lumos:47659`(`_lint_sep_path`)、file: `scripts/lumos:48294`(`_lint_new_sep_split` 把這類檔推進 oversize)。
- 建議:範本明寫 `{LINT_FILES}`,S12 加一個斷言。

### F4 RETIRE-IF 的量法分不出「零擋下」和「每回合都沒檢查」
severity: minor

blocking: 否。

引句:「連續 8 週 C# 專案的回合結束檢查零擋下,或 `lumos lint-waive` 放行數多過修正數」

- spec 段落:RETIRE-IF「連續 8 週 C# 專案的回合結束檢查零擋下」與其量法。
- 問題:量法只看治理帳的 stop-lint 擋下筆數。
  - 超過 50 支(deliberate)不記任何事件。
  - ast-grep 逾時、輸出超過 64MB 上限、找不到設定檔,只在鉤子的 `_hookevent` 記 timeout 或 error,不進治理帳。
  - 所以 F1 或 F2 讓 C# 回合長期沒被檢查時,「零擋下」會誤觸發撤除條件,而不是被看出來。
- 建議:量法加一條。同期 `_hookevent` 的 timeout 與 error 筆數必須低,或另記一個「這回合沒檢查」的計數。否則「零擋下」不能當撤除依據。
- 佐證:file: `scripts/hooks/claude/stop-lint-hook.py:404`(`deliberate` 回 None,不記)、file: `scripts/lumos:47629`(`_LINT_SARIF_MAX_BYTES` = 64MB)。

## 風險類逐項(守衛面:逾時、大專案、子程序被殺)

- **逾時判成什麼:無問題。**
  - `HOOK_BUDGET["stop-lint-hook.py"]` 是 30,內層約 21 秒,傳給 lint-new 的是 `inner - 2`,約 19 秒。
  - 逾時時先 SIGTERM、1 秒寬限、再 SIGKILL 整個程序群組。
  - 判成放行,記 `timeout` 事件,stderr 印「這次不檢查」。
  - ast-grep 自己逾時或跑不出結果,會走 env-unavailable(rc 3),鉤子記 error 並放行。
  - spec 〈實務隱患〉的相關描述屬實。「沒檢查卻被當成檢查過」的路徑我沒找到,不會誤擋也不會誤判通過。
- **大專案與超大檔:無(有規模數字)。**
  - 單檔 4.9MB、53623 條 catch 與 `.Result`:ast-grep 1.99 秒,SARIF 79MB。
    - 超過 64MB 讀取上限會落到 env 放行。但那要一個 5MB 單檔有約 8 萬條命中,現實不會有。接閘級也只載空 catch,輸出更小。
  - 4MB 單行區塊註解:0.04 秒。3000 層巢狀 `if`:0.02 秒。
  - `cs-empty-catch` 的 regex 是 Rust regex(線性時間),不會災難性回溯。
  - 最壞情況:50 支、每支約 4.9MB(約 6 萬行)一起掃要 17.3 秒,base 加 head 兩邊約 35 秒,超過約 19 秒的預算,會逾時放行。但上限 50 支、單檔上限 5MB 或 6 萬行,而且超大檔本來就被 `_lint_wt_head_oversize` 攔住。實務上沒有這種 repo,不列為 finding。
  - T5 的 40 支新增 1.8 秒與實測數量級一致。
- **輸出量上限:無問題。**
  - 訊息兩處各截 120 字,`_reason` 最多 10 條、總長 1500 字,放不下就停並留「另 N 條」。
  - SARIF 工作樹模式讀取上限 64MB。
  - 這幾個上限 spec 都寫對了,S20 的 120 字也和程式一致。
- **子程序殘留與暫存:無問題。**
  - `.lumos/lintbase-*` 工作目錄在 `finally` 刪除。
  - SIGTERM 處理器會依登記清單刪暫存 SARIF 與工作目錄。
  - SIGKILL 後的殘骸由開跑前的 `_lint_new_clean_stale` 清,門檻是 `_LINT_NEW_STALE_SEC = 86400`,即超過一天才清。
  - 殘留最多留一天,屬單人使用可接受。pgid 登記檔在逾時後由 `_kill_all` 刪掉。
- **自檢程式掃樣本的成本:無問題。**
  - `check.py` 只掃十幾支小樣本檔,三級各一次,ast-grep 單次啟動約 0.02 秒。
  - 〈實測〉X4 的 `-k csharp_rulepack` 73 過、115 過,規模不會拖慢測試。
- **超過 50 支的 deliberate 路徑:** 見 F2。路徑本身正確,問題是計數範圍與缺少事件,spec 已寫明這是設計。
- **回滾路徑:無問題。** 回退節的「消費專案先刪宣告、工具鏈再刪目錄」順序正確,因為設定檔缺失時 ast-grep rc 6 加空輸出會走 env 放行(已讀碼對上)。

## 圖譜節點(計劃牽連的節點)

- `Systems/回合結束寫法檢查`(家,`stop-lint-hook.py`):不影響。spec 明說鉤子與三態分類不改,逾時與放行的行為我逐段讀過沒被改動。但 F4 的量法缺口與該節點「零事件即綠」的假設有關。
- `Systems/hook逾時預算`、`Issues/hook卸載殘留註冊`、`Systems/lumos-cli-lifecycle`(INVARIANT:re-inject 只覆蓋 sentinel 內)、`Systems/canary-audit`(兩條 INVARIANT):不影響。spec 不動 `merge-claude-settings.py` 與 `HOOK_BUDGET`,也不碰 re-inject 與 canary。
- `Systems/pitfalls-code-loop`、`Systems/test-guard`:不影響。10 條測試防竄改規則照舊不收。F1 提到的 `_stack_changed_ok` 也被風險分級共用,若採 F1 建議 (b) 要留意,但這不是 spec 現在的內容。
- `Systems/kotlin規則包`:只改一行過時描述,不影響合約。

臨時目錄已清:`rm -rf /tmp/lumos-seat-work/CSharp規則包地基與回合結束檢查/資源-sonnet` 照字面路徑跑完,只刪我這一層,上層和別席的 `回滾-sonnet` 還在。

總結:最嚴重是 major,blocking 共 1 條(F1)。其餘 3 條是 minor,不擋。
