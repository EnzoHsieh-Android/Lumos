severity: minor

整體判斷:修補本身站得住,找到兩條 minor。第 4 輪的程式修補(舊錄製檔清理、拉檔中斷刪半截檔、原因提空間)正常路徑和錯誤路徑都成立。我在修後版本 ac08423b 跑了 5 組相關測試,全綠(40、15、16、11、5 條)。

**F1**
severity: minor
blocking: 否
引句:「應刪掉產物目錄底下超過 7 天、而且沒有任何收據 manifest 的 artifacts 路徑指著的 cycle.pftrace」
file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:129`
失敗場景:上面這句是穩定性錄製計劃 S9 更新後的規則:修後收集腳本會刪超過 7 天且沒有收據指著的 `cycle.pftrace`(`scripts/templates/android-stability-collect.sh:167`)。但端到端驗收計劃第 129 行仍寫每個記憶體情境的 `<run-id>.<情境>` 目錄「收集腳本只清七天前的記憶體快照,其餘也由人清」。三個月後接手的人照這句會以為量測錄製檔永遠留著,放著不寫收據就回頭去查,結果檔已被刪。同一件事在驗收計劃第 69、100 行、`reference.md:121` 都已更新,只有這篇漏改,屬於內部不一致。
歸因:有證據的原有漏查。這句在修前是對的(修前腳本只清快照),修補提交沒掃到這篇描述同一件事的筆記。
查證:修前版本 1a25843f 的 `prune_old_snapshots` 只認 `heap-*.pftrace`;修後 `grep -rn "cycle.pftrace" docs/lumos-toolchain-knowledge/Projects` 的結果沒有這篇。

**F2**
severity: minor
blocking: 否
引句:「有一份 manifest 讀不了回 None:判不出誰被指著。」
file: `scripts/templates/android-stability-collect.sh:154`
失敗場景:`receipt_refs` 只把 `open` 和 `json.load` 包在 try 裡。`os.listdir(base)`(第 154 行)沒包,`.lumos/receipts` 目錄本身讀不了(權限 000)就丟 `PermissionError`。`prune_old_artifacts()` 在 main 裡沒有保護(第 744 行),收集腳本在量測前就以 traceback 結束。這違反檔頭「結果檔寫出來回 0、被擋回 2」的回傳碼合約,也違反「讀不了就這次不刪」的容錯設計。測試只對單一 manifest 檔做 `chmod 0`(`_ms_prune_cases_odd_files`),沒涵蓋目錄不可讀。
歸因:有證據的修復回歸。
- 修後:在假專案建 `.lumos/receipts`(權限 000)和一份 8 天前的 `cycle.pftrace`,呼叫 `prune_old_artifacts()`,得到 `EXC PermissionError ... receipts`,錄製檔還在。
- 修前:同一個專案呼叫 `prune_old_snapshots()`,得到 `ok`。修前根本不讀收據目錄。

**manifest 9 條判定(全部誤報)**
- 第 1–4 條(`test_lumos.py` 的 C901、B023):誤報,已不成立。修後這四個位置已拆函式、補綁 `shells=shells`、`cmds=cmds`,用專案設定 `--select F,B,ASYNC,RUF,DTZ,E7,E9,C901` 加 `max-complexity=10` 跑,這些函式沒有告警。
- 第 5 條(`collect.sh:159`):誤報,這行是 `with open(...)`。
- 第 6 條(`collect.sh:374`):誤報。`open(local,"w").write(c)` 在 CPython 會立即關閉,而且不在這次修補差異內。
- 第 7–9 條(`cycle.sql` 55、57 行,`native.sql` 94 行):誤報,是 SQL 檔裡的子查詢與統計列,沒有迴圈,也沒有 N+1。

**三問**
1. 原問題的修復效果:
   - claim:超過 7 天、沒有收據指著的 `cycle.pftrace` 會被刪。
   - input:假專案裡 kept、gone、run、run2 四個 run 目錄,各有一份 8 天前的 `cycle.pftrace`。收據 manifest 指到 `kept/cycle.pftrace` 和 `run/`。
   - expected:出處是計劃條款 S9,結果是 gone、run2 被刪,kept、run 保留。
   - case_source:我自選(依 S9 與 binding 的案例描述)。
   - before:`prune_old_snapshots` 四份全在。
   - after:`prune_old_artifacts` 只剩 kept、run,與預期一致。
   - 歸因:修復有效,有兩版同案例結果。
   - 其餘作者案例(拉檔被中斷刪半截檔、原因提空間)只驗了修後綠燈(測試名見上面),修前沒有重跑,留作未判定。
2. 修補處的正常、錯誤與相鄰路徑:
   - 正常:修後 `t_android_memstab_trace_pull_long_timeout` 15 條、`t_android_memstab_collect_test_data_gate` 16 條(含快照 7 天規則照舊、捷徑不刪),全綠。`t_android_memstab_collect_record_alive` 11 條與 `t_android_native_stop_short_pull` 5 條也綠(後者確認 heapprofd 那段不提空間)。
   - 相鄰:收據重跑腳本用 `os.path.join(root, a['path'])`,和 `receipt_refs` 的路徑算法一致。
   - 錯誤:`receipts` 目錄不可讀這條不成立,見 F2。
3. 新發現同一案例的前後結果:F2 修前 ok、修後例外。F1 是文件漏改,沒有程式結果可比。

**未驗範圍**
- 切換 git 分支後收據不在工作樹的情形。
- 拉檔中斷的修前紅燈我沒獨立重跑,只採用作者的回報。
- 整份測試總檔沒跑(依規定只跑關鍵字子集)。

自己的臨時目錄 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/整合-sonnet` 已刪。
