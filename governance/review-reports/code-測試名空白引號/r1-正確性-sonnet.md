severity: minor

審查範圍：`scripts/lumos` 的 `_posix_fill_in_quote_context`、`_shell_escape_for_quote_state`、`_run_cmd_expand` 與 `_choice_merge_cmd`，新測試 `t_run_cmd_method_inside_template_quotes`（跑 `-k` 子集，通過），系統筆記的 PITFALL 行，以及驗證紀錄。

1. 樣板裡 `{method}` 前緊接反斜線時不會被代換
severity: minor
blocking: no
file: `scripts/lumos:29960`（`_posix_fill_in_quote_context` 內「單引號外的反斜線吃掉下一個字元」那個分支）
場景：樣板 `x \{method}` 或 `x "\{method}"`。掃到 `\` 時，直接把 `\{` 兩個字元原樣放進輸出並跳過，`{method}` 被拆開，`startswith(token)` 對不上。
我用 `_run_cmd_expand(t, "a b")` 實測：
- `x \{method}` 回 `x \{method}`
- `x "\{method}"` 回 `x "\{method}"`
舊程式用 `str.replace`，這兩種都會代換。新程式留下字面 `{method}`，指令照樣被執行。
這種樣板很罕見，手冊與 init 骨架都不是這個寫法，所以只標 minor。測試也沒有覆蓋這個形狀。
引句:「if c == "\\" and state != "'" and i + 1 < n:   # 單引號外的反斜線吃掉下一個字元,不改引號狀態」

2. 其餘走過的路徑，都沒找到錯
- 引號狀態判斷：單引號內不跳脫反斜線、雙引號內只跳脫 `\ " $ `` ` ``、引號外反斜線吃掉下一字元，三條都符合 POSIX。雙引號內的 `'` 與單引號內的 `"` 不會切換狀態。
- 同一樣板出現兩次 `{method}`（`--tests '*{method}' --tests '*{method}'`），兩處都正確代換。
- 名稱過濾跳脫（`regex`、`regex_tail`）之後再進引號：
  - `jest -t '{method}'` 搭 `a.b` 得 `'a\.b'`，單引號內不再跳脫反斜線，正確。
  - 雙引號內 `\s...$` 變成 `\\s...\$`，殼層還原後正確。
- 合併指令 `_choice_merge_cmd`：`shape["seg"]` 是 `{method}` 前後連續不含空白的一段，且引號各自成對（`_choice_merge_shape` 檢查）。段內引號狀態跟整條樣板一致，每段名字跟逐支那一段逐字相同。
- 展開結果當鍵的地方：`self._cmd`、`c.baselines` 的存入（32409、32455）與讀取（32615、32742、32891、32956）都經同一支 `_run_cmd_expand`，不會一邊新一邊舊。`c.baselines` 我只查到記憶體字典，沒看到寫檔，所以沒有帳上舊指令字串對不上的問題。
- 新舊互讀：沒有空白或特殊字元的識別字名，輸出跟舊程式逐字相同；`'*'{method}` 這種繞法的結果也一致。新舊差別只出現在含空白或引號的名字，那正是原本壞掉的情況。
- 測試：判準是真的 `/bin/sh -c "printf '%s\0' ..."` 切出的參數，不是重寫實作。名字涵蓋空白、`'`、`$` `` ` `` `"` `\`，也涵蓋單引號、雙引號、無引號、`'*'{method}` 四種樣板與合併指令。把一律 `shlex.quote` 改回去，①會紅。測試沒覆蓋反斜線樣板（見第 1 條），沒覆蓋 regex 過濾模式與雙引號樣板的組合。這兩項我認為不到 major。

3. 驗證紀錄與 PITFALL 行是否互相矛盾
沒有。PITFALL 行寫「殺得掉的壞法被記成存活」，驗證紀錄寫第一次多報 2 個存活，兩處一致。驗證紀錄裡的算術也對得上：Kotlin 18 = 3+2+2+7+1+3，第 1 層 16+7 = 23。
有一處措辭不精：「圖譜別處寫過」那一列是 7 個，但同一份紀錄後面說其中兩個格式檢查「我沒查到圖譜有記」。這只是措辭精度，屬 minor 以下，我沒另立條目。

4. 圖譜固定席
鏡頭計算超時，沒有附固定席節點，我也沒自己補算。diff 只動到 `test-profile-multiplatform` 一個節點，加了一行 PITFALL，且是有帶 `[test:]` 的格式。我沒看到它破壞該節點既有的合約。

總結:本報告最高嚴重度 minor
