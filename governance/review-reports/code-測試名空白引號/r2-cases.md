# code-測試名空白引號 r2 待驗案例

案例只是待驗範圍,不是「已修好」的證據;審查員自己核對、可以補。

| 組 | 種類 | 案例 | 輸入 | 期望 |
|---|---|---|---|---|
| G1 | repair | 佔位符前緊接反斜線 | 樣板 `x --tests \{method}`、名字 `aCase` | 佔位符被換掉,不留字面 `{method}` |
| G1 | preserve | 反斜線跳脫一般字元 | 樣板 `x \' '*{method}'` 這類引號外反斜線接引號 | 反斜線後那個引號不改變引號狀態,名字仍照單引號規則跳脫 |
| G3 | repair | 直譯器路徑含空白、樣板寫 '{python}' | 路徑 `/opt/my py/python3`,樣板單引號、雙引號、不加引號三種 | 殼層切出來都是一個參數 |
| G3 | preserve | 一般路徑、不加引號的 {python} | 預設樣板 `{python} -m pytest -k {method}` | 跟改之前輸出相同 |
| G2 | repair | 說明字串 | `_cmd_arg_quote`、`_run_cmd_expand` 的說明 | 跟實際分支一致 |
| 全部 | preserve | Windows 路徑 | `_IS_WIN` 為真 | 照舊用 `_cmd_arg_quote` 整串取代 |

修前修後的測試:`python3.14 scripts/test_lumos.py -k t_run_cmd_method_inside_template_quotes`(修前版本那支測試沒有 ⑥⑦ 兩個案例;可用 `git -C <臨時目錄>` 取修前版本的 scripts/lumos 配修後的測試跑)。
