severity: major

我在 531d1bb 的臨時 clone 上逐 hunk 走過整份文件包,也跑了證據包相關的測試子集。
- 證據包相關測試:`-k evidence_pack` 181 案、`-k lens_evidence` 115 案全綠。
- 掛鉤與守衛:掛鉤兩組(6 案、7 案)、`-k spec_freeze` 126 案、`-k lens_fail` 10 案、`t_command_index_complete`、`t_docs_enumeration_drift` 全綠。
- `lumos doctor` 0 issues。

主要問題只有一個:被審範圍裡的計劃有一行回頭條件,在 531d1bb 已經成立,推送閘會擋。

## Finding 1:計劃的 secret-scan 回頭條件在 531d1bb 已經成立,推送閘擋下
severity: major
blocking: 是
引句:「REVISIT:[when-symbol:scripts/lumos::cmd_secret_scan][by:2027-03-31] secret-scan 進了主線,開始實作範圍 6,S17 與 S18 綁上測試」

- **位置**:`docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md:142`。
- **失敗場景**:這條回頭條件等 `cmd_secret_scan` 出現在 `scripts/lumos`。主線 PR #299 合進來後,它已經存在(`scripts/lumos:60971`),條件是新寫就已成立。推送閘對這種情況只認「綁了去處的照留」,其餘一律擋。
- **重現(未帶 LUMOS_SKIP_*)**:
  - 修後版(531d1bb):`python3.14 scripts/lumos drift check --diff 17c72e58e178dd2f87d4e020c31103109a0144e8..531d1bb39b218b56c6a298b5173a0bdb4d9ada95`,印「擋下:這次推送有 1 處要處理」,rc=1,點名計劃第 142 行。
  - 修前版(51f9d242):`grep -c "def cmd_secret_scan" scripts/lumos` 得 0,`drift check` 只列一筆不擋的 c2,沒有這一行。
  - 改法:照它印的指令 `lumos drift ack … --kind probe --tracked-in <去處> --reason …`,或把這行改寫成歷史說法。
- **歸因:未判定**。修補差異沒碰這行。條件由合併主線(秘密掃描 PR #299)讓 `cmd_secret_scan` 出現而成立,屬於合併造成的整合缺口,不是修補回歸。
- **相鄰 hunk**:`範圍 6 這次不做` 與這行互相呼應。

## Finding 2:secret-scan 已進主線,計劃、Systems 筆記與程式註解還寫「未進主線」,S17/S18 綁的測試不存在
severity: minor
blocking: 否
引句:「密鑰掃描等 secret-scan 進主線才接(計劃的 REVISIT)」

- **過期說法**:
  - `Systems/證據包.md:42`「密鑰掃描等 secret-scan 進主線才接」。
  - 計劃第 46 行「寫這版時在本機分支 `csharp-sec-b`」與「它合進主線之前這一項不實作」。
  - `scripts/lumos:81862` 的註解「密鑰掃描(secret-scan)等它進主線才接」。
  - 主線的 `secret-scan` 目前沒有 `--json` 模式,呼叫端是 `cmd_secret_scan(repo, diff_range, push_remote, pushed_ref, push_state)`。接手的人讀到「還沒進主線」,會找不到介面。
- **S17 與 S18**:
  - 兩條帶 `[test:t_secret_scan_json_no_ledger]` 與 `[test:t_evidence_pack_security_not_scanned]`,`scripts/test_lumos.py` 裡這兩個都沒有。
  - 重現:`python3.14 scripts/lumos spec-trace Projects/證據包產生與派工注入_計劃` 印「⚠ [S17] 懸空(寫錯)」與「⚠ [S18] 懸空(寫錯)」,rc=0,不擋。
- **歸因:未判定**。範圍 6 本來就是這次不做。

## Finding 3:ARCHITECTURE.md 的 CLI 圖 LOOP 葉節點沒列 evidence-pack
severity: minor
blocking: 否
引句:「## 3. CLI 子命令家族 (107 個頂層命令)」

- **位置**:`ARCHITECTURE.md:129` 的 LOOP 葉節點列了 `spec-freeze(設計審派工前凍結計劃)`,沒有 `evidence-pack`。
- **重現**:`grep -n "evidence-pack" ARCHITECTURE.md` 沒有結果。
- **影響**:`t_docs_enumeration_drift` 只守總數,所以綠。接手的人看圖找不到產生證據包的指令。
- **歸因:有證據的原有漏查**。這次改動只改了總數,沒補葉節點。

## Finding 4:新 lumos 配舊掛鉤會靜默拿不到證據包,三份操作文件都沒教怎麼確認
severity: minor
blocking: 否
引句:「派工掛鉤會把證據包段放在派工附加內容最前面([[Systems/證據包]]);Codex 編排第一版不附。」

- **失敗場景**:舊掛鉤不認 `LUMOS-EVIDENCE:`,標記行留在派工詞裡,審查席拿不到證據包,也沒有「證據包沒附上」那一行。
- **依據**:`scripts/hooks/claude/dispatch-lens-hook.py:616` 的註解承認「掛鉤是複製進使用者目錄的,兩邊版本錯開是常態」。
- **缺什麼**:`lumos-code-loop` SKILL、`commands/06`、`Systems/證據包` 的「怎麼用」都沒寫「先確認掛鉤是新版、派工詞裡真的出現 `[證據包]` 段」。
- **歸因:未判定**。我沒有實測舊掛鉤。

## 規定要求的三問(修補鏡頭)
**① 原問題修復的行為證據(修前與修後同一輸入)**
- **G1 讀端防護共用**:
  - 輸入:臨時 repo 的 14 條路徑,涵蓋正常、不存在、資料夾、末段與上層符號連結、`..`、絕對路徑、剛好 1 MB、超過 1 MB、`.git`、雙斜線。
  - 命令:對兩版各跑 `_lens_evidence_load(root, path)`。
  - 結果:兩版逐行相同。
  - 判定:已修復,而且行為保持。
  - 未驗:沒有拿修前版跑 spec-freeze 的逐案原始輸出,只有後版 126 案全綠。
- **G8 大小上限**:
  - 輸入:2000 筆 200 個中文字檔名的密鑰命中,加 100 筆 lint。
  - 命令:`_evidence_pack_build(...)`。
  - 修前:丟 `ValueError: 證據包刪完可刪的來源還是超過 1048576 位元組`。
  - 修後:寫出 1042247 位元組,留 1462 筆密鑰,密鑰狀態列記另有 538 筆(留下加另有=2000),lint 全刪並記 100 筆。
  - 判定:已修復。
- **G9 放行筆數**:
  - 輸入:`_evidence_lint_row` 餵 `{"ran":["a"],"status":"clean","waived":3}`。
  - 修前:詳情是「跑了 1 條命令」。
  - 修後:詳情是「跑了 1 條命令;另有 3 筆已放行」。
  - 判定:放行筆數已修復。乾淨一列兩版相同。
  - 未驗:「預算類全沒跑到」的分支我的合成輸入沒觸發到(那個臨時 repo 沒宣告檢查),只靠 `t_evidence_pack_lint_not_checked`,標未判定。
- **G12 bad_range**:
  - 命令:`t_evidence_pack_range_edges`(後版綠)。
  - 修前版沒另跑,標未判定。程式上確認格式錯回 `bad_range`、提交不存在仍是 `git_failed`,而修補案例的敘述寫「提交不存在也回 bad_range」,這點與程式不符。

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- 正常路徑端到端實跑成立:
  - 在 clone 上對 17c72e58..531d1bb 跑 `evidence-pack`,寫出 1 筆,只多了 `governance/review-reports/` 下那一檔,沒有寫帳。
  - 同範圍用 `dispatch-lens --evidence` 與 hook,evidence 段在圖譜逾時時照附。
  - 相同內容重跑成功。
  - 路徑含空白與中文可用。
- 錯誤路徑:`--out` 在 cwd 子目錄寫法錯時,說明清楚。
- 相鄰呼叫:
  - `_lens_emit_with_extra` 另一個呼叫端(設計審目標架構段)沒傳 prefix,輸出路徑與舊碼相同。
  - 掛鉤 `LENS_FAIL_REASONS` 與 `_LENS_FAIL_CODES` 的鍵集合測試仍綠。
  - `_LENS_EVIDENCE_FAIL_CODES` 與原因句表鍵都是 9 個,相同。

**③ 新發現的同案例前後**
- 只有 Finding 1,修前沒有、修後有,原因是合併了主線,見上。
- Finding 2、3、4 沒有可比較的前後版行為,已在各條註明歸因。

## 知識同步與接線
- **版本組合**:
  - 舊 lumos 配新掛鉤:`--evidence=` 不被任何選項縮寫吃掉,rc2 且沒有輸出,掛鉤拿掉那個元素重叫,圖譜段照附。
  - 新 lumos 配舊掛鉤:標記行被忽略,見 Finding 4。
  - 失敗分支裡證據包段排在逾時說明之後,計劃寫的「最前面」只適用於 rc0。這是設計取捨,不算缺陷。
- **三份文件對程式**:失敗代碼(9 個讀端代碼、8 個產生端代碼含 `bad_range`)、`evidence_fail` 與 `pack_fail` 欄位名、`evidence_pack.gate` 鍵名與四種壞設定的警告、標記行格式、只取第一條標記行、NUL 與孤立代理字元不傳、`_lens_emit_with_extra` 的 prefix 行為,逐句對上程式。
- **命令總數**:`--help` 實數 107,`ARCHITECTURE.md` 與 `reference.md` 都寫 107。`lumos-code-loop` SKILL 與 `commands/06` 的 evidence-pack 步驟與實際行為一致,沒有撞牆。唯一遺漏是 Finding 3 與 4。

## pitfalls manifest(1 條)
- `scripts/lumos:81627` 的 `open(`(實為 `os.open`)判誤報。`_read_nofollow_capped` 用 `fdopen`,失敗時 `except BaseException` 自己 `os.close(fd)`,成功路徑走 `with fh`,每條路徑都有關閉。

## 圖譜固定席逐條答
- **`pitfalls-code-loop`(★RISK★)**:不影響。證據包以 `no_lint=True` 呼叫 `cmd_pitfalls`,不動 pitfalls 本身。「pitfalls --diff 排除 governance/review-reports/」那條合約沒被碰,證據包寫在那個資料夾,不會被自己掃到。
- **`guard-kill`**:不影響。
  - rc 優先序的合約:diff 沒碰 guard kill。
  - `--json` 純度的合約:新增的 `_json_text_escaped` 呼叫在證據包路徑,不碰 guard kill 輸出。
- **`lumos-cli-read`**:不影響。diff 沒碰 `search` 的 superseded 過濾。
- **`bound-tests-gate`**:不影響。這次沒新增合約綁測試。新增測試都存在,S17/S18 的兩個名字是計劃條款綁定,不是 INVARIANT。
- **`loop-convergence-recording`(★RISK★)**:不影響。證據包不寫帳、不改收斂判定。新增檔 `rN-evidence.json` 放在回合資料夾,我找不到任何以萬用字元掃回合 `r*-*.json` 的程式。
- **`lumos-cli-lifecycle`**:不影響。re-inject 只動 CLAUDE.md 哨兵之間內容,這次沒碰。掛鉤複本問題見 Finding 4。
- **`design-loop`**:不影響。設計審 `--spec` 帶 `--evidence` 時只印「提醒」並忽略,輸出與之前相同。
- **`reversibility-governance-ledger`(★RISK★)**:不影響。這次沒新增可逆性標記,證據包只寫卷證檔、不寫治理帳。
- **新增殘留段**:鏡頭算不出,我自己翻過 diff 與治理帳。這次沒有新增殘留決策或殘留問答,所以沒有編號被換掉、也沒有同一問答被改字重問的情況。

最高嚴重度:major
