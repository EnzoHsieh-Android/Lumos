severity: minor

開場總結:四個問題的主要結論都站得住。程序內跑法的狀態還原夠用,兩支新測試各自抓得到它們聲稱的錯,`TestTimeout` 改繼承 `BaseException` 沒有造成逾時被吞掉或殘骸留下。我只找到兩個小地方,都不擋合併。

## 查證範圍

**1. 程序內跑與子程序跑的差異**
- `_cd_cli_inproc` 還原 `os.environ`、`sys.argv`、工作目錄,三者都放在 `finally`,逾時例外穿過時也會還原。
- 入口 `main()` 會改 `GIT_NO_REPLACE_OBJECTS`、`GIT_GRAFT_FILE`、PATH,整份環境變數還原後都不會留下。`scripts/lumos` 的 `main()` 裡沒有其他全域狀態改動,contract-diff 路徑也沒有 `signal.signal`。
- 其餘 `_cd_*` 路徑沒有模組層快取。`_load_lumos_inproc` 是單例,可能被前一支測試的猴子補丁污染。我掃了 203 支會改單例屬性的測試,只有 1 支(`t_test_ref_hit_cs_dotted`)整支沒有 `finally`,風險低。
- 子程序呼叫沿用 `os.environ`,所以假工具與 PATH 解析兩種跑法一致。
- 標準輸出與錯誤輸出的順序、沒接住的例外變 EXCEPTION,這兩點作者已寫在 docstring。我沒找到第三種會讓測試假綠或假紅的語意差異。

**2. `TestTimeout` 改繼承 `BaseException` 的波及面**
- 我讀了 `scripts/test_lumos.py` 的 8 處與 `scripts/lumos` 的 13 處 `except BaseException`,共 21 處。裸 `except:` 兩個檔都是 0 處。
- 這 21 處全部是「清理後 `raise`」,沒有一處吞掉逾時。
- 另外讀了兩處 `finally`:
  - `_lint_wait`:收子程序群組、解除登記。
  - `run_with_timeout`:`alarm(0)` 加還原處理函式。
- 執行器主迴圈 `except TestTimeout` 排在 `except Exception` 之前,所以仍判 TIMEOUT,不會算成 EXCEPTION,也不會中止執行器。
- 有幾處原本是 `except BaseException` 的測試,行為沒變:`t_android_memstab…`(約 19575 行)、攔中斷的測試(約 19339 行)。
- 工作執行緒那處(`scripts/lumos` 約 85471 行)只有主執行緒會收到 SIGALRM,主執行緒走 `settle()` 再往外丟。
- 約 94297 行的 `except Exception as e: main_err = e` 現在不會接到逾時,但它前面的 `_bt_run_workers` 已用 `except BaseException` 呼叫 `settle()` 收尾。

**3. 改壞驗證**
- 做法:在 `git clone --shared` 的複本上改 `scripts/test_lumos.py`,逐一跑 `-k t_contract_diff_inproc`。
- 結果:五種改壞全部翻紅。

| 改壞方式 | 結果 |
|---|---|
| `TestTimeout` 改回 `Exception` | `keeps_test_timeout` 的「拋 TestTimeout」與「沒等到睡完」兩條紅 |
| 拿掉環境變數還原 | `restores_state` 紅 |
| 拿掉 `sys.argv` 還原 | `restores_state` 紅 |
| 拿掉 `chdir` 還原 | `restores_state` 紅 |
| `m._cli()` 換成 `rc = 0` | `restores_state` 的兩種跑法一致與用法錯兩條紅;`keeps_test_timeout` 的前置(假工具被叫 1 次)紅 |

- 原版在我的環境 8 passed、0 failed。

**4. 資料狀態五問**
- 這份改動不碰持久資料,只有測試程序內的環境與工作目錄,新舊互讀、寫一半、衍生資料、不可逆都不適用。
- 時間這一題:程序內省掉約 1.5 秒啟動,預算類測試只看假工具睡眠與 `budget_sec`,不受影響。

## 發現

**發現 1:新增的逾時測試沒登進分片耗時表**

`t_contract_diff_inproc_runner_keeps_test_timeout` 沒進耗時表。`governance/test-durations.json` 只新增了 `restores_state` 一列(約 312 行)。分片會當它是中位數約 2 秒,實測約 2.9 秒,偏差很小,分片不平均的影響可忽略。但 `測試執行器.md` 自己的 PITFALL 寫「新增重測試的同一次要登進耗時表」,這裡沒照做。

引句:「+def t_contract_diff_inproc_runner_keeps_test_timeout():」
severity: minor
blocking: 否

**發現 2:新測試用巢狀 `run_with_timeout`,會取消執行器外層的鬧鐘**

內層 `signal.alarm(2)` 會取代外層 180 秒的鬧鐘。內層 `finally` 的 `alarm(0)` 又把它清掉並還原處理函式,所以這支測試後半段(只剩 `check`)沒有逾時上限。後面只剩 3 條輕量斷言,實際風險很低。但這個測試的前提「鬧鐘用掉就沒有上限」,測試自己也踩到了同一個形狀。既有的 `run_with_timeout` 測試(約 1819 行)是同樣寫法。

引句:「run_with_timeout(lambda: _cd_run(root, "--diff", "main..feat", helper=helper), 2)」
severity: minor
blocking: 否

最高等級:minor

我沒帶 `LUMOS_SKIP_*`、沒改被審 repo 任何檔,也沒在 repo 根跑會改動的 git 指令。自己的 `/tmp/lumos-seat-work/code-介面比對測試程序內跑-std/正確性-sonnet` 已用字面指令刪掉。改壞驗證跑紅時,測試執行器可能在系統臨時目錄留下 `gctl-run-*` 現場,我沒有逐一刪,因為不能確定哪些是我的。
