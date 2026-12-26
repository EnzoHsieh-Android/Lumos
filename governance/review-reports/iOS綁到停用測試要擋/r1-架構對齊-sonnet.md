severity: major

**1. 分層與依賴方向:對齊**
- 新函式放在 `_ran_evidence_check` 旁,由 `_run_bound_tests` 裡的逐項判定呼叫,只處理輸出字串。C# 也是在同一處分流到 `_bound_cs_judge`(`scripts/lumos:102591` 一帶)。
- Swift 專屬判斷回「空字串或原因」,跟 `_xct_not_run_line` 同形(`scripts/lumos:101728`)。
- 取函式名沿用 `_xct_method`(`scripts/lumos:92672`),沒有另寫一套。
- 逐支結果行的解析,我搜 `Test Case` 與 `Test case` 沒有找到既有實作。Gradle 那邊也是自己讀逐支行(`_gradle_has_result_line`,`scripts/lumos:101980` 一帶)。

**2. 命名與錯誤處理:大致對齊,合約測試閘那一側不對齊(見下)**
- 用固定開頭標記讓 `_spec_gate_verdict` 原樣回說明,跟「撞名:」「結果檔:」「模組指令表:」一致(`scripts/lumos:18896`、`101746`、`102285`)。
- 推送前規格閘對「結果檔:」類照樣記漏網,只有模組指令表例外(`scripts/lumos:19905`),新標記不特別處理,一致。
- 判定字典多帶布林欄有先例:`non_cs_unproven`(`scripts/lumos:102994`)。
- 截斷時換一條保留樣式也有先例:`_CHOICE_COMPILE_KEEP_RE`、`_SW_COMPILE_KEEP_RE`(`scripts/lumos:37905`、`108948`)。合約測試閘本來就依 profile 挑樣式(`scripts/lumos:102505`)。
- 原因先講修法、外來文字消毒,跟 `_bound_cs_judge` 一致。

**3. 第二種做法:不對齊 1 條**

合約測試閘要分辨「這是哪一種證不出」,既有做法是原因碼旁路,不是看說明開頭:
- `_run_bound_tests` 把碼填進 `reasons`。模組指令表這種跟 C# 無關的類別也走這條,碼是 `module-cmds`(`scripts/lumos:102479`)。
- `_bound_tests_check` 拿到後第一步就分流成 `_mc_why` 與 `_cs_why`(`scripts/lumos:102906-102911`)。
- 組訊息、算 `non_cs`、回傳欄位、換標題,都從分流後的集合出發(`scripts/lumos:102955-102994`、`103243`)。

計劃改成在合約測試閘用字首比對,排除旁路的理由也不成立。旁路進 C# 帳欄位之前本來就會分流,那段註解還寫明新增的讀者一律讀分流之後的兩本。照計劃做,同一個函式裡會有兩套分類證不出種類的方法。

建議:加一個 Swift 的原因碼進 `reasons`,跟 `module-cmds` 一起在同一段分流出去,標題用的欄位從分出來的集合算。規格閘那側維持字首標記。

severity: major
blocking: 是
引句:「都只看說明的開頭,不進 C# 的原因碼旁路:那本會寫進治理帳的 C# 欄位。」
佐證 file: `scripts/lumos:102906`

⚠ 交編排者(不計入條數):換標題的條件,計劃寫「混著別種時標題照舊」,也就是全部都是這一種才換。模組指令表那條是只要有一支就換(`scripts/lumos:103243`)。另外推送前的 `_cl_say_bound`(`scripts/lumos:117932`)現在對模組指令表沒有換標題,鄰居兩個印訊息的地方本身就不一致,我判不準該跟哪邊。

**4. 落點:對齊**
- `Systems/bound-tests-gate` 的負責範圍含合約測試閘,要改寫的那條 RULE 與 WHY 也在這篇。
- `Systems/規格閘` 的負責範圍含「綁的測試真跑」,`_spec_gate_verdict` 的改動歸它。
- 同類的前例 `Projects/iOS跑過才算跑過_計劃` 與 `Projects/CSharp綁定測試讀結果檔_計劃`,`lands_in` 都含 bound-tests-gate,後者也含規格閘。不需要另開一篇。
- `Systems/xcodebuild-test轉接指令` 只改一句說明,列在範圍第 4 項即可,不必進 `lands_in`。

我只讀了程式與筆記,沒跑任何測試或實驗,沒改 repo,也沒建立臨時目錄,所以沒有東西要刪。

不對齊共 1 條,其中 major 1 條
