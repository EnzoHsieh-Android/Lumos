severity: minor

審查對象是凍結的 spec(計劃筆記,提交 38c9f22ba7a9)。對照的程式是 `scripts/lumos`。我沒有建任何暫存目錄,所以沒有東西要清。

## 問一:分層與依賴方向

大體對齊,但有兩處與既有寫法不同。

對齊的部分:
- 第一層加在 `_kill_run` 組 `run_env` 之後。`run_env` 現在先由 `_choice_shard_scrub_env()` 起頭,再 `update(extra_env)`(`scripts/lumos:30107`)。
- 判讀函式 `_kill_gradle_stale` 掛在殺傷力層,用的是既有的 Gradle 解析函式:`_gradle_task_list`(`scripts/lumos:89420`)、`_gradle_module_candidate`(`scripts/lumos:89466`)、`_under_root`(`scripts/lumos:18129`)。
- `-p` 的解法與 `_situation_rule_android_cmd_problem` 相同,它用 `_under_root(pentry["root"], pdir) if pdir else pentry["root"]`(`scripts/lumos:89479` 起的函式內)。
- 旁路欄的接法與 `_mtime_unsure` 同一路徑:壞法那次結果列設旗標、`cmd_guard_kill` 收尾蓋章(`scripts/lumos:30986`)、`_KillHooks.flush`(`scripts/lumos:31096`)、`--json` 濾除清單(`scripts/lumos:31013`)。
- 沒有跨層直呼。

不對齊 1:合併快篩的「沒跑乾淨」原因,既有做法是全部由 `_choice_merge_classify` 一處決定。
- 對照:`_choice_merge_timeout_kind` 的 docstring 寫「原因只在 classify 這一處決定」(`scripts/lumos:31329` 附近);classify 的呼叫在 `scripts/lumos:32961`。
- spec 在 classify 回 `pass` 之後,於 `_kill_merge_screen` 裡把 kind 事後改成 `unclean`。這是第二個決定原因的地方。
- spec 沒寫斷路器的「計不計」要傳什麼。既有的三元組第三欄是 `counts`,`_kill_merge_breaker`(`scripts/lumos:32861`)靠它分流。
- spec 只寫「斷路器照沒跑乾淨計數」,卻沒說 `counts=True`。
- 引句:「用合併指令與它的輸出判 `_kill_gradle_stale`;為真 → 改成 `unclean`、原因「編譯已是最新」」
- 這在結構上是對的,因為 classify 沒有 cmd 與 target 參數。差別在於原因字串要不要像 `_CHOICE_MERGE_HANG_WHY`(`scripts/lumos:31137`)那樣做成具名常數。
severity: minor
- blocking: 否

不對齊 2:「找所屬模組」會多一份往上找的迴圈。
- 對照:`_gradle_module_candidate` 本身就是「往上找最近一層有 `build.gradle*`」的迴圈(`scripts/lumos:89466`)。
- 它回 `None` 時分不出「名字不合規」和「一路找不到」,所以 spec 自己再寫一遍往上找來分辨。
- 引句:「從被改檔所在資料夾往上到根(不含根)有任何一層有 `build.gradle*`」
- 既有慣例是把這種重複抽成共用(例:`scripts/lumos:89440` 附近 `_gradle_module_parts` 的 docstring「原本複製兩份」)。
- 建議擴充 `_gradle_module_candidate` 的回傳,而不是在新函式裡再走一遍。
severity: minor
- blocking: 否

## 問二:命名與錯誤處理

命名這一半對齊:
- `_build_stale` 是底線開頭的旁路欄,與 `_mtime_unsure`、`_compile_err`、`_ran_solo`、`_cs_why` 同形(`scripts/lumos:31013`)。
- 弱證據原因字串「建置工具說編譯已是最新(可能沿用舊的編譯結果)」與既有「修改時間沒錯開(可能吃到舊的編譯快取)」(`scripts/lumos:30988`)同句型。
- `_kill_` 前綴也一致。

錯誤處理有三處不對齊。

不對齊 3:標準錯誤提醒只寫「一行」,沒說用哪個旗標。
- 既有做法是每次執行只警告一次,靠 `mt_warned[0]`(逐支流程,`scripts/lumos:30955`)與 `c.mt_warned[0]`(合併快篩,`scripts/lumos:32926`)。提醒以 `⚠ ` 開頭、寫給 `sys.stderr`、文字會說明「這些結果記成弱證據」。
- 引句:「同一次只在標準錯誤印一行提醒。」
- 「同一次」可以讀成每個壞法一次,也可以讀成整個執行一次。spec 沒有寫要不要沿用一次性旗標,也沒有寫它放在哪。
severity: minor
- blocking: 否

不對齊 4:判讀沒處理輸出被截斷的情況。
- 對照:`_kill_run` 回傳的 tail 是 `_kill_cap` 截過的(`scripts/lumos:30138`、`scripts/lumos:30176`),截斷會砍掉中段。
- 既有讀 Gradle 主控台的函式都處理了這件事。`_choice_compile_errors` 遇到截斷會回 `None`,也就是「不判」(`scripts/lumos:31660` 附近)。
- 它還靠 `keep_re` 把 `e: ` 行保住(`_CHOICE_COMPILE_KEEP_RE`,`scripts/lumos:31623`)。`_choice_merge_events` 也有 `truncated` 旗標(`scripts/lumos:31299`)。
- spec 的 `_kill_gradle_stale` 沒寫截斷怎麼辦,也沒寫 `> Task` 行要不要加進 keep。
- 結果是 UP-TO-DATE 那行被截掉時,判讀會靜默回假,跟既有「截斷就明講不判」不同。
- 引句:「輸出任何一行(去掉行尾空白)完全等於」
severity: minor
- blocking: 否

不對齊 5:弱證據的原因清單抽成 `_kill_weak_whys`,但 `weak` 布林值會變成第三份同樣的條件。
- 把原因清單抽成共用,方向對,跟專案「不複製兩份」的慣例一致。
- 但 `scripts/lumos:30986` 的 `res["weak"] = bool(mk["ws"] or mk["flaky"] or node_dirty or res.get("_mtime_unsure"))` 也有同一組條件。spec 只提兩處(收尾蓋章的 `_weak_why` 與 `flush`)。
- 若只改那兩處,`weak` 會漏掉 `_build_stale`,與 S5 的「weak 為 true」衝突。
- 引句:「抽成 `_kill_weak_whys(mk, node_dirty, res)` 兩處共用」
- 建議 `weak = bool(_kill_weak_whys(...))`,三處共用一支。
severity: minor
- blocking: 否

## 問三:第二種做法

整體不算引入第二種做法,不構成 major。

- 專案裡沒有任何既有函式讀 `> Task` 任務行。我 grep 過 `> Task`、`UP-TO-DATE`、`Task :`,在 `scripts/lumos` 內沒有任何讀任務狀態的程式。
- 專案讀 Gradle 主控台的既有做法是對 tail 做正規式比對:`_KILL_COMPILE_RE`(`scripts/lumos:30087`)、`_CHOICE_COMPILE_ERR_RE`(`scripts/lumos:31622`)。
- 讀測試事件的既有做法是 init script 加事件行(`_choice_merge_events`,`scripts/lumos:31299`)。它只涵蓋測試事件、只在合併快篩有,逐支流程沒有,而且不報任務狀態。
- 所以「自建:讀 Gradle 任務行判『正式碼編譯已是最新』」跟既有的正規式讀輸出同類,是新增一支讀法,不是新增一種機制。spec 的 PRIOR-ART 也明講是自建。
- 抽 `_kill_weak_whys` 本身與專案慣例一致,缺口見不對齊 5。

不對齊 6(待編排者裁):spec 說「所有呼叫端都吃到」,但環境變數只加在 `_kill_run`,漏了另一種開程序的方式。
- 對照:`_lint_spawn`(`scripts/lumos:49693`)是第二種開程序的方式,自己也呼叫 `_choice_shard_scrub_env`(`scripts/lumos:49721`、`scripts/lumos:49734`),不經過 `_kill_run`。
- 規格閘筆記 line 160 的 WHY 明講「_kill_run、_lint_spawn 兩種開法」都要處理環境。
- 引句:「加在 `_kill_run` 一處、所有呼叫端都吃到」
- 程式檢查裡的 `_lint_project_run_one`(`scripts/lumos:51146`)走 `_kill_run`,吃得到。但 `_lint_spawn` 那條走 shell 指令的路(`scripts/lumos:49973`)吃不到。
- 若 `_lint_spawn` 那條跑的是 Gradle,就會漏。是否在範圍內,我判不準。
severity: minor
- blocking: 否

## 問四:落點

`Systems/guard-kill` 是合理的主落點,但「只列一篇」有點窄。

- 這是 `scripts/lumos` 同一支檔,家是 guard-kill。它的 responsibility 明列逐支流程、合併快篩與共用寫檔圍欄。
- 先例 `殺傷力驗證編譯快取誤判_計劃` 的 `lands_in` 也只列 guard-kill。
- 但 `_kill_run` 的環境處理另有紀錄:規格閘 line 160 的 WHY 寫了 `_kill_run` 的環境一律用 `_choice_shard_scrub_env`。
- `_kill_run` 的呼叫端合約測試閘寫在 bound-tests-gate(line 124)。
- 新增的 `GRADLE_OPTS` 環境改動是第二個改 `_kill_run` 環境的地方。建議 guard-kill 為主,並在規格閘那條 WHY 旁與 bound-tests-gate 的 `_kill_run` 敘述各補一句「見 guard-kill」的指向。
- 體量上 guard-kill 約 90KB、規格閘約 181KB,都已很大,所以只放指向,不整段複寫。
- 不對齊 7:`lands_in` 只列 guard-kill,而改動也碰到這兩篇已經在描述 `_kill_run` 環境與呼叫端的筆記。
- 引句:「加在 `_kill_run` 一處、所有呼叫端都吃到」
severity: minor
- blocking: 否

不對齊共 7 條,其中 major 0 條
