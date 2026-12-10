severity: major

審查立場:假設專案照這份設計每項都打勾,仍然外洩。我在臨時目錄實跑了 gitleaks 8.30.1 和 CodeQL 2.27.6(查詢包 1.11.2),並讀了資安證據閘的原始碼。臨時目錄已用規定的字面指令刪除。osv-scanner 本機有裝,但這輪沒跑,鎖檔問題是從文件寫法和閘的邏輯推出來的。

## Findings

### F1 gitleaks 預設規則抓不到 SQL 連線字串密碼,文件卻說「掃得到」
severity: major
blocking: 是。照文件做會讓專案以為連線字串密碼有人顧,實際沒有。

- 位置:技能檔〈秘密掃描〉第一句「金鑰、連線字串、權杖進了版控,是外洩最直接的一條路。用 gitleaks 掃得到」。〈個資與外洩〉對照表的「金鑰、連線字串進了版控」那一列也是同樣說法。
- 實測:臨時 repo 放一份 `appsettings.json` 和一支 `Db.cs`,共四個秘密。
  - `Server=...;User ID=appuser;Password=Xk9#mQ2vLp7zRt4w;` 沒被抓到。
  - `Db.cs` 的 `User Id=sa;Password=P@ssw0rdProd!2026;` 沒被抓到。
  - 只有 JSON 的 `Jwt:Key` 和 Azure Storage 的 `AccountKey=` 被當成 `generic-api-key` 抓到,四個裡抓到 2 個。
  - 指令與文件相同:`gitleaks git --log-opts=--all --exit-code 7 --redact --report-format json`。
- 文件的實測只用一個假的 GitHub 權杖(`github-pat`,規則有明確前綴),就推廣成「連線字串也掃得到」。
- 文件只寫了「沒裝是沒檢查」「掃 0 筆是沒掃」。它沒寫「裝了、掃了、乾淨,仍可能漏掉 `Password=` 這類無前綴的 SQL 連線字串」。
- 這是 C# 專案最常見的洩漏形狀(`appsettings.json`、`web.config`、`.cs` 裡的連線字串)。
- 建議:把「掃得到」改成「抓得到有明確格式的權杖與部分高熵金鑰;預設規則抓不到無前綴的 SQL 連線字串密碼」,並附本實測。同時說明要用自訂規則補,或改走審查。

### F2 CodeQL 只宣告三條規則,其餘命中閘不看,文件沒講,證據卻代表整個類別「合格」
severity: major
blocking: 是。「輸入注入」這個類別會被一份只對三條規則負責的報告登記為合格。

- 位置:技能檔〈污點分析(CodeQL)當資安證據〉。
  - 它說報告可登記成「輸入注入」「檔案處理」的靜態分析最低證據。
  - 它也說「先只宣告這三條規則」和「宣告的規則只要有一筆命中,證據就不合格」。
  - 它沒說「未宣告規則的命中,閘完全不看」。
- 佐證:
  - file: `scripts/lumos:9636` 附近的 `_secev_sarif_hit`。第一個判斷是 `rid not in rules` 就回 None,未宣告的規則直接丟掉,不判不合格,也不要簽放行。
  - file: `scripts/lumos:9770` 附近的 `_secev_judge_sarif` 只用這份命中清單判 `finding_unresolved`。
- 實測:小專案放 `Process.Start("sh","-c",cmd)` 和 Razor 的 `@Html.Raw(Request.Query["name"])`,用 `csharp-security-extended.qls` 掃,SARIF 有 `cs/command-line-injection`(Program.cs 第 7 行)和 `cs/web/xss`(Pages/Hi.cshtml 第 3 行)。這兩條都不在三條宣告規則裡。照文件填法登記,閘會判合格,這兩筆沒人要簽。
- 套件裡根本沒有的規則,文件也沒講:
  - 查詢包 1.11.2 沒有 SSRF(CWE-918)目錄。
  - 同一份小專案裡的 `HttpClient.GetStringAsync(url)`(SSRF)、`MD5`(弱雜湊)、`const string Password = "..."`(寫死的密碼)都沒被報。
  - 我的 `XmlUrlResolver` 外部實體寫法也沒被報(XXE)。
  - 這些都不在驗證紀錄的「六處全抓到」範圍內,文件也沒講它們是沒看的。
- 威脅類別表的 outbound(SSRF)、input-injection 問的是反序列化、XXE、命令注入、XSS。這份「合格」證據只對 SQL 注入、路徑、轉址三條說話。
- 建議:技能檔寫明「未宣告規則的命中閘不看,SARIF 報告要有人另外讀」,並列出「CodeQL 沒涵蓋或沒驗過」的清單(SSRF、XXE、弱雜湊、寫死的密碼、反序列化、命令注入、XSS)。這些在類別層級仍要走人工審查的替代路。

### F3 範本 T2 只驗跨使用者的讀、改、刪、列,沒驗「在自己的資料上寫入不該他改的欄位」
severity: major
blocking: 是。專案可以用這份範本拿到「物件授權」行為證據,但最典型的過度綁定(over-posting)洞沒人測。

- 位置:範圍 6、技能檔〈個資與外洩〉、範本 T2。
- 計劃引用的 OWASP API3:2023 是「物件屬性層級授權失效」,包含寫入端。威脅類別表 authz-object 的問題 (3) 明寫「在自己的資產上寫入不該他改的欄位(如角色、價格、擁有者)」。
- 文件〈回應不多給欄位〉只講輸出方向。T2 的 OWN02 只用 `NewBody("bob-was-here")` 這種固定的正常欄位。
- 攻擊步驟:
  1. 把請求本文直接綁定到實體,例如 `PUT /notes/{id}` 收進 `Note` 實體。
  2. 甲送 `{"text":"x","ownerId":"bob"}`,或在 POST 時指定 `ownerId`,就能把資料改成乙的、或塞進別人名下,也能改 `tier`、`role`。
  3. T2 的五支全綠(乙讀不到甲、甲改自己的內容都正常),閘判行為證據合格。
- 這一份在〈不做〉也沒把它列為不做。〈沒試過的〉列了 PATCH、批次、巢狀資源,沒列「寫入欄位的過度綁定」。
- 建議:技能檔加一段「請求不直接綁實體,用只列可寫欄位的輸入型別」。T2 補一支 OWN05,甲對自己的資料送擁有者或角色欄位,要被忽略或拒絕。若不補,至少在〈沒試過的〉和〈不做〉明寫這一塊沒驗,並說明 T2 合格不代表欄位層級授權過關。

### F4 〈記錄檔遮罩〉的「好例」自己會把密碼雜湊印進記錄
severity: major
blocking: 是。照抄好例會洩漏一個已實測確認的敏感欄位。

- 位置:技能檔〈記錄檔遮罩〉的好例 `log.MemberLoaded(member);`,搭配 `[LogProperties] Member member`。
- `Member` 的 `PasswordHash` 沒標分類。文件自己的實測寫著「沒標分類的欄位照印……開不開遮罩都原文印出 `"member.PasswordHash":"pbkdf2$abc"`」。
- 所以好例在「遮罩開著、產生器寫法、帶分類」都成立的情況下,仍把密碼雜湊印進去。
- 文件在〈常見的坑〉有警告「敏感型別寧可逐個參數明列」,但好例沒照做。範本被複製貼上時,警告通常不會跟著一起被看到。
- 建議:好例改成逐參數明列,或在 `Member` 的 `PasswordHash` 標分類。實測句也改成不暗示好例本身安全。

### F5 鎖檔只提交一次,CI 還原會靜默改寫,OSV 掃的是過期清單;多專案方案只掃一份鎖檔
severity: major
blocking: 是。「掃過、乾淨」可能是對另一份相依清單說的。

- 位置:〈相依套件弱點掃描當資安證據〉。文件寫「專案檔加 `RestorePackagesWithLockFile` ……提交進版控」,並要求指令明指 `-L packages.lock.json`。
- 只開 `RestorePackagesWithLockFile`、沒開 `RestoreLockedMode` 時,NuGet 還原會自動改寫鎖檔,不報錯。這是 NuGet 的設計,我沒實跑。
- 實際洞:
  - 某人加了或升了一個有洞的套件,但沒把新鎖檔提交進去(例如 CI 的還原改了本機的、沒推上去)。
  - 這時 repo 裡的 `packages.lock.json` 沒有那個套件。
  - 這個專案的 OSV 掃描仍判乾淨,覆蓋證明也過(閘只數鎖檔裡有幾個套件,文件〈限制〉自己承認)。
- 文件沒有要求在 CI 加 `RestoreLockedMode` 或做「鎖檔與專案檔一致」的檢查。
- 另一個洞:方案有多個專案時,每個專案各有一份鎖檔。文件的指令只指一份,其他專案沒掃,也沒說明這種情形算什麼。
- 建議:文件加「CI 還原要開 `RestoreLockedMode=true`,鎖檔不一致就失敗」,並寫明多專案方案要每份鎖檔各掃或分別登記;鎖檔提交的時間點要跟專案檔同一個提交。

### F6 「AI 不替專案判斷授權」沒有機械把關;閘只看決策存在且 valid
severity: minor
blocking: 否。文字精度問題,單人自用的威脅模型也不防 AI 刻意偽造;但文件該照實說。

- 位置:〈誰可以跑〉的「把關方式」。
- 佐證:file: `scripts/lumos:7964` 的 `_secinv_decision_problem` 只檢查決策節點存在、編號唯一、`valid` 不是 `false`。沒有檢查簽名、核可者、引用文字內容。
- 文件要求在決策紀錄寫明依據,但沒說這份決策誰寫、閘不驗它是不是人簽的。照文件做的 AI 可以自己寫那條決策,再自己把 CodeQL 列進 `.lumos/security-tools.json`,閘就收。CodeQL 的授權限制是法律層面,這條只靠 AI 守規。
- 建議:文件加一句「閘只看決策存在;誰核可靠使用者在對話裡確認」,讓使用者知道這一步沒有機器擋。

## 圖譜鏡頭

- 〈Systems/資安威脅類別表〉:不影響。這份設計不改表,F2 和 F3 是因為表裡既有的問題沒有被這份文件的範本涵蓋,不是破壞表的宣稱。
- 〈Systems/csharp規則包〉:不影響。計劃只加 WHY 與 PITFALL,不動任何合約行或閘判定。

## 其他節與風險類

- 回合結束、推送閘、CI 的接法表:已讀,無 finding。
- 套件稽核預設只看直接相依、`NuGetAuditSuppress` 與 `dotnet list package` 結束碼 0:已讀,無 finding。文件自己承認只提醒不擋。
- 記錄檔遮罩「只管產生器寫法」:已讀,無 finding。文件已寫「一般寫法不受保護」,並列了 ASP.NET Core 請求記錄、OpenTelemetry 未驗。
- 主線改五句的附錄:與守衛面無關,無 finding。
- 實務隱患類:
  - 併發與資源釋放:不涉及,本計劃只改文件。
  - 效能:CodeQL 的 2 分鐘與 5 GB 記憶體文件已寫。
  - 回滾:反轉功能提交即可。
- 守衛面(專案每項都照做、閘全綠仍外洩):命中 F1、F2、F3、F5。
- 掃描報告帶出秘密或個資:
  - gitleaks 報告在 `--redact` 後沒有秘密原文,但我看到報告含作者 email 與提交訊息(F1 實測的 JSON 裡 `Email`、`Message` 欄位有值)。文件已寫「不要提交」,故不列為 finding。
  - 我另外看了 CodeQL 的 SARIF:沒有程式片段,但 `file://` URI 帶本機絕對路徑(含臨時目錄名稱)。這份設計教人把它登記進版控,路徑是低風險資訊,故不列。

## 總結

最嚴重 severity 是 major。總共 6 條 finding,其中 blocking 5 條(F1 到 F5),minor 1 條(F6)。
