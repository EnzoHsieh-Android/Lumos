severity: minor

整體判斷:這份 diff 沒有「第二種做法」和跨層直呼。找到 2 條 minor,都只是文字或規則寫法跟鄰居不齊。

## 1. 分層與依賴方向:對齊

- 新增的 `_posix_fill_in_quote_context` 和 `_shell_escape_for_quote_state` 放在 `_run_cmd_expand` 正下方。它們是純字串函式,只用 `shlex`、不碰檔案和 git,也沒有往上呼叫別層。對照 ``file: `scripts/lumos:29939-29957` ``(`_name_filter_escape`、`_cmd_arg_quote`),一樣是小工具函式一支接一支。
- 呼叫方向沒變:所有讀 `run_cmd` 的地方都經 `_run_cmd_expand`,例如 `scripts/lumos:30892`、`31255`、`31702`、`85632`、`85867`、`92384`。新函式只被 `_run_cmd_expand` 呼叫(`scripts/lumos:29971`、`29978`),沒人繞過它直呼。
- 函式內才 `import shlex as _shlex`,和本檔慣例一致(``file: `scripts/lumos:29955` ``、`12694`、`21203`)。

## 2. 命名與錯誤處理

對齊的部分:
- 兩支新函式是純函式,不丟例外、不印日誌,和 `_name_filter_escape` 一樣。
- 底線開頭的私有名稱、docstring 寫「為什麼」並附出處,也和鄰居一致。
- 修補把 `_cmd_arg_quote` 的 docstring 改成「Windows 上…共用這一支(POSIX 上前兩者改照引號狀態跳脫)」,與實際行為一致。
- `_run_cmd_expand` 的 docstring 也同步改了。

不對齊 finding A:`bound-tests-gate.md` 的 WHY 行沒跟著改。
- 這份 diff 動了 `bound-tests-gate.md`,但第 50 行附近 WHY 的「由 lumos 代入並依平台加引號」沒動。
- 現在 POSIX 上的 `{python}` 是照所在引號狀態跳脫,Windows 才是平台引號,說法略舊。
- 另一處同檔的「Windows 上 {method} 改用 list2cmdline」仍然正確。

severity: minor
blocking: no
引號引句:
引句:「`{python}` 佔位符,由 lumos 代入自己那支直譯器並依平台加引號;原本吃 PATH 上的 python3」
對照:``file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:50` ``(舊說法),新行為在 ``file: `scripts/lumos:29968-29971` ``。

## 3. 第二種做法

沒有必須判 major 的第二種做法。

repo 裡其他處理殼層引號的程式:
- `_detekt_split_segments`(``file: `scripts/lumos:46276` ``)用 `shlex.shlex` 把整行切成詞。它丟掉引號和位置資訊,沒辦法在原字串位置代換,所以新的逐字元掃描不算重造同一個輪子。
- `_choice_merge_shape`(``file: `scripts/lumos:31216-31246` ``)用 `seg.count("'") % 2` 判引號成對,不看反斜線和引號巢狀,也沒有狀態機。

不對齊 finding B:引號狀態有兩套判法,而且對佔位符分段後的輸入沒有保證。
- `_choice_merge_shape` 用奇偶數判「引號成對」,新掃描器用狀態機,還處理反斜線和巢狀引號。
- 方向保守:奇偶判不過就不合併、退回逐支跑,所以不會錯代換。
- 但分段呼叫有個結構缺口:`_choice_merge_cmd`(``file: `scripts/lumos:31255` ``)、`_choice_compile_cmd`(`31702`)、`_choice_cov_analyze_cmd`(`92384`)都把 `cmd[:s]` 和 `cmd[e:]` 各自單獨交給 `_run_cmd_expand`,引號狀態每段都從 `None` 重新起算。
- 若 `{python}` 落在外層 `sh -c '…'` 的單引號裡,尾段會被當成在引號外,值會被 `shlex.quote` 再包一層。
- 修補前也是 `shlex.quote`,所以不是這次修補引入的回歸。
- 新函式的 docstring 沒寫「只吃完整字串」這個前提。
- 鄰居本身就不一致(奇偶判斷對狀態機),專案也沒有既有做法可對,所以標 ⚠ 交編排者,不硬判。

severity: minor
blocking: no
引句:「return _run_cmd_expand(cmd[:shape["s"]]) + (" " if shape["eq"] else " --tests ").join(segs) + extra + _run_cmd_expand(cmd[shape["e"]:])」
對照:``file: `scripts/lumos:31255` ``、``file: `scripts/lumos:31216-31246` ``。

修補差異本身的觀察:
- `{python}` 在 POSIX 上改走 `_posix_fill_in_quote_context`,與 `{method}` 現在是同一套規則,不是一個新一個舊。
- 反斜線後緊接佔位符時照舊代換,對 `{python}` 和 `{method}` 兩個佔位符是同一條規則。
- 同類佔位符沒有出現「一個照新規則、另一個照舊規則」。
- `--init-script` 和 `-PlumosCov*` 這類附加參數仍走 `_cmd_arg_quote`。它們是接在指令後面的獨立參數、不在樣板引號裡,所以這樣分是合理的。

不對齊共 2 條,其中 major 0 條。⚠ 1 條(finding B)交編排者。
