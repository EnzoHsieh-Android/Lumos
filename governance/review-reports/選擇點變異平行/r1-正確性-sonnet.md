severity: major

我讀了快照與 `/Users/enzo/harness/lumos-choice-shard/scripts/lumos` 的 `cmd_choice_kill`、`_choice_kill_pick`、`_choice_kill_report`、`_ChoiceKillRun`、`_audit_pick`、`_situation_rule_signals`、`_situation_rule_force_exit`、`_BtProcs`、`_kill_run`、`_isolated_worktree`、`_gate_event`、`_choice_skip_read` 等程式。全程讀碼推論,沒有實跑;沒建臨時目錄,不需要收尾刪除。

回傳碼合成的欄位規則本身對得上 `_choice_kill_report`。下面的 finding 都在合成之外:抽查切份、重掃、訊號計數、強制結束時的轉印、空窗。

## C1 抽查整個交給第 1 份,不是「總數不變」,其餘份還會失去抽查保護
severity: major
blocking: 是

失敗場景:`_audit_pick` 只在「這份自己的行」裡抽,抽的是 `sample(nones, min(audit_n, len(nones)))` 加至多 1 行 clause。
- **抽查數變少。** 2 份、a=2,4 行覆蓋判 none 的行輪流分,第 1 份只拿到其中 1 行甚至 0 行。單份會抽 2 行,平行只抽 1 或 0 行。第 1 份沒有 clause 行時,固定那 1 行 clause 抽查也不抽。
- **其餘份少了保護。** 第 2 至 N 份帶 `--cov-audit 0`,`_audit_pick` 在 `audit_n <= 0` 時直接 `return mode`,none 行不進 defer,馬上以 via cov 記存活。單份時,抽查若發現覆蓋判錯,`_resolve` 會讓其餘 deferred 的 none 行改跑全部守的測試。平行時第 2 至 N 份沒有這道保護,同一批的 none 行判定會跟單份不同。
- 這違反 S4「兩次每個壞法的判定 應 相同」。方向偏保守(多記存活,不是漏放),但〈範圍〉2 與〈天花板〉都寫「總數不變」,這句是錯的。

建議改法:
- 方案一:抽查數照各份「可抽行數」按比例分,且每份至少抽到 1 行時才算數。
- 方案二:主程序自己先做一輪覆蓋分類再分壞法。
- 方案三:承認抽查只在第 1 份、並且在第 1 份判錯時主程序對其餘份補送一個「改跑全部」的指示。
- 無論選哪個,都要把「總數不變」改成真實的說法,並讓 S4 的比對涵蓋覆蓋判錯的情境。

引句:「交給一份,整批抽查數跟單份相同(只是只從第 1 份那疊裡抽)」

## C2 結尾重掃會重印警告,也可能把整次回傳碼改掉
severity: major
blocking: 是

失敗場景:`_choice_kill_scan` 不只回掃描結果,還會做三件事:
- 對 `unverified` 的檔重印「⚠ …這支檔這次不跑」。
- 呼叫 `_choice_only_problems`,出問題就印錯誤並回 `rc` 整數(file: `scripts/lumos:81124-81147`)。
- 型錄缺檔時回 `0`。

使用者給 `--only X:12`,某份在合批編譯時把 X:12 的候選全部用完並記 invalid。主程序結尾帶新的跳過集合重掃,這一行會變成 `exhausted`。`_choice_only_problems` 對 `exhausted` 回「候選壞法都編不過、用完了」,主程序印出「--only 有 1 行跑不了(一個壞法都沒跑…)」並拿到 `rc=2`。單份同一情境整次是 0,因為 exhausted 不算沒跑。

計劃沒寫重掃要不要傳 `only`、整數回傳值怎麼處理、警告要不要靜音。照 `cmd_choice_kill` 的 `if isinstance(res, int): return res` 抄過來,整次回傳碼就被覆蓋。

建議改法:
- 重掃改傳 `only=None`,另寫一支不印警告的掃描入口(或加靜音旗標)。
- 重掃回整數(含型錄缺檔回 0)一律當作「不印清單」,不改已合成的 `rc`。
- 補一條測試:`--only` 的行在這一輪被用完候選,平行與單份 `rc` 相同。

引句:「帶這份跳過集合重掃一次(`_choice_kill_scan` 的 `skip`)」

## C3 子程序的 SIGTERM 次數沒有計數,別的收尾路徑會把第一段變成強制結束
severity: major
blocking: 是

失敗場景:子程序的第 2 個 SIGTERM 就是強制結束,即 `_situation_rule_force_exit` 直接 `os._exit(2)`,不收工作樹、不記 run、不寫結果檔。計劃的 `send(SIGTERM)` 對每份無條件再送一次,沒有記每份已收過幾個訊號。至少三條路會撞上:

1. 第 2 份被 SIGKILL。主程序進〈範圍〉6 的異常收尾,對第 1 份送第一個 SIGTERM,第一段至少等 60 秒。這段時間使用者按一次 Ctrl-C,`on_first` 又對第 1 份 `send(SIGTERM)`,第 1 份收到兩個,直接強制結束。
2. 使用者第一次 Ctrl-C 之後,關掉終端(SIGHUP),或主程序轉印時 stdout 壞掉。轉印執行緒丟例外,走〈範圍〉6「主程序自己丟例外」的兩段停止,對仍在優雅收尾的份再送 SIGTERM,同樣被強制結束。
3. 異常收尾與使用者訊號同時發生,每份收到的 SIGTERM 數不是計劃寫的「恰好一個」。

結果:每份留下工作樹與少了 run 那筆,S7「每份恰好收到一個轉送的 SIGTERM」不成立。

建議改法:
- 在 `_BtProcs` 或主程序端為每份記 `sent` 計數,`send` 改成「送到第 k 段為止」的冪等操作(已送過第 1 段就不重送,只有明確進第 2 段才送第 2 個)。
- 例外路徑(轉印出錯、異常收尾)先查那份是否已被送過第一段。
- 補一條測試:先觸發異常收尾再送 SIGINT,第 1 份應仍正常寫完 run。

引句:「對其餘各份做兩段停止(不再開始新的壞法)」

## C4 強制結束的第二段只等子程序結束,不等轉印執行緒讀完管線,「留下的工作樹路徑」可能印不出來
severity: major
blocking: 是

失敗場景:`on_force` 的第二段是「再送 SIGTERM、最多等 10 秒讓子程序印完留下的工作樹並結束」。子程序在 `_situation_rule_force_exit` 裡先印路徑再 `os._exit`。主程序若只對子程序 `wait`,子程序一退出 wait 就返回。此時路徑那幾行可能還在管線裡、轉印執行緒還沒讀出來。

隨後 `_situation_rule_force_exit` 沖一次 stdout 就 `os._exit(2)`,那幾行被丟掉。S8 明文要求「子程序印的留下工作樹路徑 應 出現在主程序輸出裡」,這條是使用者唯一找到殘留工作樹的線索。正常結束路徑已經有「等全部讀取執行緒結束才印合計」(上一版 rs7),強制路徑沒有同樣的 join。

建議改法:
- 第二段的等待條件改成「每份的轉印執行緒讀到 EOF 且子程序結束」,共用同一個 10 秒期限。
- 超時才 `reap`。
- S8 測試改成子程序印完路徑後立刻 `os._exit`,斷言路徑一定在輸出裡。

引句:「最多等 `_CHOICE_SHARD_FORCE_WAIT` 10 秒讓子程序印完留下的工作樹並結束」

## C5 訊號落在「進入等待」到「子程序裝好處理器」之間的空窗,主程序會丟 `_BtStopped` 異常、子程序不記 run
severity: major
blocking: 是

失敗場景 A,主程序端:主程序進 `_situation_rule_signals` 之後、工作執行緒 `launch` 之前收到第一個訊號,`on_first` 立「不准再開」標記。`_BtProcs.launch` 見 `_stop` 就丟 `_BtStopped`(file: `scripts/lumos:76492-76495`)。共用等待函式的 `_worker` 對 `BaseException` 一律記進 `errs`,主流程 `raise errs[0]`。使用者按 Ctrl-C 得到 Python 堆疊與 rc 1,不是計劃要求的「rc 2、印提示、各份記 interrupted」(S7)。

失敗場景 B,子程序端:子程序剛啟動(載入近九萬行的 `scripts/lumos`、讀圖譜)還沒進 `cmd_choice_kill` 前,SIGTERM 照預設直接結束。沒有 run 那筆、沒有結果檔。主程序雖然「算中斷」,但 S7「各記一筆 interrupted 的 run」落空。

建議改法:
- `_one` 內抓 `_BtStopped`,當成「這份沒開、算中斷」處理,不當成錯誤往外丟。
- 子程序的處理器改成最早的位置(`main()` 一開頭)裝,或由主程序等子程序在管線上印出「已就緒」標記後才送第一個訊號。
- 補測試:launch 前送訊號,斷言 rc 2、無堆疊。

引句:「主程序在 `_situation_rule_signals` 裡等(延後模式,不轉成 KeyboardInterrupt)」

## C6 強制結束或被強殺時,`lumos-ckshard-` 暫存資料夾沒有人收
severity: minor
blocking: 否

失敗場景:資料夾只在主程序「收尾」時刪。第二個訊號走 `os._exit`,或主程序被 SIGKILL,收尾都不會執行。`_isolated_worktree_sweep` 只掃 `lumos-wt-` 前綴,所以這個資料夾(裡面只有小 JSON)永遠留著。單個很小,但跟使用者 2026-10-12 的暫存清理規定同方向。

建議改法:把 `lumos-ckshard-` 納入既有的過期清殘骸(同一個一天門檻),或結果檔放進 `_ISOLATED_WT_STALE_SEC` 已會掃的前綴底下。

引句:「結果檔放主程序自己建的暫存資料夾(`tempfile.mkdtemp(prefix="lumos-ckshard-")`),主程序收尾時刪掉」

## C7 子程序指令沒說清楚哪些旗標沿用、哪些替換,`--only` 可能重複或被 argparse 誤判
severity: minor
blocking: 否

失敗場景:
- 「同一組範圍參數」沒定義是否含使用者原給的 `--only`。`--only` 可重複給(`action="append"`),若照抄再追加,每份的集合都是「使用者全部行 ∪ 這份的行」,每份都會把全部行重跑一遍。
- `--only <這份的行>` 是兩個 argv 項。檔名以 `-` 開頭時,argparse 把值當成選項而報錯(rc 2、沒有結果檔),那份被判「異常結束」,整批被兩段停止。

建議改法:寫明 `--diff`、`--branch`、`--no-merge`、`--no-cov`、`--no-compile-check` 是沿用的旗標,`--only`、`--max-mutants`、`--max-seconds`、`--cov-audit` 一律替換。用 `--only=<檔>:<行>` 的連寫形式。

引句:「choice-kill <同一組範圍參數> --only <這份的行>… --max-mutants <這份的壞法數>」

## C8 主程序跳過 `_choice_kill_add_todo`,子程序補印的「還有 N 個沒跑」帶的是這份的數字
severity: minor
blocking: 否

失敗場景:主程序只走到 `_choice_kill_precheck`,不會呼叫 `_choice_kill_add_todo`,所以 `--only` 超過 `--max-mutants` 時的標準錯誤警告「截掉幾個、怎麼全跑」不會印。子程序自己的 `unrun` 說明印的是「--max-mutants <份大小>、--max-seconds <剩下秒數>」,使用者照抄會重跑錯誤的上限。每份的「已有有效處置 0 行」也不是整批的數字。

建議改法:主程序補印 `add_todo` 的截斷警告;子程序在 `LUMOS_CHOICE_SHARD` 下抑制「還有 N 個沒跑」與統計行,改由主程序用整批數字印一次。

引句:「主程序照現行 `cmd_choice_kill` 走到 `_choice_kill_precheck` 為止」

最嚴重 severity:major;blocking 共 5 條
