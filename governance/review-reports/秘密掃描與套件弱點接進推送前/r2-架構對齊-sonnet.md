severity: major
LUMOS-SEAT: 秘密掃描與套件弱點接進推送前/r2/架構對齊-sonnet

severity: major

整體判讀:這份設計大方向跟專案既有做法一致。掛鉤接法、離開碼對映、環境變數略過、設定讀被推那一版、前綴放行分桶、新指令登記、新家節點的寫法都對得上 Room 守衛與新增告警閘。不一致主要出在開程序那一層:設計沒看到主線已有第二個呼叫 `_lint_spawn` 的先例。我只讀了這一輪凍結材料、首輪前掃對照與修補差異,沒有跑任何測試或改動任何檔。

## 問 1:分層與依賴方向
對齊,只有 a1、a2 兩處例外。
- 掛鉤位置在 Room 守衛之後、回頭重讀之前,離開碼對映也相同(1 記擋、128 以上停、其他非零印沒檢查)。file: `scripts/hooks/pre-push:787-804`、`scripts/hooks/pre-push:810-830`
- 設定讀法用 `_nodehome_reader` 讀被推那一版,跟 Room 一樣。file: `scripts/lumos:58837-58851`(`cmd_room_guard`)
- 治理閘名要先登記進 `_KNOWN_GATES`,設計有寫。file: `scripts/lumos:18687`
- 工作樹登記與收尾沿用 `_lint_wt_begin` 與 `_lint_wt_end`,主線 `_choice_scan` 已有同一種用法。file: `scripts/lumos:84447-84465`
- 非 lint-new 的呼叫端借用 `_lint_spawn` 有先例,所以借用本身不算跨層。file: `scripts/lumos:84384`
- 集合算法另寫一支具名函式的理由站得住:掛鉤自己已有 `--not --remotes` 的寫法,設計也寫了之後怎麼併,Issue 已補一段。file: `scripts/hooks/pre-push:554`;`scripts/lumos:75870`(`_push_range_start`)

## 問 2:命名與錯誤處理
大致對齊,有一處不一致(a3)。
- 對外鍵 `gate`、程式內鍵 `mode`、`LUMOS_SKIP_SECRET_SCAN` 只認 1、`budget_sec`,都跟 `lint_new` 與 `room_guard` 同形。file: `scripts/lumos:48080-48110`(`_lint_new_config`)、`scripts/lumos:58263`(`_rg_config`)
- 擋下走 `_say_block`、外來字串過 `_out_clean`,相同。file: `scripts/lumos:22866-22880`
- 離開碼 3 代表沒檢查,跟 lint-new 同。Room 的判不了是回 0 並記 `skipped`,所以設計選 lint-new 那一套可以接受。
- 預設關、設定讀不懂就判沒掃:跟 `_rg_config`(壞值退回預設擋)不同,但設計寫明理由,預設是關時退回預設等於無聲關掉,我認這個分歧。這不列為不對齊。
- 治理帳種類名有問題,見 a3。

## 問 3:第二種做法
有兩處,見 a1、a2。
- 放行分桶:`_lint_waivers_split` 現在回 3 份,設計再加一份 `secret:`,延續既有前綴放行做法。設計沒寫回傳份數從 3 變 4 對兩個呼叫端的影響,屬實作細節,不列。file: `scripts/lumos:47019-47026`
- 放行事件記在 `lint-new` 名下、帶 `scope`,跟 `kt-situation:` 與 `choice:` 一致。file: `scripts/lumos:47139-47145`
- 「同一次推送放寬」另寫一份判斷,沒有共用 `_lint_new_relax` 的程式,只是照它的語意。三態比它多(含讀不懂),所以不能直接共用。file: `scripts/lumos:48633-48651`(觀察,不列)
- ⚠ 指紋算法:設計自己算 `secret:` 加 16 碼雜湊,切行用換行位元組。既有 `_lint_new_key` 存的是「規則、檔、片段」,讀行用 `splitlines()`。兩邊各有道理(主線 `cmd_push_summary` 已避開 `splitlines`),專案本身沒有統一做法,交編排者裁,不硬判。file: `scripts/lumos:48341`(`_lint_waivers_load`);`_lint_new_key` 與 `_lint_new_read_lines` 在 `scripts/lumos` 的 `_lint_new_diff_claims` 附近

## 問 4:落點
大致合理,有一處小缺漏(a5)。
- 新開 Systems/secret-scan 符合先例:Room 守衛與存量漂移各有自己的家,節點的 about_code、responsibility、WHY 的 [出處][因][不選] 寫法跟 room-guard 一致。file: `docs/lumos-toolchain-knowledge/Systems/room-guard.md:1-20`
- `bound-tests-gate` 補一行閘順序,跟 Room 守衛當時的補法相同。file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:38`、`:154`、`:167`
- `pitfalls-lint-adapter` 管 `lint-waive`,補放行分桶與 `_lint_spawn` 參數,合理。
- 新指令的登記清單對照 `test-guard` 的登記測試,每一項都有。file: `scripts/test_lumos.py:127865-127900`

---

### a1 `_lint_spawn` 加「工作目錄」參數,跟既有慣例重複
這項是第二種做法。主線 `_lint_spawn(injected_cmd, repo_root, …)` 的第二個參數本來就是 `Popen` 的工作目錄,`_choice_sg_run` 已經傳暫存資料夾進去。file: `scripts/lumos:47471`、`scripts/lumos:47507`(`cwd=repo_root`)、`scripts/lumos:84384`(`_lint_spawn(None, cwd, out_path=out_path, argv=argv)`)。

設計在〈自建的機制〉寫「不加參數的話:工作目錄固定是專案根」,這個前提跟主線現況不符。照設計加了之後,接手的人會看到兩種指定工作目錄的方式。這個函式的文件字串還特別要求「只有一種傳法」,並有 `t_lwt_r2_placeholder_one_core` 守著。建議改成沿用既有慣例,只加錯誤輸出與環境變數兩個參數。另外 `_lint_wt_resolve_tool` 拿第二個參數判「工具落在專案裡」,傳暫存資料夾時那道判斷會失效,所以設計「先自己用專案根解一次」的做法要明寫。
severity: major
blocking: 是
引句:「替它加三個選用參數:工作目錄、錯誤輸出要寫到哪支檔、額外的環境變數」

### a2 等待、逾時、收尾的迴圈沒指定沿用既有包裝
設計只寫「叫工具,等到它結束或時間上限到」與「逾時收掉整個程序群組」,沒說這段迴圈放哪、沿用誰。主線已有 `_choice_sg_run` 這個完整的版本:`_lint_spawn`、`proc.wait(timeout)`、逾時 `_kill_proc_group`、例外也收、`finally` 裡 `_lint_wt_unregister`。file: `scripts/lumos:84379-84405`(含 `_lint_wt_unregister` 在 `scripts/lumos:46523`)。

設計對外部工具的呼叫已選擇「不另寫一支開程序的函式」,但等待與逾時沒鎖,實作時很容易長出第三份(另一份是 lint-new 的 `_lint_run_and_parse`,`scripts/lumos:47688`)。建議計劃寫明:抽出 `_choice_sg_run` 與這道共用的那一段,或明寫為什麼不能共用。同時要寫明沿用 `_choice_scan` 那種 `own = _LINT_WT_REG is None` 的登記寫法(`scripts/lumos:84447`)。
severity: minor
blocking: 否
引句:「叫工具(定版叫法),等到它結束或時間上限到。」

### a3 治理帳種類名另立新名,沒對上既有名
設計說「沒掃、沒檢查、放寬延後各用一個新種類名」,但主線已有可對應的名:
- 「放寬延後」:lint-new 已有 `relax-deferred`。file: `scripts/lumos:48650`、`scripts/lumos:49128`
- 「沒檢查」:Room 守衛一律記 `skipped`。file: `scripts/lumos:58857`、`scripts/lumos:58863`

設計沒給新名,也沒說為什麼不能沿用。放寬延後是同一件事,另立名稱會讓 `gov --stats` 與統計函式多一個要記的詞。建議放寬延後直接用 `relax-deferred`、沒檢查沿用 `skipped`,只有「沒掃」需要新種類並寫明。
severity: minor
blocking: 否
引句:「沒掃、沒檢查、放寬延後各用一個新種類名」

### a4 `--diff A..B` 在推送模式下 A 不參與範圍,跟同族指令的語意不同
Room 守衛與漂移檢查的 `--diff 舊..新` 把舊值交給 `_push_range_start` 算起點。這道的推送模式「跟遠端舊值無關」,只用 B 與遠端名;手動模式才是「B 走得到、A 走不到」。同一個旗標在兩種模式下語意不同,看指令說明的人會猜錯。file: `scripts/lumos:58837-58851`(`cmd_room_guard`)、`scripts/hooks/pre-push:787-791`。

只有〈設定〉的放寬基準會用 A,但用法沒說明。屬輸出與說明文字的一致性,結構沒問題。建議在 `--help` 與計劃〈叫法〉明寫「推送模式下 A 只用於放寬基準」。
severity: minor
blocking: 否
引句:「跟遠端舊值無關,所以下面幾種都是同一條規則」

### a5 `lands_in` 漏列計劃實際要改的家
範圍 4 要求 [[Systems/安全證據閘]] 與新節點互相各留連結,也就是要改那一篇,但 frontmatter 的 `lands_in` 只列了四篇(pitfalls-lint-adapter、bound-tests-gate、csharp規則包、secret-scan),沒有它。

另外 `_lint_wt_begin` 與 `_lint_spawn` 的其他呼叫端(選擇點的 `_choice_sg_run` 等,歸 Systems/guard-kill、Systems/test-guard 那幾篇)也會受參數變動影響,計劃只有 lint-new 的 [keeps] 條款(S49、S51)。依專案規矩「改到的每支檔要先有家」,家節點數量夠、不用另開,只要把改動寫進對應節點並補一條保護選擇點呼叫端的 [keeps]。
severity: minor
blocking: 否
引句:「[[Systems/安全證據閘]] 與新節點互相各留一個指向對方的連結」

不對齊共 5 條,其中 major 1 條
