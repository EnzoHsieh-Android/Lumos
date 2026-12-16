severity: major

沒有附加段的圖譜節點(派工詞尾端沒有「lumos 自動附加」的固定席逐條段)。上面的參考資料只列了節點與合約,我另外核對過這份設計不碰 bound-tests-gate 的證不出擋推合約,也不碰 guard-kill 的 rc 優先序與 `--json` 純度合約。

查 (1)(證不出判定值的讀者):`scripts/lumos` 裡讀 `_run_bound_tests` 結果的只有 `_spec_gate_judge_items` 與 `_bound_tests_check` 兩處。`_spec_gate_judge_items` 的呼叫端是規格閘條款、相依回歸、推送前重跑、修正關卡第 4 項,`_bound_tests_check` 的呼叫端是 `cmd_bound_tests`、code-loop check、修正關卡第 5 項。這些設計都有點名,沒有漏掉會把帶標記的證不出當綠或放行的入口。治理帳的 `unfilterable` 事件種類只由 `_bound_tests_check` 寫,沒有別的讀者。

### F1 人裁訊息裡,空窗期提示與緊接著的修法建議互相矛盾
severity: major
blocking: 是——提示是設計唯一用來防「叫人改壞 run_cmd」的手段,在人裁這條路上被同一則訊息的下一句推翻。

- spec 位置:〈設定鍵的印法與空窗期提示〉的「做的事」與〈依據來源〉的「空窗期提示放在基準不綠那一列」。
- 問題:提示句說「不要為此改 run_cmd」。但人裁印出這句的那一行,後面立刻接 `_situation_rule_kill_advice(r0)`。對基準不綠(`abort`),這支函式固定回「篩選沒選到要改 run_cmd 或綁定名」。
- 重現:有表的專案,人裁綁表內模組的測試,基準不綠。終端先看到「…不要為此改 run_cmd」,幾十字後又看到「…要改 run_cmd 或綁定名」。使用者照後一句改 `run_cmd`,就是 r1 說明裡「會把對的指令改壞」那件事。
- spec 的 S6 只釘 `detail` 含提示句,沒有任何條款或測試覆蓋同一則訊息後面的建議,也沒說要動 `_situation_rule_kill_advice`。
- 引句:「選擇點與人裁還不會依模組換指令(用的是平台的 run_cmd),所以在這裡找不到它;不要為此改 run_cmd」
- file: `scripts/lumos:91033` 是人裁組句處,把 `detail[:300]` 與建議接在同一則訊息裡。
- file: `scripts/lumos:91056` 是 `abort` 分支的建議文字。
- 兩個呼叫端(`scripts/lumos:98638`、`scripts/lumos:98726`)的 `--point` 路徑共用同一支函式。

### F2 「另一個 Gradle 建置」的邊界會把 Gradle 根在子資料夾的專案裡所有非表內模組的同名測試丟掉
severity: minor
blocking: 否——只影響同名測試加子資料夾 Gradle 根的組合,而且「該份沒人跑」是上線前就有的狀態,不是新退步。

- spec 位置:〈共用查法〉第 8 步與〈實務隱患〉「同名測試的殘留」。
- 引句:「從檔所在的資料夾往上、到平台根為止(不含平台根),有任何一層放著 Gradle 設定檔就是」
- 問題:Gradle 專案放在平台根底下的子資料夾時(平台根是 `.`、Gradle 根在 `android/`,表的鍵寫 `android/core/money`),`android/settings.gradle` 在路徑上。
  - 這時 `android/` 底下每一支不在表裡的檔都被判成「另一個建置」而丟掉。
  - 所以 `zeroIsRejected` 同時在 `android/core/money`(表內)與 `android/feature/checkout/impl`(不在表內)時,只跑表內那一份,另一份安靜沒跑。
  - 這正是設計要消掉的「安靜漏跑」。
- spec 說丟錯「要三個條件同時成立」,而且只描述該模組自己有設定檔的情形。祖先有設定檔的情形沒寫,S2 預期值表也沒有對應列(表裡只有平台根自己放設定檔那一列)。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:15`,摘要 WHY 的[代價]明寫「放在子資料夾的 Gradle 專案的根」本來就算模組。
- file: `docs/lumos-toolchain-knowledge/Projects/多模組設定漏列模組要講_計劃.md:59`,同樣把「放 Gradle 專案的 `android`」當成正常版型。
- file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:126`,第四批要支援「Gradle 根在子資料夾」。這份的第 8 步與第四批的方向直接衝突,沒有任何一處對上。

### F3 載入警告的「只印一次」集合,會被兩處把 stderr 吞掉的載入者先用掉
severity: minor
blocking: 否——表錯誤本身仍由四條路徑的判定訊息講出來,只有「其餘指令也看得到警告」這個理由會失效。

- spec 位置:範圍 1 與〈設定與載入〉。
- 引句:「同一次執行同一句只印一次,寫法照平台根不存在的那一行警告」
- 問題:`_unseen_decl` 與 `_kill_cfg_load` 呼叫 `load_platforms` 時,把 stderr 導到 `StringIO`。
  - 新增的「已警告過」集合在那一刻就記下了,警告卻被丟掉。同一程序之後的載入不會再印。
  - `_unseen_decl` 對 `_PLATFORM_ROOT_WARNED` 有保存還原的程式,spec 說「另開一個集合」,沒說這兩處要同樣還原。
  - 推送前流程裡 `_unseen_decl` 先跑,kill-add 路徑上 `_kill_cfg_load` 先跑,警告都會被吃掉。
- file: `scripts/lumos:99158` 是 `_unseen_decl` 的保存與還原段。
- file: `scripts/lumos:29490` 是 `_kill_cfg_load` 的 stderr 導向,成功時 `buf` 內容直接丟棄。

### F4 〈同步清單〉有幾處用的原句在筆記裡找不到,或與目標筆記的負責範圍相衝
severity: minor
blocking: 否——只是接手的人找不到錨點或要自己判斷,不會讓實作做錯。

- spec 位置:〈筆記與說明同步清單〉。
- 引句:「它的負責範圍明寫不管模組該跑哪個任務,表的說明不放這裡」
- guard-kill:清單說改「指令由設定宣告」那一句,該筆記沒有這句。實際位置是摘要第 24 行 KEY 裡的「run_cmd由config宣告(…)」。
  - file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:24`
- bound-tests-gate:清單說改「去重鍵與用哪條指令真跑」,字面不存在。去重鍵在第 36 行,真跑指令在第 125 行,「沒指令」在第 45 行,共三處,清單沒點名。
  - file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:125`
- gradle模組認法:負責範圍(第 6 行)寫「不解析 settings 檔」。清單要它記「查設定檔的用法」(只查存在、不解析),沒說要把負責範圍改成「只查存在」,也沒要同步改那篇摘要 WHY 的「代價」。F2 的衝突就在這裡漏掉。
  - file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:6`
- reference.md:清單只說「講 run_cmd 宣告位置的兩處」,沒給行號或小節。我對得上的是第 530 與 623 行,接手的人要自己再找一次。
  - file: `skills/lumos-project-notes/reference.md:530`
- 漏列處:我 grep 了 `run_cmd`,沒找到其他會因此變錯的地方。`skills/lumos-project-notes/commands/06-代碼審與推送.md:21` 與 `skills/lumos-code-loop/SKILL.md:55` 寫的「Android 的 run_cmd 要是…」,在人裁不認表的前提下仍然成立,不用改。

### F5 「選擇點批次印的訊息不帶說明」不完全屬實,而且每個壞法各叫一次 `cmd_guard_kill`
severity: minor
blocking: 否——洩漏只在失敗摘錄為空時出現,多建索引相對於同一次呼叫裡量基準的成本可忽略。

- spec 位置:〈設定鍵的印法與空窗期提示〉,空窗期提示的最後兩項。
- 引句:「所以一次呼叫最多建一次索引,而且只在真的出現基準不綠時才建」
- 說明洩漏:選擇點判定函式在全部測試基準不綠時,取 `fail_excerpt`,摘錄為空才退回用整列的 `detail`。
  - 退回後的內容會進「跑不出結果:…」那句,印出並寫進治理帳。基準逾時又沒輸出時,提示句就會跑進選擇點帳的原因欄。
  - 這是 spec 說「不動」的那一半。提示句本身不含冒號,所以「基準不綠沒跑」這個前段鍵不受影響。
  - file: `scripts/lumos:93698` 與 `scripts/lumos:93719`。
- 呼叫次數:選擇點對每個壞法各叫一次 `cmd_guard_kill`(`scripts/lumos:95008`,感染觀測另叫 `scripts/lumos:95114`),人裁叫一次。
  - 表內模組的測試基準全紅時,一次批次會建「壞法數」份索引,不是「一份」。
  - 每份都要走一遍平台根並讀檔,但每次呼叫本來就先花一次 Gradle 基準。
  - 索引快取是「每次呼叫一份」,spec 該寫成「每次呼叫」,而不是暗示整批最多建一次。
- 靠字面比對說明的讀者:沒有。`baseline 非綠` 只出現在 `scripts/lumos:31814` 與 `scripts/lumos:33873` 兩處寫入點,沒有讀者。殺傷力帳本不寫 `detail`,「帳本本來就不記這一格」屬實。

查 (3)、(5) 沒發現會擋的問題:
- 新名字(`derived`、`module_cmds`、`module_cmds_error`、`base_platform`、`_MODULE_CMDS_TAG`、`_GRADLE_SETTINGS_NAMES`、`_platform_module_entry`、`_platform_cmd_key`、`_module_cmd_targets`、`_test_cmds`、`_gradle_build_dirs_fs`)都不撞名。
- `module` 欄在殺傷力列與帳本沒有現成用法。
- `_gradle_module_candidate` 只有 `scripts/lumos:91510` 一個呼叫端。
- REVISIT 兩行的 `[when-file:…][by:…]` 與 `[when-status:…][by:…]` 寫法,對得上 `scripts/lumos:70441` 與 `scripts/lumos:59726` 的解析與提示。後半計劃檔名是 spec 自己訂的,總路線沒有點名,到期沒出現的出口 spec 已寫。

最嚴重等級:major,blocking 共 1 條(F1)。
