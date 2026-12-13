severity: minor

## 1 `_kill_run` 內部預設改環境，與鄰居「由呼叫端經 extra_env 傳」不同
severity: minor
blocking: 否
引句:「def _kill_run(cmd, cwd, timeout, keep_re=None, started=None, merge=None, keep_max=20, extra_env=None, nowatch=True):」
對照:file: `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos:30089`(`_kill_run` 其餘選填參數都是 None 或不動作的預設)、file: `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos:30340`(`_cs_trx_run` 由呼叫端組好環境,再經 extra_env 傳進 `_kill_run`)。

1. 分層與依賴方向:對齊,但有一處偏離。呼叫方向沒變,仍是呼叫端到 `_kill_run`,也沒有跨層直呼。偏離的是這個通用執行函式現在自己認得 Gradle 專屬的 `JAVA_OPTS` 和 `GRADLE_OPTS`。鄰居的做法是 `_kill_run` 只負責合併 `extra_env`,技術棧專屬的環境由呼叫端組好再傳入。
2. 命名與錯誤處理:大致對齊。`nowatch` 的命名和既有選填參數同風格,錯誤也不是用例外回傳。唯一不同是方向相反:它預設為真、不傳就會改環境,其他選填參數不傳都不動作。docstring 已特別註明這一點,但接手的人仍要記得有四處要明寫 False。
3. 第二種做法:環境注入現在有兩條路。一條是呼叫端經 `extra_env` 傳,另一條是 `_kill_run` 內部預設改寫。我因為結構還是單點、docstring 也寫明了,只判 minor。這算不算「第二種做法」鄰居本身沒有定論,交編排者裁(⚠)。

## 2 `_kill_nowatch_problem` 的位置與回傳形狀跟同族檢查函式不同
severity: minor
blocking: 否
引句:「def _kill_nowatch_problem(run_cmd):」
對照:file: `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos:30647`(`_choice_cs_cmd_problem` 回「原因清單」,空清單表示不擋)、file: `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos:30644`(`_CHOICE_CS_OPT_L/_R` 與判測試指令的函式放在同一區塊)。

1. 分層與依賴方向:對齊。它沿用既有的 `_CHOICE_CS_OPT_L/_R` 整詞界,沒有自創邊界規則。位置不同:新函式放在 `_cs_trx_run` 前面(約 30308),`_choice_cs_cmd_problem` 在 30647,兩者相距三百多行。
2. 命名與錯誤處理:不完全對齊。鄰居回 `list[str]`,這個回 `str|None`。鄰居的非字串輸入會回「run_cmd 要是一整條字串」的原因,這個非字串或空字串一律回 None,理由是由呼叫端既有檢查擋。鄰居的正規表達式不用 `re.I`,這個用了(但第③項的 `JAVA_OPTS` 檢查沒用)。命名前綴也不同:`_kill_*` 對 `_choice_cs_*`。
3. 第二種做法:判測試指令用的還是同一套整詞界與「不解析 shell」的原則,記錯誤用的也是既有的 `_kill_err_all`(file: `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos:30818`,與 30809、30849、30854 同寫法)。沒有第二套做法。另一處不同是檢查接線:鄰居是 `_choice_cs_precheck`(只管選擇點,擋下時印多行訊息並結束),這支則內嵌在 `cmd_guard_kill` 的平台迴圈裡,記成整組 error 後 `continue`。這是 guard kill 內部既有的做法,不算偏離。

## 3 測試與其餘對照(對齊)
這部分沒有 finding。

1. 分層與依賴方向:對齊。測試用 `_load_lumos_module`、`check`、`_mk_attr_env`,與 `t_choice_kill_shard_env_not_inherited` 同類。替身用 `m._kill_run = ...` 加 `finally` 還原,這在同檔測試也很常見。
2. 命名與錯誤處理:對齊。`t_kill_*` 的命名與 `[S1]` 這類標籤的 docstring 寫法,和同檔其他測試一致。
3. 第二種做法:`_cs_trx_run` 只在 False 時轉傳 `nowatch`,寫法照搬 `kw = {} if started is None else {"started": started}`(file: `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos:30340` 附近)。`_lint_project_run_one`、`_bound_tests_filter_probe`、`_run_bound_tests` 的四處明寫 `nowatch=False` 屬於既有的關鍵字參數寫法。

不對齊共 2 條,其中 major 0 條

清理:我沒有建立任何臨時目錄,所以沒有跑編排者給的 `rm -rf` 指令。
