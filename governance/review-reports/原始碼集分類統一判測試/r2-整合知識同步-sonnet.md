severity: minor

整份已讀完,逐節對照過程式與筆記。照 spec 字面實作,行為上我沒找到會錯的地方。我手動走過 `t_nodehome_stack_test_dirs_not_required` 的每條斷言和 ⑤ 漂移守衛,新規則下都仍成立;`t_android_layout_corpus` 的 222 到 257 格、六十格收成十五格也對得上。問題都在〈同步清單〉的精度、上游引述和回頭條件的接法。

**各節結論**
- 〈名字規則〉〈做法〉:已讀,無 finding。S1 各列用正規式逐條核過,答案都對。
- 〈範圍〉〈逐個呼叫點〉:已讀,無行為面 finding。九處的清單和 AST 掃描結果一致:`_scan_diff_for_irreversible_hints`、`_impact_decision_rows`、`_stack_platform_excluded`、`_review_role_changed_files`、`_kt_sit_path_ok`、`_pitfall_diff_collect` 三處、`cmd_impact`。
- 〈同步清單〉:見 2zh1 到 2zh6、2zh9、2zh10。
- 〈回退〉〈實務隱患〉:見 2zh8。其餘已讀,無 finding。
- 〈名詞〉〈現況〉對〈範圍〉〈做法〉:見 2zh12。

**2zh1 〈同步清單〉把每支檔有家那兩行稱為「合約行」,但它們不是合約,而且要改的句子不只那兩句**
引句:「這兩行綁著測試,改寫後跑一次它們綁的測試。」
file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:26` 這行是 KEY,不是 ★INVARIANT★。節點合約數是 0。同一行還寫「從測試棧對照表推(Gradle src/ 底下的 androidTest…)」和「同模組 src/main 有同一種副檔名的檔」。這兩句改後都會錯。
file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:37` 這行是 KEY 加星號標題,寫「豁免不是寫死的清單,是從 TEST_PROFILES 推出來的」。資料夾名改走名字規則後,這句對資料夾名就錯了,對副檔名仍對。
這兩行綁的三支測試,我照 spec 新規則手算都仍綠,所以不會紅。
severity: minor
blocking: 否。實作者不會做錯,只是同步時可能漏改同一行裡的其他句子。

**2zh2 Issue 的 DECISION、KEY:修法、事件入口三句會變錯,清單只處理「沒涵蓋」**
引句:「那幾項標成已由這份計劃涵蓋(有旁證時)。」
file: `docs/lumos-toolchain-knowledge/Issues/各棧測試資料夾被當成要家.md:14` DECISION 寫「(從測試棧對照表推)」,spec 對 Gradle 資料夾名改成名字規則,等於改了這句決定,卻沒說要記翻案或改寫。
file: `docs/lumos-toolchain-knowledge/Issues/各棧測試資料夾被當成要家.md:17` KEY:修法寫「同一個模組的 src/main」,改後錯。
file: `docs/lumos-toolchain-knowledge/Issues/各棧測試資料夾被當成要家.md:18` 事件入口寫「把資料夾名補進測試棧對照表——這裡從表推,補了自動跟著認」。對 Gradle 名字不再成立。同一行還說「Java 寫的 androidTest 輔助檔——對照表沒有 Java 棧」,這句 2026-09-12 起就已過時。
severity: minor
blocking: 否。三個月後的人照事件入口去補對照表,會被 S6 守衛擋回來,只是繞路。

**2zh3 說「不翻四處不共用的裁定」,但字面上這兩處之後共用同一支名字規則**
引句:「這份不翻那個裁定:四處各自的函式都留著、各自的額外條件也留著」
file: `scripts/lumos:50224` 註解寫「認 e2e、測試路徑的有四處,用途不同、不共用」。改後風險掃描、每支檔有家、實機驗收預設排除、選擇點四處都呼叫 `_srcset_name_kind`,「不共用」字面變錯。
這條裁定只存在於程式註解,`Systems/pitfalls-code-loop.md` 沒有對應段落(我搜「四處」「不共用」都沒中)。所以裁定的家只有那段註解,spec 說「不翻」站得住的只是「函式各自保留」這一層。
severity: minor
blocking: 否。註解會被改寫,不影響行為。

**2zh4 改動選擇點判法的本體,牴觸了 test-guard 一條已定的 WHY,spec 沒提、也沒列這篇**
引句:「看 `src/` 下一段的那個條件多一項:`_srcset_name_kind` 回本機測試或裝置測試」
file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md:50` 寫「共用的測試檔判法本體不改」「[不選:把名字判法併進共用判法]」,理由是「改共用本體會同時改掉共改對照、除錯版資料夾檢查與誠實層三處既有的範圍」。
spec 做的正是併進本體,且確實動到其中兩處:除錯版資料夾檢查(`choice.skip_dirs` 變嚴)和誠實層。誠實層是 `scripts/lumos:103814`,替沒看的檔標「test」或「main」。
這篇不在 lands_in,也不在同步清單,三個月後會讀到一條說本體沒改的 WHY。
severity: minor
blocking: 否。行為是 spec 明寫要的,缺的是記錄。

**2zh5 同步清單最後一項與這份設計無關(多列)**
引句:「(兩處;〈審計修正紀錄〉裡的歷史紀錄不改)」
file: `docs/lumos-toolchain-knowledge/Projects/選擇點與人裁依模組換指令_計劃.md:624` 和 `:710` 講的是 `kotlin.incremental=false` 每次建置要帶,跟原始碼集分類無關。這份設計不會讓它說錯話。
710 行是帶 `[when-status:…=done][by:2027-06-30]` 的 REVISIT,改動它的文字會動到一條有事件綁定的回頭條件,沒有理由。
severity: minor
blocking: 否。多做一次無害但不必要的改動。

**2zh6 總路線 d1 的轉述與位置不符,改法也沒說用什麼指令**
引句:「註明實際做成名字形狀與理由(連到這份的 PRIOR-ART)」
file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:28` d1 的 content 寫的是「跨平台模組只做到認得它的測試資料夾」,沒有「一張名單」。
file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:110` 「一張名單」出自〈待使用者裁決〉裡編排者的建議,不是 d1。
d1 是帶 `valid`、`decided` 的結構化決策。spec 只寫「註明」,沒說走 `lumos decision-add` 還是改建議段。
severity: minor
blocking: 否。

**2zh7 後一半計劃的清單漏了兩件,那兩件兩邊都沒人管**
引句:「後一半要涵蓋的列清楚(測試地圖、規則包檔案樣式、新增告警閘與風險掃描不一致的收尾、專案宣告」
file: `docs/lumos-toolchain-knowledge/Projects/Android多模組版型語料與基線_計劃.md:27` 它的撤除條件是七支判斷併成一支共用分類。
這份做完仍各自答的有:測試地圖、架構對齊與舊檔清單,以及測試防竄改、Room 守衛和選擇點算覆蓋這三支寬判法(spec 自己在版型語料那一行也這樣寫)。
總路線清單只列了測試地圖,沒列架構對齊,也沒列三支寬判法併入共用分類。S6 只單向釘「`_srcset_is_test_code` 為真的,寬判法也為真」,沒釘它們不再分歧。
這幾件沒有 REVISIT 也沒有歸屬。
severity: minor
blocking: 否。

**2zh8 REVISIT 綁的事件跟它的文字對不上**
引句:「REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-03-31] 後一半計劃(專案宣告哪些原始碼集是正式碼、哪些模組是測試專用)上線了沒」
條件綁的是總路線 done,要六批全做完才成立,不是後一半上線。後一半計劃還沒有節點,可以綁的狀態不存在。
實際只有 2027-03-31 的日期會觸發。總路線自己的 REVISIT 是 2027-03-15,兩者相差兩週。
RETIRE-IF 與〈實務隱患〉把「以 Test 結尾」要不要收成固定名單,全押在這一行。
severity: minor
blocking: 否。

**2zh9 程式註解與筆記句子的清單有漏,android-e2e-acceptance 那句「現在沒有講」也不實**
引句:「它現在沒有講預設排除範圍的句子,新增一行講新範圍與」
file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:93` 有「(一寫這個鍵預設的單元測試排除就失效)」,已經提到預設排除。
以下幾處改後會變錯,清單都沒列:
- file: `scripts/lumos:58148` `_e2e_scope_hit` 說明寫「扣預設的單元測試目錄」。
- file: `scripts/lumos:59360` `_e2e_gate_modules` 說明寫「單元測試目錄」。
- file: `scripts/lumos:49411` `_review_role_changed_files` 說明寫「剔除測試檔(_PITFALL_DIFF_TEST_PAT)」。
引句:「`_e2e_default_excluded`、`_nodehome_in_stack_test_dir`、`_nodehome_stack_test_dirs`、`_nodehome_layout`、`_choice_is_test`、`_choice_cov_test_srcset` 的說明文字。」
file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:355` 和 `:357` 是 spec 說要改的兩段。
file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:59` 寫「過濾繼承 Check H 全套(skip .md/.txt/.rst+測試檔+註解行)」,也宜補一句。
另有 `docs/lumos-toolchain-knowledge/Systems/doctor-irreversible-hint.md:63` 寫「跳測試檔(`test_|_test.|.spec.|/tests?/`)」。這串正規式早已不是實況(2026-10-15 起改共用 `_PITFALL_DIFF_TEST_PAT`)。只在後面補一句會讓過時文字繼續留著。
severity: minor
blocking: 否。

**2zh10 「規則只寫一處」與規格閘節點裡已有的三份內嵌描述衝突**
引句:「規則只寫在這一篇,下面幾篇只放連結。」
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:117` 內嵌「test、androidTest 加大寫開頭變體、小寫開頭 Test 結尾」。
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:108` 內嵌「src 底下照原始碼集名認測試資料夾」。
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:136` 描述 `choice.skip_dirs` 的「測試 source set」範圍,改後範圍變大。
spec 對規格閘只說「補一句」。這三份內嵌描述不改成連結,就會和 gradle模組認法那一篇各說各的。
severity: minor
blocking: 否。

**2zh11 〈依據來源〉有兩處引的出處沒講那件事**
引句:「疊一層的做法在 `_nodehome_is_test`(先問測試地圖再疊)與 `_choice_is_test`(先問每支檔有家再疊)已有先例」
`Systems/規格閘.md` 和 `Systems/每支檔有家.md` 都沒寫「`_choice_is_test` 先問每支檔有家再疊」。這只在程式裡(`scripts/lumos:95378`),引的出處講不出來。
引句:「理由是會誤排正式碼、而且除錯版資料夾本來就是正式碼的一種」
file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活處置提速_計劃.md:29` 的 [不選] 只寫「會誤排正式程式裡叫 debug 的套件」,沒有「除錯版資料夾本來就是正式碼的一種」這半句。
同一條決定的另一個理由是「設定讀被審分支自己的版本,分支就能排除自己的選擇點」,必須讀主線版。spec 把專案宣告推給後一半,卻沒把「宣告要讀主線版」這個前提帶過去。
severity: minor
blocking: 否。

**2zh12 〈名詞〉前段與後段重寫過的〈範圍〉不一致**
引句:「架構對齊(拿同層的既有檔當對照)、不可逆提示(健檢時提醒改動裡有刪資料這類動作)都共用它的測試判法」
改後架構對齊仍用字面樣式,不再跟風險掃描共用新判法。〈名詞〉沒跟著改。
另外〈範圍〉第 2 項只標 `[[Systems/pitfalls-code-loop]]` 一個落點。但被改的函式分屬三篇:`_impact_decision_rows`、`_stack_platform_excluded`、`_kt_sit_path_ok` 的家是棧別提問表態閘,`_scan_diff_for_irreversible_hints` 的家是 doctor-irreversible-hint。lands_in 有列,只是〈範圍〉各項的落點標記不齊。
〈為什麼〉那句「理由見〈不做〉」,〈不做〉自己又指回〈逐個呼叫點〉,兜了一圈。
severity: minor
blocking: 否。

**落點與圖譜節點逐條判**
- `Systems/gradle模組認法`:不影響既有行為。0 合約、1 支檔,新增 `_srcset_*` 擴寫負責範圍合理。這篇現在的責任寫「不負責拿模組去擋什麼」,新分類是「認」不是「擋」,不衝突。
- `Systems/pitfalls-code-loop`:不影響。0 合約,KEY 都是歷史描述。只有 355、357 兩段和 59 行的措辭要更新。
- `Systems/每支檔有家`:不影響合約,因為沒有 ★ 行。綁的三支測試我手算新規則都綠(見 2zh1)。
- `Systems/android-e2e-acceptance`:不影響。預設排除變寬只造成指紋範圍變一次,spec 已寫進〈回退〉。
- `Systems/規格閘`:不影響。`t_choice_cov_src_pkgs_edges` 綁的是同一條正規式改名,內容不變。
- `Issues/各棧測試資料夾被當成要家`:決定本體(不動測試地圖)不破壞;「從表推」那半見 2zh2。
- `Systems/doctor-irreversible-hint`:不影響。行為只變成多跳過一批測試檔。
- `Systems/棧別提問表態閘`:不影響。`_kt_sit_path_ok` 的語意不變,只換寫法,`t_kt_situation_segments` 已列要跟著改。

最嚴重 severity:minor;blocking 共 0 條。
