severity: major

我只做了讀碼對照,沒有跑任何指令,也沒有建立臨時目錄,所以沒有東西要刪。附加段的固定席節點在文末逐條判。

## 清單:設計新增項與鄰居對照

| 新增項 | 鄰居(函式與行號) | 判定 |
|---|---|---|
| `_kill_gkey_sort` | `_module_cmd_items` 裡 `order = sorted(by_mod, key=lambda d: (d is not None, d or ""))`(scripts/lumos 約 89930 後);模組指令表的函式命名慣例見 7048 起的註解 | 一致。同樣是 None 排最前,只是寫成具名函式 |
| `_kill_gkey_label` | 17585 與 28311 兩處就地拼的「平台 X 模組 Y」,兩格都過 `_module_cmds_show` | 一致,字樣逐字相同。它是第三處拼法,但鄰居本來就沒有共用函式 |
| `_choice_gkeys` | 取設定走 `_guard_kill_cfg`(36067),`_situation_rule_platform`(93201)、`_situation_rule_test_platform`(101695)也是這支 | 取設定一致。收聲的做法見 F3 |
| `redirect_stderr` 接走輸出 | `_kill_cfg_load`(31433,接走後不還原 `_PLATFORM_ROOT_WARNED`)、`_unseen_decl`(102294,接走後備份並還原 `_PLATFORM_ROOT_WARNED`) | 專案裡已有兩種做法,設計選了不還原的那種,見 F3 |
| `_choice_line_modules` 與指令短雜湊 | `_choice_sha(text, n)`(96580,sha256 取前 n 碼);用 8 碼的有 84496 與 20280 | 一致。重用既有函式,位數也有先例 |
| 舊帳 `modules` 加 `mods_of=None` 選填參數 | `_choice_kill_pick(…, cov_sha_of=None, cov_wrong=None)`:帳上多一格指紋、再用選填函式參數比對,存活列才多一個帶過去條件 | 一致,是同一種形狀 |
| `pre: True` 標記 | `p["rows"]` 裡預先寫的錯誤列(97111 `_recipes`),鍵全是無底線的欄位名(verdict、weak、detail…);引擎交回的結果列才用 `_` 開頭的內部鍵(`_mtime_unsure`、`_compile_err`) | 一致。標記放在選擇點端自己那本無底線的字典,不會進帳。收尾時 `ck` 白名單也不會帶它 |
| `_choice_kill_cross_hint` | `_choice_kill_unrun_hint`(99140)、`_choice_rerun_only`(100913) | 輸出流與引號有出入,見 F2、F4 |
| `cross_left`(facts 與 run 事件) | `_CHOICE_SHARD_RESULT_KEYS`(99578)與 `_choice_shard_read_result`(99590);run 事件的整數欄位(`cov_skipped`、`invalid_n`) | 事件欄位的型別與命名一致,但 facts 的清單傳不過平行結果檔,見 F1 |
| 型別表補五列 | `_GOV_FIELD_TYPES`(22151):`merge_kind` 這類寫 `(dict,)`、`aborted`、`clauses` 這類寫 `(list,)`,只有 `basis_items` 另有元素檢查 | 一致。`modules` 的元素在讀端自行判斷,不另開元素表 |
| `module_merge_kind`、`module_groups`、`killing_module`、`modules` | `merge_kind`、`merge_why` 等;`_choice_event_extra`(96220)用 `merge_kind=None` 這種選填關鍵字參數 | 一致 |
| 共用樹乾淨檢查 | `_dirty_non_bookkeeping(rr, untracked=False)`(27827),拿 git 路徑扣簿記清單,git 失敗回 None | 一致(上一輪已修) |
| 未提交警告改用 `_dirty_non_bookkeeping` | `cmd_guard_kill` 33796 到 33806 現在自己跑 `git status --porcelain`;`_choice_kill_base`(96391)、人裁(94006)、規格閘(17943)都用這支 | 一致(上一輪已修)。同一個平台只查一次的 `dirty_seen` 保留 |
| 共用樹的 `ExitStack` | 專案全檔沒有 `ExitStack`、`enter_context` 或手動 `__enter__`;`_isolated_worktree`(32862)是 `contextmanager` 寫法 | 不一致但理由站得住,見下面「ExitStack」 |
| `_walk_test_files(on_error=None)` | `_walk_test_files`(7671)與另外幾處 `os.walk`(4472、7608)都沒傳 `onerror` | 沒有鄰居可比。這是唯一的走檔函式,加一個選填參數合理 |
| `_ModuleCmdCache.gaps` | `_ModuleCmdCache`(89887,docstring 寫「分開的兩本字典」,並說明要帶附屬資料時用小類別) | 一致。docstring 的「兩本」要同步改,同步清單沒列這一條 |
| 取不到絕對路徑時接 `OSError` | `_module_cmd_items` 裡 `_platform_name_files` 已經有 `except OSError` | 一致 |
| `_situation_rule_test_entry` | `_situation_rule_platform_for`(93210)、`_situation_rule_test_platform`(101695)、`_kill_module_group`(31481) | 一致,沒有重寫分組判法,直接叫 `_kill_module_group` |
| `_SITUATION_RULE_MODULE_TABLE_ADVICE` | `_SITUATION_RULE_MODULE_GAP_ADVICE`(93443)與 `_situation_rule_kill_advice`(93469)的分支寫法 | 一致 |
| 模組組的 Android 任務檢查(`module=None`、`module_dir=None`) | `_gradle_blocked_tasks(tasks, proot)`(93833)、`_situation_rule_android_cmd_problem`(93936) | 一致,只加選填參數 |
| `_choice_timeout_gradle(entry=None)` | `_choice_timeout_gradle(platforms, plat)`(96212) | 一致 |
| 治理帳統計的排除條件 | `_gov_choice_count_verdict`(21447)用 `split(":")[0] == _CHOICE_BASE_RED`(21278) | 小出入:設計寫「以 `_MODULE_CMDS_TAG` 開頭」,鄰居是取冒號前一段比相等,兩種比法並存。`_MODULE_CMDS_TAG` 的冒號是 ASCII,兩種寫法都對得上,屬風格 |
| 同名或表有錯的錯誤列認 `detail` 以 `_MODULE_CMDS_TAG` 開頭 | 17522、18824 的 `startswith(_MODULE_CMDS_TAG)`;`_kill_module_group` 回的原因本來就以它開頭 | 一致 |
| S10 檢查詞的搜法 | 同步清單與 `lumos doctor` 慣例 | 一致 |
| 回退條件靠人數帳 | `gov --stats` 的選擇點段(`_render_gov_choice` 21481、`_gov_choice_counts` 21239) | 沒指到既有統計,見 F5 |

**ExitStack**:專案裡確實沒有先例,也沒有手動 `__enter__`/`__exit__` 的寫法。理由成立:`cmd_guard_kill` 走訪組的順序不改,平台會交錯,一棵樹的壽命跨過別的平台的組,套不進巢狀的 `with`。設計已明寫理由並要求留註解,不列 finding。

## F1:平行結果檔是封閉的七個鍵,設計沒處理 `cross_left` 要怎麼過去

- spec 段落:〈選擇點端〉截斷時點名跨組沒到齊的行,以及〈治理帳〉平行子程序那一條。
- 引句:「父程序把各子程序的清單接起來再叫」
- 鄰居:`_CHOICE_SHARD_RESULT_KEYS = ("rc","killed","survived","no_result","unrun","wrote_fail","interrupted")`。`_choice_shard_write_result` 只寫這七個鍵;`_choice_shard_read_result` 要求鍵集合恰好相等,前六個是非負整數。測試總檔 177058 的 S26 已釘「多一個鍵就回 None」。
- 不一樣的地方:設計說 facts 多一格清單型的 `cross_left`,父程序要把各子程序的清單接起來。這條路徑只能經過結果檔。照設計字面實作有兩種結果,都不對:
  - 不改鍵集合,清單根本寫不出去,平行時提示永遠不印。
  - 把鍵加進去,現有讀端會因鍵集合不符或型別不是整數,把整份子程序當異常結束。
- 設計沒有提到結果檔的鍵集合與驗證,S26 也不在「既有測試要翻的清單」裡。
- 判準:會碰到專案現有的封閉格式,實作者照設計寫會直接壞掉。
- file: `scripts/lumos:99578` 與 `scripts/lumos:99598`
- file: `scripts/test_lumos.py:177058`
severity: major
- blocking: 是

## F2:截斷提示的輸出流,在中斷路徑上跟「那一句」不同

- spec 段落:同上,「印到跟那一句同一個輸出流(標準輸出)」。
- 引句:「印到跟那一句同一個輸出流」
- 鄰居:`_choice_kill_unrun_hint`(99140)只有「還有 N 個沒跑」那一支走標準輸出。`interrupted` 為真時改印「中斷:…還有 N 個沒跑(rc 2)」到標準錯誤。單份收尾(99209)與平行父程序(99755)都是同一支。
- 不一樣的地方:設計把提示釘在標準輸出,S2 預期值也只涵蓋時限到的情形。被中斷時,設計要求的是「同一個輸出流」,實際會變成前一句在標準錯誤、跨組提示在標準輸出。
- 判準:r2 要求的是同流,上一輪只對了時限那條路徑,而這支函式現在已有兩個輸出流。
- file: `scripts/lumos:99140`
severity: minor
- blocking: 否

## F3:silent 載入設定只學了一半的鄰居

- spec 段落:〈選擇點端〉取設定。
- 引句:「把這一步印的字接走不印」
- 鄰居:專案裡把 `load_platforms` 的標準錯誤收聲的地方有兩種做法。
  - `_kill_cfg_load`(31433)接走後不處理 `_PLATFORM_ROOT_WARNED`。
  - `_unseen_decl`(102292 到 102298)接走前備份、之後還原 `_PLATFORM_ROOT_WARNED`。`load_platforms` 在 7331 用它做「根不存在的警告每次執行只講一次」,印出去時就記了,所以收聲那一次會把使用者本來該看到的警告吃掉。
- 不一樣的地方:設計的 `_choice_gkeys` 屬於第一種。平台根不存在時,警告在這一步被吞掉並已標記講過,之後引擎自己載入時就不再印。設計宣稱「由引擎之後自己載入時照它的規矩印與處理」,對根不存在的警告不成立。
- 判準:是既有兩種寫法之間選了會漏警告的那一種,影響限於根不存在的設定錯誤。
- file: `scripts/lumos:7331`
- file: `scripts/lumos:102292`
severity: minor
- blocking: 否

## F4:`--only` 提示的鄰居找錯了,既有的同類函式沒被重用

- spec 段落:〈選擇點端〉截斷時點名,以及〈實務隱患〉倒數第三條講兩句提示引號不一致。
- 引句:「它在沒寫表的專案也會印,改了輸出就變」
- 鄰居:
  - 設計說的「既有那句括號裡的短提示 `(choice-kill --only … 補)`」是 `_choice_infect_line`(94161)印的「還沒觀測」那句,不在 `_choice_kill_unrun_hint` 那一帶。「還有 N 個沒跑」那句裡根本沒有 `--only`。所以不改它的理由(S6)對那一行成立,但「兩句在同一處不一致」是說錯了位置。
  - 專案已有 `_choice_rerun_only(xs)`(100913),就是 `"lumos choice-kill " + " ".join("--only " + _sh_quote(f"{x['file']}:{x['line']}"))`。設計的 `_choice_kill_cross_hint` 又寫了一遍同樣的字串拼法。
  - 100924 與 101047 把 `_sh_quote(...)` 外面再包 `_kill_esc(...)`,因為檔名來自專案。設計只過 `_sh_quote`,沒有 `_kill_esc`。
- 不一樣的地方:這是「另寫了專案已有的拼法」的同一類。可以把 `cross_left` 的元素存成帶 `file`、`line` 的小字典,逐行呼叫 `_choice_rerun_only([x])`,並補 `_kill_esc` 的處理。
- 判準:輸出等價,只是重複與消毒慣例不一致,不影響行為。
- file: `scripts/lumos:100913`
- file: `scripts/lumos:94161`
severity: minor
- blocking: 否

## F5:回退條件要人去翻帳,沒指到既有的 `gov --stats`

- spec 段落:〈回退〉第一條,以及〈治理帳〉讀端。
- 引句:「報表要不要分模組統計,不在這批」
- 鄰居:`lumos gov --stats` 的選擇點段是專案裡「從帳上讀回頭條件的數」的既有出口,`_render_gov_choice` 的 docstring 寫「RETIRE-IF 與 REVISIT 讀這些數」。`_gov_choice_count_verdict` 已經把跑不出結果依冒號前一段分類到 `c["nores"]`,設計加完排除條件後會自動多出「模組指令表」一類,而 `基準不綠沒跑` 本來就單獨有。〈回退〉第一條要數的「模組指令表」與「基準不綠沒跑」佔比,大半可以直接從那一段讀出。
- 不一樣的地方:設計沒有指到 `gov --stats`。`modules` 與 `cross_left` 都不在讀端白名單裡(22329 起的 `ck` 欄位),所以「帶 `modules` 的事件」「`cross_left` 大於 0 的 run 筆數」只能手翻原始帳。REVISIT 與〈回退〉的數法因此跟專案慣例(都經 `gov --stats`)不同。
- 判準:設計明說不改報表,屬已知取捨。差別只是回頭條件的取數方式,沒有行為差異。
- file: `scripts/lumos:21481`
- file: `scripts/lumos:22329`
severity: minor
- blocking: 否

## 逐項回應派工詞第 2、3 點

- 指令短雜湊:用 `_choice_sha`(sha256 取前 8 碼),函式與位數都有先例,一致。
- `pre: True`:見清單,一致。
- 截斷提示加引號、既有那句不加:不改既有那句的決定本身站得住(S6 確實釘它的輸出)。理由寫錯了位置,而且專案有慣例可依,見 F4。
- `redirect_stderr` 接走輸出:見 F3。
- 共用樹用 `ExitStack`:理由充分。
- 組標籤:「平台 X 模組 Y」與 17585、28311 逐字一致。
- `cross_left` 與 `_GOV_FIELD_TYPES`:事件型別與命名一致,但 facts 到父程序那一步見 F1。
- 乾淨檢查與未提交警告改用 `_dirty_non_bookkeeping`:呼叫形狀與回 None 的處理跟鄰居一致。
- 截斷提示改到標準輸出:時限路徑一致,中斷路徑見 F2。

## 附加段(固定席節點)

- Systems/guard-kill 的兩條 INVARIANT:
  - rc 優先序(survived→1、drifted/abort/error→2、弱證據不放行執行錯誤):設計不動 `cmd_guard_kill` 的判定與 rc 規則,只改分組、共用樹與逐列回呼多帶 `module`,不影響。
  - `--json` 成功跑完時 stdout 恰一行 JSON:設計不改輸出路徑,未提交警告仍走 `file=(sys.stderr if as_json else sys.stdout)`,不影響。
  - 但共用樹與 S6 的「一個位元都不變」要靠測試守住,不靠這兩條合約。
- 其餘計劃連結節點(規格閘、棧別提問表態閘、test-profile-multiplatform、代碼審修正關卡、reversibility-governance-ledger、兩篇 Issues):只供參考,附加段沒有列合約行,我判不影響合約。

最嚴重等級 major,blocking 共 1 條(F1)。
