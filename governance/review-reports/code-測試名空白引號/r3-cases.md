# code-測試名空白引號 r3 待驗案例

案例只是待驗範圍,不是「已修好」的證據;審查員自己核對、可以補。

| 組 | 種類 | 案例 | 輸入 | 期望 |
|---|---|---|---|---|
| G2 | repair | 引號外反斜線緊接佔位符 | `printf '%s\0' \{method}`、名字 `a b` | 殼層切出一個參數 `\a b` |
| G2 | repair | 雙引號內反斜線緊接佔位符 | `printf '%s\0' "\{method}"`、名字 `"|` | 一個參數 `\"|` |
| G2 | preserve | 單引號內反斜線緊接佔位符 | `'\{method}'` | 單引號內反斜線本來就是字面,掃描器不特別處理 |
| G1 | preserve | 引號外 `\'`、`\"` 後接引號佔位符 | `\' '*{method}'`、`\" "*{method}"` | 引號狀態不變、名字一個參數 |
| 全部 | preserve | 預設樣板與 Windows | `{python} -m pytest -k {method}`;`_IS_WIN` 真 | 跟修前輸出相同 |

修前修後:`python3.14 scripts/test_lumos.py -k t_run_cmd_method_inside_template_quotes`(修前版本的 ⑥ 判準較鬆;可用 `git -C <臨時目錄>` 取修前的 scripts/lumos 配修後測試跑)。
