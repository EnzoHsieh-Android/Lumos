severity: major

整體判斷:結構放對層、命名與寫法大致跟鄰居一致,沒有找到「測試自寫既有輔助函式」的第二種做法。有一條文件分岔(a1)和三條小的不一致。我跑了 `-k csharp_idioms_analyzer_recipe`,43 條全過,所以以下都是對齊問題,不是紅燈。

## 三問

**1. 分層與放置:對齊。**
- 配方放參考檔、本體留指路加硬規則,跟 `security-scans.md` 的分檔法相同。
  - 參考檔開頭一段「這支是 `SKILL.md`〈…〉的完整內容…」加「目錄:」,跟 `skills/csharp-idioms/security-scans.md:1-12` 一致。
  - 本體的「什麼時候讀」在前、「硬規則」在後,順序跟 `skills/csharp-idioms/SKILL.md:211-212` 的鄰居相同。
- 筆記節點型別都對:
  - Issue 用 `type: issue`,摘要是 `FLAG:TECHNICAL` 加 `PITFALL:`,必有鍵(出處、根因、repro)齊全。
  - 驗證筆記用 `type: verification`,欄位跟 `Verification/2026-12-08_CSharp個資補強實跑.md` 同形。
  - 計劃筆記的節序跟 `Projects/CSharp資安第三方掃描_計劃.md` 同形。
- 卷證放法:
  - T1 新卷證放進 `CSharp資安靜態檢查/evidence/realrun/`,跟舊那份 `r2fold/` 同一個證據目錄,索引也補了一列。
  - 配方自己的原始輸出另放 `CSharp分析器配方/evidence/`。
  - 兩處都有東西,但各有索引或計劃指路,不算放錯層。

**2. 命名與寫法:大致對齊,有兩處小偏差(a2、a3)。**
- 測試名 `t_csharp_idioms_analyzer_recipe_*` 跟 `t_csharp_idioms_*` 同族。
- 文件字串的 `[S1]` 標籤與「★前置★」「★改壞★」寫法照鄰居。
- 檔頭常數用 `_CSAR_*` 前綴,跟 `_CSSECDOC_*`、`_CSPERF_*` 同風格。
- 函式內 `import re as _re` 是本區慣例(同區多處這樣寫)。
- 本體硬規則用「整行相等」釘,跟 `_CSSECDOC_HARD_RULES` 同做法。

**3. 第二種做法:測試沒有,文件有一處(a1),另有兩處小的重講(a4、a2)。**
- 測試取節、取圍欄、讀本體都走 `_csperf_skill_section`、`_csperf_fences`、`_csperf_skill_text`。
- 新卷證比對沿用 `t_csharp_test_templates_sections` 原有路徑,只換檔。
- XML 套件參照沒有既有解析器可重用,新寫的 `_csar_package_problems` 不算重複造輪子。
- 「同一條規則、同一支檔、同一段程式…照出現次數比」跟 `Systems/pitfalls-lint-adapter.md` 的指紋說法一致。

## Findings

### a1 T1 範本逐字比對的來源在兩份計劃裡說法不同
severity: major
blocking: 是
引句:「這一項覆寫 [[Projects/CSharp資安靜態檢查_計劃]] 附錄 D「程式碼全文用 `r2fold/` 那一份」的說法。」

file: `docs/lumos-toolchain-knowledge/Projects/CSharp資安靜態檢查_計劃.md:1305`(附錄 D)與同檔 `:639`(範圍 3)。兩處都仍寫「程式碼全文用 `r2fold/T1範本全文_r2.cs.txt`」。

具體場景:
- 新計劃(`Projects/CSharp分析器配方_計劃.md`)只在自己這邊寫「覆寫」,把舊計劃的修改列為「起草者自定 #4 不去改」。舊計劃沒有任何前向指路。
- `scripts/test_lumos.py:145814` 的 `t_csharp_test_templates_sections` 文件字串同時寫「逐字相同於 realrun/…」和「預期值:計劃範圍 3、附錄 D」,而附錄 D 指的是 r2fold。同一段文字自己跟自己分岔。
- 讀舊計劃的人照附錄 D 把 r2fold 全文貼進 `test-templates.md`,會少 `using Xunit;`。`t_csharp_test_templates_sections` 的逐字比對會紅,也會回到「沒有全域 using 的測試專案編不過」的老毛病。
- 機械上抓得到(測試會紅),所以沒有靜默出錯。但評分準則寫「文件不一致且會讓測試擋下」算 major。

重現:
```
diff governance/review-reports/CSharp資安靜態檢查/evidence/r2fold/T1範本全文_r2.cs.txt governance/review-reports/CSharp資安靜態檢查/evidence/realrun/T1範本全文_補using.cs.txt
→ 5a6 > using Xunit;   (rc=1)
grep -n 'r2fold/T1範本全文_r2' docs/lumos-toolchain-knowledge/Projects/CSharp資安靜態檢查_計劃.md
→ 639、1305 兩行仍指向 r2fold
```

### a2 「警告當錯誤」的排除寫法,配方只講一半,沒指向既有的完整說法
severity: minor
blocking: 否
引句:「把點名的規則代號列進 `<WarningsNotAsErrors>`(分號分隔,帶上既有值)就維持警告」

file: `skills/csharp-idioms/SKILL.md:180`(〈資安分析器配方〉)與 `skills/csharp-idioms/security-scans.md:101`。這兩處給了字面寫法 `$(WarningsNotAsErrors);CA5350`,並明講「專案檔裡單純賦值會蓋掉上層的排除」。

具體場景:
- 配方(`skills/csharp-idioms/analyzer-recipe.md:106`)只寫「帶上既有值」,沒給字面寫法,也沒指到那一條。
- 照配方把 23 個代號寫進 `Directory.Build.props` 的人,若專案檔裡有單純賦值的 `WarningsNotAsErrors`,整組排除會被蓋掉,建置又全紅。
- 同一件事兩處講,精度不同。

### a3 本體〈機檢接線〉搬走後,兩處舊指涉過期
severity: minor
blocking: 否
引句:「見文末接線表,不升級嚴重度等於沒裝。」(原句用全形逗號)

file: `skills/csharp-idioms/SKILL.md:16`。

具體場景:
- 這一句指向「文末接線表」。配方搬到參考檔之後,本體的〈機檢接線〉只剩指路段,檔尾也沒有接線表。
- 其他棧的 SKILL.md 有 `## 接線表` 標題,這裡沒有,讀者找不到。
- 同類的測試標籤:`scripts/test_lumos.py:147783` 的檢查名 `S30 本體開頭列出三支參考檔` 沒改。本體開頭現在列四支,檢查名跟內容差一支。

### a4 〈降掉哪些〉表是「七列」還是「六列」,各處不一
severity: minor
blocking: 否
引句:「〈降掉哪些〉:七列規則的原廠預設、處置與理由」

file: `docs/lumos-toolchain-knowledge/Projects/CSharp分析器配方_計劃.md:68`(範圍 1)寫七列;同檔驗收條款 S2 寫「六列都在」;`scripts/test_lumos.py:147948` 文件字串寫「六列都在(多一列 MA0004)」。

具體場景:
- 實際表是七個資料列。「Meziantou 其餘預設開的規則」那一列不在 `_CSAR_DEMOTED_ROWS` 的六個代號裡。
- 刪掉那一列,測試照綠,但計劃寫的是七列。
- 數目口徑沒說清楚,屬內部不一致。
