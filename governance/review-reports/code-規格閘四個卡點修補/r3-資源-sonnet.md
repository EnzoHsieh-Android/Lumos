severity: clean

沒有 finding,不阻擋合併。

## 已驗主張

我在 repo 的 9a1d01e6f(修後)執行了 `python3.14 scripts/test_lumos.py -k t_sgfix_new_code_missing_teaches_order`,`TMPDIR` 設在我自己的臨時目錄。

1. 主張:`any(k != "missing" for _c,_e,k in bad)` 的成本可忽略。
   - input:`bad` 是 `--code` 的擋下清單,長度等於 `--code` 的個數。
   - expected:一次線性掃描,沒有二次方工作,也不載入檔案。
   - case_source:`scripts/lumos` 的 `_cmd_new_code_blocked`(只有這一個 hunk)。
   - comparison:修前沒有這個判斷,修後多一次 O(n) 掃描。
   - attribution:有證據的修復(讀碼確認)。
   - 引句:「lead = "上面其他被擋的 --code 改好後再建節點" if any(k != "missing" for _c, _e, k in bad) else "先建節點"」

2. 主張:新測試整支夠快,離超時上限很遠。
   - input:整支測試跑 19 項檢查。
   - expected:時長遠低於 180 秒的上限。
   - 實測:19 passed、0 failed,測試自己報最慢 17.3 秒、餘裕 10 倍。
   - 新增的子程序:③c 多 1 次 `run`,⑤d2 沒有新增(沿用 ⑤d 的 `r`),⑤f 多 2 次(先擋一次,再照貼重下指令)。合計約 3 次,每次約 1 秒。
   - 修前時長:未量,因為不能在既有工作樹切換版本。
   - attribution:有證據的修復。

3. 主張:測試沒有留下暫存現場。
   - 測試結束後,我的臨時目錄是空的。`S B.md` 和 `sp ace.py` 都建在測試自己的暫存 vault,由測試的清理收掉。

4. 主張:相鄰路徑仍成立。
   - ③c(同一支找不到的檔給兩次):`bad` 全部是 missing,所以走「先建節點」。`"改好" not in stderr` 這個斷言有效,因為 `_ABOUT_CODE_SPEC_FIRST_HINT` 本身不含「改好」。
   - 事故節點、只有其他理由、`not gone` 這幾條提早 return 的路徑沒被動到。對應檢查 ⑥、⑥b、⑨ 在這次跑中全過。

5. 主張:引號處理成立。
   - ⑤f 用含空白、雙引號、`$`、反引號的值,切開重下指令後重跑,rc 0 且三者原樣。
   - 守衛證據:r2 repro 記錄「拿掉引號的變異修後紅」;我沒有自己重跑這個變異。

6. 未驗範圍:
   - 修前版本的實測時長。
   - 引號變異的重現。
   - 單引號、換行與非 POSIX shell 的情境。
   - 混 vault、case、abs 等多種理由同時出現的組合。
   - 以上都不是資源類風險。

## 三問

1. 子程序、執行緒、把手:這個修補沒有新增子程序或把手的生命週期問題。測試裡的 `run(...)` 是同步等待的,逾時由測試框架統一處理。
2. 時間預算:新增的判斷是線性的,測試時長是上限的 1/10。
3. 大輸入與記憶體:`bad` 的大小只跟 `--code` 的個數有關。沒有讀大檔或深層巢狀的工作。

## 固定席判定

本輪沒附固定席節點(鏡頭計算超時),我只做手跑貼出的參考項:

- Systems/lumos-cli-write 的 WHY 與程式一致:「有其他理由被擋的 --code 時,前一句改講先把那幾支改好再建」,對應 `lead` 的分支。
- 本次沒動 search、guard-kill 或 bound-tests-gate 的行為,也沒動 re-inject 與處置閘,我沒發現與這些固定席的 INVARIANT 相衝。
- 新測試 ③c 與 ⑤d2 各有明確斷言;「還原翻紅釘需前置斷言」這條,⑤d2 以 `--code=src` 在 toks 內作前置。

最嚴重 severity:clean;blocking 共 0 條
