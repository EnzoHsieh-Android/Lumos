severity: major

我是三個月後接手的人,照技能檔一步一步做,撞了 6 次牆。其中 4 條 major,2 條 minor。每一步都用工具實跑過:dotnet 9.0.117、osv-scanner 2.5.1、gitleaks 8.30.1、codeql 2.27.6,餵閘用 `scripts/lumos` 的函式。臨時目錄已用字面指令刪除。

## Findings

**F1:相依掃描的「宣告規則」讓有弱點的鎖檔也能判合格**

severity: major
blocking: 是。照字面做出來的相依掃描證據,不管鎖檔有沒有弱點都判合格,會做出壞系統。

- 位置:〈範圍 2〉、技能檔〈相依套件弱點掃描當資安證據〉。技能檔只說「校準樣本…宣告的規則(公告編號)要在裡面命中」。
- 問題:閘只對「宣告的規則」算命中。公告編號列舉不完,技能檔也沒說該宣告哪些。
  - 實測:我掃了一個帶 CVE-2024-43483 的鎖檔,SARIF 裡有一筆結果。
  - 閘讀這份 SARIF 時,宣告 `{"CVE-2099-0001"}` 得到 hits 是空的,宣告 `{"CVE-2024-43483"}` 才有一筆命中。
  - 所以只要宣告的是某個校準樣本裡有的舊公告,有別的弱點的專案一樣判合格。
  - 覆蓋證明只要求 JSON 的套件數大於 0。
- 計劃〈實務隱患〉與技能檔〈限制〉只寫了「校準只比工具名與版本」,沒寫這個後果。S4 預期值表只測了乾淨報告,沒測「有弱點但沒宣告」。
- 佐證:
  - file: `scripts/lumos:9753`(`_secev_judge_sarif` 取 `targets.rules`)
  - file: `scripts/lumos:9672`(`_secev_sarif_run` 只累加對宣告規則的命中)

**F2:技能檔沒提到整條護欄要人簽 `calibration_representative`,而 10-資安護欄.md 明說這種情況不要簽**

severity: major
blocking: 是。照技能檔登記 OSV 或 CodeQL,整條護欄會卡在 `missing:human_review_missing`,手冊又說不該簽,技能檔沒給出路。

- 位置:〈範圍 2〉〈範圍 3〉、S4、S9,以及技能檔〈登記怎麼填〉。
- 問題:證據項本身判合格,不等於整條護欄過。
  - `_secev_format_judgments` 只要 `required_evidence` 含 sarif 類的種類(`dependency_scan`、`static_analysis`),就要人蓋 `calibration_representative`。
  - `commands/10-資安護欄.md` 〈四〉節尾和〈六〉表寫得很清楚:閘核對不了規則有沒有生效時,「不要請使用者簽」;缺這項是「照實的結果」,要走 30 天例外。
  - 手冊還說這「不限哪一種工具」。技能檔自己也寫「閘對掃描報告的校準只比工具名與版本」,正是手冊說的那種情況。
- 計劃沒把這個結論告訴讀者。Verification 只在〈沒驗到〉寫了「湊齊一條護欄全部證據種類到整體通過」。
- 另一處對不上:主線 C# 資安計劃〈不做〉第 14 條與範圍 5 還寫著「勸 C# 先不登記靜態分析證據」。本計劃〈不做〉末段說這句「沒有翻掉」,同一份計劃卻教專案把 CodeQL 登記成 `static_analysis`。
- 佐證:
  - file: `scripts/lumos:11153-11157`(`_secev_format_judgments`)
  - file: `skills/lumos-project-notes/commands/10-資安護欄.md:112-121`

**F3:把 OSV 或 CodeQL 列進工具清單,會讓既有的同類護欄在護欄層被判不足,例外也蓋不掉**

severity: major
blocking: 是。這就是計劃要求追問的「登記了但沒核可工具」的守衛面,計劃和技能檔都沒提。

- 位置:〈範圍 2〉〈範圍 3〉、技能檔「列進 `.lumos/security-tools.json`」。
- 問題:`_secev_min_kinds` 看工具清單有沒有該類別的核可工具。
  - 有,最低種類就還原成 `dependency_scan` 或 `static_analysis`。
  - 沒有,就換成替代欄(`review` 加 `manual_check_scope`)。
  - 已經用替代欄登記的 `supply-chain`、`input-injection`、`file-handling` 護欄,一列工具就會變成 `insufficient_required_evidence`。
  - 這是護欄層的錯。手冊〈六〉說例外「蓋不掉護欄層的錯」。
- 技能檔只說「清單裡沒有就不跑」,沒警告「列了工具,舊護欄就要改 `required_evidence` 並重收證」。
  - gitleaks 因為不登記,剛好沒有這個副作用。
  - OSV 和 CodeQL 有。
- 佐證:
  - file: `scripts/lumos:11120`(`need - set(req)` 產生 `insufficient_required_evidence`)
  - file: `scripts/lumos:11127-11130`(`_secev_min_kinds` 的替代判斷)
  - file: `docs/lumos-toolchain-knowledge/Systems/資安威脅類別表.md:61`

**F4:「只提醒、不擋」的配方遇到 `TreatWarningsAsErrors` 專案會讓還原失敗**

severity: major
blocking: 是。使用者裁定「先只提醒」,這條配方在嚴格專案會違反它。

- 位置:〈範圍 1〉、技能檔〈套件弱點稽核〉。技能檔寫「這樣設是只提醒、不擋。還原照樣成功、結束碼 0」,沒有任何前提。
- 實測:p1 專案開 `NuGetAuditMode=all`。
  - 加 `-p:TreatWarningsAsErrors=true`,`dotnet restore` 輸出 `error NU1903: Warning As Error …`,`dotnet build` 也是 1 個錯誤。
  - 加 `-p:WarningsNotAsErrors=NU1901%3BNU1902%3BNU1903%3BNU1904` 後,還原回到「警告、成功」。
- 嚴格專案本來沒看見的間接相依公告,開全部模式那一刻就變成建置錯誤,連低、中風險的 NU1901、NU1902 也一樣。
- 計劃附錄第 5 句承認「警告升成錯誤時還原失敗」測過,但只放進選用段。預設段沒寫前提,也沒給 `WarningsNotAsErrors` 的寫法。
- 這個坑比選用段那個更常踩,因為不需要主動開「要擋」。

**F5:審查鏡頭新加的兩問沒有任何審查席會拿到**

severity: major
blocking: 是。〈範圍 5〉承諾的「審查鏡頭多兩問」實際上送不到審查席,「回應多給欄位」和「記錄檔印出個資」這兩條路又標成「人審」,等於沒人審。

- 位置:〈範圍 5〉、技能檔〈審查鏡頭(code-loop 用)〉。
- 派工路徑:
  - `_ARCH_IDIOM_SKILL` 只把 `csharp-idioms` 的名字附給架構對齊席(`templates.md:367`)。該席的指示是「不找 bug…只管一不一致」,且只問三問。
  - 資安席的派工詞(`templates.md:452`)寫的是「這個技術棧慣例 skill 裡的資安條款:{node、python、java、dart、react 各列了哪幾條;其他棧沒有就寫『無』}」。C# 不在清單裡,所以 C# 資安席拿到「無」。
  - 〈審查鏡頭〉那一節全 repo 沒有任何程式或模板去抽它。
- 主線計劃〈不做〉第 13 條還寫著「不改資安席派工詞」,本計劃也沒開例外。
- 佐證:
  - file: `skills/lumos-design-loop/templates.md:367`
  - file: `skills/lumos-design-loop/templates.md:452`
  - file: `scripts/lumos:69659`(`_ARCH_IDIOM_SKILL`)
  - file: `scripts/lumos:70680`(`_arch_alignment_hints` 只收集 skill 名)

**F6:OSV 範例指令只掃一個鎖檔,多專案方案會假乾淨**

severity: major
blocking: 是。ASP.NET Core 方案多半不只一個專案,照範例做會漏掃,閘也看不出來。

- 位置:〈範圍 2〉、技能檔的兩道 `osv-scanner … -L packages.lock.json`。
- 實測:建兩個專案 a 和 b,各有自己的 `packages.lock.json`。
  - 照範例只給 `-L a/packages.lock.json`,報告只有 a 的 14 個套件,b 完全沒掃。
  - 給兩個 `-L` 才是 `[14, 1]`。
- 覆蓋證明只看套件數大於 0,所以只掃 a 一樣過。技能檔寫了「沒鎖檔算沒檢查」,沒把「有的專案沒鎖檔或沒掃到」也算沒檢查,也沒說每個專案要各給一個 `-L`。
- 同類補充:技能檔沒要求 CI 用 `dotnet restore --locked-mode` 確認鎖檔和專案檔一致,committed 的舊鎖檔掃完是乾淨的,實際還原的版本卻可能不同。這部分我沒實跑。

**F7:文件同步清單漏掉一篇陳述已過期的 Systems 筆記**

severity: minor
blocking: 否。這是文件精度問題,不會讓實作者做錯決定。

- 位置:〈範圍 7〉的七句對照與〈範圍 8〉。
- `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:118` 還寫「SecurityCodeScan 可選(沒裝過、維護狀態沒查)」,和技能檔「不建議」相反。
- 同篇第 356 行寫 OSV-Scanner「未實跑」,而本計劃已經對 .NET 鎖檔實跑。
- README、docs 手冊、`ONBOARDING.md` 我查過,沒有 C# 資安涵蓋的句子需要改。

**F8:型錄兩個秘密相關的列互相不一致,CodeQL 查詢包版本也沒釘**

severity: minor
blocking: 否。措辭精度問題,不影響閘判定,實作者不會因此做錯決定。

- 型錄〈資安涵蓋〉「寫死的密碼、金鑰、`ClientSecret`」那一列(連同〈沒檢查的〉)只寫「沒有檢查」,沒提新加的 gitleaks。新列「金鑰、連線字串、權杖進了版控」卻寫專案可以自己跑 gitleaks。同一類錯法兩列結論不同。
- 技能檔的 `codeql pack download codeql/csharp-queries` 沒釘版本,每次下到最新版。閘只比 CodeQL 工具版本,查詢包版本只寫在「環境說明」。CI 重跑時校準樣本可能和正式報告用了不同版本的查詢包。我只確認了指令在 2.27.6 下載到 1.11.2,路徑 `qp/codeql/csharp-queries/1.11.2/codeql-suites/csharp-security-extended.qls` 存在。

## 實務隱患鏡頭

- 併發:無。單人、AI 依序操作。
- 效能與資源:技能檔已寫 CodeQL 兩分鐘、記憶體高點約 5 GB,只放 CI 或手動。我沒另外量。
- 回滾:純文件,可整個提交反轉。已登記的證據不受影響,但 F3 說的「列了工具就改變最低種類」在回滾後才會消失。
- 外送:OSV-Scanner 和套件稽核只送套件名與版本,CodeQL 下載查詢包要連外。計劃已寫。
- 守衛面:
  - 沒登記護欄的專案整個不判資安,技能檔沒在 C# 段重述,但 README 與手冊已寫。
  - 登記了護欄、工具清單沒有核可工具的專案走替代欄,這是設計。
  - 工具清單新增一個類別會改變最低種類,見 F3。
  - 新舊版工具混用:計劃不改閘,新舊版判定一致,沒有額外風險。
- 其他我發現的坑:工具清單的欄位字面(`dependency_scan`、`coverage_proof`、`decision_ref`、`verify`、`budget` 等)只在 `Projects/安全主張驗收閘_計劃.md:562`,消費專案拿不到。
  - 我實測:類別寫「相依掃描」,報錯會列出收哪幾個 id,可以自己修。
  - 漏寫 `coverage_proof` 時只會標成 `_coverage_unproven`,錯誤訊息的必填清單不含它。
  - 這條可以靠錯誤訊息修好,所以不列為 finding,只建議技能檔補一個字面範例。

## 圖譜鏡頭

- [[Systems/資安威脅類別表]]:不破壞宣稱的合約,類別表不用改。但計劃沒交代「列工具會改變最低種類」,見 F3。
- [[Systems/csharp規則包]]:新增的 WHY 和 PITFALL 與技能檔、測試說法一致。
  - 這篇的 responsibility 寫著「不負責資安證據閘怎麼判分析器報告」,新的 OSV、gate 行為 PITFALL 嚴格說是閘的行為,可以改成指到閘的筆記。這是措辭問題,不影響行為,所以不單列 finding。

## 最後

- 已讀,無 finding:〈起因〉〈白話〉〈每樣接在哪一道〉〈不做〉。
- 〈回退〉:未發現問題。
- REVISIT 的 `when-file` 條件(Issue 與 B 立案)不會誤觸發,只會到期被點名;B、C、NUnit Issue 都還只是待開的名字,這是設計,沒有 finding。

最嚴重 severity: major,blocking 共 6 條(F1 到 F6)。
