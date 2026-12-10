# r3 折入規格(CSharp測試比對)

改 `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`,另新開一篇 `docs/lumos-toolchain-knowledge/Projects/CSharp測試約束式判讀_計劃.md`(用 `python3.14 scripts/lumos new plan …` 或專案既有的新開計劃指令建,不手寫 frontmatter;指令不認就回報)。frontmatter 只准用 `python3.14 scripts/lumos append`/`set` 改。改檔一律用 Edit 工具(新開那篇建出來之後也用 Edit 補內容),不准用 python、sed 改檔。

每組改完,計劃裡同一件事的其他出處(摘要、白話、範圍 1–10、〈不做〉、〈舊否決比對〉、〈實務隱患〉、驗收條款、〈預期值表〉、〈回退〉與共用件去留表、〈落地順序〉、RETIRE-IF、〈只提醒的類別到期重看〉、〈依據來源〉、〈用詞與出處〉、〈原計劃條款對照〉)一起改到一致。〈審計修正紀錄〉加一段「r3 設計審(2026-12-07)」逐組條列,代決項寫明「編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核」。條款句式照既有 `當…時…應…不得…` 加 `[test:]`;新條款綁既有測試名,不新增測試名。程式行號不寫進筆記(寫函式名)。席位原報告在同目錄 `r3-*-sonnet.md`,判讀在 `r3-intake.md`〈判讀〉〈代決〉;本規格與它衝突時以本規格為準並回報。

前提(不准違反):比對那半只能透過 `_cs_test_attr_pattern()` 取用測試屬性名的正則;共用清單那份([[Projects/CSharp測試屬性共用清單_計劃]])已過閘,不改它。

## 組一 `tg-constraint` 整條移出(C1、I1、I2、I3、I4、B2、R1、R2、R3、RB6)

- 本計劃:規則表刪掉 `tg-constraint` 那列;範圍 3 的 NUnit 約束式(`Assert.That(x, Is.EqualTo(y))` 這類)改成「不判期望值」,寫進 `_TG_LIMITS` 與範圍 10 的抓不到清單;相關條款、預期值表列、〈依據來源〉、樣本、去留表、〈原計劃條款對照〉一起拿掉或改寫(預期值表原本期待約束式報 `tq/expected-changed` 的列,改成「不報,`_TG_LIMITS` 承認」)。範圍 3 那處留一行 `SEE: [[Projects/CSharp測試約束式判讀_計劃]]`。
- 新開 `Projects/CSharp測試約束式判讀_計劃`:狀態標排隊(用 `lumos set` 設專案既有的排隊狀態值,先看別的計劃用什麼值);內容只放:
  1. 動機:NUnit 約束式的期望值被改,本比對目前抓不到。
  2. 第三輪席位量到的兩個坑:收任意深度時實際值那格的長流暢鏈讓輸出對鏈長平方(三席各量:約 9KB 鏈→56MB、10KB→133MB、21KB→283MB),超限只報不擋等於繞過口;只收最外層時 `Is.EqualTo(5).Within(0.01)` 帶回的期望值是 `0.01`,`.IgnoreCase` 結尾的收不到。出處寫 `governance/review-reports/CSharp測試比對/r3-intake.md`。
  3. 席位一致的修法方向:只收約束頭(`Is.`、`Has.`、`Does.` 開頭)那一層、限在第二個引數起,斷言頭比法去泛型、容 `NUnit.Framework.` 前綴。
  4. 不在這次實作;寫一行 RETIRE-IF 與 PRIOR-ART(lint 會要求的欄位照 lint 補齊,寫不出的照實寫「排隊中,開工時補」)。
  - 跑 `python3.14 scripts/lumos lint Projects/CSharp測試約束式判讀_計劃`,有錯就照提示補。

## 組二 `tg-call` 收法換形狀(C2、B1)

- 規則表 `tg-call` 改成:只收「呼叫頭是斷言頭」的 `invocation_expression`(ast-grep `constraints` 對呼叫頭的 meta 變數加正則,正則由斷言頭清單組出,寫明在哪組);不再列父節點種類;在 Python 端扣掉被另一個斷言呼叫包住的(照原型 `cs_tg_v3b.py.txt` 的 `as` 規則)。寫明:輸出只跟斷言呼叫數成正比,所以第二輪擔心的長鏈平方輸出不再成立(長鏈裡的非斷言呼叫不收)。
- 斷言頭的比法:去泛型、容命名空間前綴(`NUnit.Framework.Assert.That`、`global::Xunit.Assert.Equal`),寫進範圍 3。
- 先寫會紅的預期值列(綁既有斷言計數或期望值條款的測試):`var ex = Assert.Throws<ArgumentException>(…)` 算一句斷言、不報 `tq/no-assertion`;`Assert.All(xs, x => Assert.Equal(1, x))` 內層 `1` 改 `2` → `tq/expected-changed`(外層 `Assert.All` 不另算)。
- 範圍 6「斷言的定義照原型」那句與規則表一致。
- 依據列:ast-grep `constraints`(https://ast-grep.github.io/reference/yaml.html#constraints)、xunit 分析器按呼叫的斷言方法判(https://xunit.net/xunit.analyzers/rules/xUnit2000)。

## 組三 放行率(B3、I5、RB3;C5、I6、R4、RB2;C6、R5、B4;I7、R6、RB4;RB5)

- 分子只算人確認過的放行:放行檔那筆 `origin` 不是 `ai`,或 `acked` 是 true;AI 自己放、沒人看過的不算(Verification 另列這類筆數,不併入撤除判斷)。分子只算也在分母集合裡的指紋。
- 最小樣本寫明**逐規則**:該條規則去重後擋下至少 20 個指紋、來自至少 2 個專案才判那一條。
- 先後:三條擋規則同時達標時整段撤回優先;單條降級過的規則之後不再有擋下事件,整段撤回的判斷改成「三條都已降級或達標」。
- 八成門檻:RETIRE-IF 與〈依據來源〉那列寫明「八成是設計者定、沒有量測依據;Tricorder 引的是一成,而且它的分子是人點『沒用』」,並加一行回頭條件 `REVISIT:2027-06-30 第一次到期判讀後,依實際放行率分布重定門檻`(日期可照實調)。
- 截斷:截掉的筆數用「放行後」筆數算;同一 `range_start`、`range_end` 取最大值、不累加;截掉的筆數不計入最小樣本。
- 部分回退的放行檔清理只篩被降級的那個 `rule`。
- 放行檔讀不了、比對出錯時被擋下的推送,事件歸類寫明(I8):照主線 `_lint_new_guard_new` 現況判,寫明記哪種或不記。

## 組四 回退(RB1)

- 共用件去留表:`no_baseline` 不退(主線 `_lint_new_guard` 本來就建它,Kotlin 路徑在讀),寫明原因;只退 `notes`、`unseen`、`stats`。`lumos test-guard --json` 頂層的 `no_baseline` 留或退另寫一列並表態。

## 組五 架構對齊(A1–A4)

- A1:系統暫存區殘骸清理改呼叫既有 `_isolated_worktree_sweep(repo, <前綴常數>)`,不擴 `_lint_new_clean_stale`、不開前綴元組;前綴給具名常數(例如 `_TG_CS_TMP_PREFIX`,照鄰居 `_FIX_CHECK_PREFIX`);跟 [[Projects/CSharp綁定測試讀結果檔_計劃]] 那份的關係改寫成各自呼叫同一個函式;同一入口開的兩個暫存目錄(樣式檔與掃描)收尾政策寫成一致。〈回退〉、S40、〈暫存與中斷〉同步。
- A2:推翻第二輪代決 8:不另開 `_TG_WHY_CS`。C# 專用規則直接加進 `_TG_WHY`;共用規則的 C# 版說明由一個查法函式依語言取(名字照實作定),`_tg_cand` 經它取說明;`tq_wiring_problems` 照舊只看一張表。所有提到 `_TG_WHY_CS` 的地方一起改。
- A3:事件 kind 改成跟 `lint-new` 鄰居同形的單詞(例如 `cs-blocked`/`cs-run` 不行就選不帶連字號的單詞,照鄰居 `warned`、`no-baseline` 的形狀自己挑並寫理由),寫明跟既有 `warned` 事件的分工(同一次推送兩筆各記什麼)。
- A4:規則包樣本自檢重用選擇點那批 `check.py` 的 `_choice_sample_marks(samples_dir, ext)`(先 `git -C /Users/enzo/harness/lumos-csharp-l2b show cdd0f361d:configs/ast-grep/kotlin-android/check.py` 核對存在)。

## 組六 其他 minor(C3、B7、C4、B6、I9、RB7)

- C3、B7:`Assert.Pass` 只在排在所有斷言之前時才算跳過;最後一句的 `Assert.Pass` 不報;預期值表加一列。
- C4:MSTest `[assembly: DiscoverInternals]` 的 internal 測試類別寫進 `_TG_LIMITS`(會被 `tq/not-run` 誤擋,放行即可)。
- B6:C# 11/14 新語法(清單模式切片 `.. var rest`、`extension(...)` 區塊、空條件指派 `a?.b = 1`)被 tree-sitter 判 ERROR,寫進〈實務隱患〉並加一行回頭條件(綁 ast-grep 版本或日期)。
- I9、RB7:〈落地順序〉加一條:落地時同步共用清單那份 S5、〈回退〉與 REVISIT 裡的 `git grep -E` 字樣(那份落地時由它自己的 REVISIT 觸發,這份只列進清單,不改那份)。

## 交回前自查

- `python3.14 scripts/lumos lint Projects/CSharp測試比對_計劃`、`python3.14 scripts/lumos lint Projects/CSharp測試約束式判讀_計劃`、`python3.14 scripts/lumos spec-gate Projects/CSharp測試比對_計劃`(rc0)、`python3.14 scripts/lumos refcheck docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md --repo .`、`python3.14 scripts/lumos prose-lint docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`。
- 計劃全文搜 `tg-constraint`、`_TG_WHY_CS`、`_LINT_NEW_STALE_TMP_DIRS`,只准留在〈審計修正紀錄〉與〈原計劃條款對照〉的改前說明。
- 交回時列:每組改了哪幾處、預期值表新增與改動的列、新開那篇的路徑與 lint 結果、任何照程式做不到而改寫的地方與理由。
