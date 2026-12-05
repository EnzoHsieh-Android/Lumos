severity: clean

這輪沒有發現問題,所以沒有 `## T` 條目。三支新斷言(③c、⑤d2、⑤f)我都在臨時複本裡各改壞一次,每次都轉紅。

## 已驗主張(repair 組)

| 主張 | input | expected | case_source | 修前 → 修後 | 歸因 |
|---|---|---|---|---|---|
| 找不到混其他理由時,前一句改講先改好其他被擋的 --code | `new system W --code app/src/Fee.kt --code src` | 重下指令只剩 `--code=src`,stderr 含「改好」 | ⑤d2 | 修前 `lead` 固定是「先建節點」,⑤d2 的「改好」斷言會紅(複本把修後版的 lead 改回固定「先建節點」重現)。修後 18 項過,⑤d2 綠。 | 有證據的修復回歸驗證:改壞 M1 後只有 ⑤d2 紅 |
| 節點名、路徑、--responsibility 含空白、引號、`$`、反引號時照貼可重跑 | `new system "S B" --code "src/sp ace.py" --code app/src/Fee.kt --responsibility 'owns fee rules, not UI "layout" $HOME `x`'` | 用 shlex 切開重跑 rc 0,三者原樣寫進節點 | ⑤f | 修後綠。複本改壞三種寫法:M5 拿掉整個 `_sh_quote`、M6 只引節點名、M7 只不引 `--responsibility`。三種都使 ⑤f 紅。 | 有證據的修復回歸驗證 |

## 已驗主張(preserve 組)

| 主張 | input | expected | case_source | 結果 |
|---|---|---|---|---|
| 同一支找不到給兩次時照講「先建節點」,不說還有別的要改 | `new system X --code app/src/Fee.kt --code app/src/Fee.kt` | stderr 有「先建節點」、沒有「改好」 | ③c | 判法若改成「有被擋的 --code 就講改好」(M2),③c 紅。判法若改成 `len(bad)>len(gone)`(M3)或 `len(bad)>1`(M4),③c 也紅。 |
| 只有其他理由時不印先規格那句 | ⑥、⑥b、⑦、⑧、⑨ 各自的輸入 | 沒有先規格那句 | ⑥ 到 ⑨ | 修後 19 項全過,沒有被這次修補影響。 |

## 三問

- **原問題的修復效果:** 有行為證據。混理由時前一句改講「上面其他被擋的 --code 改好後再建節點」(⑤d2 驗)。重下指令的引號照 shell 規則還原(⑤f 驗)。
- **修補處的正常、錯誤與相鄰路徑:** 都還成立。只有「找不到」的路徑、重複的 `--code`、事故節點、目錄、絕對路徑、vault、大小寫這幾條相鄰路徑,測試都照過。
- **新發現案例的修前修後:** 我沒有找到新案例。上面兩種改壞是我自己補的,在修後程式上做,不是新缺陷。

## 未驗範圍

- 「其他理由」我只試到目錄這一種。程式判法是「理由不是 missing」,同一條路徑,但 vault、case、abs、outside 混 missing 的組合沒有專屬斷言。
- ⑤d2 只檢查「改好」出現在 stderr 的任何位置,沒檢查它在先規格那一行。我看過 M1 會紅,所以不構成失守。
- 單引號、換行、非 POSIX shell 的引號沒有驗。
- 我沒讀 `lint-new`。

## 筆記對照

`Systems/lumos-cli-write` 新增的那句與程式一致:`lead` 的判斷、`--旗標=值`、`_sh_quote`、「含空白、引號、$ 的節點名與值」測試描述都對得上。WHY 行三個 `[test:]` 都真的存在而且會跑。

## 固定席判定

- **測試假綠形態**(還原翻紅釘必須配前置斷言):三支新斷言都有前置,例如 `toks[:4]` 與 `r.returncode == 2`,而且我實測過它們會翻紅。
- **bound-tests-gate**:`t_sgfix_new_code_missing_teaches_order` 的 19 項在臨時複本逐支真跑通過。
- 其餘固定席:本輪改動沒有碰到它們的合約。

我已刪除自己的臨時目錄。我沒有修改任何 repo 檔。

最嚴重 severity:clean;blocking 共 0 條
