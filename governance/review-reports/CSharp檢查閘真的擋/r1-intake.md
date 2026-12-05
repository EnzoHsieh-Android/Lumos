# r1 收貨紀錄(CSharp檢查閘真的擋)

preflight-4: ran

## 前掃(派工前,便宜代理照固定清單掃四項)

- 未定義的詞:快照、指紋、環境類、冒煙、規則檢查(原稿寫成規則索引)、放行 → 補進〈用詞〉。直接修真檔,不算發現。
- 壞引用:無。
- 範圍自相矛盾 1 條:預算不足到底擋還是自動放行。
  - 修改前:範圍 2「時間預算、保底秒數、記進跑了或沒跑到的規則跟檔案命令相同」,而〈實務隱患〉寫「整專案命令失敗一律是環境類,不會變成擋下」。
  - 修改後:範圍 2 與〈實務隱患〉都寫明「開跑前剩餘時間不足保底秒數記 budget(擋),開跑後逾時記 env(自動放行)」;預期值表 S2 補一列。
- 機械宣稱驗語意 3 條:
  - A `_LINT_SARIF_MAX_BYTES` 不是推送前閘的既有上限(只管回合結束檢查;推送前閘刻意不套,套了大型專案超限就自動放行)。
    - 修改前:範圍 2「超過大小上限(_LINT_SARIF_MAX_BYTES)記成環境類」;〈實務隱患〉「每支報告套既有的 64 MB 上限」。
    - 修改後:整專案命令的報告不套上限、整份解析;〈實務隱患〉寫明記憶體代價。
  - B `_lint_gate_covers` 的呼叫端並非都以有檔案佔位為前提;`_lint_new_run_cmds` 開頭就把無檔案佔位的命令降級。
    - 修改前:範圍 1「它的呼叫端都以有檔案佔位為前提」;範圍 2 沒寫判斷順序。
    - 修改後:範圍 1 改成「它只回答有沒有檔案佔位」;範圍 2 寫明整專案命令的判斷排在降級那一步之前。
  - C `threading.Lock()` 會先被樣式的 `\bLock\s*\(` 那一段命中,驗不到 `threading.` 那一段。
    - 修改前:S6 與預期值表用 `threading.Lock()`。
    - 修改後:改用 `threading.Thread(target=f)`。
- 沒有動到核心裁定(兩版整棵取出、涵蓋核對只提醒、已抑制不算),不升級成正式發現。

## 六席收貨

六席報告都過了格式正規化、引句錨定(邊界與資源併發兩席原稿沒有引句行,請原席補引句重交,存的是重交版)與材料涵蓋檢查。共 52 條,其中 major 18 條。編號:正確性 c1–c6、邊界 b1–b12、整合 i1–i12、資源併發 z1–z9、回滾 r1–r6、架構對齊 a1–a7(順序照各席報告)。

依根因分組與去向(折=已改進計劃;放行=不改、附理由):

| 組 | 根因 | 發現 | 去向 |
|---|---|---|---|
| G1 | 兩邊報告不對稱(上游編不過、起點沒有方案檔)會把既有告警算成新增 | c2 b1 i2 | 折:以檔為單位核對兩邊有沒有被看過(範圍 3) |
| G2 | 涵蓋核對比專案名字太粗 | c4 b2 b7 | 折:改用命令交的涵蓋清單(實際編譯的檔) |
| G3 | 建議級(note)照算會誤擋 | c1 | 折:整專案命令不收 note/none(範圍 5) |
| G4 | 測試路徑與有家判法只看資料夾名 | c3 b9 r4 | 折:整段移出這一層,延到第 3 層看專案檔內容 |
| G5 | 已抑制不算=不留痕繞道 | b12 i3 r3 | 折:另列 `suppressed_new` 提醒並加 REVISIT |
| G6 | 兩邊沒分預算 | z1 | 折:每一邊開跑前各判一次保底 |
| G7 | 中斷時不收程序、不收樹 | z2 z3 z4 z5 z7 z9 | 折:try/finally 整組殺、訊號轉例外、stdin 接空裝置、兩邊依序 |
| G8 | 新宣告寫進舊檔,舊版工具會擋推送或在工作目錄亂跑 | b4 r1 r2 | 折:另開 `.lumos/lint-project.json`、`{LUMOS}`;舊版忽略新檔這件事寫進〈不做〉 |
| G9 | 既有文字仍只叫人加檔案佔位 | i1 i6 a6 | 折:四處文字與冒煙收尾句(範圍 1、7) |
| G10 | `uncovered` 沒接到推送輸出、JSON、`ran` | i4 r6 a5 | 折(範圍 2、3) |
| G11 | 第 0 層沒看的檔那一格跟新宣告矛盾 | i5 | 折(範圍 9) |
| G12 | 核心寫死 C# 細節、規則設定檔另立名單 | a1 a2 i12 | 折:細節搬到轉接指令;換規則設定檔整個拿掉 |
| G13 | 資料流與簽名沒寫清楚 | c5 b6 b10 z6 z8 a3 a4 | 折:`ctx` 帶什麼、用 `head_files` 的鍵、逐份過濾、沿用 `_lint_spawn` 與既有替換做法 |
| G14 | 提醒會誤點名、判法沒定義 | c6 i8 | 折:砍掉 N1,N2 用正則 |
| G15 | 度量量不到、失敗沒診斷 | i9 i10 r5 | 折:`detail` 帶「整專案命令」字樣與紀錄檔最後一行 |
| G16 | 文件與落點 | i7 i11 a7 b3 b8 | 折:文件清單補四處、可留舊宣告給風險掃描、怎麼跑落 pitfalls-lint-adapter、路徑含逗號分號回 2;b8(檔案清單要用 NUL 分隔)所指的那段「自己列現在版檔案清單」隨涵蓋清單改法整段拿掉 |
| — | 命令列注入會蓋掉專案自己的同名設定 | b5 | 放行:實測屬實,但會自己掛這個擴充點的專案少見,改成串接要讀專案設定、複雜度不值;寫進〈不做〉與慣例文件 |
| — | 只改專案檔或規則設定檔的推送不跑建置 | b11 | 放行:要認出「哪些非程式檔會影響告警」得另立一份清單(G12 剛拿掉同類東西);寫進〈不做〉並加 REVISIT:2027-01-15 |

## 機械重現

| 發現 | 做了什麼 | 結果 |
|---|---|---|
| c1 | 自建兩個專案的小方案(預設 net9),注入檔寫每專案報告,數報告裡各級別 | HIT:報告有 CA1822 `note`,`dotnet build` 輸出不印 |
| c2 b1 i2 | 同一小方案,讓 Lib 有 CS0103、App 參照 Lib,看報告資料夾 | HIT:只有 Lib 有報告與清單,App 兩樣都沒有 |
| c4 b2 b7 | 注入檔加編譯前步驟把 `Compile` 項目寫成檔,專案用 `Compile Include="..\Shared\S.cs"` 與 `Compile Remove` | HIT:清單含連結進來的檔、不含被排除的檔(名字比對在這兩種都會判錯) |
| b3 | 邊界席自己附了 MSB1006 與 ErrorLog 逗號的輸出;我沒有另跑 | 採信席位實測輸出 |
| z2 z3 | 讀 `_lint_new_run_cmds` 與 `_lint_spawn`:非工作樹模式逾時才殺,例外路徑沒有殺 | HIT(讀碼) |
| r1 | 讀 `_lintcheck_validate`:缺 `{LINT_SARIF_OUT}` 就列問題,健檢 `--ci` 會紅 | HIT(讀碼) |

其餘條目是對計劃字面的缺漏指正,引句都錨定在快照上,直接對照計劃判定,不需要另跑。重現不到而丟掉的:0 條。

## 先查世界

- PRIOR-ART:(G3 建議級)查微軟文件與 SonarCloud 社群。微軟寫明建議級違規不出現在命令列建置輸出,要它進建置就把嚴重度調成 warning;SonarCloud 使用者回報掃描器會撿到建置輸出沒印的建議。採用:整專案命令不收 note/none,要擋就調嚴重度。來源:https://learn.microsoft.com/visualstudio/code-quality/use-roslyn-analyzers 、https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/configuration-options 、https://community.sonarsource.com/t/roslyn-analyzer-issues-is-not-ignored/112004
- PRIOR-ART:(G5 已抑制)查 SARIF 2.1.0 規格、GitLab 報告轉換器、GitHub 的 dismiss-alerts 動作、CodeQL。GitLab 略過有 suppressions 的結果,但狀態是審核中或被駁回的照算;GitHub 把有 suppressions 的結果另列成待關閉,不是讓它無聲消失。採用:已抑制不算告警,但這次新增的另列提醒;狀態判法照 GitLab。排除:只把已抑制的丟掉(留下無痕繞道)。來源:https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html 、https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/26 、https://github.com/advanced-security/dismiss-alerts 、https://redirect.github.com/github/codeql-action/issues/1230
- PRIOR-ART:(G1 G2 G12 每專案報告與涵蓋清單)查 MSBuild 官方文件:命令列可用 `CustomAfterMicrosoftCommonTargets` 匯入額外的檔、`WriteLinesToFile` 把項目清單寫成檔、`StableStringHash` 算穩定雜湊、`ErrorLog` 可指定 2.1 版。採用這四樣組成注入檔。「`Compile` 項目在編譯前的內容就是實際編譯的檔」查不到明文(查了 "MSBuild Compile item list before CoreCompile"、"WriteLinesToFile @(Compile)"),依據是本機實測 2026-12-05。來源:https://learn.microsoft.com/en-us/visualstudio/msbuild/customize-net-builds 、https://learn.microsoft.com/en-us/visualstudio/msbuild/writelinestofile-task 、https://learn.microsoft.com/en-us/visualstudio/msbuild/property-functions 、https://learn.microsoft.com/dotnet/csharp/language-reference/compiler-options/errors-warnings
- PRIOR-ART:(G7 中斷)沿用本專案代碼審手冊〈中斷處理照兩段式〉已查過的業界做法(第一個訊號溫和收尾、第二個照預設結束);這次沒有另查新來源。
- PRIOR-ART:(G4 G6 G8–G11 G13–G16)是計劃自己的資料流、文字與相容問題,改法都是沿用本工具既有先例(依賴掃描另開宣告檔、既有轉接指令、既有開程序與殺群組函式);沒有上網查。
