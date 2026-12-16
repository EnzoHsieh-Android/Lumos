severity: clean

看過的檔(r2-snapshot.patch 內每一支):
README.en.md
README.md
docs/.canary-log.jsonl
docs/.governance-log.jsonl
docs/lumos-toolchain-knowledge/Issues/人裁run_cmd事前檢查漏擋與測試綁定的邊角.md
docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md
docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md
docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md
docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md
docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md
docs/lumos-toolchain-knowledge/Systems/guard-kill.md
docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md
docs/lumos-toolchain-knowledge/Systems/代碼審修正關卡.md
docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md
docs/lumos-toolchain-knowledge/Systems/規格閘.md
governance/anchor-baseline.json
governance/replay/多模組依模組選測試指令/verdict.json
scripts/lumos
scripts/test_lumos.py
skills/lumos-project-notes/reference.md

我讀了 r2-repair.patch 裡 `scripts/lumos` 與 `scripts/test_lumos.py` 的全部修補,並對照 `scripts/lumos` 現行程式。其餘檔案(文件、帳本、基線)只掃了有沒有密鑰、信箱、下載網址、`PYTHONPATH`、`LUMOS_SKIP_*`。我沒有跑實驗探針,結論來自讀程式。

三類逐類結果:
- ①提示注入:已看,無。這一輪新增或改到的輸出點都過 `_module_cmds_show`(截短、`_out_clean`、再 `_kill_esc(hidden=True)`)。
  - 輸出點包括:鍵原文、平台名、磁碟資料夾名、測試名、路徑、`_bt_multi_detail`、`_kill_module_group` 的錯誤句。
  - 其餘出現在句子裡的是固定常數,或 `type(...).__name__`。
- ②讀寫與執行越界:已看,無。修補沒有新增寫檔、下載或 shell 插值。測試檔裡沒有新寫進的憑證或信箱。
- ③非刻意走過守衛:已看,無。
  - 新的錯誤路徑全部走向「表有錯」,沒有哪個錯誤變成安靜落回 `run_cmd` 而判綠。
  - `_kill_module_group` 拿掉 `module_cmds_error` 的判斷後行為不變:表有錯時平台資料根本沒有 `module_cmds`,而迴圈裡 `pentry.get("module_cmds_error")` 那一支仍會記錯誤列。

特別走一遍的四項:
1. 外來字串輸出點與消毒:
   - 雙向覆寫、隔離字元、U+200E/F、U+2028/2029、BOM 由 `_out_clean` 換成空白。
   - 剩下的 Cf 類字元(U+061C 之類)、零寬字元、軟連字號、變體選擇符由 `_kill_esc` 轉成 `\uXXXX`,所以顯示意思不會變、終端控制碼也帶不出去。
   - 先消毒再截短的順序正確,不會把一個 `\uXXXX` 從中間切斷。
   - 消毒後的字串只用來印。拿去當比對鍵或路徑的是 `norm`、磁碟上的原名(來自 `listdir`)與 `_canon_caseless` 的結果,沒有被消毒後的字串回灌。
   - `_bt_multi_detail` 的 `j[4]` 含測試輸出尾巴(`rc=… tail[-120:]`)。這個處理單項時就有,多項只是並排列出,信任等級沒有放寬。
2. 新加的列目錄與 stat:
   - `_module_cmds_dir_probe` 會順著符號連結走,所以能探測 repo 外的資料夾。
   - 但鍵已被 `_e2e_relpath_err` 擋掉 `..`、絕對路徑與反斜線,而且錯誤訊息只印「鍵拼到平台根」的路徑。
   - 唯一印出磁碟名字的地方是 `_module_cmds_disk_issue`,印的是與鍵不分大小寫相同的名字,不會洩漏 repo 外別的名字。
   - 大小寫不同的符號連結那一段不會被判成符號連結錯誤,但這個鍵最後仍然判錯,沒有繞過。
3. ③類的快取與提醒:
   - 索引快取的鍵改成 `(平台根, 平台名)`,`dirs` 以平台根絕對路徑加相對資料夾為鍵,同一次執行裡不會因為換專案而拿錯索引。
   - 提醒只講一次的記號帶 `abspath(root)`,第二個專案仍看得到。
   - 標準錯誤被收起來的那一次照印、不記。
   - 同一次執行內測試檔被改動而索引過期,只有測試指令自己動檔案才會發生,屬於刻意情形。
4. 測試檔:
   - `chmod` 在 `try/finally` 裡一律改回 `0o755`。
   - 以 root 身分跑時整段略過。
   - 臨時目錄用 `mkdtemp`。
   - 清掉 `LUMOS_SKIP_*` 之後,在 `finally` 還原整份環境。
   - 假執行器的指令是測試自己寫死的,沒有拼入外部輸入。

總結:最高等級 clean,共 0 條
