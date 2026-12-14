severity: minor

我只讀了程式,沒有跑測試,也沒有動 repo。

## 1. 分層與依賴方向:大致對齊,有一處沒講清楚(F1)

**對齊的部分:**
- 新機制放在收工鉤子 `deploy-verify-hook.py` 裡。基準檔放在同一個快取目錄。
- 鉤子不匯入主程式。計劃自己也寫了「鉤子不能匯入主程式」的前例:收據的版本註記截 20 字元,鉤子與 lumos 各算一份。
- 主程式的 `--via-cluster` 只是在 `--record-stop-block` 上加旗標,跟既有的記帳呼叫同一條路。
- 讀清單沿用 `_listed` / `_load_json`,讀設定沿用 `_gate_of`、`_consumer_root`,沒有新開一條讀檔路徑。
- 對照:`scripts/hooks/claude/deploy-verify-hook.py:1499`、`:1511`、`:1805`。主程式側是 `scripts/lumos:49016`。

**不對齊的部分(F1):**
- `_spawn`、`_read_capped`、`_kill_group` 現在都是 `_Recorder` 的方法或靜態方法。它們綁著事件(`self.cwd0`、`self.kubectl`、`self._left()`),見 `deploy-verify-hook.py:1049-1110`。
- 收工路徑是 `_on_stop`、`_stop_entry`,沒有 `_Recorder`。
- 計劃只說要把剩餘秒數算法和寫待驗收那段抽成模組層函式。
- 另三個函式怎麼讓收工路徑用,計劃沒寫。實作時最容易變成複製一份,或硬建一個假的 `_Recorder`。

severity: minor
blocking: 否
引句:「把讀指令那邊現有的剩餘秒數算法抽成模組層共用」
file: `scripts/hooks/claude/deploy-verify-hook.py:1062`

## 2. 命名與錯誤處理:大致對齊,三處小偏差(F2、F3、F4)

**對齊的部分:**
- 讀失敗放行,並記存活事件(`mark` 加 `_guard(swallow=True)`)。
- 待驗收補記沿用附加寫入(`O_APPEND|O_NOFOLLOW`,`:1309`)。
- 會談名走 `_mark_name`,基準檔放 `<會談>.cluster.json`,跟 `<會談>.pending.jsonl` 同一種命名。
- 目標與名字的字元規則沿用第一批。

**F2:收工要接住訊號,計劃只寫「比照」。**
- 現行鉤子在 `_on_bash`(`:1822-1834`)內聯一段 `signal.signal(SIGTERM/SIGHUP/SIGINT)`。
- 計劃說收工「比照讀指令那段接住」,沒說抽成共用函式。
- 不抽就會有兩份幾乎相同的訊號處理段。

severity: minor
blocking: 否
引句:「比照讀指令那段接住 SIGTERM、SIGHUP、SIGINT,收尾時把還在跑的群組全部收掉」
file: `scripts/hooks/claude/deploy-verify-hook.py:1822`

**F3:基準檔的原子寫入沒說用哪一份。**
- 專案裡已有兩種寫法:`stop-lint-hook.py:261-262`(暫存檔加 `os.replace`)和 `_hookevent.py:115-120`(`mkstemp` 加 `replace`,並照抄原檔權限)。
- 主程式另有 `_home_cache_write`(`scripts/lumos:81019`,`mkstemp`、chmod 0600、`os.replace`)。
- 計劃只寫「帶程序編號與隨機尾碼的暫存檔再換名」,可能變成第三份。
- 權限(0600)和目錄可信檢查(`_stop_dir_ok`)也沒寫。

severity: minor
blocking: 否
引句:「寫成同目錄下帶程序編號與隨機尾碼的暫存檔再換名;超過 1 MB 不寫並記存活事件」
file: `scripts/hooks/claude/_hookevent.py:115`

**F4:開關放在驗收清單頂層,而同功能的「驗收開關」放在 `.lumos/config.json`。**(⚠ 判不準,交編排者)
- 現有的 `deploy_verify.gate`(block、warn、off)在 `.lumos/config.json`,由 `_gate_of` 和 `_consumer_root` 讀。
- 計劃新增 `cluster_fallback`,放在 `.lumos/deploy-checks.json` 頂層。
- 清單檔現在只寫「驗什麼」,頂層沒有布林開關。
- 計劃有交代用意:拿掉清單那一行就整段停,而且鉤子本來就讀清單,所以結構上說得通。
- 但專案內會有兩個地方各管一個開關,我判不準算不算第二種做法,所以標 minor。

severity: minor
blocking: 否
引句:「開關在各專案清單,拿掉那一行就整段停(沒開的專案這批完全不碰叢集)」
file: `scripts/hooks/claude/deploy-verify-hook.py:1499`

## 3. 第二種做法:沒有 major,有一處要留意

**沒有第二種做法的項目:**
- 子程序沿用既有寫法:自成程序群組、標準輸入接空、輸出上限、整個群組收掉。
- 剩餘預算沿用 `_left`(不帶下限)。`_inner_budget`(有下限)的註解本來就要求「判時間用完」用不帶下限的版本,這點一致。
- 快取放在 `~/.cache/lumos/deploy-verify/`,沿用 7 天懶清理。
- 待驗收補記只加 `via` 欄位,沒有另開檔案。

**要留意的一處:**
- 「平行開多支子程序、共用截止時刻」在專案裡沒有既有寫法。現行 `_kubectl` 是一次一支,依序跑。
- 計劃用同一組基本函式加共用截止時刻,看起來沒有引入另一套管理。
- 如果實作時為了平行另寫一支多檔案描述子的 select 迴圈,就成了第二份 `_read_capped`。這是實作風險,不是設計已經違反,所以不列為 finding。

## 4. 落點:大致合理,有一處小漏(F5)

**合理的部分:**
- `lands_in` 只寫 `Systems/部署後驗收`。這篇管 `scripts/lumos` 和 `deploy-verify-hook.py` 兩支檔,責任範圍就是驗收指令、記錄鉤子、收工對收據。
- 它目前 140 行,掛 0 份計劃,放得下。計劃要補的 WHY 和責任範圍,都屬於它。不需要另開一篇。

**F5:`lands_in` 少列一篇。**
- 計劃的〈說明同步〉要改 `Systems/hook逾時預算` 的 WHY,也要改 `merge-claude-settings.py` 的註解。
- `hook逾時預算` 是 `merge-claude-settings.py` 的家(about_code 列了它)。
- 但 `lands_in` 只列一篇。依專案鐵則 5,現況落在哪幾篇要全寫進去。

severity: minor
blocking: 否
引句:「[[Systems/hook逾時預算]]:「命中時最多開幾個不連叢集的 kubectl」那條 WHY 補」
file: `docs/lumos-toolchain-knowledge/Systems/hook逾時預算.md:20`

不對齊共 5 條,其中 major 0 條
