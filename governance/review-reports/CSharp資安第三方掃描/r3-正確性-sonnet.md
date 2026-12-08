severity: major

我假設「技能檔有一句是錯的,專案照做會得到錯的結果」,逐段審了整份。套件稽核、相依掃描、秘密掃描、CodeQL 的圍欄指令,以及範本 T2 的收證指令,我都在臨時目錄實跑。多數「會怎樣」的說法跟實跑一致,找到三條站得住的洞。實跑環境:dotnet 9.0.117、osv-scanner 2.5.1、gitleaks 8.30.1、CodeQL 2.27.6 加查詢包 1.11.2、xUnit 2.9.2 加 JunitXml.TestLogger 6.1.0。臨時目錄已刪。

## Finding 1:正向對照的第 1 步,會讓「剛設好、還沒提交」的設定被判成沒生效

severity: major
blocking: 是(照字面做會得到錯的判讀:稽核明明有開,對照卻說沒有)。

- 位置:技能檔〈套件弱點稽核〉「設完用正向對照確認」第 1 步。
- 原文:「開一份臨時副本,不動手上的工作目錄:在 repo 根跑 `git worktree add --detach ../audit-control`」。
- 問題:`git worktree add --detach` 只取 HEAD 已提交的內容。這一步標題是「設完」,正常流程是剛改完 `Directory.Build.props`,還沒提交。副本裡沒有那一行 `NuGetAuditMode`,對照就跑在 `direct` 模式。
- 實跑:
  - 工作目錄放未提交的 `all`,`dotnet msbuild -getProperty:NuGetAuditMode` 印 `all`。
  - 照第 1 到 3 步做後,副本只出兩條 `NU1902`,點名 Azure.Identity。沒有 `NU1901` 那一行。
  - 按「怎麼讀」,這被判成「沒在作用,算沒看」。
  - 排查清單第三項說印 `all` 只代表設到了,所以讀的人會卡住。
- 對照:同一份技能檔〈秘密掃描〉的對照有寫「設定檔還沒提交時,自己複製一份進複本」。套件稽核這段漏了同一句。
- 後果:方向是「保守」,不會把沒掃的說成掃了,但會讓使用者白查,或亂改設定。
- 修法:第 1 步加一句「未提交的設定先提交,或自己複製進副本」,或改成複製工作目錄。
- 測試:`t_csharp_idioms_nuget_audit_recipe` 沒釘這一句,所以測試照綠。

## Finding 2:範本 T2 在開了 TreatWarningsAsErrors 的測試專案裡編不過

severity: major
blocking: 是(照抄跑不起來)。

- 位置:`skills/csharp-idioms/test-templates.md` 的 T2 範本,`TestAuthHandler` 裡的 `public const string Scheme = "Test";`。
- 問題:它隱藏了基底類別 `AuthenticationHandler<…>.Scheme`,編譯器報 CS0108 警告。
- 實跑:
  - 把範本原樣貼進測試專案。預設設定只有一條警告。
  - 加 `-p:TreatWarningsAsErrors=true` 並 `--no-incremental` 後,`error CS0108` 失敗。
- 為什麼影響這份設計:同一份技能檔用了很大篇幅處理 `TreatWarningsAsErrors` 專案,而 `Directory.Build.props` 會套到測試專案。T2 的〈使用前提〉七條沒提這件事。專案得自己發現要改 `new const`,或排除 CS0108。
- 我實測過的範圍:其餘六支測試在預設設定下能編、能跑,OWN00 到 OWN05 全綠。
- 測試:沒有測試用 TreatWarningsAsErrors 編譯範本,所以釘不到。

## Finding 3:「記錄檔印出個資沒有機檢」的說法跟 CodeQL 查詢組對不上

severity: minor
blocking: 否(說少了,方向保守;沒有讓人把沒掃的當成掃了)。

- 位置:
  - 技能檔〈個資與外洩〉開頭「這三條路掃描工具幾乎看不出來」。
  - 同一節對照表「記錄檔、錯誤訊息印出個資」那列的「沒有機檢」。
  - 〈誠實講的天花板〉第一條「目前沒有接任何分析器」。
  - `skills/csharp-idioms/checks-catalog.md`〈資安涵蓋〉的「記錄檔印出個資 | 沒有檢查」。
- 佐證:
  - file: `qp/codeql/csharp-queries/1.11.2/Security Features/CWE-359/ExposureOfPrivateInformation.ql`(我下載的查詢包路徑)。它是 `cs/exposure-of-sensitive-information`,精確度標 high,就在技能檔推薦的 `csharp-security-extended.qls` 裡(我用 `codeql resolve queries` 列出 70 支,對 `@id` 確認)。
  - 我跑最小 API,四個個資參數(`email`、`phone`、`nationalId`、`member.Email`)各記一筆。分析報了一筆,是 `LogInformation("會員登入 {Email}", email)`。
  - 它靠變數或方法名認個資,`m.Email` 這種屬性存取沒報。所以是啟發式線索,跟 IDOR 那兩支同類。
  - 同一次分析另外還報了 `cs/cleartext-storage-of-sensitive-information` 一筆。
- 問題:〈這份證據沒涵蓋什麼〉點名了 IDOR 那兩支,卻沒點名這一支。個資章節和型錄反而寫沒有機檢。
- 修法:在涵蓋表加一列,寫成「可用 CodeQL 時有啟發式線索、只認變數名、不能當證據」,並把「沒有機檢」改成「只有啟發式線索」。

## 已查證、沒有問題的說法

- OSV-Scanner:
  - `-L`、`--all-packages`、`--output-file` 都存在。
  - 乾淨鎖檔的預設 JSON 輸出 0 個套件,加旗標後 1 個。
  - 結束碼:有弱點 1;連不上漏洞庫 127 且報告照寫、SARIF 0 筆、JSON 仍列 1 個套件;空鎖檔 128 且不產生報告,混在一起給是 0。
  - `dotnet restore --locked-mode` 在鎖檔舊時以 `NU1004` 失敗、結束碼 1、鎖檔不動。
- 閘的判法與文件一致:
  - 14 天是 `age > 14`;所有 active 護欄每次推送都判。
  - gitleaks 的 SARIF 沒有 `invocations`,所以 `sarif_invocation` 套不上;driver 版本寫死 `v8.0.0`。
  - CodeQL 的 SARIF 能過 `sarif_invocation` 覆蓋證明,版本是 `2.27.6`。
  - JUnit 的斷言名單與九個名字、`classname::name` 的形狀都對。
- 套件稽核:
  - 對照樣本(Azure.Identity 1.10.4)在 `all` 模式出 `warning NU1901`,點名 Microsoft.Identity.Client。
  - 預設模式沒有那一行;排除四個代號與 `-warnaserror` 的行為與文件一致。
  - `dotnet list package` 還原前結束碼 1、還原後有弱點仍是 0;`WarningsAsErrors` 命令列要寫 `%3B`;EF Core 6.0.0 預期值對。
- gitleaks:
  - 兩道指令與帶 `-m` 都能跑;範圍 `A..B` 不含 A,範圍寫錯、`--log-opts` 寫錯都是結束碼 0。
  - 淺層 clone 掃到 1 筆;正向對照回 7。
  - 自訂規則的 TOML 能被載入,命中三行、不誤報 `request.Password`、字串插值與 `{pw}` 佔位。
- T2 收證:`lumos test-quality capture` 與 `check` 照文件的指令能跑。
  - 三階段的結果:改壞後 OWN01 到 OWN04 是斷言失敗、OWN00 與 OWN05 維持綠,核對結果 `detected`。
  - 報告檔路徑的說法對:`LogFilePath` 相對路徑落在測試專案資料夾。
  - 逾時上限 300 秒對。
- CodeQL:
  - 查詢包的下載路徑對。
  - 〈這份證據沒涵蓋什麼〉那些規則代號都存在於查詢組。
  - 寫死的密碼、SSRF 兩類確實不在組內;弱雜湊也沒有對應查詢(組內只有 `cs/weak-encryption`、`cs/ecb-encryption` 等加密類)。

## 圖譜節點(計劃連結)判斷

- 《資安威脅類別表》:不影響,這份設計不改類別表。
- 《安全證據閘》:不影響,只改文件,閘的判法與文件寫的一致。
- 《csharp規則包》:不影響,是家節點。
- 《linter精選目錄》:不影響,只改兩句說法。
- 《每輪修補差異派工》:不影響,只在資安席那一行加 C#。
- 《pitfalls-code-loop》:不影響。

## 實務隱患逐類

- 併發:無,全是文件。
- 效能:全域 `-m` 的代價文件已照實寫。
- 資源釋放:Finding 1 的副本有教刪除。
- 回滾:沒新增問題。
- 守衛面(專案照文件登記證據時,閘會不會把沒掃到的當成掃過):上面查到的路徑都保守,沒有找到「文件教的做法讓沒掃的被判成掃過」的新洞。

最嚴重 severity:major。blocking 共 2 條(Finding 1、2)。
