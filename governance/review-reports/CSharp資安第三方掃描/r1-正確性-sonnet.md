severity: major

我找到一句照抄會得到錯結果的說法:技能檔〈相依套件弱點掃描當資安證據〉把「乾淨的 OSV 報告登記成『沒有已知弱點』」寫得像是成立,但閘只看「宣告的規則」。其他我實跑對照的指令與說法都成立。

## Finding 1:相依掃描證據只擋「宣告過的公告編號」,技能檔卻沒教填什麼,也沒講這個限制

severity: major
blocking: 是。照字面做,專案會把有已知弱點的相依套件登記成「合格」,這是假安心。

- **哪一段**:spec 範圍 2 與技能檔〈相依套件弱點掃描當資安證據〉。技能檔開頭寫「把『這個專案的相依套件掃過、沒有已知弱點』登記成…證據」。校準樣本那條只說「宣告的規則(公告編號)要在裡面命中」。
- **問題**:
  - 閘判相依掃描 SARIF 時,只數「宣告規則」的命中。報告裡不在宣告清單內的公告,閘完全不看。
  - 技能檔沒說 `targets.rules` 該填什麼,沒講「只有宣告的編號被擋」,也沒講專案不可能預先列出未來的公告。
  - 技能檔的〈限制〉段只講了工具名與版本校準、覆蓋證明只數套件數,漏了這條。
  - spec 的 S4 與預期值表只實餵了乾淨專案,沒有測「報告有弱點、但編號沒宣告」。
- **格式也對不上**:
  - OSV 的 SARIF 規則 id 是 `CVE-2024-43483` 這種 CVE 編號。
  - 專案從 NuGet 稽核警告抄到的是 `GHSA-qj66-m88j-hmgj`。
  - 技能檔只寫「公告編號」,照 NuGet 的 GHSA 填會對不上。
- **我實跑的步驟**:
  1. 對鎖檔(只有 `Microsoft.Extensions.Caching.Memory` 6.0.0)跑 `osv-scanner scan source --format sarif -L packages.lock.json`。結束碼 1,報告有一筆,規則 `CVE-2024-43483`。
  2. 用主線 `scripts/lumos` 的 `_secev_sarif_facts` 讀這份報告:
     - 宣告 `{CVE-2024-43483}`:有 1 筆命中。
     - 宣告 `{GHSA-qj66-m88j-hmgj}`:0 筆命中。
     - 宣告 `{CVE-2099-0001}`:0 筆命中。
  3. 沒有宣告到的那一筆弱點,閘當成沒有。
- **為什麼沒被擋**:
  - 只有校準那一步會檢查規則,而且是檢查規則有沒有在校準樣本裡命中。
  - 覆蓋證明只看 `results[].packages` 的總數大於 0。
  - 所以專案用一份已知有弱點的樣本校準 `CVE-2024-43483`,真實專案報告裡有別的 CVE,也會判 `qualified`。
- **佐證**:
  - file: `scripts/lumos:9651`(`_secev_sarif_facts`)
  - file: `scripts/lumos:9745`(`_secev_judge_sarif` 只對宣告規則算 `unresolved`)
  - file: `scripts/lumos:9710`(`osv_packages` 覆蓋證明只數套件數)
  - file: `skills/csharp-idioms/SKILL.md:245`(「掃過、沒有已知弱點」的說法)
- **建議**:
  - 技能檔明寫「閘只擋宣告的編號,未宣告的公告它看不到,所以這份證據不能說『沒有已知弱點』,只能說『宣告的這幾筆沒命中』」。
  - 同時寫明宣告用 OSV 報告裡的 id(CVE 形式),並補一個「報告有弱點、編號沒宣告仍判 qualified」的實餵紀錄。
  - 這條列進〈限制〉段,並在 spec〈守衛面〉與 C 的 Issue 範圍裡寫出來。

## 已實跑或對照原碼、說法成立的部分(無 finding)

- 套件稽核:
  - net9.0 專案預設不報間接相依,開 `NuGetAuditMode=all` 後一條 NU1903,結束碼 0。
  - `-p:WarningsAsErrors=NU1903%3BNU1904` 讓還原失敗,結束碼 1。
  - `dotnet list package --vulnerable --include-transitive --format json` 有弱點時結束碼 0。
- OSV-Scanner 2.5.1:
  - 鎖檔內沒有套件時結束碼 128、不產生報告。
  - 預設 JSON 乾淨時 `results` 為空。
  - 帶 `--all-packages` 才列套件。
- gitleaks 8.30.1:
  - `--exit-code 7`:含秘密的範圍回 7。
  - 範圍寫錯:輸出「0 commits scanned」且結束碼 0。
  - 指紋形狀是「提交:檔名:規則:行號」。
- 閘的判法:
  - `vulndb_fetched_at` 必填且要含時區、不能晚於觀察時間,第 15 天起過期。
  - `osv_packages` 與 `sarif_invocation` 是閘認得的覆蓋證明類型。
  - `.lumos/security-tools.json` 路徑正確。
- T2 範本與斷言:
  - 閘認得的斷言清單與 `scripts/test_quality.py:128` 的訊息開頭正則一致。
  - NUnit 4.2.2 經 JunitXml.TestLogger 寫出的失敗是 `type="failure"`,訊息開頭不符,所以不認。
  - `lumos test-quality capture/check` 的旗標存在,逾時上限 300 秒,報告檔已存在會拒收。

## 其他說明

- 圖譜鏡頭([[Systems/資安威脅類別表]]、[[Systems/csharp規則包]]):不影響。這份設計只改文件,不改閘。
- 但 Finding 1 的缺口讓「供應鏈」類別的證據比類別表假設的弱,屬於閘本身的洞(C),文件不該說得比閘判得更滿。
- 臨時目錄已刪。

總結:最嚴重是 major,blocking 共 1 條。
