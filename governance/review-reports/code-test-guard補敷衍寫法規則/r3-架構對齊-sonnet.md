severity: clean

## 對照紀錄(不是發現)

三處修補都照專案既有做法,沒有另起一套的小工具,也沒有跨層直呼。

- 判最外層運算子改用 `_rg_bracket_map`
  引句:「br, i = _rg_bracket_map(bare), 0」
  - 修補把原本自寫的 `_tg_depth` 刪掉,改用專案共用的 `_rg_bracket_map`,少了一個小工具。
  - 同一個 `_rg_bracket_map` 在 `_tg_functions`、`_tg_statement_spans`、`_tg_mock_stubs` 等處已經是慣用的取括號配對方式。
  - 補一點:`_tg_const_cond` 先把字串常值換成等長的空白字串再取配對表,目的是保持位置不變。這跟 `_tg_side` 之類現有的字串消毒用途不同,不算第二種做法。
  - file: `scripts/lumos:55143`(`_rg_bracket_map` 定義)
  - file: `scripts/lumos:56093`(既有的 `_rg_bracket_map(seg_s).get(p, -1)` 用法)
  - file: `scripts/lumos:56135`(既有的 `br = _rg_bracket_map(sb)` 用法)

- assertTrue 條件抽成 `_tg_flip_cond` 共用
  引句:「cond = _tg_flip_cond(args, kotlin_test)」
  - 原本 `_tg_const_stmt` 與 `_tg_self_compare` 各抄一份同樣的 `args[0] if (...) else args[-1]`,現在兩處都呼叫 `_tg_flip_cond`。
  - `_tg_flip_cond` 與呼叫它的 `_tg_const_stmt` 同在 `_tg_*` 這一層,沒有跨層。
  - 我用 grep 確認過,其他同形狀的內嵌條件式沒有漏網。
  - file: `scripts/lumos:56304`(`_tg_const_stmt` 內的呼叫)
  - file: `scripts/lumos:57007`(`_tg_self_compare` 內的呼叫)
  - file: `scripts/lumos:56286`(`_tg_split_first_arg` 的 `_TG_LIT_PAT` 判斷)。它判的是 3 參數的 JUnit 4 訊息,語意不同,不是同一段重複。

- 取值終點改傳配對表
  引句:「end = _tg_value_end(sb, br, mm.end(), nl) if mm else None」
  - `_tg_mock_stubs` 本來就算了 `br = _rg_bracket_map(sb)`,現在把同一份 `br` 傳給 `_tg_value_end`。
  - 這樣沒有重算,也沒有自己在字元上數括號深度,跟專案裡「取一次配對表、往下傳」的做法一致。
  - file: `scripts/lumos:57057`(`_tg_mock_stubs` 內的 `br = _rg_bracket_map(sb)`)
  - file: `scripts/lumos:56200`(既有的同類用法)

最嚴重 severity:clean;blocking 共 0 條
