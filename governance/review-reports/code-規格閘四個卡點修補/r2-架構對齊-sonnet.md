severity: clean

三問都對齊,沒有不一致的地方。

## 問 1:分層與依賴方向——對齊
- 新函式 `_cmd_new_code_blocked`(`scripts/lumos:36371`)放在 `cmd_new`(36383 之後)正上方。命名和位置,與 `_cmd_signoff_expected`(18345)、`_cmd_append_locked`(`_cmd_append_locked` 的 lands_in 擋下寫法)這類 `_cmd_<動詞>_<細節>` 輔助函式一致。
- 呼叫方向沒變:`cmd_new` 呼叫 `_about_code_path(env, c, with_kind=True)`(36415),再呼叫 `_cmd_new_code_blocked`,最後回 rc 2。
- `_cmd_new_code_blocked` 本身不回 rc,只印訊息,由呼叫端 `return 2`。這和 append 那邊 `_append_about_code_value`(34790)印完回 None、再由 `_cmd_append_locked` 回 2 的分工一樣。
- 沒有跨層直呼。`_about_code_path` 拆成 `_about_code_path_kind` 本體加薄包裝後,lint 呼叫端 `_nl_rule_about_code`(13069)用兩值回傳,簽名沒變。

## 問 2:命名與錯誤處理——對齊
- 擋下訊息:`擋下:--code {err},沒建檔` 走 stderr。這和 `cmd_new` 其他擋下(例如 `--code 只有 system…`)的前綴、收尾和 `file=sys.stderr` 都一樣。
- 「先規格後登記」那句直接用常數 `_ABOUT_CODE_SPEC_FIRST_HINT`(34737),new 和 append(34797)共用同一句。
- 重下指令印在 stderr,順序也沿用前一版。

## 問 3:第二種做法——沒有,反而收掉了一個
- 修補前 `cmd_new` 裡有內嵌的 `import shlex as _shlex` 加 `_shlex.quote`。修補後改走既有的 `_sh_quote`(468),和 `_sh_quote` 在 15676、16216、16944、17846 等處的用法一致。這是把第二種引號做法去掉。
- 把指令寫成 `--code=值` 的單一 argv 項,專案裡已有先例:`_drift_sh("--name=" + n)`(64623)、`--only=`、`--diff=`、`--branch=`(85206、85208、85209)。`_choice_shard_cmd` 的 docstring 也寫明理由,和這次「值開頭是 `-` 會被當成旗標」一樣。
- 專案裡另有 `_drift_sh`(64591)、`_kill_cmd_arg`(28281)、`_cmd_arg_quote`(29009)。它們各有特殊需求:中文不加引號、減號開頭不印、Windows 引號。這份 diff 沒新造輪子,選的是最通用的 `_sh_quote`。
- 「把多個錯誤收齊一次印完」是 new 的新行為,但沒有另立機制。它用的是「收進 list、迴圈印、回 2」的直白寫法。
- `_gate_event_or_warn` 的呼叫(16952,`hard=True, nodes=[rel]`)簽名和 58806、61864、65657 的用法一致。

不對齊共 0 條,其中重大 0 條。

最嚴重 severity:clean;blocking 共 0 條
