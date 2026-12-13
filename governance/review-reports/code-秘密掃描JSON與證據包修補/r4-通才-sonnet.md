severity: minor

## 結論
找到 1 條 minor,沒有 major 或 blocker。程式包 `r4-pkg-src.patch` 與修補差異 `r4-repair-src.patch` 我都逐 hunk 讀完。實驗在 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/通才-sonnet/` 下,是另 clone 的 `cde8edea3` 與自造小倉。做完已用字面指令刪掉我那一層。

## Finding

### F1 已放行的命中被記成「部分沒檢查」,詳情寫「沒看到:已放行的命中 N 筆」
severity: minor
blocking: 否
引句:「utf16、nul、unread 是支數,merges 是沒掃的合併提交筆數,waived 是放行檔蓋掉的命中(照指紋算)」
- 位置:`scripts/lumos` 的 `_evidence_secret_unseen_bits` 與 `_evidence_secret_source`,`_EVIDENCE_SECRET_UNSEEN_WORDS` 裡有 `("waived", "已放行的命中 {n} 筆")`。
- 失敗場景:專案放行了一筆秘密命中,掃描整份跑完。`unseen.waived` 是 1,bits 非空,所以來源狀態記 `partial`,詳情寫「沒看到:已放行的命中 1 筆」。
- 問題:那一筆其實看到了。它在 `waived_hits` 裡,也寫進證據包標了 `waived: true`。審查席會把「部分沒檢查」當成掃描有缺口。
- 對照:新增告警閘的放行是用「另有 N 筆已放行」記在有檢查狀態裡(S7),這裡兩套處理不一致。
- 沒重現:這條只靠讀程式推論,我沒造放行檔實跑。
- 歸因:未判定。這是 r2 以來的設計選擇,沒有修前修後的對照。

## 已驗正向主張(同一案例,修前版本未另 clone 對照,多數標「修後單版」)
1. **`secret-scan --json` 恰一行、離開碼 0、不寫帳,用法錯回 2。**
   - 輸入:自造倉,`main..feat` 含一段多行假私鑰,`.lumos/config.json` 設 `secret_scan.gate=block`。
   - 預期:一行 JSON,rc 0,`git status` 無帳檔變動。
   - 修後結果:`{"status":"scanned","hits":[{"rule":"private-key","file":"k.txt","line":2,"commit":"e8865bfd","fingerprint":"secret:..."}],"waived_hits":[],"unseen":{...全 0}}`,rc=0,只多出我自己寫的 `governance/` 證據包。
   - 另用假 gitleaks(什麼都不印)跑,得 `status:"error"`,rc 0。用法錯的路徑我沒另外跑。
   - 歸因:修後單版成立。
2. **證據包含 secret-scan 來源。**
   - 輸入:同上倉跑 `evidence-pack main..feat`。
   - 結果:secret-scan 狀態列為 `checked`、詳情「掃完,1 筆命中」,條目只帶 commit、file、fingerprint、line、rule、source、id,沒有程式片段。
3. **截斷改二分搜尋,放行的先刪(`t_evidence_pack_cut_waived_first`)。**
   - 隨機 300 組:條目 5 類來源、0 到 400 筆、cap 在 300 到 60000,含放行的密鑰命中。
   - 預期:位元組都不超過 cap;留下筆數加 omitted 等於全部筆數;只要還有放行的留下,沒放行的密鑰命中就一筆都不能被刪。
   - 結果:300 組全成立。作者案例 `-k t_evidence_pack_cut_waived_first` 4 通過。
   - 變異:把排序鍵的 waived 層改成常數 0,案例翻紅(3 failed),守得住。
   - 效能:無放行時 2 萬、10 萬、30 萬筆分別 1.1 秒、2.4 秒、6.4 秒,記憶體最高約 427MB,不退化。
4. **`_lint_wt_reap` 先收工具群組再刪借用暫存(`t_lint_wt_reap_kill_before_borrowed`)。**
   - 變異:把順序改回先刪暫存再收工具,案例翻紅(1 failed)。
   - 另以假 gitleaks(`sleep 40`)跑 `evidence-pack`:送一次 SIGTERM,走「收到中斷」路徑、rc 非寫檔、`$TMPDIR/lumos-secret-scan-*` 清掉、`sleep` 子程序收掉。
5. **`_lint_spawn_preexec` 在 exec 前解除遮罩。**
   - 輸入:假 gitleaks 在 `version` 子命令印出自己的 `pthread_sigmask`,在 secret-scan 路徑下跑。
   - 結果:`set()`,SIGTERM、SIGINT、SIGHUP 都沒被擋。
6. **`evidence_pack.gate` 讀分岔點那一版。**
   - 做法:main 上把 gate 設成 off,feat 合併 main。
   - 結果:`dispatch-lens main..feat --evidence=...` 不印任何證據包字樣。
   - 反向情境(分支自己關)我沒跑,列未驗。
7. **作者列的五個守衛案例都通過。** 分別是 cut_waived_first(4)、help_three_sources(3)、lens_evidence_waived_section_cap(4)、lint_wt_reap_kill_before_borrowed(2)、secret_scan_json_usage_errors(4)。

## 已查無問題的鏡頭
- 呼叫端:`_evidence_pack_config` 只有 `_dispatch_lens_evidence` 一處呼叫,新簽章沒弄壞別處。
- 登記表字典:`_LINT_WT_REG = {` 只有兩處(`_lint_wt_begin`、`_lint_wt_on_term` 的備援),都帶 `borrowed_dirs`,沒有 KeyError 風險。
- `_ss_*` 區段的 stdout:只有 `_ss_json_run` 一處 `print` 到標準輸出,其餘走 stderr。
- 寫帳出口:`_gate_event_or_warn` 只有三處,都有 `_SS_QUIET` 守衛。
- 登記表借用:`_choice_shard_hold_lint_reg` 已有登記就不動,證據包不會重複建登記。
- 失敗代碼:`_LENS_EVIDENCE_FAIL_CODES` 涵蓋 `missing`、`outside`、`symlink`、`too_large`、`sha_mismatch`、`bad_json`、`bad_version`、`range_mismatch`、`internal`,與 `_lens_evidence_read` 回傳的代碼一致。

## manifest 判定
唯一一條是 `scripts/lumos:62052`,`global _SS_QUIET`,屬併發類,問共享狀態有沒有鎖保護。判**誤報、範圍外**。理由:這個 repo 的併發類判範圍外,而且 `_ss_json_run` 進出用 try/finally 設回原值,CLI 是單程序單執行緒。

## 圖譜固定席逐條答
- **guard-kill 兩條 INVARIANT(rc 優先序、`--json` 恰一行)**:不影響。這次沒動 guard kill 的 rc 與 JSON 路徑。
- **lumos-cli-read(search 預設排除 superseded)**:不影響,沒動 search。
- **bound-tests-gate(code-loop check 逐支真跑綁定測試)**:不影響行為。新增的測試名只是被綁。
- **lumos-cli-lifecycle(re-inject 只覆蓋 sentinel 之間)**:不影響,沒動 re-inject。
- **測試假綠形態(還原翻紅釘要配前置斷言)**:兩條修補守衛(cut_waived_first、reap_kill_before_borrowed)我各做一次還原,都翻紅。
- **design-loop(處置閘第五步)**:不影響。
- **pitfalls-code-loop、loop-convergence-recording 兩條 RISK**:不影響行為。
- **「這次新增的殘留算不出來」那題**:答「無」。編排者已查 `git diff --stat a71be7b83..HEAD -- governance/residual-index.json` 為空,所以沒有換編號、改字重問或換代理的殘留。

## 三問
1. **原問題修復效果**:
   - 截斷多刪、放行先刪、排序鍵加優先層:修後有隨機輸入與變異翻紅證據。
   - 借用暫存的收尾順序:有變異翻紅證據。
   - 遮罩繼承:有假 gitleaks 實測,遮罩為空。
   - `--json` 契約、證據包新來源:有端到端實跑。
   - 修前版本沒另 clone 逐案對照,歸因標「修後單版成立」。
2. **修補處正常、錯誤與相鄰路徑**:
   - 第一次 SIGTERM 的收尾路徑成立。
   - 兩次中止(第二個訊號強制結束)只送了第一次,第二次的強制結束與暫存刪除沒驗,列未驗。
   - 相鄰的 spec-freeze `--out` 預檢與寫入,走同一組 `_review_reports_*` 函式,讀程式沒見矛盾,但沒逐一跑。
3. **新發現同案例修前後**:F1 未判定。它來自 r2 設計,沒有修前修後的差異。

## 未驗範圍
- 修前版本 `9234b8737` 的逐案兩版對照。
- `out_too_long` 實跑(含 macOS 255 位元組邊界與 `_WLF_TMP_TAIL_MAX` 預留)。
- `spec_missing` 三種原因句。
- `_repo_walk_lstat` 的 `too_long_missing` 實跑。
- 分支自己關 `evidence_pack.gate` 的反向情境。
- 第二個訊號強制結束。
- 全套測試(依紀律不跑)。

最高嚴重度:minor
