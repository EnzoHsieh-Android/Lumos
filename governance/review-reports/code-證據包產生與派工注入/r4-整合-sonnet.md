severity: minor

**整合席 r4 報告:沒有 blocker 或 major,有 3 條 minor。** 我另外跑了修補的修前、修後比對。

## 發現

### 1. 派工範本 §3 沒有 `LUMOS-EVIDENCE:` 的位置
severity: minor
blocking: 否
引句:「凍結材料的同時背景跑 `lumos evidence-pack <base>..<head 完整提交編號> --out governance/review-reports/<編號>/rN-evidence.json`」
- 這句在 `skills/lumos-code-loop/SKILL.md`:44。同一個 §3(`skills/lumos-design-loop/templates.md`:179)只有 `LUMOS-IMPACT: {base}..{head 完整提交編號}`。
- `LUMOS-ROLE-CARDS:`、`LUMOS-ARCH-TARGET:` 在範本裡都有位置(194、369 行),證據包這行沒有。
- 範本自己寫「派工以本檔為準,SKILL 內嵌是摘要」(`templates.md`:16)。照範本派工的人不會貼這行,證據包不會到審查席眼前,也沒有任何錯誤訊息。
- 實例:這一席收到的派工詞第 1 到 7 行有 `LUMOS-IMPACT:`,沒有 `LUMOS-EVIDENCE:`。
- 重現:`grep -c "LUMOS-EVIDENCE" skills/lumos-design-loop/templates.md` 回 0。
- 歸因:未判定。這一缺口修前修後都有,本輪沒改 §3。

### 2. 〈怎麼用〉只怪舊掛鉤,漏了「掛鉤叫到舊版 lumos」這條靜默路徑
severity: minor
blocking: 否
引句:「掛鉤是安裝時複製進使用者目錄的,舊版掛鉤不認這一行、會靜默不附,也不印「證據包沒附上」;沒看到就重跑工具鏈的 `install.sh` 更新掛鉤再派。」
- 掛鉤用 `_trusted_lumos()` 找 lumos:先找 PATH 上的 `lumos`,其次 `~/harness/lumos-toolchain/scripts/lumos`。這是安裝版,不是會談專案目錄裡的檔。
- 這台機器的 `lumos` 指到 `~/harness/lumos-toolchain/scripts/lumos`。這個檔停在 main,main 還不認 `--evidence`。
- 新掛鉤配這支舊 lumos:舊 lumos 回 rc2 空輸出,掛鉤拿掉 `--evidence=` 重叫,只附圖譜段,沒有任何說明。
- 照文件重跑 `install.sh` 只換掛鉤,救不了這一種,使用者會空轉。
- 實跑:`python3.14 hookrun.py scripts/hooks/claude/dispatch-lens-hook.py <repo> "<LUMOS-IMPACT 加 LUMOS-EVIDENCE 派工詞>"`。派工詞的標記行是 `a0ea8df..1a5a96a` 與對應證據包 sha。附加內容只有圖譜段(「圖譜沒有釘到節點」那段),沒有證據包段,也沒有「證據包沒附上」。
- 同一組參數直接叫 repo 內的新 lumos:`python3.14 scripts/lumos dispatch-lens <範圍> --repo . --json --evidence=…` 的 `evidence_text` 有內容。
- 掛鉤行為本身符合計劃 S11。要補的是文件:沒看到證據包段時,另外檢查 `lumos` 是不是已更新到含 `--evidence` 的版本。
- 歸因:未判定。這是 r4 前就有的文件缺口。本輪只補了「要有 LUMOS-IMPACT、在會談專案目錄產」,沒補這一條。

### 3. 派工範本新加的「禁 pkill、killall」沒有測試守
severity: minor
blocking: 否
引句:「要停掉自己開的程序只准殺你自己記下的 pid 或程序群組,不准用 pkill、killall 這類按名字殺程序的指令」
- 這句出現在 10 份派工詞第二行(32、83、150、253、277、301、340、361、448、587 行)。
- `t_templates_rm_literal_absolute_path` 比對的 `_RM_LITERAL_RULE` 只含「刪檔…變數接路徑」那段,不含新子句。
- 變異:在我的臨時 clone 把這句從 10 份全拿掉,`-k t_templates_rm_literal_absolute_path` 回 8 passed、0 failed,`-k t_seat_templates_carry_marker` 回 19 passed、0 failed,測試都不紅。
- 這句是 r3 跑滿回顧的改進項。它擋的是席位用 `pkill -x sleep` 殺到別會談的程序。
- 歸因:未判定。缺口出在修補新加的條款上,不是既有行為退步。修前版沒有這句。

## 其他小處(沒給嚴重度,不算 finding)
計劃範圍 5 寫「超過 50 筆印「另有 N 筆,全文在 rN-evidence.json」」。程式印的是「(另有 N 筆,全文在證據包檔)」(`scripts/lumos`:80440)。照計劃字面去搜 `rN-evidence.json` 找不到,測試比的是程式字樣。

## manifest 判定
1 條 claims:`scripts/lumos:81627`,`os.open(`。判誤報。
- `_read_nofollow_capped` 裡 `fdopen` 失敗會 `os.close(fd)`。
- `fdopen` 成功後交給 `with fh`,所有路徑都會關。
- 檔案類型已由 `_repo_file_lstat_why` 擋成一般檔。FIFO 或裝置檔進不到 `open`。

## 圖譜固定席
- 全部 8 篇固定席都不受影響,各篇原因如下。
  - `lumos-cli-read`(search 預設排除 superseded):diff 沒動 search。
  - `pitfalls-code-loop`:只是以 `no_lint=True` 呼叫既有的 `cmd_pitfalls`,簽名與行為沒改。
  - `design-loop`(處置閘第五步):不涉及。
  - `bound-tests-gate`、`guard-kill`、`loop-convergence-recording`:沒碰閘邏輯。
  - `lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容):沒動 install 與 re-inject。
  - `測試假綠形態`(還原翻紅釘要有前置斷言):新加的 gate_off 捷徑資料夾案例有「★前置★」斷言;大寫 sha 與換行案例各自能讓變異翻紅(見下)。
- 「超出上限只列名」那批節點:diff 沒改它們管的行為,視為不影響。
- 殘留段:
  - `a0ea8df..1a5a96a` 沒動 `governance/residual-index.json`,repo 裡也沒有這個檔。
  - `docs/.governance-log.jsonl` 新增 50 行,種類是 `spec-gate`、`design-loop`、`anchor-approve`、`fix-check`、`drift-check` 等,0 筆 `residual-ask`。
  - 結論:沒有新增殘留,沒有換編號或改字重問的問答。

## 本案特定鏡頭
- **失敗代碼表**
  - `_LENS_EVIDENCE_FAIL_CODES` 與 `_LENS_EVIDENCE_FAIL_REASONS` 都是 9 個鍵、集合相等。
  - 掛鉤的 `LENS_FAIL_REASONS` 沒被動。`t_dispatch_lens_fail_codes_match_hook` 3 passed。
- **兩種版本組合**
  - 新掛鉤配舊 lumos:靜默拿掉 `--evidence=` 重叫(見 finding 2)。
  - 新 lumos 配舊掛鉤:掛鉤不傳參數,只附圖譜段,也靜默。
- **`_lens_emit_with_extra` 的其他呼叫端**
  - 唯一另一個呼叫端是 `_dispatch_lens_spec_with_arch`(`scripts/lumos`:81496),不帶 prefix。
  - 人讀路徑與 JSON 路徑輸出跟改前相同。
- **命令總數**
  - `lumos --help` 數出 107。ARCHITECTURE、reference.md 的 107 都對得上。
  - `t_docs_command_count` 通過。
- **直接跑 CLI**
  - 在 `a0ea8df..1a5a96a` 範圍跑 `evidence-pack --out governance/review-reports/zz-sonnet/r1-evidence.json`,rc0,印出可貼的標記行。
  - 同一指令重跑,內容相同,成功。
- **派工鏡頭邊界輸入**
  - `--evidence=` 空值、沒有 `#`、`..` 路徑、絕對路徑、尾端空白、路徑含換行,都附一行說明、rc 不變。代碼依序是 `sha_mismatch`、`sha_mismatch`、`outside`、`outside`、`sha_mismatch`、`missing`。
  - 範圍不同的證據包回 `range_mismatch`。
- **doctor 與 drift**
  - `doctor` 回 0 issues。
  - `drift check` 無新阻擋,只有一條既有的「判不了」提醒。
- **證據包相關筆記**
  - 證據包 Systems、計劃、Issue 三篇的 `lumos lint` 都是 0 問題。
  - 計劃的 S17 與 S18 綁的 `t_secret_scan_json_no_ledger`、`t_evidence_pack_security_not_scanned` 不存在。`lumos spec-trace` 標「懸空 2」。
  - 這是範圍 6 這次刻意不做,計劃有 REVISIT:2027-01-31,不算新缺陷。
- **Issue 的數字**
  - 我在 6000、7700、20000、60000、100000 筆上實測:6000 與 7700 筆全留,20000 筆留約 7500 筆,60000 筆留 3508 筆,100000 筆留 0 筆。
  - 跟 Issue 寫的 60000 筆約 1700–3600 筆、100000 筆整組刪光一致。

## 修補三問(f31–f35、G2、G3)
**1. 原問題修復效果**
- f31:證據包編號的六個去重欄位。
  - 在 `scripts/lumos` 的 `_EVIDENCE_ID_FIELDS` 把 `line` 拿掉。
  - 修前版測試(`before` clone,`1509b6b5`)`-k t_evidence_pack_stable_ids` 回 8 passed、0 failed,不紅。
  - 修後版同一變異回 11 passed、1 failed,翻紅。
  - 同樣拿掉 `rule`、`commit`、`source`:修前版測試只有拿掉 `line`、`rule`、`commit` 三種各跑一次,都不紅;`source` 只跑修後版,翻紅。
- f35:大寫 sha256。
  - 把 `_lens_evidence_read` 裡的 sha 檢查改成只收小寫,或拿掉 `.lower()`。
  - 修前版 `-k t_lens_evidence_pack_missing_note`(只跑「只收小寫」那個變異)回 38 passed、0 failed,不紅。
  - 修後版兩種變異都回 38 passed、1 failed,翻紅。
- f32、f33、f34:新測試在修後版通過。
  - `t_lens_evidence_pack_gate_off` 13 passed。
  - `t_lens_evidence_pack_sanitized` 9 passed。
  - `t_evidence_pack_range_edges` 9 passed。
  - 修前版這三組各自較少(11、4、7 passed),新案例是補的。
  - 我沒對這三組逐一做拿掉實作的變異。
- G2(文件):符合。
  - 掛鉤的 `rng` 來自 `LUMOS-IMPACT`,`CLAUDE_PROJECT_DIR` 當 `--repo`,沒有標記就整段不理。
  - 程式只收新增告警閘與 pitfalls 兩個來源,確實沒有 secret-scan。
- G3(派工範本):內容已套到 10 份派工詞,但缺測試守(finding 3)。

**2. 修補處與相鄰路徑**
- 本輪沒改 `scripts/lumos`、掛鉤。`git diff 1509b6b..1a5a96a` 在這兩處為空。
- `-k evidence` 在修後版 1009 passed、0 failed。

**3. 新發現在修前、修後各是什麼**
- finding 1 與 2:修前與修後相同,是原有文件缺口。
- finding 3:只在修後版。修前版沒有這句。

未驗範圍:
- 我沒跑全套測試。
- 派工掛鉤「新 lumos 配新掛鉤」的完整端到端沒有實跑。機器忙加上安裝版 lumos 太舊,只驗了直接叫 repo 內 lumos 的路徑,以及舊 lumos 的靜默退路。

## 清理
- 我臨時目錄 `/tmp/lumos-seat-work/code-證據包產生與派工注入/整合-sonnet` 已刪。
- 另外刪了紅燈時留在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下、我自己這一席的 6 個 `gctl-run-*` 暫存現場。每個都先確認沒有程序開著,再逐個用字面絕對路徑 `rm -rf`。

最高嚴重度:minor
