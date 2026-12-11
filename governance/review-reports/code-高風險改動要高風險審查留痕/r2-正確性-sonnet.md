severity: major

先講結論：這輪修補的核心功能（三條放行路徑的提醒與事件、單一出口、壞值提醒）大致成立，但我找到一個漏洞。環境變數寫成「日曆上不存在的日期」時，提醒會靜默，而這正是修補第 (2) 件事要消除的情況。

## 發現

### y1　環境變數寫成不存在的日期，既不生效也不提醒
severity: major
blocking: yes
file: `scripts/lumos`，新函式 `_codeloop_tier_env_warn`（修補後約 81812–81816 行）與 `_codeloop_tier_match_since_key`（約 81745 行）
引句:「    if v and not _DAY_RE.fullmatch(v) and _loop_ts_key(v) is None:」

失敗場景（輸入加執行路徑）：
- 把 `LUMOS_CODELOOP_TIER_MATCH_SINCE` 設成 `2099-02-30`、`2099-13-45`、`0000-01-01`，或全形數字 `２０９９-01-01`。
- `_DAY_RE = \d{4}-\d{2}-\d{2}` 會認這些值。`_codeloop_tier_match_since_key` 接著補上 `T00:00:00+08:00`，但 `fromisoformat` 解析失敗，於是 `_loop_ts_key` 回 None，退回內建生效日。
- `_codeloop_tier_env_warn` 先判 `not _DAY_RE.fullmatch(v)`，對這些值是 False，整個條件短路，所以不印「值讀不動」。
- 結果：使用者以為把停用開關設到 2099 年已經生效，實際照內建生效日判，高風險比對照樣擋；沒有任何提醒。

兩邊對「讀不讀得動」的判法不一致：warn 只看格式，沒看補完後能不能解析。

重現：
- 指令：在含一個提交的臨時 repo 裡跑 `env LUMOS_CODELOOP_TIER_MATCH_SINCE=<值> python3.14 <副本>/scripts/lumos code-loop check --repo .`，數 stderr 裡含「值讀不動」的行數。
- 結果：`亂字`＝1 行；`2099-02-30`＝0；`2099-13-45`＝0；空字串＝0。
- 另用從原始碼抽出的兩個函式直接比對：`2099-13-45`、`2099-02-30`、`0000-01-01`、`２０９９-01-01` 都是「用了常數、沒警告」。

測試也沒盯住這點：`t_codeloop_tier_match_env_disables_all` 的壞值只列了 `""`、`"2099-01-01T00:00:00"`、`"亂字"`。

歸因：有證據的原有漏查，修補沒補全。修前版本沒有任何壞值提醒，跑 `LUMOS_CODELOOP_TIER_MATCH_SINCE=亂字` 得 0 行。修後版本 `亂字` 得 1 行，但不存在的日期仍是 0 行。這是第 (2) 件修補的覆蓋缺口，不是新回歸。

## 其他檢查（無 finding）

- **例外**：`_codeloop_tier_env_warn` 只用 `os.environ`、`re` 和 `_loop_ts_key`，`_loop_ts_key` 內已捕捉 ValueError。我試了超大年份 `9999-12-31` 與帶時區邊界值，都沒丟例外。
- **冪等**：
  - 推送檢查只在 `check` 尾端呼叫一次；`code-loop pass` 只在 `pass` 分支呼叫一次。
  - `_codeloop_pass_gate` 內的 `_codeloop_pass_mech` 走 `_codeloop_guard_verdict`，不會再繞回 `cmd_code_loop check`，所以不會重複印。
  - 事件仍是「不去重、每次放行一筆」，與修前設計一致。
- **新舊互讀**：`_codeloop_tier_deferred_event` 的內文與參數（`branch=… sha=… id=…`、`head_sha`、`ref`）和修前記通過路徑一字不差。同版路徑原本就走同一個函式，只多抽出一層。
- **輸出通道**：提醒與壞值提醒都印 stderr。
  - 掛鉤放行時轉印的正則 `提醒|受波及合約測試|表態閘|安全證據` 命中「提醒」。
  - 提醒不含「tier=high 且」，所以不會誤記逃逸帳。
  - `--json` 時 stdout 不受影響。
- **測試改壞**：
  - 拿掉 check 或 pass 的任一個 `_codeloop_tier_env_warn()` 呼叫，會讓對應斷言翻紅。
  - 提醒改印 stdout，追尾與記通過測試各自看 stderr，會翻紅；合併測試用 `--json`，stdout 混入提醒會讓 JSON 解析失敗而翻紅。
  - 有效的帶時區值若被誤報壞值，`say` 行數會變 2，`t_codeloop_tier_match_env_disables_all` 會紅。
  - 只有 y1 這一類（日期格式合法但日曆上不存在）沒有任何測試盯。

## 修補三問

**① 原問題的修復效果有何行為證據？**
- 主張：
  - 追尾豁免、合併那一側、記通過三條放行路徑在生效日被推遲時，都印提醒並記一筆 warned 事件。
  - 壞值（`亂字`）時推送檢查與記通過都印提醒，且仍照內建生效日判。
- 輸入與預期出處：計劃條款 S7、S9、S11、S12。
- 執行環境：修後版本的副本 `/tmp/lumos-seat-work/code-高風險改動要高風險審查留痕/正確性-sonnet/after`，工作目錄在該處，用 `python3.14 scripts/test_lumos.py -k <名>`。載入的是這份副本的 `scripts/lumos`。
- 結果：
  - `t_codeloop_tier_match_env_disables_pass`：5 項通過，rc=0，耗時 55.9 秒。
  - `t_codeloop_tier_match_env_disables_all`：通過，耗時 121.1 秒，餘裕只有 1.5 倍，機器忙時有逾時風險。
  - `t_codeloop_check_bookkeeping_tail_uses_tier_match`：通過，57.9 秒。
- 修前版本：沒有壞值提醒，也沒有對應測試，所以無法同測試比較。我只對修前版本跑了 CLI 壞值重現，得 0 行提醒。
- 合併那一側的 `t_codeloop_merge_side_uses_tier_match` 我跑到一半，機器負載高還沒回，**未判定**，不寫成通過或失敗。
- 缺口：y1 這一類壞值沒被修補涵蓋。

**② 正常、錯誤與相鄰路徑是否仍成立？**
- 已確認：
  - 讀得動的值（純日期、帶時區）不印「值讀不動」，這由 `disables_all` 內的 `say` 行數斷言與最後一項斷言支持。
  - 沒設或空字串不提醒，CLI 實跑為 0 行。
  - `--json` 的 stdout 可整份解析（既有斷言通過）。
- 未驗：
  - 非 high 改動帶壞值環境變數時，`code-loop check` 與 `code-loop pass` 都會多印一行，輸出與修前不同。這與 S13「輸出一字不變」在環境變數未設時才成立，我當作設計上可接受，沒有升為 finding。
  - 沒跑 `lumos code-loop check` 在多遠端等極端情境下的重複列印。

**③ 新發現 y1 在修前、修後各是什麼結果？**
- 修前（`/tmp/lumos-seat-work/code-高風險改動要高風險審查留痕/正確性-sonnet/before`）：`2099-02-30` 沒有任何提醒。
- 修後（`after`）：`2099-02-30` 同樣 0 行提醒，同樣照內建生效日判。
- 結果：修前、修後行為相同，所以屬原有漏查，不是修補造成的回歸。

## 其他說明

- 第 (4) 件（決策 d10）：我核對了 `_finding_seat_since_key` 的呼叫端，讀不動時確實是「照新規則」，文件宣稱成立。
- 圖譜鏡頭（固定席）：
  - `loop-convergence-recording`、`pitfalls-code-loop`：本輪修補只補提醒與事件出口、新增決策 d10，不改放行與封鎖規則，不破壞它們宣稱的行為。
  - `guard-kill`、`bound-tests-gate`、`lumos-cli-read`、`測試假綠形態`、`design-loop`、`lumos-cli-lifecycle`：本輪修補沒碰它們的綁定測試或合約函式，不影響。
  - 殘留索引：修補差異沒碰 `governance/residual-index.json`，沒有新增殘留。
- 臨時目錄 `/tmp/lumos-seat-work/code-高風險改動要高風險審查留痕/正確性-sonnet` 還在，因為我啟動的 `t_codeloop_merge_side_uses_tier_match` 還在背景跑。請等它結束後，由編排者照字面指令 `rm -rf /tmp/lumos-seat-work/code-高風險改動要高風險審查留痕/正確性-sonnet` 刪除。

## 補充(背景測試跑完後同席追加)

合併那一側的測試已跑完：`t_codeloop_merge_side_uses_tier_match` 4 項全通過，41.4 秒，退出碼 0。我上一份報告把它列為「未判定」，現在改成通過。

這代表三條放行路徑（同版追尾、合併那一側、記通過）的測試在修後版本都過了。原來的 y1 沒有變：

- `2099-02-30`、`2099-13-45` 這類格式合法、日曆上不存在的日期，仍會靜默退回內建生效日，不印提醒。
- 嚴重度與阻擋判定不變，y1 仍是 major、blocking: yes。

測試已經停了，沒有程序在用我的臨時目錄。請編排者照字面指令 `rm -rf /tmp/lumos-seat-work/code-高風險改動要高風險審查留痕/正確性-sonnet` 刪掉它。
