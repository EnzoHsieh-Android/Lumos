preflight-4: ran

# test-guard 補敷衍寫法規則 設計審 r1 收貨紀錄

## 前掃(派審前,2026-12-02)

前掃代理拿固定四項清單(未定義的詞、壞引用、範圍自相矛盾、機械宣稱驗語意)掃計劃,並開 `scripts/lumos` 讀被引用的函式驗語意。①②③與存在類命中直接修真檔;語意類命中照手冊逐條記在下面(計劃沒有「核心裁定」節,沒有要升級成正式發現的)。

### 語意類命中與修改前→後

| # | 前掃發現 | 修改前 | 修改後 |
|---|---|---|---|
| P1 | `_tg_statements` 只回文字、沒有位置,dangling 要看前後字元做不到 | 判法直接說「斷言敘述…右括號之後」 | 新增 `_tg_statement_spans(f)` 回起迄偏移,`_tg_statements` 回傳形狀不變,兩者共用切法(〈用詞〉敘述位置) |
| P2 | dangling 沒排除「被當引數傳入」:`with(assertThat(x)) { … }` 會誤報 | 只看右括號之後 | 加前一非空字是行首、`{`、`;`,右括號後不接 `)`、`,`;預期值表補 `with(assertThat(x))` 不列 |
| P3 | self-compare 沒限斷言名:`assertNotEquals(x, x)`、`containsExactly(x, x)` 會誤報 | 任何 `_tg_split_expected` 切得出的斷言 | 白名單 `assertEquals`、`assertSame`、`assertArrayEquals`、`assertContentEquals`、`shouldBe`、鏈尾 `isEqualTo`/`isSameAs`/`isSameInstanceAs`;預期值表補 `assertNotEquals(x, x)` 不列 |
| P4 | mock 鍵用剝過字串的文字比,`repo.get("a")` 與 `repo.get("b")` 剝完一樣,會誤報 | 「在剝過字串的本體裡…呼叫文字」 | 〈用詞〉原文比對:偏移取自 `mbody`、文字取自 `f["raw"]` 同偏移,再 `_tg_ws_keep_strings` 正規化;預期值表補 `"a"`/`"b"` 不列 |
| P5 | `_tg_fn_findings(f, kt)` 簽名不夠:候選要 path、k;not-run 要知道 Java、AssertJ、函式頭 | `_tg_fn_findings(f, kt)` | `_tg_fn_findings(path, k, f, kt)`;`_tg_functions` 補 `java`、`assertj`、`head_s` 三欄,紅燈版鏈重建路徑同步 |
| P6 | 候選身分「同函式多筆才帶那一句」會讓放行指紋在後來多一筆時失效 | 範圍 1 括號內的條件式身分 | 一律 `k + \x00 + 原文比對文字`,同句第 n 次給 `nth=n`(同 `tq/expected-changed`) |
| P7 | not-run 訊息講「JUnit 會略過」,JUnit 4 實際是載入時報錯 | 「測試根本沒被跑」 | 「測試方法不合 JUnit 規格」,訊息寫明 JUnit 5 略過、JUnit 4 報錯 |
| P8 | `check.py` 沒有通電批次白名單可以驗 `tq/…` 規則 id;S10 原寫法以為既有檢查會驗 | 範圍 3 只說補四列 | 範圍 3 寫明 `check.py` 新增檢查、用既有 `load_lumos()` 讀 `_TG_WHY`,測試 `t_tq_catalog_rows_wired` |
| P9 | 型錄〈統計〉手寫數字與口徑第 11 行的允許值沒列進範圍 | 只說補四列 | 範圍 3 逐項列統計數字(535→539 等)、口徑通電批次補新值、TEST-27 改的是實測狀態欄 |
| P10 | 沒有大輸入效能條款 | 無 | 新增 [S11] 與兩列預期值(2000 筆、400 層) |
| P11 | 依據「實驗專案 58 支」沒指到可查的卷證 | 「綁定測試敷衍寫法檢查設計審 r1 相容席…近似式」 | 改指卷證檔名 `governance/review-reports/綁定測試敷衍寫法檢查/r1-相容-sonnet.md` |
| P12 | 「撤掉不少擋」語意不清 | 「不少擋」 | 「撤掉不會少擋任何東西」並寫明它是提示級、預設不接閘 |
| P13 | private 分行寫時修飾詞會進 `annot`,原句說「不進 annot」不對 | 「修飾詞不進 `annot`」 | 改說「只是改成 private 或 static(同一行修飾詞)這次改動本身仍不算測試有變」 |
| P14 | 具名參數 `assertEquals(expected = 1, actual = n)` 沒有不列案例 | 無 | 預期值表補一列不列 |

另補:〈實務隱患〉與〈天花板〉加一條中綴 `shouldBe` 行尾註解、`val r = … shouldBe …` 判不出(漏報)。

### 排乾結果(改寫後)

- `lumos lint`:0 問題
- `lumos spec-gate --no-run`:依據來源 10 列、範圍覆蓋 4 項全有回指或免條款、條款 11 條全標(懸空 10,實作前本來就懸空)、預期值表 44 列
- `lumos prose-lint`:沒掃到模糊措辭

## 收貨(六席,2026-12-02)

六份報告從逐字稿存檔;report-normalize 全為已正規化、quote-check 全數錨定、refcheck 全對得上、seat-check 已跑。共 33 條:A1–A3、G1–G8、C1–C8、B1–B6、K1–K3、R1–R5;major 13 條(A1、G1、G2、C1、C2、C3、B1、B2、K1、K2、R1、R2、R3),其餘 minor。

### 機械重現(編排者用 importlib 載入 scripts/lumos 實跑)

| id | 重現 | 結果 |
|---|---|---|
| A1、C3、B3 | `_tg_split_expected("assertThat(x).isSameAs(x)")` → None;`containsExactly(x)` 切得出;`message = "m"` 切成 `x\|tol=…`;JUnit 4 `0.0` 切成 `x\|delta=0.0` | HIT |
| C1、B2 | `val result = sut.run()` 換行 `assertThat(result)`:在 `mbody` 裡 `assertThat` 前最近非空字是 `)` | HIT |
| C2、B1 | `= runBlocking { items.forEach { assertThat(it).isEqualTo(1) } }`:`sig` 以 `=runBlocking{` 開頭、`_tg_statements` 回 `['assertThat(it).isEqualTo(1)']`,迄點後只剩 `}` | HIT |
| C6、B4、R1 | `mbody` 已剝註解(`returns u // c` 在 `mbody` 是 `returns u` 加空白);一行兩筆 `;` 串的 stub,照「到行尾」取值第一筆吞第二筆 | HIT |
| G1、K1 | `scripts/test_lumos.py` 有 `_KT_STATS_LINES` | HIT |
| K2 | `configs/ast-grep/kotlin-android/check.py` 第 797 行一帶註解寫明借 lumos 的檢查不進 `catalog_problems` | HIT |
| G2、C5、B5 | 計劃字面:not-run ① 沒有「那一句」 | HIT(讀計劃即可) |
| K3 | `_tg_statements` 中綴同一行照個數重複 | HIT(讀碼:「中綴斷言照個數算」那段) |
| R2、R3、R4、R5、G3–G8、A2、A3、C4、C7、C8、B6 | 讀計劃字面與席位附的 file: 佐證核對 | HIT |

refuted:無。

### 根因分組與處置(全折)

1. **獨立成句沒定義清楚**(C1、B2;C2、B1 也靠它):新增〈用詞〉「獨立成句」——看起點所在行與前一個非空行的最後一字,Kotlin 不寫分號也判得到;dangling 與 not-run② 共用;not-run② 另要求括號深度在 `runBlocking {` 第一層。預期值表補 Kotlin 無分號正例、`val s =`、`listOf(` 反例、`forEach`/`repeat`/`if` 不列。
2. **比自己借錯切法**(A1、C3、B3):改用 `_tg_call_parts` 自拆,寫明訊息與容差參數怎麼拿掉、鏈恰好一環;中綴在 `mbody` 取左右,行尾註解不進比對(原天花板第 7 條的註解那半句撤掉);照 S5863 加函式名含 equal/hashcode 的例外。
3. **mock 回聲取值範圍與先後**(C6、B4、R1、G5、C7、R3):值的終點改為同一行第一個深度 0 的 `;`、`andThen` 或行尾;`returns` 要字界;表收同呼叫多筆、只比斷言之前的 stub、兩個方向各查;上限讀法定成「超過的 stub 不收、已收的照判」。
4. **候選身分缺 not-run**(G2、C5、B5):①固定 `k\x00private`、②用最後那一句,同時命中列兩筆。
5. **敘述切法與上限**(K3、R3、R5、R4、C4、B6、G8):`_tg_statements` 改取 spans 文字、輸出逐字不變並加對照斷言;紅燈版鏈不算單一版本規則;`assertj` 整檔算一次;巢狀容器、超過上限、舊債、函式名認錯寫進〈天花板〉,舊債另寫進 REVISIT 的判讀項。
6. **型錄與 check.py 接法**(G1、K1、K2、A2、A3):範圍 3 列 `_KT_STATS_LINES` 同步(動測試檔要簽名)、check.py 新檢查做成獨立函式由主流程帶 `lumos=`、全篇統一一種通電批次寫法;〈不做〉寫明型錄四列歸這份。
7. **效能條款量不出退化**(R2、R1):S7、S11 改成相對門檻(不超過同輸入 `_tg_functions` 耗時 3 倍),輸入改成會打到平方級寫法的形狀。
8. **文件與出處**(G3、G4、G6、G7):四條修法逐句寫進計劃;範圍 2 補「抓什麼」;依據來源改正網址並補 JUnit 手冊、S5810、S5863、CheckReturnValue;RETIRE-IF 零命中改成至少兩個消費專案接上之後、讀各專案自己的帳。

新增機制只有一項:比自己的函式名例外。不加它的最小解(全靠 lint-waive 逐支放行)不夠的理由寫在計劃〈實務隱患〉反身性那條。

## 先查世界

- PRIOR-ART:斷言開頭沒接判斷——SonarJava S2970 對 Truth、AssertJ 的 `assertThat` 沒接判斷就報;Error Prone CheckReturnValue 用「回傳值沒被用的運算式敘述」這個結構判同一件事。採用「獨立成句」對應「運算式敘述」,沒有型別資訊時用前後字元近似。https://rules.sonarsource.com/java/tag/assertj/RSPEC-2970 ;https://errorprone.info/bugpattern/CheckReturnValue
  方向:對 — 兩個工具都在「敘述層級」判,不是看下一行字元;我們把判準從字元改成敘述邊界,跟它們同形狀。
- PRIOR-ART:斷言比自己——SonarJava S5863 判 `assertThat(actual).isEqualTo(actual)` 等,函式名含 equal、hashCode 例外;Error Prone SelfAssertion 只管 Truth 同一實例。採用 S5863 的例外;不採「任何 `_tg_split_expected` 切得出的斷言」(會收到 containsExactly)。https://rules.sonarsource.com/java/RSPEC-5863 ;https://errorprone.info/bugpattern/SelfAssertion
- PRIOR-ART:測試方法不合 JUnit 規格——JUnit 5 手冊寫明測試方法不能 private、不能回傳值;SonarJava S5810 寫明 JUnit 5 會不出聲略過。回傳型別那半沒有型別資訊時只能近似,維持「只認 runBlocking/直接 assertThat 且最後一句在第一層」。https://docs.junit.org/5.14.1/writing-tests/test-classes-and-methods.html ;https://rules.sonarsource.com/java/RSPEC-5810
- PRIOR-ART:斷言 mock 自己回的值——沒找到通行的靜態規則;最接近的描述是 Tautology Theatre 分類(斷言拿 mock 設定的值比、中間沒經被測程式轉換)。維持只認字面相同、查表的保守判法。https://texarkanine.github.io/slobac/taxonomy/tautology-theatre/

## 鏡像核對(折完後,便宜代理只看本輪改動加席報告目錄)

找到六處:stub 上限只在判法(天花板、範圍 2、S11 補上並加預期值列);S4 一列出處誤指〈實務隱患〉;Truth 並存那列輸入沒測到衝突(改成兩個 `assertThat` import 並存);S4 條款與表的 import 條件比 `assertj` 欄寬(改成全名);S11 出處段沒寫大輸入(〈實務隱患〉效能補一句);〈不做〉「實測 0 命中」改「粗估正則掃過 0 命中」。全部直接改進計劃。
