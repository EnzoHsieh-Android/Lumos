severity: minor

**第 1 問,分層與依賴方向:對齊**
- 三支排程腳本都單向載入 `governance/run-lock.sh`,上鎖程式不回頭呼叫任何一支(`governance/daily-governance.sh:83`、`governance/autonomous-loop.sh:105`、`governance/wrapper-watchdog.sh:253`)。
- 「source 一支共用 shell 函式庫」在 `governance/` 是第一次出現。三支腳本原本各抄一份鎖,設計明定改成共用一份,不列。
- 上鎖程式沒有直接呼叫主程式 `scripts/lumos`。

**第 2 問,命名、錯誤處理、日誌:大致對齊,一處不一致(F1)**
- 訊息格式沿用既有的 `[時間] ★…★` 寫到標準錯誤,時間格式跟 `ts()` 相同(`governance/run-lock.sh:19`)。
- 通知種類名 `watchdog-lock`、`watchdog-lock-recovered`,形狀跟既有的 `state-unwritable`、`recovered` 一致。
- 每日治理在鎖檔被換時離開 1,另外兩支離開 3。這是驗收條款 S8 預期值表明寫的,不列。
- 不一致的是看門狗新狀態檔的寫法,見 F1。

**第 3 問,第二種做法或重造共用函式:對齊(重複處有理由,查證屬實)**
- **資料夾信任檢查**:`_run_lock_mkdirs`(`governance/run-lock.sh:54`)重寫了 `scripts/lumos:96216` 的 `_mkdir_trusted_under_home`。理由是看門狗用系統 Python 3.9,載不起主程式。我用 `/usr/bin/python3`(3.9.6)實際載入 `scripts/lumos`,丟出 `re.error: multiple repeat`,理由屬實。
  - 同一套判準另抄一份已有前例:`scripts/hooks/claude/_hookshared.py:66` 的 `_mkdir_under_home`。
  - 這次另有 `t_run_lock_trust_matches_lumos` 比對兩邊判定(我讀了原文,沒有跑)。
- **核心檔案鎖**:`fcntl.flock` 非阻塞用法跟 `scripts/push_queue.py:130` 一致。不直接用 `push_queue`,是因為它載主程式(`scripts/push_queue.py:76`),而且要讓子程序跟著握鎖,設計的 PRIOR-ART 有寫。
- **鎖檔位置**:放 `~/.local/state/lumos/`,鄰居的鎖放 `~/.cache/lumos/`(`scripts/push_queue.py:78`)。設計〈依據來源〉寫了理由(快取資料夾允許隨時清),不列。
- **三份相同的 `load_run_lock`**:載入器本身放不進被載入的檔,並有 `t_run_lock_single_source` 守著一致,不列。

## F1 看門狗的鎖狀態檔沒照同檔既有的原子寫入與寫失敗要喊
severity: minor
blocking: 否
引句:「{ printf '%s' "$now" > "$LOCK_STATE"; } 2>/dev/null || true」
依據: file: `governance/wrapper-watchdog.sh:361`

- **既有做法**:同一支檔寫 `$STATE` 時,先寫暫存檔,再 `mv`,再回讀核對;任何一步失敗就發 `state-unwritable`(`governance/wrapper-watchdog.sh:361` 起)。
- **新做法**:`lock_trouble` 寫 `$LOCK_STATE`(`governance/wrapper-watchdog.sh:132`)是直接覆寫,失敗用 `|| true` 吞掉。兩個檔都是同一種「邊緣觸發用的狀態格」。
- **後果**:`$LOCK_STATE` 的位置變成目錄或不可寫時,鎖的通知每次執行都重發,而且沒有任何一句說明狀態檔寫不進去。這正是既有寫法上方註解要避免的情況。

不對齊共 1 條,其中 major 0 條。

最高嚴重度:minor

我沒有建立臨時目錄,也沒有跑測試,所以沒有東西要清。

claude-sonnet-5-6
