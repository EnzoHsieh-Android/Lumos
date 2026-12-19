severity: minor

我先 diff 兩份快照,再逐條對照 `scripts/lumos` 的實際程式。讀過並驗證的函式有 `_init_config_skeleton`、`_init_run_cmd`、`_init_android_probe`、`load_platforms`、`_module_cmds_check`、`_module_cmds_key_issue`、`_e2e_relpath_err`、`_gradle_has_build`、`_gradle_has_settings`、`_android_build_texts`、`_gradle_blocked_tasks`、`_situation_rule_android_cmd_problem`、`_stack_scan_skip`、`_init_cs_note`、`warn_soft`,以及 S22 與 S8 之間的段落位置。

預期值表的 S1、S2、S3、S4、S5 各列,我用規則逐列推算過,沒有找到推算結果跟表上不同的列。

我另外確認了幾件事:
- `load_platforms` 在 `run_cmd` 為 123、`["YOUR_MODULE"]` 或沒寫時都不丟例外。
- `root: 5` 丟 `TypeError`。
- 缺 `default_platform` 且有兩個平台時丟 `ValueError`。
- `_kill_esc` 與 `_esc_clean` 能處理含壞位元組(代理字元)的名字。
- S23 排在 `[S]` 到 `[E1]` 的窗口之外,不會動到 `t_doctor_soft_sections_truncate_by_default`。
- 既有 `t_init_android_run_cmd` 的夾具沒有 `settings.gradle`,新規則不會讓它翻紅。
- 實驗專案現況跟 S10 的前提一致:四個模組、巢狀的 `build-logic`、`:legacy-pay` 指到 `payments/legacy-pay-impl`、沒有 `.java` 檔。

下面是剩下的發現,都不是 blocking。

### c1 健檢 c 沒說 run_cmd 缺席時要不要跳過,規則字面與預期值表會打架
severity: minor
blocking: 否
引句:「`run_cmd` 沒寫或不是字串(載入時不驗它的型別,只掃測試、不跑測試的平台可以不寫)時當成沒有指令,a 的前半與 b 都不判。」
問題:這句只排除 a 的前半與 b,沒排除 c。照字面實作,一個沒寫 `run_cmd`、只掃測試的 Kotlin 平台,只要平台根是 Android 而且有兩個以上有 `src/test` 的模組,就會印 c 那行。c 的建議是「每個模組各寫一列」,但 `_module_cmds_check` 在表存在而 `run_cmd` 不是非空字串時,會回「要跟 run_cmd 一起寫」的錯。使用者照 c 的建議做,下一次健檢就變成「表有錯」。預期值表 S5「Kotlin 平台沒寫 run_cmd」那列寫的是空清單。夾具如果只是最小專案,兩邊不衝突;夾具如果有多個有單元測試的模組,規則字面就跟那一列不一致。
證據:`scripts/lumos` 的 `_module_cmds_check` 在 `not isinstance(run_cmd, str) or not run_cmd.strip()` 時回「要跟 run_cmd 一起寫」。實測 `load_platforms` 對 `run_cmd=None` 與 `123` 都回傳 `run_cmd` 原值、沒有 `module_cmds_error`。
建議:在 c 的前提加一句「`run_cmd` 是非空字串」,並在 S5 該列的夾具註明專案裡有幾個有測試資料夾的模組。

### c2 設定檔 JSON 壞掉時,健檢會印「不適用」,違反計劃自己的原則
severity: minor
blocking: 否
引句:「設定讀不了的時候分不出專案有沒有 Kotlin、Java 平台,所以這一行不分技術棧都印(印綠勾或「不適用」都等於替一份沒讀到的設定報平安)。」
問題:計劃只處理 `load_platforms` 丟 `ValueError` 或 `TypeError` 的情形。`.lumos/config.json` 根本不是合法 JSON 時,`load_platforms` 在內部吞掉錯誤、只印 stderr 警告,然後回傳 csharp 預設。這時 S23 會走「專案沒有 kotlin-junit、java-junit 平台」的分支,印「不適用(沒有宣告 Kotlin、Java 的測試平台)」。對一個壞掉設定的 Kotlin 專案,這正是計劃說要避免的「替沒讀到的設定報平安」。S3 的 `_config_left_blank` 會另外報解析失敗,所以不是完全沉默。
證據:我寫入 `{bad` 後呼叫 `load_platforms`,stderr 印出「提醒:.lumos/config.json 讀不了…先用預設的單一設定跑」,`platforms` 只有 `csharp-xunit`。
建議:S23 在呼叫 `load_platforms` 之前,自己判 `.lumos/config.json` 存在但 `json.loads` 失敗,這時印「設定讀不了(JSONDecodeError),這段沒查」。或者在「不適用」的文字裡註明「設定檔解析失敗時見 S3」。

### c3 「往下找到 N 個 Gradle 專案」的 N 沒說明是否含過不了相對路徑規則的候選
severity: minor
blocking: 否
引句:「否則(零個,或兩個以上)→ `"."`。兩個以上時:說明欄多接一句(新常數 `_ANDROID_ROOTS_NOTE`)」
問題:選平台根時先濾掉過不了 `_e2e_relpath_err` 或不能編成 UTF-8 的候選,過得了的正好一個才採用。但「兩個以上」「N」「候選」是指濾前的 `tops` 還是濾後的清單,規則沒寫。照字面實作有三種不同結果:
- `tops = [a, we*ird]` 且 `a` 通過時,選 `a`,這列已有。
- `tops = [we*ird, a:b]`:濾後 `we*ird` 被擋、`a:b` 因為冒號不是路徑規則擋的字元所以通過,結果是選 `a:b`。但 `a:b` 這個名字在檔案系統上是可能的,選它也沒有後續的合法性檢查。
- 濾後零個但濾前兩個以上:是否印那句提示不明。
證據:`_e2e_relpath_err("a:b","x")` 回 `None`(冒號不擋),`_e2e_relpath_err("we*ird","x")` 回錯誤。
建議:寫明 N 與候選用濾前的 `tops`(使用者要看到全部),「正好一個」的判斷才用濾後的。

### c4 骨架清單先截斷、後過濾,「只列了前 200 個」的字面可能不準
severity: minor
blocking: 否
引句:「清單被截斷時開頭那半句改成「這個專案的模組資料夾超過 200 個,只列了前 200 個在 `_module_cmds_骨架`」」
問題:`_gradle_layout_fs` 先照字串排序取前 200 個,骨架再用 `_module_cmds_key_issue` 過濾。如果前 200 個裡有被濾掉的名字,實際列出的少於 200 個,說明卻寫「只列了前 200 個」,N 也不是 200。M 那句有補一句,但這半句本身會不準。預期值表 S2 第 7 列(201 個)沒有壞名字,測不到這種情形。
證據:規則文字的順序是「列模組取前 `max_modules`」再「過濾、記 M」。
建議:把半句改成「超過 200 個,只看了前 200 個,列出其中 N 個」,或讓 `_gradle_layout_fs` 的截斷改在過濾之後。

共 4 條、blocking 0 條
