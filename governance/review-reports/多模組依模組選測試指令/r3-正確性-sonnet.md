severity: major

沒有附加段的固定席以外,附加的固定席節點逐條判:
- `bound-tests-gate`(證不出跑過 → 擋、沒綁或沒指令 → 不擋):不影響。表有錯判「證不出」,照既有規則高風險擋、低風險提醒。
- `guard-kill` 的 rc 優先序:不影響。新增的兩種錯誤列走 `error`,有 survived 時仍是 rc1,否則 rc2。
- `guard-kill --json` 純度:不影響。載入警告走標準錯誤。
- `lumos-cli-lifecycle`:不影響。

## F1
severity: major
blocking: 是
判準:平台根在 Gradle 根之上時,照字面實作會讓非表內模組的同名測試安靜不跑。這正是設計自稱要避免的「少跑一條就是有一份沒人守」,而〈共用查法〉第 8 步與「丟錯的後果」把觸發條件講得太窄。

spec 段落:〈共用查法〉第 8 步,以及接在後面的「丟錯的後果」。

引句:「從檔所在的資料夾往上、到平台根為止(不含平台根),有任何一層放著 Gradle 設定檔就是」

引句:「一個不在表裡、自己有設定檔、卻真的屬於這個建置的模組」

重現:
1. 設定:平台 `root` 用預設的 `.`,Gradle 專案在子資料夾 `android/`,`android/settings.gradle.kts` 存在。run_cmd 帶 `-p android`。表是 `{"android/core/money": "…:core:money:test --tests '*{method}'"}`。
2. 測試 `zeroIsRejected` 同時在 `android/core/money`(在表裡)和 `android/feature/checkout/impl`(不在表裡,但真的屬於這個 Gradle 建置)。
3. 照第 8 步:`feature/checkout/impl` 不在表裡,往上到平台根(不含)的各層是 `android/feature/checkout`、`android/feature`、`android`,而 `android/settings.gradle.kts` 在其中。判成「另一個 Gradle 建置」,丟掉。
4. 結果:`zeroIsRejected` 只剩 `core/money` 一項。合約測試閘只跑 money 那條,`feature/checkout/impl` 那份沒跑、也沒提醒。殺傷力驗證同理,不會觸發「同名多模組拒跑」,而是安靜分到 `core/money`。

為什麼說條件講窄了:
- spec 把觸發描述成「自己有設定檔」,並說「三個條件」。照程式邏輯,任何一層祖先(只要不是平台根)有設定檔就丟。這個佈局下,每一個沒列進表的模組都符合。
- 「平台根在 Gradle 根之上」不是我編的邊角,程式碼本來就支援:`_gradle_task_list` 讀 `-p/--project-dir`,`_situation_rule_android_cmd_problem` 也有「平台根(或那一段 -p 指的專案目錄)」的處理。
- 〈預期值表〉只有「平台根自己放設定檔」(第 260 列)和「`sample` 自己有設定檔」兩種輸入,沒有祖先層有設定檔的列,也沒有〈實務隱患〉對應條目。
- 設定檔位置在平台根之上時,不能把「有設定檔」當成「是另一個建置」的證據。

佐證:
- file: `scripts/lumos:91505` 的 `_gradle_task_list(cmd)` 讀取 `-p` 專案目錄,可知平台根不等於 Gradle 根是被支援的設定。
- file: `scripts/lumos:91474` 的 `_gradle_module_candidate` 與 `_gradle_dir_prefixes` 的前綴不含平台根,第 8 步沿用同一組前綴,所以平台根與 Gradle 根之間的資料夾都會被查設定檔。

## F2
severity: minor
blocking: 否
判準:空窗期提示在人裁輸出裡會跟緊接著印的建議互相矛盾,動機(別讓人把對的 run_cmd 改壞)沒有達成。判定與帳本不受影響。

spec 段落:〈設定鍵的印法與空窗期提示〉的「做的事」與「看得到這一句的地方」。

引句:「所以在這裡找不到它;不要為此改 run_cmd」

問題:
- spec 說人裁會印「殺傷力判定是 基準不綠——<說明的前 300 字>」,提示因此帶得出來。
- 但 `_situation_rule_say` 在說明之後還接著 `_situation_rule_kill_advice(r0)`。基準不綠的 verdict 是 `abort`,會走到那支函式的 abort 分支,講的是「篩選沒選到要改 run_cmd 或綁定名」。
- 同一則訊息先說「不要為此改 run_cmd」,最後一句又叫人改 run_cmd。
- 依據來源與 r1 的理由都是「既有訊息會叫人去改 `run_cmd`」,這個既有訊息指的正是這句建議。spec 全文沒有提到這支函式。

佐證:
- file: `scripts/lumos:91052-91056` 的 `_situation_rule_kill_advice` 在 `abort` 分支寫著「篩選沒選到要改 run_cmd 或綁定名」。
- file: `scripts/lumos:91032-91036` 的 `_situation_rule_say(...)` 把 `detail[:300]` 和該建議串在同一則輸出。

其餘火力點的結論,逐項各一句:
- (1) 證不出標記的傳遞:對照 `_spec_gate_verdict` 第 17227 行、`_spec_gate_judge_items`、`_spec_gate_push_one` 第 18483 行、`_redbase_row_reason` 第 16478 行、`cmd_loop_fix_check` 第 26377-26385 行、`_bound_tests_check` 第 88137-88168 行,照設計逐處推過,沒有當成綠、紅或沒指令的路徑。
- (3) 殺傷力帳本與分組:`marks` 與迴圈後蓋章、`_kill_log_rows` 加欄、同平台根只查一次未提交變更,都推不出遺漏。兩種錯誤列用 `setdefault` 蓋 `head_sha`,會是空字串,跟既有「平台不在設定裡」一致。
- (5) 〈預期值表〉73 列我逐列對過做法,答案都對得上。唯一缺的是 F1 那種祖先層有設定檔的輸入。
- (6) 前後矛盾:除了已知殘留(「四處」、問版控的歷史說法),沒有新的會造成錯誤實作的矛盾。

最嚴重等級:major,blocking 共 1 條。
