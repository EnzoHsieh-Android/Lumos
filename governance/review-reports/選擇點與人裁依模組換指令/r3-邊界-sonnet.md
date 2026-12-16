severity: minor

整體判斷:這一輪新增或改過的預期值列大多造得出來,也能抓到錯誤的實作;我沒找到會做出錯行為的問題,只有五條表格與文字層級的小缺陷。我只抽查了 S12、S2、S3、S4、S9 的相關列,沒有逐列跑完 76 列。

**逐項核對結果**
- **共用工作樹(S12)**:程式現況對得上設計。每一組各開一棵樹的是 `with _isolated_worktree(...)` 那一段(`scripts/lumos:33812`),起點提交 `ghead` 是內嵌的 `git rev-parse HEAD`。「同名組排最後再加後面的平台」(S12 第 586 列)抓得到「沒用到樹的最後一組也要收樹」這個實作錯誤。「兩平台交錯」(第 588 列)也造得出來。
- **S2 斷路器列**:`_kill_merge_breaker` 的連續計數是逐鍵的(`scripts/lumos:35874`),既有測試 `t_choice_kill_merge_breaker` 的假腳本是「合併基準照綠、套壞法後才逾時」,做法對得上。
- **S4 `modules` 三列**:治理帳事件整份交給舊帳比對(`_choice_ledger_index`),`modules`、`reason`、`ts`、`verdict` 在同一筆事件裡,所以舊帳比對與〈回退〉的觸發條件(最近 7 天、帶 `modules` 的判定事件 10 筆以上、過半是模組指令表或基準不綠的跑不出結果)都數得出來。
- **S9**:簿記資料夾清單 `_BOOKKEEPING_DIRS` 的路徑帶尾斜線(`scripts/lumos:49145`)。`governance/` 已有追蹤檔時,`governance/review-reports/` 這類收攏路徑會被扣掉,整個 `governance/` 都沒追蹤時才不扣,所以 S9 的固定件與對照列成立。
- **〈回退〉五道確認指令**:`--list -k` 的輸出字樣與結束碼 0 對得上程式(`scripts/test_lumos.py:52839`);新增的八支測試名在現有測試檔裡沒有撞名;第 4、5 道的預期字樣對得上程式。
- **S10 檢查詞**:16 個詞我全部實際 grep,命中的檔數與行數都跟 spec 寫的相符。唯一的例外是 `還沒做到的`,它多命中一篇不相干的 `Verification/2026-09-12_推筆記認家落地.md`(標題「還沒做到的(誠實講)」),實作後歸不了零,但 spec 允許驗證紀錄留作歷史文件。
- **〈既有測試要翻的清單〉**:我抽查 10 支以上的處數,都對得上,例如 `t_choice_kill_merge_hang_breaker` 的 4 處 `mg.plats["kotlin"]` 加 2 處 `_kill_merge_breaker`、`t_choice_kill_merge_off_reasons` 的 4 條 `mg.plats ==`。「命中但不用改」的三支(`t_choice_kill_same_name_two_platforms`、`t_choice_cov_src_pkgs_edges`、`t_cs_choice_guard_same_lang_judge`)確實不用改。
- **「沒寫表的專案不變怎麼釘」與 `cross_left` 為 0 不寫**:判定可行,沒有問題。
- **`_sh_quote`**:實際是 `shlex.quote`,含空白、單引號、中文路徑都會正確加引號,S2 第 529 列的兩個預期值正確。

### F1 S12 第 582 列的替身造不出預期結果
severity: minor
blocking: 否
判準:預期值列照字面造不出來,屬預期值列問題,不是實作行為錯。
- **位置**:預期值表 S12「`_dirty_non_bookkeeping` 換成替身,第一次回 None、之後回空清單」那一列。
- **問題**:同一份 spec 規定未提交警告也改叫 `_dirty_non_bookkeeping(平台根, untracked=True)`(S9)。這個警告查詢在同平台第一組、還沒開樹之前就會執行,會先用掉替身的「第一次回 None」。第二組的乾淨檢查拿到空清單,判定乾淨而沿用,總共只開一棵樹,跟預期的「開了兩棵」不符。要造出預期結果,替身得依參數(樹路徑或 `untracked`)區分兩種呼叫,spec 沒寫。
- **佐證**:警告查詢只在 `(plat, proot) not in dirty_seen` 時於開樹之前執行。

引句:「第一次回 None(查不到),之後回空清單」
file: `scripts/lumos:33798` 同一平台的各組只查一次未提交警告,並且排在開樹之前。

### F2 S2 續跑快取檔名那一列抓不到「多算一格模組資料夾」
severity: minor
blocking: 否
判準:該列拿掉對應實作還會綠,沒有殺傷力。
- **位置**:S2 對 `checkoutOnly`、`cartOnly`、`appOnly` 算續跑快取檔名那一列。
- **問題**:「兩個模組組的檔名不同」用的是兩支不同名的測試。現行 `_cache_path` 的雜湊輸入就含測試名(`f"{plat}\n{name}\n{sig}\n{_CHOICE_COV_INIT_VER}"`),所以即使完全不實作「模組組多算一格」,兩個檔名也一定不同。這一列只能釘住「第二格為 None 時檔名不變」,釘不住 spec 說要防的情形:同一個測試名、同一份設定,只搬建置檔、換了模組。要有殺傷力,輸入得是同一支測試分別落在兩個模組時檔名不同。
- **佐證**:`_cache_path` 只用 `plat`、`name`、`sig`、`_CHOICE_COV_INIT_VER`。

引句:「三個都算得出檔名(不是 None:查測試指紋用的是平台名加測試名)」
file: `scripts/lumos:34536` `_cache_path` 的雜湊輸入已含測試名。

### F3 兩條「正向對照」照現有測試輸入寫不出來
severity: minor
blocking: 否
判準:spec 給的改法在現有測試輸入下無法成立,屬測試改法的文件缺陷。
- **位置**:〈既有測試要翻的清單〉四、`t_choice_kill_merge_isolate_solo` 與 `t_cs_choice_method_segment` 兩條。
- **`t_choice_kill_merge_isolate_solo`**:spec 說「查得到快篩真的判存活的那個壞法,沒有就斷言這個鍵存在於 `mg.survived`」。這支測試裡 g1 只守 b(不開快篩),g2 守 a、b、c(快篩通過但 b 被移出而補跑),兩個壞法都不會進 `mg.survived`,所以 `mg.survived` 是空字典。「鍵存在」的後備斷言會紅;而且這條斷言改鍵前就已經是永遠為真。要有殺傷力,得另加一個「整批快篩全綠」的壞法,spec 沒這樣寫。
- **`t_cs_choice_method_segment`**:spec 說「同一次呼叫裡該開合批編譯的那個平台 `("android", None) in got`」。現有輸入裡 `api`、`android` 兩個平台都是 `"compile_check": False`、`run_cmd` 是 `x {method}`,`_choice_kill_compile_plats` 回的集合是空的,沒有任何「該開的平台」。必須改輸入(android 要 `compile_check: True` 加 Gradle 形狀的 `run_cmd`),spec 沒提。
- **佐證**:`mg.survived.setdefault(c.plat, set())` 只在整批快篩全存活且沒有補跑列時才寫入。

引句:「同一個鍵底下查得到快篩真的判存活的那個壞法(那支測試裡有就用它;沒有就斷言這個鍵存在於」
引句:「同一次呼叫裡該開合批編譯的那個平台」
file: `scripts/lumos:35990` 只有整批快篩全存活才寫入 `mg.survived`。
file: `scripts/test_lumos.py:178849` 輸入裡兩個平台的 `compile_check` 都是 False。

### F4 截斷提示「同一個輸出流」的說法在中斷那一支不成立
severity: minor
blocking: 否
判準:文字與程式實況不符,不影響時限截斷那一支(S2 第 527 列只測它)。
- **位置**:〈選擇點端〉截斷時點名跨組沒到齊的行。
- **問題**:spec 把 `cross_left` 的收集條件寫成「被時限、中斷或看過停止截斷時」,又說提示印到跟「還有 N 個沒跑」同一個輸出流(標準輸出)。但 `_choice_kill_unrun_hint` 在 `interrupted` 時把「中斷:…還有 N 個沒跑(rc 2)」印到標準錯誤,只有時限那一支才印到標準輸出。中斷時跨組提示在標準輸出、它「緊接」的那一句卻在標準錯誤,兩者不在同一流。預期值表只釘時限那一支,中斷路徑的印法沒有任何列管。
- **佐證**:`interrupted` 走標準錯誤,`elif unrun:` 走標準輸出。

引句:「印到跟那一句同一個輸出流(標準輸出;設計審 r2 架構對齊席 F4)」
file: `scripts/lumos:99141` `interrupted` 時印到 `sys.stderr`;`scripts/lumos:99144` 時限那一支才印到標準輸出。

### F5 開跑前 Android 任務檢查的涵蓋範圍字面上比現況窄,可能破壞 S6
severity: minor
blocking: 否
判準:字面歧義,不確定程式要不要保留既有涵蓋範圍;不是已經做錯的行為。⚠ 交編排者定奪。
- **位置**:〈選擇點端〉開跑前的檢查,Android 任務檢查那一條的最後一句。
- **問題**:現行 `_choice_kill_precheck` 檢查 `guard["tests"]` 裡每個有守衛測試的平台,不管這次要跑的行是哪些(`scripts/lumos:100044`)。spec 改寫成「對這次要跑的行的守衛測試分到的每一個不同的組各叫一次」,字面上只涵蓋這次待跑行碰到的組。沒寫表的多平台專案,若某個同語言平台的 `run_cmd` 本來會被擋下,但它的測試這次沒守任何待跑的行,按字面實作就不再被擋,檢查範圍縮小,違反 S6「沒寫表的專案一個位元都不變」。S6 的對照測試用的設定與改動不會碰到這個角落。同一頁的 `{method}` 檢查寫的是「至少有一支守衛測試分到的每一組」(涵蓋全部守衛測試),兩處範圍不一致。

引句:「對這次要跑的行的守衛測試分到的每一個不同的組各叫一次(現在是每個平台一次)」
file: `scripts/lumos:100044` 現行迴圈走的是 `guard["tests"]` 全部測試的平台,不是待跑行的。

沒有附加段的圖譜節點需要另判:附加段列的兩條合約 `guard kill rc 優先序` 與 `guard kill --json 純度`,這份設計不影響。理由是引擎只改分組條件與回呼欄位,rc 的算法與 `--json` 成功時 stdout 恰一行的規則沒動,S6 也釘住 `--json` 輸出不變。

總結:最嚴重等級 minor,blocking 共 0 條。
