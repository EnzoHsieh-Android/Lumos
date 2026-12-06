severity: major

已逐節讀完 642 行快照,並對照 `scripts/lumos`、`scripts/test_lumos.py`、`scripts/hooks/pre-push`、標準文件、兩份兄弟計劃與總綱〈要人裁〉。主線與選擇點那批的區分按任務所述處理。固定席節點 `Systems/test-guard`、`Systems/規格閘` 的判斷放在本文最後的「圖譜鏡頭」一節。

## 編號 finding

1. 推送放行路徑沒有任何程式印出 C# 自己產生的「沒檢查到」,「剖不出一定報、不靜默」在最常見的情境破功
severity: major
blocking: 是 — 不改,實作者會把 `cs-no-tool`、`cs-parse-error` 做成只出現在手動跑 `lumos test-guard` 的輸出,推送時整句消失,而計劃宣稱的「不靜默」正是這個。
引句:「那些情況下 C# 的沒檢查到由新增告警閘的輸出報。」
- 範圍 9 說推主線或沒宣告測試平台時,`_codeloop_unseen_step` 早退、整格不印,C# 的沒檢查到「由新增告警閘的輸出報」,但沒有指名任何函式負責印。
- 範圍 9 同步清單裡 `_cl_say_lint_guard_notes` 只加印 `notes`,`_cl_say_lint_ok` 只改「看過 Kotlin/Java」那句。
- 現況:`_cl_say_lint_guard_notes` 只印 warn 的新增告警與空樹起點的候選,見 file: `scripts/lumos:89641-89657`。它只在放行路徑由 `_cl_say_ok_extras` 呼叫,見 file: `scripts/lumos:89594-89598`。
- `_codeloop_unseen_step` 在 `decl is None`(沒宣告測試平台)與 `on_ml`(推主線)時直接 `return None`,見 file: `scripts/lumos:88338-88344`。
- 結果:推主線,或專案沒宣告測試平台,或 `cs-no-tool` 範圍 8 明寫「不論有沒有宣告」時,`unseen` 只存在於 `--json`,hook 路徑不印。
- 連 `cs-no-tool` 的「訊息教怎麼裝」也到不了推送的人。
- S26 與預期值表 S26 第三列寫了這個期望,卻沒有可實作的落點。
- 擋下路徑(`_cl_say_lint_block`)同樣不印 `notes` 與 `unseen`,計劃也沒表態。

2. 誠實層與 C# 比對對「測試檔」的判法不同,`seen_files` 扣法會重複列、誤列,而且計劃自己說沒這回事
severity: major
blocking: 是 — 照現在的寫法,S26「測試檔全比過就不印沒比過」在有 helper 檔的真實專案過不了,剖不出的檔還會算兩次。
引句:「不自己跑 C# 比對、不自己用路徑判測試檔」
- 計劃說誠實層不用路徑判測試檔,但 `_unseen_files` 現在就是用 `_choice_is_test(path, layout)` 把每個改到的檔標成 test 或 main,見 file: `scripts/lumos:88259`。
- 範圍 1 與範圍 9 的做法是「呼叫端不傳 `.cs`、另加 `seen_files` 扣掉比過的」。於是下列檔都不在 `seen_files`,仍被 `_unseen_files` 列出,並按路徑標 test 或 main:
  - 路徑在 `Tests/` 底下、但沒有任何測試屬性的 helper 或 fixture `.cs`(很常見)。比對從不「比」它,誠實層卻會唸「N 支 .cs 測試檔沒比過」。
  - C# 比對已經自己列進 `unseen` 的檔(`cs-parse-error`、`cs-too-large`、`cs-no-tool` 等)。它們不在比過清單,所以 `_unseen_files` 又列一次。`--json` 的 `unseen.files` 同一路徑出現兩筆,一筆有 `reason`、一筆沒有。`_unseen_guard_lines` 與 `_cl_say_unseen` 的支數也算兩次。
  - 內容是測試、路徑不像測試的 `.cs`,C# 那筆寫 `kind=test`,誠實層那筆是 `main`。
  - 被整檔刪除而產生 `tq/file-removed` 的測試檔,是否算「比過」,計劃沒定。
- 計劃沒有寫 `seen_files` 是否含「已自己列 unseen」的檔、兩路合併時以誰的 `kind` 為準、怎麼去重。
- S26 的預期值只有三支 `.cs`、一支剖不出,測不到上述情形。

3. O1 成立:測試屬性名的取用處,只有 Step 1 與 Step 3 受共用清單規則管,其餘各處沒有命名規則,也沒有「判一個屬性名」的呼叫介面
severity: major
blocking: 是 — 不補,範圍 4、5、6 會各自手寫 `Attribute` 尾與命名空間處理,跟「只能經 `_cs_test_attr_pattern()` 取用」的前提實質分岔。範圍 1 的「判斷全在 Python」也無法照字面實作。
引句:「屬性名是不是測試屬性的判斷全在 Python」
逐處判定:
- Step 1 的 `git grep -E` 預篩:不算違反。共用清單範圍 1 明文允許它比清單寬(file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md:65`),樣式前綴 `[[:alnum:]_]*` 已吃掉 `Fact`、`Theory` 結尾。`global::` 也會因為 `::` 的第二個冒號被命中。S5 只斷言「常數裡每個名字都被比中」。
  - 缺口:Step 1 在 git grep 命中後「用 Python 正則跨行確認是類別宣告、取出屬性名」,這個確認用什麼名字規則沒寫。若自己寫,是第二份樣式;若呼叫 `_cs_test_attr_pattern()`,該寫明。
- Step 3 的全檔判有無測試屬性:合規,確實呼叫建構函式。
- 範圍 3 到 6 的逐方法判斷:建構函式回傳「屬性名那一段正則」,官方名後用前瞻要求下一字元是 `(`、`]`、`,` 或空白。ast-grep 取回的屬性名是孤立字串(例 `NUnit.Framework.Test`),字串結尾不在那組字元裡,`fullmatch` 一定失敗。計劃沒寫怎麼接。
  - 可行做法:對 `name + "]"` 做 `re.match`,並檢查 `m.end() == len(name)`。這要寫進計劃。
- 範圍 4:`[Ignore]`、`[Explicit]`、`[Platform]`、`[IgnoreIf]`、`Conditional` 開頭,沒說怎麼處理 `Attribute` 尾與命名空間。`[IgnoreAttribute]`、`[NUnit.Framework.Ignore]`、`[Microsoft.VisualStudio.TestTools.UnitTesting.Ignore]` 若只比字面,會漏掉擋下類的 `tq/skip-added`(漏報)。
- 範圍 5:`[TestClass]` 同上。誤報方向更嚴重:`[TestClassAttribute]`,或 `class STATestClass : TestClassAttribute` 這類衍生屬性掛的類別,會被判「沒有 `[TestClass]`」,變成擋下類的 `tq/not-run`。Step 1 只找繼承測試方法屬性的自訂屬性,不找繼承 `TestClassAttribute` 的。
- 範圍 6 資料列名單:只有它寫了「去 `Attribute` 尾與命名空間前綴後整個相等」,但沒提 `global::`。`TestCase`、`TestCaseSource` 同時在 `_CS_TEST_ATTR_NAMES` 與這份名單,是兩處各列一次的名字。
- 結論,選第二種:在這份另加一個小的名字化簡函式(例如 `_cs_attr_simple_name`),只用字串操作,不複製樣式。
  - 它去掉 `global::`、命名空間前綴與 `Attribute` 尾,供範圍 4、5、6 以及 Step 1 的確認步驟共用。
  - 測試屬性的逐方法判斷改走 `re.match(_cs_test_attr_pattern(extra), name + "]")`。
  - 加一支交叉測試:同一張名字表,化簡函式與建構函式對「前綴、`Attribute` 尾、`global::`」的取捨必須一致。
- 不選第一種:把共用清單的建構函式擴成通用版,會動已定案的效能形狀。也不接受「寫成已知限制」:範圍 5 的方向是擋下類誤報。

4. C# 候選的指紋 `ident` 沒逐規則定義,「指紋算法不變」在 Kotlin 與 C# 上意思不同,放行範圍會過寬或過窄
severity: major
blocking: 是 — 放行檔只認指紋。`ident` 不定,實作者會決定「放行一次到底蓋掉多少」,而 RETIRE-IF 的「修掉」判定也綁在上面。
引句:「C# 候選走既有的新增告警閘與 `lumos lint-waive`,指紋算法不變。」
- 現況指紋是 `sha(規則|檔|ident|nth)`,見 file: `scripts/lumos:58328-58337`。
- Kotlin 的 `ident` 其實綁了改動內容:
  - `tq/expected-changed` 帶改後的語句 `c`,同一條重複出現用 `nth` 區分,見 file: `scripts/lumos:58893-58901`。
  - `tq/assert-weakened` 帶斷言前後計數,見 file: `scripts/lumos:58881-58884`。
- C# 計劃只寫「規則、檔、函式識別名、第幾個」,只有 `tq/unparsable` 明寫了 `{path}:{new_sha}`。
- 未定的後果:
  - `tq/not-run` 把同一支測試的多個理由併成一筆。若 `ident` 只用方法識別名,放行「類別不是 public」之後,同一支測試之後新增的 `async void` 理由被預先放行。
  - `tq/expected-changed` 若 `ident` 只有方法識別名,放行「0→1」之後,同一測試再改成「1→2」仍然被放過。Kotlin 帶 `c` 就不會。
  - `tq/skip-added` 的類別層級與方法層級的 `ident` 怎麼分,計劃只寫「指紋用類別路徑」。
- S25 只測「搬位置後放行仍有效」,沒有測「改出另一條不同的改動時不被預先放行」。

5. RETIRE-IF 與七類 REVISIT 的量測資料來源有缺口:提醒與「修掉」都沒有事件可依
severity: major
blocking: 是 — 到期那天,量的人拿不到「提醒」那邊的推送範圍,也無法在不重算的前提下判「修掉」。計劃自己要求的撤除條件因此沒法判。
引句:「推送範圍從擋下事件的 `range_start`、`range_end` 取,不事後重算。」
- 只有擋下的 C# 候選才記 `blocked-cs-candidate`。七類提醒(`notes`)走放行路徑,沒有任何事件。
- 〈只提醒的類別到期重看〉的共同量法卻要求「對每個推送範圍重跑 `lumos test-guard --json` 取 `notes`」。放行的推送沒有記下範圍,只能事後重算,正好是 RETIRE-IF 禁止的事。
- 「修掉」定義為「之後同指紋不再出現」。那個「之後」的推送是放行的,同樣沒有帳,範圍取不到。
- `range_start`、`range_end` 取哪個沒說:
  - `_lint_new_guard` 實際比的是 `_tg_start` 算出的分岔點 `used` 到 `tip`,見 file: `scripts/lumos:47820-47830`。
  - 若記 hook 的 `diff_range`,事後 `cmd_test_guard` 重算分岔點會得到不同起點。
- 帳面細節:
  - `_gate_event_build` 用 `ev.update(extra)`,所以 `rule`、`fp` 等是頂層鍵,見 file: `scripts/lumos:1623`。`lumos gov` 的列映射只對 `choice-kill` 的 waived 帶 `fp`,沒有 `lint-new` 的 `rule`、`fp`,見 file: `scripts/lumos:19567`。量測必須讀原始 JSONL,計劃沒指定讀者。
  - 每筆候選一筆事件,進版控治理帳。候選一多(一次改很多測試的 `tq/not-run` 或 `tq/skip-added`)會觸發 doctor 的 `ledger-growth` 提醒,見 file: `scripts/lumos:2962`。計劃沒討論筆數上限。

6. 計劃宣稱 `_tg_analyze` 保留兩元組後不用動既有測試,但合約測試直接替換 `m._tg_analyze`
severity: minor
blocking: 否 — 實作時一跑就會紅,補一句決策與測試清單即可,不會做出壞系統。
引句:「免得改既有約 79 處以 `_tqg_cands` 這類輔助呼叫它的測試」
- 範圍 9 說 `_lint_new_guard` 與 `cmd_test_guard` 改呼叫 `_tg_analyze_full`。
- `t_lint_new_test_guard_failure_blocks` 就是〈現況〉「比對出錯」那列引用的合約測試。它用 `m._tg_analyze = boom` 或 `lambda: raise` 模擬比對壞掉,共 6 處,見 file: `scripts/test_lumos.py:128170`、`:128205`、`:128237`、`:128252`(以及它們各自的還原行)。
- `_lint_new_guard` 改走 `_tg_analyze_full` 後,這些替換打不到它。
- 「要改的既有測試」清單與「要確認」那兩支都沒列它,anchor 簽名也漏了。
- 還要決定誰包誰:`_tg_analyze` 當 `_tg_analyze_full` 的薄包裝,或反過來。這影響替換是否有效。

7. 沒裝 ast-grep 時,CI 這道兜底也跟著失效,計劃沒提
severity: minor
blocking: 否 — 計劃已承認偏離,但漏掉 CI 的對照。
引句:「不論有沒有宣告 C# 測試平台,只報不擋,訊息教怎麼裝」
- file: `.github/workflows/ci.yml:322` 跑 `code-loop check` 作為 `--no-verify` 的兜底。
- C# 專案的 CI 映像(dotnet SDK)通常沒有 ast-grep。`cs-no-tool` 只報不擋,於是 CI 對 C# 測試防竄改完全沒有牙齒,而計劃沒有指出 CI 需要安裝。
- 〈實務隱患〉只寫「沒裝的機器上等於沒守」,沒有 CI 這個具體案例,也沒有針對 CI 的偵測或 REVISIT。

8. 兩份兄弟計劃都要擴充 `_lint_new_clean_stale`,「互不相依」只在計劃層成立
severity: minor
blocking: 否 — 合併衝突與先後順序問題,不影響設計正確性。
引句:「這份與 [[Projects/CSharp綁定測試讀結果檔_計劃]](兩者互不相依,都依賴共用清單那份)」
- 這份範圍 2 寫「擴充它加一個『系統暫存區目錄』分支」,認 `lumos-tg-` 前綴。
- 讀結果檔計劃第 66 行同樣寫「擴充它認得結果夾前綴」,並在 `code-loop check` 另加呼叫點。
- 兩份各自改同一個函式的同一個位置,後落地的一份要在前一份的分支上加前綴,而不是各加一個分支。
- 〈回退〉也要註明退其中一份時不能整支還原函式。

9. 同步清單漏掉兩處會寫死「只看 Kotlin/Java」的說明
severity: minor
blocking: 否 — 文件與說明字樣漂移,補一行即可。
引句:「同步清單(字面跟著 C# 改)」
- file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:25` 寫了「只認 Kotlin/Java」和 `unseen` 欄位形狀 `{files:[{path,kind}],error}`。C# 加上 `reason`、`detail` 後這句不實,計劃沒列。
- `HELP_WHEN["test-guard"]` 與 `sub.add_parser("test-guard", help=…)`,見 file: `scripts/lumos:90292`、`:91624`,仍寫 JUnit 與 Kotlin 用語,也沒列。

10. 預期值表引用了沒定義的「清單 #9」
severity: minor
blocking: 否 — 壞交叉引用,不影響實作。
引句:「設計(清單 #9;兄弟」
- 預期值表 S42 第二列的來源寫「清單 #9」。本稿與兩份兄弟計劃、總綱裡都沒有編號到 9 的清單。
- 應改成指向共用清單範圍 1 的額外名字參數,或刪掉。

11. Step 3 的有無測試屬性判斷直接對解碼後全文做,沒剝註解與字串
severity: minor
blocking: 否 — 只在特定組合出現,放行有出口。
引句:「以 Python 正則判有無測試屬性:呼叫 `_cs_test_attr_pattern()`」
- 註解、字串或文件註解裡出現 `[Test]` 字樣的 `.cs`(程式碼產生器、分析器、測試框架自己的原始碼)會被判成測試檔。
- 若這類檔同時剖不出而且被改到,會變成擋下的 `tq/unparsable`,只能放行。
- 共用清單的存在性檢查有先剝註解與字串。這份的判斷沒有,兩個讀者在這一點分歧。

## O1 結論

O1 成立,見上面第 3 條。照編排者前提,只有 Step 1 的預篩可以不算違反,因為共用清單範圍 1 已明文允許它「比清單寬、不得比清單窄」。其餘各處的缺口是一個:名字化簡與逐方法判斷沒有共用介面。範圍 4 與 5 的屬性不是 `_CS_TEST_ATTR_NAMES` 的成員,所以「複製樣式」嚴格說不成立,但它們需要完全相同的 `global::`、命名空間、`Attribute` 尾規則,這份不寫就會各自重做一套。

## 其他回答

### 兩份兄弟計劃的依賴與落地順序
- 順序一致:選擇點那批、共用清單、再來是這份與讀結果檔。S5 的分工也對得上,共用清單範圍 1 與 S5 都寫了比對那半在落地時補斷言。
- 唯一的問題是第 8 條(共用 `_lint_new_clean_stale`)。
- 總綱〈要人裁〉第一到二十七項,以及本稿引用的「第四之二」「十甲」「四之一甲」,在總綱都找得到。

### 風險類
- 金流、對外送出:無。ast-grep 只在本機讀暫存檔,不呼叫網路。〈實務隱患〉那兩行「跑測試那步照舊」屬於兄弟計劃的範圍,放在這份是多餘但無害。
- 不可逆:無。`_lint_new_clean_stale` 只刪自己的、超過一天、真目錄,不跟符號連結。
- 守衛面:有,見第 1、4、5、7 條。
- 帳本與量測:有,見第 5 條。
- 併發與資源:已有 S39、S40,本席沒有新發現。
- 誠實層:有,見第 1、2 條。

### 圖譜鏡頭(固定席)
- `Systems/test-guard`:這份設計不破壞它宣稱的行為。
  - 比對骨架、指紋、放行、「比對出錯就擋」都被保留。
  - 它列的兩支合約測試(`t_lint_new_test_guard_failure_blocks` 與 `t_honest_*`)有被改動的風險,見第 6 條。
- `Systems/規格閘`:不影響。選擇點整批掃與退回逐檔被共用,沒有改它的行為,`_tg_rb_entry` 改用另一個常數也不碰規格閘寫紅燈版那一端。

## 子一範圍
- 共用清單的 `_cs_test_attr_pattern()` 以前瞻當名字後邊界,對孤立的屬性名字串(AST 取出的 `name`)不能直接 `fullmatch`。這屬已定案那份的形狀,不是這份的問題,交編排者記進實作後代碼審的重量。

最嚴重 severity:major。blocking 共 5 條(第 1、2、3、4、5 條)。
