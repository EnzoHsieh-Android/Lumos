severity: minor

這份修補的主體站得住。我在臨時 clone 裡對遮罩改壞了五種,測試對其中三種翻紅,另外兩種是等價改壞,不算測試漏洞。我只找到一條次要發現:檢查工具會繼承被擋的訊號遮罩。實驗放在 `/tmp/lumos-seat-work/code-證據包產生與派工注入/世界-sonnet/`(clone 在 `repo/`),做完還沒清。

## 發現

### F1:被擋的 SIGINT 與 SIGHUP 會被檢查工具子程序繼承,而且程式碼註解沒寫
severity: minor
blocking: 否
引句:「★誠實邊界★:被擋的訊號遮罩會被子程序繼承,檢查工具因此收不到 SIGTERM;這裡收工具一律用 SIGKILL」
file: `scripts/lumos:49157`(`_lint_spawn` 的說明文字)、`scripts/lumos:49218`(`_lint_spawn_mask`)、`scripts/lumos:49152`(`cap()`,這個 preexec 函式正好可以順手還原遮罩)

- **註解缺口:** `_lint_spawn` 的說明文字只承認 SIGTERM 會被繼承。這次修補把 SIGINT 與 SIGHUP 也加進遮罩,說明沒有跟著更新。
- **實測:** 我在 clone 裡把 `_lint_wt_begin(handler=False)` 後用 `_lint_spawn` 開一個 Python 子程序,再讓它印出自己的遮罩。印出 `['SIGINT', 'SIGTERM']`,代表遮罩確實穿過 exec。
- **證據包流程:** SIGHUP 的處理器也是 Python 函式,所以檢查工具在這個流程裡會連 SIGHUP 一起被擋。
- **具體場景:** 檢查命令如果靠 SIGINT 或 SIGHUP 收自己的子程序,收不掉。
  - 例如 `timeout -s INT ...`,或 Python 工具 `send_signal(SIGINT)` 收 worker。
  - 這類子程序只會等到 `_lint_wait` 逾時後的 SIGKILL 才被收。
- **範圍:** 只影響檢查工具自己的內部收尾,不影響我們收工具的路徑(我們用 SIGKILL)。
- **歸因:** 有證據的修復回歸。SIGTERM 的繼承是修前就有並已寫明的邊界,SIGINT 與 SIGHUP 的繼承是這次新增的。
- **來源:** https://docs.python.org/3/library/signal.html(`pthread_sigmask` 只描述 SIG_UNBLOCK,沒保證子程序會還原遮罩;`subprocess` 的 `restore_signals` 只還原 SIGPIPE 與 SIGXFSZ 一類)。
- **重現:** 上面那段實驗,輸出 `['SIGINT', 'SIGTERM']`。

## 五題查證

**1. 擋訊號**
- **我查了什麼:** Python `signal` 文件、現有程式碼的處理器與遮罩流程,再加上對遮罩的改壞實驗。
- **世界怎麼做:** Python 文件寫明處理器永遠在主執行緒執行。`getsignal` 回傳可呼叫物件、`SIG_IGN`、`SIG_DFL` 或 `None`。
- **我們的做法:** 只擋處理器是 Python 函式的訊號,跟文件對得上。
- **訊號清單:**
  - SIGQUIT 預設是核心傾印後終止,SIGTSTP 預設是停止,都不是 Python 處理器,遮罩擋不了。
  - SIGQUIT 殺掉的情形跟修前一樣,不是新問題。
  - 處理器是 `SIG_DFL` 或 `SIG_IGN` 時不擋,不會多留孤兒。預設動作下,擋與不擋都是主程序死、子程序成孤兒,結果相同。
- **延後的訊號:** 解除遮罩發生在登記之後,所以延後的訊號不會被吞。改壞實驗 M4 證實,把解除挪到登記前,三個訊號的測試全翻紅。
- **本機沒讀到的部分:** 文件頁沒寫「解除遮罩時至少送達一個待處理訊號」這句。這一點我靠 M4 的實測行為補上,不是靠文件原文。
- **bpo-25942 與 pytest-xdist、tox、pip 的做法:** 這幾項我沒去查,不下結論。

**2. 兩段式中斷**
- **我查了什麼:** `_situation_rule_signals` 的處理器邏輯(`scripts/lumos:87299` 起),以及擋訊號窗口內連按兩下 Ctrl-C 的情形。
- **窗口內連按:** 標準訊號不排隊,窗口內連按兩下合併成一個待處理訊號,解除後只當第一下。使用者要再按一次才強制結束。
- **窗口多長:** 窗口只有 `Popen` 那幾毫秒。
- **逃生口:** SIGQUIT 與 SIGKILL 不在遮罩內,窗口內還有逃生口。
- **跟世界的差別:** 世界上成熟 CLI 也沒有「第二下立刻穿透」的保證。這一點只是跟世界不同,沒有具體失敗場景,所以不報。
- **srvx、webpack-cli、Lodestar:** 沒查,不下結論。

**3. 殘骸訊息**
- **我查了什麼:** `_lint_new_clean_stale`(`scripts/lumos:50142`)與 `_evidence_pack_on_force`。
- **清殘骸範圍:** 清殘骸確實涵蓋系統暫存區的 `lumos-lint-*.sarif`(只刪自己的、一般檔、超過一天),也涵蓋 `.lumos/lintbase-*`。
- **訊息照實:** 強制結束時 `on_force` 不刪這兩樣,訊息說得準。
- **措辭細節:** 清殘骸只在下一次 `lint-new` 或 `evidence-pack` 開跑時才跑,不是排程。使用者若把「一天後」讀成自動刪除,檔案可能留比一天久。這個不影響程式行為,沒有具體失敗場景,所以不列為發現。
- **systemd-tmpfiles、macOS periodic:** 沒查,不下結論。

**4. 測試抓錯能力**
- **我查了什麼:** 在 clone 裡用 `python3.14 scripts/test_lumos.py -k spawn_window` 逐一改壞,每次改壞前清過 `__pycache__`。
- **基準:** 未改壞時 10 項全過。

  | 改壞 | 結果 |
  |---|---|
  | M1 拿掉整段 SIGINT/SIGHUP 迴圈 | 2 項翻紅 |
  | M2 把 `callable(...)` 改成 `if True` | 全綠 |
  | M3 只擋 SIGINT | 1 項翻紅(SIGHUP) |
  | M4 解除挪到登記前 | 3 項翻紅 |
  | M5 `_ss_touched` 那處不遮罩 | `-k spawn_window` 全綠;另跑 `-k secret_scan_touch`,`t_secret_scan_touched_spawn_and_kill` 的 S133 兩條斷言翻紅 |

- **M2 為什麼不算漏洞:** M2 和原版行為等價,理由見第 1 題。唯一差別是 SIGHUP 在 `SIG_DFL` 或 `SIG_IGN` 時多擋一次。這個差別沒有可觀察的失敗場景,所以不標。
- **M5 的覆蓋:** M5 也被 S133 抓到,覆蓋夠。
- **Google 論文與 PIT/Stryker:** 我沒逐項對照運算子。

**5. 派工範本**
- **我查了什麼:** `skills/lumos-design-loop/templates.md:180` 與派工掛鉤的 `find_evidence_marker`(`scripts/hooks/claude/dispatch-lens-hook.py:226`)。
- **整行拿掉的寫法:** 掛鉤逐行比對「行首是 `LUMOS-EVIDENCE:`」,範本把那行獨立成一行,整行拿掉不會留下半截標記。
- **後面的說明段:** 整行拿掉後,後面的說明段仍留在派工詞裡。但說明用的是「有 `LUMOS-EVIDENCE:` 行時」的條件句,不會讓審查席誤以為一定有證據包,所以不報。
- **要是編排者沒拿掉:** 誤留的整行是 `{…}` 佔位字,掛鉤會把它當路徑傳給 lumos,結果只是一行「證據包沒附上」,不會崩。
- **SARIF 上傳、CodeRabbit、reviewdog:** 沒查,不下結論。

最高嚴重度:minor
