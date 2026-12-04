severity: major
1. 新提醒在工具鏈自己的 repo 和任何 python、node 專案上會每次都響,而且 `.cs` 與「工具還不支援 C#」是寫死的。
severity: major
   blocking: 是,真實專案(工具鏈自己的 repo)每次推送都會多印提醒,而計劃只評估過 Android 的噪音量。
   - 段落:〈用詞〉宣告的程式語言、〈實務隱患〉、〈天花板〉、RETIRE-IF。
   - 輸入:本 repo 的 `.lumos/config.json` 寫了 `"test_profile": "python"`。
   - 路徑:python 屬於「宣告的程式語言」,exts 是 `.py`,而選擇點只認 `.kt`、作弊比對只認 `.kt/.java`。
   - 壞處:任何改到 `scripts/test_lumos.py` 或 `scripts/hooks/claude/*.py` 的推送,放行小結都會多一行「N 支 .py 沒被選擇點、作弊比對看過」。這條路徑不是 C# 專案,計劃卻沒把它列進〈實務隱患〉。
   - 範例句「(工具還不支援 C#)」是寫死的字,套到 `.py`、`.swift`、`.dart` 會講錯話。
   - RETIRE-IF 只寫「C# 那一列自然消失」。python、swift、dart、node 那幾列沒有撤除條件,第 2、3 層上線後也不會消失。
   - 計劃沒說工具鏈本體或 python 專案要不要噪音豁免。
   - 引句:「宣告的程式語言**:測試平台宣告裡,profile 屬於程式語言型的那些:csharp-xunit、kotlin-junit、java-junit、dart、python、swift-xctest、node-jest。」
   - file: `/Users/enzo/harness/lumos-csharp-port/.lumos/config.json:2`,宣告 `test_profile` 為 python。
   - file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:6295`,`TEST_PROFILES` 裡 python 的 exts 是 `{".py"}`。

2. 「三道合併、同一範圍只算一次」跟〈用詞〉裡三道各自的範圍互相矛盾。
severity: minor
   blocking: 否,只會讓計數對不上,不影響判定或 rc。
   - 段落:〈實務隱患〉效能那條、〈範圍〉4。
   - 三道的範圍來源不同:
     - 選擇點用 `_choice_range`。
     - 作弊比對用 `_tg_start`,有主線分岔點就用分岔點,不用推送給的起點。
     - 推送判定用掛鉤算的 `_brange`。
   - 場景:分支合併過主線後推送,`choice-points` 和 `test-guard` 各自報的「N 支」,會跟放行小結合併行的 N 不一致。
   - 計劃沒說合併行的 N 取哪個範圍。
   - 引句:「推送判定合併三道時同一範圍只算一次。」
   - file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:57294`,`_tg_start` 會換掉起點。

3. `_cl_say_ok_extras` 目前拿不到 repo、範圍、`at_sha`,計劃沒寫簽名要怎麼改。
severity: minor
   blocking: 否,補寫簽名就能解,沒有失敗場景。
   - 段落:〈範圍〉4「在 `_cl_say_ok_extras` 裡另起一段、不依賴新增告警閘有沒有跑」。
   - 現況:該函式只收 `dv`,其餘靠函式屬性 `last_lint_new` 等,那些是上一次 verdict 留下的。
   - 「不依賴新增告警閘」就得自己算 git diff 名單,但函式裡沒有 repo 和範圍。唯一呼叫處在 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:87273`,那裡才有。
   - 計劃沒說要加參數,也沒說怎麼避免讀到前一次呼叫殘留的屬性。
   - 引句:「在 `_cl_say_ok_extras` 裡另起一段、不依賴新增告警閘有沒有跑,印一行「提醒:」開頭的沒看小結」
   - file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:87494`,簽名是 `(dv)`。

4. S4 要「從掛鉤檔讀出那條樣式」,但掛鉤裡的過濾樣式是行內字面,不是命名變數,而且有兩條不同的 `grep -E`。
severity: minor
   blocking: 否,只影響測試的穩固度,守衛語意沒壞。
   - 段落:〈範圍〉5、S4。
   - 掛鉤裡有兩條:
     - `/Users/enzo/harness/lumos-csharp-port/scripts/hooks/pre-push:687`:`'提醒|受波及合約測試|表態閘|安全證據'`。
     - `/Users/enzo/harness/lumos-csharp-port/scripts/hooks/pre-push:719`:`'提醒|安全證據|沿用結果'`,這條是 tag 路徑。
   - 計劃只說「放行路徑那條」,沒說怎麼定位。測試若以「第一條含提醒的 grep」取樣,哪天有人在 687 之前加了一條,測試會靜默取錯行。
   - 「放行路徑」有沒有第三條,計劃也沒查證。
   - 引句:「丟進推送前掛鉤放行路徑那條過濾(從掛鉤檔讀出那條樣式,不在測試裡抄一份)」
   - 掛鉤是 `scripts/hooks/pre-push`,不是 `scripts/lumos`。lands_in 三篇的 `about_code` 都不含它,它的家節點也沒被點名要記「這條樣式被測試釘住」。

5. 文件同步:計劃沒列要更新的手冊與限制清單。
severity: minor
   blocking: 否,同步缺漏不影響程式行為。
   - 段落:frontmatter 的 `lands_in`、〈回退〉。
   - 三個月後的人會在下面這幾處讀到過時的宣稱:
     - `/Users/enzo/harness/lumos-csharp-port/skills/lumos-project-notes/commands/06-代碼審與推送.md:17` 的 `choice-points` 列寫「Kotlin 改動裡的選擇」。
     - 同檔 `:25` 的 `test-guard --json` 描述,沒有 `unseen` 欄。
     - `_TG_LIMITS`(`scripts/lumos`)第一條仍寫「只認 Kotlin 與 Java」,沒有提「沒比過的語言會在提醒裡講」。
   - `Systems/test-guard` 的 REVISIT 與 lands_in 沒有對應條目。
   - `Systems/pitfalls-code-loop`、`Systems/規格閘` 目前沒有任何一行講放行小結或選擇點「沒看」的語意,計劃沒說要寫哪一行。
   - 引句:「還原這次提交即可:多印提醒行、`test-guard --json` 多一個欄位,並改了推送判定放行小結裡三處既有字面」
   - 下游讀取:`test-guard --json` 沒有任何程式在解析。`scripts/lumos:87472` 只是把指令印給人看,lint-new 內部直接用 `_tg_analyze`。所以加 `unseen` 不會破壞下游,上面只是文件缺漏。

6. 回合結束寫法檢查(`Systems/回合結束寫法檢查`)判「不影響」。
   - 該節點的家是 `scripts/hooks/claude/stop-lint-hook.py` 與 `_hookshared.py`。
   - 我在 `stop-lint-hook.py` 搜 `test-guard`、`choice-points`、`code-loop`,沒有命中。
   - 它不讀這幾道指令的輸出,本計劃改的字面也不經過它。計劃〈不做〉說它對 C# 不吭聲,與程式現況相符。

已讀、沒問題的部分:
- 〈用詞〉裡引用的函式都存在,語意如述:`load_platforms`(沒設定時回 csharp-xunit 預設)、`_vendored_skip`、`_tg_kind`(只認 `.kt/.java`)、`_choice_changed`(只收 `*.kt`)、`_choice_is_test`。
- `.cs` 的 `*Tests.cs` 已被 `_testmap_is_test` 認作測試檔。
- 放行小結裡「作弊比對看過改動」與「★這次改動沒有被檢查★」那兩行,目前確實不含「提醒」,會被掛鉤過濾吞掉。
- 這兩個字面在測試總檔與 CI 都沒有被斷言,改字面不會讓現有測試翻紅。`.github/workflows/ci.yml:322` 直接印完整輸出,不過濾。
- 「新增告警閘 no-config 或 no-files 時整行不印」屬實,見 `scripts/lumos:87516`。

最嚴重 severity:major;blocking 共 1 條(第 1 條)。
