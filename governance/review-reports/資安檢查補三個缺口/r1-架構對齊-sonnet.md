severity: major

**第 1 問:分層與依賴方向。大致對齊。**
- `security_gap` 放進 `_pitfall_diff_collect` 的回傳新鍵,`code-loop check` 再從子程序的 JSON 讀,這跟現有做法一樣(`scripts/lumos:113314` `_codeloop_pitfalls_tier`)。
- 「提醒:」開頭讓推送前掛鉤轉印,跟 `_cl_say_lint_quiet`(`scripts/lumos:114536`)和 `scripts/hooks/pre-push:36` 一樣。
- `--json` 沒事就不帶鍵,跟 `_pitfalls_frontend_json` 一樣。
- 沒有看到跨層直呼。問題出在判定邏輯另寫,見第 3 問。

**第 2 問:命名與錯誤處理。對齊,沒有要列的條目。**
- 讀不到就不印、不擋,跟只提醒類的既有做法一致。
- C# 規則的命名 `cs-auth-*`、SGC 代號和停放級放法,跟 `rules-unwired/` 的鄰居一致。
- Android 新增的 ARCH、D 列接在既有編號後面。

**第 3 問:第二種做法。有兩處 major、一處 minor。**

### F1 測試檔判定另寫了一份「Test、Tests 結尾」
severity: major
blocking: 是。判準:鄰居已有同功能卻另寫一份。
引句:「測試檔不看:`_scan_test_path`(帶專案宣告的原始碼集)判是的,加上資料夾名或檔名主幹以 Test、Tests 結尾的」

- 用 `_scan_test_path` 當底是對的,它的說明寫明只影響提示的呼叫點問它(`scripts/lumos:52292`)。
- 但補的那半段,C# 已有現成判法 `_cs_choice_test_name`(`scripts/lumos:105843`)。它把路徑每段按 `.` 切開,認以 Test、Tests 結尾的分段,也認 `TestUtilities` 這類輔助專案名。
- 設計只提到 `_scan_test_path` 認不得,沒提這一支。照字面實作會多一份規則,而且兩份對 `MyApp.TestUtilities/` 的答案不同。
- 改法:寫成「`_scan_test_path` 或(`.cs` 檔時)`_cs_choice_test_name`」。其他語言若也要放寬,說明為什麼,並抽成共用的一支。

### F2 計劃側的付款、對外通知另立詞表與剝除規則
severity: major
blocking: 是。判準:引入第二種做法。
引句:「金流、付款、退款、扣款、payment、refund 合計出現三次以上」

- 專案已有 `PITFALL_CLASSES` 的 `payment` 與 `external-send` 兩類(`scripts/lumos:50537`)。`pitfalls <計劃>` 和規格閘的判門共用這張表,掃描只有 `_door_keyword_hits`(`scripts/lumos:16507`)一份,端到端情境和選擇點排序也用它。
- 設計另列一份詞表,內容跟既有的不一樣:多了「付款」「推播」「寄信」,少了 `stripe`、`billing`、「寄送」,也沒有 `_PITFALL_PAYMENT_WHEN` 的例外。
- 剝除規則也是新的組合,跟 `_pitfall_strip_spec`(`scripts/lumos:89387`)和判門用的已排除行規則都不同。
- 結果是同一支 `pitfalls <計劃>`,上半段判命中金流,下半段資安提醒可能說沒碰到。
- 改法:沿用這兩類詞表與既有的剝除函式,「三次以上」只當計數門檻。若實測證明既有詞太吵而非另立不可,要在計劃裡寫明否決沿用的理由。

### F3 「有沒有登記」只指到解析器,沒指到既有判定
severity: minor
blocking: 否。判準:解析器沿用了,只是沒寫明沿用哪支判定,屬於一致性問題。
引句:「怎樣算有登記:用 `_secinv_blocks` 認區塊」

- 指定版本的「有沒有登記痕跡」已經是 `_secev_grep_trace`(`scripts/lumos:13826`),做法是 git grep 加 `_secinv_blocks`,區塊寫壞也算。主線側另有 `_secev_main_side_trace`(`:13418`)。
- 計劃應寫明呼叫這兩支。否則容易另寫一份,讓 `pitfalls` 說沒登記、證據閘說有登記。
- 計劃側那條也要注意:`_spec_gate_security_line`(`:19075`)現在用字串包含判連結節點,並自己解析 `lands_in`、`related`。新的一行應和它共用連結解析。兩行對「有登記」的定義不同這點,要在計劃裡講明。

**第 4 問:落點。kotlin、csharp 兩篇合理,安全證據閘那篇只對一半。**

### F4 風險掃描裡的提醒全掛在「安全證據閘」
severity: minor
blocking: 否。判準:落點問題,不引入第二種做法,也沒有跨層。
引句:「只提醒、不擋。[[Systems/安全證據閘]]」

- 這篇的負責範圍明寫不管「代碼審留痕與風險分級(pitfalls-code-loop)」,見 `docs/lumos-toolchain-knowledge/Systems/安全證據閘.md:6`。
- 範圍 1 的主體是 `_pitfall_diff_collect` 的敏感寫法表、`pitfalls` 的四個出口和規格閘那一行。
- `security evidence` 的說明行和「沒登記」判定留在安全證據閘沒問題。掃描與輸出那部分應把 `Systems/pitfalls-code-loop` 加進 `lands_in`。
- 那篇已經很大。若不想再加,可以為「沒登記提醒」另開一篇小的 Systems 節點。
- `Systems/kotlin規則包` 的職責含 `checks-catalog.md`,`Systems/csharp規則包` 含 C# 規則與型錄,兩篇都是對的家。

本次只讀了凍結審材和程式碼,沒有建臨時目錄,沒有東西要刪。

不對齊共 4 條,其中 major 2 條
