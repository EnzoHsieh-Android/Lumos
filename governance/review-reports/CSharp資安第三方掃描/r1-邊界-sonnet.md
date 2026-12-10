severity: major

邊界席 r1:我在臨時目錄自建小專案,照技能檔的指令實跑。osv-scanner 2.5.1、gitleaks 8.30.1、dotnet 9.0.117 都在本機。得到 6 條 finding,其中 5 條 major。每條都是「文件教的做法在某種專案形狀上安靜地少掃、輸出卻是乾淨」。

## 圖譜鏡頭

- [[Systems/資安威脅類別表]]:這份設計只改文件,不改類別表,所以不影響它宣稱的行為。但下面 F1、F4、F5 會讓「供應鏈」「秘密管理」的證據或人工替代路在文件教的做法下少掃卻被當成乾淨。
- [[Systems/csharp規則包]]:家節點要補的 WHY 與 PITFALL 沒動到它宣稱的合約。F1 到 F3 屬於該補進 PITFALL 的內容。

## Findings

### F1 相依掃描:多專案方案只掃到一個鎖檔,鎖檔過期也掃得乾淨
severity: major
blocking: 是。照字面實作,多專案方案或鎖檔過期時會登記出「乾淨」的相依掃描證據。
- spec 段落:〈範圍 2〉、技能檔〈相依套件弱點掃描當資安證據〉。
- 引句:「一定要有鎖檔才掃」
- 問題一,多專案方案:每個專案各有一支 `packages.lock.json`。文件的兩道指令都寫死 `-L packages.lock.json`,只對單一專案的根目錄成立。
  - 我建了方案 S.sln,下有 Api 與 Worker 兩個專案。在方案根目錄照文件跑,結果是找不到檔案,結束碼 127,這一種會被看見。
  - 使用者改成 `-L Api/packages.lock.json` 就能跑,結果是「found 2 packages … No issues found」,結束碼 0。
  - 但 Worker 帶有 `System.Text.Encodings.Web 4.7.0`(GHSA-ghhp-997w-qr28,嚴重)。要寫成 `-L Api/… -L Worker/…` 兩個都給,才報出這一則。
  - 覆蓋證明只數「有幾個套件」。只掃一支鎖檔時套件數大於 0,閘擋不住。文件沒教要逐專案各給一個 `-L`,也沒教怎麼列舉所有鎖檔。
- 問題二,鎖檔過期:文件教 OSV 直接讀已提交的鎖檔,沒說掃之前要確認鎖檔跟專案檔一致。
  - 我把 `Newtonsoft.Json` 從 13.0.3 改成 12.0.3(GHSA-5crp-9r3c-p9vr,高風險),只改專案檔、不還原。
  - 這時 `osv-scanner -L Api/packages.lock.json` 輸出 `No issues found`,結束碼 0。
  - 還原後同一指令才報出那一則。
  - `dotnet restore --locked-mode` 在這種情況下會以 NU1004 失敗,可以當前置檢查。
  - 文件在套件稽核段自己寫了「只改專案檔的推送,閘不跑建置」,正好是這種過期鎖檔會被提交的情境。
- 建議:相依掃描段加兩句。多專案要列舉每支 `packages.lock.json` 各給一個 `-L`,列舉到幾支要寫進證據的環境說明。掃之前先跑 `dotnet restore --locked-mode`(或比對鎖檔與專案檔),失敗就算沒檢查。
- 佐證:file: `skills/csharp-idioms/SKILL.md:245-272`,還有上面的實跑輸出。

### F2 套件稽核:專案層級的 `Directory.Build.props` 會蓋掉根目錄那份,全部模式整個失效
severity: major
blocking: 是。照文件「在 `Directory.Build.props` 開全部模式」做,在常見的 `src/` 子層結構下不生效,而且看不出來。
- spec 段落:〈範圍 1〉、技能檔〈套件弱點稽核〉第一個條列。
- 問題:文件只寫「在 `Directory.Build.props` 開全部模式」,沒寫放哪一層,也沒寫就近原則。MSBuild 只載入由專案往上找到的第一個 `Directory.Build.props`,不會自動串到上一層。
- 實跑:
  - 目錄結構是根目錄 `Directory.Build.props`(含 `<NuGetAuditMode>all</NuGetAuditMode>`)加 `src/Directory.Build.props`(只有 `LangVersion`),專案是 `src/Api`,引用 EF Core 6.0.0。
  - 還原後 NU19xx 警告 0 條。
  - 拿掉 `src/Directory.Build.props` 後還原,出現 1 條 NU1903。
  - 沒有任何錯誤或警告提示設定被蓋掉。
- 結果:專案以為開了全部模式,實際間接相依的公告全沒報,等於回到文件自己說的「預設有洞」的狀態。
- 建議:文件加一句,專案若已有較近層的 `Directory.Build.props`,要在那一層再 `<Import Project="$([MSBuild]::GetPathOfFileAbove('Directory.Build.props', '$(MSBuildThisFileDirectory)../'))" />`,或把設定放在最近那一層。再加一道自查:還原後用 `dotnet msbuild -getProperty:NuGetAuditMode` 確認值是 `all`。
- 佐證:file: `skills/csharp-idioms/SKILL.md:197-206`,還有上面的實跑輸出。

### F3 套件稽核:「只提醒、結束碼 0」在 `TreatWarningsAsErrors` 專案上不成立
severity: major
blocking: 是。文件說「這樣設是只提醒、不擋」,在 `TreatWarningsAsErrors=true` 的專案上是錯的。使用者裁定是「只提醒」,照做會違反裁定。
- spec 段落:〈範圍 1〉、技能檔〈套件弱點稽核〉。
- 引句:「還原照樣成功、結束碼 0,只多一條警告。」
- 問題:實測在 `Directory.Build.props` 同時有 `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>` 時,`dotnet restore` 輸出 `error NU1904: Warning As Error: Package 'System.Text.Encodings.Web' 4.7.0 …` 與 `Failed to restore`。
- 後果:這比文件說的「選用才擋」嚴重。該專案開了全部模式後,任何間接相依新公告都會讓全部建置失敗,而且連編譯器分析器的告警那一次也看不到。
- 計劃附錄第 5 句承認 `TreatWarningsAsErrors` 還沒測。但技能檔的斷言是無條件的,不是 ⚠。
- 建議:在「這樣設是只提醒」那一條補前提。專案開了 `TreatWarningsAsErrors` 時要同時寫 `<WarningsNotAsErrors>NU1901;NU1902;NU1903;NU1904</WarningsNotAsErrors>`,才維持只提醒。
- 佐證:file: `skills/csharp-idioms/SKILL.md:204-206`,還有上面的實跑輸出。
- ⚠ 我沒有實測 `WarningsNotAsErrors` 能不能把這四個代號救回來。

### F4 秘密掃描:範圍寫法教不出「第一個提交」,照樣掃得到 1 筆提交、結束碼 0
severity: major
blocking: 是。文件的「`commits scanned` 不是 0」自檢攔不到這一種。
- spec 段落:〈範圍 4〉、技能檔〈秘密掃描〉。
- 引句:「gitleaks git --log-opts="<起點提交>..<終點提交>"」
- 問題:`A..B` 不含 A 本身。只有一個提交的 repo、淺層 clone,或第一次要掃整段歷史時,文件沒給寫法。使用者最自然的寫法是 `$(git rev-list --max-parents=0 HEAD)..HEAD`,也就是根提交到頭。
- 實跑:
  - 秘密放在根提交,repo 兩個提交,用上面的寫法。輸出是 `1 commits scanned … no leaks found`,結束碼 0。
  - 不帶 `--log-opts` 掃全史,結束碼 7。
  - 文件的檢查點「看 `commits scanned` 不是 0」會通過,因為是 1。
  - 根提交的檔案內容完全沒被掃。
- 淺層 clone 的情況:`--depth 1` 時 `HEAD~1` 不存在,`rev-parse` 自檢會擋住,這一半文件有處理。
- 但淺層 clone 沒有補救指令,例如 `git fetch --unshallow`。CI 預設的淺層 checkout 下,文件的指令跑不起來,又沒教怎麼辦。
- 建議:文件補兩種寫法。第一次掃全史不帶 `--log-opts`,或寫成只含終點的 `--log-opts="<終點>"`。增量掃描用 `A..B`,並明寫 A 本身不掃。再補一句,淺層 clone 要先 `git fetch --unshallow`,不然這一項算沒檢查。「commits scanned」自檢要改成「應等於 `git rev-list --count <範圍>`」。
- 佐證:file: `skills/csharp-idioms/SKILL.md:274-293`,還有上面的實跑輸出。

### F5 秘密掃描:repo 裡的 `.gitleaks.toml` 會被自動載入,放行整個路徑也是「掃了 N 筆、無洩漏」
severity: major
blocking: 是。專案本來就有設定檔時,文件的指令掃得「乾淨」但實際有放行。
- spec 段落:〈範圍 4〉、技能檔〈秘密掃描〉。
- 引句:「放行用指紋,不用整檔排除。」
- 問題:文件勸人用指紋放行,但沒說工具會自動讀 repo 根的 `.gitleaks.toml`。指令沒帶 `--config`。
- 實跑:
  - repo 根放 `.gitleaks.toml`,內容是 `[allowlist] paths = ['''appsettings.*''']`。
  - 我提交了含假權杖的 `appsettings.json`,不是 `appsettings.Development.json`,再提交設定檔,然後掃全史。
  - 輸出是 `3 commits scanned … no leaks found`,結束碼 0。
  - 拿掉設定檔後同一份歷史是結束碼 7。
- 後果:C# 專案最常見的洩漏位置就是 `appsettings*.json`。接入的專案若已有放行設定,文件的流程會把它當成乾淨,而且「掃了 0 筆」的警示在這裡不會觸發。
- 建議:指令加 `--config <工具鏈給的最小設定檔>` 或加 `--no-banner` 之外的明確旗標,並寫明「專案自己的 `.gitleaks.toml` 放行規則要人看過」。至少要提醒「有設定檔就算沒檢查,直到人看過它」。
- 佐證:file: `skills/csharp-idioms/SKILL.md:276-293`,還有上面的實跑輸出。

### F6 範本 T2:OWN04 在列表有分頁且有種子資料時,漏掉「列表不分擁有者」也會綠
severity: minor
blocking: 否。範本文字已承認 OWN04 只靠內容字串判斷,這一條是補上一個具體失效形狀。使用者會自己判斷要不要補,不會因此做出壞系統。
- spec 段落:〈範圍 6〉、範本 T2 的 OWN04,以及「沒試過的」那一段。
- 問題:OWN04 用 `GET /notes` 只讀第一頁。專案形狀是列表有分頁(預設 N 筆)、依編號遞增、資料庫有 ≥N 筆種子資料。甲剛建的那一筆落在第二頁,乙第一頁讀不到。
- 實跑:
  - 我造了一個故意不做擁有者過濾的列表端點,先塞 5 筆種子資料,每頁 5 筆。
  - 範本的 OWN04 通過。
  - 把每頁改成 50 筆,同一支測試失敗。
- 範本「沒試過的」只提了「回應不含那個欄位」,沒提分頁。
- 建議:「沒試過的」那段加分頁一句。使用前提補一條,若列表有分頁,OWN04 要走到包含甲那一筆的那一頁,或請求時帶最大的每頁筆數。
- 佐證:file: `skills/csharp-idioms/test-templates.md:149-220`,還有上面的實跑輸出。

## 沒列的項目與原因

- **多目標框架(net8.0;net9.0)與中央套件管理(`Directory.Packages.props`)**:實跑 OSV 讀鎖檔都正常。多目標的鎖檔有兩個 TFM 區段,各自的套件都列出,漏洞版本都抓到。中央套件管理的鎖檔裡間接相依的 `type` 是 `Transitive`,OSV 也掃到。這兩種不列。
- **無操作的還原是否還會報警告**:實測第二次還原仍印 NU1904,不列。
- **NUnit、MSTest**:文件已明講只對 xUnit 成立,不列。
- **xUnit 3 與 Microsoft.Testing.Platform**:本機只有 dotnet 9,沒有實跑,不列。⚠ 在 .NET 10 SDK 啟用 MTP 模式時,文件的 `--logger "junit;…"` 與 `--filter "FullyQualifiedName~…"` 是否仍能用沒驗證,這是一個值得實跑的方向。
- **T2 在專案自訂驗證處理器下不生效**:端點若指定了其他驗證方案,假身分不會被叫到。這會讓 OWN00「甲讀自己的資料要 200」紅燈,不是安靜少掃,所以不列。
- **CodeQL 的最小 API、多專案、net8 與 net10 混用**:不建置模式只抽原始碼,不受建置形狀影響。我沒實跑,不列。

## 實務隱患(逐類)

- **守衛面**:F1、F2、F4、F5 命中。邊界形狀的專案照文件做,掃描安靜地少掃,結果卻被當成乾淨的證據。
- **回滾路徑**:F3 命中。選用寫法本來就有回滾說明,但預設寫法在 `TreatWarningsAsErrors` 專案上也會擋,沒有提示。
- **併發、效能、資源釋放**:無。本計劃只改文件與範本,我跑的實驗也沒碰到。

## 總結

最嚴重是 major,共 6 條 finding,其中 blocking 是 5 條(F1、F2、F3、F4、F5)。實驗全在臨時目錄做,結束後已用字面路徑刪除我自己那一層。
