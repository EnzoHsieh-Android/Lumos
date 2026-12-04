severity: minor

## R1 子程序的總時限從它自己的前置做完才起算,整次會超出使用者給的 `--max-seconds`
severity: minor
blocking: 否

失敗場景:主程序算「剩下的秒數」,在開子程序的當下交給每一份。子程序是一次完整的 `cmd_choice_kill`,要先走完 Python 啟動、`_choice_kill_base`、ast-grep 掃描、`_choice_kill_guard`,才設自己的 t0。
- file: `scripts/lumos:83201`:`t0 = time.monotonic()` 在這些步驟之後才設,註解寫「從這裡起算」。
- 所以每份的截止時間是「主程序截止時間 + 該份自己的前置秒數」。
- 主程序最後還有「存活與分類」重掃(計劃自己寫「約數秒」)與合計,這段也在所有份結束之後。
- 使用者把 `--max-seconds` 設成貼著外層逾時時,整次會超出這個值。單份現行不會這樣,因為那個 t0 就是整次的起點。
- 〈範圍〉3 的 S17 只擋「剩不到 1 秒」,沒有處理這段偏移。

建議改法:主程序改傳絕對截止時間(例如 wall-clock epoch,放進 `LUMOS_CHOICE_SHARD` 同一組環境變數)。子程序在自己設 t0 時用「截止時間 − 現在」換算成自己的 `max_seconds`。或者主程序預留一段尾巴,從 `--max-seconds` 扣掉重掃的預算。

引句:「不改總時限;子程序拿主程序剩下的秒數。」

## R2 兩段停止的第三段(`_BtProcs.reap()`)只砍子程序自己的群組,收不到它另開 session 的測試程序,孤兒與工作樹都不在任何條款裡
severity: minor
blocking: 否

失敗場景:第二個 SIGTERM 送出、等 10 秒後,某份還活著,主程序呼叫 `reap()`。
- `_kill_proc_group` 對 shard pid 做 `os.killpg`(file: `scripts/lumos:76480` 一帶的 `_BtProcs.reap`)。
- 該份的測試程序是 `_kill_run` 用 `start_new_session=True` 開的,在另外的群組,收不到。
- 結果:`./gradlew test` 孤兒繼續跑到逾時,那份的隔離工作樹也沒人收,要等一天後的清殘骸。
- 〈範圍〉4 自己寫「由子程序自己收」,第三段卻說「收整個程序群組」,兩處互相矛盾。
- S7、S8 的「沒有留下工作樹與測試程序」只涵蓋 SIGTERM 路徑。S9 第三案只驗「再送第二個 SIGTERM」,沒驗第三段之後的殘留。

實務上第三段很少走到,因為子程序收到第二個 SIGTERM 會 `os._exit`。但計劃把它寫成保證收乾淨的最後防線,字面不成立。

建議改法:二選一。
- 第三段之前,主程序先把這份的工作樹與測試程序群組交給自己收(例如子程序啟動時把自己的 `_KILL_RUN_LIVE` pid 寫進結果檔旁的追蹤檔)。
- 把「第三段只能收子程序本身,殘留靠清殘骸」寫進〈天花板〉,並讓 S9 第三案斷言殘留的行為。

引句:「子程序的測試程序在它自己的程序群組裡,由子程序自己收。」

## R3 結果檔暫存資料夾在強制結束與被強殺時不會被刪,而且沒有任何清理機制認得這個前綴
severity: minor
blocking: 否

失敗場景:主程序用 `tempfile.mkdtemp(prefix="lumos-ckshard-")` 建資料夾,說「收尾時刪掉」。
- 〈範圍〉5 的 `on_force` 之後走 `os._exit`,不經 finally,資料夾留下。
- 主程序被 SIGKILL(計劃〈實務隱患〉自己列的情境)也一樣留下。
- file: `scripts/lumos:28855`:`_isolated_worktree_sweep` 只掃傳進去的前綴(`lumos-wt-`),不認 `lumos-ckshard-`。這個前綴的殘骸永遠累積。
- 每個資料夾只有幾個小 JSON,單次無害。但這個 repo 的全域規則已經因為暫存累積出過問題,這裡又開了一類沒人回收的暫存。

建議改法:`on_force` 在 `os._exit` 之前先刪這個資料夾,用字面路徑加 `shutil.rmtree`。同時讓下一次平行呼叫開頭順手清超過一天的 `lumos-ckshard-*`,規則借用 `_isolated_worktree_sweep`。

引句:「結果檔放主程序自己建的暫存資料夾」

## R4 「CPU 上限偏保守」跟計劃自己引的量測數字對不上,份數公式其實沒扣背景負載
severity: minor
blocking: 否

失敗場景:〈為什麼〉寫「單份峰值 4.58 核…兩份峰值疊起來約 9.2 核」,又寫「其他工作約 2.4 核」。9.2 加 2.4 約 11.6 核,超過 10 核。開頭同時冷編譯的那段,整機會被壓滿,這不是保守。
- 公式 `os.cpu_count() ÷ share_cpus` 只看總核數,不看當下負載。
- 那段同時冷編譯讓兩份的基準偏慢。基準偏慢只會讓逾時上限變寬(安全方向),所以不會誤判,但牆上時間預期值(2334–2680 秒)沒把這個算進去。
- 另外,file: `docs/lumos-toolchain-knowledge/Verification/2026-12-03_選擇點平行前置量測.md:32` 自己註明 4874MB 是整台機器所有 Java 的合計(含 IDE),不是一份的用量。〈為什麼〉把它當成每份用量去乘以 2、3,出處說明不準。

建議改法:
- 〈代價〉那句改成「偏保守」以外的說法,例如「開頭同時編譯時整機會被壓滿」。
- 份數公式可用 `os.getloadavg()` 開跑前扣掉背景負載,或在 S14 明列「記下開頭疊峰時的整機 CPU」。
- 4874MB 的出處改成「整機 Java 合計,每份用量未單獨量」。

引句:「代價:CPU 峰值只在開頭與編譯時出現,上限偏保守」

## 查證過、沒有發現的面向(不是發現)
- 結果檔、`_KILL_RUN_LIVE`、隔離工作樹的收尾沿用現行單份路徑。`_kill_run` 的測試輸出寫檔而不是管線(file: `scripts/lumos:28917` 一帶),所以子程序死掉時主程序的管線 EOF 不會被孫程序卡住。
- 主程序被強殺後,子程序下一次印字會丟 BrokenPipeError。已實查 `_ChoiceKillRun.finish` 與 `cmd_guard_kill` 的 `on_row` 路徑,這條例外沒有被寬鬆的 `except` 吞掉,會走 finally 收工作樹。
- `os.sysconf("SC_PHYS_PAGES")` 在 macOS(Python 3.14)可用,實測回 2097152 頁、頁大小 16384(即 32GB),記憶體上限在主要平台讀得到。
- 工作目錄乾淨檢查會豁免簿記檔(file: `scripts/lumos:81070` 的 `_dirty_non_bookkeeping`),某份記帳不會讓後開的同伴被擋。

最嚴重 severity:minor;blocking 共 0 條
