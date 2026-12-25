severity: minor

## F1 鎖檔的開始時間在未來時,被當成正常讓行;看門狗自己的鎖則整段安靜
severity: minor
blocking: 否

引句:「[ $(( $(date +%s) - up )) -le $(( $2 + 60 )) ] || return 1」

依據: repro: 在臨時 clone 裡用另一個程序握住 `run_lock_path x g` 算出的鎖檔,寫入兩行「一個活著的無關 sleep 的編號」和「現在+86400」,再跑 `run_lock_take 8 x g g/.x.lock`。
```
[2026-12-26 03:47:54] 另一份 x 正在跑(程序 92797,2026-12-27 03:47:53 開始),本次退出——不搶寫紀錄
rc=1 kind= file=
```

- **位置**:`governance/run-lock.sh` 的 `run_lock_holder_state`(約 171 行),以及 `governance/wrapper-watchdog.sh:258`。
- **上鎖程式**:只擋「啟動時刻晚於寫下的時間」,沒擋「寫下的時間晚於現在」。`/bin/bash` 3.2 與 5.3 結果相同。
- **會出事的條件**:原持有者已死、子程序還握著鎖、編號被別人用走,而且機器時鐘被往回調過(或鎖檔內容壞掉)。這時本該離開碼 3,實際離開碼 0。
- **看門狗**:`[ $(( $(date +%s) - RUN_LOCK_HOLDER_START )) -gt 600 ] || return 0` 遇到未來時間會得到負數。我用開始時間設在 30 天後的持鎖者實跑,看門狗離開碼 0、0 則通知,也沒有判每日治理。
- **不一致**:同一支看門狗的 `wrapper_running` 對「比現在晚超過 60 秒」會講「判不出」,這兩條路沒有。

## F2 看門狗的鎖狀態檔寫不掉或刪不掉時,每小時重複通知
severity: minor
blocking: 否

引句:「[ -s "$LOCK_STATE" ] || return 0」

依據: repro: 把 `.wrapper-watchdog-lock-state` 建成目錄(或對它下 `chflags uchg`),鎖本身正常,用假的 `osascript` 連跑三次看門狗。
```
== A: lock-state is a directory, lock healthy
看門狗自己的鎖恢復正常。 (三次各一則)
notifies: 3
== B: lock broken + lock-state dir
lock notifies: 3
== C: lock-state read-only (uchg)
recovery notifies: 3
```

- **位置**:`governance/wrapper-watchdog.sh` 的 `lock_trouble` 與 `lock_fine`(約 121–139 行)。
- **後果**:鎖明明正常,卻每小時跳一次「恢復正常」。這違反 S15 的「同一天同一個原因只通知一次,修好後講一次恢復」。
- **對照**:同檔的 `$STATE` 遇到同樣狀況有 `state-unwritable` 會講出原因,`$LOCK_STATE` 的寫入與刪除失敗都被吞掉。

## F3 問不到已執行時間時,訊息一邊說判不出、一邊斷言是「留下的程序」
severity: minor
blocking: 否

引句:「_run_lock_problem orphan "$who,但它留下的程序還握著鎖,這次不跑" \」

依據: repro: 一個活著的持鎖者,後到者用不含 `ps` 的 PATH 跑 `run_lock_take`。
```
★原本那份(程序 82068,2026-12-26 03:46:28 開始)判不出還在不在,但它留下的程序還握著鎖,這次不跑★——查是誰握著…
COMMAND   PID USER   FD   TYPE ...
bash    82068 enzo    8u   REG ...
```

- **位置**:`governance/run-lock.sh:144`。
- **問題**:`lsof` 列出的正是「原本那份」本身(82068),它沒有死,也沒有「留下的程序」。訊息內部矛盾,看的人容易把正常在跑的那份當孤兒殺掉。
- **範圍**:持有者判定為 2(判不出)時都走這段文字。不進場與離開碼的行為符合計劃,只有措辭錯。

## 邊界實跑結果(沒有另列發現的部分)
以下是用只載入 `run-lock.sh` 的小驅動腳本在兩種 bash 上跑的。

- **家目錄變數**:
  - 空、相對路徑、`/`、不存在的路徑:都回「有問題」並講原因。
  - 結尾斜線、含空白與中文、含單引號、含換行、資料夾名 `-n`:都拿得到鎖。
- **印出的指令貼回 shell**:`_run_lock_quote` 對空白、中文、單引號、反斜線、`$(…)`、換行路徑,`eval` 回來都等於原字串。
- **鎖檔位置**(目錄、FIFO、指到 `/dev/null` 的捷徑、懸空捷徑):都被擋下,懸空捷徑沒有被建出檔案。約 3 MB 的二進位內容不影響拿鎖。
- **PATH 缺工具**:缺 `python3`、`stat`、`find` 時都不進場。缺 `find` 時訊息會誤講成「別人也寫得進去」,實際情境極少,沒另列。
- **已執行時間與編號格式**:帶天數、08/09、空白都算對或回失敗;0、-1、前導零、13 位、全形數字都被拒。
- **家目錄變數沒設**:兩支治理腳本印出原因後停在取鎖;看門狗照樣寫下 `stale` 判定。離開碼因我在 zsh 裡取錯變數沒有抓到。
- **標準輸出關閉**:在驅動腳本上,bash 殘留的輸出緩衝混進 `$(run_lock_path …)`,誤報「鎖檔被換掉」。這是往失敗方向倒,launchd 一定有給 stdout,我沒在三支實際腳本上重現,所以不列發現。
- **沒測到的**:治理資料夾的捷徑與大小寫寫法、磁碟唯讀,我沒有實跑。整套與 `-k` 測試也沒跑。

## manifest
183 筆全是 ruff,落在三支測試檔(`test_autonomous_loop.py`、`test_042_update_dry.py`、`test_043_hook_event.py`)。

- **E701、E702、E741、RUF005、C901、DTZ\***:寫法與風格,不影響行為。
- **F401、F841、RUF059**:多餘的 import 或沒用到的變數。我只看了命中行,沒有逐一讀它們所屬的測試。
- **B023(`test_042_update_dry.py` 803–819)**:閉包沒綁迴圈變數。我沒展開讀整個迴圈,⚠ 交編排者;它不在本次三支腳本的行為路徑上。

## 圖譜鏡頭與表態
- **授權與歸屬**:新檔 `run-lock.sh` 有 SPDX 兩行,也不進 `_VENDORED_TOOLKIT`,不破壞。
- **測試假綠形態**:屬測試寫法合約,我沒審測試內容,不判。
- **每日治理看門狗**:「讀鎖檔要再對啟動時刻」成立。「自己的鎖壞掉照樣判完」在家目錄變數沒設時實跑成立。通知去重有 F2 的例外。
- **autonomous-iteration-loop 與其餘固定席節點**:我沒看到被這份 diff 破壞的行為;超出上限只列名的節點沒有逐篇讀。
- **表態記錄**:`infra-timeout` 指的 `run-lock.sh:219` 確實是重試上限。同檔的 `lsof` 呼叫沒有時限,我沒有重現卡住,不列。其餘各題沒找到反例。
- **證據包 E 編號**:六筆都是棧別提問、沒有指到具體位置,沒有可判的誤報。

我的臨時目錄 `/tmp/lumos-seat-work/code-run-lock/邊界-sonnet` 已刪除,repo 沒有改動。

最高嚴重度:minor

模型編號:claude-sonnet-5-6
