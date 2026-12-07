# r2 折入規格(CSharp測試比對)

只改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`。frontmatter 只准用 `python3.14 scripts/lumos append`/`set` 改。改檔一律用 Edit 工具,不准用 python、sed 改檔。

每組改完,計劃裡同一件事的其他出處(摘要、白話、〈現況〉、範圍 1–10、〈不做〉、〈舊否決比對〉、〈實務隱患〉、〈暫存與中斷〉、驗收條款、〈預期值表〉、〈回退〉與共用件去留表、〈落地順序〉、RETIRE-IF、〈只提醒的類別到期重看〉、〈依據來源〉、〈用詞與出處〉、〈原計劃條款對照〉)一起改到一致。〈審計修正紀錄〉加一段「r2 設計審(2026-12-07)」逐組條列,代決項寫明「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核」。條款句式照既有 `當…時…應…不得…` 加 `[test:]`;新條款綁既有測試名,不新增測試名(唯一例外見組八 A5 改名)。程式行號不寫進筆記(寫函式名)。席位與編排者的判讀全文在同目錄 `r2-intake.md`〈判讀〉〈代決〉,本規格與它衝突時以本規格為準並回報。

前提(不准違反):比對那半只能透過 `_cs_test_attr_pattern()` 取用測試屬性名的正則,不准複製樣式;共用清單那份([[Projects/CSharp測試屬性共用清單_計劃]])已過閘,不改它。

## 組一 彙總事件與量測(I1、R2、RB1、RB2、RB3、R3、C14、I6、RB6)

- RETIRE-IF 與〈只提醒的類別到期重看〉的量法改成**放行率**:有放行紀錄(放行檔裡有那個指紋)的指紋數 ÷ 被擋下過的不重複指紋數,只算模式是擋(block)的專案;逐規則算;`tq/unparsable` 另算、不併進撤回判斷。刪掉所有「修掉」「同分支之後還有推送」「之後同路徑不再出現」的量法。門檻值不改。依據寫進〈依據來源〉新一列:Tricorder「沒用」點擊率(https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf)與 CACM 2018 有效誤報定義(https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf)。
- 撤回觸發(RB6):單一規則放行率超過門檻 → 照〈回退〉只退那一類;四條擋規則都超過 → 整段撤回。回退時 RETIRE-IF 那行標 `[status:superseded]` 並寫 `[被取代:]`(寫法照 lumos-project-notes),列進〈回退〉第 9 步。
- 事件分兩種(RB3):
  - 這次有 C# 候選被擋下(模式 block 且放行後候選非空):記版控治理帳,kind 照現有名或改成能看出是擋下的名字(由你定、寫明),理由:擋人的決定跟既有擋下事件同帳。
  - 只有提醒或沒檢查到:記本機帳(新 kind,把 `(lint-new, 該 kind)` 加進 `_GOV_LOCAL_PAIRS`),理由:例行觀察照分流政策,例行推送後版控檔不動。到期重看提醒類時讀本機帳,限制寫明「只看得到跑推送那台機器的帳」。
  - off 模式不記任何 C# 事件,也不帶 `out["guard"]`、不印(I5,見組七)。
- 事件 `extra`(I1、R2、RB2):`scope`、`mode`(block/warn)、`range_start`、`range_end`,並傳 `ref=`(`_gate_event` 已支援);候選與提醒各一份清單,每筆 `rule`、`fp`、路徑;各子類筆數(`unseen` 的原因與子類、`tq/unparsable` 的 why、期望值候選的 `framework`、`tq/not-run-tfm` 的符號數等到期重看要數的分項)。到期重看要抽樣時用事件裡的路徑,不再寫「重跑 `lumos test-guard --diff`」當出路(提交可能已不可達)。
- 長度(R3):寫明走 `_gate_event_fit`(整行 4096 位元組上限、尾端截斷),截斷時帶截斷數;截斷的事件以筆數計入分母、不去重,寫進限制。
- 清單取放行後還是放行前(C14):寫明候選清單取**放行後**(真的擋下的),放行率的分母就是它。
- 「一次推送至多 3 筆」刪掉(I6),改寫成每跑一次至多一筆、量測按 `fp` 去重;寫明沒有 `docs/` 的專案不寫帳、不進量測(RB1 附註)。
- 這段說明寫進 `Systems/test-guard`(不是 `Systems/pitfalls-code-loop`),計劃裡講「事件說明寫在哪篇」的地方一起改(代決 11)。

## 組二 自訂屬性的單一判法(A1、C10、B4)

- 範圍 1 第 1 步:拿掉「宣告的類別名以 `Attribute` 結尾」這個收的條件;只留「第一個基底型別去 `Attribute` 尾後,交給 `_cs_test_attr_pattern(extra)`(`extra` 帶前幾輪已收的自訂名)判成測試屬性名」。刪掉「常數裡的名字、`Fact`/`Theory` 結尾的名字」這種在函式外重寫一次的說法。
- 取出類別名時:有 `Attribute` 尾就去掉再交額外名字參數;沒有尾的原樣交。下一輪找衍生宣告的預篩,用找到的類別名原樣(宣告端的基底寫的是型別名本身)。
- 預期值表 S42 加一列:`class SlowTest : TestAttribute {}`、方法 `[SlowTest]` → 切成測試。

## 組三 沒檢查到的單一出口(A2、I2、I4、B5、B7、C15、I7)

- 推送路徑:C# 的 `unseen` 與 `notes` 只由新增告警閘那段(`_cl_say_lint_guard_notes`,擋下路徑經 `_cl_say_lint_block` 呼叫同一段)印;誠實層那格(`_unseen_guard_lines`、`_codeloop_unseen_step`)對 `.cs` 一律不印(有 C# 結果時傳聯集扣掉 `.cs`,沒有結果時也不列 `.cs`)。範圍 6、9、S26 寫成同一條規則。
- 單跑 `lumos test-guard`(I2):C# 的 `unseen` 由它自己的比對結果輸出(文字與 `--json`),不經 `_unseen_files`、不看專案有沒有宣告測試平台;加進驗收條款(綁 `t_tq_guard_cli_contract` 或既有 C# 的 CLI 測試名,由你挑既有的)。
- 摘要、範圍 1 的「不經 `_unseen_files`」與範圍 9 的「傳聯集」統一成一種說法(B7)。
- 〈不做〉那句「.cs 正式碼照舊由誠實層唸」改成跟範圍 1、S36 一致:非測試 `.cs` 不逐個列,只留 `_TG_LIMITS` 一句(I4)。
- 起點是空樹(B5、I7):C# 結果帶 `no_baseline: true`(`--json` 也有),由上面的單一出口印一行「提醒:」開頭的字句;補一條驗收條款與預期值列(綁既有空樹相關測試名)。
- 刪掉已沒有讀者的「比過的 `.cs` 清單」:資料通道、S26 第二列、共用件去留表那幾處(C15)。

## 組四 增刪行取法(B1、R5)

- 範圍 8 寫明增刪行用 `_ns_diff`(釘住 quotepath、`a/` `b/` 前綴、hunk 參數、`--no-ext-diff`、`--no-textconv`)取,再用 `_notelines_parse_hunks` 解析;pathspec 只放判成測試檔的路徑(字面路徑,不用萬用 pathspec)。
- 有增刪行卻解析不出路徑時,照 `_kt_sit_hunks` 的做法丟例外,整個 C# 段記沒檢查到(原因代碼照範圍 8 挑一個並寫明)。
- S45 加一列:中文檔名的測試檔剖不出又改到 → `tq/unparsable` 候選。
- 〈實務隱患〉資源條補 diff 的記憶體(大量重排版時)與只取測試檔路徑的理由。

## 組五 判讀規則(C1–C9、C11–C13、C16、B2、B3、B6、B8–B10)

- C1 改名:範圍 4、5、6 寫明「用方法本體正規化後的簽名配改名(照原型 `bsig`),配上的視為既有、用舊版比」;定義 C# 的簽名怎麼算;預期值表加一列「只改命名空間、帶 `[Ignore]` 的測試 → 不報」。
- C2 類別層級:類別屬性也比跳過引數(`Ignore=`、`IgnoreReason=`、`Explicit=` 等,同方法那組),`[TestFixture(Ignore = "x")]` → `tq/skip-added`;S48 加這一列;依據 NUnit `TestFixtureAttribute` 文件(https://docs.nunit.org/api/NUnit.Framework.TestFixtureAttribute.html)。
- C3 常值:照原型 `LIT`(含 `$"…"` 內插字串),另加「元素全是常值的集合建立」(`new[] {…}`、`new T[] {…}`、集合初始設定、集合運算式);列舉成員、`nameof`、`typeof` 照舊不算。S4 那列因此成立。
- C4 規則形狀:範圍 2 的規則表改成方法、屬性、修飾字各一條規則,用位元組範圍歸屬:只歸給包住它的最內層方法、位置在方法本體開始之前;參數上的屬性、本地函式的屬性不歸;`#if` 切開屬性清單照實測(方法範圍從 `#if` 行起算)。規則包樣本補這幾種。
- C5:NUnit 約束式的分組鍵 = 斷言頭 + 約束頭(例如 `Is.EqualTo`、含 `.Not`)+ 尾巴修飾鏈的名字;期望值是約束頭的第一個引數;`.Within(…)` 的引數當一般引數比。
- C6:MSTest、NUnit 經典斷言的第三個引數只有字串常值或內插字串時才當訊息,其他(精度、`ignoreCase`)當一般引數,改了算改動。
- C7:`_TG_LIMITS` 與範圍 10 的抓不到清單加「斷言換成反義(`Equal` 換 `NotEqual`、`True` 換 `False`)」。
- C8:斷言計數排除跳過呼叫(`Assert.Ignore`、`Assert.Inconclusive`、`Assert.Skip` 等,照原型);NUnit `ExpectedResult` 算一條斷言;預期值表加 `[TestCase(1, ExpectedResult = 2)]` 不報 `tq/no-assertion`。
- C9:資料列名單照原型 `DATA` 十個:`InlineData`、`MemberData`、`ClassData`、`TestCase`、`TestCaseSource`、`DataRow`、`DynamicData`、`Values`、`ValueSource`、`Range`;刪掉「不確定的不列」與「有出入照原型」。
- C11:四條 C# 新規則(`tq/skip-conditional`、`tq/not-run-tfm`、`tq/data-row-changed`、`tq/file-removed`)與共用代號的 C# 說明放進新表 `_TG_WHY_CS`(見組七 I10)。
- C12:S2 那列改成「`notes` 一筆 `tq/test-removed`」,`_TG_LIMITS` 加「把測試屬性整個換成 `[Ignore]`、淨支數沒減時不報」。
- C13:S11 條款補「不是 public」那個理由。
- C16:運算式本體(`=> Assert.Skip("x")`)的那個運算式當直屬敘述,斷言計數也數它;預期值表加一列。
- B2:被「超長行抹掉」的檔若抹掉後剖不出,只記 `cs-too-large`(子類 `line`)、不出 `tq/unparsable`;S47 寫明。
- B3:分類判有無測試屬性時,屬性清單裡任何位置都算(`[` 或 `,` 之後接名字);S41 加 `[Trait("Category","Unit"), Fact]` 一列。
- B6:刪掉「`_tg_kind` 對 `.cs` 提前分流這一步照留」;S37 的理由改成 `.cs` 不在 `_TG_SRC_EXTS`、Kotlin 那邊根本讀不到它。
- B8:識別名的方法名加方法型別參數個數(同類別的 `` `1 `` 寫法),`M(int)` 與 `M<T>(int)` 不相撞。
- B9:BOM 判讀順序寫明 UTF-32 先於 UTF-16。
- B10:S43 加反方向(`.cs.disabled` 改回 `.cs`)一列;S1 加「一邊在樣本夾、一邊不在 → 照比」一列。

## 組六 掃描資源(R1、R4、R6–R9)

- R1:「兩版都有結果才分析;任一邊在 `bad` 裡就整檔記 `unseen`(原因照它的種類)、不進候選」寫進範圍 2、8 與 S24;送進 `_choice_scan` 的鍵改成新舊交錯(例如 `路徑序號/new`、`路徑序號/old`),不用 `old/`、`new/` 前綴的字典序。
- R4:第 1 步預篩改 `git grep -z -l -F -f <樣式檔>`:樣式檔每行一個固定字串(常數裡每個名字加 `Attribute` 尾,以及 `TestClassAttribute`;下一輪起加已收的自訂名);固定字串是子字串比對,`SkippableFactAttribute` 照樣被 `FactAttribute` 比中,所以仍是超集。刪掉 POSIX 字元類那整段樣式與「樣式長度天花板」的常數與限制,名字數上限照留。依據寫席位實測(四個語料 repo 命中清單相同、CPU 快 17–30 倍)。共用清單那份的回頭條件寫的斷言「每個名字加 `Attribute` 尾都被比中」照樣成立,不用改它。
- R6:分類讀取的批次改成限位元組(例如 32MB,名字照實作),寫明傳 C# 的 `deadline` 給 `_nodehome_cat_blobs_capped`;記憶體尖峰寫成「約兩倍批量加已保留的測試檔內容」。
- R7:〈暫存與中斷〉改成「只有自己開工作樹模式時保證 SIGTERM 刪;外層已在工作樹模式時遇 SIGTERM 會留下,由 `_lint_new_clean_stale` 一天後收」。
- R8:`deadline` 是 None 時 C# 用 `_TG_CS_CLI_TIMEOUT`。
- R9:`tg-call` 只收敘述層的呼叫(父節點是運算式敘述、`return`、箭頭本體、`await` 這類),鏈內部的子呼叫不另收;S24 加一個長呼叫鏈的樣本;S28 的記憶體宣稱寫明前提。

## 組七 回退、同步與文件(RB4、RB5、I3、I5、I8–I13)

- RB4:〈回退〉加一步:把 `_lint_new_guard` 的呼叫改回 `_tg_analyze`(`t_lint_new_test_guard_failure_blocks` 替換的是它);共用件去留表同步。
- RB5:C# 候選擋下訊息印的放行指令一律帶 `--rule`、`--file`;〈回退〉的放行檔清理改成「各消費專案各自一個提交」(刪掉「跟回退同一個提交」),篩選照 `rule`、`file` 欄,缺欄位的條目列出來給人看;AI 放的未審放行照 doctor 的提醒處理,寫進回退步驟。
- I3:〈要改的既有測試〉加 `t_honest_code_loop_ok_names_unseen`;`t_honest_unseen_step_edges`、`t_honest_unseen_new_branch_zero_start` 列成「實作時跑一次確認」。
- I5:`_lint_new_off` 不帶 `guard`、off 模式不印 C# 的任何東西、不記事件;〈舊否決比對〉補 `Systems/test-guard` 那條「off 只在有候選或出錯時寫帳」的 WHY 並說明照守;〈回退〉列 `_lint_new_off` 沒改、不用退(若你判定要改,寫明改了什麼並列進回退)。
- I8:範圍 1 引共用清單 S5 那句改成照實寫:那份 S5 現在寫「常數裡每個名字都被這個樣式比中」,它的回頭條件寫明這份落地時改成「加 `Attribute` 尾都被比中」。
- I9:〈落地順序〉依賴項補 `_choice_scan`(語言版)、`_ChoiceUnverifiable`、`_ChoiceNoTool`、`_CHOICE_SYNTAX_RULE`、`_CHOICE_BATCH_SHARE`、`_choice_sg_version`、`_CHOICE_LANGS` 的 `scan_ext` 欄(先在 `git -C /Users/enzo/harness/lumos-csharp-l2b show cdd0f361d:scripts/lumos` 核對名字存在,不存在的不列並回報)。
- I10:`_TG_WHY` 的鍵不改成元組;另開 `_TG_WHY_CS`(規則 → 說明與修法),C# 候選先查它、查不到退回 `_TG_WHY`;`tq_wiring_problems` 與 `t_tq_catalog_rows_wired` 一併檢查新表,列進〈要改的既有測試〉與同步清單;〈用詞與出處〉、共用件去留表同步。
- I11:`--json` 合約加 `code-loop check --json` 會帶 `lint_new.guard`,寫明它的形狀與清單上限。
- I12:同步清單加 `lumos lint-new --diff`:它跑同一個 verdict,C# 候選照擋下一樣印;`notes`、`unseen` 不印(跟 Kotlin 一致),寫明是刻意的。
- I13:同步清單加 `skills/lumos-project-notes/commands/03-寫回圖譜.md` 那句 `tq/not-run` 只對 JUnit 的說法。

## 組八 架構對齊(A3–A5)

- A3:C# 副檔名取 `_choice_lang_exts("csharp")`,不手寫字面值;`_TG_SRC_EXTS` 的註解補「C# 另有一份」。
- A4:規則包路徑只有一個決定處:語言表那列加規則包對照(例如 `pack_cfgs`,鍵是規則包名),`_choice_pack_cfg` 收語言與規則包名、從表取;不另起字串。
- A5:測試名 `t_tq_guard_cs_tool_missing_blocks` 改成不帶 `blocks` 的名字(例如 `t_tq_guard_cs_tool_missing_reports`),`t_tq_guard_cs_redbook_rejects_cs` 改成 `t_tq_guard_cs_redbase_rejects_cs`;計劃內所有出處一起改。

## 交回前自查

- `python3.14 scripts/lumos lint Projects/CSharp測試比對_計劃`、`python3.14 scripts/lumos spec-gate Projects/CSharp測試比對_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`。
- 交回時列:每組改了哪幾處、預期值表新增與改動的列、任何照程式現況做不到而改寫的地方與理由。
