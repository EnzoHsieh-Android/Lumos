# CSharp選擇點回指_計劃 前置檢查報告

被查文件:`/Users/enzo/harness/lumos-csharp-l2/docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md`
對照程式:`/Users/enzo/harness/lumos-csharp-l2/scripts/lumos`(HEAD 396f5bd50,行號是這一版的實際行號)、`configs/ast-grep/kotlin-android/check.py`。
驗法:自己用 grep/sed 讀片段;另用 `python3.14 -I` 匯入 scripts/lumos 對現有函式餵樣本(`_choice_excluded`、`_choice_ctx_safe`、`_strip_c_comments`、`_choice_is_test`、`_choice_compile_cmd`、`_KILL_COMPILE_RE`、`_platform_compile_flag`),探針檔放在 scratchpad,沒動 repo。

統計:① 7 條、② 4 條、③ 6 條、④ 9 條(錯或半對),另列 ④ 已驗 17 條。

---

## 一、命中清單

### ① 未定義的詞

**①-1 「語法樹工具」從頭到尾沒說就是 ast-grep**
- 原句:「各自呼叫一次語法樹工具(一次呼叫只帶一個規則包)、結果併成同一份清單。」(範圍 2)
- 事實:〈用詞〉沒有這個詞;只有〈實測〉第一次出現 `ast-grep scan`。程式裡呼叫的是 `_choice_scan`(scripts/lumos:82111)。
- 建議:〈用詞〉加一條「語法樹工具:ast-grep(程式 `_choice_scan`),一次呼叫只能帶一份 sgconfig」。

**①-2 〈用詞〉只把四個詞丟給別篇,其餘核心詞沒定義**
- 原句:「**合批編譯檢查**、**無效壞法**、**跳過集合**、**候選用完**:照 [[Projects/選擇點存活回指條款_計劃]]〈用詞〉,這一層不改定義。」
- 事實:文件通篇用到「選擇點表」「乾節點(規則)」「錨點」「型別前提」「列號」「行指紋」「守的測試」「碰到的計劃」「生效日」「壞法身分(`new_sha`)」,本篇〈用詞〉都沒寫、也沒指到定義處。這些定義在 [[Projects/改動選擇點都要有需求守住_計劃]] 的〈用詞〉(行 75、91-104)。
- 建議:〈用詞〉加一行「選擇點表、乾節點規則、錨點、型別前提、行指紋、壞法身分、守的測試、碰到的計劃、生效日:照 [[Projects/改動選擇點都要有需求守住_計劃]]〈用詞〉」。

**①-3 「合併快篩」「感染觀測」「逐測試覆蓋」只有名字,沒說是什麼**
- 原句:「合併快篩、逐測試覆蓋選測試、感染觀測:這三個加速與觀測機制是照 Gradle 寫的,C# 第一版不做。」(不做)
- 事實:沒有一句定義;沒有脈絡的讀者不知道它們各自做什麼。對應程式:`_KillMerge`(29965)、`_choice_cov_*`(83527 起)、`_ChoiceKillRun.infect`(84489)。
- 建議:各補半句,例:「合併快篩=把守的測試合成一次 Gradle 呼叫、只用來確認全部存活;感染觀測=存活後插觀測式看壞法有沒有真的改變值;逐測試覆蓋=用 JaCoCo 只跑經過那一行的測試」,並連到定義它們的計劃([[Projects/選擇點變異加速_計劃]]、[[Projects/選擇點變異覆蓋選測試_計劃]])。

**①-4 「情境題(另一個機制)」沒指名**
- 原句:「情境題(另一個機制)用的副檔名常數與取改動段落的函式不動」(範圍 2)、S3「情境題的段落計算 應 回空」
- 事實:程式裡是 `kt-situation` 問題與 `_kt_situation_segments`(43909),本篇沒給名字。
- 建議:改成「情境題(`kt-situation`,`_kt_situation_segments`)」。

**①-5 「傾印檔的坑」「掛住時建議加的參數」沒有內容、〈實測〉也沒量過**
- 原句:「(怎麼宣告平台、`run_cmd` 怎麼寫、兩個開跑前檢查、掛住時建議加的參數與傾印檔的坑)」(範圍 8)
- 事實:全文沒有說是哪個參數、哪種傾印檔;〈實測〉只記「掛住 2 筆」,沒記傾印。讀者無法實作這一節,也無法驗。
- 建議:寫明參數名與坑(例:`--blame-hang-timeout`、產出的 `Sequence_*.xml` 或傾印檔位置與清理),或改成「實機驗收時再寫」並從範圍移出。

**①-6 條款用到的結果字眼沒定義**
- 原句:S12「那個壞法 應 記「跑不出結果」、原因是壞法編不過、同組其餘測試不再跑」;S2/S3「同一個 `new_sha`」;S11「記一筆 invalid」
- 事實:「跑不出結果」=verdict `no_result`、「同組」=`_CHOICE_STOP_ON`(82998)、`new_sha`=壞法身分的一欄,都只定義在別篇或程式。
- 建議:〈用詞〉加三詞(`跑不出結果`、`同組停`、`new_sha`)各一句,或連到 [[Projects/改動選擇點都要有需求守住_計劃]]〈用詞〉。

**①-7 「第 0 層」「第 3 層」「LandmarkMember 的複本」在使用處沒連結**
- 原句:「第 0 層讓推送判定小結與列出選擇點的指令對 `.cs` 印「選擇點只看 Kotlin」。」(範圍 7);「留給第 3 層「認 C# 測試專案」一起修」
- 事實:「第 0 層」=[[Projects/CSharp誠實層_沒檢查要講_計劃]],只在〈依據來源〉表和 related 出現連結;「LandmarkMember」是消費專案,本篇沒說在哪。
- 建議:首次出現處加連結或括號說明。

### ② 壞引用

**②-1 「候選用完」不是那篇〈用詞〉裡的詞**
- 原句:「**合批編譯檢查**、**無效壞法**、**跳過集合**、**候選用完**:照 [[Projects/選擇點存活回指條款_計劃]]〈用詞〉」
- 事實:`選擇點存活回指條款_計劃.md` 行 73-96 的〈用詞〉只有「合批編譯檢查」「無效壞法」「跳過集合(skip)」「沒有可用壞法」;沒有「候選用完」。程式的狀態字是 `exhausted`(顯示字樣「沒有可用壞法」)。
- 建議:「候選用完」→「沒有可用壞法(`exhausted`)」,範圍 6、S11、預期值表同改。

**②-2 〈預期值表〉的「來源」欄引用「程式地圖」,這不是 repo 內的東西**
- 原句:S3「本計劃範圍 2(程式地圖:情境題與選擇點共用副檔名常數)」;S5「(程式地圖:守的測試不分語言會假存活)」;S6「(程式地圖:覆蓋路徑是 Gradle 專屬)」;S8「程式地圖:自檢模組載入失敗會連情境題一起壞」
- 事實:「程式地圖」是 `/private/tmp/.../l2-codemap.md` 的暫存檔,repo 裡沒有;下一個 session 查不到。
- 建議:換成函式名。S3→「`_KT_SIT_EXTS` 43701 被 `_kt_sit_hunks` 43709 與誠實層共用」;S5→「`_choice_guard` 83180 只留 kotlin-junit」;S6→「`_choice_kill_cov` 86524 走 Gradle init script」;S8→「`_KT_DT_ROWS, _KT_DT_ERR = _kt_decision_table()` 在模組載入時執行(`_kt_decision_table` 附近)」。

**②-3 「代碼審手冊「改動選擇點」那段的「Kotlin 專案」」找不到這個名字**
- 原句:「代碼審手冊「改動選擇點」那段的「Kotlin 專案」改成列出支援的語言」(範圍 8)
- 事實:沒有叫「代碼審手冊」的檔。實際含「Kotlin 專案」字樣的地方:`skills/lumos-code-loop/SKILL.md` 行 16(「**改動選擇點**(Kotlin 專案;…」)、行 84(「Kotlin 專案再做一次選擇點預判」);`skills/lumos-project-notes/commands/06-代碼審與推送.md` 行 7(「Kotlin 專案記通過前會先做選擇點預判」)。
- 建議:寫明這三處檔名與行。

**②-4 `lands_in` 的 `Systems/csharp規則包` 不存在,且沒標「新開」**
- 原句:frontmatter `lands_in: - Systems/kotlin規則包 - Systems/csharp規則包 - Systems/guard-kill`
- 事實:`docs/lumos-toolchain-knowledge/Systems/` 只有 `kotlin規則包.md`、`guard-kill.md`;沒有 `csharp規則包.md`。CLAUDE.md 說 lands_in 可寫「新開哪一篇」,但文件沒標明。
- 建議:在範圍 4 或 8 加「新開 `Systems/csharp規則包`(`lumos new system csharp規則包 --code configs/ast-grep/csharp-choice/… --responsibility …`)」,否則實作者會以為它已存在。

### ③ 範圍自相矛盾

**③-1 入口數:範圍講六個,條款與預期值表只列五個**
- 原句:範圍 2「選擇點的六個入口(列出選擇點、跑壞法、推送前判定、存活判讀材料、放行、人裁補條款時指定選擇點)…同一行在六個入口挑到的壞法相同」;S3「列出選擇點、推送前判定、放行、存活判讀材料、人裁指定選擇點 對同一行 應 挑到同一個壞法」、預期值表 S3「同一行,五個入口各算一次」
- 事實:條款少了「跑壞法(choice-kill)」。choice-kill 走 `_choice_kill_scan`(83460→83464/83471),是六個入口之一。
- 建議:S3 與預期值表補上「跑壞法」,改「六個入口」。

**③-2 〈不做〉說三個機制的回頭條件在〈實務隱患〉,實際只有一個**
- 原句:「合併快篩與感染觀測對非 Gradle 指令本來就會自己退回;逐測試覆蓋見範圍 3 最後一項。回頭條件見〈實務隱患〉。」
- 事實:〈實務隱患〉只有一條 `REVISIT:2027-02-08 …決定要不要做合併快篩的 dotnet 版`;逐測試覆蓋與感染觀測沒有回頭條件。專案鐵則 4 要求承認的限制附回頭條件。
- 建議:再加兩條 `REVISIT`,或把〈不做〉那句改成「合併快篩見 REVISIT 2027-02-08;逐測試覆蓋、感染觀測不排回頭」並說原因。

**③-3 範圍 3 第一條的三個條件,條款只驗了兩個**
- 原句:範圍 3「專案宣告了那個語言的測試平台,而且改到的行裡有那個語言的正式碼,而且碰到的進行中計劃日期不早於那個語言的生效日」
- 事實:S4 驗了宣告與日期,沒有「改到的行裡沒有 C# 正式碼 → 不要求」(現有 `_choice_requirement` 86632 的 `return False, "改到的行沒有 Kotlin 正式碼"` 對 C# 要改成逐語言,是新分支)。
- 建議:S4 加一句、預期值表加一列(例:只改 `Foo.Tests/VmTests.cs` → 不要求、原因含「沒有 C# 正式碼」)。

**③-4 S7「型錄檔頭的列數 應 等於表裡的列數」,範圍 4 沒寫 C# 型錄檔頭**
- 原句:S7「型錄檔頭的列數 應 等於表裡的列數」;範圍 4 型錄檔只寫「〈選擇點表〉〈乾節點規則〉兩節」
- 事實:現有的檔頭重數檢查在 check.py 631-633(`- 選擇點表:(\d+) 列` 與 `乾節點規則:(\d+) 列`),掛在 Kotlin 型錄的整份檢查裡(`choice_tables(text, rules_dir=False)`)。C# 型錄是另一支檔,檔頭格式與檢查掛在哪,範圍沒寫。
- 建議:範圍 4 寫明 C# 型錄檔頭那一行的格式,以及自檢函式用語言參數重數。

**③-5 範圍 8 的文件與基準耗時,S14 沒收**
- 原句:範圍 8「…並在 LandmarkMember 的複本量一次基準耗時,寫進 Verification」;S14 `[manual:…]` 只驗「殺掉、存活、編不過換候選各至少一筆,推送前擋存活那行」
- 事實:基準耗時、skill 〈選擇點〉一節、手冊改字都在範圍裡,沒有條款(S14 是 manual)。
- 建議:S14 的 manual 說明補「並貼 LandmarkMember 複本的基準耗時」,或把這兩項明寫成「不綁條款」。

**③-6 〈實測〉開頭說「做了兩件事」,下面有四條**
- 原句:「2026-12-05 在本機…做了兩件事,原始紀錄在實機驗收筆記」;下接編號 1-4(語法樹規則、壞法候選、dotnet 的三個陷阱、成本)
- 事實:數量對不上;〈依據來源〉引用「〈實測〉2」「〈實測〉1」,編號用法是對的,只有「兩件事」是錯字。另「原始紀錄在實機驗收筆記(實作完成時寫進 Verification)」目前在 `docs/lumos-toolchain-knowledge/Verification/` 下沒有對應筆記(只有 `2026-12-05_CSharp檢查閘實機驗收.md`,是第 1 層的)。
- 建議:「兩件事」→「四件事」;「原始紀錄」改寫成「尚未寫入,實作時補」。

### ④ 機械宣稱驗語意:不成立或只對一半

**④-1 誠實層:文件說「第 0 層…印選擇點只看 Kotlin」「沒宣告時照列」,程式不是這樣**
- 原句:範圍 7「第 0 層讓推送判定小結與列出選擇點的指令對 `.cs` 印「選擇點只看 Kotlin」。這一層之後:專案宣告了 C# 測試平台時,`.cs` 不再被列為沒看的檔;沒宣告時照列,原因改寫成「專案沒有宣告 C# 測試平台」。」;白話「沒寫的專案照第 0 層的做法講「沒檢查」」;預期值 S13「沒宣告,改 `src/App/Vm.cs` | 清單含它;原因含「沒有宣告 C# 測試平台」 | …第 0 層既有行為」
- 事實:
  - 「選擇點只看 Kotlin」只在 `_unseen_choice_lines`(87857-87867)的 `choice-points` 輸出。推送判定小結(`_cl_say_unseen`,87936-87950)印的是「提醒:這個分支改到、沒被看過的檔——選擇點 N 支 .cs」,沒有「選擇點只看 Kotlin」這句。
  - 沒宣告時什麼都不印:`_unseen_files`(87799)在 `_unseen_decl(rr)` 回 None 時回 None → `_unseen_choice_lines(None)` 回 `[]`(87859)。`_unseen_decl`(87733)的設計就是「沒宣告不判、不唸」(第 0 層計劃行 45 同)。
  - 只宣告 Kotlin(`kotlin-junit`)的專案改 `.cs`:宣告副檔名集合是 `{".kt"}`,`.cs` 不在其內(87820 `ext not in decl`),也不列。
  - 所以「沒宣告時照列、原因含『沒有宣告 C# 測試平台』」現在從沒發生過,也沒有「原因」這個欄位;要做出來是新行為(要改 `_unseen_decl` 的語意或另加一道),不是「第 0 層既有」。
  - 範圍 7 第一句(宣告了 C# 後 `.cs` 不被列)是對的方向:`seen_exts` 目前是 `_KT_SIT_EXTS`(82937、87919),`.cs` 宣告後會被列;改成語言表副檔名就會消失。
- 建議:範圍 7 改成「專案宣告了 C# 測試平台時,`.cs` 不再被列為沒看的檔(`choice-points` 的「選擇點只看 Kotlin」行與放行小結的「選擇點 N 支」都不含它);沒宣告 C# 平台時照第 0 層:不判、不唸」,刪掉「原因改寫成…」。S13 第二個情境改成「沒宣告 → 輸出不含任何沒看提醒」,白話那句同改。若確實想要新行為(沒宣告也講),要另寫並說明它改了第 0 層的 [[Projects/CSharp誠實層_沒檢查要講_計劃]] 哪一條。

**④-2 「取改動段落的函式不動」與「選擇點改用語言表自己的副檔名」不能同時成立**
- 原句:「情境題(另一個機制)用的副檔名常數與取改動段落的函式不動:選擇點改用語言表自己的副檔名,不再借情境題的常數,所以 C# 檔不會被拿去對 Kotlin 的情境決策表。」(範圍 2)
- 事實:選擇點取 hunk 走的就是那支函式:`_choice_changed`(82046)在 82053 呼叫 `_kt_sit_hunks(repo_root, rng)`,而 `_kt_sit_hunks`(43705-43709)內部 `*(f"*{e}" for e in _KT_SIT_EXTS)` 寫死只取 `.kt`。要讓選擇點拿到 `.cs` 的 hunk,必須改這支(加副檔名參數)或另寫一支;「不動」做不到。另外它的錯誤訊息也寫死「有一支 .kt 的檔名讀不出來」(43714)。
- 建議:改成「`_kt_sit_hunks` 加一個副檔名參數,預設 `_KT_SIT_EXTS`;情境題的呼叫(43927)不傳參數、行為不變;選擇點傳語言表的副檔名」,並在 S3 加一條對現有情境題輸出的不變驗證。

**④-3 「邊界互換排第一」不會自動套到 C# 列**
- 原句:範圍 4「比較 `>`、`<`、`>=`、`<=`(互換與 `true`、`false`,邊界互換排第一)」;預期值 S9「`if (a > b) {` | 第一個候選 `if (a >= b) {` | …(邊界互換排第一,沿用 Kotlin 做法)」
- 事實:排第一靠 check.py 的 `CHOICE_FIRST_CAND = {"C-1": …, "C-2": …, "C-3": …, "C-4": …}`(check.py 約 1424),用列號對映;`_choice_first_cand`(1572)只對「表裡有這個列號且類別是 ROR」的鍵起作用,其餘鍵不起作用、不回報。C# 列號是 `CS-n`,這個對映對它完全不生效,S9 第一個候選會變成隨機。另 `_choice_boundary_hint`(81820)寫死 `C-[1-8]`,C# 的邊界提示也不會出。範圍 4 的自檢程式讀表函式加語言參數那條,只列「列號前綴、規則包位置、樣本副檔名」,沒列 `CHOICE_FIRST_CAND`。
- 建議:範圍 4 加「`CHOICE_FIRST_CAND` 依語言各一份(C# 的鍵是 `CS-<n>`);`_choice_boundary_hint` 的列號判法改查語言表」,並在 S9 之外加一條「C# 型錄裡 ROR 列沒對映就整張表判壞」的自檢條款。

**④-4 〈實務隱患〉「讀被推送版本的設定」不實**
- 原句:「`run_cmd` 是專案自己設定的指令,照現有信賴邊界(讀被推送版本的設定)」(權限／資安)
- 事實:平台與 `run_cmd` 讀的是工作目錄:`_choice_requirement` 的 `load_platforms(rr)`(86626)、`_choice_guard` 的 `_platform_test_index(rr)`(83150 → 26327,內部 `load_platforms(repo_root)`),都是讀 `rr/.lumos/config.json`。只有 `choice.skip_dirs` 讀可信版本(`_choice_skip_dirs_at`,見 `_unseen_prep` 說明)。
- 建議:改成「`run_cmd` 讀工作目錄的 `.lumos/config.json`(同現有 Kotlin 路徑);只有 `choice.skip_dirs` 讀可信版本」,並評估「宣告了 C# 平台」讀的是哪一版(範圍 3 要新寫讀設定的函式,要選一邊寫明)。

**④-5 「合批編譯檢查對 C# 平台預設開」少了一處要改:`_platform_compile_flag`**
- 原句:「合批編譯檢查對 C# 平台預設開:`run_cmd` 是 `dotnet test …` 形狀時,編譯指令推成同一段參數的 `dotnet build`…」(範圍 6)
- 事實:
  - 預設值在 `_platform_compile_flag`(6498-6508):`profile_name in ("kotlin-junit", "java-junit") and _choice_compile_cmd(run_cmd) is not None`;`csharp-xunit` 不在名單,現在預設 False。
  - `_choice_compile_cmd`(30206)內部先走 `_choice_merge_shape`(29757,Gradle 專屬)+ `compile<變體>UnitTestKotlin`;對 dotnet 指令回 None(我用 `python3.14 -I` 實測:`_choice_compile_cmd("dotnet test App.Tests --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true")` → `None`)。`_choice_kill_compile_plats`(86545)與 `_KillCompileCore`(30293)也直接叫它。
  - 截斷時保留錯誤行的 `_CHOICE_COMPILE_KEEP_RE = r"^e: "`(30181)與 `_choice_compile_errors` 的 `_CHOICE_COMPILE_ERR_RE`(30180,只認 `e: file://…kt:行:欄`)都寫死 Kotlin。dotnet 錯誤行首是路徑,輸出超過 256KB(`_KILL_OUT_CAP` 29197)被截斷時中段的 `error CS` 行不會被保留。
  - 範圍 1 的語言表欄位寫了「合批編譯的指令推法與錯誤行樣式」,但沒有列「截斷時保留的行樣式」,也沒提 `_platform_compile_flag` 的預設。
- 建議:範圍 6 加三點:`_platform_compile_flag` 的預設改查語言表;`_choice_compile_cmd` 依平台 profile 分流;`_CHOICE_COMPILE_KEEP_RE` 一併放進語言表。

**④-6 生效日「逐語言」:推送圈最前面的總閘只看 Kotlin 的日期**
- 原句:範圍 3「生效日逐語言:Kotlin 照舊(`LUMOS_CHOICE_SINCE`);C# 的生效日是 2026-12-08,環境變數 `LUMOS_CHOICE_SINCE_CSHARP` 可覆寫。」;S4「`LUMOS_CHOICE_SINCE_CSHARP` 應 只改 C# 的生效日、不改 Kotlin 的」
- 事實:`_choice_push_round`(86924-86936)開頭 `since = _choice_since()`;`since > 今天` 就整圈 `return []`,不分語言;且「被環境變數關掉」那行只在 `_choice_push_has_kotlin(rr)` 為真時印(86933)。測試執行器預設 `LUMOS_CHOICE_SINCE=9999-12-31`,所以在測試環境整圈就是關的:C# 若只在 `_choice_requirement` 裡逐語言判,端到端(`_choice_push_round`)的 C# 測試會被總閘擋掉;反過來 Kotlin 的日期被覆寫到未來時 C# 也被關掉。
- 建議:範圍 3 寫明總閘改成「所有語言的生效日都晚於今天才整圈不跑(取最早的一個)」;S4 加端到端一條(`LUMOS_CHOICE_SINCE=9999-12-31` 且 `LUMOS_CHOICE_SINCE_CSHARP=2026-12-01` 時,C# 改動仍被要求)。

**④-7 S9「`+ b * c` 加括號」這條在現有 Kotlin 邏輯下本來就會加括號,驗不到「C# 不套用換行免括號」**
- 原句:範圍 5「放回原處要不要加括號:C# 換行不結束陳述,所以 Kotlin「隔了換行就不用加」那一條在 C# 不套用」;S9「`r = a\n    + b * c;` 的 `*` 換成 `+` 應 加括號成 `(b + c)`」
- 事實:`_choice_ctx_safe`(82293-82305)的換行免括號條件只看「節點後面」(`nl and not 運算子開頭`);節點 `b * c` 前一個非空白字元是 `+`,`ok_pre` 本來就是 False。我實測 `_choice_ctx_safe(b"r = a\n    + b * c;", …)` → `False`(不改程式也加括號)。真正會被 Kotlin 規則誤判的是「節點後面隔了換行、下一行以 `is`/`as`/`and`/`or` 等非符號詞開頭」,實測 `var ok = a * b\n   is int;` 的 `a * b` → `True`(誤判成不用括號)。
- 建議:S9 與預期值改用 `var ok = a * b\n   is int;` 把 `*` 換成 `+` 之類的情境(預期 `(a + b)`),才會在實作前翻紅。

**④-8 〈用詞〉「宣告了 C# 測試平台」:與第 0 層判法不一致、「打錯 profile 名退回預設」只對單平台**
- 原句:「`.lumos/config.json` 明寫 `test_profile` 是 `csharp-xunit`,或 `platforms` 裡有一個平台的 `profile` 是 `csharp-xunit`。沒有設定檔、沒寫、或 profile 名打錯時,工具內部會退回 `csharp-xunit` 預設值——那種不算宣告。」
- 事實:
  - 退回預設:成立於單平台路徑。`load_platforms`(6536-6538)`name = cfg.get("test_profile") or "csharp-xunit"`,不在 `TEST_PROFILES` 就改成 `csharp-xunit`;`load_test_profile`(6447-6452)同。已驗。
  - 但 `platforms` 裡 profile 打錯不是「退回預設」,是 `raise ValueError`(6545-6546),呼叫端的處置要另寫(`_choice_requirement` 的 `load_platforms(rr)` 現在直接往外丟,`_choice_push_scan` 接成「判不了要不要求」)。
  - 第 0 層的宣告判法 `_unseen_decl_cfg`(87714-87730)是「`platforms` 非空時**每個**平台的 profile 都要在 `TEST_PROFILES`」才算宣告;本篇寫的是「有一個平台的 profile 是 csharp-xunit」。兩份定義不同:混合了打錯 profile 的平台時,第 0 層判不宣告,本篇判宣告。
- 建議:〈用詞〉改成「照 `_unseen_decl_cfg` 的判法讀設定一次,再看各平台 profile 名有沒有 `csharp-xunit`」,並寫明 `platforms` 內 profile 打錯時的行為(沿用 ValueError 的路徑,或判不宣告)。

**④-9 「表壞」現行是擋下,不是「算不出來」**
- 原句:範圍 2「某個語言的型錄或規則包壞了,只有那個語言的檔算不出來(推送前照現在「表壞」那條路處理),另一個語言照常。」;S2「`.cs` 那支 應 回報表壞」
- 事實:現行 `_choice_push_scan`(86888-86912):`_choice_tables()` 回 `why`(表壞)→ `_choice_bad(...)`、記 `blocked`「表壞」、回 `("bad", [bad])` 擋推送;只有「檔不在(`missing`)」才提醒後 `skip`(86903);「算不出來」是另一條 `unverified`(只提醒)。文件把「算不出來」與「表壞」混在一起,實作者不知道 C# 型錄壞時要擋(表壞路)還是放行(unverified 路)。
- 建議:寫明「C# 表壞 → 擋下(同 Kotlin 的 `bad`),但只在這次改到 C# 正式碼且要求時才讀 C# 表;Kotlin 表照常」。

---

## 二、④ 已驗(宣稱成立)

- 已驗:「沒有設定檔時…退回 `csharp-xunit` 預設值」(單平台)— `load_platforms`:6536-6538、`load_test_profile`:6447-6452。(多平台打錯 profile 見 ④-8。)
- 已驗:「Kotlin 的條件照現在(看 `load_platforms` 回傳有沒有 `kotlin-junit`)」— `_choice_requirement`:86620-86626。
- 已驗:「改到的行沒有 Kotlin 正式碼」「專案沒有 kotlin-junit 平台」這兩句訊息各一處 — `_choice_requirement`:86626、86632。
- 已驗:S1「kotlin 列的平台 profile 名…(改動前三處字面值)」— `_choice_guard`:83180、`_choice_requirement`:86626、`_choice_push_has_kotlin`:86883,正好三處。
- 已驗:「治理帳的判定鍵是(檔, 行指紋)」— `_choice_ledger_index`:83044-83054 以 `(e["file"], e["fp"])` 建索引;`_choice_fp`:82493 只用檔路徑加前後各 2 行,與語言無關。
- 已驗:「選擇點的六個入口共用同一組讀表與計算函式」— `_choice_tables()`+`_choice_compute()` 的呼叫點:`cmd_choice_points`(82939/82947)、`_choice_kill_scan`(83464/83471,供 `choice-kill` 與 `situation-rule --point`(87121 經 `_situation_rule_point_target`))、`_choice_layer_scope`(84940/84944,存活判讀材料)、`_choice_push_scan`(86901/86915)、`_choice_waive_target`(87062/87066,放行)。六個入口都在。
- 已驗:「一次呼叫只帶一個規則包」— `_choice_scan`:82111-82160 只取 `_CHOICE_CFG_REL` 一份 `--config`;整批 `_choice_scan_batch`(82165)與逐檔 `_choice_scan_one`(82199)都只帶一個 `--config`。單檔時直接逐檔跑(82155 `len(names) > 1` 才整批)。
- 已驗:「運算元有 `null` 字面值的前提」(C# 可沿用)— `_choice_excluded`:82350-82356 `"null" in ops`,`ops` 是 `$A`/`$B` 去空白原文;實測 `B="null"` → 排除。前提:C# 規則的 metavariable 必須叫 `$A`/`$B`。
- 已驗:「候選用完比照乾節點不擋」— `_choice_needs_disposition`:86641 只有 `mutant`/`not_unique` 要處置,`arid` 與 `exhausted` 都不要求;對應 [[Projects/選擇點存活回指條款_計劃]] 行 55「候選用完的行比照乾節點不擋」、S17。
- 已驗:「C# 骨架指令既有寫法 `TreatNoTestsAsError=true`」— `_SKELETON_RUN_CMD["csharp-xunit"]`:38522 = `dotnet test --filter FullyQualifiedName~{method} -- RunConfiguration.TreatNoTestsAsError=true`。
- 已驗:「逐支跑階段判編不過的現有正則」(Kotlin 專用,對 C# 不命中)— `_KILL_COMPILE_RE`:29148;實測 `/w/src/App/Vm.cs(5,20): error CS0019: Operator…` → `None`;`_KillHooks.note`:29708-29711 只在 `rc≠0 且沒逾時` 時設 `_compile_err`;`_choice_kill_judge`:83219、83223 `compile_error` 先於 `killed`,所以 S12 第二列(含測試名與 `error CS` 仍是編不過)在補了判法後成立。
- 已驗:「合併快篩與感染觀測對非 Gradle 指令本來就會自己退回」(有補充)— 合併:`_kill_merge_ready`:31108-31120 `_choice_merge_shape` 回 None → `_kill_merge_off(…,"指令形狀不支援")`,每個平台每次印一行 `⚠ …這次不合併` 到標準錯誤;感染:`_infect_eligible`:84538-84546 的 `plat_ok` 要 `_choice_compile_cmd` 與 `_choice_merge_shape` 都非 None,C# 即使補了 dotnet 的編譯指令,`_choice_merge_shape` 仍是 None,所以每個存活寫一筆 `infect` 事件 `unobserved`、原因「平台組不能合併或編譯」(30591-30625)。補充:不是靜默退回,每次會有一行警告與每個存活一筆無資訊事件,〈不做〉可順手寫明。
- 已驗:「`ast-grep` 規則把泛型/剖錯形狀漏掉」之一 — `ast-grep 0.51.2` 實測:`F(a < b, b > c)` 被剖成 `ERROR`+`invocation_expression`,`-p '$A > $B'` 對同一行只中 `a > b` 一處,漏掉 `b > c`。(另一形狀 `(a) - b`、裸樣式被規則檔拒收、91 筆換法統計,我沒重跑,見下節。)
- 已驗:「沿用現有的逾時、程序群組收尾與輸出上限」— `_kill_run`:29151-29190 `subprocess.Popen(shell=True, start_new_session=True)`;`_KILL_OUT_CAP`:29197 = 256KB。
- 已驗:「外來文字…照現有的控制字元轉寫」— `_kill_esc`:27839。
- 已驗:註解與字串剝除(S10 最後一列)對 C# 字串形狀 — `_strip_c_comments`(6969)實測(兩條路徑結果相同):`$"a // {x}"`、`@"q""//x"`、`"""x > y"""`、`$$"""{{x}} > y"""`、`'"'` 字元字面值都被空白蓋掉、註解被剝掉,字串外的 `a > b` 保留。
- 已驗:〈不做〉「測試檔判法的洞」— `_choice_is_test`(81926)實測:`src/Foo.Tests/Helpers/X.cs` → False、`src/App.Tests/Helper.cs` → False(被當正式碼);`Foo.Tests/VmTests.cs`、`src/Foo.Tests/VmTests.cs` → True。與文件描述一致。
- 已驗:〈舊否決比對〉三條 — [[Projects/選擇點變異加速_計劃]] 行 24〔不選〕與行 160「不新增平台欄位」;[[Projects/選擇點存活處置提速_計劃]] 行 29〔不選〕「工具自己猜」;[[Projects/選擇點存活回指條款_計劃]] 行 55〔不選〕「記成跑不出結果交人處置」「跑完測試才換候選」。三條原文都在。

另:節點連結對照 `docs/lumos-toolchain-knowledge/`:`[[Projects/CSharp後端平移總路線_計劃]]`、`改動選擇點都要有需求守住_計劃`、`選擇點存活回指條款_計劃`、`CSharp誠實層_沒檢查要講_計劃`、`CSharp檢查閘真的擋_計劃`、`選擇點變異加速_計劃`、`選擇點存活處置提速_計劃` 都存在;`[[Projects/CSharp型錄與業務選擇點_計劃]]` 標明「另開」,不算;`Systems/kotlin規則包`、`Systems/guard-kill` 存在,`Systems/csharp規則包` 見 ②-4。

---

## 三、我沒能驗的宣稱與原因

- 〈實測〉2 的「91 筆壞法:殺 75、編不過 10、分不出 4、掛住 2」與各組「編過、跑過測試」:需要原本機的小方案與 dotnet 跑一遍,原始紀錄尚未寫進 Verification(見 ③-6),沒重跑。
- 〈實測〉1 的「裸樣式放進規則檔會被 `ast-grep scan` 拒收」「`(a) - b` 被當轉型」「`s + a` 與數字加法分不出」:只驗了 `F(a < b, b > c)` 一個形狀(上面已驗);規則檔拒收需要寫暫存規則檔,按任務限制(只能寫報告)沒做。
- 〈實測〉3 的 dotnet 三個陷阱(離開碼都是 1、`dotnet test` 建置失敗沒有 `Build FAILED`、`--no-build` 吃舊 dll 離開碼 0)與 MSBuild 常駐節點「收不到」:外部工具行為,沒有重跑 dotnet 建置。
- 〈實測〉4 的「290 行小方案逐支跑約 1.2 秒」與「真實專案冷建置慢得多」:沒有量測。
- 「`FullyQualifiedName~{method}` 子字串比對的撞名」對 C# 實際怎麼擋:程式地圖記 `_name_collision_reason` 在 `cmd_guard_kill` 路徑,我沒讀到那一段,沒驗(文件本身沒寫這點,是否要寫是設計問題)。
- 「ast-grep 對 C# 的規則寫法(節點種類加正則、帶外框樣式兩種等價)」「泛型 `List<int>`、`=>`、`s!` 不會被當比較或否定」:要寫暫存規則檔才能驗,沒做。
- 「S11:`dotnet test App.Tests --filter … -- …TreatNoTestsAsError=true` 推成 `dotnet build App.Tests`」:這是尚未存在的新函式的預期行為,現有程式無法驗(現有 `_choice_compile_cmd` 對它回 None,見 ④-5)。
- 「使用者 2026-12-05 / 12-04 的原話」(「無人值守…」「可以」):屬對話紀錄,不在 repo,無法驗。
- 「治理帳 C# 壞法事件有超過一半是…」「2027-02-08 回頭看」等未來統計:尚無資料。
