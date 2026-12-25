severity: major

## F1 — 「斷言失敗才算抓到」照現有紀錄與所引標準做不出來
severity: major
blocking: 是
引句:「改壞後的紅要是斷言失敗才算;逾時或例外(例如改出語法錯)算判不出,跟既有的殺傷力驗證同一個標準。」

**會出什麼錯**
1. 所引的既有標準並不排除例外。`_kill_attribute`(scripts/lumos:36142–36180)只要在測試名附近看到 `✗`、`FAIL` 或 `AssertionError` 就判抓到,只有逾時另判弱證據(約 36993 行起)。實跑 `_kill_attribute('  ✗ t_x_case EXCEPTION: boom','t_x_case')` 回 `(True, …)`。照「同一個標準」重用它,例外會被當成抓到。
2. 照〈雲端執行〉列的紀錄欄位做也分不出來。`--json-summary` 的 `per_test` 只有 `[過幾條, 紅幾條]`,TIMEOUT、EXCEPTION、斷言紅都只是紅數加一(scripts/test_lumos.py:1281–1292)。
3. 在本 repo,語法錯不一定變成例外。很多測試是開子程序跑 lumos,語法錯只會讓斷言失敗。我在臨時副本的 `scripts/lumos` 末尾加 `def broken(:`,跑 `-k t_secret_scan_waive_by_fingerprint`,得到 4 條帶 SyntaxError 輸出的斷言紅,加 1 條隨之而來的 EXCEPTION,摘要是 `[0, 5]`。由此推論,只斷言離開碼、之後不讀檔的測試會是「全部斷言紅」,工具回「抓得到」。這正是預期值表 S7 要判不出的那一列。

**最小修法**
- 逐次紀錄加「紅的種類」欄,從輸出的 `✗ TIMEOUT`、`✗ … EXCEPTION` 行解析,或讓執行器把種類寫進摘要。
- 改壞模式套用後先對改到的 `.py` 與 `scripts/lumos` 做編譯檢查,編不過就判不出。
- 刪掉「跟既有的殺傷力驗證同一個標準」,或寫明比它嚴在哪。

## F2 — 新測試會併進消費專案的測試檔,沒寫要略過
severity: major
blocking: 是
引句:「只給工具鏈自己用,不裝進別的專案。」

**會出什麼錯**
消費專案裝到的 `scripts/test_lumos.py` 是單檔包:`_suite_bundle`(scripts/lumos:45712)把 `scripts/lumos_tests/` 全部分檔塞回入口。新增的 `t_cloud_run_*` 因此會進到每個消費專案,但 `scripts/cloud_run.py` 與 `cloud-run.yml` 不會裝過去。照字面實作(條款只寫了測試名),消費專案 `lumos update` 後跑整套,這些測試會因找不到檔案而紅。

**查證**
實際呼叫 `_suite_bundle`,現有分檔 `t_ci_all_green_wiring` 確實在單檔包裡。它靠 `_need_src(".github/workflows/ci.yml", "scripts/ci_all_green.py")` 略過(test_ci_all_green.py:14、scripts/test_lumos.py:227)。

**最小修法**
在〈範圍〉或條款寫明:每支 `t_cloud_run_*` 開頭都要 `_need_src("scripts/cloud_run.py", ".github/workflows/cloud-run.yml")`。`t_secret_scan_even_if_off` 只依賴主程式,不需要略過。

## F3 — 工具用主線版、安裝動作也可能用主線版,改了工具版本的分支會假紅
severity: minor
blocking: 否
引句:「每台取主線那版工具放一個資料夾、被測提交(完整歷史)放另一個資料夾,用跟正式檢查同一份動作裝工具。」

**情況**
分支升級了 `.github/actions/test-tools/action.yml` 裡的工具版本,測試也跟著改。正式檢查在合併請求上用分支版的動作。試跑若用主線資料夾那份動作,裝到舊版工具,規則包測試紅,工具回「紅」。差異模式改到這支動作檔時也一樣。反過來,分片組是從被測提交的流程檔讀的,兩個來源不一致。

**最小修法**
寫明動作檔取自被測提交那個資料夾(套完差異之後)。若堅持用主線版,就在被測提交的動作檔與主線不同時,於結果裡註明。

## F4 — 「名字不同所以不會認」只在設了 `ci.workflow` 時成立
severity: minor
blocking: 否
引句:「名字跟正式檢查不同,所以等線上結果的指令不會認它」

**情況**
`_ci_list_runs`(scripts/lumos:91969)在 `ci.workflow` 沒設時,會收該提交的全部執行。手動觸發那一趟掛在主線頂端提交上,而不是被測提交上。所以一旦設定被拿掉,主線頂端的試跑紅會讓 `ci-wait` 判紅,只有試跑成功時會判綠。本 repo 目前設的是 `"CI"`,所以現在沒事。

**最小修法**
句子改成「本 repo 的 `.lumos/config.json` 指定只認 `CI`」。`t_cloud_run_not_release_evidence` 要讀真的設定檔,不要自造一份,這樣拿掉篩選時測試會紅。

## F5 — 該同步的說明與簽章清單沒列進範圍
severity: minor
blocking: 否
引句:「所以給它加一個旗標 `--even-if-off`:手動掃時專案沒開也當成開著。」

**情況**
範圍六項都沒提到文件與簽章:
- CLAUDE.md〈本 repo 的測試子集怎麼跑〉沒有雲端試跑的入口,之後的會談不會知道有這支工具。
- `skills/lumos-project-notes/commands/06-代碼審與推送.md` 的秘密掃描那一列與指令說明要補新旗標。
- 同類的 `scripts/push_queue.py`、`scripts/ci_all_green.py` 都登記在 `ANCHOR_FILES`(scripts/lumos:47988 起)。`cloud_run.py` 要不要登記,設計沒有表態。

**最小修法**
在〈範圍〉加一項同步清單。簽章寫一句登記或不登記,並附理由。

## 查過、沒發現問題
- 官方文件:`run-name` 可引用 `inputs`;`inputs` 總量上限是 65,535 字;`queue: max` 最多排 100 個,且不能和 `cancel-in-progress: true` 並用。
- 新旗標預設關,不影響證據包呼叫的 `cmd_secret_scan(as_json=True)`。
- doctor 那幾處讀全部流程檔的檢查,都是找特定字串;多一支沒有那些字串的流程檔,我沒看到誤認。
- matrix 吃前一個工作的輸出、各台成品名稱撞名,這兩項我沒有另查官方文件。

## 清理
我的席目錄 `/tmp/lumos-seat-work/雲端試跑/整合-sonnet` 已刪,單支實驗留下的 `gctl-run-mojbht0_` 也刪了。中途停掉的那次 `-k t_secret_scan` 可能在系統暫存區另留一個 `gctl-run-*`。我分不出是哪一個,別的會談也在用同一處,所以沒有刪。

共 5 條,blocking 2 條
