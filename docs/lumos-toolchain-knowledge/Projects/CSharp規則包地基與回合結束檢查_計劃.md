---
type: project
status: done
created: 2026-12-05
updated: 2026-12-14
tags:
  - type/project
  - status/done
  - scope/guards-gates
lands_in:
  - Systems/csharp規則包
  - Systems/回合結束寫法檢查
  - Systems/linter精選目錄
  - Systems/kotlin規則包
related:
  - "[[Projects/CSharp後端平移總路線_計劃]]"
  - "[[Projects/Android寫法回合結束檢查與改檔前推列_計劃]]"
  - "[[Projects/CSharp檢查閘真的擋_計劃]]"
  - "[[Systems/kotlin規則包]]"
  - "[[Systems/test-guard]]"
  - "[[Verification/2026-12-08_CSharp停放規則樣本外量測]]"
---
# CSharp規則包地基與回合結束檢查_計劃(草稿,第 4 層之 1,修訂版二)

## 摘要

- **機制 3 個:**
  1. 工具鏈內建 C# ast-grep 規則包:接閘、覆核、停放三級,加樣本;自檢不另寫程式,走共用的 `configs/ast-grep/kotlin-android/check.py` 加新參數模式 `--alert-pack`(r1 a1);首批 4 條規則(接閘 1、停放 3),停放級含一條從選擇點型錄移來的交易規則(SGC-5);自檢另比「技能文件寫的告警代號」跟規則檔一致(這一版新增,S17)。
  2. 消費專案用 `.lumos/lint.json` 的 `cs` 鍵把接閘級接上新增告警閘,回合結束檢查在宣告檔提交之後自動生效(宣告檔沒提交或有改動的那一回合不檢查)。
  3. csharp-idioms 技能補接法;告警型錄在第 2 層維護的型錄檔 `checks-catalog.md` 裡新增一節〈告警型錄〉承接(型錄檔已在主線;檔頭「三張表、跟 Kotlin 同名三節」那句加節後不成立,範圍 5 一併改)。
- **實測過(原草稿 T1–T8,加工作十八的原型;工作代號與暫存路徑的對照見附錄 B):**
  - 原型補丁 19 檔,C# 子集 90 過 0 紅;逐道改壞 37 筆,36 筆翻紅,1 筆是等價分支已刪。
  - 編排者(派工並抽驗結果的主會談)在乾淨工作樹正向套用成功,自檢印「通過:3 條規則(接閘 1、覆核 0、停放 2)」;後來加交易規則(R7)後自檢印「4 條規則」。
  - ast-grep 0.51.2 對不存在的規則目錄報錯結束(rc 6);目錄在、沒有規則檔則回 0 筆。
  - 沒裝 ast-grep 時自檢 rc 2、印「找不到 ast-grep」,不印通過。
  - 2026-12-06 當時重對齊到主線 c555d354e(2026-12-07 的主線 HEAD 是 b8434b27a,已含第 2 層;下面的數字是舊基準點上的實測,第 2 層合併後沒重跑)並改成 `SGC-` 之後重跑:C# 子集 90 過 0 紅(只套這一層)、規則包子集 585 過 0 紅。
  - 2026-12-06 補 S17:把技能文件的代號改回舊前綴,加測試前 C# 子集照綠(153 過 0 紅),加測試後紅、還原後綠。
- **2026-12-06 依對方會談裁定再改(工作四十八):**
  - 規則包分工照 Kotlin 前例:第 2 層 `csharp-choice/`、第 4 層 `csharp/`,同一篇家筆記 `Systems/csharp規則包`(第 2 層開),本計劃不另開節點。
  - 訊息長度上限 120 字(新條款 S20、先紅測試 `t_csharp_rulepack_message_length`;r1 後共用 Kotlin 自檢既有的 `MSG_MAX`,不另寫一份);SGC-5 訊息縮到 120 字;補丁重產,第 5 層的 SGC-4 訊息也縮到 116 字。
- **r1 設計審折入(2026-12-07,見〈審計修正紀錄〉):** 自檢改共用 `kotlin-android/check.py` 加參數模式(a1);空 catch 規則只抓一般型別(c1);規則層 `ignores` 排除建置產物(s1);撤除與回退逐檔列(r1)等 28 條,折入點見該節。
  - 共用 `check.py` 的新參數(都只在 `--alert-pack` 下讀,預設不變):`--alert-pack`、`--rules`、`--id-prefix`、`--code-prefix`、`--catalog`、`--catalog-section`、`--skill`、`--fp-must-hit`、`--require-ignores`,沿用既有的 `--sg`。
  - 規則檔的 `ignores` 只列產生碼的檔名八項:`**/*.g.cs`、`**/*.g.i.cs`、`**/*.generated.cs`、`**/*.designer.cs`、`**/*.Designer.cs`、`**/TemporaryGeneratedFile_*`、`**/*.AssemblyInfo.cs`、`**/*.AssemblyAttributes.cs`(只用檔名、不用目錄名:ast-grep 拿整條絕對路徑比 glob,目錄名 glob 會被祖先目錄命中,專案放在叫 bin 或 obj 的目錄底下時整條規則靜默失效(代碼審 r1 c1);建置資料夾靠消費專案的 `.gitignore`;設計審 r1 s1 原本的四項含目錄名,已作廢);好例已知誤報樣本是 `samples/good/cs-task-result/review-fp-ActionResult.cs`。
  - 技能檔補 `FooTests.cs` 這類 C# 慣用名不算測試路徑;同目錄其他設定檔放行的現況由 S25 釘住;回退後跑 `lumos lint-check --smoke`(`--smoke`)。
- **這一版(修訂版二)相對修訂版一:**
  - 告警代號前綴 `SGC-` 從提案改成定案:補丁已改名(CS-1..3 → SGC-1..3;第 5 層的指標規則用 SGC-4)。
  - 新增條款 S17 與先紅測試 `t_csharp_idioms_skill_codes_match_rules`:技能文件寫的代號要跟規則檔一致,判準放進共用 `check.py`(`--alert-pack` 模式帶 `--skill`)。
  - 技能檔小節的 `cs-empty-catch` 後面標上型錄代號 SGC-1(S17 的真實比對對象)。
  - 〈實務隱患〉列出 `_RULEPACK_SAMPLE_RE` 多認 `.cs` 會碰到的地方(grep 確認)。
  - 〈舊否決比對〉改成 2026-12-06 當時在 c555d354e 的圖譜實查(第 2 層合併後沒重查)。
- **修訂版一相對原草稿的大改:**
  - 告警代號前綴由 `CS-` 改成 `SGC-`(理由見範圍 2)。
  - 預期值表 S2 改寫(原寫法不成立)。
  - 「空 catch 是 csharp-idioms 既有條款」這條依據刪掉(不成立)。
  - S13 由人工改綁測試。
  - 新增已知漏報、帶篩選條件的空 catch、白名單只看目錄、測試路徑不掃四件事的處理。
- **拿不準:**
  - `cs-empty-catch` 同批調參後 12 筆(形狀命中,不是「該不該擋」的判斷;舊規則的數字,新規則落地時重量):升級線是 `[[Projects/規則包覆核兩級接新增告警閘_計劃]]` d3(誤報一成以下、判到 10 處以上),新規則(r1 c1:只命中沒寫型別或型別是 `Exception`/`System.Exception`、且沒有 `when` 篩選的空 catch)要重量才知道過不過;樣本只來自四個專案。這一版升不升寫成兩案交設計審(要人裁第 2 項)。
  - `SGC-` 跟第三方分析器撞不撞,只查到微軟自己的前綴,第三方沒查到。
  - 型錄檔 `skills/csharp-idioms/checks-catalog.md` 已由第 2 層合入主線,但沒有〈告警型錄〉節,(落地前的狀況;本計劃已補那一節。代碼審 r1 c3 之後 `--catalog-section` 明給的節不在改算問題、rc 1,不再有「沒比對」這句輸出。)
  - 共用 `kotlin-android/check.py` 加參數模式的風險是動到 Kotlin 自檢;用預設值讓 Kotlin 行為完全不變,並以 S21 守「Kotlin 自檢輸出不變」(r1 a1)。
  - 新測試只在本機 ast-grep 0.51.2 跑過,CI 是 0.51.1。
  - S17 只比「`規則 id`(型錄代號 SGC-n)」這種寫法與文件裡出現的 `SGC-數字`;文件用別的說法提代號(例如表格裡只寫數字)比不到。


`lands_in` 裡的 `Systems/csharp規則包` 是第 2 層開的,已在主線(`status: doing`,`about_code` 已列 `SKILL.md`、`checks-catalog.md` 與 `csharp-choice/` 底下的檔;舊基準點 c555d354e 沒有這篇)。2026-12-06 對方會談裁定:照 Kotlin 的前例分兩個目錄、同一篇家筆記,本計劃第 4 層的新檔用 `lumos append` 加進那篇的 `about_code`,不另開節點(見〈為什麼〉、範圍 6)。`lands_in` 裡的 `Systems/kotlin規則包` 是為了更新它講樣本目錄排除的那一行(範圍 6;該行現在寫「只認 `.kt/.kts`」,跟 `scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 現況不符);程式註解也指向這篇;開工前用 `lumos impact` 再確認一次。`skills/csharp-idioms/SKILL.md` 的家:依同一裁定,第 2 層的 `Systems/csharp規則包` 的 `about_code` 已列它(現況:主線上已有這篇,2026-12-07 讀該筆記 frontmatter 確認;工作二十八當時在 c555d354e 的 `Systems/` 搜過沒有命中),見要人裁第 8 項。原草稿的 `Systems/lint-new-gate` 拿掉:原型沒改那一塊的程式,只加測試。

## 白話

AI 每回合收工時,工具會拿一把很快的尺(ast-grep)量這回合改過的檔,新冒出來的壞寫法當場擋下叫它改。Kotlin 已經有這把尺,C# 還沒有。這份計劃替 C# 做一把:第一批只放一條量過的刻度(空的 catch),另外三條先放抽屜(停放級),量夠了再拿出來。鉤子與白名單一行都不改。

## 為什麼

- 總路線第 4 層寫明「C# ast-grep 規則包接回合結束掛鉤」。當時(主線複本 51b8c7b11、c555d354e)`configs/ast-grep/` 底下只有 `kotlin-android`、`kotlin-choice`,沒有 C# 的包;現在(2026-12-07,b8434b27a)多了第 2 層的 `csharp-choice/`(選擇點規則),仍沒有告警規則的 `csharp/`,本計劃要補的正是這一包。
- 跟第 2 層的分工(2026-12-06 對方會談裁定,兩邊不重疊):照 Kotlin 的前例——`configs/ast-grep/kotlin-choice`(選擇點規則)與 `configs/ast-grep/kotlin-android`(告警規則與 `check.py`)兩個目錄,都歸 `Systems/kotlin規則包` 管。C# 對照:第 2 層蓋 `configs/ast-grep/csharp-choice`(選擇點規則、樣本)並新開了 `Systems/csharp規則包`(已合入主線;`about_code` 列 `csharp-choice` 底下全部檔、`skills/csharp-idioms/checks-catalog.md`、`skills/csharp-idioms/SKILL.md`;型錄自檢共用 `kotlin-android/check.py` 的參數化讀表 `--choice-pack`);第 4 層(本計劃)蓋 `configs/ast-grep/csharp`(新增)(告警規則與樣本;**不放自己的自檢程式**,自檢走共用的 `configs/ast-grep/kotlin-android/check.py` 加 `--alert-pack` 參數模式,r1 a1),並接上回合結束檢查與新增告警閘。總路線第 4 層那列寫的「依賴第 2 層的規則包」,意思是依賴那篇節點與 `SKILL.md` 的〈選擇點〉節已經存在(現況:都已在主線,`SKILL.md` 依序是〈機檢接線〉、〈檢查閘接法〉、〈選擇點〉);本計劃在 `SKILL.md` 加的〈機檢接線〉段落不能撞〈選擇點〉。總路線那句不用改。
- 回合結束只准跑 ast-grep(白名單 RULE),所以這一道只能靠規則包,不能靠分析器。
- 第 4 層調研(原草稿之前那一次 C# 第 4 層調研,留下三條一般規則與 10 條測試防竄改規則;原草稿 `/private/tmp/claude-501/s/634972713162/scratchpad/w9/W9-L4-plan-drafts.md` 稱它「L4 調研」,調研產物本身的位置,原草稿沒查到;2026-12-07 補查,依據檔位置:調研報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/L4-report-security-arch-stophook.md`(第 671 行起寫 13 條規則,其中 10 條取自 `test-guard-cs/rules/`、3 條一般規則),規則檔 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/l4-keep/stop-hook-cs-rules/rules/`(13 份)與 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/test-guard-cs/rules/`(10 份);原草稿寫的 `/private/tmp/claude-501/s/634972713162/scratchpad/l4/c/agrules/rules/` 這次沒再查)留下的三條一般規則,一條本身壞掉(非空 catch 也命中),一條幾乎全誤報。直接接閘會冤枉人。

PRIOR-ART: 借 Kotlin 規則包的骨架(`configs/ast-grep/kotlin-android/`:分級目錄各一份設定檔、每條規則一個樣本子目錄、`check.py`、「先停放、樣本外誤報低於一成才升」),**自檢程式直接共用** `kotlin-android/check.py`(r1 a1:`Systems/csharp規則包` 的 WHY 不選「替 C# 另寫一支自檢程式」;第 2 層的 `--choice-pack` 已走同一條路),在它上面加參數模式 `--alert-pack`,C# 告警包目錄裡不放 `check.py`。刻意不同的兩處:Kotlin 是四級(`rules`、`rules-review`、`rules-hints`、`rules-unwired`),這裡不開提示級、只有三級(沒有要放的規則);Kotlin 依主題分檔、一檔多條,這裡一條規則一個檔、id 等於檔名(好比對、好改壞;共用 `check.py` 以規則 id 為單位檢查,不依檔案粒度,所以兩種粒度都能跑,r1 a3 放行)。已知誤報好例沿用 Kotlin 的 `review-fp-` 前綴(r1 a2);Kotlin 的 `review-fp-` 只豁免、不強制命中,C# 要「一定被停放級命中」的語意(誤報修好了自檢會叫人改名,不會留著過期的豁免),由共用 `check.py` 的新參數 `--fp-must-hit` 開(預設關,Kotlin 不變)。Kotlin 自檢另要求 id 以 `kt-` 開頭、訊息含分號且寫「改用」或「改成」:這三項在 `--alert-pack` 模式由參數決定(`--id-prefix cs-`;分號與「改用/改成」C# 照 Kotlin 一樣查,首批規則訊息實際都含,不另開豁免參數——編排者 r1 收貨時裁,依使用者「無人值守，你代簽」授權代裁,待使用者複核)。目錄對應嚴重度(`rules/` 只收 error/warning、`rules-review/` 只收 info、`rules-unwired/` 收各級,Kotlin 的 `_DIR_SEVERITY`)C# 包一併適用(r1 a4)。接法照抄 Android 回合結束檢查那條路(`lint.json` 加白名單),不新造機制。代號前綴參考微軟〈Choose diagnostic IDs〉:前綴要專案專屬、不要兩個字母(只看搜尋摘要)。

RETIRE-IF: 連續 8 週 C# 專案的回合結束檢查零擋下(量法見下:同時看 `stop-lint` 擋下與推送前 `lint-new` 的 C# 擋下,且同期鉤子 timeout/error 與 deliberate〔沒檢查〕要低,否則不算零擋下,是沒檢查到),或 `lumos lint-waive` 放行數多過修正數 → 接閘級規則降回停放級並檢討。.NET SDK 出了單檔秒級的分析器執行方式 → 改用分析器,自寫規則撤掉。
- **量法:** 治理帳的 `stop-lint` 閘(已登記在 `_KNOWN_GATES`)每次擋下記一筆(批次、條數、prompt_id),不記規則名、也不記語言或哪個包(讀碼 `_lint_new_record_stop_block`)。C# 專案同時看三樣:`stop-lint` 擋下次數、推送前 `lint-new` 的 C# 擋下次數、同期鉤子 timeout/error 與 deliberate(沒檢查)次數;後者高時「零擋下」不成立(只是沒檢查到;例如沒有 `.gitignore` 排除 `obj/`、`bin/` 時 50 支上限被建置產物吃掉)。規則層級的去留看 `lumos lint-waive --list` 的放行紀錄與提交歷史。Kotlin 與 C# 混用的專案光看治理帳分不開,要分得在 extra 加規則清單(另開,不在本計劃)。
- **撤除清單(逐檔列,不再「整個目錄刪」;r1 r1):** 先撤第 5 層(第 5 層已疊上時,`rules-unwired/cs-metriccollector-null-scope.yml`、它的樣本與 `samples/bad/cs-metriccollector-null-scope/` 底下的 `known-miss-` 檔屬第 5 層,先由第 5 層撤、本層不碰)。本層自己的檔:`configs/ast-grep/csharp/` 底下的 `sgconfig.yml`、`sgconfig-review.yml`、`sgconfig-unwired.yml`、`rules/cs-empty-catch.yml`、`rules-review/.gitkeep`、`rules-unwired/cs-async-void.yml`、`rules-unwired/cs-task-result.yml`、`rules-unwired/cs-transactionscope-suppress-in-async.yml`、`samples/bad|good/` 底下這四條規則的子目錄;撤完目錄空了才刪目錄。共用 `kotlin-android/check.py` 的 `--alert-pack` 參數模式(含 `--fp-must-hit`、`--require-ignores` 等新參數)只撤本計劃加的部分、Kotlin 預設行為不動(撤除後 S21 仍要綠)。技能檔〈回合結束檢查〉小節、型錄的〈告警型錄〉節(`SGC-` 各列)、26 支測試(16 支原有加設計審 r1 新增 6 支、代碼審 r1 修補新增 4 支)、本計劃加進 `Systems/csharp規則包` 的 `about_code` 項與補的行(那篇是第 2 層開的,只撤本計劃加的部分,節點本身留著;用 `lumos remove` 移除 about_code 項、`lumos summary-line` 等指令處理摘要行)。改到 `scripts/test_lumos.py`,撤除也要 `anchor approve`。`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs` **不在撤除清單**:這兩處現在屬第 2 層(`csharp-choice` 靠它們,`t_cs_choice_r1fix_single_defs` 釘著),本計劃不改它們、撤除時也不動;本計劃只加一支守衛測試(S14),它算在 26 支測試裡、撤除時一起拿掉。**反向相依:**第 2 層的 `.cs` 樣本排除(`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs`)若被撤,本層要先撤,否則 `csharp/samples/` 的壞寫法樣本會被當產品碼掃(S14 會紅)。

## 實測

**原草稿的實測(2026-12-05,`/private/tmp/claude-501/s/634972713162/scratchpad/w9/work/`):**

| 編號 | 做了什麼 | 結果 |
|---|---|---|
| T1 | `lint.json` 宣告 `cs` 用 C# 包,回合內新增一處空 catch 與一處 async void,跑 `lint-new --worktree --since … --json` | blocked,報新增兩條(當時兩條都放接閘);既有空 catch 不報;`tests/` 底下不掃;約 2.1 秒 |
| T2 | 真的跑 `stop-lint-hook.py` | 第一次回 `decision: block`、理由含規則名與放行指令,3.0 秒;同批第二次不擋,1.9 秒 |
| T3 | 只改 `.csproj` | `no-files`,安靜通過 |
| T4 | 刪掉一支 `.cs` | `no-files` |
| T5 | 新增 40 支 | blocked 80 條,約 1.8 秒 |
| T6 | 新增 60 支(都是 `.cs`) | `not-checked`,類別 deliberate(超過 `_LINT_WT_MAX_FILES` 的 50;上限算這回合改的所有檔,不分語言,`.md`/`.json` 等除外,r1 s2) |
| T7 | 一檔多條規則,`--format sarif` | 單一份 SARIF 2.1.0,`_lint_sarif_claims` 讀得進 |
| T8 | 四個開源專案共 1973 支 `.cs` | 見下表 |

| 規則 | 修前 | 修後 | 判定 |
|---|---|---|---|
| `cs-empty-catch` | 67 筆,多為非空 catch | 同批調參後 12 筆(形狀命中,不是該不該擋的判斷;舊規則的數字,新規則落地時重量) | 舊規則下看似過 d3 的升級線;r1 c1 改規則後要重量;接閘或延後見要人裁第 2 項兩案 |
| `cs-async-void` | 9 筆,全是 MAUI 或事件處理 | 2 筆,沒逐筆判 | 停放 |
| `cs-task-result` | 26 筆,抽 14 筆幾乎全誤報 | 沒修(形狀分不出) | 停放 |

**工作十八的原型:**

| 編號 | 做了什麼 | 結果 |
|---|---|---|
| P1 | 補丁 19 檔(+982 −2),套在 9ebab2899 | `-k csharp` 先紅 15 過 24 紅,後綠 90 過 0 紅 |
| P2 | 逐道改壞 37 筆 | 36 筆紅;C17 是等價分支,已刪 |
| P3 | 16 組既有子集 | 全 0 紅(`rulepack` 585、`lint_new` 290、`nodehome` 729 等) |
| P4 | 覆核設定指到不存在的目錄 | ast-grep rc 6 報錯結束;放 `.gitkeep` 後回 0 筆 |
| P5 | 好例放 `ActionResult.Result` | 未修的 `cs-task-result` 一定命中,放不進「三級都 0」 |
| P6 | `catch { /* a **/ }` | 不命中(漏報);編排者親手重現 |
| P7 | `catch (Exception) when (X()) { }` | 命中 |
| P8 | PATH 指到空目錄跑自檢 | rc 2,印「找不到 ast-grep」 |
| P9 | 編排者在 51b8c7b11 套補丁 | 技能檔那段衝突;排除後其餘 18 支套得上 |
| P10 | 工作二十八把技能檔那段手動貼在〈機檢接線〉節尾、改兩句 | 套得上;連同它的規則 `-k csharp` 153 過 0 紅 |

**2026-12-06 重對齊與補 S17(工作三十四、四十三,主線 c555d354e):**

| 編號 | 做了什麼 | 結果 |
|---|---|---|
| R1 | 第 4 層補丁重對齊到 c555d354e、代號改 `SGC-` | 只有技能檔一處衝突;`-k csharp` 90 過、`-k rulepack` 585 過,都 0 紅 |
| R2 | 第 4、5 層都套上,把技能文件的 `SGC-4` 改回 `CS-4`(加測試前) | `-k csharp` 153 過 0 紅:文件寫錯代號沒有測試會紅 |
| R3 | 補 `check.py` 的 `skill_problems` 與測試、技能檔標 SGC-1 之後,只套第 4 層 | 新測試 9 過、`-k csharp` 99 過、`-k rulepack` 585 過、外部差異驅動守衛 87 過,都 0 紅;再加交易規則(R7)後 9、106、592、87 過,都 0 紅 |
| R4 | 只套第 4 層,把文件的 SGC-1 改回 CS-1 | 新測試紅 2 條、`t_csharp_rulepack_samples` 紅 2 條(自檢也報);還原後 99 過 0 紅 |
| R5 | 兩層都套,重做 R2 的改壞 | 新測試紅、整包自檢紅;還原後綠 |
| R6 | 把比對邏輯逐道改壞(只比數量、不比標註代號、不比多寫的代號、不查 id、`check()` 沒接、括號只認半形) | 每道都有斷言紅;「不比少寫的代號」那道沒紅,查出是等價分支、已刪 |
| R7 | 加交易規則 SGC-5 與樣本(從選擇點型錄移來),逐道改壞規則條件 | 自檢「4 條規則」通過;6 道改壞第一輪 5 紅,頭錨那道補對照後紅 |
| R8 | net9.0 小程式跨 await 各跑 50 次 | Suppress 丟 `InvalidOperationException` 16 次、Enabled 0 次 |

**工作四十八(2026-12-06,依裁定補長度檢查;工作樹 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/wt`,停在只套第 4 層的狀態):**

| 編號 | 做了什麼 | 結果 |
|---|---|---|
| X1 | 加 `t_csharp_rulepack_message_length`、改程式前跑 | 3 過 3 紅(SGC-5 125 字、`MSG_MAX` 不存在、121 字沒被報) |
| X2 | `check.py` 加 `MSG_MAX = 120` 與判斷、SGC-5 訊息縮到 120 字 | 新測試 6 過 0 紅;自檢「4 條規則」通過 |
| X3 | 改壞:上限改 200 / 拿掉判斷 | 各紅 2 條 / 1 條;還原後雜湊回原值 |
| X4 | 子集(只套第 4 層) | `-k csharp_rulepack` 73 過 0 紅、`-k csharp_idioms` 16 過 0 紅 |
| X5 | 疊第 5 層 | SGC-4 124 字被新檢查擋(3 紅);縮到 116 字後 `-k csharp_rulepack` 115 過、`-k csharp_idioms` 40 過,都 0 紅;自檢「5 條規則」通過 |

**r1 折入後沒重測的:** 共用 `check.py` 的 `--alert-pack` 模式、新版 `cs-empty-catch`(只抓一般型別、不抓帶 `when`)、規則層 `ignores`、S21–S26 都還沒實作、沒實跑;上面 P1–X5 的數字是舊版「C# 自寫 `check.py`」補丁的結果,r1 後補丁要重切、重跑。

**沒測:** Codex 的 Stop 鉤子、Windows 路徑、CI(ast-grep 0.51.1)上的新測試、全套測試(只跑了子集)、`cs-async-void` 那 2 筆的真假。

## 範圍

1. **新增規則包目錄 `configs/ast-grep/csharp/`(新增),自檢改走共用的 `configs/ast-grep/kotlin-android/check.py` 加參數模式(r1 a1)**(骨架借 `kotlin-android/`,刻意不同的兩處見 PRIOR-ART;選擇點規則在第 2 層的 `configs/ast-grep/csharp-choice/`,不在這裡;**C# 告警包目錄裡不放 `check.py`**,S23 守)
   - 三份設定檔:`sgconfig.yml` 只載 `rules/`(接閘);`sgconfig-review.yml` 載 `rules-review/`;`sgconfig-unwired.yml` 載 `rules-unwired/`。提示級不開。
   - `rules-review/` 目前沒有規則,放一支 `.gitkeep` 讓目錄存在(P4)。
   - 樣本每條規則一個子目錄:`samples/bad/<規則>/`、`samples/good/<規則>/`。
   - 好例裡 `review-fp-` 開頭的檔(Kotlin 的慣例前綴,r1 a2)是「寫法是對的、卻會被停放級命中」的已知誤報。在 `--alert-pack --fp-must-hit` 下它一定要被停放級命中,且不准被接閘或覆核級命中;其餘好例三級都 0 命中(P5)。
   - **共用 `check.py` 加參數模式 `--alert-pack`**(跑法:`python3.14 configs/ast-grep/kotlin-android/check.py --alert-pack --rules configs/ast-grep/csharp --id-prefix cs- --code-prefix SGC- --catalog skills/csharp-idioms/checks-catalog.md --catalog-section 告警型錄 --skill skills/csharp-idioms/SKILL.md --fp-must-hit --require-ignores`;沿用既有的 `--sg`、`--json`):
     - 參數與預設值:`--alert-pack`(開模式;不帶就是現在的 Kotlin 整套自檢,輸出一個字都不變)、`--rules <包目錄>`(必給)、`--id-prefix`(預設 `kt-`)、`--code-prefix`(預設 Kotlin 現行的型錄代號樣式)、`--catalog`、`--catalog-section`(預設 Kotlin 現行節名)、`--skill`(不給就不比技能文件)、`--fp-must-hit`(預設關)、`--require-ignores`(預設關)。分號與「改用/改成」在 `--alert-pack` 下照 Kotlin 一樣要求,不設參數。缺必給的、值重複、或在 `--alert-pack` 下給了跟 Kotlin 預設完全相同的前綴組合,以 2 結束並印用法(照 `--choice-pack` 的 `_argv_values` 做法)。
     - **預設值讓 Kotlin 行為完全不變**:新參數只在 `--alert-pack` 下讀;Kotlin 整套自檢與 `--choice-pack` 的程式路徑不動。條款 S21 與先紅測試 `t_kotlin_rulepack_check_unchanged_by_alert_pack` 守「Kotlin 自檢輸出不變」。
     - 在 `--alert-pack` 模式檢查八件事:
       - 規則 id 不重複、以 `--id-prefix`(C# 是 `cs-`)開頭、等於檔名;訊息以型錄代號開頭;訊息含分號與「改用/改成」(照 Kotlin 一樣查)。
       - 目錄對應嚴重度(Kotlin 的 `_DIR_SEVERITY`,r1 a4 併入):`rules/` 只收 error/warning、`rules-review/` 只收 info、`rules-unwired/` 收各級;放錯目錄報問題。條款 S24。
       - (2026-12-06 依裁定新增)訊息不超過 120 字:共用既有的 `MSG_MAX = 120`(不另寫第二份、同一個數、同一種算法 Python 的 `len`);訊息在兩處各被截一次、都是 120 字:新增告警閘解析 SARIF 的 `_lint_sarif_text`(寫死 `text[:120]`)與擋下訊息輸出的 `_LINT_MSG_SHOW`(文字與 JSON 輸出都用它);鉤子 `_reason` 自己不截訊息、只印上游截過的,超過的尾巴看不到。條款 S20。
       - 壞例每條規則至少命中一次;好例照上面 `review-fp-` 的規則。
       - 三級設定各自載到的規則跟目錄一致。
       - 每條規則檔(只在 `--require-ignores` 下)都要帶規則層 `ignores`,至少含這八項產生碼檔名:`**/*.g.cs`、`**/*.g.i.cs`、`**/*.generated.cs`、`**/*.designer.cs`、`**/*.Designer.cs`、`**/TemporaryGeneratedFile_*`、`**/*.AssemblyInfo.cs`、`**/*.AssemblyAttributes.cs`(設計審 r1 s1 加 `ignores`;代碼審 r1 c1 把清單改成只用檔名;依據 https://ast-grep.github.io/reference/yaml.html 規則層 ignores 與 Roslyn 認產生碼的檔名慣例 https://github.com/dotnet/roslyn/blob/main/src/Compilers/Core/Portable/SourceGeneration/GeneratedCodeUtilities.cs)。條款 S22、S27。
       - `--catalog-section` 明給的〈告警型錄〉節型錄裡沒有時算問題、以 1 結束(代碼審 r1 c3;原本印一行「沒比對」放行,節名打錯時這半邊檢查會靜默消失)。有那一節時:讀表走共用的 `section_table`(欄位數跟表頭不同的列會報),每條代號要有一列、「規則 id」要是規則檔裡訊息開頭為該代號的那條規則、「級別」要等於規則所在目錄(`rules/` 接閘、`rules-review/` 覆核、`rules-unwired/` 停放)、出處欄不空。條款 S11、S28。
       - `--skill` 給了時:規則包每一條規則都要在技能文件標成「`規則 id`(型錄代號 X)」(條款 S29)。`--catalog`、`--skill` 明給的檔不在或不是 UTF-8 都算問題、以 1 結束,報成一行「誰: 問題」、不噴 traceback(代碼審 r1 c3、c4)。
       - 技能文件(`--skill`)寫的代號跟規則檔一致:文件裡出現的 `SGC-數字` 集合,要等於文件用「`規則 id`(型錄代號 SGC-n)」標註的那些規則在規則檔裡的代號集合;標註的代號要等於那條規則訊息開頭的代號、標註的 id 要存在。括號全形半形都認;技能文件不在時不比。函式 `skill_problems`(共用,在 `check.py`),`--alert-pack` 跑到。條款 S17。
   - 判準一律住在共用 `check.py`,測試只呼叫它(照 Kotlin 包的舊決定,見〈舊否決比對〉)。
   - 沒裝 ast-grep、掃描失敗,都以非零結束,不印通過。
2. **告警代號前綴用 `SGC-`(定案,補丁已改)**
   - 理由:
     - `CS-` 已被選擇點型錄用掉(主線 `skills/csharp-idioms/checks-catalog.md` 的列號是 CS-1…CS-75,其中 CS-49、57、66、69、70、71 是空號、不補位不重用;2026-12-07 對該檔 grep `CS-[0-9]+` 核對,最大是 CS-75、沒有 CS-76)。
     - `CA` 是官方分析器的前綴(微軟文件,只看搜尋摘要)。C# 編譯器自己的錯誤也是 `CS` 加數字,主線技能檔就寫著 `CS2001`、`CS5001`。
     - `SGC` 取自 ast-grep 的簡稱 sg(設定檔就叫 `sgconfig.yml`)加 C#。
     - 字串裡不含 `CS-`、`CA-`,別人用不帶邊界的樣式搜也不會誤中。這是我不提 `LCS-`、`SGCS-` 的原因。
   - 對照(2026-12-06 補丁已改):CS-1 → SGC-1(`cs-empty-catch`)、CS-2 → SGC-2(`cs-async-void`)、CS-3 → SGC-3(`cs-task-result`);第 5 層指標規則 `cs-metriccollector-null-scope` 用 SGC-4。微軟的 `CS`、`CA` 直接接四位數(`CA1031`、`CS2001`)是編譯器與分析器的代號,不動。
   - 改到的地方:共用 `check.py` 的 `--code-prefix` 參數(`SGC-`)、三條規則的訊息、`t_csharp_rulepack_messages_cite_catalog` 的夾具與期望、型錄四列(SGC-1、2、3、5)、技能檔小節(`cs-empty-catch` 後面標 SGC-1)。
   - 規則 id 的小寫 `cs-` 前綴不改:**它是規則 id,不是告警代號**;是檔名、樣本目錄名、放行紀錄裡的規則名,自檢也硬性要求 id 以 `cs-` 開頭(共用 `check.py` 的 `--id-prefix cs-`;要人裁第 1 項)。
   - SGC-5 給從選擇點型錄移來的交易規則(範圍 3);下一條從 SGC-6 起編。
3. **首批規則分級**
   - `rules/cs-empty-catch.yml`:接閘,代號 SGC-1(要人裁第 2 項 A 案;B 案改放 `rules-unwired/`,見那一項)。**只命中「沒寫型別」(`catch { }`)與「型別是 `Exception` 或 `System.Exception`(有無變數名)」、且沒有 `when` 篩選條件的空區塊**(r1 c1);具體型別(例 `OperationCanceledException`)與帶 `when` 的不命中。只有空白、註解的區塊算空,這是刻意的。訊息跟規則一致,例:「[SGC-1]接住所有例外的空 catch 把錯誤吞掉;改成記錄後重拋,或只接處理得了的型別」。**已知漏、不處理**(r1 c2/e1,寫進技能檔與實務隱患):區塊裡只有 `;`、巢狀空區塊 `{ { } }`、被 `#if` 包住的空區塊。
   - `rules-unwired/cs-async-void.yml`:停放,SGC-2。
   - `rules-unwired/cs-task-result.yml`:停放,SGC-3;檔頭註明形狀分不出同名屬性。
   - `cs-empty-catch` 的區塊正規式把區塊註解那段改成吃得下連續星號(`/\*([^*]|\*+[^*/])*\*+/`),補上 P6 的漏報(要人裁第 3 項;r1 c2/e1 折入,正規式已在 Python 以 `/***/`、`/* a **/`、`/** x **/` 驗過;2026-12-07 編排者以 ast-grep 實跑規則本體,`/* a **/` 命中)。
   - 帶 `when` 篩選條件的空 catch **不算命中**(r1 c1;P7 當時量到的「命中」是舊規則的行為,改掉):理由是 CA1031 只抓一般型別(https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1031),取消例外建議用 `when` 篩選(https://docs.particular.net/nservicebus/cancellation-and-catching-exceptions);要人裁第 4 項已裁。
   - **每條 C# 告警規則檔都帶同一份規則層 `ignores`**:`**/*.g.cs`、`**/*.g.i.cs`、`**/*.generated.cs`、`**/*.designer.cs`、`**/*.Designer.cs`、`**/TemporaryGeneratedFile_*`、`**/*.AssemblyInfo.cs`、`**/*.AssemblyAttributes.cs`(設計審 r1 s1;代碼審 r1 c1 改成只用檔名;依據 https://ast-grep.github.io/reference/yaml.html 與 https://github.com/dotnet/roslyn/blob/main/src/Compilers/Core/Portable/SourceGeneration/GeneratedCodeUtilities.cs;條款 S22、S27,共用 `check.py` 的 `--require-ignores` 守,測試斷言每個規則檔都帶)。只用檔名、不用目錄名:ast-grep 拿整條絕對路徑比 glob,目錄名 glob 會被祖先目錄命中,專案放在叫 bin 或 obj 的目錄底下時整條規則靜默失效(代碼審 r1 c1);建置資料夾靠消費專案的 `.gitignore`。ast-grep 的 glob 分大小寫(Roslyn 不分;0.51.2 實跑),所以 designer 列兩種寫法,`.Generated.cs`、`.G.cs` 這類大小寫不略過。專案自己的 `obj/`、`bin/` 底下一般檔名的 `.cs` 會被掃(釘現況)。`_stack_changed_ok` 因為被風險分級共用,不改。
   - `cs-async-void` 只管**方法宣告形式**的 `async void`;區域函式、lambda、匿名委派裡的 `async void` 不處理(已知漏);參數名叫 `sender` 的方法被當事件處理器(放行)、自訂委派簽章會誤報,各釘一例(r1 c3/e3,條款 S5)。
   - `cs-task-result` 訊息明寫只抓 `.Result`;`GetAwaiter().GetResult()`、`.Wait()`、`?.Result` 列已知漏(r1 e2,條款 S26)。
   - 第 4 層調研(見〈為什麼〉)留下的 10 條測試防竄改規則不收(見〈舊否決比對〉)。依據檔位置:`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/test-guard-cs/rules/`(cs-async-void-test、cs-const-assert、cs-ifdef-test、cs-nonpublic-class、cs-nonpublic-test、cs-orphan-assert、cs-runtime-skip、cs-skip-attr、cs-swallow、cs-trait 共 10 份),報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/L4-report-security-arch-stophook.md` 第 671 行。
   - 本計劃只管規則包的地基與首批 4 條。第 5 層的 `cs-metriccollector-null-scope`(SGC-4,工作二十八加的、只對測試碼有意義)也放進這個包的停放級,它的去留歸第 5 層計劃(第 5 層補丁 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/w48-l5-otel-on-l4.patch` 的 `rules-unwired/cs-metriccollector-null-scope.yml`)。
   - **從 C# 選擇點型錄移來的兩項(2026-12-06 對方會談裁:不是兩邊都合法的業務選擇,交第 4 層靜態規則包):**

     | 項目 | 處理 | 依據 | 現況 |
     |---|---|---|---|
     | `TransactionScopeAsyncFlowOption.Enabled` 換成 `Suppress` | 新增停放級規則 `rules-unwired/cs-transactionscope-suppress-in-async.yml`,代號 SGC-5:async 方法、async 區域函式、async lambda 裡明寫 `Suppress`(含完整命名空間)就報 | 官方 API 頁:Suppress 是「交易不跨執行緒續跑流動」,也是不給選項時的預設。實測(net9.0):跨 await 用 Suppress 50 次有 16 次在 Dispose 丟 `InvalidOperationException`,Enabled 0 次 | 有壞例好例、自檢 0 問題、形狀測試 S18;沒寫選項(預設也是 Suppress)抓不到,釘成已知漏 |
     | 拿掉 `.RequireAuthorization()`(最小 API 端點變公開) | **不另寫規則**,寫成條款 S19 加回頭條件 | 跟「整個 `[Authorize]` 拿掉歸靜態告警」同一族;跟 Kotlin 選擇點第五批不收「拿掉權限」那類算子是同一個概念;官方教學預設全擋、公開端點明寫 `[AllowAnonymous]` | 「拿掉」是兩版差異裡的事件,ast-grep 只看得到現在的檔。看現狀的版本(端點沒掛授權也沒標匿名)就是草稿 2(`Projects/CSharp資安靜態檢查_計劃`,另一份第 4 層計劃,尚未進圖譜,所以這裡不寫成連結)已有的停放級規則(原型 id `auth-minimal-endpoint-without-authorization`,入包時改名 `cs-auth-minimal-endpoint-without-authorization`),在有後備政策或群組掛授權時天生誤報;真正擋得住的是草稿 2 範圍 3 的端點授權行為測試裡的 SEC01(「每個路由端點都有授權中繼資料或明講匿名」那支檢查) |

     - 實測的修正:「連成功路徑都會丟例外」不對,**丟不丟看 await 之後續跑落在哪條執行緒**(上面 50 次丟 16 次);沒丟的時候,依官方對 Suppress 的定義 await 之後的工作不在交易裡,這點沒實測。規則訊息照實寫。
4. **回合結束接法:鉤子與白名單不改,只加測試釘住**
   - `_lint_wt_allow`、`_lint_wt_cfg_inside`、`stop-lint-hook.py`、`HOOK_BUDGET` 都不動。
   - 樣本排除兩處要認 `.cs`:`scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 與 `.lumos/config.json` 的 `node_home.ignore`。**現況:主線已認,本計劃不改、只靠它。** `_RULEPACK_SAMPLE_RE` 的副檔名由語言表 `_choice_lang_exts` 衍生、已含 `.cs`(定義在 `_CHOICE_LANGS` 之後);`node_home.ignore` 已有 `configs/ast-grep/*/samples/*.cs`(2026-12-07 讀碼與讀 `.lumos/config.json` 核對);兩處屬第 2 層。舊基準點 51b8c7b11、c555d354e 上兩處只認 Kotlin,所以現行補丁含這兩段修改;落地時那兩段不套、補丁要重切。本計劃只留一支守衛測試(S14)。
   - 測試 26 支:原有 16 支(含 S20 的 `t_csharp_rulepack_message_length`、S18 的 `t_csharp_rulepack_transactionscope_suppress_shape` 與 S17 的 `t_csharp_idioms_skill_codes_match_rules`,插在 `t_csharp_rulepack_messages_cite_catalog` 之後),加設計審 r1 新增 6 支(S21–S26)、代碼審 r1 新增 4 支(S27–S30:`t_csharp_rulepack_ignores_filename_only`、`t_csharp_rulepack_catalog_table_checks`、`t_csharp_idioms_skill_covers_all_rules`、`t_kotlin_rulepack_sample_owner_root`);名字見〈驗收條款〉。這些測試都呼叫共用 `check.py` 的 `--alert-pack` 模式(測試名保留舊名、描述改成「共用自檢程式」)。
   - **現況釘一例(r1 e4):**`_lint_wt_allow` 只看 `--config` 在工具鏈 `configs/ast-grep/` 底下,同目錄的其他設定檔(`sgconfig-review.yml`、`sgconfig-unwired.yml`)也放行,這是已知現況(要人裁第 5 項),條款 S25 的測試釘它,不改閘。
5. **文件**
   - `skills/csharp-idioms/SKILL.md`:〈回合結束檢查〉小節放在〈機檢接線〉節尾(`## 檢查閘接法` 之前),不能撞第 2 層加的〈選擇點〉節(現況 `SKILL.md` 依序是〈機檢接線〉、〈檢查閘接法〉、〈選擇點〉;落地前一刻看那時的 `SKILL.md`),不是原草稿寫的〈檢查閘接法〉裡面。主線這期間把那一節改成講 `.lumos/lint-project.json` 了。新小節用三級標題 `###`,維持在〈機檢接線〉節內(r1 i4);S12 的測試依〈回合結束檢查〉標題定位那個 json 圍欄,不靠「下一節」。
   - 內文照工作二十八對齊版的兩句改法,「下一節」改寫成指名〈檢查閘接法〉:Roslyn 接線指向〈檢查閘接法〉;寫明「不是〈檢查閘接法〉那支 `lint-project.json`」。
   - **兩條接法並存(r1 i2):**改〈檢查閘接法〉開頭與「`lint.json` 的 `dotnet build` 可留著」那句,寫明 `lint.json`=ast-grep(回合結束與推送前)、`.lumos/lint-project.json`=整專案建置,兩條並存、互不取代;`Systems/linter精選目錄` 那一行寫成補充、不是取代。
   - 小節內容:`lint.json` 的 `cs` 範本(路徑用 `$HOME/harness/lumos-toolchain/…`,範本旁寫「工具鏈裝在別處(`LUMOS_HOME`)時換成你的路徑;路徑錯會被判環境不可用、自動放行」,r1 i5;檔案清單佔位符明寫 `{LINT_FILES}`、不用 CSV,r1 s3)、只宣告 `sgconfig.yml`、改法、「只改專案檔不會檢查」、「測試路徑預設不掃,但 `Shop.Tests/`、`FooTests.cs` 這類 C# 慣用名不算測試路徑、會被掃」(r1 c4)、「這回合改的檔(不分語言,`.md`/`.json` 等除外)超過 50 支不檢查」(r1 s2)、「`lint.json` 要先提交才會在回合結束自動跑(沒提交或有改動時那一回合不檢查)」、「先更新工具鏈再加宣告」。
   - **先決條件(r1 s1②):**專案要有 `.gitignore` 排除 `obj/`、`bin/`(`dotnet new gitignore`);沒有時建置產物會被算進改動、50 支上限被吃掉、整回合不檢查。
   - **`lint.json` 壞法(r1 e4):**`cs: []` 時回合結束靜默不查(`lumos lint-check` 會報);也寫進〈實務隱患〉。
   - 提到規則時寫成「`cs-empty-catch`(型錄代號 SGC-1)」:擋下時每條印成「檔:行 [cs-empty-catch] [SGC-1]空的 catch…」,規則 id 與型錄代號都會出現(鉤子 `stop-lint-hook.py` 的 `_reason` 先印規則 id、再印訊息,它自己不截訊息,訊息在上游被 `_lint_sarif_text` 與 `_LINT_MSG_SHOW` 截在 120 字;SGC-1、2、3、5 的訊息是 58、57、61、120 字,都不會被截;S20 擋超過 120 字的訊息),文件寫同一組才對得上;寫法照 S17,寫錯會被自檢擋。
   - `skills/csharp-idioms/checks-catalog.md`〈告警型錄〉四列(SGC-1、2、3、5):這支檔已由第 2 層合入主線(現有〈情境決策表〉、〈選擇點表〉、〈乾節點規則〉,沒有〈告警型錄〉節),本計劃不建檔,在既有檔裡新增〈告警型錄〉節與四列。表頭至少要有「代號」「出處」兩欄。加節後第 2 層的型錄自檢(`check.py --choice-pack`)要仍通過。**型錄檔頭那句「三張表、跟 Kotlin 同名三節」加節後不成立,範圍 5 加一項改那句**(r1 i1),`Systems/csharp規則包` 對型錄的描述同步。
6. **圖譜** [noclause:寫回圖譜是文件工作,收工由 lumos lint 與 doctor 把關,沒有可綁測試的程式行為]
   - `Systems/csharp規則包`(第 2 層開的、已在主線,2026-12-06 對方會談裁定:不另開節點):用 `lumos append` 把第 4 層的新檔加進 `about_code`——`configs/ast-grep/csharp/` 的三份設定檔、四條規則檔(沒有 `check.py`,自檢程式仍在 `Systems/kotlin規則包`,r1 a1)。用 `lumos set` 更新該節點的 `responsibility`,改成也負責 C# 告警規則包;自檢程式仍歸 `Systems/kotlin規則包`(r1 a5)。寫入升降級 RULE(一成線;判到 10 處以上,照 `[[Projects/規則包覆核兩級接新增告警閘_計劃]]` d3)、四條規則分級的 WHY、兩行 PITFALL(規則目錄不存在會報錯結束;白名單只看目錄)。第 2 層已合,不另開節點,直接 append。
   - `Systems/回合結束寫法檢查` 加一行 SEE。
   - `Systems/kotlin規則包` 加一行講共用 `check.py` 的 `--alert-pack` 參數模式(跟 `--choice-pack` 並列,C# 告警包與其他語言用)。
   - `Systems/kotlin規則包` 更新那一行過時描述:它寫「樣本目錄排除只認 `configs/ast-grep/<包>/samples/` 底下的 `.kt/.kts`」,現況是 `.kt/.kts` 加語言表各語言的副檔名(含 `.cs`);改寫那一行,不新加 WHY(主線認 `.cs` 的決定屬第 2 層)。
   - `Systems/linter精選目錄` 比照 Kotlin 範本加一行 C# 範本。

## 不做

- 不把 `dotnet build`、`dotnet format` 放進回合結束,不擴白名單。
- 不改鉤子逾時與三態分類。
- 只改 `.csproj`、`Directory.Build.props`、`.editorconfig` 的回合安靜通過,不補檢查。
- 不做 C# 的改檔前推列。
- 不收測試防竄改類規則。
- 不改 `_lint_wt_allow` 去分辨接的是哪一份設定檔(要人裁第 5 項)。
- 自檢程式認 `known-miss-` 前綴這件事,這一版先不放進範圍;要人裁第 7 項作者建議收,裁成收就把它移進範圍 1、補條款與預期值,裁成不收才留在這裡(交設計審)。
- 不讓回合結束檢查改掃測試路徑。
- 不新增直接跑共用 `check.py`(`--alert-pack`)的 lumos 指令或 CI 步驟:它只經測試被呼叫,Kotlin 那支也是這樣。
- 不改 `_stack_changed_ok`(風險分級共用,r1 s1);建置資料夾只靠消費專案的 `.gitignore`,規則層 `ignores` 只略過產生碼檔名(代碼審 r1 c1)。
- 不改新增告警閘去吸收「整檔重新縮排」(閘的既有取捨,指紋保留縮排;出口是 `lumos lint-waive`,r1 r2)。
- 區域函式、lambda、匿名委派裡的 `async void`、`GetAwaiter().GetResult()`、`.Wait()`、`?.Result`、只有 `;` 或巢狀空區塊或 `#if` 包住的空 catch:列已知漏、不處理(r1 c2/c3/e1/e2/e3)。

REVISIT:2027-03-05 撈至少三個沒出現過的 C# 開源專案,重量停放級兩條(cs-async-void、cs-task-result)與 cs-empty-catch(含 r1 改過的規則:只抓一般型別、不抓帶 `when`,以及改過的區塊正規式);停放級命中數補到 10 處以上、誤報一成以下再照 d3 升,cs-empty-catch 確認仍在一成線內。
REVISIT:2027-06-05 cs-task-result 若仍只能靠名字比對,就刪掉改指分析器 VSTHRD002(`Microsoft.VisualStudio.Threading.Analyzers` 的「避免有問題的同步等待」,官方文件 https://microsoft.github.io/vs-threading/analyzers/VSTHRD002.html ;2026-12-07 WebSearch 只看搜尋摘要,確認它涵蓋 `.Wait()`、`.GetAwaiter().GetResult()`、`.Result`);到期時要核對:該套件仍維護、代號沒改、消費專案能裝上,再決定刪規則。
REVISIT:2027-01-05 確認既有型錄檔的〈告警型錄〉節與四列(SGC-1、2、3、5)還在、共用 `check.py`(`--alert-pack`)逐條比對通過(節不在現在是 rc 1,不再有「沒比對」這句輸出;節與四列已在 2026-12-07 落地時補上)。
REVISIT:2027-01-16 看這批新測試在 CI(ast-grep 0.51.1)第一次跑的結果;規則目錄不存在與空目錄的行為跟 0.51.2 不同就改 .gitkeep 的做法。
REVISIT:2027-03-05 查已接上的消費專案 lint.json 有沒有人宣告 sgconfig-review.yml 或 sgconfig-unwired.yml;有就在 lint-check 加提醒或改白名單。
REVISIT:2027-03-05 包裡出現只對測試碼有意義的規則要升接閘之前,先定測試路徑掃不掃。
REVISIT:2027-03-05 撈至少三個用 TransactionScope 的 C# 開源專案重量 cs-transactionscope-suppress-in-async,命中數補到 10 處以上、誤報一成以下再照 d3 定去留;同時試「沒寫選項而 using 範圍裡有 await」能不能寫成規則。
REVISIT:2027-01-31 拿掉 RequireAuthorization 那項(`Projects/CSharp資安靜態檢查_計劃` 是另一份第 4 層計劃,尚未進圖譜):先看那份計劃是否已進圖譜、端點授權行為測試是否已有消費專案接上;沒有就評估在新增告警閘加「兩版比對:端點授權呼叫被拿掉」的差異檢查(要新程式,不是 ast-grep 規則)。

## 實務隱患

- **資料遷移/相容:**
  - 純新增目錄;沒宣告 `cs` 的專案行為不變(T3)。
  - 消費專案的 `lint.json` 指到工具鏈路徑。工具鏈還沒含 C# 包時,`--config` 指的路徑仍在 `configs/ast-grep/` 底下、過得了白名單(`_lint_wt_cfg_inside` 用 realpath 加 commonpath 判,realpath 不要求檔案存在);ast-grep 找不到設定檔時以 rc 6 結束、標準輸出是空的(2026-12-06 本機 0.51.2 實跑,輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w47/out/probe-astgrep-missing-config.txt`),跑不出可解析的結果就落到 `env-unavailable` 自動放行、不擋(讀碼)。技能檔要寫「先更新工具鏈再加宣告」。
  - 消費專案要有 `.gitignore` 排除 `obj/`、`bin/`(`dotnet new gitignore`):沒有時建置產物被算進改動、`_LINT_WT_MAX_FILES` 的 50 支上限被吃掉、整回合 `not-checked`(deliberate)而沒檢查;規則層 `ignores` 只略過產生碼檔名,不擋建置資料夾、也擋不住「算進改動」那一步(r1 s1;代碼審 r1 c1),所以建置資料夾只靠這份 `.gitignore`。技能檔先決條件與這一條都要寫。
  - 主線這期間在動:技能檔那段已經衝突過一次(P9);`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs` 現在已由第 2 層合入主線,本計劃不碰這兩行,不會撞。
- **併發:** 已排除。同批去重與行程群組清理是既有機制,不動。
- **外部呼叫:** 只呼叫本機 ast-grep。沒裝時自檢 rc 2(P8);回合結束那條路沒裝時,`lint-new --worktree` 判 `env-unavailable`(退出碼 3、自動放行並記帳),鉤子不擋(讀碼 `_lint_new_classify`;C# 沒另測)。
- **不可逆操作:** 已排除。不寫使用者檔案。
- **誤報:**
  - 主要風險。接閘級只放樣本外量過的;被擋時訊息帶放行指令(T2)。
  - `cs-empty-catch` 會擋「故意吞所有例外」的寫法(沒寫型別或型別是 `Exception`/`System.Exception`、沒有 `when`);具體型別(例 `OperationCanceledException`)與帶 `when` 的不擋;訊息與技能檔寫明改法是記錄後重拋或只接處理得了的型別,補註解不算改。已知漏:只有 `;`、巢狀空區塊、`#if` 包住的空區塊。
  - `cs-async-void` 只抓方法宣告;區域函式、lambda、匿名委派裡的 `async void` 抓不到;參數名叫 `sender` 的非事件方法會被當事件處理器放行、自訂委派簽章的事件處理器會誤報(各有一例釘著)。`cs-task-result` 只抓 `.Result`,`GetAwaiter().GetResult()`、`.Wait()`、`?.Result` 抓不到。
  - **升接閘時整檔重新縮排會把既有空 catch 當新增(r1 r2):**新增告警閘的指紋保留縮排(見 `_lint_new_norm_snippet` 註解),file-scoped namespace 改寫(`namespace X;`)或整檔格式化時,既有的空 catch 會一次冒出一批「假新增」;出口是 `lumos lint-waive` 逐筆放行。不改閘。
- **沒檢查卻以為有檢查:**
  - 白名單只看目錄。消費專案寫 `sgconfig-unwired.yml` 也會通過,停放級不接閘只靠文件與範本。Kotlin 包也是這樣(同目錄其他設定檔放行的現況由 S25 釘住)。
  - `lint.json` 寫成 `cs: []` 時回合結束靜默不查(`lumos lint-check` 會報);技能檔也要寫(r1 e4)。
  - 回合結束檢查預設不掃 `tests/` 這類路徑(T1)。但 `Shop.Tests/`、`FooTests.cs` 這種 C# 慣用名不算測試路徑,會被掃(主線技能檔寫明;本計劃小節也補上這個例外,r1 c4)。只對測試碼有意義的規則升到接閘級,放在 `tests/` 底下的反而量不到。
  - `--catalog-section` 明給的〈告警型錄〉節不在時自檢算問題、rc 1(代碼審 r1 c3;原本只印「沒比對」、照樣通過,已改)。
  - 回頭條件原本用 `when-status` 綁 `Projects/CSharp資安靜態檢查_計劃`(另一份第 4 層計劃,尚未進圖譜;2026-12-07 查 `Projects/` 沒有這篇),指向不存在的節點;現在改成帶日期的 `REVISIT:2027-01-31`,不依賴那份計劃合入。
  - 規則訊息超過 120 字會被截尾(解析 SARIF 的 `_lint_sarif_text` 與 `_LINT_MSG_SHOW` 各截一次,鉤子 `_reason` 不截),擋下理由裡就看不到尾巴:2026-12-06 依裁定補了 `check.py` 的長度檢查(S20),SGC-5 從 125 字縮到 120 字;疊上第 5 層後 SGC-4 原本 124 字也會被這道擋,第 5 層補丁一併縮到 116 字。
- **維護成本:** 每加一條規則,要改三處測試期望(分級表、停放規則數、代號數),並替規則檔加上 `ignores`(S22 會擋缺的)。工作二十八替第 5 層加 SGC-4 時就改了這三行。這是刻意的分級釘。技能文件提到規則時若標了代號,改代號要同步改文件(S17 會擋)。代碼審 r1 之後每加一條規則還要多做兩件:技能文件加「`規則 id`(型錄代號 X)」標註(S29 會擋缺的)、型錄〈告警型錄〉那一列的規則 id 與級別要跟規則檔對得上(S28 會擋)。
- **技能文件代號比對(S17)的邊界:**
  - 只認兩種寫法:「`cs-…`(型錄代號 X)」與文件裡出現的 `SGC-數字`。用別的說法提代號(表格裡只寫數字、寫成「第 1 號」)比不到。
  - 舊前綴 `CS-數字` 刻意不當成「多寫的代號」:第 2 層選擇點型錄的 CS-1…CS-75(含 6 個空號) 是另一套列號,技能文件將來可能合法地提到它們。所以寫錯成 `CS-4` 只有在「`規則 id`(型錄代號 CS-4)」這種標註裡才抓得到。
  - 文件完全不提代號時不報;真文件至少標一條是測試的前置斷言管的,不是自檢管的。
- **規則包樣本正則(`_RULEPACK_SAMPLE_RE`)認 `.cs` 碰到的地方**(這個正則現在已由第 2 層在主線認 `.cs`,本計劃不改它;下表是 2026-12-06 當時在補丁後的 c555d354e 上的影響面,當時 grep:`scripts/lumos` 6 行,1 行是定義、5 行是用法,分在 5 支函式;另外用一支探針比對多認 `.cs` 前後三支路徑判斷函式的回傳,輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/six-sites-probe.txt`):

  | # | 函式 | 它做什麼 | 多認 `.cs` 後 |
  |---|---|---|---|
  | 1 | 定義那一行(現況在 `_CHOICE_LANGS` 之後,離 `_stack_changed_ok` 約 14000 行;舊基準點時緊接在它上方) | 規則包樣本路徑的正則:`configs/ast-grep/<包>/samples/…` 加副檔名 | **主線已認 `.cs`,本計劃不改**:副檔名現況是 `kts?` 加語言表 `_choice_lang_exts` 各語言的副檔名(含 `.cs`);同目錄別種副檔名(例如 `.py`)照掃 |
  | 2 | `_rg_grep` | Room 守衛:在某個提交裡粗篩含固定字串的 `.kt`、`.java` | **不變**。git grep 本來就只找 `*.kt`、`*.java`,輸入裡不會有 `.cs`(讀碼) |
  | 3 | `_rg_hunks` | Room 守衛:取起點到終點的 `.kt`、`.java` 差異 | **不變**。git diff 本來就限 `*.kt`、`*.java`(讀碼) |
  | 4 | `_rg_triggered` | Room 守衛:判這次推送碰到 Room 沒,回傳是否觸發與改到的路徑集合 | C# 樣本從路徑集合裡拿掉;觸發條件只看 schema JSON、`.kt`、`.java` 與常數定義檔,**判定不變**,只是回傳的路徑集合少了樣本(讀碼) |
  | 5 | `_tg_kind` | 測試防竄改:把路徑分成測試、正式碼、截圖或不管 | **不變**。`.cs` 不在它認得的副檔名裡,本來就回「不管」(探針實測前後都是 None) |
  | 6 | `_stack_changed_ok` | 這支檔的改動行要不要掃 | **會變**:C# 樣本從「要掃」變「不掃」(探針實測 True → False;一般 `.cs` 與樣本目錄裡的 `.py` 照掃)。它往下有 4 支函式、6 個呼叫點:風險分級 `_pitfall_diff_collect`(3 處:代碼形態、棧別觸發、產品碼告警)、新增告警閘 `_lint_new_tools`、回合結束檢查 `_lint_wt_pairs`、情境段 `_kt_sit_path_ok`(它自己又有 3 個呼叫點,但只吃 `.kt` 差異,對 `.cs` 實際不變) |

  - 結論:六處裡真正改變行為的只有 `_stack_changed_ok`,影響的是工具鏈 repo 自己改 C# 樣本時的風險分級、棧別題、新增告警閘與回合結束檢查;消費專案沒有 `configs/ast-grep/*/samples/`,不受影響。這是第 2 層已經給的行為,本計劃靠它(`t_csharp_rulepack_sample_dir_skips_risk_scan` 守著本計劃新增的 `csharp/` 樣本目錄也在排除範圍內)。
  - 另一個樣本排除點 `.lumos/config.json` 的 `node_home.ignore`(每支檔有家)不走這條正則,是設定檔的 glob;主線已有 `configs/ast-grep/*/samples/*.cs`(第 2 層加的),本計劃不改。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 三級目錄與一成線 | Kotlin 規則包既有做法與 RULE | [[Systems/kotlin規則包]](原草稿作者讀過原文) |
| 回合結束只跑 ast-grep | 白名單 RULE | [[Systems/回合結束寫法檢查]](同上) |
| `lint.json` 接法 | 實測 T1、T2;原型 `t_lint_new_worktree_csharp`、`t_stop_lint_hook_csharp` | 實測 2026-12-05:原草稿 T1 跑 `lint-new --worktree` 回 blocked、T2 跑 `stop-lint-hook.py` 回 decision: block;工作十八兩支測試綠 |
| 空的級別目錄放 `.gitkeep` | ast-grep 0.51.2 對不存在的規則目錄 rc 6 | 實測 2026-12-05:工作十八發現 1,設定指到不存在的目錄 ast-grep rc 6,放 `.gitkeep` 後回 0 筆 |
| `review-fp-` 樣本(r1 a2 起改用 Kotlin 慣例前綴,舊稿自訂的前綴作廢) | 未修的 `cs-task-result` 一定命中 `ActionResult.Result` | 實測 2026-12-05:工作十八發現 2,好例放 `ActionResult.Result` 被停放級命中 |
| 空 catch 是壞寫法 | 同批調參後 12 筆(形狀命中,不是該不該擋的判斷;舊規則的數字,新規則落地時重量) | 原草稿 T8。官方出處沒查到「空 catch」本身:CA1031 管的是「接一般例外型別」(https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca1031 ,只看搜尋摘要) |
| 空 catch 只抓一般型別 | CA1031 只抓一般型別 | https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1031 ;r1 c1 席報告 |
| 帶 `when` 的 catch 不算命中 | 取消例外建議用 `when` 篩選 | https://docs.particular.net/nservicebus/cancellation-and-catching-exceptions ;r1 c1 席報告 |
| 規則層 `ignores` 只列產生碼檔名(代碼審 r1 c1) | Roslyn 認產生碼的檔名慣例:`GeneratedCodeUtilities.IsGeneratedCodeFile` 認 `TemporaryGeneratedFile_` 開頭,去掉副檔名後 `.designer`、`.generated`、`.g`、`.g.i` 結尾(不分大小寫);另加 .NET SDK 寫進 `obj/` 的 `*.AssemblyInfo.cs`、`*.AssemblyAttributes.cs`(這兩種照派工指示加,沒另查微軟文件) | https://github.com/dotnet/roslyn/blob/main/src/Compilers/Core/Portable/SourceGeneration/GeneratedCodeUtilities.cs (2026-12-07 抓原始檔核對);ast-grep 0.51.2 實跑:glob 比整條絕對路徑、分大小寫 |
| 規則層 `ignores`(產生碼不送掃) | ast-grep 規則 YAML 的 `ignores` 欄位 | https://ast-grep.github.io/reference/yaml.html ;r1 s1 席報告 |
| 自檢共用 `kotlin-android/check.py` 加參數模式 | `Systems/csharp規則包` 的 WHY 不選「替 C# 另寫一支自檢程式」;第 2 層 `--choice-pack` 已走同一條路 | [[Systems/csharp規則包]]、`configs/ast-grep/kotlin-android/check.py`(讀碼:`choice_pack_main`、`_argv_values`);r1 a1 席報告 |
| async void 例外 | 官方 async 最佳實務:async void 的例外直接丟在 SynchronizationContext、呼叫端 catch 接不到;事件處理器是唯一例外 | https://learn.microsoft.com/en-us/archive/msdn-magazine/2013/march/async-await-best-practices-in-asynchronous-programming (2026-12-06 開過原頁) |
| 代號前綴 | 前綴專案專屬、不要兩個字母;`CA`、`IDE` 是官方前綴 | https://learn.microsoft.com/en-us/dotnet/csharp/roslyn-sdk/choosing-diagnostic-ids 、https://learn.microsoft.com/dotnet/fundamentals/code-analysis/overview (只看搜尋摘要);第三方前綴沒查到 |
| 樣本排除認 `.cs`(主線已認,第 2 層;本計劃靠它) | C# 樣本同樣故意埋壞寫法 | `scripts/lumos` 的 `_RULEPACK_SAMPLE_RE` 註解指向 [[Systems/kotlin規則包]];既有測試 `t_cs_choice_r1fix_single_defs` 釘著;實測 2026-12-06(當時補丁基準):探針比對多認 `.cs` 前後,只有 `_stack_changed_ok` 對 C# 樣本由 True 變 False(`/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/six-sites-probe.txt`) |
| 測試路徑不掃 | `_PITFALL_DIFF_TEST_PAT`;`lint_new.include_test_paths` 經 `_stack_changed_ok` 的 `keep_test_ext` 生效 | `scripts/lumos`(讀碼);實測 2026-12-05:原草稿 T1 `tests/` 底下不掃;回合結束那條路也吃這個設定(讀碼:`_lint_wt_pairs` 帶 `keep_test_ext=cfg["include_test_paths"]` 呼叫 `_stack_changed_ok`,沒實跑) |
| RETIRE-IF 寫量法、回退列齊、升級順序 | 設計審席位要求過 | 實測 2026-12-05:工作十六重讀設計審卷證,席位要求 RETIRE-IF 寫量法與撤除清單、回退列齊順序(那份修的是另一份計劃,這裡只借通用教訓) |
| 訊息長度上限 120 字(S20) | Kotlin 規則包 `check.py` 的 `MSG_MAX = 120`;新增告警閘解析 SARIF 的 `_lint_sarif_text` 與擋下訊息輸出的 `_LINT_MSG_SHOW` 都把訊息截在 120 字(鉤子 `_reason` 不截) | `configs/ast-grep/kotlin-android/check.py`、`scripts/lumos` 的 `_lint_sarif_text` 與 `_LINT_MSG_SHOW`(讀碼);實測 2026-12-06:工作四十八先紅後綠與兩道改壞(`/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/`) |
| 技能文件代號跟規則檔一致(S17),判準放 `check.py`、測試只呼叫 | Kotlin 規則包的舊決定:統計與型錄一致性的判準住在 `check.py`,不選「測試裡另寫一套重數」;不選「一次性改完就算(沒有守衛,下次改型錄就漂)」 | [[Systems/kotlin規則包]];實測 2026-12-06:技能文件 SGC-4 改回 CS-4,加測試前 C# 子集 153 過 0 紅,加測試後紅(輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/red0-pretest-G4-csharp.txt`、`/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/red2-l45-G4-csharp.txt`) |
| 交易規則抓「async 裡明寫 Suppress」、停放級 | Suppress 是不跨續跑流動、也是預設;跨 await 會在 Dispose 丟例外(看執行緒,不是每次) | https://learn.microsoft.com/en-us/dotnet/api/system.transactions.transactionscopeasyncflowoption ;實測 2026-12-06:net9.0 小程式跨 await 用 Suppress 50 次丟 16 次、Enabled 0 次(`/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/txprobe-run50.txt`) |
| 拿掉 RequireAuthorization 不寫規則、交給行為測試 | 「拿掉」是差異事件,單檔規則看不到;預設全擋、公開端點明寫匿名 | https://learn.microsoft.com/en-us/aspnet/core/security/authorization/secure-data (後備政策 RequireAuthenticatedUser、公開頁加 `[AllowAnonymous]`);[[Systems/kotlin規則包]](選擇點第五批不收「拿掉權限」) |
| S17 不把舊前綴 `CS-數字` 當成多寫的代號 | 第 2 層選擇點型錄的 CS-1…CS-75(含 6 個空號) 是另一套列號,技能文件可能合法提到 | 實測 2026-12-06:工作三十四報告 `/private/tmp/claude-501/s/634972713162/scratchpad/w34/W34-report.md`〈要人裁〉第 2 點 |

## 舊否決比對

| 舊否決(出處) | 說什麼 | 本草稿 |
|---|---|---|
| `Projects/Android寫法回合結束檢查與改檔前推列_計劃`〈不做〉 | 收工不跑白名單以外的命令 | 不牴觸:只跑 ast-grep |
| `Systems/回合結束寫法檢查` | 不併進收工點名;同批只擋一次、最多三批 | 不牴觸:鉤子不動 |
| `Projects/CSharp檢查閘真的擋_計劃`〈不做〉 | 回合結束不跑整專案命令;只改專案檔不跑建置 | 一致(T3) |
| `Systems/kotlin規則包` | 否決「新規則直接全放 rules/」「有出處就直接放」 | 一致:量過才升。`cs-empty-catch` 同批調參後 12 筆(形狀命中,舊規則的數字),r1 改規則後要重量;升不升寫成兩案,要人裁第 2 項 |
| `Systems/test-guard` | 否決另開 ast-grep 規則包放敷衍測試規則 | 10 條測試防竄改規則不收,一致。**但**第 5 層的 `cs-metriccollector-null-scope`(SGC-4,工作二十八加的「測試碼裡的 API 誤用」規則)會放進這個包的停放級;它的去留歸第 5 層計劃,算不算牴觸沒人裁過,要人裁第 6 項 |
| `[[Projects/規則包覆核兩級接新增告警閘_計劃]]` d3(d1 已被 d2 取代;d2、d3 都有效) | 覆核級與提示級先量誤報,一成以下而且判到 10 處以上才接;2026-11-08 量測沒有一條達標,那一版不接 | 一致:只有 `sgconfig.yml` 接閘;但白名單擋不住人接錯。升級線本稿照 d3 寫 10 處(不用已作廢的 `Projects/規則包語意覆核級命中走盲判_計劃` 的 20 筆) |
| `Systems/pitfalls-code-loop` | 否決繼續補白名單禁字 | 不牴觸:不動白名單 |
| `Systems/csharp規則包`(WHY,r1 a1 席報告點出) | 不選「替 C# 另寫一支自檢程式」 | 一致(r1 改):C# 告警包目錄不放 `check.py`,改共用 `kotlin-android/check.py` 加 `--alert-pack` 參數模式 |
| `Systems/kotlin規則包`(型錄統計那行 WHY,`lumos rejections` 撈到) | 不選「測試裡另寫一套重數」:判準住在 `check.py`,測試直接呼叫 | 一致:S17 的判準寫在共用 `check.py` 的 `skill_problems`,測試只呼叫、改壞的文件從真文件換字產生 |
| `Systems/kotlin規則包`(批四口徑那行 WHY) | 不選「一次性腳本改完就算(沒有守衛,下次改型錄就漂)」 | 一致:S17 就是那道守衛;W34 的改名正好是「一次性改完、沒守衛」的反例 |
| `Systems/kotlin規則包`(型錄現成規則欄那行 WHY) | 不選「只比對工具的代號清單」(代號存在不等於涵蓋) | 不相干但要分清:S17 比的是「文件寫的代號跟自家規則一致」,不是拿代號證明涵蓋了哪個寫法 |
| `Systems/pitfalls-code-loop`(規則包樣本 WHY) | 樣本不當產品碼掃,不選「每支樣本登記有家」 | 一致:`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 已認 `.cs`(第 2 層合入主線),本計劃不改、只靠它 |
| `Systems/kotlin規則包`(選擇點第五批那行 WHY,`lumos rejections` 撈到) | 不選「MDroid+ 那類故障注入算子(拿掉權限、塞 null 不是兩邊都合法的業務選擇)」 | 一致:拿掉 RequireAuthorization、換成 Suppress 都不當選擇點,移來靜態規則包(前者因單檔看不到「拿掉」而交給行為測試) |
| `Systems/room-guard`、`Systems/test-guard`(規則包樣本 WHY) | 不選「每次改樣本單次略過」「每次改樣本逐條 lint-waive」 | 一致:同上,從路徑排除 |

**2026-12-06 當時實查(圖譜是主線 c555d354e 加兩層補丁的工作樹,補丁沒動圖譜;第 2 層合併後沒重查):** `lumos rejections`(700 行,篩出上面五列)、`lumos decisions` 查 `Projects/CSharp後端平移總路線_計劃`、`Systems/回合結束寫法檢查`、`Systems/kotlin規則包`、`Systems/test-guard`、`Systems/pitfalls-code-loop`(只有 `Systems/pitfalls-code-loop` 有決策紀錄,跟本草稿無涉)、`lumos decisions --superseded`(全庫 79 行,沒有 C# 規則包相關)、`lumos contracts` 查同一批節點(都沒有登記合約)、`lumos search` 查「規則包 樣本 副檔名」「告警 代號 前綴」「技能 文件 代號 測試」「型錄 代號 一致」「C# 規則包」「回合結束 C#」「RULEPACK_SAMPLE_RE」(最後一個 0 筆)。原表前七列沿用原草稿作者讀過的結果,這次沒逐列重讀原文。

## 驗收條款

- [S1] [scope:1] 當 `--alert-pack` 模式以接閘設定逐檔掃 `samples/bad/` 時,`rules/` 的每條規則 應 至少命中一處;當某條規則缺壞例、缺好例或 id 重複時,自檢 應 以非零結束。 [test:t_csharp_rulepack_samples]
- [S2] [scope:1] 當以三級設定分別掃不是 `review-fp-` 開頭的好例時,命中數 應 為 0;當 `--fp-must-hit` 下掃 `review-fp-` 開頭的好例時,它 應 被停放級命中,且 應 不被接閘或覆核級命中。 [test:t_csharp_rulepack_good_cross_rule]
- [S3] [scope:1] 當以接閘設定掃只會命中停放級規則的樣本時,結果 應 為 0 命中;當某一級設定載到的規則跟目錄不一致時,自檢 應 以非零結束。 [test:t_csharp_rulepack_unwired_dir]
- [S4] [scope:3] 當 catch 區塊含任何語句時,`cs-empty-catch` 應 不命中;當沒寫型別或型別是 `Exception`/`System.Exception`(有無變數名)、沒有 `when`、且區塊只有空白或註解(含 `/***/`、`/* a **/`、`/** x **/` 三形)時 應 命中;當型別是具體型別(例 `OperationCanceledException`)或帶 `when` 篩選條件時 應 不命中;只有 `;`、巢狀空區塊、`#if` 包住的空區塊 應 不命中(已知漏,不處理)。 [test:t_csharp_rulepack_empty_catch_shape]
- [S5] [scope:3] 當方法宣告形式是 `async void` 且帶 `override` 或事件簽章(參數名叫 `sender` 的方法視為事件處理器)時,`cs-async-void` 應 不命中;其餘方法宣告形式的 `async void`(含自訂委派簽章的事件處理器,誤報釘一例)應 命中;區域函式、lambda、匿名委派裡的 `async void` 應 不命中(已知漏)。 [test:t_csharp_rulepack_async_void_shape]
- [S6] [scope:4] 當 `lint.json` 宣告 `cs` 用工具鏈 C# 包、回合內在既有空 catch 之外新增一處空 catch 與一處 async void 時,`lint-new --worktree --json` 應 回 blocked 且只列新增的那一處空 catch。 [test:t_lint_new_worktree_csharp]
- [S7] [scope:4] 當 `cs` 命令的 `--config` 指到工具鏈 `configs/ast-grep/` 以外時,該命令 應 不被執行、結果為 not-checked。 [test:t_lint_new_allowlist_csharp]
- [S8] [scope:4] 當回合只改 `.csproj` 時,結果 應 為 no-files 且放行。 [test:t_lint_new_worktree_csharp_projfile]
- [S9] [scope:4] 當這回合改的檔(不分語言,`.md`/`.json` 等除外)超過 50 支時,結果 應 為 not-checked、類別 deliberate。 [test:t_lint_new_worktree_csharp_cap]
- [S10] [scope:4] 當 Stop 鉤子遇到 S6 的情境時,應 輸出 `decision: block`、理由含規則名與放行指令;同一批第二次 應 不擋。 [test:t_stop_lint_hook_csharp]
- [S11] [scope:2] 當規則訊息不是以 `[SGC-數字]` 開頭、id 不以 `--id-prefix`(`cs-`)開頭或檔名不等於 id 時,共用自檢 應 以非零結束;當 `--catalog-section` 明給的〈告警型錄〉節型錄裡沒有時,自檢 應 報「找不到〈告警型錄〉節」並以非零結束;當型錄有那一節時,每條代號 應 有一列且出處欄不空。 [test:t_csharp_rulepack_messages_cite_catalog]
- [S12] [scope:5] 當讀 SKILL.md〈回合結束檢查〉的 `lint.json` 範本時,它(測試依〈回合結束檢查〉標題定位那個 json 圍欄,不靠「下一節」)應 能被 `_lint_wt_allow` 判為可執行、應 只宣告接閘那份設定、檔案清單佔位符 應 是 `{LINT_FILES}`(不是 CSV)、應 寫明只改專案檔不會檢查、應 寫明專案要有排除 `obj/`、`bin/` 的 `.gitignore`、應 寫明 `Shop.Tests/`、`FooTests.cs` 不算測試路徑會被掃、應 寫明 `cs: []` 時靜默不查、範本旁應 有「工具鏈裝在別處(`LUMOS_HOME`)時換路徑」的提醒、應 寫明規則只略過產生碼檔名;每條提醒 應 以只在那一句出現的字串比對(整份技能檔恰好一次),小節裡檔數上限的數字 應 等於 `scripts/lumos` 的 `_LINT_WT_MAX_FILES`。 [test:t_csharp_idioms_stop_recipe_allowed]
- [S13] [scope:1] 當機器沒裝 ast-grep 或掃描失敗時,`check.py` 應 印出原因並以非零結束、不印成通過。 [test:t_csharp_rulepack_samples]
- [S14] [scope:4] 當路徑是本計劃新增的規則包樣本目錄 `configs/ast-grep/csharp/samples/`(新增)底下的 `.cs`(正向斷言:`_RULEPACK_SAMPLE_RE` 比對得到 `configs/ast-grep/csharp/samples/bad/cs-empty-catch/EmptyCatch.cs`)時,它 應 不被當產品碼掃、也 應 被「每支檔有家」略過;當同目錄放的是別種副檔名或路徑是一般 `.cs` 時 應 照掃(它要有家)。這支測試守的是「第 2 層已認的 `.cs` 樣本排除,對本計劃新開的 `csharp/` 目錄也生效」,本計劃不改 `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore`;它落地時會一開始就綠(釘既有行為),翻紅要靠拿掉那兩處的 `.cs`(見預期值表 S14)。 [test:t_csharp_rulepack_sample_dir_skips_risk_scan]
- [S15] [scope:1] 當覆核級目錄只有 `.gitkeep` 時,以覆核設定掃 應 回 0 筆且不報錯。 [test:t_csharp_rulepack_unwired_dir]
- [S16] [scope:5] 當型錄檔補上〈告警型錄〉節後跑共用自檢時,自檢 應 通過(離開碼 0),四條代號(SGC-1、2、3、5) 應 各對到一列、各列的規則 id 與級別 應 跟規則檔一致;型錄檔頭「三張表」那句 應 已改成含〈告警型錄〉。 [manual:〈告警型錄〉節補上後在工具鏈工作樹跑 python3.14 configs/ast-grep/kotlin-android/check.py --alert-pack --rules configs/ast-grep/csharp --id-prefix cs- --code-prefix SGC- --catalog skills/csharp-idioms/checks-catalog.md --catalog-section 告警型錄,輸出存進 Verification]
- [S17] [scope:1,2,5] 當技能文件把某條規則寫成「`規則 id`(型錄代號 X)」而 X 不等於規則檔裡那條規則訊息開頭的代號(含舊前綴 `CS-`、別條規則的代號、不存在的代號),或文件裡出現沒標註是哪條規則的 `SGC-數字`,或標註的規則 id 不存在時,共用自檢(`--alert-pack --skill`)應 報出那一處並以非零結束;當文件寫的代號集合等於它標註的規則在規則檔裡的代號集合、而且規則包每條規則都有標註時 應 不報。 [test:t_csharp_idioms_skill_codes_match_rules]
- [S18] [scope:3] 當 async 方法、async 區域函式、async lambda(含 `static async`)或 async 匿名委派(`async delegate`)裡明寫 `TransactionScopeAsyncFlowOption.Suppress`(含完整命名空間)時,停放設定 應 命中 `cs-transactionscope-suppress-in-async`;當寫的是 `Enabled`、`Suppress` 寫在同步方法裡、寫在同步的 static lambda 或同步匿名委派裡、或是別的列舉(含名字只是結尾相同的)時 應 不命中;接閘設定 應 0 筆。 [test:t_csharp_rulepack_transactionscope_suppress_shape]
- [S20] [scope:1] 當某條規則的訊息超過 120 字時,共用自檢 應 報出那條規則、字數與上限並以非零結束;剛好 120 字時 應 不報;上限 應 就是共用 `check.py` 的 `MSG_MAX`(120,同一個常數、不另寫第二份),真規則包每條訊息 應 在 120 字以內。 [test:t_csharp_rulepack_message_length]
- [S19] [scope:3] 當一次改動把最小 API 端點的 `.RequireAuthorization()` 拿掉、又沒改成 `.AllowAnonymous()` 時,消費專案的端點授權行為測試 應 紅並點名那個端點;規則包這一版 應 不另加規則。 [manual:在草稿 2 實測用的端點授權範本小專案(authtpl,`/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/authtpl/`)的複本拿掉一支端點的 RequireAuthorization 跑 dotnet test,看 SEC01 點名;結果記進 Verification]
- [S21] [scope:1] 當不帶 `--alert-pack`(Kotlin 整套自檢)與 `--choice-pack` 跑共用 `check.py` 時,輸出與離開碼 應 跟加參數模式之前逐字相同;當帶 `--alert-pack` 缺必給的 `--rules`、重複給同一個參數、或前綴組合跟 Kotlin 預設完全相同時,應 以 2 結束並印用法;當 Kotlin 整套通過時,stdout 應 恰好兩行(規則與問題數、還沒逐列查證的提醒)、`--json` 的鍵 應 恰為 rules 與 problems;當 Kotlin 規則包複本被改壞時,問題數 應 不是 0 且離開碼 應 為 1。 [test:t_kotlin_rulepack_check_unchanged_by_alert_pack]
- [S22] [scope:3] 當 `--require-ignores` 下某條 C# 告警規則檔缺 `**/*.g.cs`、`**/*.g.i.cs`、`**/*.generated.cs`、`**/*.designer.cs`、`**/*.Designer.cs`、`**/TemporaryGeneratedFile_*`、`**/*.AssemblyInfo.cs`、`**/*.AssemblyAttributes.cs` 任何一項規則層 `ignores` 時,共用自檢 應 報出那條規則並以非零結束;當真規則包每個規則檔都帶齊時 應 不報;規則檔的 `ignores` 與必備清單 應 不含目錄名 glob。 [test:t_csharp_rulepack_rules_have_ignores]
- [S23] [scope:1] 當檢查 `configs/ast-grep/csharp/` 底下時,目錄裡 應 不存在 `check.py`(自檢只走共用的 `kotlin-android/check.py`)。 [test:t_csharp_rulepack_no_own_check_py]
- [S24] [scope:1] 當某條 C# 規則的嚴重度跟它所在目錄不符(`rules/` 放 info 或 hint、`rules-review/` 放 error 或 warning)時,共用自檢 應 報出那條並以非零結束;當 `rules-unwired/` 放任何級別時 應 不報。 [test:t_csharp_rulepack_dir_severity]
- [S25] [scope:4] 當 `cs` 命令的 `--config` 指到工具鏈 `configs/ast-grep/csharp/` 同目錄的 `sgconfig-review.yml` 或 `sgconfig-unwired.yml` 時,`_lint_wt_allow` 現況 應 放行(釘現況,不改閘;要人裁第 5 項)。 [test:t_lint_new_allowlist_csharp_same_dir_configs]
- [S26] [scope:3] 當程式碼是 `x.Result` 時,`cs-task-result` 應 命中;當是 `x.GetAwaiter().GetResult()`、`x.Wait()`、`x?.Result` 時 應 不命中(已知漏),且規則訊息 應 明寫只抓 `.Result`。 [test:t_csharp_rulepack_task_result_shape]
- [S27] [scope:3] 當專案放在祖先目錄叫 `bin` 或 `obj` 的地方、以接閘設定用絕對路徑掃時,規則 應 照樣命中;當檔名是八種產生碼檔名之一時 應 被略過;當檔在專案自己的 `obj/`、`bin/` 底下而檔名是一般檔名時 應 照報(建置資料夾靠 `.gitignore`,釘現況)。 [test:t_csharp_rulepack_ignores_filename_only]
- [S28] [scope:2] 當型錄〈告警型錄〉某一列的欄位數跟表頭不同、「規則 id」不是規則檔裡訊息開頭為該代號的那條規則、或「級別」不等於規則所在目錄對應的級時,共用自檢 應 報出那一列並以非零結束;當 `--catalog` 的檔不是 UTF-8 時 應 報成一行問題並以非零結束、不印 traceback。 [test:t_csharp_rulepack_catalog_table_checks]
- [S29] [scope:1,2,5] 當規則包裡有規則沒被技能文件標成「`規則 id`(型錄代號 X)」時,共用自檢 應 報出那條規則並以非零結束;當 `--skill` 明給的檔不在或不是 UTF-8 時 應 報成一行問題並以非零結束、不印 traceback。 [test:t_csharp_idioms_skill_covers_all_rules]
- [S30] [scope:1] 當 `--alert-pack` 把命中檔歸到某條規則的樣本時,它 應 用跟 Kotlin 整套同一支 `_sample_owner`(給規則包根目錄);當不給根目錄時,`_sample_owner` 的結果 應 跟加參數前相同。 [test:t_kotlin_rulepack_sample_owner_root]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | `samples/bad/cs-empty-catch/EmptyCatch.cs` | 接閘設定命中 `cs-empty-catch` | 工作十八 P1;w18 改壞 C1–C4 各紅 1 條 |
| S2 | 非 `review-fp-` 的好例(非空 catch、事件處理器、override) | 三級各 0 筆 | 工作十八 P1;w18 改壞 C5 |
| S2 | `samples/good/cs-task-result/review-fp-ActionResult.cs` | 停放級命中;接閘、覆核 0 筆 | 工作十八 P5;w18 改壞 C6、C7。原草稿寫「含 `ActionResult.Result` 時三級各 0」不成立,已換掉 |
| S3 | 接閘設定多載停放級(w18 改壞 L1) | 自檢與 3 支測試紅(9 條) | 工作十八改壞表 L1 |
| S4 | `catch (Exception e) { _log.Error(e); }` | 0 筆 | 原草稿實測 |
| S4 | `catch { }`、`catch (Exception) { /* 忽略 */ }`、`catch (System.Exception ex) { }` | 各命中 | 原草稿實測;工作十八 P1;`System.Exception` 一例 r1 c1 席報告(未實跑,推定) |
| S4 | `catch (OperationCanceledException) { }` | 不命中 | r1 c1 席報告(CA1031 只抓一般型別);未實跑,推定 |
| S4 | `catch (Exception e) when (IsTransient(e)) { }` | 不命中 | r1 c1 席報告;P7 舊規則量到命中,改規則後要重跑 |
| S4 | `catch { /***/ }`、`catch { /* a **/ }`、`catch { /** x **/ }` | 各命中 | r1 c2/e1 席報告;區塊正規式已在 Python 驗過三形,規則本體未實跑 |
| S4 | `catch { ; }`、`catch { { } }`、`#if X` 包住的 `catch { }` | 不命中(已知漏) | r1 c2/e1 席報告;未實跑,推定 |
| S5 | `async void OnClick(object sender, EventArgs e)`、`protected override async void OnAppearing()` | 0 筆 | 原草稿實測;w18 改壞 R3–R6(工作十八改壞表的 R 組,不是上面〈實測〉的 R1–R8) |
| S5 | 區域函式、lambda、匿名委派裡的 `async void` | 0 筆(已知漏) | r1 c3/e3 席報告;未實跑,推定 |
| S5 | 參數名叫 `sender` 的非事件方法;自訂委派簽章的事件處理器 | 前者 0 筆(被當事件處理器),後者命中(誤報) | r1 c3/e3 席報告;未實跑,推定 |
| S6 | T1 的玩具 repo,async void 在停放級 | `status=blocked`,只列 1 處空 catch | 工作十八 `t_lint_new_worktree_csharp`(T1 當時報 2 條,因為兩條都放接閘) |
| S7 | `--config /tmp/x/sgconfig.yml` | not-checked,命令沒跑 | 工作十八 `t_lint_new_allowlist_csharp`;w18 改壞 E2 紅 4 條 |
| S8 | 只動 `App.csproj` | `status=no-files` | 原草稿 T3;工作十八測試一開始就綠(釘既有行為),沒有對應的改壞 |
| S9 | 新增 60 支檔(不分語言,`.md`/`.json` 等除外) | `not-checked`、deliberate | 原草稿 T6;w18 改壞 E1 紅 2 條 |
| S10 | T2 | 第一次 block、第二次無 decision | 原草稿 T2;工作十八 `t_stop_lint_hook_csharp` |
| S11 | 訊息 `[SGC-1]…`、型錄有四列(SGC-1、2、3、5) | 自檢通過 | 未實跑,推定(原型用 `CS-` 跑過,w18 改壞 C9–C14、C18 都紅) |
| S11 | 型錄檔在、但沒有〈告警型錄〉節(現況:主線的 `checks-catalog.md` 就是這樣;原型時是型錄檔不存在,同樣不比對) | 報「<catalog>: 找不到〈告警型錄〉節」,rc 1(代碼審 r1 c3 改;原本印一行「沒比對」、rc 0) | 實測 2026-12-07(代碼審 r1 修補):修前新斷言紅(rc 0、印沒比對),修後綠 |
| S12 | 技能檔範本(`$HOME/harness/lumos-toolchain/…/sgconfig.yml`,佔位符 `{LINT_FILES}`) | 判為可執行;範本寫 `{LINT_FILES}`、小節寫明 `.gitignore` 先決條件與 `cs: []` 靜默不查;15 條提醒各以只出現一次的整句比對、「N 支」的數字等於 `_LINT_WT_MAX_FILES`(實測 2026-12-07 代碼審 r1 修補:50 改 500、逐句刪共 18 種改壞全紅) | 工作十八;w18 改壞 D1–D3。小節搬到〈機檢接線〉節尾後,由工作二十八在 51b8c7b11 重跑(153 過) |
| S13 | PATH 指到空目錄 | rc 2,印「找不到 ast-grep」 | 工作十八 P8;w18 改壞 C15、C16 |
| S14 | `configs/ast-grep/csharp/samples/bad/cs-empty-catch/EmptyCatch.cs`(新增) | `_RULEPACK_SAMPLE_RE` 比對得到(正向斷言);不掃;`src/App/Svc.cs` 照掃;樣本目錄裡的 `.py` 照掃 | 工作十八;w18 改壞 G1–G3(當時改壞的是本計劃補 `.cs` 的那兩處;現在那兩處是第 2 層的,這支測試落地後一開始就綠、釘既有行為。翻紅釘改成:落地時把 `_RULEPACK_SAMPLE_RE` 的 `.cs` 拿掉、或把 `node_home.ignore` 的 `.cs` 行拿掉,各應紅一條,結果記進 Verification) |
| S15 | `rules-review/` 只有 `.gitkeep` | 0 筆、rc 0 | 工作十八 P4(0.51.2);沒有「拿掉 `.gitkeep` 會紅」的改壞紀錄 |
| S16 | 〈告警型錄〉節補上後 | 自檢通過、rc 0,四列的規則 id 與級別跟規則檔一致;檔頭「三張表」那句已改 | 實測 2026-12-07:真包 `--alert-pack` 全參數 rc 0、「告警規則包自檢通過:4 條規則(接閘 1、覆核 0、停放 3)」 |
| S21 | 不帶 `--alert-pack` 跑 Kotlin 整套自檢與 `--choice-pack`(對照加模式之前的輸出快照) | 輸出與離開碼逐字相同 | r1 a1 席報告;未實跑,先紅測試待寫 |
| S21 | `--alert-pack` 不給 `--rules` | rc 2、印用法 | r1 a1 席報告;未實跑,推定 |
| S21 | Kotlin 整套通過時的輸出形狀 | stdout 恰好兩行(「規則 N 條,問題 0 個」、「還沒逐列查證 N 列…(只提醒,不影響退出碼)」)、stderr 空;`--json` 鍵恰為 rules、problems | 實測 2026-12-07(代碼審 r1 t2):預設路徑多印一行、少印一行、`--json` 多一個鍵各自紅 |
| S21 | Kotlin 規則包整棵複本:一條規則訊息拿掉型錄代號、再多放一條探針規則 | rc 1、問題數至少 2、規則數多一條 | 實測 2026-12-07(代碼審 r1 t2):輸出寫死「問題 0 個」、規則數寫死、rc 寫死 0 各自紅 |
| S22 | `rules/cs-empty-catch.yml` 拿掉 `**/*.g.i.cs`(代碼審 r1 c1 之後的八項檔名清單;原本的例子是拿掉目錄名那一項,已作廢) | 報該規則缺 ignores、rc 1 | 實測 2026-12-07:必備清單八項逐項拿掉各自紅 |
| S23 | `configs/ast-grep/csharp/` | 沒有 `check.py` | r1 a1 席報告;未實跑,推定 |
| S24 | `rules/` 放 severity: info 的規則 | 報放錯目錄、rc 1;`rules-unwired/` 放 info 不報 | r1 a4 席報告;對照 Kotlin `_DIR_SEVERITY`,未實跑 |
| S25 | `--config` 指到 csharp 目錄的 `sgconfig-unwired.yml` | `_lint_wt_allow` 放行(現況) | r1 e4 席報告;未實跑,推定 |
| S26 | `x.Result` / `x.GetAwaiter().GetResult()` / `x.Wait()` / `x?.Result` | 第一個命中,其餘不命中 | r1 e2 席報告;未實跑,推定 |
| S18 | 測試裡的 13 行(原 8 行:async 方法、完整命名空間、async lambda、async 區域函式、Enabled、同步方法、別的列舉、沒寫選項;代碼審 r1 c6 加 5 行:static async lambda、async delegate、同步 static lambda、同步匿名委派、async static lambda) | 第 5–8、13、14、17 行命中;第 9–11、15、16 行不命中;第 12 行(沒寫選項)目前不命中 | 實測 2026-12-06:`/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/mut-txrule.txt`(規則每個條件拿掉各自紅;頭錨那道第一次沒紅,補「名字只是結尾相同」的對照後紅) |
| S18 | `samples/bad/cs-transactionscope-suppress-in-async/SuppressInAsync.cs` | 停放設定 5 筆(第 8、15、25、35、45 行;後兩筆是代碼審 r1 c6 補的 static async lambda 與 async delegate);接閘、覆核 0 筆 | 實測 2026-12-06(前三筆)、2026-12-07(五筆) |
| S19 | 拿掉 RequireAuthorization | SEC01 紅並點名 | 未實跑,推定(草稿 2〈實測〉二的變體 V1「最小 API 沒掛授權」實跑時 SEC01 紅並點名 `GET /naked`,形狀相同) |
| S20 | 假規則訊息 121 字 | 報「message 121 字,超過 120」 | 實測 2026-12-06(工作四十八):先紅 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/red1-pre-impl.txt`(改程式前 3 條斷言紅),後綠 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/green1-post-impl.txt`(6 過 0 紅);改壞「上限改 200」紅 2 條 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/mut1-limit200.txt`、「拿掉檢查」紅 1 條 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/mut2-nocheck.txt` |
| S20 | 假規則訊息剛好 120 字 | 不報 | 同上(對照斷言) |
| S20 | 真規則包(SGC-5 縮短後 120 字) | 0 個長度問題;自檢「4 條規則」通過 | 實測 2026-12-06:縮短前 SGC-5 125 字,新測試紅(`/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/red1-pre-impl.txt`);縮短後綠 |
| S20 | 疊第 5 層(SGC-4 原本 124 字) | 縮到 116 字前報 `cs-metriccollector-null-scope: message 124 字,超過 120`;縮後 0 問題 | 實測 2026-12-06:`/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/red2-l45-before-sgc4-fix.txt`(3 條斷言紅),縮後 `-k csharp_rulepack` 115 過 0 紅 |
| S17 | 真技能文件(第 4 層:代碼審 r1 之後四條都標——`cs-empty-catch` SGC-1、`cs-async-void` SGC-2、`cs-task-result` SGC-3、`cs-transactionscope-suppress-in-async` SGC-5;疊第 5 層後另有 `cs-metriccollector-null-scope` 標 SGC-4) | 0 個問題 | 實測 2026-12-06 R3、R5(`/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/l4-t_csharp_idioms_skill_codes_match_rules.txt`、`/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/l45-t_csharp_idioms_skill_codes_match_rules.txt`) |
| S17 | 真文件的 SGC-4 改回 CS-4(w34 改壞 G4,工作三十四改壞表,跟 w18 的 G1–G3 不同一張表) | 報 `cs-metriccollector-null-scope: 技能文件寫的型錄代號是 CS-4,規則訊息開頭是 SGC-4`;整包自檢 rc 1 | 實測 2026-12-06 R5(`/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/red2-l45-G4-csharp.txt`) |
| S17 | 標註換成別條規則的代號(例:SGC-1 換成 SGC-2) | 報那條規則 | 實測 2026-12-06 R6;只比數量的改壞在這條紅 |
| S17 | 文件多寫一句「另見 SGC-2」(SGC-2 存在、但文件沒標是哪條規則) | 報「寫了 SGC-2,但沒有一條規則被標成…」 | 實測 2026-12-06 R6 |
| S17 | 標註 `cs-no-such-rule` | 報規則檔沒有這個 id | 實測 2026-12-06 R6 |
| S17 | 文件完全沒寫代號 | 每條規則各報一筆「技能文件沒有…這個標註」(代碼審 r1 t3 改;原本不報) | 實測 2026-12-07 |
| S27 | 同一支 `catch { }` 的檔放在 `…/bin/app/src/`、`…/obj/app2/src/`,接閘設定、絕對路徑掃 | 一般檔名照報(不是 0 筆);repo 建在 `…/bin/app` 走 `lint-new --worktree` 得 blocked | 實測 2026-12-07:修前 0 筆、`status: clean`(紅),修後綠 |
| S27 | 八種產生碼檔名(`Api.g.cs`、`Xaml.g.i.cs`、`Model.generated.cs`、`Form1.designer.cs`、`Form2.Designer.cs`、`TemporaryGeneratedFile_036C0B5B.cs`、`App.AssemblyInfo.cs`、`.NETCoreApp,Version=v8.0.AssemblyAttributes.cs`) | 一般目錄、bin 祖先、專案 `obj/` 底下都 0 筆;`AssemblyInfo.cs`、`g.cs`、`Designer.cs` 這類只是名字像的照報 | 實測 2026-12-07:四條規則檔逐項拿掉 glob,八種各自紅 |
| S27 | 專案自己的 `obj/Debug/net8.0/Z.cs`、`bin/Debug/Z.cs` | 照報(釘現況;靠 `.gitignore`) | 實測 2026-12-07 |
| S28 | 型錄 SGC-2 那一列末尾多塞一格 | 報「SGC-2: 告警型錄欄位數 7,應為 6」、rc 1,只這一筆 | 代碼審 r1 架構對齊席重現;實測 2026-12-07 修前 rc 0(紅) |
| S28 | SGC-1 那一列改成規則 id `cs-nonexistent`、級別「停放」 | 報規則檔裡沒有這個 id、rc 1 | 代碼審 r1 正確性席 c5 重現;實測 2026-12-07 修前 rc 0(紅) |
| S28 | SGC-1 那一列級別「接閘」改成「停放」 | 報 `cs-empty-catch: 型錄 SGC-1 那一列的級別寫「停放」,規則檔在 rules/(應為「接閘」)`、rc 1 | 型錄節首對級別的定義;實測 2026-12-07 |
| S28 | 型錄檔尾加兩個位元組 FF FE | 報「<catalog>: 型錄檔不是 UTF-8…」一行、rc 1、沒有 traceback | 代碼審 r1 c4;實測 2026-12-07 修前 traceback(紅) |
| S29 | 技能文件拿掉 `cs-task-result` 的標註 | 報 `cs-task-result: 技能文件沒有…這個標註`、rc 1 | 代碼審 r1 c5、t3;實測 2026-12-07 修前 rc 0(紅) |
| S29 | `--skill` 指的檔不在;檔尾加 FF FE | 報「<skill>: 技能文件不在」;報「<skill>: 技能文件不是 UTF-8…」;都 rc 1、沒有 traceback | 代碼審 r1 c3、c4;實測 2026-12-07 修前 rc 0 印沒比對、traceback(紅) |
| S30 | `samples/bad/kt-x/A.kt`(不給根);`<別的包>/samples/good/cs-a/X.cs`(給那個包當根;不給根) | `kt-x`;`cs-a`;空字串 | 讀 `_sample_owner` 修前行為;實測 2026-12-07:七種改壞各自紅 |

## 回退

- **順序:先撤第 5 層**(已疊上時);反向相依:第 2 層的 `.cs` 樣本排除被撤時,本層要先撤,否則樣本會被當產品碼掃(S14 會紅)。
- 逐檔撤本層:`configs/ast-grep/csharp/` 底下的 `sgconfig.yml`、`sgconfig-review.yml`、`sgconfig-unwired.yml`、`rules/cs-empty-catch.yml`、`rules-review/.gitkeep`、`rules-unwired/` 的三條規則檔、`samples/` 的這四條規則子目錄(不再「整個目錄刪」,第 5 層的檔不在內);還原技能檔那一小節;拿掉 26 支測試(16 支原有、S21–S26 六支、S27–S30 四支);型錄的〈告警型錄〉節(四列)與檔頭那句的改動還原(型錄檔本身是第 2 層的,留著)。
- 共用 `kotlin-android/check.py`:只撤 `--alert-pack` 模式與它的新參數(`--fp-must-hit`、`--require-ignores` 等),Kotlin 預設行為不動;撤完 S21 對應的 Kotlin 輸出快照仍要綠。只撤長度檢查那一項不再需要動共用程式(`MSG_MAX` 是 Kotlin 既有的)。只撤交易規則:刪規則檔與兩個樣本子目錄、拿掉 S18 那支測試,並把分級表、代號數、停放規則集合三處期望各減一。只撤 S17:拿掉共用 `check.py` 的 `--skill` 比對(`skill_problems` 呼叫)、拿掉那支測試;技能文件的「(型錄代號 SGC-1)」可以留著。
- 圖譜(r1 r4):用 `lumos remove` 撤掉本計劃加進 `Systems/csharp規則包` 的 `about_code` 項(節點與 `csharp-choice/` 是第 2 層的,不動);撤掉本計劃寫的摘要行(升降級 RULE、分級 WHY、PITFALL)、`Systems/回合結束寫法檢查` 的 SEE、`Systems/kotlin規則包` 加的 `--alert-pack` 那一行(過時描述的更新照現況保留)、`Systems/linter精選目錄` 的 C# 範本行、`responsibility` 還原。改到 `scripts/test_lumos.py` 與掛鉤測試,撤除要 `anchor approve`。
- `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs`:**不還原、不動**(第 2 層的,`csharp-choice` 還在用;跟 RETIRE-IF 的撤除清單同一條)。S14 那支守衛測試算在 26 支裡,一起拿掉。
- 消費專案:**把 `lint.json` 的整個 `cs` 鍵刪掉**即恢復安靜通過(只刪命令、留 `cs: []` 會讓回合結束靜默不查,見〈實務隱患〉)。順序:消費專案先刪宣告,工具鏈再刪檔;反過來時那條命令指到不存在的設定檔,ast-grep 以 rc 6 結束、沒有輸出(2026-12-06 實跑),閘判 `env-unavailable` 自動放行、不擋(讀碼,見〈實務隱患〉相容那條)。
- 退完對每個已宣告專案跑 `lumos lint-check --smoke`,確認沒有指到已撤檔案的宣告(r1 i3/s4/r3)。
- 沒有資料或帳本要還原。

## 審計修正紀錄

**r1(2026-12-07,6 席):28 條/blocking 5/五條 major 全折,minor 折 22 放行 1(a3)**
卷證:governance/review-reports/CSharp規則包地基與回合結束檢查/(席報告 `r1-<席>-sonnet.md`,編號:正確性 c1–c4、邊界 e1–e5、整合 i1–i5、資源 s1–s4、回滾 r1–r6、架構對齊 a1–a5,照各報告 finding 出現順序)。

以下折入決定由編排者依使用者「無人值守,你代簽」授權代裁,待使用者複核;本節其餘各條不再重複這句。

major(全折)
- a1(併 a4):自檢改共用 `kotlin-android/check.py` 加 `--alert-pack` 參數模式,C# 告警包目錄不放 `check.py`;預設值讓 Kotlin 行為不變(S21),目錄對應嚴重度一併適用(S24)。改動處:摘要、為什麼、PRIOR-ART、RETIRE-IF 撤除清單、範圍 1/2/4/6、不做、條款 S1/S2/S11/S14/S16/S17/S20 與新增 S21/S23/S24、預期值表、回退、附錄 B、〈舊否決比對〉。
- c1:空 catch 只命中沒寫型別或 `Exception`/`System.Exception`、且無 `when`;具體型別與帶 `when` 的不命中;訊息改一致;要人裁第 4 項改寫成已裁(不算命中,附 CA1031 與 Particular 兩個網址)。改動處:範圍 3、S4、預期值表 S4、要人裁 4、附錄 A、依據來源、實務隱患。
- s1:C# 規則檔都帶規則層 `ignores`(S22);技能檔先決條件要 `.gitignore` 排除 `obj/`、`bin/`;〈實務隱患〉補這條;不改 `_stack_changed_ok`。改動處:範圍 1/3/5、不做、S22、S12、實務隱患、附錄 A。
- r1:撤除與回退改逐檔列、先撤第 5 層、補反向相依(第 2 層的 `.cs` 樣本排除被撤時本層要先撤)。改動處:RETIRE-IF 撤除清單、回退。
- r2:要人裁第 2 項 A 案代價欄加「整檔重新縮排的假新增」,出口是 `lumos lint-waive`;實務隱患補 file-scoped namespace 改寫的一批假新增;不改閘。改動處:要人裁 2、實務隱患、不做。

minor(折)
- c2/e1:S4 壞例補 `/***/`、`/* a **/`、`/** x **/` 三形;只有 `;`、巢狀空區塊、`#if` 包住的空區塊列已知漏(明寫不處理);措辭改「只有空白、註解」。改動處:範圍 3、S4、預期值表、不做、實務隱患、要人裁 3。
- c3/e3:S5 改成「方法宣告形式的 async void」;區域函式、lambda、匿名委派列已知漏;`sender` 與自訂委派簽章各釘一例。改動處:範圍 3、S5、預期值表 S5、實務隱患。
- c4:技能檔「測試路徑預設不掃」補 `Shop.Tests/`、`FooTests.cs` 例外。改動處:範圍 5、S12、實務隱患。
- e2:SGC-3 訊息明寫只抓 `.Result`;`GetAwaiter().GetResult()`、`.Wait()`、`?.Result` 列已知漏(S26)。改動處:範圍 3、S26、附錄 A、實務隱患。
- e4:`cs: []` 靜默不查寫進技能檔與實務隱患;S25 釘「`--config` 指到同目錄其他設定檔也放行」現況。改動處:範圍 4/5、S25、實務隱患、要人裁 5。
- e5:S14 加正向斷言 `_RULEPACK_SAMPLE_RE` 比對到 `configs/ast-grep/csharp/samples/bad/cs-empty-catch/EmptyCatch.cs`。改動處:S14、預期值表。
- i1:型錄檔頭「三張表、跟 Kotlin 同名三節」那句範圍 5 加一項改;`Systems/csharp規則包` 描述同步。改動處:範圍 5、S16。
- i2:〈檢查閘接法〉開頭與「`lint.json` 的 `dotnet build` 可留著」那句改成兩條並存(`lint.json`=ast-grep、`lint-project.json`=整專案建置);`linter精選目錄` 那行寫成補充。改動處:範圍 5。
- i3/s4/r3:RETIRE-IF 量法同時看 `stop-lint` 擋下與推送前 `lint-new` 的 C# 擋下,且同期鉤子 timeout/error 與 deliberate 要低才算零擋下;回退加「退完跑 `lumos lint-check --smoke`」。改動處:RETIRE-IF、回退。
- i4:S12 測試依〈回合結束檢查〉標題定位 json 圍欄;新小節用 `###`;「下一節」改指名〈檢查閘接法〉。改動處:範圍 5、S12。
- i5:範本旁寫「裝在別處(`LUMOS_HOME`)時換路徑;路徑錯會被判環境不可用、自動放行」。改動處:範圍 5、S12。
- s2:S9、技能檔、T6 措辭改「這回合改的檔(不分語言,`.md`/`.json` 等除外)超過 50 支」。改動處:S9、範圍 5、實測 T6。
- s3:範本明寫 `{LINT_FILES}`(不用 CSV),S12 加斷言。改動處:範圍 5、S12。
- r4:回退列出要撤的摘要行、`about_code` 項(`lumos remove`)、`anchor approve`;消費端寫「整個 `cs` 鍵刪掉」。改動處:回退、RETIRE-IF 撤除清單。
- r5:併入 s1。
- r6:舊稿的「樣本外」字樣與「全真」改「同批調參後 12 筆(形狀命中,不是該不該擋)」,並註明是舊規則數字、新規則落地時重量。改動處:摘要、實測 T8、依據來源、〈舊否決比對〉、要人裁 2。
- a2:好例已知誤報的檔名前綴改用 Kotlin 的 `review-fp-`(舊稿自訂前綴作廢);「一定被停放級命中」的語意由共用 `check.py` 的新參數 `--fp-must-hit` 提供(預設關)。改動處:PRIOR-ART、範圍 1、S2、預期值表、依據來源。
- a4:併入 a1。
- a5:範圍 6 加用 `lumos set` 更新 `Systems/csharp規則包` 的 `responsibility`(也負責 C# 告警規則包;自檢程式仍在 `Systems/kotlin規則包`)。改動處:範圍 6。

放行(不改)
- a3:一條規則一個檔。理由:計劃已披露(好比對、好改壞);共用 `check.py` 以規則 id 為單位檢查,不依檔案粒度;同語言 `csharp-choice` 是選擇點包,用途不同。

新增機制「不加它的最小解為什麼不夠」
- 共用 `check.py` 的 `--alert-pack` 參數模式:最小解是「C# 另寫一支自檢程式」,已被 `Systems/csharp規則包` 的 WHY 否決(兩份判準會漂);最小解 2 是「C# 包不自檢」,會讓代號、前綴、長度、技能文件一致性(S11/S17/S20)全沒守衛。所以只能共用並加參數。
- `--fp-must-hit`:最小解是直接沿用 Kotlin 的 `review-fp-`(只豁免、不強制命中);不夠,因為誤報被修好後豁免檔會留著過期、沒人叫它改名。
- `--require-ignores`:最小解是只靠人寫規則時記得帶 `ignores`;不夠,漏一條規則就會掃進 `obj/`、`bin/` 的產生碼(S22 守)。
- (原草擬的「跳過訊息改法檢查」參數已拿掉:最小解「C# 照 Kotlin 一律查分號與改用/改成」就夠,首批四條訊息都符合;編排者 r1 收貨時裁,待使用者複核。)
- 規則層 `ignores`(每條 C# 規則檔):最小解是改 `_stack_changed_ok` 或只靠 `.gitignore`;前者被風險分級共用(r1 s1 決定不改),後者擋不住「建置產物被送進 ast-grep」那一步;規則層 `ignores` 是 ast-grep 現成欄位,不新造機制。

## 實作紀錄

2026-12-07 落地(工作樹分支 csharp-l4-rulepack)。裁定處標「編排者依使用者『無人值守，你幫我做最佳判斷』授權代裁,待使用者複核」。

**量到的數字**
- 自檢:`--alert-pack` 對 C# 包輸出「告警規則包自檢通過:4 條規則(接閘 1、覆核 0、停放 3)」,離開碼 0。
- 訊息字數:SGC-1 46、SGC-2 57、SGC-3 85、SGC-5 120(上限 120)。
- 壞例 `EmptyCatch.cs` 被新版 `cs-empty-catch` 命中 3 處。
- Kotlin 輸出不變(S21):改動前後手動比對四份輸出與離開碼逐字相同——整套「規則 227 條,問題 0 個」、`--json`、`--choice-pack`「選擇點表 69 列,乾節點規則 3 列,問題 0 個」、`--catalog-only`。
- 測試子集(都 0 紅):`-k csharp` 171、`-k rulepack` 660、`-k lint_new` 295、`-k stop_lint` 79、`-k kotlin_rulepack` 526、`-k nodehome` 753、`-k choice` 3132。
- 逐道改壞:共用自檢新寫的判斷 36 處,第一輪 28 處翻紅、8 處存活,補斷言後 36 處都翻紅。

**跟條款字面不同的地方**
- `--catalog-section` 沒有預設值(Kotlin 型錄沒有單一節名),改成跟 `--catalog` 成對必給,只給一個以 2 結束。
- `--code-prefix` 不給時等於 Kotlin 現行的「任何大寫主題加數字」;`--id-prefix` 與 `--code-prefix` 都等於 Kotlin 預設時以 2 結束。
- `--catalog`、`--skill` 指的檔不在都算問題(離開碼 1)(代碼審 r1 c3 改;落地當時 `--skill` 指的檔不在只印「沒比對」)。
- 多查兩件:`--alert-pack` 與 `--choice-pack` 同給、規則包目錄不在,都以 2 結束。
- C# 包沿用 Kotlin 的嚴重度合法值檢查與「訊息不准含 `$`」檢查。
- S21 的測試釘的是「多塞新參數時 Kotlin 輸出逐字相同、照舊通過」加參數驗證;「跟改動前快照逐字相同」是手動比對(上面那一條),改動前的輸出放不進測試。
- 2026-12-24 起型錄那一行不再寫「(只提醒,不影響退出碼)」:有沒逐列查證的列就回失敗([[Projects/小缺口第二批_計劃]] 範圍 4)。S21 預期值表那一列留著 2026-12-07 的實測原文(表已簽核),現在的輸出以測試為準。
- S16 除了手動那一步,另在 S11 的測試裡用斷言驗。

**提交拆兩個(每支檔有家檢查的形狀)**
- 這次的程式檔只有共用自檢程式與測試總檔;`Systems/csharp規則包`、`Systems/linter精選目錄`、`Systems/回合結束寫法檢查` 三篇不是這兩支的家,放同一個提交會被擋。
- 不把共用自檢程式掛進那三篇(r1 a1、a5 裁定它只歸 `Systems/kotlin規則包`)。改成兩個提交:第一個放程式、測試、`Systems/kotlin規則包` 與本計劃、卷證;第二個只放規則檔、樣本、技能文件與那三篇節點(沒有程式檔,檢查逐提交判、不管純整理節點的提交)。

**代碼審第一輪修補(2026-12-07)**

卷證:`governance/review-reports/code-CSharp規則包地基/` 的三份席報告與 `r1-intake.md`。折十條、放行兩條。

- c1:四條規則檔的 `ignores` 從目錄名加兩種檔名(四項)改成只列產生碼檔名八項,共用 `check.py` 的必備清單同步;技能文件、型錄、規則檔註解寫明建置資料夾靠 `.gitignore`。
- a1:`alert_catalog_problems` 不再自己切節、取表頭、切格,改呼叫共用的 `section_table`,欄位數跟表頭不同的列會報。
- a2:`_sample_owner` 加根目錄參數(不給就是 Kotlin 現行),刪掉另寫的 `_alert_owner`。
- c3:`--skill` 明給但檔不在、`--catalog-section` 明給但型錄沒有那一節,都算問題、rc 1;輸出不再有「沒比對」。
- c4:`--catalog`、`--skill` 讀到非 UTF-8 接住,報成一行「誰: 問題」、rc 1,不噴 traceback(照 `template_problems` 的寫法)。
- c5:型錄的「規則 id」「級別」欄跟規則檔比(id 存在且代號對得上、級別等於規則所在目錄)。
- t3:技能文件要涵蓋規則包每一條規則;技能文件補上三條停放級規則的標註。
- c6:`cs-transactionscope-suppress-in-async` 補抓 `static async` lambda 與 `async delegate`(lambda 與匿名委派的 async 都是 modifier 子節點,ast-grep 0.51.2 實跑確認);壞例樣本 3 筆變 5 筆。
- t1:〈回合結束檢查〉的 15 條提醒改用只在那一句出現的整句或長片語比對,檔數上限從 `_LINT_WT_MAX_FILES` 讀來比。
- t2:S21 加絕對錨點——Kotlin 整套輸出的形狀、`--json` 的鍵與型別、整棵 Kotlin 複本改壞時問題數不是 0。
- 放行 c2(樣本命中門檻一處):S1 明寫「至少命中一處」,形狀回歸由各規則的 shape 測試擋。
- 放行 c7(自檢對規則數平方成長):4 條 0.17 秒、300 條約 39 秒,單次掃描有逾時;回頭條件記在 [[Systems/csharp規則包]] 的 `REVISIT:2027-06-07`。
- c1 的依據:Roslyn `GeneratedCodeUtilities.IsGeneratedCodeFile`(https://github.com/dotnet/roslyn/blob/main/src/Compilers/Core/Portable/SourceGeneration/GeneratedCodeUtilities.cs,2026-12-07 抓原始檔核對:`TemporaryGeneratedFile_` 開頭,去掉副檔名後 `.designer`、`.generated`、`.g`、`.g.i` 結尾,不分大小寫);`*.AssemblyInfo.cs`、`*.AssemblyAttributes.cs` 是 .NET SDK 寫進 `obj/` 的檔,沒另查微軟文件。
- S11 原本「沒有那一節印沒比對」改成算問題,是代碼審 c3 與架構席提醒後編排者代裁(依使用者「無人值守，你幫我做最佳判斷」授權,待使用者複核)。
- 量到的數字:`-k csharp` 287、`-k rulepack` 750、`-k lint_new` 295、`-k stop_lint` 79、`-k cs_choice` 997,都 0 紅;逐處改壞 90 處全紅;修前修後 Kotlin 整套、`--json`、`--choice-pack`、`--catalog-only` 四份輸出逐字相同;300 條規則的假包修前 39.9 秒、修後 39.5 秒。
- 新增測試 4 支(S27–S30),測試共 26 支。

**接上主線後的測試小修(2026-12-08)**

- 六支要真的 ast-grep 的測試(空 catch、async void、TransactionScope、ignores 只用檔名、工作樹新增告警、回合結束鉤子),本機沒裝 ast-grep 時原本印一句就結束;改成丟出「只驗到原始碼」的跳過訊號,跟主線其他同類測試一致。
- 起因:推送前檢查跑到零斷言守衛測試,它不准測試在一條斷言都沒跑的情況下安靜結束(看起來像通過)。只改測試的跳過寫法,規則、自檢、鉤子行為都沒動。

**結案後的樣本外量測(2026-12-08)**

- 停放的規則拿外部專案量過一次,沒有一條達到升級線,停放照舊;測試碼是誤報大宗,三種誤報要改規則形狀才救得了。細節與數字在 [[Verification/2026-12-08_CSharp停放規則樣本外量測]]。

## 附錄

**A. 規則本體(現行補丁原文再加 r1 折入的改動:`ignores`、SGC-1 新形狀、SGC-3 新訊息;前兩處 2026-12-07 已實跑(見 SGC-1 註解),SGC-3 新訊息是寫法示意;代號用定案前綴 SGC-;SGC-5 那條見現行補丁的 `rules-unwired/cs-transactionscope-suppress-in-async.yml`,落地時同樣要加 `ignores`;SGC-2 對 r1 c3/e3 的方法宣告限定與 `sender` 規則沒改寫法,落地時看樣本)**

```yaml
id: cs-empty-catch
language: csharp
severity: warning
message: "[SGC-1]接住所有例外的空 catch 把錯誤吞掉;改成記錄後重拋,或只接處理得了的型別"
ignores: ["**/*.g.cs", "**/*.g.i.cs", "**/*.generated.cs", "**/*.designer.cs", "**/*.Designer.cs", "**/TemporaryGeneratedFile_*", "**/*.AssemblyInfo.cs", "**/*.AssemblyAttributes.cs"]   # 設計審 r1 s1 加;代碼審 r1 c1 改成只用檔名;每條 C# 規則都帶
rule:
  kind: catch_clause
  all:                      # r1 c1 的形狀;2026-12-07 編排者用 ast-grep 0.51.2 實跑:catch{}、catch(Exception)、catch(System.Exception e){/* a **/} 命中,OperationCanceledException、帶 when、非空、自訂型別不命中(當時的 ignores 還含目錄名;代碼審 r1 c1 之後只略過產生碼檔名)
    - has: { field: body, kind: block, regex: '^\{(\s|//[^\n]*|/\*([^*]|\*+[^*/])*\*+/)*\}$' }
    - not: { has: { kind: catch_filter_clause } }       # 帶 when 的不命中
    - any:
        - not: { has: { kind: catch_declaration } }      # catch { }
        - has: { kind: catch_declaration, has: { field: type, regex: '^(System\.)?Exception$' } }
---
id: cs-async-void
language: csharp
severity: warning
message: "[SGC-2]async void 的例外呼叫端接不到、會直接砸掉程序;改成回傳 Task(事件處理器是唯一例外)"
ignores: ["**/*.g.cs", "**/*.g.i.cs", "**/*.generated.cs", "**/*.designer.cs", "**/*.Designer.cs", "**/TemporaryGeneratedFile_*", "**/*.AssemblyInfo.cs", "**/*.AssemblyAttributes.cs"]
rule:
  kind: method_declaration
  all:
    - has: { field: returns, regex: '^void$' }
    - has: { kind: modifier, regex: '^async$' }
    - not: { has: { kind: modifier, regex: '^override$' } }
    - not: { has: { field: parameters, regex: '\bsender\b|EventArgs\b' } }
---
id: cs-task-result
language: csharp
severity: warning
message: "[SGC-3]只抓 .Result:同步等 Task 可能死結或卡住執行緒池;改用 await(只比名字,分不出同名屬性;GetResult()、.Wait() 抓不到)"
ignores: ["**/*.g.cs", "**/*.g.i.cs", "**/*.generated.cs", "**/*.designer.cs", "**/*.Designer.cs", "**/TemporaryGeneratedFile_*", "**/*.AssemblyInfo.cs", "**/*.AssemblyAttributes.cs"]
rule:
  kind: member_access_expression
  regex: '\.Result$'
```

**B. 原型位置**
- 現行補丁(2026-12-06 工作四十八重產,基底 c555d354e,含 S17、S20):`/private/tmp/claude-501/s/634972713162/scratchpad/w48/w48-l4-rulepack-on-c555d354e.patch`(**r1 後過時:它在 C# 規則包目錄裡帶一支自寫的自檢程式,要重切成改共用 `kotlin-android/check.py` 加 `--alert-pack`**);第 5 層疊在它上面:`/private/tmp/claude-501/s/634972713162/scratchpad/w48/w48-l5-otel-on-l4.patch`(相對舊版只改 SGC-4 訊息)。**現行補丁基底是舊主線 c555d354e,含 `scripts/lumos` 與 `.lumos/config.json` 兩段 `.cs` 樣本排除修改;主線(b8434b27a)已認 `.cs`,落地時那兩段不套、補丁要重切(本計劃不改那兩處)。**上一版(沒有長度檢查):`/private/tmp/claude-501/s/634972713162/scratchpad/w43/w43-l4-rulepack-on-c555d354e.patch`、`/private/tmp/claude-501/s/634972713162/scratchpad/w43/w43-l5-otel-on-l4.patch`
- 最早的補丁:`/private/tmp/claude-501/s/634972713162/scratchpad/w18/w18-csharp-rulepack.patch`
- 技能檔對齊段:`/private/tmp/claude-501/s/634972713162/scratchpad/w28/w18-skill-md-aligned.patch`
- 改壞腳本與輸出:`/private/tmp/claude-501/s/634972713162/scratchpad/w18/mut.py`、`/private/tmp/claude-501/s/634972713162/scratchpad/w18/mut-out.txt`
- 用詞對照(「工作 N」= 編排者第 N 次派工的原型實驗,產物在 `/private/tmp/claude-501/s/634972713162/scratchpad/w<N>/`;編排者 = 派工並抽驗結果的主會談;對方會談 = 同時在做第 2 層的另一個會談):

  | 代號 | 是什麼 | 在哪 |
  |---|---|---|
  | 原草稿、工作九 | 這份計劃的第一版與它的實測(T1–T8) | `/private/tmp/claude-501/s/634972713162/scratchpad/w9/W9-L4-plan-drafts.md`、`/private/tmp/claude-501/s/634972713162/scratchpad/w9/work/` |
  | 工作十六 | 重讀另一份計劃的設計審卷證,借通用教訓 | `/private/tmp/claude-501/s/634972713162/scratchpad/w16/` |
  | 工作十八 | 第一版原型(P1–P8) | 上面「最早的補丁」與改壞腳本 |
  | 工作二十八 | 技能檔對齊段與第 5 層的 SGC-4 規則(P10) | `/private/tmp/claude-501/s/634972713162/scratchpad/w28/` |
  | 工作三十四、四十三 | 重對齊到 c555d354e、補 S17 與交易規則(R1–R8) | `/private/tmp/claude-501/s/634972713162/scratchpad/w34/W34-report.md`、`/private/tmp/claude-501/s/634972713162/scratchpad/w43/W43-REPORT.md`,輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/` |
  | 工作二十七 | 草稿 2(`Projects/CSharp資安靜態檢查_計劃`,另一份第 4 層計劃)的最小原型實跑:端點授權行為測試範本小專案 authtpl、SEC01、變體 V1(S19 引用) | 報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w27/W27-report.md`,小專案 `/private/tmp/claude-501/s/634972713162/scratchpad/w27/work/authtpl/` |
  | 工作四十七 | 設計稿預讀前掃:地基、資安、架構守衛三份稿的命中逐條處理,另跑 `lumos spec-gate` 與 `lumos lint` 試跑(含 ast-grep 找不到設定檔的 rc 6 探針) | 報告 `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w47/W47-REPORT.md`,輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w47/out/` |
  | 工作四十八 | 依對方會談裁定補訊息長度上限 120 字(S20、實測 X1–X5),重產第 4、5 層補丁 | 報告 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/W48-REPORT.md`,補丁與輸出 `/private/tmp/claude-501/s/634972713162/scratchpad/w48/`、`/private/tmp/claude-501/s/634972713162/scratchpad/w48/out/` |
  | w18 改壞 C1–C18、R1–R7、G1–G3、L1–L4、E1–E2、D1–D3 | 工作十八的逐道改壞表(預期值表引的) | `/private/tmp/claude-501/s/634972713162/scratchpad/w18/mut-out.txt`;跟〈實測〉表的 R1–R8(2026-12-06 重對齊)不是同一套 |
  | w34 改壞 G4 | 工作三十四的改壞表(技能文件代號改回舊前綴) | `/private/tmp/claude-501/s/634972713162/scratchpad/w34/W34-report.md`;跟 w18 的 G1–G3 不是同一張表 |

**C. 對現有程式的對照(當時基準 51b8c7b11,我用搜尋核對過名字存在;2026-12-06 在 c555d354e 重看過 `_RULEPACK_SAMPLE_RE`;2026-12-07 在主線 b8434b27a 重新 grep,下列名字仍都在 `scripts/lumos`)**
- `_lint_wt_allow`、`_lint_wt_cfg_inside`、`_LINT_WT_MAX_FILES`(值 50)、`_PITFALL_DIFF_TEST_PAT`、`_kt_toolchain_root`、`_stack_changed_ok`、`_cochange_excluded`、`_lint_sarif_claims`:都在 `scripts/lumos`。
- `_prefiltered`:在 `scripts/hooks/claude/stop-lint-hook.py`。
- `HOOK_BUDGET`:在 `scripts/merge-claude-settings.py`,不在 `scripts/lumos`。
- `_RULEPACK_SAMPLE_RE`:主線 b8434b27a 只有一個定義(`scripts/lumos`,在 `_CHOICE_LANGS` 之後),副檔名是 `.kt`、`.kts` 加語言表衍生的各語言副檔名,已含 `.cs`(舊基準 c555d354e 只認 `.kt`、`.kts`,所以舊補丁才多認 `.cs`,現在不需要)。用到它的地方見〈實務隱患〉那張表。

**D. 沒做、沒查到**
- `cs-empty-catch` 的新規則(只抓一般型別、不抓帶 `when`)2026-12-07 只在 8 行手寫樣本實跑過,開源專案的誤報量沒重量;共用 `check.py` 的 `--alert-pack` 還沒實作。
- 沒敲 `lumos impact`、`lumos pitfalls`、`lumos doctor`;`lumos spec-gate` 與 `lumos lint` 在 2026-12-06 對這份做過試跑(輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w43/out/`);2026-12-06 前掃收尾後再試跑一次(輸出在 `/private/tmp/claude-501/s/634972713162/scratchpad/w47/out/`)。
- 全套測試、ruff 沒跑;改到 `scripts/test_lumos.py`,推送前需要的簽章沒處理。
- 逐道改壞表在等價分支併掉與 ruff 小修之後沒整張重跑,只重跑 `-k csharp`。
- 編排者沒抽驗的:37 筆改壞表、16 組子集數字、ruff 前後計數。

## 要人裁

1. **代號前綴用 `SGC-`(補丁已改),規則 id 的小寫 `cs-` 不改。** 建議照這樣。id 是檔名與放行紀錄裡的名字,跟大寫代號不同空間;連 id 也改要動 4 支規則檔名、每條規則的兩個樣本目錄(共 8 個目錄、9 支樣本檔)、測試期望與放行紀錄裡的規則名。
2. **`cs-empty-catch` 的升級條件已經成立:這一版現在就升,還是延後(兩案並列,交設計審,作者不預選)。** 現行有效的升級線是 `[[Projects/規則包覆核兩級接新增告警閘_計劃]]` d3(誤報一成以下、判到 10 處以上);同批調參後 12 筆(形狀命中,不是該不該擋的判斷;舊規則的數字,新規則落地時重量),舊規則下看似兩個條件都過、新規則要重量才知道。原稿寫的「20 筆」出自已作廢的 `Projects/規則包語意覆核級命中走盲判_計劃`,不再用。
   - **A 案:現在就升。** `cs-empty-catch` 放 `rules/` 接閘(範圍 3 現在的寫法)。2027-03-05 的重量(新正規式、帶 `when` 的形狀、至少三個沒出現過的專案)當回頭檢查:誤報超過一成就降回停放。代價:樣本只來自四個專案、是舊規則量的;第一版就會擋人,冤枉時只能逐筆 `lint-waive`。另一條代價(r1 r2):升接閘後,file-scoped namespace 改寫或整檔重新縮排會讓既有空 catch 被當成新增、一次冒出一批(閘的既有取捨,指紋保留縮排,見 `_lint_new_norm_snippet` 註解);出口是 `lumos lint-waive` 逐筆放行,不改閘。
   - **B 案:延後,這一版四條全停放。** 理由:樣本只來自四個專案、量用的是舊正規式,要人裁第 3 項若改正規式,命中要重量。回頭日期 2027-03-05:用新正規式在至少三個沒出現過的專案重量,仍在一成線內就升。代價:第一版回合結束檢查接上了但一條都不擋,等於沒上線;`rules/` 要放 `.gitkeep`(P4);S1、S6、S10 與分級表的期望要改(S1 改成接閘級沒有規則、S6 與 S10 的玩具情境改成不擋),RETIRE-IF 的「連續 8 週零擋下」在 B 案下天生成立、要改量法。
3. **連續星號結尾的區塊註解漏報:修正規式,還是釘成已知漏。** 建議修(r1 c2/e1 折成修,S4 補三形壞例)。漏的方向只會少擋,修了只多抓「只有註解的 catch」,不會多冤枉人。代價是那 12 筆是用舊正規式量的,重量時要用新的。
4. **帶 `when` 的空 catch 算不算壞寫法。** **已裁(r1 c1,編排者依使用者「無人值守,你代簽」授權代裁,待使用者複核):不算命中。**理由:CA1031 只抓一般型別(https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1031),取消例外建議用 `when` 篩選(https://docs.particular.net/nservicebus/cancellation-and-catching-exceptions)。原建議「算、照現況命中」作廢;P7 量到的命中是舊規則的行為。
5. **白名單只看目錄,停放級擋不住人接錯。** 建議這一版不改 `_lint_wt_allow`(Kotlin 也一樣,要改應該兩包一起),先靠技能檔範本加上面那條回頭條件;現況(同目錄其他設定檔 `sgconfig-review.yml`、`sgconfig-unwired.yml` 也放行)由 S25 釘住(r1 e4)。
6. **這個包收不收「只對測試碼有意義」的規則。** 建議分開看:敷衍測試、防竄改那一族照舊否決不收;「測試碼裡的 API 誤用」可以收,但只准放停放級,升級前先過上面那條回頭條件。請設計審確認這個區分不算繞過 `Systems/test-guard` 的否決。
7. **自檢要不要認 `known-miss-`(壞例目錄下、已知抓不到的寫法)。** 建議收進地基,跟 `review-fp-` 對稱:這種檔必須三級都不命中,被命中就提醒「缺口補上了,把檔改名」。現在只有工作二十八自己的測試釘著(第 5 層補丁已經放了一支 `samples/bad/cs-metriccollector-null-scope/known-miss-VariableAndDefault.cs`)。沒原型。〈不做〉那條照這一項的裁定移動:裁成收就移進範圍 1、補條款與預期值。
8. **技能檔的家(已依 2026-12-06 裁定解決)。** 第 2 層新開的 `Systems/csharp規則包` 的 `about_code` 已列 `skills/csharp-idioms/SKILL.md`,不另開節點。第 2 層已合進主線(2026-12-07 讀 `Systems/csharp規則包` 的 frontmatter 確認 `about_code` 列了 `SKILL.md`、`checks-catalog.md`),本項已因第 2 層合併而解決;落地前仍用 `lumos impact --file skills/csharp-idioms/SKILL.md` 看一次家沒被改。
9. **型錄檔的協調順序(已因第 2 層合併而解決,內容改寫)。** 型錄檔 `checks-catalog.md` 已在主線、當時沒有〈告警型錄〉節,自檢對型錄印「沒比對」(舊行為)。現在不再有「誰先合」的卡關:本計劃落地時在既有檔新增〈告警型錄〉節與四列。剩下的順序問題:同一個提交把節補上,或先合規則包、之後再補節(期間自檢印「沒比對」,由 `by:2027-01-05` 那條回頭條件盯)。兩種都可行,請設計審裁,作者不預選。**後續(2026-12-07):** 落地時同一個提交把節與四列補上;代碼審 r1 c3 之後節不在算問題、rc 1,「先合規則包、之後再補節」這條路不再可行。
10. **`_RULEPACK_SAMPLE_RE` 與 `node_home.ignore`:誰先改(已因第 2 層合併而解決)。** 第 2 層已把兩處改成認 `.cs`,本計劃不改、撤除時也不動;現行補丁含那兩段修改,落地時不套、補丁要重切。S14 改寫成守衛測試,見驗收條款。
11. **S17 放第 4 層、技能檔標 SGC-1。** 被抓到的漏洞(SGC-4 寫錯)在第 5 層那行,但判準與代號規矩是這份管的,所以判準與測試放第 4 層,第 4 層技能檔先標 SGC-1 讓測試有真東西可比;第 5 層的 SGC-4 自動被涵蓋。建議照這樣。另一個做法是全放第 5 層(第 4 層不標代號、測試只比第 5 層那行),但那樣第 4 層單獨合入時沒有守衛。
12. **S17 不抓文件裡零散出現的 `CS-數字`。** 建議維持:第 2 層選擇點型錄的 CS-n 列號可能出現在技能文件,抓了會誤報;要抓得等第 2 層定好技能文件怎麼引用它的列號。
