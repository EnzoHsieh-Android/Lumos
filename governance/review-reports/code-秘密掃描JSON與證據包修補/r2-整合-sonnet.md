severity: minor

整份差異我讀完了,只找到一條不擋的小問題。純靠測試、不靠實跑的主張,下面都標明了。有兩點要先知道:

- 實驗用的 clone 在中途被外部清掉(目錄只剩 `t3`),所以我重新 clone 了前後兩版再跑 UTF-16 對照。
- 清掉的原因不明,我沒查。我自己的收尾已照指令用字面路徑 `rm -rf` 刪了我那一層。

## Finding

### F1 `secret-scan --json` 的 `--help` 說的形狀少了 `unseen`
severity: minor
blocking: 否
引句:「hits 每筆只有規則、檔、行、提交前 8 碼與指紋),離開碼一律 0(用法錯照回 2),不寫治理帳與狀態檔」
- 位置:`scripts/lumos` 的 `ssp.add_argument("--json", ...)` 說明字串,即 `r2-pkg-src.patch:1344-1346`。
- 失敗場景:接手的人照 `lumos secret-scan --help` 寫解析端,會以為輸出只有 `{"status","hits"}`。實際輸出是 `{"status","hits","unseen"}`,`unseen` 在 UTF-16、含 NUL、沒讀的檔、合併提交、已放行命中時非零,證據包靠它記「部分沒檢查」。
- 重現:`python3.14 scripts/lumos secret-scan --diff B..H --json` 在 `unseen` 修補後的 `e583c8c64` 輸出含 `"unseen"`;`--help` 沒提它。計劃、`Systems/secret-scan`、`Systems/證據包` 三篇都已改寫成三鍵,只剩 `--help` 沒跟上。
- 歸因:有證據的修復回歸。修補前 `e5465cc59` 輸出只有兩鍵,`--help` 當時是對的;修補加了 `unseen` 時漏改 `--help`。

## 三問

**①原問題的修復效果**
- 測試用的輸入:`.lumos/config.json` 設 `secret_scan.gate=block`,範圍內加一支 UTF-16 編碼、內含 AWS 金鑰的檔。
- 預期:`unseen.utf16=1`,證據包記部分沒檢查。
- case_source:我自造,與作者的 `t_secret_scan_json_unseen` 同形。
- 修補前 `e5465cc59`:`{"status": "scanned", "hits": []}`。證據包 secret-scan 列是 `state=checked`、`掃完,0 筆命中`,也就是把看不到的記成乾淨。
- 修補後 `e583c8c64`:`{"status": "scanned", "hits": [], "unseen": {"utf16": 1, ...}}`。證據包列是 `state=partial`、`掃完,0 筆命中;沒看到:UTF-16 檔 1 支`。
- 歸因:有證據的修復有效。

**②修補處的正常、錯誤與相鄰路徑**
- 正常路徑:一般命中輸出單行 JSON、離開碼 0,工作樹沒多出治理帳或狀態檔。證據包端到端產出 `state=checked`,條目帶指紋。
- 錯誤路徑:
  - 用法錯(缺 `..`、起點解不出)離開碼 2、stdout 無物件。
  - PATH 上沒有 gitleaks 得 `not-installed`、離開碼 0。
  - tip 的 config 壞掉但其他版本開著,三版取最嚴,仍是 `scanned`。
- 相鄰路徑:不帶 `--json` 的推送前模式沒被靜音開關改到。
  - 沒有 gitleaks 時仍印「沒檢查」、離開碼 3。
  - `_SS_QUIET` 只在 `_ss_json_run` 進出時設回,`print` 全是 stderr,治理帳寫入點都在開關後面。
  - 我拿掉 `_ss_record_passed` 的靜音後,`t_secret_scan_json_no_ledger` 和 `t_secret_scan_json_status_map` 翻紅。
- 其他實跑:
  - 100000 筆 lint 留下 7445 筆,獨立量法的最多容得下是 7446,檔 1048551 位元組,3 秒內。
  - 把 `_lint_spawn_preexec` 的解除集合換成空集合後,`t_lint_spawn_child_mask_clean` 翻紅。
  - 證據包開關讀可信版本:`.lumos/config.json` 在分岔點版本是捷徑檔時,模式 on 並附警告,與計劃 S19 一致。
  - 作者列的守衛測試我跑了 `t_secret_scan_json`(75 過)和 `t_evidence_pack`(221 過),其餘 `t_evidence_gate_trusted_ref` 等沒單獨跑。
- 歸因:正常、錯誤與相鄰路徑修前修後都成立,沒見回歸。

**③新發現的同一案例修前修後**
- 只有 F1。`e5465cc59` 時 `--help` 與輸出相符,`e583c8c64` 時 `--help` 缺 `unseen`,所以是修補造成的回歸(文件面,不影響行為)。

## 本案特定鏡頭
- **狀態名與欄名**:八種狀態名、`state` 與 `not_checked` 欄名、離開碼 0 與 2 都與程式一致。
  - 計劃寫「只有 scanned、nothing 且 `unseen` 全零才算有檢查」,程式一致。
  - `_SsNotScanned` 在叫工具之前的 git 查詢逾時(約 `scripts/lumos:61204`)映成 `error` 而非 `timeout`;文件只說「叫工具逾時、時間用完」是 `timeout`,沒有說錯。
- **工單條款**:
  - 〈什麼條件算修好〉的第一條成立。
  - 標記行三處同一種貼法,`templates.md`、`06-代碼審與推送.md`、`lumos-code-loop/SKILL.md` 都是「印的 `LUMOS-EVIDENCE:` 那一行原樣貼」。
  - `lumos-lintproj-*` 走「已知殘骸加測試」那條,程式裡有 `_LINT_PROJECT_WT_PREFIX` 加 `sweep_repo`,與寫的一致。
- **工單 Issue 殘留**:`Issues/證據包截斷多刪與測試缺口` 已標 resolved,但〈現在怎麼繞〉第一條仍寫截斷的繞法。這只是過期措辭,不擋。
- **去重鍵加指紋**:已隨 `_evidence_pack_items` 改動落地,id 撞號走 `-2` 尾碼。

## manifest 判定
1 條 claims(`scripts/lumos:62023`,`global _SS_QUIET`,併發類):誤報。
- 這個旗標只在 `_ss_json_run` 單執行緒進出時設回,證據包同程序依序呼叫。
- `_ss_touched` 的 `threading.Timer` 只呼叫 `_kill_proc_group`,不碰這個旗標。
- 併發在本 repo 判範圍外。

## 圖譜固定席逐條答
- `lumos-cli-read`(INVARIANT:search 預設排除 superseded):不影響。diff 沒碰 `search` 與濾網。
- `guard-kill`(rc 優先序、`--json` 恰一行):不影響。這次沒碰 `guard kill` 的 rc 判定與 JSON 純度。
- `bound-tests-gate`(對綁定測試逐支真跑):不影響。沒碰 `code-loop check` 與綁定測試判定。
- `lumos-cli-lifecycle`(re-inject sentinel):不影響。沒碰 `inject` 與 sentinel。
- `測試假綠形態`(還原翻紅釘要配前置斷言):沒有被破壞。新測試帶前置斷言,例如 `t_lint_spawn_child_mask_clean` 先驗「父程序確實擋了三個訊號」,`t_evidence_pack_cut_exact_cap` 先驗整份剛好等於上限。我改壞兩處都翻紅。
- `design-loop`(處置閘第五步,審材要是 `.md`):不影響。這次沒碰處置閘。
- `pitfalls-code-loop`(RISK)、`loop-convergence-recording`(RISK):不影響。沒改 pitfalls 或收斂記帳程式。
- 超出上限只列名的節點:沒有牽連到。
- 「這次新增的殘留算不出來」那一段,答「無」。編排者已查 `git diff --stat a71be7b83..HEAD -- governance/residual-index.json` 是空的,所以沒有新增殘留,也沒有換編號或改字重問的問答。

## 未驗範圍
- 中斷與強制結束時 `lumos-secret-scan-*` 暫存資料夾被刪(`t_evidence_pack_secret_scan_interrupt`、`t_evidence_pack_secret_tmp_on_force`):只看了程式與文件,沒有自己送訊號驗。
- 沒驗多執行緒下 `preexec_fn` 的安全性;靠文件已寫明的同類風險。
- `t_evidence_gate_trusted_ref` 等其餘守衛測試沒逐一改壞。

最高嚴重度:minor
