severity: major

我只讀了凍結快照、w44 差異和鄰居檔,沒有跑任何指令或改任何檔。這份計劃的結構大致對得上既有做法,有三處是多出來的第二種做法。

## 四問

**1. 分層與依賴方向:大致對齊,有一處多出來。**
- 型錄列放 `skills/csharp-idioms/checks-catalog.md`〈選擇點表〉,規則放 `configs/ast-grep/csharp-choice/rules-choice/`,自檢和掃描走原本的入口(`configs/ast-grep/kotlin-android/check.py` 的 `choice_tables` 與 `choice_pack_problems`),跟 C# 第一批和 Kotlin 一樣(`skills/csharp-idioms/checks-catalog.md:1-12`)。計劃明寫不加新類別、新錨點,也不改引擎,所以沒有繞過引擎入口。
- 不一致的是改動行輸入的放法,見下面第 3 條。

**2. 命名與格式:大致對齊,有兩處不一致。**
- 列號 `CS-N`、類別 API 和 SBR、錨點用共用詞表、樣本 `// HIT`、`// MISS` 標記、撤號行 `已撤列號:` 都跟鄰居一樣。Kotlin 型錄 `skills/kotlin-idioms/checks-catalog.md:1681` 有同名撤號行,機制是 Kotlin 第二批建的(`Projects/選擇點表第二批常見誤用寫法_計劃.md:65,79`)。
- 規則檔和樣本的命名見下面第 1、4 條。
- 說明段的分段名稱見下面第 5 條。

**3. 第二種做法:有三處。**
- 規則檔改按主題分檔(第 1 條)。
- 情境題另開獨立檔、四欄格式(第 2 條)。
- 改動行輸入放整份檔案(第 3 條)。

**4. 落點:合理。**
- 只列 `Systems/csharp規則包` 可以。Kotlin 同類計劃(第三批、Android 業務)也落在 `Systems/kotlin規則包`(`Projects/選擇點表第三批業務情境寫法_計劃.md:10-12`)。
- 那篇現在約 11.7KB,about_code 已列型錄、`SKILL.md`、全部規則檔和樣本。新增的 12 支規則與樣本、8 支改動行輸入,加 `business-situations.md`,都順著原本的列法,也符合 Kotlin 把 `test-templates.md` 列進 `kotlin規則包` 的先例。
- 小提醒:那篇的 responsibility 只寫「型錄、規則包、語言表說明」,要把情境題檔補進去。這條不算不對齊。

## 不對齊的發現

**1. 規則檔按業務主題分檔,既有做法是按類別分檔。**
severity: major
blocking: 是 — 引入第二種規則檔分法,後面接手的人要在按類別找和按主題找之間猜。
引句:「底下的 `ef.yml`、`rs.yml`、`au.yml`、`mt.yml`、`tx.yml`、`cc.yml`(新增)」
佐證:
- 計劃新增六支主題檔,把 API 列(例如 `CS-49`、`CS-50`、`CS-60`)和 SBR 列(`CS-53`、`CS-54`、`CS-72`)分別放進 `ef.yml`、`rs.yml`、`mt.yml`、`cc.yml`,沒放進 `api.yml`、`sbr.yml`。
- C# 第一批用 `rules-choice/{aor,api,lcr,nul,ror,sbr,uoi}.yml`。`Systems/csharp規則包.md:47` 寫明「依類別分檔」。
- Kotlin 三批業務列全進同一支 `api.yml`:`configs/ast-grep/kotlin-choice/rules-choice/api.yml` 有 `C-19` 到 `C-71`,SBR 只有 `sbr.yml` 的 `C-18`。
- 計劃裡的 `CS-53` 還在註解寫「同 sbr.yml」,等於承認 SBR 的家是 `sbr.yml`。

**2. 情境題 `DS-1` 到 `DS-16` 另立獨立檔、四欄格式,跟 Kotlin 情境決策表是兩套寫法。**
severity: major
blocking: 是 — 同一件事(機器認不出的情境題)出現第二種表格形狀和第二個存放處。
引句:「四欄:情境、為什麼機器認不出或測試分不出、審查時要看的、出處。」
佐證:
- Kotlin 的做法在型錄裡的〈情境決策表〉一節:`skills/kotlin-idioms/checks-catalog.md:736-744`,八欄(列編號、情境、標準寫法、不適用時、觸發字、證據樣式、對應檢查、來源),列號 `D-N`。
- 樣本在 `configs/ast-grep/kotlin-android/samples/situation/D-N.kt.txt`。
- Kotlin 已有機器認不出的處理法:證據樣式寫 `(無)` 交盲判。這正是 `DS-` 想收的那類情境。
- C# 第一批型錄也預留了位置,「對應決策表」欄寫「C# 還沒有情境決策表,一律寫 —」。
- 計劃選獨立檔的理由是推送閘寫死 Kotlin,所以不接閘。這個理由只說明為什麼不接閘,不能說明為什麼要換格式。
- 後果是計劃自己的 REVISIT(2027-02-05)接閘時,`DS-` 要整批改寫成 `D-` 八欄。
- 這條本身有 ⚠:如果鄰居認為「不接閘的內容一律放獨立檔」(`test-templates.md` 是先例),這條會降級。但 `test-templates.md` 是測試範本,不是情境題。請編排者裁定。

**3. 改動行輸入改放整份探針原檔(`samples/edits/` 八支),既有做法是在測試裡用字串內嵌。**
severity: major
blocking: 是 — 另一個樣本放置慣例,測試輸入分成兩種來源。
引句:「從 w40 探針原檔逐位元組複製 8 支到 `configs/ast-grep/csharp-choice/samples/edits/`」
佐證:
- 第一批對應測試 `t_cs_choice_edits`(`scripts/test_lumos.py:165063`)用 `_cs_wrap("        x = a ?? b;\n")` 這種內嵌字串,再交給 `_cse_cands`。
- Kotlin 沒有整份檔案當測試輸入的做法。Kotlin 的 `samples/` 第一層只放帶 HIT 與 MISS 標記的樣本。
- 計劃自己說這八支「不帶 HIT/MISS 標記」,要靠「放子目錄不會被當成標記樣本」才不被自檢當標記樣本。放子目錄這個特例,等於在專案標準樣本目錄裡開了第二種檔案。
- 自檢掃描對 `samples/` 是整個目錄掃(`_choice_scan_hits(sg, ..., samples)`),計劃也承認要靠「檔名比對」避撞名。

**4. 樣本檔命名:按業務主題,不是按批次。**
severity: minor
blocking: 否 — 結構對(新批次另開樣本檔,不插進舊檔),只有檔名規則不同。
引句:「樣本放 `samples/` 同名六支(新增)」
佐證:
- Kotlin 每一批一支樣本:`configs/ast-grep/kotlin-choice/samples/choice-batch2.kt`、`choice-batch3.kt`、`choice-batch5.kt`。
- `choice-batch5.kt` 檔頭明寫「不插進既有樣本檔」,因為行指紋含前後各兩行。
- 計劃另開新檔的做法跟這點一致,只是名字不跟既有的批次命名走。

**5. 說明段的分段命名跟 Kotlin 的批次標題不同。**
severity: minor
blocking: 否 — 說明段放在同一節、結構對,只有標題寫法不同。
引句:「`CS-48` 到 `CS-75` 共 27 列(`CS-57` 空號)」
佐證:
- Kotlin 說明段用「第三批(C-38 起,日期,[[計劃連結]])」、「第五批(C-56 起,…)」(`skills/kotlin-idioms/checks-catalog.md:1664-1672`)。
- C# 第一批型錄也沿用「第二批」說法(`checks-catalog.md:22`,「留給第二批或不做」)。
- 計劃(範圍 1)把說明段改成「業務寫法 CS-48 到 CS-75」,沒有批次號和起訖日期。

## 判不準,交編排者

- **⚠ 撤掉從沒上線的 `CS-57` 並留空號。** `已撤列號` 機制是專案原有的。Kotlin 建這個機制的理由是撤掉最大號會被下一列自然接用,使治理帳裡舊列的存活與放行被算進新列(`Projects/選擇點表第二批常見誤用寫法_計劃.md:80`)。`CS-57` 在 `main` 上還沒合併,沒有治理帳。專案沒有「撤掉從沒上線的列號」的先例,既不能判一致,也不能判不一致。
- **⚠ 第 2 條的降級條件。** 見上。

不對齊共 5 條,其中 major 3 條。

我沒建任何暫存目錄,不需要刪檔。
