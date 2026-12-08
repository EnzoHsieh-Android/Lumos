severity: minor

我照「有一句是錯的」的立場把指令和「會怎樣」逐句核對,只找到一句事實性錯誤,而且嚴重度不高。其餘都實跑對上了,見末段。

## Finding 1:「資源層級授權沒有任何掃描工具抓得到」跟同份文件選的 CodeQL 查詢組矛盾

severity: minor
blocking: 否。照寫不會做出壞系統;錯在一個被測試釘住的斷言,審查人會因此少看一條現成的線索。

- **出處**:技能檔〈個資與外洩〉開頭那句「最常見的那一條(讀到別人的資料)沒有任何掃描工具抓得到」,和對照表第一列「掃描工具抓不到」。計劃〈摘要〉「照實講的限制」第一條有同樣的話,「為什麼」與〈個資外洩怎麼對應〉對照表第一列也有「掃描工具抓不到」的說法。S5 條款和 `t_csharp_idioms_privacy_section` 也釘住這個說法。
- **問題**:技能檔〈污點分析(CodeQL)〉指定的 `csharp-security-extended.qls` 裡,有兩支跟資源授權直接相關的查詢:
  - `cs/web/insecure-direct-object-reference`(CWE-639,`@precision medium`,檢查 ASP.NET MVC 的 ActionMethod 有沒有比對擁有者)。
  - `cs/web/missing-function-level-access-control`(CWE-285)。
- **重現**:我下載查詢包 1.11.2,執行 `codeql resolve queries csharp-security-extended.qls`,得到 70 支查詢,其中 55 支是資安查詢,跟技能檔的數字一致。再逐支讀 `@id`,上面兩個代號都在清單裡。
- **後果**:
  - 〈這份證據沒涵蓋什麼〉第二列只寫「其餘沒宣告的資安規則」,沒點名這兩條。
  - 技能檔全文搜不到 IDOR 或 CWE-639。
  - 專案照文件跑 CodeQL 時,這兩條的命中只在 SARIF 裡,閘不看。審查人讀到「掃描工具抓不到」,會跳過報告裡這類命中。
  - 這兩條只認控制器(`ActionMethod`)。範本 T2 和最小 API 不受它保護,所以「最小 API 上抓不到」是真的,「沒有任何掃描工具抓得到」不是。
- **修法**:把句子改成「掃描工具對資源層級授權只有啟發式的線索,不能當證據;最小 API 抓不到」。同時在〈這份證據沒涵蓋什麼〉第二列點名這兩個代號,並改掉測試釘住的那一句。
- **佐證**:file: `qp/codeql/csharp-queries/1.11.2/Security Features/CWE-639/InsecureDirectObjectReference.ql`。這是我在臨時目錄下載的查詢包,審查後已刪。

## 逐項核對,沒找到錯的

我在臨時目錄實跑或讀程式驗過下面這些,每一項都對上文件的說法:

- **NuGet 稽核與鎖檔**
  - `dotnet list package --vulnerable --include-transitive --format json` 沒還原時結束碼是 1,輸出裡有 "No assets file was found";還原後結束碼 0,並列出間接相依的高風險公告。
  - `dotnet restore --locked-mode` 在沒有鎖檔時會成功並產生鎖檔。
  - `dotnet msbuild -getProperty:TreatWarningsAsErrors` 在沒設定時印 `false`,所以「印 true 就是有」成立。
- **OSV-Scanner 2.5.1**
  - `scan source -L … --format sarif --output-file` 與 `--all-packages --format json` 兩道指令照抄都能跑,有公告時結束碼 1。
  - SARIF 的 `ruleId` 是 CVE 形式,工具欄版本是 2.5.1,JSON 的 `results[].packages` 有 14 筆,對得上閘的 `osv_packages` 讀法。
- **gitleaks 8.30.1**
  - `--exit-code`、`--redact`、`--report-format`、`--report-path`、`--log-opts` 旗標都存在。
  - 設定檔載入順序跟技能檔寫的一致:先 `GITLEAKS_CONFIG`,再 `GITLEAKS_CONFIG_TOML`,最後 `(目標路徑)/.gitleaks.toml`。
  - SARIF 的 `semanticVersion` 寫死 `v8.0.0`,且沒有 `invocations`,所以閘的 `sarif_invocation` 證明不了,「登記不成」成立。
  - 技能檔的自訂規則放進 `.gitleaks.toml`,抓到三個預設規則漏掉的連線字串密碼(我造了三個,預設規則 0 筆,加規則後 3 筆)。
- **資安證據閘**:
  - 相依掃描證據的漏洞庫抓取時間不能晚於觀察時間(`vulndb_after_observed`);抓取時間距推送當天超過 14 天判過期(`vulndb_stale`)。
  - 覆蓋證明類型清單、SARIF 的通知區有 error 時判無效(`sarif_error_notification`)、JUnit 的斷言失敗與非斷言失敗的分法,都跟技能檔、範本的說法一致。
- **破壞測試證據**:`lumos test-quality capture` 與 `check` 的旗標都存在。
- **CodeQL**:查詢包 1.11.2 能下載,`csharp-security-extended.qls` 路徑正確。`cs/request-forgery` 只在 `experimental/`,`cs/hardcoded-*` 不在這個查詢組裡,與〈沒涵蓋什麼〉一致。
- **未實跑的部分**:CodeQL 建資料庫與分析整段、NUnit/MSTest 的推論(文件自己已標 ⚠)。

## 附帶觀察

- **`.gitleaksignore` 的預設路徑**:`.gitleaksignore` 預設找目前工作目錄(`-i` 預設 "."),技能檔寫「repo 根」。照文件在 repo 根跑指令時兩者相同。從子目錄跑會讓放行靜默失效,這是邊角情形,我不列為 finding。
- **風險類**:這份計劃碰到對外連線、授權、守衛面(閘把沒掃到的當成掃過)。我實跑與讀程式能驗到的部分,文件寫的都是實況。

## 計劃牽連的節點

- 〈資安威脅類別表〉、〈安全證據閘〉:不影響。文件只教怎麼登記,沒改閘的判定,而且我查到的閘行為跟技能檔的描述一致。
- 〈每輪修補差異派工〉、〈csharp規則包〉:不影響。我只讀了派工範本和技能檔的內容,沒有發現會破壞這兩個節點的行為或合約。
- 〈linter精選目錄〉:不影響。計劃已把它兩句過期的說法列成帶日期的回頭條件。

最嚴重 severity 是 minor,blocking 共 0 條。
