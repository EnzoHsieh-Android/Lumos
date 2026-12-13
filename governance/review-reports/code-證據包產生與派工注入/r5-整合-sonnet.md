severity: minor

## 整合席(r5)報告

我在臨時 clone 裡逐 hunk 對過 diff、`scripts/lumos` 與掛鉤。修補程式本身修好了,核心文件也對得上程式。沒有 blocker 或 major,剩 3 條 minor。

### Findings

**F1 文件對「該貼整行還是只貼值」前後矛盾,照做會撞牆**
severity: minor
blocking: 否
引句:「LUMOS-EVIDENCE: {lumos evidence-pack 印的那一行冒號後的值;這輪沒產證據包就整行拿掉}」
- 範本(`skills/lumos-design-loop/templates.md` §3,模板第 180 行)要貼「冒號後的值」。`skills/lumos-code-loop/SKILL.md` 一輪怎麼跑第 1 步和 `commands/06-代碼審與推送.md` 第 7 行都寫「把它印的 `LUMOS-EVIDENCE:` 那一行原樣貼進每一席的派工詞」。設計審的 `LUMOS-SPEC` 範本慣例也是整行原樣貼。
- 失敗場景:照 SKILL 把整行貼進範本的 `LUMOS-EVIDENCE: ` 之後,值會變成 `LUMOS-EVIDENCE: governance/…#sha`。
- 我直接叫 `_lens_evidence_read(".", "LUMOS-EVIDENCE: governance/review-reports/x/r1-evidence.json#<64 個 0>", "a..b")`,回 `('outside', None)`。
- 結果是派工附加內容只有一句「證據包沒附上:路徑要是 repo 根起算…」。不是靜默失敗,但證據包整份附不上,要自己發現是貼錯。
- 歸因:未判定,這是文件問題,不涉及修補。
- 佐證:`scripts/lumos:80465`(`_dispatch_lens_evidence` 與 `_lens_evidence_load`)。

**F2 `_lint_spawn` 的「誠實邊界」註解過期:訊號遮罩現在連 SIGINT、SIGHUP 一起被子程序繼承**
severity: minor
blocking: 否
引句:「預設動作或忽略的訊號不會丟例外,不用擋。擋住的訊號在登記完、解除時才送到。」
- 修補把 SIGINT、SIGHUP(處理器是 Python 函式時)也加進遮罩。遮罩跨 fork 與 exec 繼承,檢查工具和 choice-kill 的測試命令因此也收不到這兩個訊號。
- `scripts/lumos:48294-48297` 的 `_lint_spawn` docstring 仍只寫「先擋住 SIGTERM」「檢查工具因此收不到 SIGTERM」。修補的說明和 `Systems/證據包` 的 WHY 都沒提子程序繼承。
- 實測:`_lint_spawn(argv=[python, -c, "印 pthread_sigmask 結果"])`,處理器設成丟例外。
  - 修前版(`1a5a96ade`)子程序被擋 `[15]`。
  - 修後版(`0cdf553ff`)子程序被擋 `[1, 2, 15]`。
- 風險:被審專案的測試若依賴對自己送 SIGINT(例如測試命令自殺式 `os.kill(os.getpid(), SIGINT)`),會卡住。這個我沒有實例,只證到繼承事實,不報成 major。收尾不受影響,因為收工具走 SIGKILL。
- 歸因:有證據的修復造成的行為變更(修前 `[15]`、修後 `[1,2,15]`);文件沒跟上則是新增的漏寫。

**F3 工單 `Issues/證據包截斷多刪與測試缺口.md` 條列編號順序錯**
severity: minor
blocking: 否
引句:「5. **超長路徑段的原因句誤導**(代碼審 r4 邊界 #5)」
- 條列順序是 1、2、3、5、4,「5.」排在「4. 混送訊號留暫存」之前。後人引用「第 4 條」「第 5 條」會對錯。
- 歸因:未判定。

### 三問
**① 原問題的修復效果**
- 已驗,有行為證據。
- claim:開程序到登記之間收到 SIGINT、SIGHUP、SIGTERM,收尾後那支程序不在。
- input:`t_evidence_pack_spawn_window_signals` 的子程序腳本(`_SPAWN_WINDOW_CHILD`),三個訊號處理器都丟 KeyboardInterrupt,`Popen._execute_child` 開完立刻對自己送訊號。
- expected:`ki 1 gone`。
- case_source:該腳本逐字(修後版 test 檔抽出),兩版用同一份。
- 命令:`python3.14 -c <腳本> <lumos 路徑> <訊號>`,cwd 為新建暫存目錄。
- 結果如下,載入版本由 `SourceFileLoader` 的路徑決定。

| 版本 | SIGINT | SIGHUP | SIGTERM |
|---|---|---|---|
| before(`1a5a96ade`) | `ki 1 alive` | `ki 1 alive` | `ki 1 gone` |
| after(`0cdf553ff`) | `ki 1 gone` | `ki 1 gone` | `ki 1 gone` |

- 結果:SIGINT、SIGHUP 這兩個訊號才是修復對象,修前會漏收,修後收掉。
- 歸因:有證據的修復。
- 該測試用 `python3.14 scripts/test_lumos.py -k t_evidence_pack_spawn_window_signals` 在修後版 6/6 綠。

**② 修補處正常、錯誤與相鄰呼叫路徑**
- preserve 路徑成立,我在 `9290fca3f` 上跑,全綠:
  - `t_evidence_pack_sigterm_reaps` 24 項
  - `t_lint_new_worktree_sigterm` 8 項
  - `t_secret_scan_interrupt_kills_tool` 3 項
  - `t_secret_scan_touched_spawn_and_kill` 8 項
- `_ss_touched` 共用同一支遮罩。解除時延遲到的 SIGINT 落在已登記之後,由登記表持有者(`_lint_wt_end`)收,不漏。
- 副作用只有 F2。
- 其他修補測試我各改壞一處,都翻紅:

| 改壞的位置 | 翻紅的測試 |
|---|---|
| 編號雜湊少算 `line` | `t_evidence_pack_stable_ids` |
| 編號雜湊少算 `commit` | `t_evidence_pack_stable_ids` |
| 行號改字串排序 | `t_evidence_pack_stable_ids` |
| 空範圍判斷排在主線判斷前 | `t_evidence_pack_range_edges` |
| 編號格式比對 `fullmatch` 改 `match` | `t_lens_evidence_pack_sanitized` |
| 開關判斷挪到讀檔之後 | `t_lens_evidence_pack_gate_off` |
| 移除範本任一份的 `pkill` 禁令(測第 6 份與第 10 份) | `t_templates_rm_literal_absolute_path` |

- 工單載明的測試缺口屬實:`_evidence_pack_run` finally 的 `_lint_wt_end` 換成 `pass`,以及拿掉 `_LINT_WT_REG["work"] = work`,`-k t_evidence_pack` 都零紅燈。這兩項工單已自陳,並綁了 REVISIT。

**③ 新發現的同一案例修前修後**
- F1、F3 是文件,沒有修前修後分別。
- F2 的繼承實測見上,修前 `[15]`、修後 `[1,2,15]`。

### manifest 判定
- pitfalls-builtin 1 條,`scripts/lumos` 資源類 `open(`:誤報。
- 命中的是 `_read_nofollow_capped` 的 `os.open`。`fdopen` 失敗時自己 `os.close(fd)`,成功後由 `with fh` 關閉。
- 行號是修補前版本的行號。

### 圖譜固定席(逐條答)
- 派工鏡頭的固定席 8 篇,這份 diff 不會破壞它們宣稱的合約。
- 圖譜鏡頭附的「新增殘留」段算不出來(鏡頭逾時),我自己翻 diff:沒有改 `governance/residual-index.json`,也沒改帶殘留決策的筆記。所以沒有換編號或改字重問的問答,也沒有「第二個代理」的疑問。
- `lumos-cli-read`:`search` 預設排除 superseded 的 INVARIANT。diff 只新增 `evidence-pack` 命令與 `dispatch-lens --evidence`,沒動 search,不影響。
- `pitfalls-code-loop`:`pitfalls --no-lint` 在證據包裡被同程序呼叫。行為在既有旗標上,沒改 tier 判法,不影響。
- `guard-kill`:rc 優先序與 `--json` 純度都沒動,不影響。
- `測試假綠形態`:要求還原翻紅釘配前置斷言。新測試帶 `★前置★` 斷言(真的開了程序、真的丟出 KeyboardInterrupt),並且修前版實測會紅,符合。
- `bound-tests-gate`、`design-loop`、`lumos-cli-lifecycle`:
  - `dispatch-lens-hook.py` 只加 `--evidence=` 轉參數和舊版退路。
  - `LENS_FAIL_REASONS` 與 `_LENS_FAIL_CODES` 的鍵集合相等測試 3/3 綠,證據包另立 `_LENS_EVIDENCE_FAIL_CODES`,沒破壞相等規矩。
  - `t_lens_evidence` 128/128、`t_lens_hook_evidence` 7/7 綠。
  - re-inject 不涉及。
- `loop-convergence-recording`:沒動收斂帳,不影響。

### 本案特定鏡頭結論
- **三篇 Systems 與計劃對 `scripts/lumos` 逐句對得上,沒有被程式推翻的摘要句。**
  - 失敗代碼、rc(base_not_mainline 為 4、其餘 2、中斷為 130)、`LUMOS-EVIDENCE:` 行格式、`evidence_pack.gate` 鍵與 on/off/看不懂當 on 的警告、`_EVIDENCE_PACK_FAIL_CODES`、`_LENS_EVIDENCE_FAIL_CODES` 與原因句表,都一致。
  - 排序與編號、1 MB 截斷優先序、來源狀態「部分沒檢查」分類也都一致。
  - 強制結束訊息說 `lumos-lint-*.sarif` 留給清殘骸,`_lint_new_clean_stale` 確實會刪系統暫存區的該檔與 `.lumos/lintbase-*`(超過一天)。
- **兩種版本組合:**
  - 舊 lumos 配新掛鉤:argparse 回 rc2 且 stdout 空,掛鉤拿掉 `--evidence=` 重叫,照附圖譜段。
  - 新 lumos 配舊掛鉤:舊掛鉤不傳參數,證據包靜默不附。`Systems/證據包`〈怎麼用〉第 2 步已如實寫這一點。
- **`_lens_emit_with_extra` 其他呼叫端:**
  - 設計審的 arch 段(`scripts/lumos:82372` 附近)不帶 `prefix`,輸出行為與改前相同。
  - 設計審帶 `--evidence` 時印一行提醒並忽略。
- **命令總數與文件:**
  - `lumos --help` 的 choices 共 108,含 `evidence-pack`,與 `ARCHITECTURE.md`、`reference.md` 的 108 一致。
  - `t_docs_enumeration_drift` 16/16 綠。
  - `lumos drift check --diff 1e944cd3f..9290fca3f` 無名稱消失,只列 1 項判不了的既有 RULE(因 `scripts/lumos` 超過 2 MB)。
  - `note-shape --diff` rc0,`lumos doctor` 為 0 issues。
  - `lumos lint` 對三篇 Systems、計劃、工單各 0 問題,只有 `codex-harness` 的 2 個既有 FACT 缺來源警告,不是這次改的。
- **回頭條件:**
  - 計劃的 REVISIT 2027-01-31(範圍 6)尚未到期,也沒成立。
  - `spec-trace` 顯示 S17、S18 綁的 `t_secret_scan_json_no_ledger`、`t_evidence_pack_security_not_scanned` 目前「懸空(寫錯)」。這是範圍 6 排後續分支的已知狀態,不影響 `note_shape.test_refs=block` 的推送檢查(實跑 rc0)。
  - 待範圍 6 實作時需補測試,否則 `spec-trace` 會持續報懸空。
- **工單的數字抽驗屬實:**
  - 100000 筆 lint 輸出 450 位元組、留 0 筆。
  - 60000 筆留 3671 筆(工單寫約 1700–3600,量級一致)。
  - 預算最多約容 7829 筆。

### 未驗範圍
- 沒有跑全套測試,只跑上列子集。
- F2 的繼承副作用沒有對真實 choice-kill 測試命令實測。

### 清理
- 我已用字面路徑刪掉自己建的 6 個 `gctl-run-*` 暫存現場。
- 我的整個臨時層 `/tmp/lumos-seat-work/code-證據包產生與派工注入/整合-sonnet` 已刪。
- 模板變異測試留下的 2 個 `gctl-run-*` 現場因無法確認名稱而沒刪,在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下,同一時段還有別席的現場,請編排者用 `lsof +D` 自行確認。

最高嚴重度:minor
