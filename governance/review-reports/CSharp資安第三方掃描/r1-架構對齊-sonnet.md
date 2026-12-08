severity: major

我只讀、沒改檔,也沒有刪檔,所以沒有要清的臨時目錄。

## 問 1:分層與依賴方向

**對齊。** 這份設計只改文件、範本和讀原文的測試,沒有新函式,也沒有跨層直呼。

- 新增的四段放在 `### 檢查閘接法` 底下,與既有的〈資安分析器配方〉同層:file: `skills/csharp-idioms/SKILL.md:180-333`。
- 〈個資與外洩〉用 `##` 二級標題,和〈效能證據怎麼留〉同級:file: `skills/csharp-idioms/SKILL.md:393`、`skills/csharp-idioms/SKILL.md:521`。
- 長範本 T2 放在參考檔 `test-templates.md`,本體只放對照表和指路:file: `skills/csharp-idioms/test-templates.md:149`。
- 登記的通則一律指到 `commands/10-資安護欄.md`:file: `skills/csharp-idioms/SKILL.md:247`、`skills/csharp-idioms/test-templates.md:323`。

## 問 2:命名與錯誤處理

**大致對齊。**

- 引用計劃的寫法照舊,用「`[[Projects/…_計劃]]` 範圍 N」:file: `skills/csharp-idioms/SKILL.md:180-186` 與 `skills/csharp-idioms/SKILL.md:197`。
- 「實測(日期,版本):…」收尾段和〈效能證據怎麼留〉一樣。
- 未跑的狀態用「沒掃、沒檢查、沒看、污點分析沒跑」四個詞,各配一個工具。這與既有〈資安分析器配方〉的「沒檢查到」說法相容(file: `skills/csharp-idioms/SKILL.md:191`),我不列為不對齊。
- 新六支測試取節、取圍欄都走既有的 `_cssec_md_section` 和 `_kt_fence_blocks`,沒有另寫切法:file: `scripts/test_lumos.py:146808-146824`。
- `_cssecdoc_*` 輔助是薄包裝。壞例好例、必有字句的表格寫法,與既有的 `_CSSEC_WIRING_NEED` 同型:file: `scripts/test_lumos.py:145501-145530`。
- 收費字眼檢查另存成 `_CSSECDOC_CHARGE_RE`,而 `t_csharp_idioms_perf_evidence_section` 仍是內嵌同一條正規式,等於兩份。這只是風格差異,結構對,所以不列。file: `scripts/test_lumos.py:146736`。

**不對齊的命名與輸出**:`SecurityCodeScan` 不建議這件事,在三個地方各寫一遍。見下面第 2 條。

## 問 3:第二種做法

**有一處 major、一處 minor,另有一處 ⚠。**

**不對齊 1:CodeQL 與 OSV 的「登記成證據」,跟既有手冊的正路是兩套講法。**

- 手冊〈四〉寫明:輸入注入、檔案處理類在工具清單沒有靜態分析類工具時,走人工替代才是正路,「不要為了這類報告把靜態分析工具列進 `.lumos/security-tools.json`」。file: `skills/lumos-project-notes/commands/10-資安護欄.md:120`。
- 手冊同節還寫:真的登記了也不要簽 `calibration_representative`,因為閘核對不了規則有沒有生效。這個人審項「必要種類有掃描時」才要,所以 OSV 和 CodeQL 都碰得到。file: `skills/lumos-project-notes/commands/10-資安護欄.md:121`、`skills/lumos-project-notes/commands/10-資安護欄.md:136`。
- C# 技能檔教的是相反的路,而且對 `calibration_representative` 的簽法一字沒提:
  - CodeQL 要「列進靜態分析類」並登記:file: `skills/csharp-idioms/SKILL.md:297`、`skills/csharp-idioms/SKILL.md:301-304`、`skills/csharp-idioms/SKILL.md:320-323`。
  - OSV 要登記並附校準樣本:file: `skills/csharp-idioms/SKILL.md:261`。
- 計劃〈不做〉說不改 `scripts/lumos`、掛鉤、類別表,但沒說要改手冊,也沒說這是手冊正路的例外。
- 計劃自己還寫了「閘對掃描報告的校準只比工具名與版本這個限制還在,本計劃登記證據時原樣帶著」。這等於承認同一個閘缺口手冊叫人別登記,這份卻教人登記。
- 之後接手的人會在兩套之間猜:手冊說不要登記、不要簽,C# 技能檔說要登記、要簽放行。
- 修法二選一。一是在手冊〈四〉補一句 C# 的例外(CodeQL 與 OSV 專案核可後可登記,以及 `calibration_representative` 怎麼處理)。二是在 C# 技能檔明寫這是手冊的例外並說明 `calibration_representative` 的走法。
severity: major
- blocking: 是
- 引句:「閘對掃描報告的校準只比工具名與版本這個限制還在,本計劃登記證據時原樣帶著」

**不對齊 2:`SecurityCodeScan` 不建議,在三處各寫一遍。**

- 〈資安分析器配方〉的條目已經講完(`skills/csharp-idioms/SKILL.md:184`)。
- 又在〈套件弱點稽核〉底下另開 `#### SecurityCodeScan 不建議` 子節重寫一次(`skills/csharp-idioms/SKILL.md:241-243`)。
- `checks-catalog.md` 也有一份。
- `SecurityCodeScan` 是 Roslyn 分析器,不是套件稽核的題目,放在〈套件弱點稽核〉底下位置也不對。
- 既有那條已經管得了,所以這是另開一節。但結構上只是同一句話重複,不是兩種做法,我判 minor。
severity: minor
- blocking: 否
- 引句:「理由的全文在〈套件弱點稽核〉末段」

**⚠ 交編排者:`[manual:]` 的「三要素」寫法。**

- 本計劃的 manual 條款是照「怎麼查;在哪;幾次」寫的。
- 指標那一節的 `[manual:]` 規定是「查詢式;時間窗;環境」,但那條只管環境類(毫秒、警報):file: `skills/csharp-idioms/SKILL.md:372-376`。
- 效能計劃的驗證型 manual 是單句寫法:file: `docs/lumos-toolchain-knowledge/Projects/CSharp效能證據_計劃.md:142`。
- 專案裡沒有統一的驗證型 manual 規格可比對,計劃自己也標了 ⚠,所以我不硬判。
- 引句:「是不是同一條規定,請設計審判」

**沒有發現的第二種做法:**

- 長範本(T2 與破壞測試證據那節)放在參考檔 `test-templates.md`,本體只放對照表,沒有塞進本體。
- 其他語言技能檔(kotlin、java、node)沒有第三方工具或證據登記的對應節,沒有可比對的既有做法。這點算 ⚠ 的背景,不算不對齊。
- 「逐專案逐工具由使用者核可」沒有另立新流程。技能檔與測試範本都指回 `commands/10-資安護欄.md:94`:file: `skills/csharp-idioms/SKILL.md:247`、`skills/csharp-idioms/test-templates.md:323`。
- CodeQL 多要求「決策紀錄寫明授權依據」(`skills/csharp-idioms/SKILL.md:304`)。這是授權條款特有的額外條件,不是第二套核可流程。

## 問 4:落點

**大致合理,有一處 minor。**

- `lands_in` 只列 `Systems/csharp規則包`,這與先例一致:〈效能證據〉的 WHY 與 PITFALL 也落在同一篇,見 `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md` 的 `[test:t_csharp_idioms_perf_evidence_section]` 那行。
- 既有的 `SKILL.md`、`test-templates.md`、`checks-catalog.md` 都已經是這篇的 `about_code`,不用另開一篇。
- 派工詞尾端的現況是這篇掛 0 份計劃、管 40 支檔。這篇已經是大節點,又加了 7 條 PITFALL 和 3 條 WHY,是 ⚠ 層級的負擔,不是不對齊。
- 不對齊 3:有兩條 PITFALL 講的是「資安證據閘」的行為,不是 C# 規則包的行為。一條是閘靠失敗訊息開頭認斷言失敗,另一條是閘的覆蓋證明只數套件數。
  - 先例是把 C# 報告碰到閘的坑寫在閘的家:file: `docs/lumos-toolchain-knowledge/Systems/安全證據閘.md:21-22`。這兩行寫的是 Roslyn 工具名與校準只比名稱版本。
  - 計劃把閘行為的坑全寫在 `csharp規則包`,沒指到 `[[Systems/安全證據閘]]`。
  - 結構上沒壞,但閘的家少了 C# 的對照,所以我判 minor。
severity: minor
- blocking: 否
- 引句:「與 PITFALL(預設只看直接相依;OSV 乾淨報告的預設輸出不列套件)」

不對齊共 3 條,其中 major 1 條
