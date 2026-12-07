severity: major

## 1. 分層與依賴方向:對齊
- 規則依類別進既有的 `api.yml`、`sbr.yml`,跟 Kotlin 第三到第五批業務列全進 `configs/ast-grep/kotlin-choice/rules-choice/api.yml` 一樣。C# 第一批也是依類別分檔(`configs/ast-grep/csharp-choice/rules-choice/` 底下有 aor、api、lcr、nul、ror、sbr、uoi)。
- 樣本改成單支 `choice-batch2.cs`,跟 Kotlin 每批一支的命名一致(`configs/ast-grep/kotlin-choice/samples/choice-batch2.kt`、`choice-batch3.kt`、`choice-batch5.kt`)。
- 改動行輸入沿用 `scripts/test_lumos.py` 裡 `t_cs_choice_edits` 的做法:原始碼寫成字串常數、直接呼叫單檔列選擇點的那一層。它沒有另立 `samples/edits/` 目錄,也沒有繞過自檢或引擎的入口。
- 型錄列加在 `skills/csharp-idioms/checks-catalog.md`〈選擇點表〉,自檢仍走 `configs/ast-grep/kotlin-android/check.py`。這跟第一批一致。
- 卷證放在 `governance/review-reports/<主題>/evidence/`。同層目錄已有卷證檔,也已有 20 個 `.bundle` 先例,例如 `governance/review-reports/code-carrier-quote-preflight/review-source-history.bundle`。沒有跨層直呼。

## 2. 命名與格式:大致對齊,有 1 條 minor
- 列號 `CS-N`、類別 API 和 SBR、錨點只用既有七種、候選樣板、`已撤列號:CS-57` 這個寫法,都跟 `skills/csharp-idioms/checks-catalog.md:25` 的 `已撤列號:(無)` 同一格式。引擎端的 `check.py:1454` 的 `_CHOICE_RETIRED_RE` 讀得出來。
- 型錄說明段的分段標題照 Kotlin 寫成「第二批(`CS-48` 起,…)」。
- 不對齊:新的 Verification 筆記名字定為不帶日期的 `Verification/CSharp型錄與業務選擇點_開工前硬門`。`docs/lumos-toolchain-knowledge/Verification/` 354 篇裡有 341 篇名字帶日期,例如 `2026-11-01_Kotlin慣例對齊官方與detekt實測.md` 和 `選擇點感染觀測式Kotlin實跑_2026-12-03.md`。不帶日期的只有 13 篇。這只是命名,結構是對的。

severity: minor
blocking: 否 — 只是命名跟鄰居多數不同,結構(Verification 筆記加〈已撤列〉段)是對的。
引句:「一篇 Verification 筆記,名字定為 `Verification/CSharp型錄與業務選擇點_開工前硬門`」
佐證 file: `governance/review-reports/CSharp型錄與業務選擇點/r2-snapshot.md:238`

## 3. 第二種做法:不對齊,有 1 條 major
Kotlin 的「機器認不出、交審查看」做法是型錄的〈情境決策表〉。那是 `skills/kotlin-idioms/checks-catalog.md:736` 起的八欄 `D-` 表,而且接推送閘。選擇點表的「對應決策表」欄用列號指它(`checks-catalog.md:1662`)。

C# 第一批沒有這張表。C# 型錄的「對應決策表」欄全是 `—`,檔頭也寫明「這支檔只有改動選擇點要讀的兩張表」(`skills/csharp-idioms/checks-catalog.md:5`)。

修訂稿把 16 題 `DS-1` 到 `DS-16` 寫成 `skills/csharp-idioms/SKILL.md`〈審查鏡頭〉底下的條列,每行四項:編號、情境、審查看什麼、出處。這是專案原本沒有的第三個放法:
- 放的位置不是型錄,而是 SKILL.md。Kotlin 的 `skills/kotlin-idioms/SKILL.md:241` 起的〈審查鏡頭〉只有一句指引,沒有題目。
- 格式不是八欄表,也不是第一版稿的獨立檔。
- 編號改用 `DS-`,而 Kotlin 是 `D-`。
- 條款 S12 還明文禁止 `D-` 表和獨立檔。

稿子自己承認這是為了避開「第二種表格形狀」(範圍 6)。但「同功能(情境題)在 Kotlin 一套、C# 另一套」就是我這一問要抓的第二種做法。接手的人要猜情境題到底寫在型錄還是 SKILL.md、編號是 `D-` 還是 `DS-`。稿子寫了日後要改回八欄 `D-` 表,這等於預告要遷移。

⚠ 交編排者:C# 第一批本來就沒有情境決策表,所以專案裡沒有 C# 的既有做法可對。如果裁定「C# 現在也直接建八欄 `D-` 表、在型錄的〈情境決策表〉一節、不接閘」,就跟 Kotlin 同形,此條可撤。

severity: major
blocking: 是 — 同一個功能(情境題)在 Kotlin 與 C# 各一套放法、格式和編號,之後接手的人要在兩套之間猜。
引句:「不新增獨立的情境題檔。16 種寫成 `skills/csharp-idioms/SKILL.md`〈審查鏡頭〉底下的一段條列」
佐證 file: `governance/review-reports/CSharp型錄與業務選擇點/r2-snapshot.md:245`、`skills/kotlin-idioms/checks-catalog.md:736`、`skills/kotlin-idioms/SKILL.md:241`

## 4. 落點合不合理:對齊
- 計劃的 `lands_in` 只列 `Systems/csharp規則包`。那篇現在約 11.7KB,about_code 已列 `csharp-choice` 底下各檔(`docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:20-25`)。Kotlin 的同類節點是 61KB 的 `Systems/kotlin規則包`,也把批次樣本(`choice-batch2.kt` 等)都列在同一篇。
- 稿子要補的 WHY、PITFALL、RULE 行、新樣本 `choice-batch2.cs` 的家,以及要同步的過期句,都在這一篇。所以寫進既有那篇是對的,不用另開。
- 範圍 7 的過期句清單也一併處理了〈自檢〉的「47 列」、〈第一批不收〉第 4 條和 responsibility。

不對齊共 2 條,其中 major 1 條
