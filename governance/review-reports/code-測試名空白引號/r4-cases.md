# code-測試名空白引號 r4 待驗案例

案例只是待驗範圍,不是「已修好」的證據;審查員自己核對、可以補。

| 組 | 種類 | 案例 | 輸入 | 期望 |
|---|---|---|---|---|
| G1 | repair | 單引號內反斜線緊接佔位符有測試守 | `printf '%s\0' '\{method}'`、名字 `a b` | 一個參數 `\a b`;拿掉 `state != "'"` 測試要紅 |
| G2 | repair | 說明字串寫明的規則跟程式一致 | `_run_cmd_expand` 說明的三條(POSIX、Windows、工具附加參數) | 每條都對得上程式實際分支與呼叫點 |
| G3 | repair | 反斜線規則寫進說明與筆記 | `_posix_fill_in_quote_context` 說明、test-profile-multiplatform 的 PITFALL 修法欄 | 跟程式行為一致 |
| 全部 | preserve | 可執行行沒變 | 修前修後 scripts/lumos 除說明字串外 | 逐字相同 |

修前修後:`python3.14 scripts/test_lumos.py -k t_run_cmd_method_inside_template_quotes`。
