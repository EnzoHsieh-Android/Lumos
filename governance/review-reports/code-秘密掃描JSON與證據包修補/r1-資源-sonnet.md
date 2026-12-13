severity: minor

這次改動沒找到會讓正常操作殘留程序、擋下操作或吃光記憶體的問題。有一條 minor:強制結束時,秘密掃描的暫存資料夾會留下。

## Findings

### 1. 強制結束(連送兩個訊號)會留下 `lumos-secret-scan-*`,裡面有改動附近的明文片段
severity: minor
blocking: 否
引句:「系統暫存區的 lumos-secret-scan-* 留給系統暫存清理),沒寫證據包」

- **位置**:`_ss_scan` 的 `if own: _LINT_WT_REG["work"] = tmp` 只在 `own` 時登記暫存目錄。證據包借登記表時 `own=False`,所以 `_evidence_pack_on_force` 只收得到 gitleaks 程序群組,收不到這個資料夾。
- **為什麼要提**:`Systems/secret-scan` 寫明這個資料夾裡有補掃窗口,也就是改動附近的明文片段。它沒有像 `lumos-lint-*.sarif` 那樣的「一天後清殘骸」,只能等系統暫存清理。計劃已把這點列為已知殘骸,所以我只標 minor。
- **重現**:用假的 `gitleaks`(`sleep 300`)、`secret_scan.gate=block`,開 `lumos evidence-pack`,等 8 秒後連送兩個 SIGTERM。
  - 第一個訊號後等 2 秒再送第二個,只走正常收尾,暫存資料夾被刪(同樣的重現下,單送 SIGINT 或 SIGHUP 也乾淨)。
  - 間隔 0 秒連送兩個,3 次裡有 1 次走到強制結束,印出「強制結束…」。gitleaks 兩個程序都已死,但 `TMPDIR/lumos-secret-scan-v8unq72f` 留著。
- **補救方向**:`own=False` 時也把 `tmp` 記進登記表,或讓 `_evidence_pack_on_force` 刪它。

### 2. 證據包裡的秘密掃描這一段,沒有中斷收尾的測試
severity: minor
blocking: 否
引句:「在同一個程序裡呼叫時,secret-scan 開的 gitleaks 群組照它既有寫法登記進登記表;暫存目錄在第二段強制結束時留給系統暫存清理(已知殘骸)。」

- **缺口**:`t_evidence_pack_sigterm_reaps` 只驗新增告警閘那條路,只多了強制結束訊息字樣的斷言。沒有任何測試在證據包叫 `secret-scan` 的期間送訊號、再驗 gitleaks 程序群組和暫存資料夾消失。
- **現況**:行為我手動驗過是對的(SIGINT、SIGTERM、SIGHUP 單送各一次,gitleaks 兩個程序都死、暫存為空)。但改壞登記或收尾時沒有測試會翻紅。
- **失敗場景**:有人把 `_ss_run_tool` 的開程序改成不經 `_lint_spawn`,SIGINT 會留下孤兒 gitleaks,現有測試仍全綠。

## 其餘資源鏡頭,逐條走過、沒問題

- **二分截斷成本**:我在臨時 clone 實測 `_evidence_pack_build`。
  - 2 萬筆(共 4.3 萬條目):0.95 秒,序列化 18 次。
  - 10 萬筆(共 20.3 萬條目):2.99 秒,序列化 20 次,輸出 1,048,464 位元組。
  - 30 萬筆(共 60.3 萬條目):9.2 秒,序列化 21 次。
  - 時間多半花在排序和去重上,二分本身不是瓶頸。
  - 排序、去重和 `idx` 都是 O(n log n) 或 O(n),沒有二次方的地方。
- **preexec_fn**:`_lint_spawn_preexec` 的子程序一側只呼叫 `pthread_sigmask`(外加既有的 fsize 上限),不碰鎖。
  - 新增的 `_ss_touched` 那處是在建 Timer 之前開程序,fork 當下沒有新增的執行緒。
  - 它在子程序是新 session,別人的訊號不會落到它;解除遮罩到 exec 之間的窗口收不到父程序的訊號。
  - 它若失敗,`Popen` 會丟 `SubprocessError`,這裡的 `except OSError` 接不到。證據包來源的 `except Exception` 會記成 `error` 狀態,不是無聲放行。
  - 副作用:只要 `sigs` 非空,shell 版和 `_ss_touched` 就不能走 vfork 快路徑,這是微小成本。
- **`lumos-lintproj-*` 清掃**:這次 diff 沒改清掃邏輯。`_lint_project_side` 帶 `sweep_repo` 本來就有。清掃只刪修改時間超過 `_ISOLATED_WT_STALE_SEC`(一天)且沒有保留標記的資料夾,不會碰到別的程序正在用的目錄,因為整專案命令預算是 300 秒。`t_lint_project_stale_lintproj_swept` 在隔離的 tempdir 驗了「舊的被刪、新的不動」。
- **派工掛鉤總時間**:掛鉤外層逾時與舊版退路重叫都沒改。證據包段新增 `_lens_full_sha` 與 `_residual_blob_at(timeout=20)` 這幾次 git 呼叫,正常是毫秒級。只有 git 本身卡住時才會各吃最多 20 秒,而這個情況下原本就有的 `rev-parse --show-toplevel` 也會卡住。舊版退路重叫時會拿掉 `--evidence`,不會重複付這筆。我給不出合理輸入下的具體失敗,所以不標。
- **借登記表**:`_choice_shard_hold_lint_reg` 與原本的 `_lint_wt_begin(handler=False)` / `_lint_wt_end(handler=False)` 成對語意相同,KeyboardInterrupt 也會走 `finally`。我實測確認:第一個訊號(SIGINT、SIGTERM、SIGHUP 與 SIGINT 後接 SIGTERM)都在 2 秒內收掉 gitleaks 兩個程序並刪暫存,rc 130。
- **`_SS_QUIET`**:由 `finally` 還原,KeyboardInterrupt 也不會留著靜音開關。
- **記憶體**:`--json` 的 hits 沒上限,但上游的 `_ss_report` 和 `_ss_group` 本來就整份讀,不是新增的放大。證據包這一側在 `_evidence_cap_secrets` 把密鑰條目截到 2000 筆。

## manifest 判定
唯一一條 claim(併發,`scripts/lumos` 約 61989 行,`global\s+\w+` 型樣)判為範圍外的誤報。實際命中的是 `_ss_json_run` 裡的 `global _SS_QUIET`。它是單執行緒、進出都還原的開關,在這個 repo 不是併發問題。

## 圖譜固定席
鏡頭計算超時,沒有附固定席節點,這次無從逐條回答固定席。備援段本來就不必逐條答。我只對照了 diff 自帶的 `Systems/證據包` 與 `Systems/secret-scan` 筆記。它們寫的行為(第一個訊號收乾淨、強制結束留 `lumos-secret-scan-*`)跟程式碼和我的重現一致。

臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/資源-sonnet` 已刪,我開的程序都已死。

整份最高嚴重度 minor
