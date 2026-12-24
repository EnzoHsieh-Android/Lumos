severity: minor

架構對齊-sonnet 的結果:沒有發現引入第二種做法或跨層直呼,只有兩條 minor。行號以 `/Users/enzo/harness/lumos-ios-l7` 的 `scripts/lumos` 為準。全程只讀程式與筆記,沒做實驗,沒改任何檔。

## 四問

**① 分層與依賴方向:一致。**
1. 轉接指令放在 `cmd_xcodebuild_sarif` 旁、只叫 Xcode、不載圖譜,跟既有轉接同形。對照 file: `scripts/lumos:89879`。
2. 依賴方向是各道檢查只讀轉接指令的結束碼與輸出,轉接指令不回呼任何閘。叫 Xcode 沿用 `_git_foreign_env`,對照 file: `scripts/lumos:89841`。
3. 合約測試閘不走判定表,理由成立。閘對非 C# 一律是結束碼非 0 就判紅,結束碼 0 再查有沒有跑過的證據,對照 file: `scripts/lumos:99466` 起的 `_run_bound_tests`。轉接指令已把停用、沒對到折成非 0,閘不需要再讀結果檔。C# 那條由閘建結果夾再讀,位置在同一支的 `_one` 與 `_judge`。

**② 命名與錯誤處理:大致一致。**
1. `擋下:` 加回 2,同 `cmd_xcodebuild_sarif`。
2. 暫存開頭 `lumos-xctest-` 加 `_isolated_worktree_sweep`,同 `lumos-bttrx-`。對照 file: `scripts/lumos:35599`、`scripts/lumos:98784`。
3. 環境表只收「找不到 Xcode」,跟表內現有的「沒接裝置」同類。對照 file: `scripts/lumos:98777`。
4. `_run_no_result` 加一支、其餘沒跑成改判弱證據,走的是既有路。對照 file: `scripts/lumos:98986` 與 `_spec_gate_judge_items`。
5. 殺傷力那條的 `error` 與 `_choice_cs_judge`「沒有結果」的判定詞相同。對照 file: `scripts/lumos:36172`。缺口見 F1、F2。

**③ 有沒有第二種做法:沒有。**
1. `{LUMOS}` 共用整專案命令那一行並抽成函式。對照 file: `scripts/lumos:59804`。
2. 名稱跳脫重用 `_name_filter_escape`。
3. 既有機制 `name_filter` 是掛在語言設定上的。`swift-xctest` 同一個設定底下有兩種跑法:`swift test` 要正規式,轉接指令要逐字。在語言表加 `name_filter` 分不出來,還會連帶啟動撞名掃描與標題解殼。
4. 所以在 `_run_cmd_expand` 看指令內容是合理的。指令內容改變行為在專案裡有先例,例如 `_choice_merge_shape`(file: `scripts/lumos:36973`)。合併指令只給 Gradle,不會漏掉這條跳脫。
5. 同名全部通過才算,沿用 `_choice_cs_no_result`。

**④ 落點:對。**
1. `pitfalls-lint-adapter` 的職責是新增告警閘的檢查工具。
2. `bound-tests-gate` 不負責各閘判定。
3. `test-profile-multiplatform` 明寫不負責跑與判定。
4. 現有的 `測試執行器` 只管 `scripts/test_lumos.py`。
5. 因此開新筆記 `Systems/xcodebuild-test轉接指令` 合適,其餘幾篇 `lands_in` 也各自對得上。
6. 上一輪 a1 到 a4 四條架構發現,在 r2 的文字裡都已處理。

## F1 沒跑成的固定開頭有兩個讀者,沒指定共用一支
severity: minor
blocking: 否。照字面做行為正確,是日後兩處走樣的風險。

引句:「行首有固定開頭就是「沒有測試結果」」
引句:「套上壞法那一次,輸出行首有固定開頭就記」

1. 同一個記號有三處要用:轉接指令印出、`_run_no_result` 讀、`cmd_guard_kill` 讀。計劃沒說要抽成一個常數和一支判斷函式。
2. 專案既有做法是記號先定成常數,例如 `_RUN_NO_RESULT_TAG`、`_BOUND_CS_TAG`。file: `scripts/lumos:98984`
3. `cmd_guard_kill` 目前完全不叫 `_run_no_result`,所以新分支很容易自己另寫一段比對。file: `scripts/lumos:36718`
4. 失敗情境:之後改了開頭字樣或比對規則、只改一處。規格閘照樣判證不出,殺傷力驗證卻落回 `_kill_attribute`,跳過的測試又被記成抓到了。
5. 改法:寫明一個常數加一支 `_xct_not_run_line(tail)`,兩個讀者都叫它。

## F2 `{LUMOS}` 包了引號時,整專案命令會機械擋下,測試指令只寫在文件
severity: minor
blocking: 否。要使用者違反文件寫法才會發生,預設指令不帶引號。

引句:「寫在引號裡會壞,說明文件寫明不要包引號(整專案命令那邊也是這樣要求)」

1. 整專案命令那邊不只是文件要求。`_lintproject_cmd_issues` 會偵測 `{LUMOS}` 被單獨包引號,並報出問題。file: `scripts/lumos:58887`
2. 同一個佔位符搬到 `run_cmd`,計劃沒帶這道偵測,錯誤處理跟既有的不一致。
3. 失敗情境:設定寫成 `'{LUMOS}' xcodebuild-test …`,換出來的指令跑不起來。
4. 這時沒有固定開頭,`swift-xctest` 也沒有其他「沒有結果」的判法,所以規格閘把它當新行為的紅。這跟〈回退〉節描述舊版不認 `{LUMOS}` 時的後果相同。
5. 改法:`_run_cmd_expand` 或健檢沿用同一個偵測條件報出來;或在計劃〈不做〉寫明不偵測與理由。

總結:最嚴重是 minor,共 2 條,blocking 0 條。
