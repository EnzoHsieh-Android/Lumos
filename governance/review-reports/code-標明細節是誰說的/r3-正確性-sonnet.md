severity: minor

審材是 `r2-repair.patch` 裡 `scripts/lumos` 的部分。我用新舊兩版對同一份輸入各跑一次來比對。沒有找到 major,以下三條都是 minor。F1 和 F2 是修補後才出現的新差異,F3 在修前就有。

## 發現

### F1 不在測試資料夾、也沒有已知測試標註的測試檔,修補後從「沒查」清單消失
severity: minor
blocking: no
引句:「lang = _choice_lang_of(p)」
依據: repro: `python3.14 e3.py`(在自己的實驗目錄,把 `src/MenuTest.kt` 放進分支,內容是 Kotest 的 `FunSpec`,沒有 `@Test`)
```
src/MenuTest.kt new [] [] None
src/MenuTest.kt old [] [{'file': 'src/MenuTest.kt', 'why': '沒有認得的測試函式(裡面的值只當成共用的測試輸入)'}] None
src/test/kotlin/MenuTest.kt new [] [{'file': 'src/test/kotlin/MenuTest.kt', 'why': '沒有認得的測試函式(裡面的值只當成共用的測試輸入)'}] None
src/test/kotlin/MenuTest.kt old [] [{'file': 'src/test/kotlin/MenuTest.kt', 'why': '沒有認得的測試函式(裡面的值只當成共用的測試輸入)'}] None
```
- 修補把判斷「像不像測試檔」的 `_SO_TESTISH_RE` 換成 `_choice_is_test`,兩者對檔名的認法不同。
- 同一組路徑兩版判的結果不同:`src/MenuTest.kt`、`LimitSpec.kt`、`src/MenuSpec.kt` 舊版判是測試檔,新版判不是。
- 這類檔案沒有已知標註時(Kotest 風格、JUnit3 風格),`has_test` 和 `testish` 都是假,`_so_scan_new` 直接 `return [], []`。
- 後果是這支檔不再出現在「沒查」清單,使用者看不出它裡面寫死的值沒被檢查。放進 `src/test/` 底下的同一支檔,新版仍會列出。
- 範圍很窄:要同時是測試檔、沒有任何已知標註、又不在 `test`/`androidTest` 這類資料夾。
- 歸因:有證據的修復回歸。修前舊版會列「沒查」,修後不列。

### F2 分隔列只寫兩個減號時,新增的「表頭下面少了分隔列」提醒是誤報,講的「沒讀進去」也不實
severity: minor
blocking: no
引句:「表頭下面少了 |---|---| 那一列」
依據: repro: `python3.14 e13.py`(預期值表分隔列寫成 `|--|--|--|--|`,GFM 認這是合法表格)
```
new [{'line': 20, 'why': '〈預期值表〉表頭下面少了 |---|---| 那一列,這一列被當成它、沒讀進去'}] ['+'] [('S1', 'ai')]
old [] ['+'] [('S1', 'ai')]
```
- `_so_table` 的新檢查用 `_EXPECTED_SEP_RE`(`:?-{3,}:?`,要三個以上減號)判分隔列。
- 兩個減號的分隔列被判成不合格,於是印出「這一列被當成它、沒讀進去」。
- 實際上 S1 那一列有讀進去(`rows` 裡有 `('S1','ai')`),被丟掉的只是分隔列本身。提示文字與事實相反。
- 只是提示,不改任何回傳碼。
- 歸因:有證據的修復回歸。修前 `claim_problems` 為空,修後多一條。

### F3 NUnit `Assert.That(布林式, "訊息")` 把訊息當成預期值,真正寫死的值反而漏掉
severity: minor
blocking: no
引句:「exp, act = ((args[1:2 if name == "That" else None], args[:1])」
依據: repro: `python3.14 e5.py`(C# 測試寫 `Assert.That(svc.Cap(4242) == 7788, "訊息 5533");`)
```
assert_that_bool new ['5533', '訊息'] [] []
assert_that_bool old ['5533', '訊息'] [] []
assert_that_nunit new ['7788'] [] []
assert_that_nunit old ['5533', '訊息', '7788'] [] []
```
- 修補處理的是 `Assert.That(實際值, Is.EqualTo(7788), "訊息")` 這種約束式寫法,訊息不再被當成預期值,這部分修好了。
- 第一個參數本身是比較式時,`args[1:2]` 取到的是訊息字串,所以「訊息」和 5533 被列成待確認的值。
- 寫在比較式裡的 7788 被當成「實際那邊」,沒被查。這個寫法沒走 `_so_cond`。
- 誤報加漏報都只是邊角值,而且這支指令本來就只提示。
- 歸因:有證據的原有漏查。新舊兩版對這個輸入的結果相同。

## 三問

- **①原本的問題修好了嗎**:我另外實跑了下列幾項,結果都正確。
  - Truth 和 AssertJ 的 `` `as`(...) ``、`describedAs`、`withFailMessage` 後面的訊息不再被當成預期值。
  - Kotlin 尾端 `{ "訊息 7788" }` 不再讓同值的預期值被誤當成測試輸入;舊版 `from_input=['7788']`,新版會問 7788。
  - 反引號寫的測試函式名裡的數字不再算輸入。
  - `CsvSource(value = [...])` 與 `arrayOf(...)` 兩種寫法現在能對上資料列;換了分隔字元的寫法改列「認不出預期值」,不是無聲略過。
  - `.5`、`-.5`、`100,200,300`(原話端兩種讀法都算)、`5e99999` 都切對,大輸入各種切詞都在 0.1 秒內。
  - C# 的 `Received(3)` 與 `Verify(..., Times.Exactly(3))` 的次數現在會當預期值問,看起來是有意的。
  - 〈需求原話〉被註解掉時不再算數。
  - `--answer` 在註解、CRLF 時擋下且計劃不動;無結尾換行、圍欄裡的標題、〈需求原話〉在檔尾這幾種都正常寫入。
  - 題號不受測試順序、重複斷言、`7_788` 或 `0x1E6C` 這類數字寫法影響。
- **②修補處的正常、錯誤與相鄰路徑**:大致成立。相鄰路徑裡有兩處不如預期,就是上面的 F1 和 F2。另外有三個舊有行為修補沒碰,新舊兩版結果一樣,不算回歸。
  - `verify(exactly = 2) { svc.charge(7788) }` 裡的 7788 沒被查,也沒進「沒查」清單。
  - `@CsvSource(["a,1"])`(單一陣列字面值)只對上第一列。
  - `Assert.That(7788, Is.EqualTo(...))` 這種把實際值寫在後面的寫法。
- **③同一案例在修前與修後**:各條都已附新舊結果。F1 和 F2 是修後才出現,F3 新舊相同。
- 未判定:規格閘與 spec-trace 讀到壞資料時是否不改回傳碼,我沒有另外造壞資料去驗。〈需求原話〉整節被註解掉的計劃,我只跑了 `spec-gate`,回傳碼新舊都是 1,輸出沒有崩。

## 固定席

- **lumos-cli-read(search 預設排除 superseded)**:不受影響,這份改動沒碰 search。
- **guard-kill(rc 優先序、`--json` 純度)**:不受影響,改動不在 guard kill 路徑。
- **pitfalls-code-loop、loop-convergence-recording**:不受影響。`scripts/lumos` 裡只有 `_so_` 開頭的函式、`cmd_spec_origin`、幾個 spec-origin 專用旗標有改。
- **bound-tests-gate、design-loop、測試假綠形態**:這次改動不動這幾道閘的判定邏輯。
- **lumos-cli-lifecycle(re-inject 的 sentinel 之外要 byte-equal)**:不受影響。

最高等級:minor。

我只刪了自己那一層,指令是 `rm -rf /tmp/lumos-seat-work/code-標明細節是誰說的/正確性-sonnet`。
