severity: minor

我只讀了 repo、快照、r1 相容席報告和 r1-intake,另外在臨時目錄跑了兩個小實驗(新建帳檔的權限、四個真程序同時追加整行)。臨時目錄已刪,刪除指令一字不差。

第一輪相容席的折法我逐項核過:`_bound_tests_parallel` 單參數入口、S11 九支測試、設定值 1 不讀資源、gov 先合成同批 run、stderr 併入 stdout 的明文,都落在快照裡而且對得上現行程式。`_gate_event` 改一次 `os.write` 後,既有測試會抓到的失敗路徑都有守:不能編碼回 False(`scripts/test_lumos.py:108263`)、帳檔換成資料夾回 False(`_break_for_write`)、帳尾沒換行(`t_cap_retro_gov_tail_newline`)。本機 macOS 上 4 個程序、每程序 300 行(含 4000 與 9000 位元組的長行)同時追加整行,連跑 5 輪,每輪 1200 行、0 壞行。以下 6 條都是新版帶出來的小洞,沒有 major。

## K1 版控帳改用 `os.open` 後,新建帳檔的權限會變成 0755
severity: minor
blocking: 否

快照要求「開檔旗標各照現行」,但沒提 mode。照字面寫 `os.open(path, O_WRONLY|O_APPEND|O_CREAT)` 不傳 mode,檔案會用預設 0o777。
- 我實測:舊的 `open(path, "a")` 建出來是 0644,`os.open` 不帶 mode 建出來是 0755(umask 022)。
- 影響:`docs/` 在、帳檔還沒建時,第一筆事件建出來的帳是可執行檔,進版控會變 `new file mode 100755`。
- 現行的 `_regular_own_fd` 預設 mode 是 0o666,所以「共用一支」若直接抄那條路徑沒事,自己 `os.open` 才會踩到。
- 建議:快照寫明新建檔 mode 用 0o666(同 `_regular_own_fd`),S28 旁補一案「帳檔不存在、新建後 `stat` 的權限與舊寫法相同」。

file: `scripts/lumos:1657`(`_regular_own_fd` 預設 `mode=0o666`)
引句:「先把整行(含補的換行)編碼成位元組,再用一次 `os.write` 寫到帶 `O_APPEND` 開的檔、核對寫入長度」

## K2 `_BtProcs.launch` 要多帶「第幾份」,但沒說既有的單參數呼叫還能用
severity: minor
blocking: 否

〈範圍〉4 要 `send(份, 段)`、每份的停止段數和就緒狀態,所以 `launch` 必須知道這支程序是第幾份。現行 `launch(popen)` 只有一個參數,沒有份的識別。
- 既有呼叫端:`_kill_run(started=procs)` 呼叫 `started.launch(_popen)`,測試 `t_bound_tests_reap_deadline_not_reset` 直接呼叫 `procs.launch(slow_popen)`。
- 照字面把份號寫成必填參數,這兩處都會 TypeError,合約測試閘的同時跑跟著壞。這跟第一輪 K2(`_bound_tests_parallel` 改簽名)同一型。
- 建議:寫明 `launch(popen, key=None)`,不給 key 時行為逐字同現行(只登記進 `_procs`、受收尾中旗標管);S11 補一句「`_BtProcs.launch` 單參數呼叫照舊」。

file: `scripts/lumos:28905`(`_kill_run` 的 `started` 說明)、`scripts/test_lumos.py:69803`
引句:「`send(份, 段)` 與每份的停止段數、就緒狀態(見〈用詞〉)」

## K3 第一輪 K5 的「重複輸出」只折了一半,警告行仍會印 N+1 份
severity: minor
blocking: 否

〈範圍〉3 ④ 只列出子程序不印的四種行(存活與分類清單、下一步、還有 N 個沒跑、統計)。以下兩種警告沒列:
- 「算不出選擇點」那行:主程序自己走 `_choice_kill_scan` 印一次,N 份子程序各自掃描又各印一次,共 N+1 份。
- 「守的測試……沒查完所在檔」那行:主程序走 `_choice_kill_blobs` 一次,各份各一次。
- 內容完全相同,只差「[k/N] 」前綴,讀的人會以為有 N 個檔出問題。
- 建議:子程序在 `LUMOS_CHOICE_SHARD` 底下不印這兩種(主程序已印),但 rc 仍照現行算進結果檔;或改成只讓第 1 份印。S6 補一案「這兩行各只出現一次」。

file: `scripts/lumos:81146`、`scripts/lumos:83280`
引句:「主程序用整批數字印一次」

## K4 結尾重掃的 `quiet` 沒蓋住 `say` 路徑,重掃失敗仍印「擋下:」卻不改 rc
severity: minor
blocking: 否

`_choice_kill_scan` 除了 unverified 警告和型錄缺檔提醒,算不出來時走 `_situation_rule_say`,它會印「擋下:…」到 stderr 並回 2。包含:ast-grep 暫時消失、掃描逾時、`OSError`。
- 快照規定「重掃回整數一律不印清單、不改已合成的 rc」,但沒說這句「擋下:…」要不要印。
- 照字面實作,輸出尾端會多一行「擋下:選擇點算不出來」,而整次 rc 是 0 或 1。人讀起來像整次被擋,跟 S21「不印存活與分類、rc 等於重掃前」不一致,S21 也沒釘這件事。
- 建議:`quiet=True` 時 `say` 路徑也不印(或改印一行「結尾重掃沒跑成,存活清單略過」),S21 補斷言 stderr 沒有「擋下:」。

file: `scripts/lumos:81124`(`_choice_kill_scan`)、`scripts/lumos:78833`(`_situation_rule_say` 固定印「擋下:」)
引句:「重掃回整數(含型錄缺檔回 0)一律不印清單、不改已合成的 rc」

## K5 轉印管線的解碼方式沒寫,壞位元組會把一次「轉印時出錯」變成整批被停掉
severity: minor
blocking: 否

單份時子程序輸出直接 `print`,不經第二道解碼。平行時多了一條管線。
- 快照只寫「逐行讀管線」,沒說怎麼解碼。
- 若用 `text=True` 預設的 strict 解碼,子程序偶爾吐出不合 UTF-8 的位元組(例:C locale 下 Python 的 surrogateescape 輸出、帶非 UTF-8 檔名的行),轉印執行緒會丟 `UnicodeDecodeError`。
- 這會走〈範圍〉6「主程序自己丟例外(含轉印時出錯)」,對所有份做停止流程。同一批壞法在單份下本來能跑完,屬於平行才有的退步。
- 建議:以位元組讀、`decode("utf-8", "replace")`,並在 S6 補一案「子程序輸出帶非法位元組:主程序照轉印、不當出錯」。

file: `scripts/lumos:28895`(`_kill_run` 讀測試輸出時用 `errors="replace"`,可照抄這個慣例)
引句:「標準輸出與標準錯誤合成一條管線」

## K6 gov 同批合成沒規定壞值怎麼辦,S12 要的 `ran`、`cov_skipped` 也看不到
severity: minor
blocking: 否

兩處小洞。
- **壞值處理:** 現行 `_gov_choice_count_run` 和 `_gov_choice_counts` 一律用 `type(x) is int` 擋壞值,且有測試釘「整段不當掉」(`scripts/test_lumos.py:151429`、`151438`)。快照寫「先把同一個 `batch` 的多筆 run 合成一筆」,沒規定合成步驟的容錯。
  - `batch` 若是手改成 list 或 dict,拿來當分組鍵會 `TypeError: unhashable`。
  - 同批某筆的 `ran`、`secs` 若不是 int,直接相加會 `TypeError`。
  - 兩者都會讓整個 `gov --stats` 當掉,而不是只跳過那一筆。
  - 建議:只對 `type(batch) is str` 且非空的分組;加總時非 int 的值當 0 或整筆不併;S12 補一案壞型別。
- **S12 無法從輸出驗:** `gov --stats` 選擇點段並不輸出 `ran`(現行 `c` 沒有這個鍵),`cov_skipped` 只以 `cov_saved` 一個加總印出。S12 寫「`ran` 3 與 4 合成後應是 7」只能直接叫合成函式驗。建議快照點名合成函式,測試改成對它斷言,否則照字面只有輸出面的數字能驗。

file: `scripts/lumos:18474`(`_gov_choice_counts`)、`scripts/lumos:18525`(`_gov_choice_count_run`)
引句:「先把同一個 `batch` 的多筆 run 合成一筆」

最嚴重 severity:minor;blocking 共 0 條
