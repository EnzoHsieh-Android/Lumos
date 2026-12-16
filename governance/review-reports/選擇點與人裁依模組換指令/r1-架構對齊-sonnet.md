severity: major

## F1 組鍵是「字串或 tuple」混型,前半的分組一律用兩格 tuple

severity: major
blocking: 是:這在專案裡是第二種表示法,而且是同一個函式內兩種並存。

- spec 段落:〈做法〉的〈組鍵〉(第 84 到 91 行),加〈狀態逐項去向〉第一列(第 107 行)。
- 既有做法:前半的 `cmd_guard_kill` 不管有沒有模組,分組鍵一律是兩格 `(平台, 模組或 None)`,沒有模組時是 `(平台, None)`。`_KillMerge.kinds` 的鍵也是兩格 tuple。
- 不一樣的地方:
  - spec 另造一種組鍵:無模組組是平台名字串,模組組是 tuple。
  - 引擎的 `groups` 字典(第 107 行)和 `marks` 照舊用 `(平台, 模組)`,新的 `c.gkey` 卻是混型,同一個函式裡同一件事有兩種寫法。
  - 為了補混型的洞,spec 加了四支小工具。字串和 tuple 不能直接比大小,所以要 `_kill_gkey_sort`。還要 `_kill_gkey_split` 才取得到平台名。抽查那條還得用 `_kill_gkey_split` 改組測試鍵,否則會判錯。
  - spec 沒有解釋為什麼不沿用既有的 `(平台, None)`。它只證明了字串和 tuple 不會撞,沒回答這個問題。「沒寫表的專案一個位元都不變」這個理由不需要混型:治理帳寫出去的是平台名字串,可以從 `(平台, None)` 推出來。
- 同型先例:找不到「同一個鍵兩種型別」的先例。測試鍵 `(平台, 測試名)`、`kinds` 的 `(平台, group)`、前半的 `(plat, gmod)` 都是定形 tuple。前半連「同名多模組」都用哨兵物件 `_KILL_SAME_NAME` 放在 tuple 的第二格,沒有改鍵的型別。

引句:「無模組組的組鍵 = 平台名(字串,跟現在用的鍵是同一個值)」

file: `scripts/lumos:33754` 引擎分組是 `groups.setdefault((_gp, _gm), [])`,沒有模組時 `_gm` 是 None,鍵永遠是兩格。
file: `scripts/lumos:35979` `mg.kinds[(c.plat, r0.get("group"))]` 的鍵也是定形 tuple。
file: `scripts/lumos:31478` `_KILL_SAME_NAME = object()` 的註解寫明用物件、放在 tuple 的第二格,不改鍵的型別。

## F2 「只有簿記檔髒就不警告」另寫了一套,沒用既有的 `_dirty_non_bookkeeping`

severity: major
blocking: 是:專案已經有判「只有簿記檔髒」的函式,spec 沒提它,另寫了第二套判法。

- spec 段落:〈問題單 13 點處置〉最後一條「只有治理帳改過(第 13 點)」,加驗收條款 S9。
- 既有做法:`_dirty_non_bookkeeping(rr, untracked)`:
  - 用 `git status --porcelain -z`,解析走 `_porcelain_z_paths`(能處理改名條目)。
  - 扣掉 `_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS`。`_BOOKKEEPING_FILES` 已含 `docs/.governance-log.jsonl`。
  - 修正關卡與規格閘補跑紅的警告已共用它。
  - 它的文件字串寫明「實地跑第一次就被治理帳洗版」,要解的正是同一個症狀。
- 不一樣的地方:
  - spec 在 `cmd_guard_kill` 裡對非 `-z` 的 `git status --porcelain` 原文,另外濾掉路徑等於 `GOV_LOG_REL` 的行。
  - spec 自己承認「改名、帶引號的路徑行不濾」。這正是 `-z` 加 `_porcelain_z_paths` 已經解決的問題,等於把既有解法退回去。
  - spec 的理由是「不濾整個資料夾」。但既有的 `_BOOKKEEPING_FILES` 是檔案清單,不是資料夾,這個理由撐不起不重用。
  - spec 全文沒有提到這支函式,也沒說為什麼不用,或為什麼要比它更窄。
  - 另外,警告查的是平台根(`proot`),可能不是 `rr` 那個 repo,重用時要說明怎麼傳。這一點 spec 也沒寫。
- 筆記落點連帶受影響:`_dirty_non_bookkeeping` 目前記在 Systems/代碼審修正關卡,那篇不在 lands_in 裡。

引句:「只濾治理帳一支檔(工具既有的常數 `GOV_LOG_REL`;`git status --porcelain` 印的路徑是相對 repo 最上層的,直接比這個值)」

file: `scripts/lumos:27827` `_dirty_non_bookkeeping` 的定義和文件字串。
file: `scripts/lumos:49124` `_BOOKKEEPING_FILES` 含 `"docs/.governance-log.jsonl"`。
file: `scripts/lumos:33801` 現行 `cmd_guard_kill` 直接 `git status --porcelain` 讀原文。

## 逐項檢查結果:這幾項與既有做法一致或已講理由,不列發現

- **治理帳新欄位:**
  - `killing_module` 對應前半帳列單一的 `module`(有才帶,`scripts/lumos:34081`),形狀一致。
  - `modules`、`module_merge_kind`、`module_groups` 的做法跟第二段、第三段計劃加 `merge_why` 一樣:新欄位、有才帶,另開欄位。
  - 型別表 `_GOV_FIELD_TYPES` 加列、`_gate_event_fit` 的 `list_key` 可以給一串鍵,都是既有機制。
  - 為什麼模組組要寫成清單,〈依據來源〉有講理由(JSON 鍵只能是字串)。
- **選擇點端另載一份設定:** 用 `_kill_cfg_load(_repo_root_from_env(env))` 就是被刪掉的 `_situation_rule_module_gap` 現在的做法(`scripts/lumos:93456`),沒有引入新的載入法。
- **表有錯就整次擋下,同名跨模組記跑不出結果:**
  - 前半的處理不同:`cmd_guard_kill` 是逐列記錯誤,`load_platforms` 的文件字串說明「別的平台照常」是刻意的。
  - 但 spec 在〈不做〉最後一條和〈依據來源〉表有錯那一列講了理由(跟「指令沒有 `{method}`」同一類、半套帳難判讀)。
  - 判法本身跟前半同一套:同樣認 `_MODULE_CMDS_TAG` 開頭,同名也沿用 `_kill_module_group` 給的原因。
- **訊息:** `_SITUATION_RULE_MODULE_TABLE_ADVICE` 的命名和被刪的 `_SITUATION_RULE_MODULE_GAP_ADVICE` 一致,分支放最前也和既有分支寫法相同。
- **索引缺口:**
  - `_walk_test_files` 加 `on_error` 沒有既有的 `onerror` 先例,但它只是在「走檔只有這一份」的那個函式上加選填參數,沒有另寫一套。
  - `_ModuleCmdCache` 的類別就是為了方便加欄位才選的,加 `gaps` 符合它文件字串的說法。
- **筆記落點:** 選擇點流程的家是規格閘(提到選擇點 121 次)。人裁在棧別提問表態閘,殺傷力在 guard-kill,模組指令表在 test-profile-multiplatform,都對得上。除了 F2 的連帶,沒發現該落而沒列的節點。
- **新測試命名:** `t_choice_kill_*`、`t_situation_rule_*`、`t_guard_kill_*`、`t_module_cmd_*` 都沿用測試總檔既有前綴。

## 圖譜附加段的固定席節點(Systems/guard-kill 的兩條合約)

- **`t_guard_kill_rc_precedence`(rc 優先序):** 不影響。spec 沒動 rc 的判定。臨時配方現在也走分組,表有錯或同名時記的是 error 列,依既有規則是 rc2,不會放行。
- **`t_guard_kill_json_purity`(`--json` 成功跑完時 stdout 恰一行合法 JSON):** 不影響。
  - 新的分組說明由選擇點端印到標準輸出,不是 `cmd_guard_kill` 印的。
  - 未提交警告在 `as_json` 時走 stderr,spec 只是濾掉部分情況。
  - 交回呼叫端的結果多一個 `module` 鍵,走 `result_out`,不進 stdout 的 JSON。

最嚴重等級 major、blocking 共 2 條。
