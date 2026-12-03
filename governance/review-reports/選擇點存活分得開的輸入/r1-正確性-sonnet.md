severity: major

## C1 收尾鉤子接在迴圈後面,但那時存活還沒判定,也拿不到「這個壞法最終存活」的資訊
severity: major
blocking: 是

照字面實作,鉤子會漏掉最後一條配方的存活,也會收進之後被判成殺掉或結果不明的壞法。

- 〈用詞〉觀測時點寫「存活要在鉤子呼叫前已判定:鉤子只收這一組已交出 `survived` 列的壞法」。程式不是這樣。
  - 列是靠 `_KillHooks.flush()` 逐列交給 `on_row`,`on_row` 才在 `finish` 裡呼叫 `_choice_kill_judge` 做判定。
  - `flush()` 只在 `hk.between(...)`(每次迭代開頭)和 `with` 區塊結束後的 `hk.flush()` 被叫。鉤子照字面放在 `for` 迴圈之後、`with _isolated_worktree` 之內,最後一條配方的列這時還沒交出。
  - 結果是最後一個壞法在鉤子執行時還沒判完,`results` 裡有 `survived` 列,但 `on_row` 還沒收到。
- 一組裡的 `survived` 列也不等於壞法最終存活。
  - `_choice_kill_judge` 要看這個壞法在所有平台組、所有測試的列才判。
  - 多平台時,第一組的 `survived` 可能被後面平台殺掉。
  - 帶 `weak` 的 `survived` 會被判成 `no_result`,而 `weak` 在 `flush` 才算出來。
- 鉤子要的「觀測測試」(`p["order"]`、`p["cov"][plat]["pass"]`)與壞法的 `node_s/node_e/node_old` 都在 choice-kill 的批次物件 `p` 裡。`_KillPrep`、`mctx` 都沒有,計劃也沒寫怎麼傳進來。
- 建議改法:
  - 鉤子前先 `hk.flush()`。
  - 由 choice-kill 提供回呼(例如 `prep.survivors(plat)`),只交出「全部有列、全部強證據 survived」的壞法,同時交出觀測測試與節點資訊。
  - 或者把觀測搬到 `cmd_guard_kill` 回來之後、全部壞法判完時。

file: `scripts/lumos:29193-29200`(`mctx` 與 `prep.run`)。
file: `scripts/lumos:29418-29435`(`_KillHooks.flush`)。
file: `scripts/lumos:82057-82070`(`on_row` 與 `finish`)。
file: `scripts/lumos:80897-80923`(`_choice_kill_judge`)。

引句:「存活要在鉤子呼叫前已判定:鉤子只收這一組已交出 `survived` 列的壞法。」

## C2 原版運算式自己會丟例外時,觀測式在寫檔前就跳出,到達被漏記成 `unreached`,S10 的預期值做不到
severity: major
blocking: 是

觀測式是 `val __lo = (E原版); val __lm = try{…}; appendText(…)`。原版的 `E` 在 `try` 外面,而且排在寫檔之前。

- 失敗場景:`a / b` 換成 `a % b`,測試給 Int 的 `b = 0`。
  - 原版 `a / 0` 先丟 `ArithmeticException`,根本走不到 `appendText`,觀測檔裡沒有 `R` 也沒有 `D`。
  - 這一行會被判成 `unreached`,印出「這次跑的測試沒有一支跑到這一行」。這是假話,測試明明跑到了。
  - S10 預期「記 `D`」對 Int 不可能成立,因為壞版 `a % 0` 也丟,但原版先丟。只有浮點數 `a / 0.0` 才不丟。
- 同類:`x!!`、`?.` 鏈、`list[i]` 越界等原版本來就會丟的路徑。測試如果專門驗「丟例外」(assertThrows),全部變 `unreached`。這也是 AOR、LCR 最典型的「除以零」測試。
- 建議改法:
  - 先寫 `R`,再算原版。例如 `File.appendText("R …")` 放在 `val __lo` 之前,原版丟例外時照樣有 `R`。
  - 或者原版也包 `try/finally`,`finally` 裡寫 `R`,例外原樣重丟。
  - 另外規定「原版丟例外」記為到達,壞版是否丟例外另記。
  - S10 要拆成「Int b=0:到達、`D` 無法判定」與「浮點:`D`」兩列。

引句:「`kotlin.run { val __lo = (E原版); val __lm = try { (E壞版) } catch (__e: Throwable) { __LUMOS_THREW }; java.io.File("<觀測檔>").appendText(」

引句:「S10 | `a / b` 換成 `a % b`、測試給 `b = 0` | 記 `D`,原版照常往下走」

## C3 「建議輸入:另一邊 = N」對 ROR 的五個候選有一半不會讓兩版不同
severity: major
blocking: 是

建議值只看原運算式、不看這次存活的是哪個候選。ROR 候選(`skills/kotlin-idioms/checks-catalog.md` C-1)是 `<`、`<=`、`>=`、`true`、`false`。

- 原運算式 `total > 100`:
  - 候選 `>=`:`total=100` 時 false 對 true,有差異。
  - 候選 `true`:`total=100` 時 false 對 true,有差異。
  - 候選 `<`:`total=100` 時兩邊都是 false,沒差異。要 `total≠100`。
  - 候選 `false`:`total=100` 時兩邊都是 false,沒差異。要 `total>100`。
- 所以人照「建議輸入 total = 100」補測試,對 `<`、`false` 這兩種壞法補了也殺不掉。這會拉高 RETIRE-IF 裡「照提示仍殺不掉」的比例,還誤導處置。
- 建議改法:
  - 建議值依 `mutant["template"]` 算,例如:`>`→`>=` 取 N,`>`→`false` 取 N+1,`>`→`<` 取 N±1。
  - 或者只對 `>=`、`<=`、`true` 這類邊界候選印建議。
  - S2 要補一列「同一運算式、不同候選,建議值不同」。

引句:「ROR 類壞法、原運算式的一邊是十進位整數字面值 `N` 時,提示後面接「建議輸入:讓另一邊等於 N」」

## C4 感染觀測沒記是哪支測試觸發的,別的存活的測試造成的差異會被當成這個存活 `infected`
severity: major
blocking: 是

觀測測試取「這次要觀測的存活,經過的條款綁定測試的聯集」。壞法的 `file`、`fp` 鍵相同、卻沒記錄測試名。

- 失敗場景:存活甲的條款只綁測試 T1,存活乙的條款只綁 T2,而 T2 也會經過甲那一行。
  - 合併呼叫跑 T1 與 T2 的聯集。T2 讓甲的兩版差異,寫了 `D`。
  - 甲被判 `infected`,印「已讓兩版算出不同的值,差異沒傳到斷言或斷言沒驗到」。
  - 但甲自己的守衛測試 T1 從沒觸發差異,應該是「要補輸入」。這正是計劃想分開的兩種情況。
  - 同樣地 `same`、`unreached` 也會被聯集的其他測試改變,不再是「這個存活的守衛測試」的事實。
- 建議改法:
  - 觀測行加測試名,讀側只算該存活自己的測試(`p["order"]` 與覆蓋通過者的交集)寫的行。測試名要用 JUnit 當前測試的方法取得,這需要 runner 支援。
  - 或者每個存活的觀測只跑它自己的測試(一個存活一次合併呼叫,成本升高)。
  - 或者明文把顯示改成「聯集的任何一支」,並拿掉「差異沒傳到斷言」這種歸因。

引句:「這次要觀測的存活,經過的條款綁定測試的聯集(依覆蓋選測試留下的清單 `p["order"]` 與覆蓋通過的那幾支 `p["cov"][plat]["pass"]` 的交集;覆蓋關閉時用這組全部守的測試)。」

## C5 NUL(C-33)的節點是 `?.名稱` 後綴、不是運算式,而「運算元」對 UOI、NUL 沒有定義
severity: major
blocking: 是

〈用詞〉說可觀測類別包含 NUL,又說 `node_s/node_e` 是「被換掉的那個運算式」,觀測式要把這段換成 `kotlin.run{…}`。

- NUL 的 C-33 規則是 `kind: navigation_suffix`、`regex: '^\?\.'`,節點範圍是 `?.foo` 這一小段,前面沒有接收者。
  - 把這段整個換成 `kotlin.run { val __lo = (?.foo) … }` 一定編不過。
  - 壞法的編輯本身(插入 `!!`)也不覆蓋接收者。
  - 結果是 C-33 的存活全部「觀測式編不過」,或在依錯誤行重編時整批被拿掉。
- C-32(`$A ?: $B` → `$A!!`)的節點才是完整運算式。
- ②「每個運算元都符合 `_CHOICE_ATOMIC_RE`」對 UOI(C-17 節點本身就是單一識別字、屬性或呼叫)、NUL 沒說運算元是什麼。
  - 實作者要自己猜,測試也驗不到。
  - 例如 C-17 的 `call_expression` 節點算不算「有呼叫」?
- 建議改法:
  - 明列每一列(C-號)的觀測節點:取整個 `navigation_expression`、或讓 NUL 的 C-33 不觀測。
  - 運算元的定義逐類寫:ROR、AOR 取 `$A`、`$B`,LCR 取 `$A`、`$B`,UOI 取節點本身,NUL 取 `$A`、`$B` 或接收者鏈。
  - S3 補 UOI、NUL 各一列。

file: `configs/ast-grep/kotlin-choice/rules-choice/nul.yml:11-17`(C-33 規則)。
file: `skills/kotlin-idioms/checks-catalog.md`(C-17、C-32、C-33 列)。

引句:「`node_s`、`node_e`(被換掉的那個運算式在檔案裡的起訖位元組)與 `node_old`(原運算式文字);觀測式與建議邊界值都從這三欄取,不重掃。」

## C6 配方迴圈被 `_KillHalt` 打斷時鉤子根本不會被呼叫,S9「全記 unobserved」沒有地方記
severity: minor
blocking: 否

`_KillHalt` 在 `hk.between` 丟出,會一路跳出整個平台迴圈的 `with`,跳過放在 `for` 之後的鉤子。計劃寫「這一組在迴圈裡收到 `_KillHalt`、總時限到……就不觀測、這組的可觀測存活全記 `unobserved`」,照字面這句由鉤子執行,但鉤子沒被叫。

- 結果是中斷與總時限到的那組完全沒有 `infect` 事件,顯示端對不上就不印。這跟 S9「全記 `unobserved` 並寫明原因」不一致。
- 建議改法:由 choice-kill 在 `cmd_guard_kill` 回來之後,對可觀測但沒有 `infect` 事件的存活補記 `unobserved`(原因:中斷或時間不夠)。

file: `scripts/lumos:29407-29420`(`_KillHooks.between` 丟 `_KillHalt`)。
file: `scripts/lumos:29316-29318`(`except _KillHalt: pass`)。

引句:「這一組在迴圈裡收到 `_KillHalt`、總時限到、或還原失敗而提早結束(樹髒),或 `mctx.mstate["unsure"]` 非空,就不觀測、這組的可觀測存活全記 `unobserved`(原因照實寫)。」

## C7 觀測檔的鍵只跳脫 `\` 與 `"`,沒跳脫 `$`
severity: minor
blocking: 否

觀測檔路徑寫明要跳脫 `$`,但 `<鍵>` 只跳脫 `\`、`"`。`file` 若含 `$`(例如 Kotlin 目錄或檔名含 `$`),Kotlin 字串會把 `$名稱` 當樣板。

- 結果是編譯錯誤,或鍵寫成別的值而對不上,變成 `unreached`。
- 建議改法:鍵與路徑共用同一個跳脫函式,涵蓋 `\`、`"`、`$`,並規定鍵不得含換行。

引句:「`<鍵>` 是存活的 `file`、`fp` 用 `\t` 串起、再把 `\` 與 `"` 照字面值跳脫。」

最嚴重 severity:major;blocking 共 5 條
