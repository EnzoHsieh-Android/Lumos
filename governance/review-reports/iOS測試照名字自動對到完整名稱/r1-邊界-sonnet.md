severity: major

## F1 列清單回 0、但 errors 有內容時,壞掉的測試包整包消失,會判假綠
severity: major
blocking: 是,照字面實作,綁定的那支一次都沒跑,合約測試閘仍判綠。

引句:「列出測試(這一步會編譯)。結束碼非 0 就原樣回那個結束碼——編譯失敗照舊算紅。」

1. 實測方式(Xcode 27.3,自造 SPM 套件,目的地 macOS):`ATests` 與 `BTests` 兩個測試包各有一支 `shared()`。`BTests` 依賴的 C 目標在載入時就 `abort()`。
2. `-enumerate-tests` 的結束碼是 **0**。清單的 `errors` 非空,內容是 `The test runner crashed while preparing to run tests ... abort() called`。
3. `enabledTests` 只剩 `ATests/shared()`,另有一條裸的 `BTests`。`BTests/shared()` 不在清單裡。
4. 接著跑 `test-without-building -only-testing:ATests/shared()`:rc 0,結果檔 `passedTests 1`、`failedTests 0`。
5. 結果:轉接指令回 0,輸出也有支數那行,閘判綠。`BTests/shared` 守的合約完全沒跑。
6. 名字只在壞掉的那包時,會回「沒對到」。原因講錯,規格閘還把它判成證不出,看不到當掉這件事。
7. spec 全篇沒提 `errors` 欄。S4 與預期值表只寫了檔不在、不是 JSON、結果檔讀不懂。
8. 應寫明:`errors` 非空就不往下跑,回非 0 並印出原文;預期值表補一列。

## F2 取函式名時先去括號,名稱本身帶括號的反引號測試會對錯或對不到
severity: major
blocking: 是,照寫的順序實作,合法的測試名永遠證不出,或多跑到別支。

引句:「最後一段的切法認得反引號;比之前去掉括號與參數標籤、再去掉反引號。同名的全部選上。」

1. 實測:`@Test func `pay (x)`() {}` 在清單裡是 ``PayTests/`pay (x)`()``。拿完整名稱去跑,結果通過 1 支。
2. 照字面「先去括號、再去反引號」,從第一個 `(` 切會得到殘字 `` `pay ``。`--test "pay (x)"` 對不到,回 2。
3. 把每組括號都拿掉的寫法更糟:`` `testPay (slow)` `` 會變成 `testPay`,`--test testPay` 就多選、多跑這一支。
4. 中文名帶半形括號,例如 `` `付款成功(含稅)` ``,是很自然的寫法。`_test_name_ok` 也收得下括號,所以綁得上、但跑不出來。
5. 「最後一段認得反引號」只管斜線切段,沒管括號。預期值表的 `raw name with space` 沒有括號;S8 的 `"pay (x)"` 是顯示名,不是函式名。所以現有案例抓不到。
6. 應寫明:只剝反引號**外面**、結尾的那一組參數標籤括號。預期值表補 ``PayTests/`pay (x)`()`` 一列。

## F3 rc 2 走「環境沒跑起來」那張表,停用或改名的測試在推送閘不記漏網,原因也被蓋掉
severity: major
blocking: 是,漏掉既有的逃逸帳合約,使用者也看不到是哪一種沒跑成。

引句:「`_ENV_MISSING_EVIDENCE` 加 `swift-xctest` 一列,樣式就是那個固定開頭(錨在行首)。規格閘已經會把這張表比中的紅改判成證不出。」

file: `scripts/lumos:98799` `_ENV_MISSING_WHYS` 是由 `_ENV_MISSING_EVIDENCE` 每一列的 `why` 自動組出來的。

file: `scripts/lumos:19595` 沒過的列只要 why 全在這個集合裡,`real` 就是 False:照擋,但不呼叫 `_auto_escape`。

file: `scripts/lumos:18691` 改判時用表裡的固定 `why` 取代 `detail`。

1. 輸入:風險低、已 done 的計劃,條款測試後來被加上 `.disabled`,或被測試計劃關掉,或跑起來通過 0 支。
2. 轉接指令回 2,規格閘比中固定開頭,判證不出,why 是那句固定常數。
3. 推送前判定把它當成「沒接裝置」同類,**不記逃逸**。但這正是這次要抓的「下游抓到的洞」,不是環境問題。
4. 規格閘印的是那句常數。工具最後一行講的 `nope`、全部跳過等原因不會出現在這裡,跟 S4「講出是哪一種」的用意相反。
5. spec 只看了「改判證不出」這個讀者,沒看到同一張表的第二個讀者。
6. 應寫明:只有真正的環境類(找不到 Xcode 這種)才進 `_ENV_MISSING_WHYS`;其他「沒跑成」判 weak,但保留原因、照記逃逸。另一個做法是給固定開頭分兩種。

## F4 殺傷力驗證套上壞法後,沒跑成的 rc 2 會從「存活」變成「弱證據的殺掉」
severity: minor
blocking: 否,不會算成強殺,只是判語不準。

引句:「合約測試閘照舊判紅並印原因,殺傷力驗證的基準不是綠就中止——兩邊都不用改。」

file: `scripts/lumos:36721` 壞法那次只要 rc 非 0,就是 `killed` 或 `killed_unattributed`。

1. 例子:測試帶 `.enabled(if: 正式碼的旗標)`。壞法翻掉旗標後,測試被跳過,轉接指令回 2,記成 `killed_unattributed`。實際上是測試沒跑,存活才對。
2. 壞法讓程式一啟動就當掉時(見 F1),也會因為名字對不到而走同一條路。
3. 這份 spec 只談了基準,沒談壞法那一次。

## F5 新樣式不是線性時間,S8 的大輸入案例測不到最慢的形狀
severity: minor
blocking: 否,要很不自然的輸入才會慢到超時。

引句:「全部用不回溯的量詞,並用大輸入測試守著線性時間。」

1. 不回溯量詞只管單一起點,管不了「每個 `@Test` 都是起點、又把後面的 `@Test` 當屬性吃掉」。
2. 我照 spec 描述寫原型實測:`"@Test " * 5000` 花 0.8 秒;`* 50000`(300KB)花 **73 秒**;`"@Test\n@MainActor\n" * 10000` 花 7.4 秒。
3. S8 列的三種(大量左括號、沒關字串、沒關標記)在原型上都在 0.01 秒內,所以守衛會綠。
4. 修法:中間的屬性排除 `@Test` 本身,並在 S8 加「五萬個不接 func 的 `@Test`」。

## F6 合法的測試宣告寫法沒列進做法與預期值表
severity: minor
blocking: 否,語料裡少見,但漏認時只會被說成不是真的測試。

引句:「重寫 `SWIFT_TEST_RE`:標記的括號收巢狀(到五層)與字串;標記與 `func` 之間收任意屬性與修飾詞;名稱收中文與反引號;`func` 名後收泛型參數。」

1. 下列寫法照這句話做容易漏掉,我的原型全部收不到:
   - 標記與 `func` 之間夾 `#if ... #endif`。
   - `#"..."#` 原始字串與 `"""` 多行字串當顯示名。
   - 巢狀泛型 `func g<T: Sequence<Int>>`。
   - 正則字面值 `/\(/` 當引數。
2. 另一個是既有行為:`_strip_test_comments` 不認原始字串。`@Test(#"a " /* b"#) func r() {}` 之後整支檔被當成區塊註解剝掉,我實跑確認過。新樣式救不回來,應寫進〈不做〉或一併修。

## F7 步驟 4 漏了「有失敗就不回 0」
severity: minor
blocking: 否,目前實測失敗時 Xcode 會先回 65。

引句:「讀結果檔的摘要:通過 0 支就回 2;有通過也有跳過時印一行提醒、回 0。」

1. 〈範圍〉第 2 點要求「沒有失敗」才回 0,步驟 4、S4 和預期值表都沒寫 `failedTests > 0`。
2. 照步驟 4 實作時,結束碼 0、通過 2、失敗 1 會回 0。
3. 補一句和一列預期值即可。

## 逐節結果
- 白話、名詞、需求原話、PRIOR-ART、RETIRE-IF、依據來源、回退:已讀,無 finding。
- 實測節:我重跑了下列幾項,與 spec 一致:跳過的測試通過 0;已知問題與 `XCTExpectFailure` 記 `expectedFailures 1`、通過 0;帶參數測試記通過 1。
- 範圍、不做、S1–S10、預期值表:問題即上面各條。
- `{LUMOS}` 與 `_git_foreign_env`:已讀,無 finding。
- S9、S10:人工核對條款,我沒有實跑開源 App。

## 實務隱患分類
- 併發:無新增。同一建置資料夾撞鎖 spec 已寫,結果是判紅。
- 效能:F5。另外每支綁定多列一次清單,仍在 `LUMOS_TEST_TIMEOUT` 預設 180 秒同一個上限內。大 App 沒量,由 S10 量。
- 資源釋放:無 finding。逾時被整組殺掉時暫存結果資料夾可能留下,量小。
- 回滾:無,回退節已寫 `{LUMOS}` 與新綁定寫法的後果。
- 相容:F6;新樣式讓同名測試變多的後果 spec 已寫。
- 安全:無。名稱以參數清單傳給 Xcode。
- 守衛面:F1、F3、F4。

## 系統附的圖譜節點
- `Systems/bound-tests-gate`(合約:紅、懸空、證不出都要擋):擋的判斷不變,但 F1 會讓沒跑到的綁定判綠,破壞它要的「真跑」。
- `Systems/pitfalls-lint-adapter`:不影響,spec 沿用同一支 `_git_foreign_env`。
- `Systems/lumos-cli-lifecycle`:只是多一個子命令與預設指令,既有安裝與更新行為不受影響。
- `Systems/test-profile-multiplatform`:只改 Swift 一列的認法,其他平台不受影響;漏認見 F6。
- `Issues/Swift測試有兩成多認不出來`:本設計要解它,F6 是殘餘。
- `Issues/停用的Swift測試會被當成跑過`(只在提交裡):直接寫 `xcodebuild` 的指令明列不做,不影響。

## 清理
我的實驗目錄已用給定的字面指令刪除。實驗中 xcodebuild 另在目錄外留了兩樣,照規定沒有去刪:
- 第一次方案名打錯時寫出的 `ResultBundle_2026-24-12_12-05-0047.xcresult`,在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/`。
- `xcodebuild -list` 可能在預設 DerivedData 建了 `Pay-*`,我沒有查。

總結:最嚴重的是 F1(列清單回 0 但有錯時判假綠);blocking 共 3 條(F1、F2、F3)。
