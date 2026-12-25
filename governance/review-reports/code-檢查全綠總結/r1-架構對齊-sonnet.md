severity: minor

**第 1 問,分層與依賴方向:對齊**
- `scripts/ci_all_green.py` 和 `scripts/push_queue.py` 放在同一層,都是只給工具鏈本體用的獨立腳本。
- 它用 `SourceFileLoader` 載入隔壁的主程式,並呼叫底線開頭的函式。這跟鄰居做法一樣:`scripts/push_queue.py:39` 起載入,`scripts/push_queue.py:76`、`:78`、`:147` 呼叫 `lumos._…`。
- 切工作的邏輯抽成 `_ci_split_jobs`,放在主程式既有 `_ci_*` 那一段(`scripts/lumos:86430`),腳本和 `_ci_jobs_calling_without_full_history` 共用,沒有另寫一份。
- 依賴方向是流程檔呼叫腳本、腳本呼叫主程式,主程式不反向依賴腳本。
- 簽章清單的登記方式與 `scripts/push_queue.py` 那一筆相同(`scripts/lumos:48015-48017`)。
- 流程檔的新工作沿用 `actions/checkout@v4`、`setup-python@v5` 加 3.14、`timeout-minutes`,對照 `.github/workflows/ci.yml:33-35`。

**第 2 問,命名與錯誤處理:大致對齊,一條不一致(F1)**
- 函式命名、`main(argv=None)`、回傳離開碼的形狀跟 `scripts/push_queue.py:196-205` 一致。
- 腳本手動讀 `sys.argv`,`push_queue.py`、`usage_scan.py`、`slim-gen.py` 用的是 `argparse`。但 `scripts/merge-claude-settings.py:79` 已有手動讀參數的先例,而且這支只收一個參數,不列。
- 失敗訊息直接用中文印出。主程式和 `scripts/*.py` 都沒有用 `::error::`,那是流程檔內嵌 shell 的寫法,不列。
- 測試檔名照分檔說明用不帶編號的 `test_<主題>.py`(`scripts/lumos_tests/test_keeps_existing.py:3-4`)。測試函式名和載入模組的方式,跟 `scripts/test_lumos.py:778` 的 `_load_push_queue` 同形。

**第 3 問,第二種做法:沒有引入**
- 去註解和讀流程檔沿用 `_ci_workflow_texts`,切工作沿用抽出來的 `_ci_split_jobs`。
- `_load_lumos` 是照 `push_queue.py` 的寫法再寫一份。獨立腳本載入主程式目前沒有共用工具可用,所以不算自創。
- `_failure_counts_as_pass` 要判工作層的 `continue-on-error`,我在 `scripts/lumos` 沒找到做這件事的既有函式。

## F1 新測試分檔缺授權檔頭與分檔說明
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_keeps_existing.py:1`
引句:「"""線上檢查總結工作 all-green 的判定與接線(Projects/檢查全綠總結_計劃)。"""」
- 鄰居分檔開頭都有 `SPDX-FileCopyrightText`、`SPDX-License-Identifier: MIT`,以及「測試總檔的分檔…不單獨執行/改完要跑 lumos anchor approve」兩行說明。可對照 `test_keeps_existing.py:1-4`、`test_056_drift_code.py:1-4`、`test_088_push_queue.py:1-4`。
- 我掃過 `scripts/lumos_tests/*.py` 的前三行,只有 `test_ci_all_green.py` 沒有 SPDX。新腳本 `ci_all_green.py` 本身有。
- 修法是補上那幾行。這支檔有簽章,改完要重新 `anchor approve`。

不對齊共 1 條,其中 major 0 條。

這次只做讀檔比對,沒有跑測試,也沒有建立任何暫存目錄或背景程序,所以沒有東西要清。
