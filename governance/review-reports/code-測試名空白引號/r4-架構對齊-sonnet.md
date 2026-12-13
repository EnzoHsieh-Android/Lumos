severity: minor

整體判斷：這個分法寫清楚了，範圍界線也跟程式對得上，沒有 major。只有一條說明字串過時的 minor。

## 問 1　分層與依賴方向

**對齊。** 沒有跨層直呼。
- 新碼 `_posix_fill_in_quote_context` 和 `_shell_escape_for_quote_state` 緊接在 `_run_cmd_expand` 之後（`scripts/lumos:29988`、`scripts/lumos:30024`）。跟鄰居 `_cmd_arg_quote`（`scripts/lumos:29952`）、`_name_filter_escape`（`scripts/lumos:29939`）同層，都是模組層私有函式。
- 呼叫方向是單向的：`_run_cmd_expand` 呼叫 `_posix_fill_in_quote_context`，再呼叫 `_shell_escape_for_quote_state`，沒有反向。
- 所有讀 `run_cmd` 的呼叫端仍只走 `_run_cmd_expand` 這個唯一入口：
  - 逐支與基準：`scripts/lumos:32428`、`scripts/lumos:32474`
  - 合併指令：`scripts/lumos:31267`、`scripts/lumos:31269`
  - 合約測試閘與過濾探針：`scripts/lumos:85646`、`scripts/lumos:85881`
  - 覆蓋分析：`scripts/lumos:92398`
- repo 裡沒有別處直接替換 `{method}` 或 `{python}`。我查過 `scripts/lumos` 的 `.replace("{...}")` 呼叫，只剩 `scripts/lumos:29974` 和 `scripts/lumos:29982` 的 Windows 分支，仍在 `_run_cmd_expand` 內。
- `_choice_merge_shape` 和 `_choice_merge_cmd` 把含 `{method}` 的那一段交回 `_run_cmd_expand`（`scripts/lumos:31267`）。引號狀態從那一段的開頭重新算，而該段的引號已先檢查成對（`scripts/lumos:31249`），所以兩邊一致。

## 問 2　命名與錯誤處理

**大致對齊，有一條 minor。**
- 命名：函式前綴 `_`，docstring 的標註格式是「（代碼審 …）」，都跟鄰居相同。
- 錯誤處理：新函式不丟例外，沒有日誌，跟 `_cmd_arg_quote`、`_name_filter_escape` 一樣是純字串函式。
- 說明與行為一致：
  - `_run_cmd_expand` 新 docstring 列了三種情境：POSIX 照引號狀態、Windows 用 `_cmd_arg_quote`、工具自接的參數（`--init-script`、`-PlumosCov…`）用 `_cmd_arg_quote`。
  - 這三項對得上 `scripts/lumos:29974`、`scripts/lumos:29984`、`scripts/lumos:31268`、`scripts/lumos:92398`、`scripts/lumos:92399`。
  - `_cmd_arg_quote` 的 docstring（`scripts/lumos:29954`）也已改成「POSIX 上前兩者改照引號狀態跳脫」。
  - 筆記裡新增的 WHY 行（Systems/test-profile-multiplatform，在 repair patch 第 39 行起）有 `[出處]`、`[因]`、`[不選]`、`[代價]`、`[test]` 五欄，格式齊全。

**finding 1：`_choice_merge_cmd` 的 docstring 現在容易誤讀。**
- 引句：「init(事件初始化腳本路徑)有給時,接在 --tests 段之後、原字串其餘部分之前插「 --init-script <路徑>」,引號照 _run_cmd_expand 那套(第四段計劃做法 1)。」
- 對照：``file: `scripts/lumos:31265` `` 寫「引號照 _run_cmd_expand 那套」。
- 實際行為：``file: `scripts/lumos:31268` `` 的 `--init-script` 用的是 `_cmd_arg_quote`，不是引號狀態那套。
- 對照：``file: `scripts/lumos:29969` `` 的新 docstring 已寫明「合併指令的 --init-script …照舊用 _cmd_arg_quote」。
- 問題：以前 POSIX 全用 shlex，所以「照 _run_cmd_expand 那套」成立。這次修補後 `_run_cmd_expand` 在 POSIX 變成看引號狀態，這句就跟另一份 docstring 打架。
- 結構是對的，只是說明字串過時。
severity: minor
- blocking: no

## 問 3　第二種做法

**有第二種做法，但界線寫明了，不判 major。**

- 第二種做法是「看引號狀態跳脫」，對上 lint 的「一律 `shlex.quote`，被單獨包住就警告」。寫明界線和理由的地方有兩處：
  - 程式：``file: `scripts/lumos:29965` `` 到 `scripts/lumos:29969` 的 `_run_cmd_expand` docstring。
  - 筆記：test-profile-multiplatform 新增的 WHY 行，寫了 `[因]`（init 骨架已發出 `--tests '*{method}'`，萬用前綴必須跟名字在同一個詞裡）、`[不選]`（lint 的一律引號）和 `[代價]`（不認 `$(...)`、`$'...'`、反引號）。
- 引句：「POSIX:照佔位符在樣板裡的引號狀態跳脫(_posix_fill_in_quote_context)。不學 lint 指令 {LINT_FILES_CSV} 那套」
- 範圍界線跟程式一致：
  - `{python}` 與 `{method}` 走「看狀態」，POSIX 才用，Windows 仍走 `_cmd_arg_quote`。
  - `{LINT_FILES}`、`{LINT_FILES_CSV}`、`{LINT_SARIF_OUT}` 走一律 shlex（`scripts/lumos:50029`、`scripts/lumos:50160` 起的 `_lint_cmd_with_files`）。
  - 工具自接的參數走 `_cmd_arg_quote`。
- 我沒找到第三類「同一類佔位符」漏掉。repo 裡使用者可填的指令佔位符只有這兩組。
- 說明的缺口（nit 級，不另列 finding）：
  - `{LINT_SARIF_OUT}` 沒被點名。但它屬 lint 那組，新說明用「lint 的佔位符」帶過，讀者可以推得出來。
  - 筆記的 `[不選]` 欄位只舉了 `LINT_FILES_CSV` 和 fzf，沒舉 `LINT_SARIF_OUT`，可以順手補，不阻擋。
- 修補段（35ce92aab 到 21120bdf6）沒有新增第二種做法。它只在同一個掃描器內加了「單引號外反斜線緊接佔位符」的規則，並在 `_posix_fill_in_quote_context` 的 docstring 寫明（單引號內的反斜線本來就是字面，所以不處理）。測試也補了單引號內的案例。
severity: clean
- blocking: no

不對齊共 1 條，其中 major 0 條。
