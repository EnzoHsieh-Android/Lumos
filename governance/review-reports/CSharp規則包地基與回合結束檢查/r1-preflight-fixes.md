# l4 預掃修正對照

計劃檔:`/Users/enzo/harness/lumos-csharp-l4/docs/lumos-toolchain-knowledge/Projects/CSharp規則包地基與回合結束檢查_計劃.md`
基準:主線 b8434b27a(2026-12-07)。改前、改後逐字(表格內 `|` 已跳脫成 `\|`)。

## 一、逐處對照

| # | 位置(節名+約略行號,行號是改前) | 改前(逐字) | 改後(逐字) | 驗證依據 |
|---|---|---|---|---|
| 1 | 摘要 機制3(L29) | csharp-idioms 技能補接法;告警型錄由另一位維護的型錄檔承接。 | csharp-idioms 技能補接法;告警型錄在第 2 層維護的型錄檔 `checks-catalog.md` 裡新增一節承接(型錄檔已在主線)。 | ls skills/csharp-idioms/checks-catalog.md 存在;grep '^## ' 得〈情境決策表〉〈選擇點表〉〈乾節點規則〉,沒有〈告警型錄〉 |
| 2 | 摘要 實測(L35) |   - 2026-12-06 重對齊到主線 c555d354e 並改成 `SGC-` 之後重跑: |   - 2026-12-06 當時重對齊到主線 c555d354e(2026-12-07 的主線 HEAD 是 b8434b27a,已含第 2 層;下面的數字是舊基準點上的實測,第 2 層合併後沒重跑)並改成 `SGC-` 之後重跑: | git log --oneline -1 = b8434b27a;git merge-base --is-ancestor c555d354e HEAD 成立 |
| 3 | 摘要 修訂版二(L45) |   - 〈舊否決比對〉改成 2026-12-06 在 c555d354e 的圖譜實查。 |   - 〈舊否決比對〉改成 2026-12-06 當時在 c555d354e 的圖譜實查(第 2 層合併後沒重查)。 | 同上,語氣改成「當時」 |
| 4 | 摘要 拿準(L55) |   - 型錄檔還不存在,自檢現在對型錄是「沒比對」。 |   - 型錄檔 `skills/csharp-idioms/checks-catalog.md` 已由第 2 層合入主線,但沒有〈告警型錄〉節,自檢現在對型錄仍是「沒比對」,直到本計劃補那一節。 | grep -n '^## ' skills/csharp-idioms/checks-catalog.md |
| 5 | lands_in 段(L60)a | `lands_in` 裡的 `Systems/csharp規則包` 由第 2 層新開(在對方的第 2 層分支裡,還沒合進主線;c555d354e 沒有這篇)。 | `lands_in` 裡的 `Systems/csharp規則包` 是第 2 層開的,已在主線(`status: doing`,`about_code` 已列 `SKILL.md`、`checks-catalog.md` 與 `csharp-choice/` 底下的檔;舊基準點 c555d354e 沒有這篇)。 | 讀 docs/lumos-toolchain-knowledge/Systems/csharp規則包.md 的 frontmatter |
| 6 | lands_in 段(L60)b | `lands_in` 裡的 `Systems/kotlin規則包` 是暫填:管 `_RULEPACK_SAMPLE_RE` 的那篇沒查,程式註解指向這篇;開工前用 `lumos impact` 確認。 | `lands_in` 裡的 `Systems/kotlin規則包` 是為了更新它講樣本目錄排除的那一行(範圍 6;該行現在寫「只認 `.kt/.kts`」,跟 `scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 現況不符);程式註解也指向這篇;開工前用 `lumos impact` 再確認一次。 | Systems/kotlin規則包.md 第 144 行;scripts/lumos `_RULEPACK_SAMPLE_RE` 註解(定義處) |
| 7 | lands_in 段(L60)c | (主線上還沒有,工作二十八在 `Systems/` 搜過沒有命中),見要人裁第 8 項。 | (現況:主線上已有這篇,2026-12-07 讀該筆記 frontmatter 確認;工作二十八當時在 c555d354e 的 `Systems/` 搜過沒有命中),見要人裁第 8 項。 | 同 a |
| 8 | 為什麼 第 1 條(L68) | 主線複本(51b8c7b11)的 `configs/ast-grep/` 底下只有 `kotlin-android`、`kotlin-choice`,沒有 C# 的包(我核對過;2026-12-06 在 c555d354e 再核對一次,一樣)。 | 當時(主線複本 51b8c7b11、c555d354e)`configs/ast-grep/` 底下只有 `kotlin-android`、`kotlin-choice`,沒有 C# 的包;現在(2026-12-07,b8434b27a)多了第 2 層的 `csharp-choice/`(選擇點規則),仍沒有告警規則的 `csharp/`,本計劃要補的正是這一包。 | ls configs/ast-grep → csharp-choice kotlin-android kotlin-choice |
| 9 | 為什麼 分工(L69)a | 並新開 `Systems/csharp規則包`(`about_code` 列 | 並新開了 `Systems/csharp規則包`(已合入主線;`about_code` 列 | 同 lands_in a |
| 10 | 為什麼 分工(L69)b | 意思是依賴那篇節點與 `SKILL.md` 的〈選擇點〉節已經存在; | 意思是依賴那篇節點與 `SKILL.md` 的〈選擇點〉節已經存在(現況:都已在主線,`SKILL.md` 依序是〈機檢接線〉、〈檢查閘接法〉、〈選擇點〉); | grep -n '^## ' skills/csharp-idioms/SKILL.md:機檢接線 L102、檢查閘接法 L123、選擇點 L160 |
| 11 | 為什麼 L4 調研(L71) | 調研產物本身的位置沒查到)留下的三條一般規則 | 調研產物本身的位置,原草稿沒查到;2026-12-07 補查,依據檔位置:調研報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/L4-report-security-arch-stophook.md`(第 671 行起寫 13 條規則,其中 10 條取自 `test-guard-cs/rules/`、3 條一般規則),規則檔 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/l4-keep/stop-hook-cs-rules/rules/`(13 份)與 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/test-guard-cs/rules/`(10 份);原草稿寫的 `/private/tmp/claude-501/s/634972713162/scratchpad/l4/c/agrules/rules/` 這次沒再查)留下的三條一般規則 | ls l4-keep/stop-hook-cs-rules/rules(13 份)、ls test-guard-cs/rules(10 份);grep -n '13 條' L4-report-security-arch-stophook.md → 第 671 行 |
| 12 | PRIOR-ART(L73) | 接法照抄 Android 回合結束檢查那條路(`lint.json` 加白名單),不新造機制。 | 接法照抄 Android 回合結束檢查那條路(`lint.json` 加白名單),不新造機制。還有一處差異:Kotlin `check.py` 對規則另要求 id 以 `kt-` 開頭,以及訊息含分號且寫「改用」或「改成」(`kotlin-android/check.py` 的 `rid.startswith("kt-")` 與分號、改用/改成判斷);C# 版的對應做法是 id 以 `cs-` 開頭(小寫規則 id,範圍 2)、訊息以 `[SGC-n]` 型錄代號開頭並限 120 字,**不機檢分號與「改用/改成」**(補丁 `check.py` 的 `message_problems` 只查 id 唯一、前綴 `cs-`、檔名等於 id、開頭有型錄代號、長度)。首批 SGC-1、2、3、5 的訊息實際都含分號與「改成/改用」(附錄 A 與補丁的規則檔),只是靠人寫、沒有守衛;要不要把這兩條補進 `check.py` 草稿沒對齊也沒裁,留給設計審。 | kotlin-android/check.py L2028-2042;補丁 check.py message_problems;附錄 A 與補丁 SGC-5 訊息 |
| 13 | RETIRE-IF 撤除清單(L77) | `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs`:是本計劃補的、而且當時沒有別的 C# 規則包,就一起還原(c555d354e 的 `configs/ast-grep/` 只有兩個 Kotlin 包)。 | `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs` **不在撤除清單**:這兩處現在屬第 2 層(`csharp-choice` 靠它們,`t_cs_choice_r1fix_single_defs` 釘著),本計劃不改它們、撤除時也不動;本計劃只加一支守衛測試(S14),它算在 16 支測試裡、撤除時一起拿掉。 | scripts/lumos `_RULEPACK_SAMPLE_RE`(副檔名由 `_choice_lang_exts` 衍生,含 .cs);.lumos/config.json node_home.ignore 有 configs/ast-grep/*/samples/*.cs;scripts/test_lumos.py t_cs_choice_r1fix_single_defs |
| 14 | 範圍 1 七件事 第2點(L149) | 新增告警閘解析 SARIF 與鉤子印擋下理由都截在 120 字(`_LINT_MSG_SHOW`),超過的尾巴看不到。條款 S20。 | 訊息在兩處各被截一次、都是 120 字:新增告警閘解析 SARIF 的 `_lint_sarif_text`(寫死 `text[:120]`)與擋下訊息輸出的 `_LINT_MSG_SHOW`(文字與 JSON 輸出都用它);鉤子 `_reason` 自己不截訊息、只印上游截過的,超過的尾巴看不到。條款 S20。 | scripts/lumos `_lint_sarif_text` 回傳 text[:120];`_LINT_MSG_SHOW = 120` 用在 `_lint_show_item` 與 JSON 的 message[:_LINT_MSG_SHOW];scripts/hooks/claude/stop-lint-hook.py `_reason` 無截訊息,只有 _REASON_CAP/_REASON_SHOW |
| 15 | 範圍 2 理由(L159) | (編排方告知;第 2 層的 CS-1…CS-76 是那份型錄的列號。主線 c555d354e 裡搜不到 `CS-數字`,沒能自己核對)。 | (主線 `skills/csharp-idioms/checks-catalog.md` 的列號是 CS-1…CS-75,其中 CS-49、57、66、69、70、71 是空號、不補位不重用;2026-12-07 對該檔 grep `CS-[0-9]+` 核對,最大是 CS-75、沒有 CS-76)。 | grep -o 'CS-[0-9]*' checks-catalog.md 最大 CS-75;檔內第 52 行寫 6 個空號 CS-49、57、66、69、70、71 |
| 16 | 範圍 3 調研(L173) | - 第 4 層調研(見〈為什麼〉)留下的 10 條測試防竄改規則不收(見〈舊否決比對〉)。 | - 第 4 層調研(見〈為什麼〉)留下的 10 條測試防竄改規則不收(見〈舊否決比對〉)。依據檔位置:`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/test-guard-cs/rules/`(cs-async-void-test、cs-const-assert、cs-ifdef-test、cs-nonpublic-class、cs-nonpublic-test、cs-orphan-assert、cs-runtime-skip、cs-skip-attr、cs-swallow、cs-trait 共 10 份),報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/L4-report-security-arch-stophook.md` 第 671 行。 | ls test-guard-cs/rules 得這 10 份;l4-keep/stop-hook-cs-rules/rules 13 份扣掉 3 條一般規則 = 10 |
| 17 | 範圍 3 表 草稿2(L180) | 就是草稿 2(`[[Projects/CSharp資安靜態檢查_計劃]]`,同屬第 4 層、尚未合入主線)已有的 | 就是草稿 2(`Projects/CSharp資安靜態檢查_計劃`,另一份第 4 層計劃,尚未進圖譜,所以這裡不寫成連結)已有的 | ls docs/lumos-toolchain-knowledge/Projects \| grep -i 資安 → 只有 Android資安靜態檢查補齊第二批/第三批 |
| 18 | 範圍 4(L185) | 樣本排除兩處要認 `.cs`:`scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 與 `.lumos/config.json` 的 `node_home.ignore`。**這兩處以主線為準**:落地當下主線已經認 `.cs`(別人的 C# 樣本先進來)就不改那兩行,只留測試;還沒認就各補一行。主線複本 51b8c7b11 上兩處都還只認 Kotlin(我核對過)。 | 樣本排除兩處要認 `.cs`:`scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 與 `.lumos/config.json` 的 `node_home.ignore`。**現況:主線已認,本計劃不改、只靠它。** `_RULEPACK_SAMPLE_RE` 的副檔名由語言表 `_choice_lang_exts` 衍生、已含 `.cs`(定義在 `_CHOICE_LANGS` 之後);`node_home.ignore` 已有 `configs/ast-grep/*/samples/*.cs`(2026-12-07 讀碼與讀 `.lumos/config.json` 核對);兩處屬第 2 層。舊基準點 51b8c7b11、c555d354e 上兩處只認 Kotlin,所以現行補丁含這兩段修改;落地時那兩段不套、補丁要重切。本計劃只留一支守衛測試(S14)。 | scripts/lumos 定義處(sed -n 84757,84758p);.lumos/config.json 第 41 行;補丁 diff 的 scripts/lumos 與 .lumos/config.json 兩段 |
| 19 | 範圍 5 SKILL(L188) | 不能撞第 2 層加的〈選擇點〉節(落地前一刻看那時的 `SKILL.md`) | 不能撞第 2 層加的〈選擇點〉節(現況 `SKILL.md` 依序是〈機檢接線〉、〈檢查閘接法〉、〈選擇點〉;落地前一刻看那時的 `SKILL.md`) | grep -n '^## ' skills/csharp-idioms/SKILL.md |
| 20 | 範圍 5 型錄(L191) | 鉤子 `stop-lint-hook.py` 的 `_reason` 先印規則 id、再印訊息,訊息最多印 120 字; | 鉤子 `stop-lint-hook.py` 的 `_reason` 先印規則 id、再印訊息,它自己不截訊息,訊息在上游被 `_lint_sarif_text` 與 `_LINT_MSG_SHOW` 截在 120 字; | 同範圍 1 第 2 點 |
| 21 | 範圍 5 型錄(L192) | 這支檔由另一位新增,本計劃不建檔,只交付四列內容。表頭至少要有「代號」「出處」兩欄。 | 這支檔已由第 2 層合入主線(現有〈情境決策表〉、〈選擇點表〉、〈乾節點規則〉,沒有〈告警型錄〉節),本計劃不建檔,在既有檔裡新增〈告警型錄〉節與四列。表頭至少要有「代號」「出處」兩欄。加節後第 2 層的型錄自檢(`check.py --choice-pack`)要仍通過。 | grep -n '^## ' checks-catalog.md;kotlin-android/check.py `--choice-pack` 在 L2272、L2290 有用法 |
| 22 | 範圍 6(L194)a | `Systems/csharp規則包`(第 2 層新開,2026-12-06 對方會談裁定:不另開節點) | `Systems/csharp規則包`(第 2 層開的、已在主線,2026-12-06 對方會談裁定:不另開節點) | 同 lands_in a |
| 23 | 範圍 6(L194)b | 第 2 層還沒合時本項等它合了再做,不先開節點。 | 第 2 層已合,不另開節點,直接 append。 | 同 lands_in a |
| 24 | 範圍 6(L196) | - 管 `_RULEPACK_SAMPLE_RE` 的那篇加一行 WHY(主線已先改就不加)。 | - `Systems/kotlin規則包` 更新那一行過時描述:它寫「樣本目錄排除只認 `configs/ast-grep/<包>/samples/` 底下的 `.kt/.kts`」,現況是 `.kt/.kts` 加語言表各語言的副檔名(含 `.cs`);改寫那一行,不新加 WHY(主線認 `.cs` 的決定屬第 2 層)。 | Systems/kotlin規則包.md 第 144 行原文;scripts/lumos `_RULEPACK_SAMPLE_RE` |
| 25 | REVISIT 代號待核對(L212) | REVISIT:2027-06-05 cs-task-result 若仍只能靠名字比對,就刪掉改指分析器(代號待核對)。 | REVISIT:2027-06-05 cs-task-result 若仍只能靠名字比對,就刪掉改指分析器 VSTHRD002(`Microsoft.VisualStudio.Threading.Analyzers` 的「避免有問題的同步等待」,官方文件 https://microsoft.github.io/vs-threading/analyzers/VSTHRD002.html ;2026-12-07 WebSearch 只看搜尋摘要,確認它涵蓋 `.Wait()`、`.GetAwaiter().GetResult()`、`.Result`);到期時要核對:該套件仍維護、代號沒改、消費專案能裝上,再決定刪規則。 | WebSearch 2026-12-07『VSTHRD002 … Task.Result』;結果第一筆即 microsoft.github.io/vs-threading/analyzers/VSTHRD002.html,摘要寫「warns that synchronously waiting on Task … .Result」;未開全頁(WebFetch 沒用) |
| 26 | REVISIT 型錄(L213) | REVISIT:2027-01-05 型錄補〈告警型錄〉四列(SGC-1、2、3、5),確認 check.py 從「沒比對」變成逐條比對。 | REVISIT:2027-01-05 在既有型錄檔補〈告警型錄〉節與四列(SGC-1、2、3、5),確認 check.py 從「沒比對」變成逐條比對。 | 同範圍 5 型錄 |
| 27 | REVISIT when-status(L218) | REVISIT:[when-status:Projects/CSharp資安靜態檢查_計劃=done][by:2027-03-05] 拿掉 RequireAuthorization 那項:看端點授權行為測試是否已有消費專案接上; | REVISIT:2027-01-31 拿掉 RequireAuthorization 那項(`Projects/CSharp資安靜態檢查_計劃` 是另一份第 4 層計劃,尚未進圖譜):先看那份計劃是否已進圖譜、端點授權行為測試是否已有消費專案接上; | 該節點不存在(ls Projects);換成帶日期的 REVISIT,日期 2027-01-31 照指示 |
| 28 | 實務隱患 相容(L225) | `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 可能跟另一位撞同一行。 | `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs` 現在已由第 2 層合入主線,本計劃不碰這兩行,不會撞。 | 同範圍 4 |
| 29 | 實務隱患 沒檢查(L236) | REVISIT 那條 `when-status:Projects/CSharp資安靜態檢查_計劃=done` 依賴草稿 2 以這個節點名合入;合入前 when-status 不會觸發,只靠 by 日期(c555d354e 沒有這篇)。 | 回頭條件原本用 `when-status` 綁 `Projects/CSharp資安靜態檢查_計劃`(另一份第 4 層計劃,尚未進圖譜;2026-12-07 查 `Projects/` 沒有這篇),指向不存在的節點;現在改成帶日期的 `REVISIT:2027-01-31`,不依賴那份計劃合入。 | ls docs/lumos-toolchain-knowledge/Projects \| grep 資安 |
| 30 | 實務隱患 120(L237) | 規則訊息超過 120 字會在擋下理由裡被截尾: | 規則訊息超過 120 字會被截尾(解析 SARIF 的 `_lint_sarif_text` 與 `_LINT_MSG_SHOW` 各截一次,鉤子 `_reason` 不截),擋下理由裡就看不到尾巴: | 同範圍 1 第 2 點 |
| 31 | 實務隱患 CS-76(L241,L276) | CS-1…CS-76 | CS-1…CS-75(含 6 個空號) | 同範圍 2 |
| 32 | 實務隱患 樣本正則 標題(L243) | **規則包樣本正則(`_RULEPACK_SAMPLE_RE`)多認 `.cs` 碰到的地方**(2026-12-06 在補丁後的 c555d354e 上 grep: | **規則包樣本正則(`_RULEPACK_SAMPLE_RE`)認 `.cs` 碰到的地方**(這個正則現在已由第 2 層在主線認 `.cs`,本計劃不改它;下表是 2026-12-06 當時在補丁後的 c555d354e 上的影響面,當時 grep: | scripts/lumos `_RULEPACK_SAMPLE_RE`:用到它的函式內呼叫仍是 5 行(57698、58020、58137、58296、70520)加定義 84757 |
| 33 | 實務隱患 樣本正則 第1列(L247) | \| 1 \| 定義那一行(緊接在 `_stack_changed_ok` 上方) \| 規則包樣本路徑的正則:`configs/ast-grep/<包>/samples/…` 加副檔名 \| 副檔名從 `kts?` 擴成 `kts?` 或 `cs`;同目錄別種副檔名(例如 `.py`)照掃 \| | \| 1 \| 定義那一行(現況在 `_CHOICE_LANGS` 之後,離 `_stack_changed_ok` 約 14000 行;舊基準點時緊接在它上方) \| 規則包樣本路徑的正則:`configs/ast-grep/<包>/samples/…` 加副檔名 \| **主線已認 `.cs`,本計劃不改**:副檔名現況是 `kts?` 加語言表 `_choice_lang_exts` 各語言的副檔名(含 `.cs`);同目錄別種副檔名(例如 `.py`)照掃 \| | grep -n '^def _stack_changed_ok' = 70503;定義 = 84757 |
| 34 | 實務隱患 樣本正則 結論(L254) | 這正是補丁要的(`t_csharp_rulepack_sample_dir_skips_risk_scan` 釘著)。 | 這是第 2 層已經給的行為,本計劃靠它(`t_csharp_rulepack_sample_dir_skips_risk_scan` 守著本計劃新增的 `csharp/` 樣本目錄也在排除範圍內)。 | 同範圍 4;S14 |
| 35 | 實務隱患 樣本正則 node_home(L255) | 不走這條正則,是設定檔的 glob,補丁另加一行。 | 不走這條正則,是設定檔的 glob;主線已有 `configs/ast-grep/*/samples/*.cs`(第 2 層加的),本計劃不改。 | .lumos/config.json 第 39-41 行 |
| 36 | 依據來源 樣本排除(L269) | \| 樣本排除多認 `.cs` \| C# 樣本同樣故意埋壞寫法 \| `scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 註解指向 [[Systems/kotlin規則包]];實測 2026-12-06:探針比對多認 `.cs` 前後, | \| 樣本排除認 `.cs`(主線已認,第 2 層;本計劃靠它) \| C# 樣本同樣故意埋壞寫法 \| `scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 註解指向 [[Systems/kotlin規則包]];既有測試 `t_cs_choice_r1fix_single_defs` 釘著;實測 2026-12-06(當時補丁基準):探針比對多認 `.cs` 前後, | scripts/test_lumos.py t_cs_choice_r1fix_single_defs |
| 37 | 依據來源 120(L272) | 新增告警閘與鉤子印訊息截在 120 字 \| `configs/ast-grep/kotlin-android/check.py`、`scripts/lumos` 的 `_LINT_MSG_SHOW`(讀碼) | 新增告警閘解析 SARIF 的 `_lint_sarif_text` 與擋下訊息輸出的 `_LINT_MSG_SHOW` 都把訊息截在 120 字(鉤子 `_reason` 不截) \| `configs/ast-grep/kotlin-android/check.py`、`scripts/lumos` 的 `_lint_sarif_text` 與 `_LINT_MSG_SHOW`(讀碼) | 同範圍 1 第 2 點 |
| 38 | 舊否決比對 樣本 WHY(L292) | \| 一致:`_RULEPACK_SAMPLE_RE` 多認 `.cs`、`node_home.ignore` 加 `.cs` \| | \| 一致:`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 已認 `.cs`(第 2 層合入主線),本計劃不改、只靠它 \| | 同範圍 4 |
| 39 | 舊否決比對 實查(L296) | **2026-12-06 實查(圖譜是主線 c555d354e 加兩層補丁的工作樹,補丁沒動圖譜):** | **2026-12-06 當時實查(圖譜是主線 c555d354e 加兩層補丁的工作樹,補丁沒動圖譜;第 2 層合併後沒重查):** | 語氣改成「當時」 |
| 40 | 條款 S14(L313) | 當路徑是規則包樣本目錄底下的 `.cs` 時,它 應 不被當產品碼掃、也 應 被「每支檔有家」略過;當同目錄放的是別種副檔名或路徑是一般 `.cs` 時 應 照掃。 | 當路徑是本計劃新增的規則包樣本目錄 `configs/ast-grep/csharp/samples/` 底下的 `.cs` 時,它 應 不被當產品碼掃、也 應 被「每支檔有家」略過;當同目錄放的是別種副檔名、路徑是一般 `.cs`、或是 `configs/ast-grep/csharp/check.py` 本身時 應 照掃(它要有家)。這支測試守的是「第 2 層已認的 `.cs` 樣本排除,對本計劃新開的 `csharp/` 目錄也生效」,本計劃不改 `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore`;它落地時會一開始就綠(釘既有行為),翻紅要靠拿掉那兩處的 `.cs`(見預期值表 S14)。 | scripts/lumos `_RULEPACK_SAMPLE_RE`、`_stack_changed_ok`、`_cochange_excluded`;補丁 t_csharp_rulepack_sample_dir_skips_risk_scan(第 1129 行起)的斷言 |
| 41 | 條款 S16(L315) | 當型錄檔落地後跑自檢時,輸出 應 不再有「沒比對」, | 當型錄檔補上〈告警型錄〉節後跑自檢時,輸出 應 不再有「沒比對」, | 同範圍 5 型錄 |
| 42 | 條款 S16 manual(L315) | [manual:型錄檔合入後在工具鏈工作樹跑 | [manual:〈告警型錄〉節補上後在工具鏈工作樹跑 | 同上 |
| 43 | 預期值表 S11(L340) | \| S11 \| 型錄檔不存在 \| 印一行「沒比對」,rc 0 \| 工作十八(現況) \| | \| S11 \| 型錄檔在、但沒有〈告警型錄〉節(現況:主線的 `checks-catalog.md` 就是這樣;原型時是型錄檔不存在,同樣不比對) \| 印一行「沒比對」,rc 0 \| 工作十八(型錄檔不存在的情形);檔在、無該節的情形:補丁 `catalog_problems` 對沒有那一節回 None(讀碼,沒實跑) \| | 補丁 check.py catalog_problems:rows 空則 return None |
| 44 | 預期值表 S14(L343) | \| 工作十八;w18 改壞 G1–G3 \| | \| 工作十八;w18 改壞 G1–G3(當時改壞的是本計劃補 `.cs` 的那兩處;現在那兩處是第 2 層的,這支測試落地後一開始就綠、釘既有行為。翻紅釘改成:落地時把 `_RULEPACK_SAMPLE_RE` 的 `.cs` 拿掉、或把 `node_home.ignore` 的 `.cs` 行拿掉,各應紅一條,結果記進 Verification) \| | 同條款 S14 |
| 45 | 預期值表 S16(L345) | \| S16 \| 型錄合入後 \| | \| S16 \| 〈告警型錄〉節補上後 \| | 同條款 S16 |
| 46 | 回退(L362) | 拿掉 16 支測試與型錄四列, | 拿掉 16 支測試與型錄的〈告警型錄〉節(四列;型錄檔本身是第 2 層的,留著), | 同範圍 5 型錄 |
| 47 | 回退(L363) | - `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs`:是本計劃補的、而且當時沒有別的 C# 規則包,就一起還原(跟 RETIRE-IF 的撤除清單同一條件)。 | - `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs`:**不還原、不動**(第 2 層的,`csharp-choice` 還在用;跟 RETIRE-IF 的撤除清單同一條)。S14 那支守衛測試算在 16 支裡,一起拿掉。 | scripts/test_lumos.py t_cs_choice_r1fix_single_defs 釘 .cs/.kt/.kts 都排除;拆掉 .cs 會讓第 2 層的測試紅 |
| 48 | 附錄 B 補丁(L405) | (相對舊版只改 SGC-4 訊息)。 | (相對舊版只改 SGC-4 訊息)。**現行補丁基底是舊主線 c555d354e,含 `scripts/lumos` 與 `.lumos/config.json` 兩段 `.cs` 樣本排除修改;主線(b8434b27a)已認 `.cs`,落地時那兩段不套、補丁要重切(本計劃不改那兩處)。** | 補丁 diff 前 14 行(.lumos/config.json)與 644-657 行(scripts/lumos) |
| 49 | 附錄 B 工作對照表(L417 後) |   \| w18 改壞 C1–C18、R1–R7、G1–G3、L1–L4、E1–E2、D1–D3 \| |   \| 工作二十七 \| 草稿 2(`Projects/CSharp資安靜態檢查_計劃`,另一份第 4 層計劃)的最小原型實跑:端點授權行為測試範本小專案 authtpl、SEC01、變體 V1(S19 引用) \| 報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w27/W27-report.md`,小專案 `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/authtpl/` \|<br>  \| 工作四十七 \| 設計稿預讀前掃:地基、資安、架構守衛三份稿的命中逐條處理,另跑 `lumos spec-gate` 與 `lumos lint` 試跑(含 ast-grep 找不到設定檔的 rc 6 探針) \| 報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w47/W47-REPORT.md`,輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w47/out/` \|<br>  \| 工作四十八 \| 依對方會談裁定補訊息長度上限 120 字(S20、實測 X1–X5),重產第 4、5 層補丁 \| 報告 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/W48-REPORT.md`,補丁與輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/`、`/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/` \|<br>  \| w18 改壞 C1–C18、R1–R7、G1–G3、L1–L4、E1–E2、D1–D3 \| | 三份報告開頭已讀:W27 為草稿 2 最小原型實跑、W47 為三份預讀 61 條命中處理、W48 為長度檢查先紅後綠;W47、W27 報告原目錄 634972713162 下查不到,改引 peer-reports 副本 |
| 50 | 附錄 C 標題(L421) | **C. 對現有程式的對照(主線複本 51b8c7b11,我用搜尋核對過名字存在;2026-12-06 在 c555d354e 重看過 `_RULEPACK_SAMPLE_RE`)** | **C. 對現有程式的對照(當時基準 51b8c7b11,我用搜尋核對過名字存在;2026-12-06 在 c555d354e 重看過 `_RULEPACK_SAMPLE_RE`;2026-12-07 在主線 b8434b27a 重新 grep,下列名字仍都在 `scripts/lumos`)** | grep -c 各名字於 scripts/lumos:_lint_wt_allow 5、_lint_wt_cfg_inside 5、_LINT_WT_MAX_FILES 5、_PITFALL_DIFF_TEST_PAT 15、_kt_toolchain_root 10、_cochange_excluded 8、_lint_sarif_claims 5(皆 >0);_stack_changed_ok 在 L70503 |
| 51 | 附錄 C(L425) | - `_RULEPACK_SAMPLE_RE`:主線 c555d354e 只有一個定義,只認 `.kt`、`.kts`;補丁多認 `.cs`。 | - `_RULEPACK_SAMPLE_RE`:主線 b8434b27a 只有一個定義(`scripts/lumos`,在 `_CHOICE_LANGS` 之後),副檔名是 `.kt`、`.kts` 加語言表衍生的各語言副檔名,已含 `.cs`(舊基準 c555d354e 只認 `.kt`、`.kts`,所以舊補丁才多認 `.cs`,現在不需要)。 | scripts/lumos 84754-84759 |
| 52 | 要人裁 第 8 項(L445) | 落地前用 `lumos impact --file` 確認第 2 層已合。 | 第 2 層已合進主線(2026-12-07 讀 `Systems/csharp規則包` 的 frontmatter 確認 `about_code` 列了 `SKILL.md`、`checks-catalog.md`),本項已因第 2 層合併而解決;落地前仍用 `lumos impact --file skills/csharp-idioms/SKILL.md` 看一次家沒被改。 | 同 lands_in a |
| 53 | 要人裁 第 9 項(L446) | 9. **型錄檔的協調順序。** 建議本計劃先合(自檢對型錄印「沒比對」),型錄檔合入時補四列,由那條 `by:2027-01-05` 的回頭條件盯。等對方先合會被卡住。 | 9. **型錄檔的協調順序(已因第 2 層合併而解決,內容改寫)。** 型錄檔 `checks-catalog.md` 已在主線、沒有〈告警型錄〉節,自檢對型錄印「沒比對」。現在不再有「誰先合」的卡關:本計劃落地時在既有檔新增〈告警型錄〉節與四列。剩下的順序問題:同一個提交把節補上,或先合規則包、之後再補節(期間自檢印「沒比對」,由 `by:2027-01-05` 那條回頭條件盯)。兩種都可行,請設計審裁,作者不預選。 | checks-catalog.md 現況;補丁 check.py 對沒有該節回「沒比對」 |
| 54 | 要人裁 第 10 項(L447) | 10. **`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore`:誰先改。** 照指示以主線為準。建議落地前一刻重看主線那兩行,別照補丁硬套。 | 10. **`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore`:誰先改(已因第 2 層合併而解決)。** 第 2 層已把兩處改成認 `.cs`,本計劃不改、撤除時也不動;現行補丁含那兩段修改,落地時不套、補丁要重切。S14 改寫成守衛測試,見驗收條款。 | 同範圍 4 |

## 二、動到決策的改動(交設計審席位看)

- 第 11 列「為什麼 L4 調研(L71)」:ls l4-keep/stop-hook-cs-rules/rules(13 份)、ls test-guard-cs/rules(10 份);grep -n '13 條' L4-report-security-arch-stophook.md → 第 671 行
- 第 12 列「PRIOR-ART(L73)」:kotlin-android/check.py L2028-2042;補丁 check.py message_problems;附錄 A 與補丁 SGC-5 訊息
- 第 13 列「RETIRE-IF 撤除清單(L77)」:scripts/lumos `_RULEPACK_SAMPLE_RE`(副檔名由 `_choice_lang_exts` 衍生,含 .cs);.lumos/config.json node_home.ignore 有 configs/ast-grep/*/samples/*.cs;scripts/test_lumos.py t_cs_choice_r1fix_single_defs
- 第 16 列「範圍 3 調研(L173)」:ls test-guard-cs/rules 得這 10 份;l4-keep/stop-hook-cs-rules/rules 13 份扣掉 3 條一般規則 = 10
- 第 17 列「範圍 3 表 草稿2(L180)」:ls docs/lumos-toolchain-knowledge/Projects | grep -i 資安 → 只有 Android資安靜態檢查補齊第二批/第三批
- 第 18 列「範圍 4(L185)」:scripts/lumos 定義處(sed -n 84757,84758p);.lumos/config.json 第 41 行;補丁 diff 的 scripts/lumos 與 .lumos/config.json 兩段
- 第 21 列「範圍 5 型錄(L192)」:grep -n '^## ' checks-catalog.md;kotlin-android/check.py `--choice-pack` 在 L2272、L2290 有用法
- 第 23 列「範圍 6(L194)b」:同 lands_in a
- 第 24 列「範圍 6(L196)」:Systems/kotlin規則包.md 第 144 行原文;scripts/lumos `_RULEPACK_SAMPLE_RE`
- 第 27 列「REVISIT when-status(L218)」:該節點不存在(ls Projects);換成帶日期的 REVISIT,日期 2027-01-31 照指示
- 第 33 列「實務隱患 樣本正則 第1列(L247)」:grep -n '^def _stack_changed_ok' = 70503;定義 = 84757
- 第 35 列「實務隱患 樣本正則 node_home(L255)」:.lumos/config.json 第 39-41 行
- 第 38 列「舊否決比對 樣本 WHY(L292)」:同範圍 4
- 第 40 列「條款 S14(L313)」:scripts/lumos `_RULEPACK_SAMPLE_RE`、`_stack_changed_ok`、`_cochange_excluded`;補丁 t_csharp_rulepack_sample_dir_skips_risk_scan(第 1129 行起)的斷言
- 第 41 列「條款 S16(L315)」:同範圍 5 型錄
- 第 42 列「條款 S16 manual(L315)」:同上
- 第 43 列「預期值表 S11(L340)」:補丁 check.py catalog_problems:rows 空則 return None
- 第 44 列「預期值表 S14(L343)」:同條款 S14
- 第 45 列「預期值表 S16(L345)」:同條款 S16
- 第 46 列「回退(L362)」:同範圍 5 型錄
- 第 47 列「回退(L363)」:scripts/test_lumos.py t_cs_choice_r1fix_single_defs 釘 .cs/.kt/.kts 都排除;拆掉 .cs 會讓第 2 層的測試紅
- 第 48 列「附錄 B 補丁(L405)」:補丁 diff 前 14 行(.lumos/config.json)與 644-657 行(scripts/lumos)
- 第 51 列「附錄 C(L425)」:scripts/lumos 84754-84759
- 第 52 列「要人裁 第 8 項(L445)」:同 lands_in a
- 第 53 列「要人裁 第 9 項(L446)」:checks-catalog.md 現況;補丁 check.py 對沒有該節回「沒比對」
- 第 54 列「要人裁 第 10 項(L447)」:同範圍 4

重點:
- 撤除清單與回退不再還原 `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs`(那兩處屬第 2 層,`t_cs_choice_r1fix_single_defs` 釘著)。
- 範圍 4、範圍 6、六處表、依據來源、舊否決比對、附錄 C 改成「主線已認,本計劃不改、只靠它」;現行補丁含那兩段修改,落地時不套、要重切。
- S14 測試(`t_csharp_rulepack_sample_dir_skips_risk_scan`)保留並改寫成守衛:驗本計劃的 `csharp/` 樣本目錄被排除、`csharp/check.py` 不被排除;落地時一開始就綠,翻紅靠拿掉第 2 層那兩處的 `.cs`(落地時要跑一次並記進 Verification)。預期值表 S14 列同步。
- 要人裁第 8、10 項標「已因第 2 層合併而解決」;第 9 項改寫成剩下的順序問題(同提交補節或先合再補),作者不預選。
- 範圍 5 型錄:由「另一位新增、本計劃只交付四列」改成「在既有型錄檔新增〈告警型錄〉節」,新增 S16 與 S11 的現況描述。
- 資安計劃的 `when-status` REVISIT 改成帶日期的 `REVISIT:2027-01-31`(原本 `[by:2027-03-05]`);`Projects/CSharp資安靜態檢查_計劃` 全改為純文字。
- 第 3 條(L4 調研位置、10 條測試防竄改規則)只加依據檔位置,未改任何裁定。
- PRIOR-ART 新增差異說明:Kotlin 要求分號與「改用/改成」、id 前綴 `kt-`;C# 不機檢分號與改法字樣。這是描述現況與留給設計審,沒補進範圍。
