severity: minor

## 1. 分層與依賴方向
對齊。
- `_about_code_path` 的 `with_kind` 是旗標加第三個回傳值,沿用既有先例。`_contract_key_matches(text, with_kind=False)` 在 `scripts/lumos:73897` 就是這樣做,並由 `scripts/lumos:14371`、`scripts/lumos:74309` 以 `with_kind=True` 呼叫。
- lint 呼叫端 `scripts/lumos:13069` 的 `_, err = _about_code_path(env, item)` 沒帶旗標,回傳形狀不變。
- 本體拆成 `_about_code_path_kind`,新增 `_append_about_code_value` 當 append 專用的前置檢查。三者都在 `scripts/lumos:34740` 一帶,同一層。`cmd_new` 與 `_cmd_append_locked` 呼叫它們,沒有跨層直呼。
- `_STUB_VALUE_HINT`、`_ABOUT_CODE_SPEC_FIRST_HINT` 是模組層常數,緊貼使用處。這跟 `_FIX_TEST_ONLY_HINT`(`scripts/lumos:24132`)、`_CAP_WORLD_HINT`(`scripts/lumos:24796`)、`_REQ_SEC_HINT`(`scripts/lumos:42554`)的命名與位置一致。
- 記治理事件走 `_gate_event_or_warn(root, gate, kind, note, hard=True, nodes=[...])`(`scripts/lumos:1976`),與 `scripts/lumos:58804` 的 `note-shape` 同形。patch 沒有另造一套記帳方式。

## 2. 命名與錯誤處理
對齊。
- 擋下一律印 `擋下:…,沒建檔` 或 `…,檔案沒動` 到 stderr,rc 為 2。這跟 `scripts/lumos:36373` 與 `scripts/lumos:36425` 的寫法一致。
- append 路徑沿用原本 `_cmd_append_locked` 裡 about_code 那段的字串與 rc。
- 理由代碼用小寫英文字串(`missing`、`dir`、`abs` 等),通過時為 `None`,與 `why`/`err` 的 None 約定一致。
- 記帳失敗不改判定,符合 `_gate_event_or_warn` 的docstring。

## 3. 第二種做法
有一處,見 A1。其餘沒有:回傳理由的形狀、記帳、提示句常數都有既有做法可對。

## A1 cmd_new 在函式內另用 `import shlex as _shlex` 組可照抄指令,而專案已有 `_sh_quote`
severity: minor
blocking: 否
file: `scripts/lumos:468`
引句:「            import shlex as _shlex」
說明:
- 專案已有 `_sh_quote(s)`(`scripts/lumos:468`),被呼叫 29 處。同一個 patch 的 spec-gate 那段(`_sh_quote(Path(rel).stem)`)也用它。
- 新增的這一塊卻在函式內 `import shlex as _shlex`,再自己 `" ".join(_shlex.quote(...))`。
- 但鄰居本身就不一致:`import shlex as _shlex` 在檔內有 13 處。同一個 `cmd_new` 後面原本就有一處(patch 第 274 到 276 行,附註解「shlex 照本檔慣例用到才匯入」)。所以這是專案裡已並存的兩種寫法,不是這份 diff 新開的第二套。
- 我判 minor,並標 ⚠ 交編排者。若編排者認定 `_sh_quote` 才是正統,改成 `" ".join(_sh_quote(str(x)) for x in redo)` 即可,一行就能對齊。

不對齊共 1 條,其中 major 0 條
