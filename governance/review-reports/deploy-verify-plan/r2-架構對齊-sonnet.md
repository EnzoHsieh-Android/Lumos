severity: major

**1. 分層與依賴方向:大致對齊,有一處落差**
- 鉤子在工具呼叫後直接判讀、不開 lumos,跟 `scripts/hooks/claude/bypass-ask-hook.py:1164`(`decide`)的做法一樣。
- 收工擋沿用 `stop-lint-hook.py:383-398` 的 `_claim`,用 `stop-block/<會談>.<前綴>-<回合前16字>-<批指紋>` 加 `_claim_mark` 獨占建檔。計劃寫的路徑形狀跟它一致。
- 擋下後呼叫可信 lumos 記帳,對應 `scripts/lumos:45899` 的 `lint-new --record-stop-block`。計劃沒有鉤子直呼主程式。
- 檔名 `deploy-verify-hook.py`、`gate` 設定欄位(對照 `scripts/lumos:2076` 的 `node_home.gate`、`scripts/lumos:2365` 的 `note_lint.gate`)、`.lumos/config.json` 當總開關(對照 `ci-status-hook.py:39`)都對得上。
- 落差在快取目錄。計劃把待驗收、基準、收據都放進 `~/.cache/lumos/deploy-verify/<會談>/`,多了一層會談子目錄。既有的信任檢查只認「家目錄下固定兩層加一個名字」,`_hookshared.py:105-134` 的 `_stop_dir_ok` 要求 `resolve()` 等於 `~/.cache/lumos/<d.name>`。主程式的 `_home_cache_write` 也一樣只認單層(`scripts/lumos:76533`)。這一層會談子目錄既有函式都不認,見 finding 1。

**2. 命名與錯誤處理:大致對齊,有三處不一致**
- 結束碼 0/1/2/3 有先例,`lint-new` 就有 rc3,不算新做法。
- 鉤子吞掉失敗用 `_hookevent.mark`,對應 `stop-lint-hook.py:198-205`,對齊。
- 鉤子內寫死的逾時是 10 秒(試跑與 `current-context`),而且沒有子程序次數上限。既有鉤子用 `_outer_budget/_inner_budget`(`bypass-ask-hook.py:46-70`)從註冊表天花板算內層逾時,又有 `_GIT_STATE`(`bypass-ask-hook.py:618-650`)計次並設 dead 旗標。見 finding 3。
- 記帳閘名只有一個 `deploy-verify`,放棄與擋下共用。`stop-lint` 的做法是擋下事件單獨用 `stop-lint` 這個名字,跟 `lint-new` 分開(`scripts/lumos:18746`)。見 finding 4。
- 計劃要 Codex 註冊「依鉤子檔名跳過」。既有的 `_codex_entries`(`scripts/merge-claude-settings.py:299-318`)是依事件加 matcher 跳過。這支要掛 Stop,Stop 在 `_codex_entries` 是同名同形複製,matcher 跳不掉,所以檔名跳過有它的理由。⚠ 這是新的跳過寫法,但專案沒有同情境的既有做法可對照,交編排者裁。

**3. 第二種做法:一處成立,一處待裁**
- 快取寫入:既有的兩套寫法是鉤子端 `_hookshared._cache_dir_under_home` 加 `_claim_mark`,以及主程式端 `_home_cache_write` 與 `_home_cache_append_line`(`scripts/lumos:76533`、`scripts/lumos:76560`)。後者逐層驗目錄可信、用 `_regular_own_fd` 開檔、單次寫入並核對長度。計劃對 pending.jsonl 寫的是「一次 `write` 附加」,沒點名要用哪個。加上會談子目錄,既有函式套不上,實作時只能另寫一條路。另外 `_cache_dir_under_home` 會清掉 7 天以上的檔,計劃對 pending、基準、收據的保存期限沒寫。
- 切段函式:`Systems/hook信任邊界.md:88-91` 寫明兩種做法並存。綁安全邊界的走逐字複本,「只是功能退化」的可走共用模組。待驗收漏記只是功能退化,卻選了逐字複本的路。而且計劃說「四函式」,實際依賴更多。`_split_cmdsubs`、`_tokens` 要用到 `_mask`、`_unmask`、`_read_delim`、`_find_terminator`、`_ansi_*`、`_skip_arith`、`_paren_pairs`、`_cmdsub_at`、`_placeholder`,約 `bypass-ask-hook.py:193-590`。解 `cd` 與 `KUBECONFIG=` 還要 `_expand`、`_join`、`_prefix_assigns`。S26 只比對那四個函式,會漏掉這些依賴。⚠ 複本與共用模組兩條路都合規,交編排者裁;至少要把依賴函式也列進守衛。見 finding 2。

**4. 落點:大方向合理,有兩處缺口**
- 這是新機制,新開 `Systems/部署後驗收` 合理。`回合結束寫法檢查` 專管收工寫法檢查,不該塞進去。
- 範圍 4 的兩條判讀規則,管的是之後的危險指令攔截。它們比較貼近 `Systems/代理繞閘問人`,放在部署驗收節點裡之後不易被找到。⚠ 交編排者裁。
- lands_in 只有一篇,但計劃要改 `scripts/merge-claude-settings.py`、`_hookshared.py`、`scripts/lumos`、逐字守衛名單。依 CLAUDE.md 鐵則 5,改到的每支檔都要寫進它自己的家。見 finding 5。

severity: major
blocking: 是
引句:「每筆用一次 `write` 附加一行 JSON 到 `~/.cache/lumos/deploy-verify/<會談>/pending.jsonl`」
file: `scripts/hooks/claude/_hookshared.py:105`
說明:這個路徑多了會談子目錄,既有的 `_stop_dir_ok` 與 `_home_cache_write` 都只認單層 `~/.cache/lumos/<名>`,套不上。實作時只能另寫一套目錄信任檢查和寫入。另外計劃沒寫保存期限,既有的 `_cache_dir_under_home` 會清掉 7 天以上的檔。

severity: minor
blocking: 否
引句:「既有的遮罩、拆指令替換、斷詞、去導向四個函式的逐字複本」
file: `scripts/hooks/claude/bypass-ask-hook.py:474`
說明:「四函式」實際依賴約十個輔助函式(`:193-590`),解 `cd` 與賦值還要 `_expand`、`_join`、`_prefix_assigns`。S26 只守四個函式,依賴漂移守不到。這段邏輯只是功能退化、不綁安全邊界,依 `Systems/hook信任邊界.md:88-91` 也可走共用模組。⚠ 兩條路都有先例,交編排者裁。

severity: minor
blocking: 否
引句:「讀檔或試跑失敗、逾時(10 秒)」
file: `scripts/hooks/claude/bypass-ask-hook.py:46`
說明:鉤子內寫死 10 秒逾時,沒有子程序次數上限。既有鉤子用 `_outer_budget/_inner_budget` 從註冊表天花板(計劃是 15 秒)的 70% 推內層,並用 `_GIT_STATE` 計次與 dead 旗標。一次 Bash 多段加多叢集時會超過天花板。

severity: minor
blocking: 否
引句:「閘名 `deploy-verify` 登記進已知閘名全集」
file: `scripts/lumos:18746`
說明:放棄與擋下兩種事件共用一個閘名。既有做法是擋下事件單獨一個名字(`stop-lint`),跟檢查本身的閘名(`lint-new`)分開,統計才分得開。`--record-stop-block` 在 `scripts/lumos:45913-45919` 也有旗標互斥與必填檢查,計劃沒說這支要不要比照。

severity: minor
blocking: 否
引句:「寫進 [[Systems/部署後驗收]](新增)」
file: `docs/lumos-toolchain-knowledge/Systems/代理繞閘問人.md:1`
說明:lands_in 只列新節點,但改動會碰到 `merge-claude-settings.py`、`_hookshared.py`、`scripts/lumos` 與逐字守衛名單。依鐵則 5,這些檔要先有家、說明寫進它們的家。範圍 4 的攔截判讀規則也比較貼近 `代理繞閘問人`。

不對齊共 5 條,其中 major 1 條

臨時目錄 `/tmp/lumos-seat-work/deploy-verify-plan/架構對齊-sonnet` 我沒有建過,所以沒跑那行 `rm -rf`。
