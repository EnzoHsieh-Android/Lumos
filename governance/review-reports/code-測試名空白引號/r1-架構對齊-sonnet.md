severity: minor

審查範圍:`/tmp/code-測試名空白引號-r1.patch` 裡的 `scripts/lumos`,測試檔只掃了名稱。

## 1. 分層與依賴方向

對齊。

- 新增的 `_posix_fill_in_quote_context` 和 `_shell_escape_for_quote_state` 放在 `_cmd_arg_quote`、`_run_cmd_expand` 旁邊,同一個「測試指令字串展開」區塊。
- 呼叫方向是 `_run_cmd_expand` → 新函式 → `_shlex.quote`。所有讀 `run_cmd` 的呼叫端(guard kill、合約閘、過濾探針、`_choice_merge_cmd`)仍只經 `_run_cmd_expand`,沒有人繞過它直呼新函式。
- 新函式內才 `import shlex as _shlex`,跟 ``file: `scripts/lumos:29955` `` 的 `_cmd_arg_quote` 一樣。
- 沒有跨層直呼。

severity: clean
blocking: no

## 2. 命名與錯誤處理

大致對齊,有一處不一致。

- 命名:函式用底線開頭加動詞片語,docstring 開頭寫「為什麼」並附日期出處,跟 ``file: `scripts/lumos:29939` `` 的 `_name_filter_escape` 一致。
- 錯誤處理:純字串函式,不丟例外、不印日誌,跟 `_cmd_arg_quote` 一致。
- 不一致處:`_cmd_arg_quote` 的 docstring 說它被「`_run_cmd_expand` 的 {python}、{method} 與合併指令的 --init-script 共用」。這份 diff 之後,POSIX 上 `{method}` 不再走 `_cmd_arg_quote`,只剩 Windows 分支走它,docstring 沒跟著改。`_run_cmd_expand` 自己的 docstring 寫「{method} = 測試名(照舊用 shell 引號)」,也變得不精確。這是註解不同步,結構沒問題。

引句:「_run_cmd_expand 的 {python}、{method} 與合併指令的 --init-script 共用這一支(代碼審 code-選擇點變異加速第四段 r1 架構對齊)。」
這句是審材外的既有 docstring,出處 ``file: `scripts/lumos:29954` ``。diff 沒有動它,是 diff 讓它過期。

severity: minor
blocking: no

## 3. 第二種做法

repo 裡沒有「在原字串上、依位置判斷引號狀態再替換」的既有工具,所以新函式本身不算重寫既有工具。

- 既有的 shlex 切詞(`_detekt_split_segments`、`_detekt_walk_segments`、`_gradle_task_list`)是把字串切成詞給人讀,不能原位寫回,職責不同。
- 既有的 `_revisit_quote_states` 處理的是中文引號,跟殼層無關。

有兩處值得編排者看,都不到 major。

**(a) 同檔出現兩套引號配對的判法。** `_choice_merge_shape` 用 `seg.count("'") % 2 or seg.count('"') % 2` 判引號是否成對,不認反斜線,也不認「單引號裡的雙引號」。新狀態機則認反斜線與巢狀引號。兩者在 `"it's"` 這類片段上會得出不同的引號狀態。`_choice_merge_cmd` 是把 `shape["seg"]` 交給 `_run_cmd_expand`,所以這兩套判法會接力。目前不會因此出錯,因為 shape 的奇偶檢查更嚴,只會多擋、不會漏放。但以後有人改其中一邊,要記得另一邊。這是「兩套判法並存」,不是「兩套做法互相取代」,所以不判 major。⚠ 兩套並存是否要統一,請編排者裁。

引句:「seg.count("'") % 2 or seg.count('"') % 2」
審材外,出處 ``file: `scripts/lumos:31230` ``。

**(b) `{python}` 與 `{method}` 的引號處理分了家。** `{python}` 仍一律走 `_cmd_arg_quote`(POSIX 上是 `shlex.quote`,不看所在的引號狀態)。只有 `{method}` 走新的狀態感知路徑。若 `run_cmd` 把 `{python}` 寫在引號裡,會重現同一個「引號互相抵消」的毛病。實務上骨架沒這樣寫,所以只是潛在不一致,不是這次的回歸。

引句:「cmd = cmd.replace("{python}", _cmd_arg_quote(exe))」
審材外,出處 ``file: `scripts/lumos:29967` ``。diff 沒動這行。

severity: minor
blocking: no

## 結論

不對齊共 2 條(第 2 問的 docstring 過期、第 3 問的兩套引號判法與 `{python}` 不一致),其中 major 0 條。

另有 1 個 ⚠ 交編排者:(a) 的兩套引號配對判法要不要統一。
