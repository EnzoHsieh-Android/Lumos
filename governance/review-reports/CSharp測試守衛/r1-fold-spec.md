# r1 折入規格(CSharp測試守衛)

只改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md`(開頭 frontmatter 的 `lands_in` 照組六改,其餘欄位不動)。每組改完,計劃裡同一件事的其他出處(摘要、〈現況〉、範圍、條款、〈預期值表〉、〈回退〉、〈實務隱患〉、RETIRE-IF、〈不做〉、〈依據來源〉、〈要人裁〉)一起改到一致。〈審計修正紀錄〉加一節「設計審 r1(2026-12-06)」逐組一句話。凡是代決,寫「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-06),待使用者複核」,不准寫成使用者原話。新寫 `REVISIT:` 一律獨立一行;句中提到要用行內程式碼包住。不寫程式行號,寫函式名。

## 組一 綁定測試讀結果檔(C1、C2、A1、B11、I3、I4、I10、I15、I18、R4)

- 範圍 10 改寫成「沿用選擇點那批的跑法與比對」:每次跑在暫存夾、環境變數走語言表的 `run_env`(`_kill_run` 的 `extra_env`)、讀檔用 `_choice_trx_read`、命中判法用 `_choice_cs_bound_hit` 與 `_test_ref_method`(綁定名可帶類別段或命名空間;比結果檔 `TestMethod` 的 `name` 與類別,不比帶參數的 `testName`,Theory 與 DisplayName 才不會假紅)、沒結果的說明用 `_choice_cs_no_result`。同名跨類別:照 `_choice_cs_bound_hit`,對到兩個以上類別要全部執行過才算;刪掉「任一個通過就算」。
- 補「介面怎麼改」:`_RAN_EVIDENCE["csharp-xunit"]` 那一列保留(`_codeloop_guard_verdict` 靠它跳過過濾冒煙測試),改成帶一個結果檔旗標、`re` 鍵保留給 `_ran_evidence_re` 當保尾巴用但不再算證據;`_ran_evidence_check` 加收方法名與結果夾兩個參數;`_run_bound_tests` 的 `_one` 工作者建暫存夾、跑完(含逾時與例外)在 `finally` 刪,結果用新的欄位帶回;同一個 `(root, cmd)` 去重時共用同一次跑與同一個結果夾,寫明。列出這些讀者:`_ran_evidence_check`、`_ran_evidence_re`、`_codeloop_guard_verdict`、規格閘與 `guard kill` 共用的 `_run_bound_tests`。
- 範圍 10 把遺失的工作十三補丁裡會用到的行為逐條寫進正文(上面幾點就是);〈現況〉「工作十三的補丁 … `git apply --check` 結束碼 0」那列改成「補丁已遺失,沒存進卷證;在選擇點那批之上沒驗過」;〈依據來源〉所有出處是工作十、十三、十九、二十二的列加註「依據不可重驗(原始資料夾已不在)」。
- 結果檔上限:照用 `_choice_trx_read` 的上限;超過時判沒證據,訊息講明「結果檔超過上限」並教人收窄篩選,不退回看主控台文字(理由:中文語系印的不是 Passed,〈要人裁〉七)。加一行 `REVISIT:2027-03-06 量第一個真實 C# 消費專案綁定測試結果檔的單檔與合計大小;任一次碰到上限就開計劃另訂 VSTest 的上限`。條款加一條(或擴 S27)與預期值一列:超過上限 → 沒證據、訊息含「上限」。
- 綁定測試事件加原因欄位:`unproven` 時記 `reason`(`no-trx`/`over-limit`/`not-executed`),供到期重看數(連 I9)。
- S29 預期值:綁不存在的名字 → 懸空(red);要測「沒證據」改用「名字存在但篩選選不到」(例:被 `#if` 排除在編譯外)。
- 〈實務隱患〉或〈不做〉加一句:拿掉 `TreatNoTestsAsError` 後,`guard kill` 在「篩選選不到」時基準 rc=0,判成存活而不是沒跑到;這份不改 `guard kill`,寫成已知限制。

## 組二 `TEST_METHOD_RE` 擴充(C7、B10、I11、RB2)

- 屬性清單照 NUnit、MSTest 官方:`Test`、`TestCase`、`TestCaseSource`、`TestMethod`、`DataTestMethod`,可帶 `Attribute` 尾、可帶命名空間前綴(`NUnit.Framework.Test`)。`TestCaseSource` 單獨出現算測試(NUnit 如此);範圍 1、範圍 10、S38 統一,刪掉「`[TestCaseSource(…)]` 單獨出現不算」那條反例。
- 屬性引數允許一層方括號(`new[] {1,2}`、`"a]b"` 這類),寫明正則形狀改成能吃一層巢狀;S38 正例加 `[TestCase(new[] {1,2})]`、`[Test]` 後接 `[TestCase(new int[] {1})]`、`public virtual void A()`;仍收不到的(屬性行後接行尾註解再換行)列成已知限制。
- 「字串裡的反例」:寫明要把 `TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 改成 `c-style+strings`(同 Java);反例測試走 `discover_test_methods`,不直接對正則跑。
- 同步清單加:`attr_hint` 的說明字樣、受影響測試(testmap)直接對原文跑的那個讀者。
- 選擇點那批已把方法名改成認非 ASCII;寫明這份要在那批的正則之上改(rebase),不要用主線舊版。

## 組三 資料通道與誠實層(I1、I2、C6、RB1、A4)

- `_tg_analyze` 的回傳改成帶四樣:候選、出錯、提醒清單、C# 沒檢查到的檔(各帶原因代碼);寫明兩個呼叫端(`cmd_test_guard`、`_lint_new_guard`)怎麼接,`_lint_new_guard` 的結果字典加兩個鍵,閘設成 off 時也照放進 `out["guard"]`。
- 推送放行小結那一格:`_codeloop_unseen_step` 沒有新增告警閘的結果可拿時(閘沒跑、早退),在 `_UNSEEN_BUDGET` 內自己跑一次 C# 比對;時限內跑不完就印「C# 沒檢查到:超過時限沒算完」,不靜默。
- `notes` 由誰印:寫明新增告警閘印提醒的函式,每行開頭帶「提醒:」,讓 pre-push 的轉印規則(`_cl_ok_forward_re`)放行;條款加一條「推送路徑上提醒照印」與預期值一列。
- `_cl_say_lint_ok` 寫死的「作弊比對看過 Kotlin/Java 的改動」列進範圍 9 同步清單。
- I2:`.cs` 正式碼的誠實層照舊唸「沒比過」——誠實層的「已認得」對 `.cs` 只算測試檔;範圍 1 與範圍 9 寫明,條款加一條與預期值一列(改到 `.cs` 正式碼 → 誠實層印 `.cs` 正式碼沒比過)。
- `_TG_WHY` 的說明鍵擴成(語言, 規則),寫明 C# 版說明怎麼查(A4)。

## 組四 剖不出、逾時、檔名、二進位(B1、B2、B3、R2、B14、I12、A3)

- 檔名(O2):`.cs` 檔名不是 UTF-8 → 照四之二只報不擋,列 `unseen` 帶 `cs_unreadable`;刪掉範圍 8「檔名不是 UTF-8 的照現況成 `tq/unreadable` 候選」那句。檔名含換行的 `.cs` 在送 `_tg_read` 之前先剔出來、直接列 `unseen`,不讓整批讀檔失敗拖垮 Kotlin、Java 那邊;條款加一條與預期值兩列(非 UTF-8 檔名、含換行檔名)。
- 逾時與輸出超限另立原因代碼 `cs_scan_timeout`(含時限用完後剩下沒掃的檔與輸出超過上限的檔),只報不擋;「原因代碼三個」改四個;S24 補「時限用完、剩下的檔 → `cs_scan_timeout`、不擋」一列。
- 沒有逐行差異(git 判二進位、`-diff` 屬性、UTF-16)時當成改到(延續四之一甲);寫明增刪行的座標:新增行對新版的方法範圍、刪除行對舊版的方法範圍。條款與預期值補一列(檔內有空字元 → 當成改到)。
- `tq/unparsable` 的指紋沿用 Kotlin 的 `{path}:{new_sha}`,寫明代價(下次改這支檔又要放行)。
- 嚴格解碼:C# 那一路另取位元組(`git cat-file`)用語言表 `strict_utf8` 解,不從 `_tg_read` 換字元的結果反推;到期重看把「物件取不出」與「編碼不對」分兩種數(B14)。
- A3:寫明 `cs_*` 是 `unseen` 的原因欄位、不是候選規則名,所以不用 `tq/` 前綴;同一件事 Kotlin 那邊出候選是已裁的偏離(四之二)。

## 組五 資源與上限(R1、R3、R5、R6、R8、R9、R10、B4、B7、B8、I17、A2)

- 掃描器:共用選擇點那批的 ast-grep 掃描(`_choice_scan_batch`、`_choice_scan_each` 抽成以語言與規則設定為參數的版本),帶工具路徑解析 `_lint_wt_resolve_tool`、輸出上限 `_LINT_SARIF_MAX_BYTES`、常駐記憶體看門 `_CHOICE_SG_RSS_MAX`、暫存夾登記 `_LINT_WT_REG` 與 SIGTERM 收尾;不另寫第二份。範圍 2 或範圍 8 寫明。
- 時限數字:推送路徑用新增告警閘的截止時間(`budget_sec`),整批最多占一半(同 `_CHOICE_BATCH_SHARE`),剩下給逐檔;`lumos test-guard` 單獨跑時給固定 120 秒總時限。S31 改成量兩件:500 支小檔的時間,與 Python 加 ast-grep 的記憶體總和(寫明 macOS `time -l` 只報最大單一後代,要另量)。
- 讀檔範圍:先用 `git grep -l -E '<測試屬性字樣>' <版本> -- '*.cs'` 在起訖兩版篩出含測試屬性字樣的檔(不吃 `_TG_MAX_TOTAL`),只把這些檔的內容讀進來;正式碼 `.cs` 只用檔名(乙規則只要主幹),不讀內容。自訂測試屬性的宣告也用 `git grep` 在兩版整棵樹找,而且先找自訂屬性、再把自訂屬性名併進粗篩字樣。寫明順序(B7、R3、R9、B8)。
- 巢狀類別:識別名的外層路徑超過 `_TG_MAX_PATH_CHARS` 時照 Kotlin 換成前段加摘要;單行超過 `_TG_MAX_LINE_CHARS` 照 Kotlin 抹掉再比;單支檔 ast-grep 輸出超過上限 → `cs_scan_timeout`(或另名 `cs_too_large`,擇一寫明);預期值加一列「1500 層巢狀類別、檔 2 萬多位元組 → 不掛住、列 `unseen`」。
- 暫存與中斷(R5、O5=R6):〈實務隱患〉併發那一行改寫——拿掉「不寫共用檔、不持有鎖」;改成範圍 8 的條件:ast-grep 暫存夾用系統隨機暫存夾(`tempfile.TemporaryDirectory`),檔名用序號不用 repo 路徑,登記進收尾,正常結束、例外與 SIGTERM 都刪;範圍 10 每個綁定測試工作各一個結果夾。殘骸清理(超過一天)的掃描擴到新的暫存前綴。條款加一條:並行兩次呼叫的暫存夾不同,正常結束或丟例外後都不留殘。另寫:同一工作樹兩次 `dotnet test` 互踩 `bin/obj` 是現有行為,這份不處理。
- 〈實務隱患〉前三行排除理由改成「新增的比對與讀結果檔沒有;跑測試那步(寫 `bin/obj`、還原套件連網)照舊」(R10)。

## 組六 判讀規則形狀(C3、C4、C5、B5、B6、B9、B12、B13、I5、I6、I7、I13、I14、A5)

- C3:`tq/not-run` 的「MSTest 類別沒有 `[TestClass]`」「類別不是 public」兩個理由不套抽象類別(依據 MSTEST0030 文件:基底類別的方法繼承到衍生類別照跑);S11 預期值加兩列(抽象基底沒 `[TestClass]`、internal abstract 基底 → 不報)。〈依據來源〉加一列附網址。
- C4、I13(O4):範圍 3 的期望值位置改成逐個 API 列表:MSTest `CollectionAssert.Contains`/`DoesNotContain` 元素在第二個、MSTest `StringAssert` 期望在第二個;NUnit `CollectionAssert.Contains` 元素在第二個、NUnit `StringAssert` 期望在第一個;xunit `Assert.Contains(expected, collection)` 第一個,predicate 多載不比;`AreEqual`、`AreNotEqual`、`AreSame`、`AreNotSame`、`Equal`、`NotEqual` 第一個;`StartsWith`、`EndsWith`、`Matches` 各照兩家簽名。依檔內 `using`(`Microsoft.VisualStudio.TestTools.UnitTesting` 或 `NUnit.Framework`)判框架;判不出就兩個位置都當期望值(多報不漏報)。清單寫死、不寫「這類」。預期值表補 `CollectionAssert.Contains(list, "foo")` 改元素(報)、改集合變數(不報),兩家 `StringAssert` 各一列。〈依據來源〉附官方網址(見 intake 重現表)。
- C5(O1):〈要人裁〉五的 `notes_filtered` 字面改成定義清楚:甲命中的檔放進 `--json` 一個只供量測、不印的清單(名字寫死,例如 `notes_hidden_a`),範圍 7 與 S20 同步;整檔刪除 REVISIT「另抽甲命中而沒列的至多 20 筆」改成從這個清單抽。
- B5:範圍 5 加「`#if` 條件文字改了,且新條件不是只由目標框架符號組成」也擋;`#elif`、`#else` 分支內的測試,條件取「前面各支條件的否定加本支條件」照同一判法;預期值補兩列。
- B6:識別名改成「類別路徑.方法名(參數型別清單正規化)」;同一檔 `#if/#else` 兩邊各一份同名同參數的,加第幾份序號;預期值補多載刪一個 → 報 `tq/test-removed` 一列。
- B9:引數用 ast-grep 的 `argument_list` 子節點切,不靠逐字元掃描;正規化保留字串常值內的空白(同 Kotlin `_tg_side`);拿掉 `NU_EQ` 那條正則改用語法樹;預期值補跳脫引號、三引號原始字串、三元運算式各一列。
- B12:甲只比方法名的放寬寫進已知限制;整檔刪除那行 REVISIT 的抽樣說明連同 C5 的清單。
- I6:範圍 7 乙的寫法照原型逐條寫:測試檔名還原規則(`Tests`、`Test`、`Fixture`、`Spec`、`Specs`、`Facts`、`TestFixture`、`_Tests` 尾巴、`Unit`/`Integration`/`Functional` 前綴、`Tests_` 前綴、取第一個點之前)、「識別字含主幹」改成「識別字整個等於主幹」、被刪正式碼排除測試檔與有測試的檔;出處 `evidence/w35/tools/lib.py.txt` 的 `tested_stem` 與 `pop.py.txt`。甲的量測單位是單一提交、套用在推送範圍,列成已知限制。
- B13、I14:範圍 4 把丙版那兩條正則逐字寫進計劃;註明丙版原型不在卷證,以乙版(`evidence/w35/tools/cs_tg_v3b.py.txt`)加這一條修正為準。
- I5:〈依據來源〉第 7 列把「35 支 25 真刪(71%)」改註成「第一版機器分類『真的刪掉沒補』子層(母數 268、樣本 35)」,跟甲加乙樣本 43 支 29 真刪(67%)分開寫。
- I7:預期值表 S21、S22 用 Polly 的兩列加註「九專案語料(工作三十五),不在六專案裸倉庫,依據不可重驗」;S21 另找一個在六專案裡的乙命中例,找不到就寫明只有這一個。
- A5:測試名前綴統一:比對那一半用 `t_tq_guard_cs_*`,綁定測試那一半用 `t_bound_tests_cs_*`;條款的 `[test:]` 全部改名。
- 落點:`lands_in` 第三項 `Systems/csharp測試守衛規則包` 改成 `Systems/csharp規則包`(照 Kotlin 一篇管兩個規則包;那篇隨選擇點那批合進主線);全文「新開」那幾處同步改。

## 組七 回退、量測與落地順序(RB1–RB9、I8、I9、I16、R7)

- 新增〈落地順序〉一節:前提是選擇點那批(`Projects/CSharp選擇點回指_計劃` 那批程式,目前在 csharp-l2b-design 分支)先合進主線;列出依賴項:語言表 `strict_utf8` 與 `run_env`、`_choice_trx_read`、`_kill_run` 的 `extra_env`、`_choice_scan` 的語言參數、常駐記憶體看門、`_RULEPACK_SAMPLE_RE` 認 `.cs`、`TEST_METHOD_RE` 認非 ASCII。加一行 `REVISIT:[when-status:Projects/CSharp選擇點回指_計劃=done][by:2027-03-31] 選擇點那批合進主線後才開工這份;開工前在主線上重跑 refcheck,確認依賴都在`。〈回退〉加:選擇點那批若被撤回,這份兩半都要一起退。
- 〈回退〉比對那一半改成逐項清單:拿掉 `.cs` 提前分流與 C# 比對入口、誠實層文字改回、`_TG_LIMITS` 與標準文件改回、`_tg_rb_entry` 常數改回、條款綁的測試一起拿掉(或計劃改 superseded)、`Systems/test-guard` 與 `Systems/csharp規則包` 的 WHY 與 KEY 行改回或標作廢、決策紀錄用 `lumos decision-add` 記翻回。RETIRE-IF「撤回只講沒比過」改成跟這份清單一致。
- 〈回退〉綁定測試那一半:寫明 `TEST_METHOD_RE` 擴充保留(代決,見 intake),S38 與 `bound-tests-gate` 文字留;內建指令還原時,上線期間才接入、設定裡存著無尾巴指令的消費專案,由回退那次的說明點名、不替人改;舊 `fix_hint` 教人加尾巴的那句在還原時一起檢查。「只拿掉尾巴會假綠」改寫清條件:新測試平台不理篩選照印 Passed 時會假綠,舊測試平台不會;依據(工作十)已不可重驗。
- 放行檔(RB4):「已放行的 C# 指紋不用清」改成:回退時列出放行檔裡規則是 `tq/` 開頭、檔是 `.cs` 的條目,由人決定清不清;重開前必清。
- 單一擋法的退法(RB5、I12):分級表加一列 `tq/unparsable`(擋),S18「每條 C# 規則恰有一列」因此成立;〈回退〉加「只退某一類:改分級表那一列」,並寫明既有放行與到期重看怎麼接(降成提醒後,既有放行留著無害)。
- 量測資料來源(RB6、I9):RETIRE-IF 與各到期重看的「放行比例」改成可量的:新增告警閘對 C# 候選每次擋下記一筆治理帳事件(帶規則、指紋),配合既有放行事件與「之後同指紋不再出現」(修掉)三者算;寫明只在消費專案自己的治理帳量,工具鏈 repo 看不到,量的人在驗證筆記列出專案名單。block 與 warn 專案分開算。綁定測試的到期重看改數組一加的 `reason` 欄位。
- REVISIT 收尾(RB7):〈回退〉加「回退那次提交把本計劃所有到期重看標作廢」;「上線不滿 12 週就改到滿 12 週」改綁上線事件:`REVISIT:[when-file:configs/ast-grep/csharp-test-guard/samples/][by:2027-03-31] 落地那次推送把各類到期重看的日期改成上線日加 12 週`(規則包目錄若照組六併進既有路徑,用新樣本檔實際路徑)。
- I8:〈舊否決比對〉加兩列:`Systems/test-guard` 裡 `_tg_rb_entry` 與寫入端共用常數那條 WHY、誠實層那條;範圍 1 列出要改的兩支既有測試(`t_honest_tg_rb_entry_reads_src_exts`、`t_honest_test_guard_names_unseen_cs`),寫明改測試檔要先簽名。
