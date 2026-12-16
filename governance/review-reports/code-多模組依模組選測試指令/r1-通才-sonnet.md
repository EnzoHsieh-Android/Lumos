severity: minor

整份 1288 行 diff 讀完,也追了呼叫端:`_run_bound_tests` 的兩個呼叫端、`cmd_guard_kill` 裡 `plats` 刪掉後有沒有殘留引用、`cmd_loop_fix_check` 的 `pdata` 來源、`_situation_rule_kill` 的 `platform` 變數、`_redbase_collect`、旁路字典 `reasons` 的讀者。用 `python3.14` 載入工作樹的 `scripts/lumos`,在臨時 Gradle 小專案上實跑。沒有找到會做出錯誤行為或破壞合約的洞,只有兩條 minor。

### g1 module_cmds 的鍵不是字串時,load_platforms 會丟 TypeError,跟「不丟例外」的設計說明不符
`_module_cmds_check` 的說明與 `load_platforms` 的註解都寫明「表有錯不丟例外」。但 `for k in sorted(table):` 對混了非字串鍵的物件會直接丟 TypeError。
- 觸發條件:呼叫端傳進來的記憶體 `cfg` 字典,鍵不是字串。
- 影響範圍:從 `.lumos/config.json` 讀出來的 JSON 鍵一定是字串,走不到這裡。
- 實際代價:`load_platforms` 這條新路徑上,還有一個沒被「寫壞只記 `module_cmds_error`」接住的輸入。
- 呼叫端的接法不一:`_kill_cfg_load` 接 `Exception`;`_run_bound_tests` 只接 `ValueError`,`TypeError` 會讓合約測試閘當機。這正是設計說明想避免的「寫壞一個字就把閘關掉」。

引句:「    for k in sorted(table):」
severity: minor
blocking: 否
依據: repro: 對 `load_platforms` 傳 `cfg={"platforms":{"android":{"profile":"kotlin-junit","root":".","run_cmd":"echo b {method}","module_cmds":{1:"x","core/money":"y"}}},"default_platform":"android"}`
```
{1: 'x', 'core/money': 'y'} EXC TypeError '<' not supported between instances of 'str' and 'int'
```

### g2 共用查法的快取每個呼叫端各建一份,同一次執行會把整棵測試樹重掃好幾次
`_module_cmd_items` 在有表的平台上第一次查時,會走 `_platform_name_files`,它對平台根下所有測試檔做 `os.walk` 加讀檔加正規式比對。
- 規格閘:`_spec_gate_runnable` 自己建一份 `_ModuleCmdCache`,接著 `_spec_gate_judge_items` 進 `_run_bound_tests` 又建一份。同一個平台的索引在一次規格閘裡建兩次。
- 推送前合約測試閘:`_bound_tests_check` 把 `_mc_cache` 給延後判斷與過濾探針共用,但 `_run_bound_tests` 簽名沒有收快取的參數,內部另建一份,所以仍是兩次。
- 浪費的是檔案讀寫與正規式比對,大型多模組專案越大越明顯。
- 更簡單的做法:`_run_bound_tests` 加一個選填的 `cache=None` 參數,三個呼叫端把自己那份傳進去。簽名要不要動需要作者評估(`_run_bound_tests` 的說明寫過簽名一動會被新增告警閘當成新的)。
- 只影響有 `module_cmds` 的專案,沒表的專案不讀任何檔。

引句:「    plan, jobs, coll_cache, mc_cache = [], {}, {}, _ModuleCmdCache()   # mc_cache:共用查法的快取,這次呼叫一份(不在逐支迴圈裡建)」
severity: minor
blocking: 否
依據: file: `scripts/lumos:17455`(`_spec_gate_runnable` 的 `cache, nocmd, mods = _ModuleCmdCache(), set(), set()`)與 `scripts/lumos:88491`(`_bound_tests_check` 的 `_mc_cache`)

### 固定席筆記逐條判定
這次沒附固定席節點(鏡頭計算超時),沒有可逐條判的筆記。

我另外對照了本鏡頭的核對點,結果如下:
- **沒表的專案行為**:`_module_cmd_items` 在沒表時回 `[(None, run_cmd, False, ())]`、不讀檔。`_run_bound_tests` 的每一項流程(沒指令、整套或單支、撞名、去重)與改前等價。兩處回傳形狀改動(`load_platforms` 最上層多 `derived`、平台資料多 `module_cmds`)我用 `grep "load_platforms("` 看過走訪平台鍵的地方,沒有序列化或整份比對受影響。
- **detail 尾巴**:`_run_bound_tests` 在表內單模組時,會在綠或紅的 detail 後多接「;模組 x」。我搜過 `"whole-suite"`,沒有任何地方拿 detail 做等號比對。
- **多項合成時失去標記開頭**:同名測試在多個表內模組時,合成後的 detail 以「同名測試在…」開頭,`_spec_gate_verdict` 用 `startswith` 認標記就會認不出。但撞名標記只出現在字串標題型 profile,模組指令表只收 Gradle profile,走不到,所以不列。
- **殺傷力驗證**:`cmd_guard_kill` 刪掉的 `plats` 之後沒有殘留引用。分組階段不寫結果列、`res.pop("module")` 的順序也沒問題。
- **人裁提示**:`_situation_rule_module_gap` 用的 `platform` 與 `test` 在 `_situation_rule_kill` 簽名內。建議文字提到的 `lint-waive choice:<檔>:<行>` 格式與程式裡既有的字串一致。
- **跨檔重用**:`_gradle_build_dirs_fs` 與 `_gradle_has_build` 已把 `_gradle_module_candidate` 的重複邏輯收掉,沒有新的重做。
- **效能**:60 個模組的表,`load_platforms` 平均約 5ms,可以接受。
- **慣例**:CLAUDE.md 裡逐字可引、又能指到 diff 某一行違反的條款,我沒找到。圖譜寫回與「每支檔有家」屬於整個提交,不在這份只含 `scripts/lumos` 的包裡,這一席判不了。

共 2 條、blocking 0 條、最高等級 minor
