severity: minor

## 問 1:分層與放置

大體對齊,只有一處放錯位置。

- **本體與參考檔的分法**:跟 `security-scans.md` 一樣。
  - 參考檔 `skills/csharp-idioms/analyzer-recipe.md:1` 的標題是「(csharp-idioms 的參考檔)」,開頭一段先講「這支是 `SKILL.md`〈…〉的完整內容」。第二段是「目錄:」加 `- 〈…〉:` 條列,跟 `security-scans.md:1-12` 同形。
  - 本體〈機檢接線〉只留一段指路,加 `- **什麼時候讀**:` 與 `- **硬規則**:` 兩行,跟 `SKILL.md` 〈相依套件弱點掃描當資安證據〉那種小節同形。
  - 本體開頭的參考檔清單有加這一支,測試 `t_csharp_idioms_scan_reference_split` 也跟著改成四支。
- **節點型別**:八篇 Issue 的開頭欄位、`FLAG:TECHNICAL`、`PITFALL` 必有鍵、`scope/*` 標籤,都跟既有 Issue(例如 `Issues/資安證據閘收了連線失敗的OSV報告.md`)一樣。
  - Verification 的欄位跟 `Verification/2026-12-08_CSharp個資補強實跑.md` 一樣。
  - 計劃的主體節跟 `Projects/CSharp資安第三方掃描_計劃.md` 一樣。
- **卷證位置**:`governance/review-reports/<主題>/evidence/` 沿用鄰居的放法。
- 放錯的一處是 a2。

## 問 2:命名與寫法

- **測試命名**:`t_csharp_idioms_analyzer_recipe_*` 對得上既有的 `t_csharp_idioms_scan_reference_split`、`t_csharp_idioms_nuget_audit_recipe`。
  - 常數前綴 `_CSAR_` 對得上 `_CSSEC*`、`_CSPERF*`、`_CSSCAN*`。
  - 斷言用共用的 `check(...)`。
  - 函式裡寫 `import re as _re`,這在檔內有 264 處,算慣例。
- **筆記摘要行**:`WHY` / `PITFALL` / `FACT` / `SEE` 的前綴與必有鍵都齊。
- **不齊的兩處**:計劃的章節名(a1),證據索引的段落歸屬(a2)。

## 問 3:第二種做法

- **測試輔助函式**:沒有自寫第二套。
  - 取節、取圍欄、取本體都走 `_csperf_skill_section`、`_csperf_fences`、`_csperf_skill_text`。
  - 連結檢查改掃整個資料夾,沿用同一支 `_strip_fences_text`。
  - XML 解析在檔內沒有前例,所以不算分岔。
- **新舊告警怎麼比**:配方寫「同一條規則、同一支檔、同一段程式算同一條,照出現次數比」。我對過 `scripts/lumos` 的 `_lint_new_key`,身分是 規則、檔名、程式片段 三段,說法一致。
- **〈資安分析器配方〉**:「警告當錯誤」的完整說法只留在本體一處,配方只給字面寫法並指過去,沒有重講成不同版本。
- **一處漏講**:配方沒講「離專案最近的那一份 `Directory.Build.props` 才算數」。這條在本專案別處已經寫了兩次,見 a3。

## a1 計劃的收尾節叫「起草者自定」,鄰居叫「要人裁」

severity: minor
blocking: 否

引句:「下面幾項草稿沒講、由落地的代理決定,起草者自定,待使用者複核。」

file: `docs/lumos-toolchain-knowledge/Projects/效能假設檔與查詢預算_計劃.md:225`(節名 `## 要人裁`,內文寫「起草者建議、未經編排者與使用者…待使用者複核」)。新計劃的節在 `docs/lumos-toolchain-knowledge/Projects/CSharp分析器配方_計劃.md:189`。

- **不一致在哪**:新計劃的 `## 起草者自定` 裝的是「起草者替使用者先定了、待使用者複核」的事項。同一件事,`Projects/*_計劃.md` 有 10 篇叫 `## 要人裁`(含上面那篇)。全 repo 只有這一篇用「起草者自定」。結構是對的,只是名稱不同。
- **失敗場景**:接手的人想列「還有哪些事等使用者裁」,慣例是撈 `grep -l '^## 要人裁' Projects/*.md`。這一篇的 7 項(含代裁的第 3 項)會漏掉。
- **為什麼不算 major**:`scripts/lumos` 裡沒有任何程式讀這個節名。

## a2 證據索引的新列掛在 r3fold 那一段底下

severity: minor
blocking: 否

引句:「| `realrun/T1範本全文_補using.cs.txt` | 技能資料夾範本檔 T1 現行的程式碼全文」

file: `governance/review-reports/CSharp資安靜態檢查/evidence/索引.md:56`(段標題「## 設計審第三輪折入(2026-12-08)新增:`r3fold/`」)。新列在同檔 `:70`。

- **不一致在哪**:這份索引是一段對一輪、一輪對一個資料夾(`r1fold/`、`r2fold/`、`r3fold/`)。新列放進最後一段,但它的路徑是 `realrun/`,不是 `r3fold/`,日期也是 2026-12-09。
- **失敗場景**:有人照段標題找「r3fold 底下有什麼」,會看到一個不在 r3fold 的檔。有人找 `realrun/` 時,索引沒有對應的段落。
- **處置建議**:另開一段「## 配方落地補(2026-12-09)新增:`realrun/`」。

## a3 配方沒講「最近那一份 Directory.Build.props 才算數」,本專案別處已經講了兩次

severity: minor
blocking: 否

引句:「版本要釘死,不寫浮動版本(`*`)。沒用中央套件管理的專案,放進根目錄的 `Directory.Build.props`:」

file: `skills/csharp-idioms/security-scans.md:20` 與 `skills/csharp-idioms/SKILL.md:195`,兩處都寫「放在離專案最近的那一份 `Directory.Build.props`」,講 MSBuild 找到第一份就停、不會再往上讀。配方的位置在 `skills/csharp-idioms/analyzer-recipe.md:18`。

- **不一致在哪**:同一個資料夾的兩份文件已有規矩。配方只寫「放根目錄」,沒有那條前提,也沒有指向它。
- **失敗場景**:專案在 `src/` 底下另有一份 `Directory.Build.props`(例如只設了 `LangVersion`)。照配方貼到根目錄後,`src/` 底下的專案讀不到它。
  - 這時整包先關、`AdditionalFiles`、四個套件全都沒生效,建置照樣成功。
  - 接完自驗(`analyzer-recipe.md:119`)會落到「兩條都沒有」那一列,處置只叫人去看那份檔「在不在上層目錄」。根目錄那份確實在,讀的人會被誤導。
- **只對 `.csproj` 路徑成立**:中央套件管理那份 `Directory.Packages.props` 也是找最近的,同理。
- **為什麼只算 minor**:不是引入第二種做法,是漏講已有的一條。
- **重現**:我沒另外實跑 MSBuild。這是照本專案兩份文件自己寫的規則推出來的,沒有自己重現。

## 其他檢查結果

- 在被審目錄只跑了允許的那一條 `python3.14 scripts/test_lumos.py -k csharp_idioms_analyzer_recipe`:76 passed, 0 failed。
- 沒有建臨時目錄,也沒有刪任何東西。
