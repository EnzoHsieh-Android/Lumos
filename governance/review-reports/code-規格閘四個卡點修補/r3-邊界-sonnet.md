severity: clean

我沒找到會讓行為出錯的洞,所以沒有 finding。邊界輸入我手動跑過,測試 `t_sgfix_new_code_missing_teaches_order` 也在修後版本全過(19 passed, 0 failed)。我只在 `/tmp/lumos-seat-work/code-規格閘四個卡點修補/邊界-sonnet` 做實驗,沒改 repo。修前版本我沒跑,下面的前後對照只能靠 r3-repair-review.patch 的差異推論,不是兩版都實跑。

## 已驗主張(修後實跑,`_cmd_new_code_blocked`)

| claim | input(`new system`) | expected | 修後實際 | 修前 | 歸因 |
|---|---|---|---|---|---|
| 同一支找不到給三次,前一句講「先建節點」 | `X --code app/Fee.kt` 三次 | 前一句「先建節點」,重下指令 `lumos new system X` | 相符。三條擋下訊息重複印,重下指令只有一份 | 差異看不出前一句的判法有不同;前一句是修後才加 | 修補沒引入問題;重複印同一理由是原有行為 |
| 找不到加其他理由,前一句改講「改好後再建節點」,重下指令留著被擋的那支 | 大小寫不符:`src/A.py` + `app/Fee.kt` | 前一句改講「上面其他被擋的 --code 改好後再建節點」 | 相符。重下指令是 `--code=src/A.py` | 修前前一句固定「先建節點」 | 修補生效 |
| 同上,其他理由是跑出 repo | `../x.py` + `app/Fee.kt` | 同上 | 相符 | 同上 | 修補生效 |
| 全部是圖譜資料夾理由,不印先規格句也不印重下指令 | `kg/Systems/某篇.md` 一支,以及該檔 + `app/Fee.kt` + 該檔 | 前者只印擋下理由;後者前一句改講「改好後再建節點」 | 相符 | 沒有找不到就沒有 `gone`,函式在 `if not gone` 直接返回,這段兩版相同 | 沒有回歸 |
| 找不到加存在的檔,保留存在的、重下指令保留 `--responsibility` | `--code src/a.py ×2 + app/Fee.kt`,`--responsibility` 含空白與 `-x` | `--code=src/a.py` 保留,`'--responsibility=…'` 加引號 | 相符 | 修前引號行為沒變 | 無差異 |
| 值含 tab、單引號、換行、`=` | `app/Fe<tab>e.kt` 與 `a'b<換行>c=d.kt` | 不崩,印先規格句 | 不崩。兩支都找不到所以不印 `--code`;不會有東西被貼壞 | 無 | 無 |
| 全部是其他理由,不印重下指令 | 目錄、絕對路徑、跑出 repo、圖譜資料夾 | 不印先規格句 | 測試 ⑥、⑥b、⑦、⑧、⑨ 全綠 | 無 | 無 |

## 未驗範圍

- 超大量 `--code`(超過幾百支)沒實測。輸出是線性的,重下指令只有一行。
- 非 POSIX shell,以及節點名開頭是 `-`:`-N` 這種名字在 argparse 層就被擋(「少了必須要給的 name」),不在這次修補範圍。
- 本席的臨時目錄已用指定的整行指令刪除。

## 三問

1. **原問題的修復效果有何行為證據?** 「找不到」混其他理由時,前一句與重下指令都按上表行為跑出來,測試 ⑤d2 也過。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 成立:只有找不到時講「先建節點」,事故節點、只有其他理由、`empty`/`unreadable` 這類理由也都照舊。這個函式沒有被其他地方呼叫,只有 `cmd_new` 一處用它。
3. **新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現。多份重複的擋下訊息與重下指令裡重複的 `--code` 都是修補前就有的行為,只有外觀問題。

## 固定席判定

- 手跑固定席的各節點,這次差異只動 `scripts/lumos` 的 `_cmd_new_code_blocked` 與測試,看不出碰到 search 預設排除、rc 優先序、`--json` stdout、re-inject sentinel 或處置閘的任何一條。
- 筆記 `Systems/lumos-cli-write` 的 WHY 與程式一致:前一句的判法、`--旗標=值`、`_sh_quote`,以及「照 shell 規則切開重跑」的測試都對得上。
- manifest 沒有 builtin 題。這次沒有跑 lint-new,因為本席被規定不准動 repo。
- 圖譜鏡頭的 LUMOS-LENS 這次超時沒附節點,我依派工詞沒有自己補算。

最嚴重 severity:clean;blocking 共 0 條
