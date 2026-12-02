severity: major

## G1 `assert_helpers` 只比名稱,登記一個空殼輔助函式就能繞過整套規則
severity: major
blocking: 是

照字面實作,`assert_helpers` 是名稱正則清單,呼叫到名稱符合的函式就算有斷言。設計沒有任何一處檢查那個函式本體真的有斷言。

失敗場景:
1. AI 寫 `fun verifyResult(r: Result) { r.toString() }`,測試只呼叫 `verifyResult(x)`。
2. AI 把 `^verify` 登記進 `.lumos/config.json`。
3. `tq/no-assertion`、`tq/dangling-assert` 和規格閘綁定測試這道都放行。
4. 登記 `.*`、`^[a-z]` 這類過寬正則也一樣放行。
5. 這個設定檔跟測試在同一個提交裡改,設計也沒有要求登記要留帳或過人。

這是最省力的繞法。誤報出口和繞過出口是同一個洞。

建議改法:
- 登記條目除了名稱正則,要求解析到定義(同檔或測試目錄內的 `fun 名稱`)。用 `_tg_functions` 切出那支函式,對它跑 `_tg_has_assertion`,只往下展一層。
- 找不到定義,或定義裡也沒斷言,就不算有斷言。
- 過寬正則(能匹配 `assert*` 或 `expect*` 原生斷言名)直接拒收。
- 設定檔裡這個欄位被改動時,寫一筆治理帳,並列進推送擋下清單的資訊行。

引句:「在 `.lumos/config.json` 的 `test_quality.assert_helpers`(名稱正則字串清單)登記後,呼叫它算作有斷言。」

## G2 弱斷言與條件包斷言整類沒擋,而設計自己引的證據正是這類
severity: major
blocking: 是

〈依據來源〉引「80.2% 測試修補沒有判斷或只有弱判斷」。但四條新規則加既有兩條,抓的是「完全沒斷言」「空斷言」「比自己」「mock 回聲」「沒被跑」。「有斷言但弱到不可能失敗」整類沒碰,〈不做〉也沒列為不做。

照字面上線後,AI 最自然的敷衍寫法都過關:
- `assertNotNull(result)`。
- `assertThat(result).isNotNull()`。
- `assertTrue(list.isNotEmpty())`。
- `result shouldNotBe null`。
- 只有一個 `assertNotNull(x)` 的測試,就算綁到「回傳 15」這種條款也綠。
- `list.forEach { assertEquals(it, expected) }` 搭配空清單。
- `if (x != null) { assertEquals(...) }`。

〈不做〉把「斷言包在條件裡」歸為誤報多而不接。但那個論據是整個 repo 掃描的比例。規格閘只判綁定測試,數量少又有條款對應,論據不成立。

建議改法:
- 在規格閘這道加一條只對綁定測試生效、只印 ⚠ 的軟規則 `tq/weak-only`。條件是測試裡所有斷言都屬於 `assertNotNull`、`isNotNull`、`isNotEmpty`、`shouldNotBe null` 這類存在性斷言。
- 或在〈不做〉明寫「弱斷言不抓」,並說明理由與回頭條件,不要讓〈白話〉讀起來像已涵蓋。
- 〈天花板〉1 太籠統,要把這一類點名。

引句:「抓的是形狀,不是意圖:斷言有寫但對錯誤不敏感、預期值抄實作算法,這兩處都看不到」

## G3 RETIRE-IF 與 REVISIT 要的帳,設計沒說要記,量不到
severity: major
blocking: 是

RETIRE-IF 要「3 個專案、至少 50 筆命中、被 `lint-waive` 放行超過四成、連續 8 週零命中」。〈實務隱患〉卻寫「寫入只有治理帳追加一筆擋下事件」。照字面實作,下列都不會進帳,上述四個數字一個都算不出來:
- 開發中反覆跑 `spec-gate` 的命中。
- `--no-run` 的命中。
- 舊計劃的 ⚠(生效日 2027-01-04 前寫的計劃都只 ⚠)。
- test-guard 新規則命中後,AI 修好才推的那一半。
- 「被放行」與「命中」之間沒有統一事件欄位。

另外:
- 「3 個專案」需要帳裡有專案識別,設計沒提。
- 放行比例分母若只含擋下事件,會把「修好的真報」排除,比例被高估。AI 自己跑 `lint-waive` 還能把這個比例灌高,誤觸發撤除。
- 生效日是 2027-01-04,之前新規則全是 ⚠。「連續 8 週零命中」從哪天起算沒定義。
- 這違反專案規矩第 4 條:回頭條件要量得到。

建議改法,範圍裡補一項「記帳」:
- 每次判讀(含 ⚠、已放行、已修好、`--no-run`)都記一筆 `tq-bound-hit`。
- 欄位:規則 id、來源(test-guard 或規格閘)、結果(blocked、warned、waived、fixed)、專案識別、是否新計劃。
- 補一條條款綁測試驗這些欄位。
- RETIRE-IF 的分子與分母口徑逐字寫明。

引句:「上線後累計 3 個專案、至少 50 筆新四條規則與規格閘綁定測試的命中,其中被 `lint-waive` 放行的超過四成(誤報多過真報),或連續 8 週零命中」

## G4 同意 P1,但「找不到綁定測試函式」那條的出口設計方式,本身會變成新繞法
severity: major
blocking: 是

P1:範圍 5 對 Kotest、Spek、JUnit 3 找不到函式就硬擋。我同意。
補充:AI 要繞這整道閘,最省力的是把測試改成 Kotest 字串式。切法認不得,結果只有兩種:
- 新計劃硬擋(S15),沒有出口。
- 若 P1 的修法是「找不到就放行」,Kotest 就成了整道閘的後門。

照字面現況,舊計劃的 ⚠ 也等於放過。

建議改法:
- 「判不了」的出口要和「判過」分開記帳。
- 出口只能走 `lint-waive`,且指紋用「綁定測試名 + 判不了」。
- 放行時必附理由,並在規格閘輸出印「未經判讀」,不能印 ✓。
- 該筆放行進 G3 的帳,放行比例單獨統計。
- 不要自動降級成「—」。S11 的「不適用」語意只留給「沒有 Kotlin 或 Java 綁定測試」。

引句:「判不了照實講:測試檔讀不了、括號配不平(test-guard 判 `tq/unparsable` 的同一套)、找不到綁定測試函式時,新計劃擋下並寫明原因,舊計劃印 ⚠;沒有 traceback。」

## G5 預期值表沒涵蓋每條條款的反例,幾個高發生率的誤報形狀沒有案例
severity: minor
blocking: 否

下列幾處照字面實作時沒有紅燈:
- **S1**:最常見的排版是 `assertThat(x)` 換行再接 `.isEqualTo(1)`。表只有同一行的 `assertThat(result).isEqualTo(15)`,沒有換行鏈。實作若逐行判會誤報。另外缺 assertk 的 trailing lambda 和 `expectThat(x).isEqualTo`,這部分見 P5。
- **S2**:
  - 缺合法的同名比較:`assertEquals(a.copy(), a.copy())`、`equals`/`hashCode` 自反性測試的 `assertEquals(x, x)`。
  - 缺 `assertEquals(15, 15)` 這種純常數兩邊的邊界。
  - 缺 `assertEquals(3, 1 + 2)` 這種完全不碰被測物的常數式。
- **S3**:缺 stub 引數與斷言引數不同(`load(1)` 對 `load(2)`)的反例。缺 stub 和斷言之間隔了被測物呼叫的案例。
- **S7**:條款說各自報對應規則,但表只列三條。`tq/dangling-assert`、`tq/mock-echo`、`tq/not-run` 在規格閘缺案例。
- **S10**:缺生效日當天與前一天的邊界。缺 `LUMOS_TQ_BOUND_SINCE` 覆寫的案例。
- **S13、S14**:缺「沒登記就報」的反例。缺「放行 A 規則、B 規則照判」的案例。
- **S12**:只有「改到綁定測試所在檔就查」,缺進行中計劃已完成或已撤時應不查。

建議改法:補上述案例列,並把 S7 拆成每條規則各一條斷言。

引句:「| S7 | 綁定測試 `assertEquals(x, x)` | 擋,`tq/self-compare` | 〈用詞〉規則對照表 |」

最嚴重 severity:major;blocking 共 4 條
