severity: minor

沒有查到會讓正常操作做錯、把資料弄壞的資源問題,只有兩條次要發現。

### F1 併發寫帳測試中途被砍時,會留下永遠空轉的子程序
severity: minor
blocking: 否
引句:「"while not os.path.exists(sync + '/go'): time.sleep(0.005)\n"」
依據: repro: 抽出 `t_doctor_ledger_concurrent_writers`,在第一個子程序寫出 ready、`go` 還沒建時丟例外(模擬單支 180 秒上限),15 秒後查四個子程序
```
test aborted
pid 64555 exited cpu 0:00.00
pid 64556 exited cpu 0:00.00
pid 64558 alive cpu 0:00.43
pid 64560 exited cpu 0:00.00
killed own children
```
- **位置:** `scripts/lumos_tests/test_run_lock.py:763`、`:777-782`。
- **怎麼發生:** 四個 `Popen` 沒有 `try/finally` 收掉。單支上限的鬧鐘,或 `communicate(timeout=120)` 逾時丟例外時,`TemporaryDirectory` 會先把 `sync` 刪掉。
- **壞在哪:**
  - 已寫出 ready 的子程序在等一個永遠不會出現的 `go`,每 5 毫秒醒一次,要人手動殺。
  - 還沒寫出 ready 的會因為資料夾不見而自己死掉。
  - 這台機器負載常在 100 上下,殘留的程序會再加負擔。
- **正常跑的時間:** 負載約 65 時整支 2.6 秒,離上限很遠,所以只在機器卡住或被中斷時才會遇到。
- **改法:** `finally` 裡逐個 `p.kill(); p.wait()`,子程序的等待迴圈也加期限。

### F2 舊題備份寫到一半失敗,殘檔會讓之後每次換題都被擋
severity: minor
blocking: 否
引句:「with spare.open("xb") as f:」
依據: repro: 用 `RLIMIT_FSIZE` 模擬寫到一半磁碟滿,接著解除限制再呼叫一次 `run.keep_old`(20000 位元組的假舊題)
```
1 OSError [Errno 27] File too large
[('csharp-舊題-c86f210e0efa.sealed', 8192), ('csharp.sealed', 20000)]
2 CaseError 舊題備份不成,csharp-舊題-c86f210e0efa.sealed 的內容對不上;沒有換掉舊題
[('csharp-舊題-c86f210e0efa.sealed', 8192), ('csharp.sealed', 20000)]
```
- **位置:** `governance/eval/route-benchmark/run.py:170-185`。
- **怎麼發生:** 備份檔名由舊題內容決定。第一次寫到一半就失敗(磁碟滿或被中斷),半截檔留在原地。
- **壞在哪:**
  - 下一次 `open("xb")` 撞到 `FileExistsError` 被略過,比對內容不同就停。空間清出來了也一樣。
  - 訊息沒說這個半截檔可以刪。
  - 每次都要先跑完很久的證明,才會在寫入那步停下。
- **同一段的另一個缺口:** `keep_old` 和 `replace_file(target, …)`(`:201`)丟出的 `OSError`(磁碟滿、資料夾唯讀)沒有轉成 `CaseError`。`:403` 接不到,使用者看到的是堆疊,不是「封存沒做完」。
- **舊題安全:** 兩種情況下原本的 `csharp.sealed` 都沒被動到。
- **改法:** 備份也走「暫存檔、讀回比對、改名」;或寫失敗時刪掉自己剛建的那個檔。

### 其他查過、沒有發現的
- **子程序回收:**
  - 查工作樹走 `stacks.finish`,逾時和中斷都整組收掉。
  - `old_unsure` 的描述子在 `finally` 關閉;回 15 時由 bash 關掉新鎖的描述子。
  - 只跑健檢那條路沒有持鎖,不會有子程序繼承鎖。
- **帳檔改成鎖內寫:** `scripts/lumos` 裡只有這一處 `flock`,沒有自己鎖自己的路徑;鎖內只讀最後一個位元組。
- **大檔與二次方工作:** 沒看到。背書那段的深度、祖先、簿記判定都有快取,平手時不會重複開 git。
- **新測試在忙機器上的時間(負載約 65):**

| 測試 | 秒數 | 上限 |
|---|---|---|
| `t_run_lock_handover_from_old_place` | 27.0 | 180 |
| `t_daily_partial_run_is_not_a_full_run` | 9.6 | 180 |
| `t_doctor_ledger_concurrent_writers` | 2.6 | 180 |
| `t_sealing_never_loses_the_old_set`(直接跑自測) | 1.25 | 所屬群組 120 |

- **封存測試:** `wait_for_quiet` 在 `_main` 裡已換掉,不會因機器忙而卡住。

### 表態與固定席筆記
- **表態:** `py-eventloop na` 和 `py-external na` 與我讀到的一致。`infra-path` 引的 `t_run_lock_same_dir_other_spelling` 我沒有另外跑。
- **固定席筆記:**
  - `guard-kill`、`design-loop` 的合約:這份 diff 沒改到它們的行為。
  - `排程整跑鎖`、`每日治理看門狗`、`從零專案考題`:行為有改,我沒有逐字比對筆記是否已更新。
  - `測試假綠形態`:併發寫帳那支有對照組,跑起來綠。
  - 其餘只列名的節點沒有逐篇開。

誤報: E066946fc2d0e, E008902253bf6, Ede33d44ac6e9 理由:三處分別是健康檔的一次小讀寫、有 60 秒上限的 `git worktree list`、只讀不建且不阻塞的舊鎖探測,都沒看到資源沒收掉。

### 給編排者
- 我的臨時目錄已用指定的字面指令刪掉,沒有寫任何檔到 repo。
- 我把單支上限調低做實驗時,測試執行器保留了紅燈現場,在系統暫存目錄、不在我那一層,所以我沒刪。確定是我的一個是 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-p7x1644u`。
- 同樣的實驗還有一次紅燈,可能另留了一個 `gctl-run-*`,我沒記到名稱。那個目錄下有很多別人的,請勿用萬用字元清。

最高等級:minor
