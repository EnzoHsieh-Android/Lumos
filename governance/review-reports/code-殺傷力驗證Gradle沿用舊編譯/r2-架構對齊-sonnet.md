severity: minor

## 1 測試輔助函式用了專案裡沒有的 `_t_` 前綴
severity: minor
blocking: 否
引句:「def _t_kill_run_disables_gradle_watch_body(m, d, flag, os):」
對照:`scripts/test_lumos.py:32264`、`:143326`、`:158545` 的既有拆法是 `_<主題>_body`,沒有 `_t_` 前綴。`^def _t_` 在整個測試檔只命中這次新增的三支。結構本身一致,都是外層 try/finally 加本體輔助函式。只有名字多了一個專案裡原本沒有的前綴。

## 2 `_kill_nowatch_problem` 回傳形狀跟同類判斷函式不同
severity: minor
blocking: 否
引句:「測試指令讓工具關不掉 Gradle 檔案監看 → 理由字串;關得掉、空的或不是字串 → None」
對照:`scripts/lumos:30647` 的 `_choice_cs_cmd_problem` 回「原因清單,空清單等於不擋」。呼叫端 `scripts/lumos:30691` 用 `whys = …; if not whys` 接它。新函式回「字串或 None」。呼叫端 `scripts/lumos:30818` 用 `nw_why` 配 `_kill_err_all`,後者的既有呼叫(`scripts/lumos:30809`、`:30849`、`:30854`)也都傳單一字串,所以這邊的用法是對的。只有回傳形狀跟名字最像的鄰居不同。

## 三問
1. **分層與依賴方向:對齊。**
   - 新碼都放在 `scripts/lumos` 同一層,沒有跨層直呼。
   - `_kill_run` 仍是所有呼叫端共用的入口。
   - `_cs_trx_run` 轉傳 `nowatch` 的寫法,跟它既有轉傳 `started` 的寫法一樣(`scripts/lumos:30340-30344` 的 `kw = {} if started is None …`,再加 `if not nowatch: kw["nowatch"] = False`)。
   - `cmd_guard_kill` 用既有的 `_kill_err_all` 加 `continue`,跟 `scripts/lumos:30809` 的「平台不在 config」那條同形。
   - 四個明寫 `nowatch=False` 的呼叫端是 `scripts/lumos:51215`、`:85659`、`:85917`,加上 `_cs_trx_run`。
2. **命名與錯誤處理:大致對齊,有上面兩條 minor。**
   - `_kill_nowatch_problem` 沿用 `_choice_cs_cmd_problem` 的做法:不切詞、在原始字串上找,用 `_CHOICE_CS_OPT_L/_R`(同一組常數),非字串或空字串回 None。
   - 常數 `_KILL_NOWATCH_FLAG`、`_KILL_NOWATCH_VARS` 用 `_KILL_*` 前綴,跟同檔 `_KILL_RUN_LIVE`、`_KILL_COMPILE_RE` 一致。
   - 錯誤記錄走 `_kill_err_all`,沒有新的日誌方式。
3. **第二種做法:沒有,修補也沒有引入。**
   - 語法樹掃描輔助函式 `_kill_nowatch_kw_sites(source)` 的形狀跟既有的 `_git_path_strip_sites(src, label)`(`scripts/test_lumos.py:51264`)、`_abs_join_sites(src)`(`:86001`)、`_cl_reason_kind_sites(src)`(`:92622`)同類。
   - 它在函式內 `import ast as _ast`,也跟既有寫法一樣。
   - 清暫存用 `tempfile.mkdtemp` 加 try/finally 的 `shutil.rmtree(..., ignore_errors=True)`,既有例子在 `scripts/test_lumos.py:174487`。
   - 本體拆成輔助函式的做法已有先例(`_runner_fanout_signal_handling_body`、`_ck_body`)。
   - 規則二多認引號前的反斜線,只是在原本的 regex 上加 `\\?`,沒有另起一套。

不對齊共 2 條,其中 major 0 條

我沒有建立臨時目錄,所以沒跑 `rm -rf`。
