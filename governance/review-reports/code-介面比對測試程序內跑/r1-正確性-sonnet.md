severity: major

開場總結:我在臨時 clone 裡跑了關鍵字子集並逐條改壞驗證。程序內跑本身沒有留下可測得的模組狀態,執行器也沒有同程序並行的問題。有問題的是拿掉個別上限、訊號還原的檢查是空的,以及逾時會被 lumos 吃掉。

## 發現

**1. 拿掉 `t_codeloop_guard_prepush` 的個別上限,本機單跑就逾時,依據不足**

- 重現:在 repo 的 clone 裡跑 `python3.14 scripts/test_lumos.py -k t_codeloop_guard_prepush`。
- 預期:拿掉上限後,在介面比對測試縮短、負載下降的情況下能過 180 秒。
- 實際:`✗ TIMEOUT t_codeloop_guard_prepush: 超過 180s 未結束`。整體約 3 分 03 秒,當時機器負載約 5。
- patch 裡沒有拿掉上限之後對這一支的任何量測。耗時表只有 `governance/test-durations.json` 的 110.5 秒。
- patch 刪掉的註解自己寫了「本機交替量:合併後 223s、192s,合併前主線 236s、187s」。合併前的主線也超過 180 秒,所以「是介面比對那批測試讓同機變擠」這個前提不成立。
- 這支測試貼近上限,跟那批測試是否縮短無關。拿掉後,CI 並行分片下很可能重現原本紅掉的逾時(CI 最初就是因此紅)。
- `docs/.governance-log.jsonl` 上一筆簽章也是這個理由才加的上限。

引句:「"t_suite_strips_git_env_from_hook_invocation": 360}」
severity: major
blocking: 是

**2. 新測試的「三種訊號處理函式還原」檢查是空的,拿掉還原照綠**

- 重現:在 clone 裡把 `_cd_cli_inproc` 的 `for s, h in saved_sig.items(): _sig.signal(...)` 兩行刪掉,再跑 `-k t_contract_diff_inproc`。
- 預期:紅。實際:`5 passed, 0 failed`。
- 原因:contract-diff 這條路徑根本不會改 SIGINT、SIGTERM、SIGHUP 的處理函式,現場從頭到尾沒有變動。
- 這正是「測試假綠形態」筆記的 ★INVARIANT★:還原翻紅釘必須配前置斷言,證明被測路徑真的動過該狀態。
- 測試 docstring 與簽章說明寫「三處改壞都翻紅」。我實測:拿掉環境變數還原、拿掉工作目錄還原、拿掉 `sys.argv` 還原,各自翻紅;拿掉訊號還原不翻紅。
- 這一段還原等於沒有被驗證。

引句:「程序內跑完三種訊號的處理函式還原」
severity: major
blocking: 是

**3. 程序內跑會吃掉執行器的逾時例外,之後的 hang 沒有任何上限**

- 重現:`run_with_timeout(lambda: _cd_run(root, "--diff", "main..feat", helper=h), 3)`,假工具設 `sleep=12`。
- 預期:拋 `TestTimeout`。實際:沒有拋,3.0 秒後回 rc=1 且輸出「沒比到」。
- 原因:執行器用 `signal.alarm`(一次性,SIGALRM)拋 `TestTimeout`,它繼承 `Exception`。`cmd_contract_diff` 最外層的 `except Exception`(`scripts/lumos:62507` 附近)把它當成「lumos 內部錯誤」吞掉,還會記一筆治理帳。
- 後果:警報用掉了,這支測試後面若真的卡住就沒有上限,會一路拖到 CI job 逾時。子程序版沒有這個問題,因為子程序有自己的 `timeout=600`。
- 我判為 minor:要先有一處真的卡住才會發作。

引句:「rc = m._cli()」
severity: minor
blocking: 否

**4. 程序內跑不抓 `KeyboardInterrupt`,未預期例外的語意跟子程序版不同(說明性)**

- `_cd_cli_inproc` 只接 `SystemExit`。lumos 若在 `cmd_contract_diff` 外丟出未預期例外,子程序版得到 rc=1 加 traceback,程序內版直接變成測試 EXCEPTION。
- 輸出也從「先 stdout 後 stderr 串接」變成交錯,斷言若依賴順序會不同。
- 目前我沒找到會因此假綠的案例,只是跟「結果與子程序一致」的說法有落差。

引句:「return (rc if isinstance(rc, int) else 0), buf.getvalue()」
severity: minor
blocking: 否

## 其餘查證,沒問題

- **執行器並行(問題 2)**:沒有同程序並行。每支測試在主執行緒依序跑,由 SIGALRM 控時(`scripts/test_lumos.py:50391` 的 `run_with_timeout`)。切片是另開子程序,各有各的 `os.environ` 與工作目錄,互不踩到。`os.chdir` 與環境變數的程序共用不是問題。
- **模組層級快取**:我在測試程序裡載入 `_load_lumos_inproc()` 的單例,對模組內所有 dict、list、set 在跑一個案例前後各量一次長度,零差異。
- **單例被別的測試污染**:那批會替換內部函式的測試用的是 `_load_lumos_module()`,每次重新載入,不會污染單例。
- **`sys.argv[0]` 與 stdin**:contract-diff 這條路徑沒用到 `sys.argv[0]`,也不讀 stdin。
- **`os.write(2, …)`**:只在選擇點變異的訊號處理器裡出現,contract-diff 的路徑碰不到。
- **子程序環境**:假 oasdiff 繼承的環境來自 `os.environ.update(env)`,等同原本傳給 `sp.run` 的環境,正確。
- **耗時表**:更新數字本身只影響分片平衡,沒有正確性問題。

我已刪掉自己建的臨時目錄與一份紅掉後留下的測試現場。

最高等級:major
