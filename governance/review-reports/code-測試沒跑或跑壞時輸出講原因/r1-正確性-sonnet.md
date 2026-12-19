severity: minor

整份 diff 逐 hunk 讀完。我找不到會做出錯的行為、破壞合約或損壞資料的問題,只有兩條輸出措辭上的 minor。有幾處我實際載入 `scripts/lumos` 餵邊界輸入跑過,結果寫在後面。

## Findings

### F1 選擇點推送閘放行時,「都有處置」把沒抽中的存活行也算進去
severity: minor
blocking: 否
file:line: `scripts/lumos:103891`(`_choice_push_verdict` 新增的 else 分支)
引句:「選擇點:要處置的 {_n} 行都有處置(測試殺掉、逐行放行或人裁寫回),這一道放行」
依據: file: `scripts/lumos:103500`

失敗場景:
- 某檔有 10 行存活,回報上限 `cap` 只抽中 3 行,那 3 行都已處置,所以 `bad` 為空。
- 其餘 7 行在 `_choice_push_judge` 裡進 `unpicked`,沒有任何測試殺掉、也沒有放行。
- else 分支的 `_n = sum(1 for x in res["lines"] if x["status"] in ("mutant", "not_unique"))` 把這 7 行也算進去。
- 終端先印「另有 7 行存活沒抽中……這次不要求」,緊接著印「要處置的 10 行都有處置(測試殺掉、逐行放行或人裁寫回)」。
- 這句話跟實際判定相反:那 7 行並沒有被處置,只是這次不要求。
- 判定本身不受影響,只是新印的放行說明講錯數字與原因。
- 改法:`_n` 扣掉 `len(unpicked)`,或把句子改成「要求處置的行都有處置」。

### F2 `_cl_say_bound` 在 code-loop check 路徑把「另有 N 支沒跑」印兩遍
severity: minor
blocking: 否
file:line: `scripts/lumos:107183`,綠與紅的 reason 在 `scripts/lumos:92908` 一帶
引句:「_cl_say_bound_extra(bt, sys.stderr if _st == "red" else sys.stdout)」
引句:「"reason": f"受波及合約測試 {ran} 支全綠(跑 {secs}s、算 {_calc}s)" + _nc_note」
依據: file: `scripts/lumos:92908`

失敗場景:
- 輸入是一次推送裡有一個平台沒設 `run_cmd`,所以 `_nocmd` 非空,結果是綠(紅同理)。
- 綠與紅的 `reason` 都已經接上 `_nc_note`,內容是「;另有 N 支沒跑——…」。
- `_cl_say_bound` 先印 `受波及合約測試:{reason}`,這行就含了那句。
- 接著新加的 `_cl_say_bound_extra` 又印一行「提醒:受波及合約測試另有 N 支沒跑——…」。
- 同樣的資訊出現兩次。
- 手動的 `cmd_bound_tests` 綠分支自己組句子、不印 `reason`,不會重複。
- 新增的這一行在 code-loop check 路徑是多餘的。

## 逐題核對

- **邊界(50 筆、200 字、600 字)**:
  - `_kill_fail_why` 我餵了空輸出、全空白、只有控制字元、3MB 單行、100 萬個 `\x1b[`、20 萬行 FAILED。
  - 都沒當掉、都在 0.12 秒內回來,長度不超過 `_KILL_WHY_MAX`=600。
  - 空輸出回「(沒有輸出)」。
  - 全控制字元的輸出被 `_kill_esc` 轉成 `\\u0000` 樣子,不會把原始控制字元帶進終端或帳。
  - `module_runs` 剛好 50 項不寫 `module_runs_more`,超過才寫。
  - `_choice_base_red_why` 用 30 組、avail=293 跑過,結果 279 字,尾巴是「另有 26 組基準不綠」,沒有被後面的 `[:avail]` 截掉。
- **`_gradle_ran_nothing`**:
  - 用 `> Task :a:test FAILED` 加 No tests found,回 True。
  - 用 `FooTest > bar FAILED` 加 No tests found,回 False,真紅不會被翻成沒跑。
  - 帶 ANSI 色碼的 PASSED 行也算有結果,回 False。
- **`_RAN_EVIDENCE` 遮蔽**:`kotlin-junit`、`java-junit` 都沒有 `count_re`,所以新的 Gradle 分支走得到,不會被 Python 那一支遮住。
- **`_cs_why.module_runs`**:`_cs_why` 在 `scripts/lumos:92809` 一律是 `_BtReasons`,直接取屬性不會 AttributeError。
- **`_mr` 取指令**:`p_[3][0][1]` 是去重鍵的指令,三格、兩格兩種 `how` 都處理到。
- **`hard=not advisory`**:`("bound-tests", "unfilterable")` 不在 `_GOV_LOCAL_PAIRS`,所以不改變分流。讀帳端只用 `hard` 決定顯示「硬擋/軟」,舊帳的 `hard:false` 與新帳 `hard:true` 兩種都讀得懂。
- **`base_red_why`**:已登記在 `_GOV_FIELD_TYPES`(str)。`aborted` 的元素與 `p["rows"]`、`self._gk` 的鍵是同一種 `(平台, 測試名)`,對得上。
- **(a) 消毒**:
  - 測試輸出摘錄都經 `_kill_esc` 和 `_kill_mask_paths`,指令字串經 `_out_clean`。
  - `_cl_say_bound_quiet` 印的 `reason` 沒再消毒。內容是使用者自己的 `--note` 或工具自己組的句子,單人威脅模型下不構成問題。
- **(b) 放行行**:
  - `_choice_push_switch` 的「還沒到生效日」只在 `not on and not said` 才印。`not on` 必然代表生效日在今天之後,說法正確。
  - `_cl_say_lint_quiet` 只在 off、no-config、no-files 三態印。
  - `_cl_say_bound_quiet` 只在 skipped、range-unavailable、whole-suite-deferred 和零覆蓋幾種狀態印。
  - 唯一說反的是 F1。
- **(c) 三種回傳**:
  - `module_cmds_unproven` 只在 unfilterable 帶。
  - 紅、綠、unfilterable 三處都印依模組那一行。
  - 沒有模組表時 `_bound_module_runs` 回 `{}`,輸出跟舊版逐字相同。
- **(d) 新舊帳讀取**:
  - 新增的 `modules`、`modules_truncated`、`base_red_why` 是新欄位,舊讀者會忽略。
  - 新程式讀舊帳時用 `.get`,缺欄位不會壞。
  - `modules` 在 bound-tests 事件是 dict 清單,choice 事件是二層清單。
  - 讀 choice 事件 `modules` 的地方(`scripts/lumos:99348`)是在 choice 事件範圍內,沒跨 gate 混讀。
- **pre-push**:
  - `_cl_ok_forward_re` 加了「新增告警閘」。
  - 選擇點那幾行走 spec-gate `--push-check` 的全量轉印(`scripts/hooks/pre-push:624`,`tee ... >&2`),不靠這條正則,不會被濾掉。
- **manifest**:這次改動的行沒有 manifest 命中。落在附近的只有 `_run_bound_tests`、`_bound_tests_check`、`cmd_bound_tests` 等整支函式的 ruff 複雜度(C901),都是既有的,屬機械已查類別,席位不報。
- **圖譜鏡頭**:派工詞說這次沒附固定席節點,照指示不補算,所以沒有節點可逐條答。

我沒寫任何檔案,已跑 `rm -rf /tmp/lumos-seat-work/code-測試沒跑或跑壞時輸出講原因/正確性-sonnet` 刪掉自己的臨時目錄。

severity: minor
