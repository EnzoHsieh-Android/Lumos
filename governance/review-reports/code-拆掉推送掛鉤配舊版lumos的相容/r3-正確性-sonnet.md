severity: clean

這輪我只看到兩處改動,兩處都沒找到會出錯的輸入。

**程式包內容**:`scripts/hooks/pre-push` 這輪沒改。`scripts/lumos` 只有兩處變動。

1. 一段說明句(`_vault_in` 的 docstring,純文字),沒有行為。
2. 把 `cmd_push_summary` 有擋下的那一段抽成 `_push_summary_blocked_lines(blocked, n, gates, lost, refs)`。

**逐項核對(拆函式)**
- 新舊程式碼逐行對照,內容一致:標題、錨點提示、逐筆擋下、「代碼審四欄行改用 `_CL_KIND_SAY`」、「推了不只一個 ref 才標 ref」、`lost > 0` 那一句都原樣搬過去。
- 呼叫端傳入的 `n`、`gates`、`lost`、`refs` 與搬走前的變數同名同值。`blocked` 的元素也維持五欄 `(st, g, r, w, four)`,解包沒變。
- 名稱解析:`_esc_clean`(第 27337 行)、`_PUSH_SUMMARY_ANCHOR_NOTE`(第 86989 行)、`_CL_KIND_SAY` 與 `_CL_KIND_SAY_DEFAULT`(第 106097、106105 行)都是模組層級。`_CL_KIND_SAY` 定義在函式之後,但是在呼叫時才解析,所以沒問題。
- 例外與 None:搬過去的段落沒有新增任何可能丟例外或回 None 的呼叫。
- 資源、冪等、寫一半、時間:拆出來的函式不開檔、不寫檔、不開子程序,所以都不適用。
- 後半段(`others`、其他閘、治理帳 extra)沒動,握手判讀、逐 ref 九道閘、N 與 M 的計數也都不在這輪改動內。

**行為證據(修後版本 2451f454)**
- 跑 `python3.14 scripts/test_lumos.py -k push_summary`,結果 57 passed、0 failed。這輪同一份差異有改測試,我沒另外看測試內容。
- 我沒有跑修前版本,所以沒有兩版對照。差異只是純搬移,歸因是未判定,沒有「修復回歸」或「原有漏查」的證據。

**圖譜鏡頭**
- 鏡頭檔固定席節點:`bound-tests-gate`、`lumos-cli-read`、`guard-kill`、`測試假綠形態`、`pitfalls-code-loop` 和 `code-loop守衛main-direct盲區` 的合約,都針對其他行為,沒有涉及 `push-summary` 的行文字。這份拆函式沒動語意,也沒動這些合約綁的測試,所以我判不影響。
- 鏡頭檔「這次新增的殘留」段:我只讀了鏡頭檔開頭 3000 字元,沒有讀到那一段,所以這部分沒答。

**我自己動過的檔案**:只寫過 `/tmp/_x_lumos_r3`,已刪;沒有建 `/tmp/lumos-seat-work/...` 目錄,所以不需要跑指定的 `rm -rf` 指令。

總結:max severity = clean
