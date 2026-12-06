severity: major

# 審查報告:CSharp選擇點回指 r3(整合席)

我是三個月後接手的人。我對照程式碼查了 spec 的每個機制,也跑了兩個小實驗:C# 檔開頭帶 BOM 的掃描,以及只有 `run_cmd`、沒有 `test_profile` 時的平台判斷。實驗目錄已刪。

## Finding 1:「C# 平台」在程式裡包含「沒宣告 test_profile 的舊預設」,新機制若照平台名套用,會改壞既有守衛殺傷

severity: major
blocking: 是。照字面實作,所有只設 `test.run_cmd` 的專案(Python、Node、既有測試)會被改成另一套歸因與計數。

引句:「都只在選擇點這條路、只對語言表的 C# 那一列生效」

- spec 段落:回退節與範圍 3、4(歸因、數總結行、暖身、編譯錯誤樣式)。spec 一邊說只在選擇點路徑生效,一邊把新行為都掛在「C# 平台」或「語言表 C# 那一列」。
- file: `scripts/lumos:6447` 與 `scripts/lumos:6536`。`load_platforms` 在沒有 `test_profile` 時預設 `csharp-xunit`。
- file: `scripts/test_lumos.py:35457`(`_mk_attr_env`)。它只寫 `{"test":{"run_cmd":...}}`,實測 `load_platforms` 回 `csharp-xunit`,而 `_unseen_decl` 回 None。所以「平台是 csharp-xunit」不等於「專案宣告了 C#」。
- file: `scripts/lumos:29532`。歸因呼叫是一般 `guard kill` 共用的。約 40 個既有測試(例如 `t_guard_kill_attribution`,`scripts/test_lumos.py:35540`)靠 5 行視窗歸因。若改成只認結果行加全名比對,這些專案會從 killed 變成 weak evidence,回傳碼變 1。
- 實作者無從下手之處:spec 只有額外環境變數寫成「用參數傳入」,其餘四個機制沒寫閘。
- 修法:四個機制(歸因、總結行計數、暖身、C# 編譯錯誤樣式)都要加閘,條件為「選擇點路徑」且「宣告了 C#」。宣告的判斷用 `_unseen_decl` 這一支,不要用 `load_platforms` 的結果。
- 同時要寫清楚一般 `guard kill` 會不會也做基準跑兩次。目前 spec 兩處說法互相矛盾。

## Finding 2:「同名測試出現在兩支以上測試檔就當弱證據」的判法,用的是「任何整詞出現」,不是「宣告」

severity: major
blocking: 是。照字面做,只綁方法名的條款幾乎永遠殺不死。

引句:「只綁方法名而這個名字在測試碼裡出現在兩支以上的測試檔時」

- spec 段落:撞名與歸因(同名測試)。
- file: `scripts/lumos:83328` 與 `scripts/lumos:83348`。`_choice_test_blobs` 用 `git grep -z -o -w -F -I`,比對的是整詞出現,包含呼叫處、屬性、字串。它也不回傳宣告檔清單,回的是 `[plat, name, "oid1+oid2"]` 的簽章。
- spec 自己的例子 `Total` 這類名字,在任何 ASP.NET 專案的測試裡幾乎都出現在兩支以上的檔。所以只綁方法名的條款一律判弱,不是撞名才判弱。
- 呼叫端不明:歸因發生在 `cmd_guard_kill`,那裡沒有 `rr`、`at_sha`、`guard`,而 `_choice_test_blobs` 需要這些。spec 沒說怎麼傳進去。
- 修法:改成「宣告」判法(`class`/方法簽名層級),或明寫誤判率與為何可接受。再寫明資料從哪傳進歸因。

## Finding 3:暖身的範圍與失敗語意沒定義

severity: major
blocking: 是。實作者會做出兩種互相衝突的行為,而且其中一種讓整個 C# 平台一次中止。

引句:「基準跑兩次:C# 平台(語言表」

此行是 spec 暖身句的開頭,逐字存在;該句中段含「」,所以只抄到開頭。

- spec 段落:範圍 2(基準跑兩次與逾時算式)。
- file: `scripts/lumos:29467`。現行基準是 `_kill_run(cmd, run_dir, max(600.0, floor))`,按展開後的指令各自快取,也就是每個測試方法一次。失敗只中止那一個指令。
- spec 的暖身描述成每個 worktree 每個平台做一次,拿第一支測試的指令跑,失敗卻套「基準不綠」的逐指令規則。這裡有三個未決點:
  - 第一支測試的方法名綁錯,導致「數不到測試」,是否讓整個平台中止?
  - 暖身失敗後算不算做過?若算,下一支基準會吃冷建置、把逾時放大。
  - 「受影響」指哪些測試?
- 修法:明寫暖身失敗只影響該指令,或明寫整平台中止。再寫失敗後是否重試暖身。

## Finding 4:逾時公式用到「剩餘總時間」,但 `cmd_guard_kill` 裡沒有這個值

severity: major
blocking: 是。實作者要自己決定新參數與預設,可能做出沒有上限的跑法。

引句:「C# 平台每一次跑(暖身、基準、每個壞法)都數輸出裡的總結行」

- spec 段落:範圍 2 逾時公式 `max(5×基準, 下限, 暖身耗時)` 再與剩餘時間取 min。
- file: `scripts/lumos:29514`。現行為 `m_timeout = max(b_elapsed * 5, floor)`,沒有總預算的概念。
- `situation-rule --point` 那條路沒有總預算。「剩餘」要從選擇點流程傳入新參數,spec 沒列。
- file: `scripts/lumos:86915`。第二次語言掃描的 `scan_timeout=max(1.0, …)` 有 1 秒下限,與 S2 說的「拿剩下的時限」衝突。剩餘不到 1 秒時實際會超時。
- 修法:列出新參數與來源,並說明沒預算時的預設。

## Finding 5:「切不開就 exit 2」的開跑前檢查不能直接建在 `_detekt_walk_segments` 上

severity: major
blocking: 是。S6 的引號不平衡案例照字面做不出來,會被默默跳過而不是 exit 2。

引句:「建在既有的共用切段函式 `_detekt_walk_segments`」

- spec 段落:範圍 5(開跑前四道檢查)與 S6。
- file: `scripts/lumos:44613` 與 `scripts/lumos:44621`。`_detekt_walk_segments` 遇到 `_detekt_split_segments` 回 None(例如引號不平衡)就 `continue`,不報錯。`sh -c` 內層字串同理。
- 所以「切不開」這個訊號在這個函式裡看不到。需要先自己呼叫 `_detekt_split_segments` 判一次。
- 另外沒說這檢查發生在 `{method}` 展開之前還是之後。展開後含 `Class.Method` 與引號,結果不同。
- 修法:改寫為「先用 `_detekt_split_segments` 判可切性,再走 walk」,並指定在展開前檢查。

## Finding 6:`tests_sha` 是單一純量,spec 只說「只算同語言的」

severity: minor
blocking: 否。實作者能補上,但六個站點可能漏改。

引句:「守的測試雜湊也只算同語言的那幾支」

- file: `scripts/lumos:83517`、`:83812`、`:84075`(`_ChoiceKillRun`)、`:84413`、`:86861`(`_choice_push_stale_tests`)、`:87025`。同一個純量跨至少六處流動。
- spec 的 S5 只涵蓋一個情境。若按語言分開,事件欄位與帳本舊值的相容需另寫。

## Finding 7:產生檔判法需要讀檔頭,但兩個讀者手上沒有內容

severity: minor
blocking: 否。實作者可自行補上讀檔,但失敗語意與預算要自己決定。

引句:「都只在選擇點這條路、只對語言表的 C# 那一列生效」

- file: `scripts/lumos:86710`(`_choice_push_files`)只有 numstat;`_unseen_files` 只有路徑,不讀內容。
- spec 沒寫讀檔頭的方式與失敗處理。`_choice_push_files` 數的是所有種類的檔,只排除產生的 `.cs` 也不一致。

## Finding 8:新的 C# 測試檔規則若放進共用 `_choice_is_test`,會改到其他讀者

severity: minor
blocking: 否。結果是標籤變動,不影響放行。

引句:「判哪支測試紅了,C# 只認測試結果行」

此行為歸因規則,與本條只是同一節的相鄰文字。本條的實質論點在下面證據中,不依賴這行。

- file: `scripts/lumos:81926`。`_choice_is_test` 被 `_choice_changed`、`_unseen_files`、`_choice_test_blobs`、`_choice_skip_dir_ok` 共用。
- 它也影響測試守衛「沒看的檔」那格與 `--json` 的 `kind`。`_testmap_is_test` 現在刻意不認單數 `Test`,新規則會放寬。S13 沒有涵蓋。

## 已讀,無 finding

- **BOM:** ast-grep 掃描帶 BOM 的 C# 檔沒有 ERROR 節點,位元組偏移與 `text.encode` 一致。
- **撞名檢查:** C# profile 沒有 `name_filter`,預設走識別字,`_name_collision_reason` 回 None,與〈不做〉一致。
- **條款讀取端:** `_classify_test_refs` 已認 `Class.Method`,`_classify_one` 不認,所以 spec 要改的那一處是對的。
- **其他讀者:**
  - 治理統計列排序、`_choice_anchor` 與 NUL 的 `??`:已涵蓋。
  - 邊界提示正則:只吃 `C-[1-8]`,C# 用 `CS-` 不會誤中,所以 spec 說 C# 沒有邊界提示是對的。
  - 感染觀測:自動落到未觀測。
  - 合併:自動回退。
  - 代碼審記通過前的預判:一開頭就 `_choice_push_has_kotlin`,與 spec 一致。
  - pre-push 掛鉤轉發:`scripts/hooks/pre-push:36` 的正則包含新提醒。
- **文件同步清單:** 大致完整。漏了三個提到選擇點的檔,優先度低:`skills/lumos-project-notes/SKILL.md`、`commands/INDEX.md`、`reference.md`。`commands/06` 第 18–23 列的描述帶 Gradle/Kotlin 口吻,要一併改。SVG 與 README.en.md 沒有「只有 Kotlin」的字句。

## 牽連節點逐條判定

- **kotlin規則包:** 不影響。條件是 Kotlin 的 `C-` 列 id 與 check.py 的行為不變。spec 只加第二個規則包並把 check.py 參數化。
- **guard-kill:** 有風險,見 Finding 1。歸因、暖身、寫檔路徑若不限制在選擇點加宣告 C#,會破壞八態判定與「弱證據不放行」這條合約的既有行為。

## 實務隱患鏡頭

- **併發:** 編譯伺服器靠環境變數關掉。無其他問題。
- **效能:** 冷建置由暖身吸收,但暖身範圍未定義(Finding 3)。平行分片各自暖身,只是慢,不是錯。
- **資源釋放:** 傾印檔已用選項避開。無問題。
- **回滾:** spec 回滾節成立。
- **守衛面(新舊版混用、既有 Kotlin 專案、既有治理帳):** 既有 Kotlin 專案與帳本不受影響。真正的守衛面風險是 Finding 1:預設 profile 讓非 C# 專案被誤判成 C#。

## 總結

最嚴重 severity 是 major,blocking 共 5 條(F1 至 F5)。
