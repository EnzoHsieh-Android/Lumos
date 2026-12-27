severity: minor

**1 分層與依賴方向:大致對齊,有一處不對齊(F1)**

- 對齊的部分:腳本放在 `scripts/`,由人直接執行,只給工具鏈本體用,跟 `scripts/cloud_run.py:72` 同一型。跑 git、跑 `gh`、收程序、切流程檔工作、清控制字元,都借用既有函式,沒有另寫一份。流程檔的步驟解析和運算式求值,在 `scripts/lumos:89097`、`scripts/lumos:89115` 附近找不到同功能的既有函式。
- 不對齊:鄰居對 `scripts/` 底下的同層腳本,只用 `importlib` 載入主程式(`scripts/cloud_run.py:72`、`scripts/ci_all_green.py`)。草稿改用 `sys.path.insert` 直接匯入三支鄰居(`scripts/merge_pr.py:28`)。
- 草稿還伸手拿別支腳本的底線私有函式:`cloud_run._gh_json` 在 `scripts/merge_pr.py:327`,`push_queue._open_lock`、`_wait_lock`、`_holder` 在 `scripts/merge_pr.py:493`。主程式用排隊程式時走的是公開的 `queue`(`scripts/lumos:103550`)。

### F1
severity: minor
blocking: 否 · ⚠ 交編排者
- 同層腳本互相匯入、呼叫私有函式,是專案裡沒有先例的依賴形狀。`cloud_run`(雲端試跑工具)和 `push_queue`(測試排隊)因此多了一個看不見的使用者,日後改內部函式會弄壞合併指令。
- 重用本身是對的,所以我沒判成 major。若編排者把「伸進別支的私有內部」算作跨層直呼,就該升級。
引句:「清掉控制字元、收程序、切流程檔工作、開鎖檔」

**2 命名與錯誤處理:不對齊(F2)**

- 對齊的部分:`main(argv)` 加 `argparse`,結尾 `raise SystemExit(main())`,離開碼 0、1、2 的用法,外來文字先過 `_out_clean`。這些跟 `scripts/cloud_run.py:876` 一帶一致。

### F2
severity: minor
blocking: 否
- `cloud_run` 裡的 `Stop` 標籤是「擋下」,判不出另有 `NoVerdict`(`scripts/cloud_run.py:61`、`scripts/cloud_run.py:66`)。草稿匯入同一個 `Stop` 卻拿來表示「判不出」,另立 `Refuse` 表示「擋下」(`scripts/merge_pr.py:56`),同一個名字意思反過來。
- 輸出也不同:`cloud_run` 的擋下和判不出訊息走 stderr(`scripts/cloud_run.py:896`),草稿全部印到 stdout(`scripts/merge_pr.py:322`)。
引句:「2 判不出、3 合了但不是剛驗的那一版」

**3 第二種做法:沒有整套自創,但有兩處沒照鄰居的既有做法(F3、F4)**

### F3
severity: minor
blocking: 否 · ⚠ 交編排者
- 同一台機器上跑檢查和測試,既有做法是走共用名額(`scripts/push_queue.py:327` 的 `queue`,主程式在 `scripts/lumos:103550` 呼叫)。
- 試算會在本機跑 `gates` 工作,裡面含自主迴圈測試(`.github/workflows/ci.yml:244`)。草稿只拿自己的 `merge-pr.lock`,不領測試名額;而且環境從頭給、`HOME` 換掉,裡層也排不到同一條隊。
- 計劃自己記了本機負載 22 到 130、一次 83 到 206 秒,卻沒寫為什麼不排隊。應該領名額,或寫明不領的理由。
引句:「同一台電腦一次只合一個,暫存用完就清」

### F4
severity: minor
blocking: 否
- 鄰居在 `~/.cache/lumos` 底下開子目錄,會先用 `_mkdir_trusted_under_home(".cache", "lumos", 子目錄)` 驗過(`scripts/push_queue.py:105` 一帶)。
- 草稿的 `merge-pr` 暫存目錄直接拼路徑後 `mkdir` 和 `rmtree`(`scripts/merge_pr.py:497`、`scripts/merge_pr.py:208`),只有上層在開鎖時被驗過。
引句:「抓進暫存資料夾裡的一份假」

### F5
severity: minor
blocking: 否 · ⚠ 交編排者
- 會決定能不能放行的鄰居腳本(`ci_all_green.py`、`push_queue.py`、`evidence_sparse.py`)都登記進 `ANCHOR_FILES`(`scripts/lumos:48559`、`scripts/lumos:48563`),改動要人簽名。
- `merge_pr.py` 決定合不合,計劃和清單都沒提要登記,也沒寫不登記的理由。它是手動執行,跟沒登記的 `cloud_run.py` 也有相似處,所以請編排者判。
引句:「只給工具鏈自己用,不裝進別的專案」

**4 落點:對齊**

- `lands_in: Systems/合併指令` 另開一篇是對的。鄰居也是一支工具一篇家(雲端試跑、推送排隊、檢查全綠總結),合併那一刻的責任不屬於這幾篇。
- 對照 `docs/lumos-toolchain-knowledge/Systems/合併指令.md`:已寫負責與不負責什麼,也列了 `scripts/merge_pr.py`。摘要的 `WHY:`、`RULE:`、`PITFALL:`、`SEE:` 還是空殼,實作時要補上。

**附帶的圖譜節點**

- 檢查全綠總結:不破壞。`all-green` 名稱由 `ci_all_green.SELF` 匯入,判定表沒有改動。要留意的是,之後新增流程檔工作時,除了 `needs` 和 `EXPECTED`,還得更新 `NOT_RERUN`(放進 `gates` 的除外)。
- 推送排隊:鎖檔名不撞。「同一台機器的測試共用名額」這個說法會多一個例外,見 F3。
- 合併請求綠了仍會紅那篇 Issue:設計正是處理它,沒有衝突。

沒跑任何測試,也沒改任何檔;臨時目錄沒有用到,已照指定指令清掉。

不對齊共 5 條,其中 major 0 條
