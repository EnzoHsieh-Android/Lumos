# r1 折入規格(CSharp測試比對)

只改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`。frontmatter 只准用 `python3.14 scripts/lumos append`/`set` 改(lands_in 見組六)。改檔一律用 Edit 工具,不准用 python、sed 改檔。

每組改完,計劃裡同一件事的其他出處(摘要、白話、〈現況〉、範圍 1–10、〈不做〉、〈舊否決比對〉、〈實務隱患〉、〈暫存與中斷〉、驗收條款、〈預期值表〉、〈回退〉、〈落地順序〉、RETIRE-IF、〈只提醒的類別到期重看〉、〈依據來源〉、〈用詞與出處〉、〈原計劃條款對照〉)一起改到一致。〈審計修正紀錄〉(沒有就在〈回退〉之後新開)加一段「r1 設計審(2026-12-07)」逐組條列,代決項寫明「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核」。條款句式照既有 `當…時…應…不得…` 加 `[test:]`;不新增測試名(新增的預期值列綁既有條款的測試)。程式行號不寫進筆記(寫函式名)。

前提(不准違反):比對那半只能透過 `_cs_test_attr_pattern()` 取用測試屬性名的正則,不准複製樣式;共用清單那份([[Projects/CSharp測試屬性共用清單_計劃]])已定案,不改它。

## 組一 屬性名化簡與自訂屬性(C3、I3、R1、B6、I11)

- 新增名字化簡函式(名字由實作定,例如 `_cs_attr_simple_name`;寫在範圍 1,只用字串操作):去 `global::`、命名空間前綴、`Attribute` 尾。範圍 4 的跳過屬性(`Ignore`、`Explicit`、`Platform`、`IgnoreIf`、`Conditional` 開頭)、範圍 5 的 `[TestClass]`、範圍 6 的資料列名單、第 1 步的確認步驟都先過它再比。寫明它不是測試屬性名的第二份樣式(測試屬性名仍只經 `_cs_test_attr_pattern()`)。
- 逐方法判「這個屬性是不是測試屬性」:對 ast-grep 取回的屬性名,用 `re.match(_cs_test_attr_pattern(extra), 名字 + "]")` 且比到名字結尾(`m.end() == len(名字)`)。寫進範圍 1 第 3 步與範圍 3–6 用到的地方。
- 第 1 步自訂屬性收法改寫(R1):命中檔用 Python 跨行確認時,只收「宣告的類別名以 `Attribute` 結尾、而且基底型別過化簡函式後是已知測試屬性名(常數或已收的自訂名)」的;`class X : CoreTest<Y>` 這類測試基底類別不收。同一次搜尋另收繼承 `TestClassAttribute` 的類別名,範圍 5 判 `[TestClass]` 時一併認(C3 的 stryker-net `TestClassWithIgnoreIfSupportAttribute` 例)。
- 上限(R1):收到的自訂名字數與第二輪 `git grep -E` 樣式長度各設具名常數(值由實作定,樣式長度天花板低於 60000 字元;依據寫編排者實測:macOS git 2.39 樣式 66893 字元 rc=128)。超過時那批檔記 `unseen`(原因代碼沿用 `cs-scan-timeout` 或新子類,由你照範圍 8 現有代碼挑一個並寫明),不記比對出錯。
- 預篩(B6):`git grep` 預篩不再依賴冒號同行;改成只比基底名(以 `Attribute` 結尾的已知名)那一段,冒號、換行、註解交給 Python 跨行確認(確認前先剝註解)。UTF-16 宣告檔寫成已知限制。補寫:`git grep -z -l <sha>` 輸出每筆帶 `<sha>:` 前綴要剝。
- 第 3 步(I11):判有無測試屬性前先用選擇點那批的 `_cs_strip_spans` 剝註解與字串(與共用清單存在性檢查同向)。
- 預期值表:S42 加三列:`class InitialFixture : CoreTest<X>` 不被收成自訂屬性;`class C :⏎ FactAttribute`(冒號在行尾)照收;`[global::NUnit.Framework.Ignore]` 加在既有測試 → `tq/skip-added`(綁 S6)。S16/範圍 5 加一列:類別掛繼承 `TestClassAttribute` 的自訂屬性、方法 `[TestMethod]` → 不報 `tq/not-run`。

## 組二 規則包與掃描(B2、B3、R2、R3、R4、B9、A1、A4、A8)

- 語法規則(B2):這份規則包的 `syntax-error` 只放 `kind: ERROR`,不沿用選擇點那批的 `rules-syntax/error.yml`(那份另有宣告運算式、指派、二元、轉型四種猜測形狀,實測把 `(count) - 1`、`(a) + b`、`a < b, c > d` 判成語法錯誤)。規則 id 照舊 `syntax-error`。規則包樣本加 `(count) - 1` 一個 MISS。範圍 2 兩處說法統一。
- 回傳碼(R2):剖不出只由 ERROR 節點命中判;ast-grep 回傳碼 ≥2 一律是工具、版本或規則包問題,歸 `cs-no-tool`(子類 `rc`),只報不擋,不分 1 支或多支。刪掉「1 支歸 `cs-parse-error`、至少 2 支整批全 rc 記沒跑完」那兩句與 S24 對應段;依據寫編排者實測(規則 YAML 打錯 rc=8、語法錯誤檔 rc=0)與 https://ast-grep.github.io/guide/project/severity.html 。範圍 2 的種類分流 `rc → cs-parse-error` 改掉。
- 規則清單(B3):範圍 2 加一張表,列每條 `tg-` 規則的 id、切出的節點種類、帶回的變數(至少:類別/struct/record、命名空間區塊與檔案範圍命名空間、方法與屬性清單、修飾字、基底清單、參數清單、呼叫與引數、`#if` 分支)。
- 識別名(B3):類別路徑 = 檔案範圍命名空間(`namespace A.B;` 套全檔,實測它的節點只涵蓋那一行,不能用範圍包含推)+ 外層命名空間區塊 + 外層類別;泛型類別名後加型別參數個數(寫法由你定,例如 `` Outer`1 ``)。參數正規化補:參數上的屬性去掉;`this`、`scoped` 去掉;元組與帶逗號的泛型照語法樹節點文字去空白;參數清單同樣只取參數節點、濾掉分隔符(同範圍 3 引數那句)。
- 讀取(A1、A4、R3):刪掉「另寫逐物件先讀表頭再讀內容的串流讀法」;分類讀取改用既有 `_nodehome_cat_blobs_capped` 分小批呼叫(每批支數由實作定,寫成常數),它先問大小、超過 `_TG_MAX_BYTES` 不讀;讀取額度併成一個 `_TG_MAX_TOTAL`(分類與測試檔共用),刪掉另開的分類上限與宣告檔上限(宣告檔仍單獨計 `stats` 數,不另開位元組桶)。「記憶體尖峰是單檔」改成「尖峰是一批加已保留的測試檔內容,上限 `_TG_MAX_TOTAL`」。
- 時限(R4、A8、B9):六成、30 秒、120 秒各給常數名(例 `_TG_CS_BATCH_SHARE`、`_TG_CS_FILE_TIMEOUT`、`_TG_CS_CLI_TIMEOUT`;值不變),S24 點名用哪個常數調小。C# 總時限從 C# 入口起算,涵蓋兩輪 `git grep`、分類讀取與掃描;截止到了沒掃的檔記 `cs-scan-timeout`。S28 改成「C# 段在 `_TG_CS_CLI_TIMEOUT` 內結束」。單檔上限加在 `_choice_scan_each` 的新選填參數,預設 None(選擇點行為不變),逐函式清單補這一項。新舊兩版餵 `_choice_scan` 時 `texts` 的鍵要分版(例如鍵帶 `old/`、`new/` 前綴),寫明;S28 寫明 500 支是單版、掃描是 2×N。改動清單沒有 `.cs` 時兩輪 `git grep` 都不跑。起點是空樹時 C# 比對整段跳過、印一句提醒(不讀整個 repo)。

## 組三 判讀規則(C1、C2、C4、C5、C6、C7、B1、B11、B12、I4)

- 斷言配對(C1):範圍 3 寫明——分組鍵是斷言頭(去泛型)加「期望值位置與訊息位置以外的引數」正規化文字;組內先扣掉一字不差的,剩下的照出現順序一對一配、配過的消耗掉;訊息引數位置照期望值位置表逐 API 寫死。預期值表 S5 加一列:刪 `Assert.AreEqual(1, repo.Count())`、加 `Assert.AreEqual(5, svc.Total())` → 不報。
- 「改過」(C2):範圍 5 的「本體這次改過」改成「改過」= 本體、方法屬性、方法修飾、所在類別的屬性與修飾、`#if` 包覆任一變了;「只對 MSTest 判」的框架認法寫明(方法上的測試屬性化簡後是 `TestMethod`/`DataTestMethod`,或自訂屬性繼承它們)。S12 那幾列對得上。
- 跳過引數(C4):無條件引數補 `Explicit=`(xunit v3 `[Fact]`/`[Theory]` 與 NUnit `[TestCase]` 都有,出處 https://docs.nunit.org/api/NUnit.Framework.TestCaseAttribute.html 與已引的 xunit v3 whats-new);S6 條款與預期值表加一列 `[Fact(Explicit = true)]`。〈依據來源〉那列補 NUnit 網址。
- 常值(C5):範圍 3 列出算常值的語法樹節點:數字、字串(含原始字串與逐字字串)、字元、`true`/`false`/`null`、`default`,以及一元負號接數字;列舉成員、內插字串、`nameof`、`typeof` 不算。
- `#elif`/`#else`(C6):範圍 5 寫明條件依「前面各支的否定加本支」推,不是把祖先鏈 AND 起來(語法樹裡 `preproc_elif` 巢狀在 `preproc_if` 內、`preproc_else` 巢狀在 `preproc_elif` 內)。
- 直屬(C7):範圍 4 寫明 `using`、`lock`、裸區塊照擋是比原型寬的新增行為,工作三十六的準度數字不涵蓋;列進〈用詞與出處〉或已知差異。
- S32(B1):預期值表 S32 第一列後半改成「新版剖不出時只改檔頭 `using` → `candidates` 一筆 `tq/unparsable` 加 `unseen` 一筆」,與 (a) 一致;條文不改。
- 類別層級漏網(B11):`_TG_LIMITS` 的 C# 抓不到清單與〈不做〉補:衍生 fixture(測試全在基底類別的檔)與 `partial` 另一半只有類別屬性、沒有方法的檔加 `[Ignore]` 抓不到。
- 屬性夾 `#if`(B12):範圍 4 寫明方法的屬性清單被 `#if`/`#else` 切開時(方法範圍從指令行開始),屬性上的 `Skip=` 判成條件式(提醒),不擋;類別標頭被 `#if` 切開會剖不出,列已知限制。
- 指紋(I4):範圍 9 把「指紋算法不變」改成「指紋公式不變(規則、檔、`ident`、第幾個),C# 各規則的 `ident` 如下」並列表:`tq/expected-changed` = 識別名 + 改後斷言正規化文字;`tq/not-run` = 識別名 + 理由代碼;`tq/skip-added` = 識別名或類別路徑 + 跳過形式;`tq/unparsable` = `{path}:{new_sha}`(既有);提醒類照同一原則各寫一句。S25 加一列:放行「類別不是 public」後,同一支測試新增 `async void` 理由 → 照報。依據引 SARIF `partialFingerprints`(https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support)。

## 組四 誠實層與測試檔判法(I1、I2、A2、A3、B4、B5、R7、B10、A11)

- `.cs` 不進 `_TG_SRC_EXTS`(A2):另立 C# 自己的副檔名常數;`_tg_kind` 提前分流照留;`_tg_rb_entry` 不用改;誠實層兩處呼叫端不用扣 `.cs`。刪掉「兩處呼叫端各自從 `_TG_SRC_EXTS` 拿掉 `.cs`」與 `seen_files` 參數那套。
- 誠實層的 `.cs`(I2、A3、B4、B5):作弊比對那格的 `.cs` 不經 `_unseen_files`,完全由 C# 比對回報的 `unseen`(帶原因代碼,`kind` 用比對的內容判法)提供;沒有測試屬性的 `.cs`(輔助檔、正式碼)不逐檔列,只留 `_TG_LIMITS`「.cs 正式碼不比」一句。寫明這樣同一支檔只會出現一次,範圍 8 第一條與範圍 1、9 對齊。刪掉「不自己用路徑判測試檔」那句的矛盾。
- 解碼順序(R7、B5):分類先寬鬆解碼(例 latin-1)只判有無測試屬性;判成測試檔才嚴格解碼,失敗才 `cs-unreadable`;舊編碼的非測試 `.cs` 不列。補 UTF-16 無 BOM 的 ASCII 檔走 `tq/unparsable` 的說明(S45 只涵蓋有 BOM)。
- 路徑(B10):C# 回報的路徑一律 `nfc()`。
- 印出(I1):放行路徑由 `_cl_say_lint_guard_notes` 印 C# 的 `notes` 與 `unseen`(每行「提醒:」開頭);擋下路徑 `_cl_say_lint_block` 呼叫同一段。寫明不依賴 `_codeloop_unseen_step`(推主線、沒宣告測試平台時它早退),所以 `cs-no-tool` 的安裝指引一定印得出來。S26 預期值表加一列:推主線時 `cs-parse-error` 那句照印。
- 現況表(A11):「只有一級」那句改精確(專案層級已有 warn 與空樹起點兩條只印不擋;新增的是逐規則決定擋或提醒);`notes` 記錄形狀與 `candidates` 一致(照 `_tg_cand`,另帶級別欄)。

## 組五 量測、事件與回退(I5、RB1、RB2、RB3、R5、RB4、RB5、RB6、I8、RB7、RB8、RB9、RB10、RB11、R6、A6、RB12、RB13、A7)

- 事件(I5、RB1、R6、RB11、A6):刪掉 `blocked-cs-candidate` 每候選一筆。改成:新增告警閘每跑一次而有 C# 結果,記一筆彙總事件,kind 不帶語言(名字由你定,例如 `guard-run`),`extra` 帶 `scope: "csharp"`、`range_start`、`range_end`(取 `_lint_new_guard` 實際比的分岔點與終點)、各規則候選與提醒筆數、候選與提醒的 `rule`+`fp` 清單(各設上限,超過記截斷數);`head_sha` 先算好傳入。擋下與只提醒的推送都記。寫明進版控治理帳(不在 `_GOV_LOCAL_PAIRS`)、每次推送至多幾筆(照 pre-push、`--keep-going`、`code-loop pass` 各一次估)。S44 與預期值表照改。
- 量測(I5、RB1、RB5、RB9):RETIRE-IF 與〈只提醒的類別到期重看〉改讀這個事件,不重跑 `lumos test-guard`;讀整本版控治理帳(不用只讀檔尾的度量讀取器,寫明理由);放行比例逐規則算,`tq/unparsable` 另算、不併進撤回判斷;「修掉」= 同分支之後有推送、同指紋不再出現;「延到下一個到期日」寫明怎麼設(到期日加 12 週)。「拿掉一類」寫實際步驟:刪規則程式、分級表一列、條款與預期值表、改 S18 與標準文件的計數。
- `bad` 形狀(RB3、R5):`_choice_scan` 等的 `bad` 不改形狀(仍是 `{檔: 文字}`);種類用新的選填參數帶回(例如呼叫端傳一個 dict 讓掃描填種類),選擇點呼叫端(`_choice_compute`)與它的測試不動。逐函式清單照改;加一條條款或預期值列:選擇點的 `unverified` 文字不變(綁既有選擇點相關的那支條款測試,沒有就綁這份 S24)。
- 回退共用件(RB2):〈回退〉加一張共用件去留表,逐項寫退或留與理由:掃描器新選填參數(暫存前綴、單檔上限、種類回傳)、`_ChoiceUnverifiable.kind`、`_TG_WHY` 的鍵、`_lint_new_clean_stale` 分支、`_lint_new_guard` 結果新鍵、`_cl_say_lint_guard_notes` 加印、`--json` 頂層 `notes`、`stats` 與 `unseen.files` 欄位;加一句「回退後 Kotlin 的 `--json` 形狀與回退前一致」由哪支測試釘。
- 清理共用(I8、RB6):`_lint_new_clean_stale` 的系統暫存區目錄分支用一個前綴元組常數,這份與讀結果檔那份各加一個元素;回退只拿掉自己那個元素。分支放在 `.lumos` 不存在就 `return` 之前(R8 同條)。〈落地順序〉寫明兩份誰先落地都只加元素。
- REVISIT 一致(RB4):〈回退〉第 9 步的描述改成照落地後的實際寫法(落地時改寫成帶日期的那 13 行、與仍綁 `sgconfig.yml` 的三行分開列);仍綁 `when-file:…sgconfig.yml` 的三行在落地那次推送就成立,改成落地時一起改寫成帶日期,或改用 `when-symbol`(照子一 [[Projects/CSharp測試屬性共用清單_計劃]] 的寫法)。
- 規則包目錄(RB7):整段退時規則包目錄一起刪(或留著但 `about_code` 照留),二選一寫明,不留沒有家的檔。
- 放行清理(RB8):「必清」改寫成具體步驟:`lumos lint-waive --list` 篩 `.cs` 路徑,改完用 `python3 -m json.tool` 驗;加一行獨立 REVISIT 回頭條件(例:`lint-waive` 加依副檔名移除選項的條件)。
- 逐語言開關(RB10):寫進〈不做〉:不做逐語言關閉開關;現況退場手段(放行、整道閘降級、改分級表發版)照列;另加一行 `REVISIT:` 回頭條件:接上的 C# 專案因 `tq/unparsable` 洪水把整道閘降成 warn 或 off 至少一次,就另開計劃加逐語言開關(日期或事件寫法照 lumos-project-notes)。範圍 9 的 off 模式照跑 C# 掃描那句寫明是刻意的。
- 宣告閘(A7):〈不做〉補一句:C# 比對不看專案有沒有宣告 C# 測試平台、不設生效日(跟 Kotlin 比對一樣,只在改到含測試屬性的 `.cs` 時才跑),選擇點那邊看宣告是因為要跑專案的測試;理由寫明。
- 日期差異(RB12):那行 REVISIT 旁註明總綱〈要人裁〉第四之二項原寫 `2027-03-05`,這份改成綁落地事件加 `[by:2027-06-30]` 的理由(還沒落地,固定日期會在落地前到期)。
- KEY 行(RB13):〈回退〉第 6 步「WHY 與 KEY 行」改成只寫 WHY 行。

## 組六 文件同步與其他(I6、I7、I9、I10、A13、B7、B8、R8)

- 既有測試(I6):範圍 9 寫明 `_lint_new_guard` 改呼叫 `_tg_analyze_full`,`_tg_analyze` 留成它的薄包裝;「要改的既有測試」清單補 `t_lint_new_test_guard_failure_blocks`(它替換 `m._tg_analyze` 的 6 處改替換 `_tg_analyze_full`),anchor 簽名一併列。
- CI(I7):〈實務隱患〉補一條:CI 的兜底 `code-loop check` 在沒裝 ast-grep 的映像上對 C# 也只報不擋;加一行 REVISIT 回頭條件(例:第一個接上的 C# 專案 CI 跑過一次,查它的 CI 輸出有沒有 `cs-no-tool`)。
- 同步清單(I9):補 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 那句「只認 Kotlin/Java」與 `unseen` 欄位形狀、`HELP_WHEN["test-guard"]` 與 `test-guard` 子指令的 help 字樣。
- 交叉引用(I10):預期值表 S42 第二列來源「清單 #9」改成指共用清單範圍 1 的額外名字參數。
- lands_in(A13):`python3.14 scripts/lumos append Projects/CSharp測試比對_計劃 lands_in Systems/pitfalls-lint-adapter`、`… lands_in Systems/規格閘`(指令不認就回報,不要手改 frontmatter)。〈落地順序〉補一句:落地時先替 `Systems/pitfalls-code-loop` 補負責範圍再寫入。
- 改名方向(B7):範圍 1 補反方向:舊路徑副檔名不是 `.cs`、新路徑是 `.cs`(重新啟用)時照讀舊版位元組比;`_RULEPACK_SAMPLE_RE` 照 `_tg_kinds` 對 Kotlin 的做法:兩邊都在樣本夾才不比,一邊在就照比。
- 大小寫(B8):範圍 2 寫明沿用的 `_choice_binary_changed`、`_RULEPACK_SAMPLE_RE` 對 C# 這份的呼叫一律大小寫不分(呼叫前把副檔名判斷 casefold,或傳大小寫不分的參數);增刪行取法指名用哪個函式(例如 `_notelines_parse_hunks`,它有舊版行號)、pathspec 用 `:(icase)`。
- 清理位置(R8):見組五「清理共用」。

## 交回前自查

- `python3.14 scripts/lumos lint Projects/CSharp測試比對_計劃`、`python3.14 scripts/lumos spec-gate Projects/CSharp測試比對_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`。
- 交回時列:每組改了哪幾處、預期值表新增與改動的列、任何照程式現況做不到而改寫的地方與理由。
