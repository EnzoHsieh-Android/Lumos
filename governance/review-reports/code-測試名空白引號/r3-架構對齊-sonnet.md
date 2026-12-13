severity: major

這份 diff 有一條 major(第二種做法),一條 minor(修補後文字與行為對不上)。最近一次修補(35ce92aab)沒有新增結構上的不一致。

## 問 1:分層與依賴方向
對齊。
- 新函式 `_posix_fill_in_quote_context` 和 `_shell_escape_for_quote_state` 緊接在 `_run_cmd_expand` 之後,放在 scripts/lumos 同一區塊,位置和既有的 `_cmd_arg_quote`、`_name_filter_escape`、`_run_cmd_expand` 一樣。
- 呼叫方向沒變:`_choice_merge_cmd`(`scripts/lumos:31259`)、基準指令(`scripts/lumos:32420`)、過濾探針(`scripts/lumos:85638`)仍然都經 `_run_cmd_expand` 進來,沒有跨層直呼。
- 函式內用 `import shlex as _shlex`,和鄰居(`scripts/lumos:29955`)寫法相同。

## 問 2:命名與錯誤處理
大致對齊,有一處對不上。
- 命名:`_shell_escape_for_quote_state` 的動詞加名詞寫法和 `_name_filter_escape` 同型。`_posix_fill_in_quote_context` 的「fill_in」在專案裡沒有先例,不算問題。
- 審查出處註解:`(代碼審 code-測試名空白引號 r2)` 的寫法和既有 `(代碼審 …)` 註解一致。
- 錯誤處理:新函式沒有例外、沒有回傳錯誤,和 `_cmd_arg_quote` 一樣是純字串函式。

對不上的地方是 35ce92aab 新增的「反斜線緊接佔位符 → 寫成 `\\` 字面反斜線」這條規則。
- 它沒寫進 `_posix_fill_in_quote_context` 的 docstring,docstring 只列單引號、雙引號、都不在三種狀態。
- 筆記 PITFALL 修法欄也只說三種狀態、「一條規則涵蓋」,沒提反斜線這個例外。見 finding 2。

## 問 3:第二種做法
有一個。

「佔位符已在引號裡」在專案裡原本是兩種既有處理:
- `_lint_cmd_with_files`(`scripts/lumos:50021`)一律 `shlex.quote`,另用 `_lint_csv_quoted_alone`(`scripts/lumos:50131`)偵測「被引號單獨包住」並警告,不解析引號狀態。
- `_run_cmd_expand` 原本也是一律 `_cmd_arg_quote`,`_cmd_arg_quote` 的 docstring 明講是共用的唯一入口。

這份 diff 在 POSIX 上改成逐字元掃描引號狀態的狀態機,而且只有 POSIX 走新路:Windows 分支仍是 `cmd.replace(...)` 加 `_cmd_arg_quote`。結果是:
- 同一個 `{python}`、`{method}` 佔位符,POSIX 與 Windows 的規則不同。Windows 上 `'{python}'` 的疊引號問題仍在。
- 同檔還有 `--init-script` 和 `-PlumosCov…`(`scripts/lumos:92390-92391`)仍走舊的 `_cmd_arg_quote`,和新規則並存。
- `_choice_merge_shape`(`scripts/lumos:31223-31246`)另有一套靠奇偶數判斷的引號檢查,是第三種寫法。它是前置條件檢查而不是解析器,所以我不把它單獨列為 finding。

鄰居本身也不一致(lint 是警告、run_cmd 原本是一律包引號),所以「該不該統一」要請編排者判。

### finding 1:佔位符引號處理出現第二套做法
引句:「cmd = _posix_fill_in_quote_context(cmd, "{method}", esc)」
審材外對照:file: `scripts/lumos:50021`(lint 佔位符一律 shlex.quote)、file: `scripts/lumos:50131`(偵測引號包住並警告)、file: `scripts/lumos:29952`(`_cmd_arg_quote` 原為共用入口)、file: `scripts/lumos:92391`(仍走舊規則)
severity: major
blocking: yes
⚠ 說明:鄰居本身不一致,請編排者裁。若判為刻意分平台的設計,可降為 minor,並在 `_run_cmd_expand` 註明 Windows 為何不跟進。

### finding 2:反斜線規則沒進 docstring 和筆記
引句:「單引號、雙引號、都不在三種;Windows 照舊」
審材外對照:file: `scripts/lumos:29982`(`_posix_fill_in_quote_context` 的 docstring 同樣只列三種狀態)
severity: minor
blocking: no

不對齊共 2 條,其中 major 1 條。
