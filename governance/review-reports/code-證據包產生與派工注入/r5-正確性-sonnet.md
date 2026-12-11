severity: minor

我沒找到 blocker 或 major。修補本身有效，只有一個 minor 發現。

## 發現

**F1(be-authz、be-api-compat 兩張後端卡都不適用,不掛題號):`_lint_spawn_mask` 新擋的 SIGINT 會被檢查工具子程序繼承,`_lint_spawn` 說明裡的「誠實邊界」只寫了 SIGTERM**

severity: minor
blocking: 否
引句:「    for s in (signal.SIGINT, signal.SIGHUP):」

- 位置與路徑:`scripts/lumos` 的 `_lint_spawn_mask`(1e944cd3 之後約 49218 行)。處理器是 Python 函式的訊號會被加進 `sigs`,在 `subprocess.Popen(..., start_new_session=True)` 前 `SIG_BLOCK`,登記完才解除。Popen 不會重設遮罩,所以子程序帶著遮罩 exec。
- 修前修後對照(同一案例,兩版各跑一次):
  - 命令:`_lint_wt_begin(handler=False)` 後 `_lint_spawn("python3.14 -c 'print(sorted(s.name for s in signal.pthread_sigmask(SIG_BLOCK, [])))'", cwd)`。
  - 修前 `1a5a96ad`:印出 `['SIGTERM']`。
  - 修後(`689bc11e5` 的 `scripts/lumos`):印出 `['SIGINT', 'SIGTERM']`。
- 影響:`_lint_wt_begin()` 預設路徑(推送前工作樹模式、秘密掃描)的 SIGINT 處理器同樣是 Python 函式,所以那些命令的檢查工具子程序現在也收不到 SIGINT。父程序收工一律用 SIGKILL,所以收尾不受影響。會受影響的是 lint 命令內部用 SIGINT 收自己孩子的寫法,例如 `timeout -s INT`。這個案例我沒實測,列為 ⚠。
- 歸因:有證據的修復造成(修前遮罩只有 SIGTERM,修後多了 SIGINT)。這是修補的已知代價,不是漏洞。真正的缺口是 `_lint_spawn` docstring 的「★誠實邊界★」仍寫「檢查工具因此收不到 SIGTERM」,現在 SIGINT(證據包路徑另含 SIGHUP)也一樣,文件沒跟上。

## 三問(修補)

**① 原問題的修復效果**:已修好。
- 案例:`t_evidence_pack_spawn_window_signals` 把 `Popen._execute_child` 換成「開完立刻對自己送訊號」,SIGINT、SIGHUP、SIGTERM 各一次。
- 修後:`python3.14 scripts/test_lumos.py -k t_evidence_pack_spawn_window_signals` 六條全過。
- 改壞對照:我在自己的 clone 拿掉 `for s in (signal.SIGINT, signal.SIGHUP):` 那三行(`git checkout` 還原),SIGINT 與 SIGHUP 兩條翻紅(`RESULT ki 1 alive`),SIGTERM 與前置斷言仍綠。
- 結論:測試守得住這個判斷,前置斷言也確認真的落在空窗。
- 修前版本沒另跑這個測試。測試檔是修補提交新增的,修前沒有它;修前的行為只靠上面的遮罩內容對照。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**:成立。
- `_ss_touched`(`scripts/lumos` 約 61359 行)與 `_lint_spawn` 共用同一支 mask 與 unmask,兩處的 `finally` 都會解除。
- 解除時待送的訊號在登記之後才送到,程序已在登記表,收尾收得到。
- 處理器是 `SIG_IGN` 或 `SIG_DFL` 時 `callable()` 為假,不擋,不改變 nohup 情形。
- `_lint_new_tools` 借登記表時寫入 `"work"` 的做法,與 `_lint_new_worktree`(約 47542 行)、秘密掃描(約 62038 行)、選擇點(約 88349 行)的既有寫法一致。這幾處沒有巢狀覆蓋。

**③ 新發現同一案例的修前修後結果**:只有 F1,結果如上。

## 逐 hunk 與預期值表走查(無問題)

- 編號:`E` 加六欄 JSON 陣列 sha256 前 12 字,撞號後者加 `-2`。帶 `-N` 的編號不可能與基底撞上。
- 排序:`line` 是整數時照數字排。
- 截斷:密鑰命中最多 2000 筆最後才刪。逐筆長度估計加 4 的餘裕,蓋得住嵌套縮排多出的約 14 位元組,迴圈每次至少刪一筆,不會無限轉。
- 讀端:
  - 剛好 1048576 位元組走 `read(cap+1)`,不超長。
  - `..`、空段、`.git`(大小寫不拘)、反斜線、NUL 都被 `strict` 擋成 `outside`。
  - 絕對路徑第一段是空字串,擋成 `outside`。
  - `#` 在目錄名裡用 `rpartition`,不受影響。
- gate off:`_dispatch_lens_evidence` 在讀檔之前就回 `("", None)`,走原路徑,輸出逐字相同。
- 掛鉤退路:
  - `ev_at` 在 `--deadline` 與其他旗標加完之後才取。
  - 重叫用原清單的索引過濾,不會刪錯。
  - 新版 lumos 因證據包而有輸出時,`rc2` 加空輸出的舊版判斷不會誤觸發。
- `evidence-pack` 的 `--out` 重跑:內容相同時成功並重寫,不同時回 `out_conflict` 並印 `rm` 字面指令。

## manifest 判定

`scripts/lumos:82503`(`_read_nofollow_capped` 的 `os.open`)是誤報。`fdopen` 失敗時有 `os.close(fd)`,成功時 `with fh` 關檔。

## 圖譜固定席(逐條)

- `lumos-cli-read.md`(★INVARIANT★ search 排除 superseded):不影響。diff 沒碰 `search` 的濾網。
- `pitfalls-code-loop.md`(★RISK★):不影響合約,`_evidence_pitfalls_source` 只以 `no_lint=True` 唯讀呼叫 `cmd_pitfalls`。
- `guard-kill.md`(rc 優先序、`--json` 純度):不影響。diff 沒改 guard kill。
- `測試假綠形態.md`(還原翻紅釘要有前置斷言):遵守。新測試有「★前置★」斷言,我也確認過改壞會翻紅。
- `bound-tests-gate.md`:不影響。掛鉤與 `scripts/lumos` 改了,但綁定測試的跑法沒變。
- `design-loop.md`(處置閘第五步):不影響。`--spec` 路徑只多一行「不附證據包」的提醒。
- `lumos-cli-lifecycle.md`(re-inject 保留 sentinel 之外):不影響。
- `loop-convergence-recording.md`(★RISK★):不影響。
- 只列名的節點:未逐篇對照。
- 「這次新增的殘留」段:算不出來。我沒翻 `residual-index.json` 與治理帳。diff 的程式包不含它們,殘留問答有沒有換編號或改字重問,這份報告判不了。

## 未驗範圍

- 沒跑不帶 `-k` 的全套。
- 沒在修前版本跑新增的測試,因為那些測試在修前不存在。
- F1 的 `timeout -s INT` 實害只是推論,只實測了遮罩繼承。

最高嚴重度:minor
