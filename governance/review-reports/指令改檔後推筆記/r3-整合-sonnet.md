severity: major

### F1 放不下、留到下一條的檔,會被查詢時寫下的冷卻與決策列標記吃掉
severity: major
blocking: 是 — 照字面做,家筆記和決策列會默默不見,違反 Q1
引句:「放不下的那幾支留在待推、不算試過」
佐證:
- file: `scripts/hooks/claude/impact-hook.py` 的 `_impact_for_file`:查詢前就用 `_ttl_mark` 寫冷卻標記,只有結果是空的才撤;`_rows_to_voice` 在挑到決策列時就記「已推過」。兩件事都早於組整段訊息、算字數。
- 暫存目錄實跑:假 lumos 在 `--incidents-only` 時回空,同一支 `.kt` 連叫兩次 `_impact_for_file`。第一次回「★家★ Systems/x」加決策列 D-1,第二次回 `None`。
- 〈借用推筆記那支〉只寫要加「重試不受冷卻擋」,而放不下的那幾支是「不算試過」。
- `_query_files` 回的 `chunks` 與 `fails` 都不帶檔名,表裡也沒列「逐檔回傳成敗」。

情境:Codex 上限 2,000 字,一條指令改 5 支有家筆記的檔。
1. 5 支一起查,全部寫下冷卻標記。
2. 只放得下 1 支,另 4 支留在待推。
3. 下一條重查時,它們試過次數是 0,不算重試,所以只比事故,結果是空的。
4. 依「查詢成功就劃掉,不管有沒有字可印」,4 支被劃掉,筆記從沒進過對話。

反過來,如果實作者把「從待推拿出來的」一律當重試,冷卻就整個失效,因為所有變動都先進待推,違反 Q2。

建議:
- 查詢函式逐檔回傳(檔名、成敗、文字、冷卻憑證、挑中的決策列)。
- 冷卻與決策列標記只對真的印出去的檔保留;放不下的當場用憑證撤掉。
- 借用表補上這兩項。
- S17 加一題:第二條收到的必須含那幾支的家筆記名與決策列。

### F2 生效檢查找的事件名,跟設計要記的名字對不上
severity: major
blocking: 是 — 兩列裡的 Claude 那列永遠顯示過期,掛鉤好壞看不出來
引句:「有推或出錯才用自己的名字 `command-notes-hook` 記一筆」
佐證:
- file: `scripts/lumos` 的 `enforcement_status`:呼叫 `_hook_recent_ok(root, layer, …)`,拿列名去比事件。
- file: `scripts/lumos` 的 `_hook_recent_ok`:`if e.get("hook") != hook_name or e.get("kind") != "ok": continue`。
- 繞閘問人那支記的名字是 `pretooluse-bypass-ask-hook`,跟它的列名一字不差。

情境:掛鉤每天都在推,事件帳記的是 `command-notes-hook`。`posttooluse-command-notes-hook` 這一列找不到任何同名事件,永遠是「近 7 天沒有成功跑完的紀錄」。設計又寫「過期不等於壞掉」,所以沒人會查。Codex 那列本來就不看事件,不受影響。

建議:事件名直接用 `posttooluse-command-notes-hook`。考題要拿掛鉤實際寫出的事件餵 `enforcement_status`,要求那一列是 `active`。

### F3 會跟著紅的既有守衛,清單漏了兩類
severity: minor
blocking: 否
引句:「會跟著紅的既有守衛,同一個提交一起改」
佐證:我在暫存目錄的副本上照設計加「檔不在就不註冊」,用 `-k` 逐支跑,下列考題轉紅:

| 考題 | 結果 |
|---|---|
| `t_hook_cmd_uses_running_python` | 3 條斷言紅 |
| `t_codex_entries_skip_deploy_verify` | 1 條紅 |
| `t_codex_merge_target` | 找不到 `hooks.json`,丟例外 |
| `t_codex_r1_fixes` | `CODEX_HOME` 那兩條紅 |
| `t_bypass_ask_registered` | 找不到 `settings.json`,丟例外 |
| `t_doctor_flags_stale_hook_python` | 第 ⑩ 條紅,因為 `seen=[]` |

- 原因是這些考題都在空的暫存家目錄直接跑合併腳本。前兩支我確認過沒改時全綠,其餘沒跑基準。
- 同一情況下,合併腳本連 `settings.json` 都不建,卻印「已經是最新狀態」。
- 另一類是讀碼判定,沒實跑:`t_code_exts_lists_agree` 用正規式從 `impact-hook.py` 抓 `CODE_EXTS = {…}`,並直接叫 `_shebang_is_code`。「是不是程式檔」搬成共用後,`CODE_EXTS` 若跟著搬走,這題會紅。

建議:
- 兩類都列進清單。考題要先把掛鉤檔放進暫存家目錄,斷言不要放寬。
- 寫明有跳過時不准印「已是最新」。
- `CODE_EXTS` 與 shebang 判斷是搬還是複本,講定一種。

### F4 合併腳本怎麼回報「有沒有增改」沒講,用離開碼會弄壞舊版更新
severity: minor
blocking: 否
引句:「Codex 會要求重新信任一次掛鉤。合併設定的那支腳本回報」
佐證:file: `scripts/lumos` 的 `_sync_global_hooks`:`r = subprocess.run(args)`,不擷取輸出;`if r.returncode != 0: return "merge-failed"`。
情境:實作者用離開碼 3 表示「有增改」。舊版更新程式(舊的 `lumos` 配新的合併腳本,正是本設計在防的組合)會印「設定檔損毀、註冊沒更新」。
建議:寫明離開碼維持只有 0 與 1,增改與否用標準輸出的固定一行(或狀態檔)帶回。

### F5 載入另一支掛鉤,跟既有的否決理由相衝,時間上限參數也沒列
severity: minor
blocking: 否
引句:「真的有檔變了才載入它」
佐證:
- file: `docs/lumos-toolchain-knowledge/Systems/graph-sync-coverage.md:24`:`[不選:新鉤子用 importlib 載這支(會帶起它的模組層狀態)]`。`_hookshared.py` 的檔頭說明寫同一件事。
- file: `scripts/hooks/claude/impact-hook.py` 的 `_query_files`:20 秒預算(`APPLY_PATCH_BUDGET_SEC`)寫死,並從自己的 `t0` 起算。借用表沒列「截止時間」參數。

情境:找變動花掉 5 秒後,照原樣借用的查詢仍給自己約 21 秒。加上啟動時間,離外層 30 秒砍掉只剩很少。
建議:借用表加「截止時間由呼叫端給」。在 [[Systems/hook信任邊界]] 記一筆,說明為什麼這次可以載另一支掛鉤。

### F6 子代理用編輯工具改檔時,冷卻用誰的標記沒講定
severity: minor
blocking: 否
引句:「子代理自己一份標記:它看不到主代理收過的筆記」
佐證:同一句前面寫「跟編輯工具那條路共用同一份標記」,〈借用推筆記那支〉又寫「預設值保持現在的行為」。現在的標記只用 `session_id` 分。
情境:主代理看過 `x.py`,子代理用 Edit 改它。編輯那條路仍在冷卻,指令這條路又因快照已更新而不推,子代理看不到整份筆記。S13 只要求「改到」,一個只考命令列的實作就能過。
建議:寫明編輯那條路是否也按子代理分。不改就列進限制。

### 兩份計劃的相依
加速那份有提供本設計要的介面:`--files-stdin` 每項帶 `payload` 與 `incidents_only`、每項一行附 `rc`、逾時保留已收到的行、有舊版退路。失敗原因與冷卻撤除在掛鉤端,不在 lumos 端。缺口是本設計自己沒要求掛鉤函式逐檔回傳(見 F1)。

### 核對過、相符的部分
- 借用表的事件名寫死、整批共用改動文字、`_sibling_worktree_root` 收檔案路徑,都與現況相符。「三處結尾」我只看到兩處接 `_INJECT_INSTRUCTION`,不影響做法。
- 撤除分兩版:第一版寫空殼、合併只清指到不存在檔案的註冊;第二版刪檔後清註冊。讀碼與設計一致,沒有實跑整套撤除。
- 舊版更新配新版合併腳本:`_sync_global_from_project` 確實用舊清單複製、跑專案裡的新合併腳本,「只註冊已經在的檔」擋得住。
- `_wt_changed_nofilter` 用到的 git 子指令都在允許清單內。

### 風險類
- **併發**:認領加序號的形狀成立;出事的是查完到印出之間的冷卻標記(F1)。
- **效能**:時間預算要由呼叫端傳入(F5),其餘沒找到問題。
- **資源釋放**:逾時的 git 要砍掉並等它結束,設計已寫。
- **回退**:兩版撤除可行。
- **觀測**:生效檢查會失靈(F2)。
- **安裝與相容**:考題清單漏列(F3)、回報管道沒定(F4)。

### 附帶節點的合約與事故
- [[Systems/改檔前推播]](只推同一個 repo、沒跑成要出聲):不破壞「只推同一個 repo」;「不默默沒推」會被 F1 破壞。
- [[Systems/hook信任邊界]](不執行對方的東西、安全邏輯用逐字複本):設計有遵守,資安那條依指示沒再找。
- [[Systems/codex-harness]](轉換表、重新信任):轉換做法與現有 `_codex_entries` 相容;回報管道見 F4。
- [[Systems/hook逾時預算]](內層要明顯小於外層):文字上遵守,借用函式要照 F5 改。

實驗目錄已刪。repo 我沒改任何檔。

blocking 共 2 條。
