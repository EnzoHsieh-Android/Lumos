severity: major

我從極端專案形狀的角度審了整份,實跑查證了四件事。其中兩件讓文件教的正向對照在照做時安靜地判通過,看起來乾淨。實驗用的臨時目錄已用字面路徑刪除。

## 讀過的節與沒找到問題的部分

〈套件弱點稽核〉〈相依套件弱點掃描〉〈秘密掃描〉〈污點分析〉〈T2〉〈再收一種:破壞測試證據〉都讀完了。

已讀、無 finding:
- 〈要擋就加〉
- 〈相依套件弱點掃描〉的鎖檔列舉與結束碼段(單一專案、多專案、CPM 與多目標框架鎖檔的指令形狀自洽)
- T2 的租戶與群組形狀。假身分只帶 `NameIdentifier`,租戶或群組欄位缺失時 OWN00 或 OWN01 會大聲紅,不會安靜綠。

## Findings

**1.【套件稽核正向對照測的是 HEAD,不是剛改好的設定】**

severity: major

blocking: 是。照字面做,「設完」剛改、還沒提交的設定會被安靜放過。

- spec 段落:〈套件弱點稽核〉「設完用正向對照確認」第 1 步,`git worktree add --detach ../audit-control`。
- 問題:臨時副本從 HEAD 切出,看不到工作目錄裡尚未提交的 `Directory.Build.props`、`nuget.config`、專案檔。但這一段開頭就是「設完」,也就是剛改、通常還沒提交的狀態。對照因此驗的是舊設定,不是剛改的。
- 實跑:
  - 已提交的 `Directory.Build.props` 只有 `NuGetAuditMode=all`。
  - 工作目錄尚未提交,多加了 `NuGetAuditLevel=critical`(這會讓低、中風險公告全部不報)。
  - 照文件建副本、加 `Azure.Identity 1.10.4`、`dotnet restore`,輸出有 `warning NU1901 ... Microsoft.Identity.Client`,對照判生效。
  - 工作目錄裡 `dotnet msbuild -getProperty:NuGetAuditLevel` 印 `critical`。
- 後果:對照說稽核在作用,提交後的設定實際把它關掉了。
- 對照:〈秘密掃描〉的對照明寫「設定檔還沒提交時,自己複製一份進複本」,套件稽核這段沒有。
- 建議:把工作目錄的未提交設定(`Directory.Build.props`、`Directory.Packages.props`、`nuget.config`、專案檔)複製進副本,或要求先提交再做對照。

**2.【兩個正向對照的臨時目錄不冪等,殘留時沿用舊內容並判通過】**

severity: major

blocking: 是。

- spec 段落:〈套件稽核〉對照第 1 步與第 5 步(`../audit-control`),〈秘密掃描〉正向對照的五行指令(`../leak-control`)。
- 問題:兩者的清理都排在成功跑完之後。上一次在中途失敗或被打斷(例如對照沒中、人去排查就停手),殘留目錄會讓下一次的建立步驟失敗,後面的步驟卻照跑,而且跑在舊內容上。文件沒有教先清殘留或檢查建立步驟的結果。
- 實跑(gitleaks):
  - 第一次對照留下 `../leak-control`,裡面是當時的好設定(有 `[extend] useDefault=true`)。
  - 專案後來把 `.gitleaks.toml` 改壞(拿掉 `[extend]`)。
  - 第二次照文件跑,`git clone -q . ../leak-control` 回 128(`destination path already exists`)。
  - 後面各行是獨立指令,所以仍然 `cd`、寫入假權杖、commit,在舊複本上 `gitleaks ... -m -1` 印 `leaks found: 1`。
  - 結論是設定抓得到,但真實 repo 的設定已經抓不到。
- 實跑(worktree):`git worktree add --detach ../audit-control` 第二次回 128(`already exists`),後續步驟會在舊 HEAD 的內容上驗。
- 另一條失敗路徑:`../leak-control` 若殘留成「存在但不是 repo」的目錄,`cd` 成功,`git add` 在該目錄失敗,gitleaks 掃 0 筆。結果是失敗而不是通過,這條是 fail-safe。
- 建議:每段開頭先 `rm -rf` 字面路徑或用 `mktemp -d`,並把各步用 `&&` 串起來、失敗就算沒檢查。

**3.【排查清單漏了 `NoWarn`】**

severity: minor

blocking: 否。結果是「沒看」,fail-safe,只是排查卡死。

- spec 段落:〈套件稽核〉「對照沒中時的排查清單」。
- 問題:專案用 `<NoWarn>$(NoWarn);NU1901;NU1902;NU1903;NU1904</NoWarn>` 靜音稽核,這在實務上很常見。
- 實跑:`NuGetAudit=true`、`NuGetAuditLevel=low`、`NuGetAuditMode=all`,清單上的屬性全部正常,但還原輸出的稽核警告為 0。`dotnet list package --vulnerable --include-transitive` 仍列出 `Microsoft.Identity.Client`。
- 後果:照清單查不出原因。
- 建議:清單加一項「查 `NoWarn` / `WarningsNotAsErrors` 是否含 NU1901–NU1904」。

**4.【CodeQL 一節沒有〈實測過的專案形狀〉,「掃完」的判讀只講 SDK 缺失】**

severity: minor

blocking: 否。

- spec 段落:〈污點分析〉〈實測到的坑〉第 1 條;計劃〈不做〉「技能檔每段掃描教學只列實測過的形狀」。
- 問題:套件稽核、相依掃描、秘密掃描三段都有〈實測過的專案形狀〉,CodeQL 這段沒有。〈實測到的坑〉只舉「SDK 版本不對」,寫成「通知區留下幾百筆錯誤」。
- 實跑(私有套件來源連不上的專案):
  - 設定:`nuget.config` 只留連不上的來源,專案是 Web 專案、含 Dapper 字串串接 SQL。
  - `database create --build-mode=none` 與 `analyze` 結束碼都是 0,`executionSuccessful` 為 true,結果 0 筆。
  - 通知共 33 筆,`error` 級只有 1 筆(`cs/diagnostics/extraction-errors`),不是幾百筆。
  - 品質訊號只在一筆 `level` 缺漏的通知文字裡:`Percentage of calls with call target: 25 % (threshold 85 %)`。
  - 這份報告餵閘會被判 `sarif_error_notification`,所以登記路徑是安全的。
  - 風險在「先當事實佐證」的人工讀法:只看「結果 0 筆、結束碼 0」會當乾淨,這一段沒教看 `Percentage of calls with call target` 這個訊號,也沒列私有來源這個形狀。
- 建議:補〈實測過的專案形狀〉(私有來源連不上、公開來源);在坑裡加「結果 0 筆時看通知區 `error` 級與 `Percentage of calls with call target` 兩個訊號」。

## 修補後的自洽檢查

- 修補沒有和未改動的段落直接矛盾。
- 修補新增的步驟(正向對照)是 finding 1 與 2 的來源。
- 第 2 輪「只在 CI 或手動跑」與 T2 登記說明一致。
- 全程沒有改動 repo。

## 實務隱患(風險類逐項)

- **併發:** 無。範圍外(單人、AI 依序操作)。
- **效能:** 無新增。整段歷史掃描的耗時(9 分到 26 分)文件已寫明。
- **資源釋放:** 命中 finding 2(殘留目錄與 worktree)。
- **回滾路徑:** 無新增。
- **守衛面(邊界形狀):** 命中 finding 1 與 2,都是「對照說有效、實際設定已失效」。
- **邊界形狀逐項:**
  - 淺層 clone、一個提交的 repo、上萬提交、合併提交:文件已處理。
  - 沒鎖檔、鎖檔過期、多專案:文件已處理。
  - CPM:文件已處理,對照樣本本身用中央版本寫法。
  - 私有來源、離線:套件稽核與 CodeQL 的結果是「沒看」或被閘擋下,不會安靜通過;CodeQL 的人工讀法缺口見 finding 4。
  - 其他形狀:NUnit、MSTest、xUnit 3 的 MTP 模式文件已誠實標限制;Minimal API 是範本實測形狀;`TreatWarningsAsErrors` 已涵蓋。
  - 目標 net8.0 與 net10.0 混用:對照不受影響,因為樣本在兩者下都會報。

## 計劃牽連節點

- [[Systems/csharp規則包]]、[[Systems/安全證據閘]]、[[Systems/資安威脅類別表]]、[[Systems/每輪修補差異派工]]、[[Systems/linter精選目錄]]、[[Systems/pitfalls-code-loop]]:這份設計只改文件、範本與讀原文的測試,不改閘,不影響它們宣稱的行為與合約。
- [[Issues/資安證據閘收了連線失敗的OSV報告]]:只在凍結提交裡存在,我沒讀;計劃的處理方式(技能檔教看結束碼、同趟重掃校準樣本)與我的實測無衝突。

## 總結

最嚴重的是 major,共 2 條 blocking(finding 1 和 2),另有 2 條 minor。
