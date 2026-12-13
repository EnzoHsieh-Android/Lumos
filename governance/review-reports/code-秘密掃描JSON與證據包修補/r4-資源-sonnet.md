severity: clean

我沒找到 blocker、major 或 minor。以下是各項實測結果、manifest 判定、固定席逐條答覆和未驗範圍。審查範圍是 `cde8edea3`(含 `r4-pkg-src.patch`、`r4-repair-src.patch`)。實驗在臨時 clone 做,結束後已刪,沒有殘留程序或暫存目錄。

## 已驗主張(都附同一案例的修前、修後對照)

**1. 證據包收到第一個訊號時,gitleaks 群組和暫存目錄都收乾淨**
- claim:`evidence-pack` 在掃描中收到一次 SIGTERM,會收掉 gitleaks 程序群組和 `lumos-secret-scan-*` 暫存目錄。
- input:臨時 git repo,設 `secret_scan.gate=block`。假 `gitleaks` 是 bash 腳本,`version` 正常回,掃描時 `sleep 300` 並記下 pid。我用 `TMPDIR` 指向自己的目錄,讓暫存目錄看得見。
- expected:程序結束、不寫證據包、暫存目錄不見、gitleaks 和它的 sleep 都消失。
- 修後結果:
  - 8 秒後暫存目錄存在、兩個 pid 都活著。
  - 送一次 SIGTERM,3 秒內結束。
  - 輸出「收到中斷,收掉檢查工具與暫存後結束」和「被中止…沒寫證據包」。
  - `tmpd` 空了,兩個 pid 都不在,也沒寫 governance 目錄。
- 修前對照:我沒另開修前版本重跑。修前版的缺口(`_lint_wt_reap` 沒刪借用暫存)只靠讀 diff 判斷。
- case_source:我自己造的案例,不是作者的守衛測試。
- attribution:修後行為成立。回歸與否未判定。

**2. 兩個訊號時強制結束也收乾淨**
- 同樣的案例,連送兩次 SIGTERM。
- 修後結果:
  - 輸出強制結束句(含「`lumos-secret-scan-*` 暫存資料夾已收掉」)。
  - 程序結束、`tmpd` 空、兩個 pid 都不在。
- 修前對照:同上,沒另開修前版本。
- attribution:修後行為成立。

**3. 單獨跑 `secret-scan --json` 時,SIGTERM 會收乾淨**
- 修後結果:
  - 程序結束,stderr 印「被中止」。
  - 暫存目錄和 gitleaks 都不在。
  - stdout 空,離開碼是 128 加訊號編號。這是已知設計,掛鉤靠它判中斷。
- SIGINT 沒測成:背景子殼把 SIGINT 設成忽略,是測試環境的問題。
- 這個案例沒有跑修前版本。

**4. 二分截斷成本不是二次方**
- claim:大量條目時,截斷的總成本不會失控。
- input:
  - 條目數 N 是 20000 或 100000。
  - 每筆是 `lint:ruff` 條目,另加 1000 筆 pitfalls。
  - 另一組是 20 萬筆密鑰命中,每筆檔名 200 個中文字,一半已放行。
- expected:耗時近線性,最後 ≤ 1 MB,真命中先保留。
- 修後結果(`_evidence_pack_build`):

  | 輸入 | 整份序列化次數 | 耗時 | 結果大小 |
  |---|---|---|---|
  | N=20000 | 16 | 0.72 秒 | 1048550 位元組 |
  | N=100000 | 19 | 1.85 秒 | 1048542 位元組 |
  | 20 萬筆密鑰命中 | 未量 | 3.9 秒 | 1048107 位元組 |

  20 萬筆密鑰命中的結果是留下 1363 筆、其中 0 筆已放行,`omitted` 為 198637。
- 序列化次數大約是 log2(N) 加 3 次,每次都量整份實際位元組,不會多刪、也不會二次方。
- 修前對照:修前版本沒跑,「修前多刪」只靠讀 diff 判斷。
- attribution:修後成立。

**5. 其他靠讀 diff 與既有測試判斷的項目**
- `_lint_spawn_preexec` 在子程序、exec 前才解除訊號遮罩,只呼叫 `pthread_sigmask`,是 async-signal-safe 的。
  - 它失敗時 Popen 會丟 `SubprocessError`,不是 `OSError`。
  - 這條在 `_ss_guarded` 會被當成 `error` 狀態,fh、efh 和遮罩由 `_lint_spawn` 的 finally 收回,沒有洩漏。
  - 多執行緒下的 `preexec_fn` 風險早就存在(寫檔上限那支本來就用),不是這次新增的。
- `_ss_json_run` 用 try/finally 還原 `_SS_QUIET`,KeyboardInterrupt 也一樣。
- 守衛測試讀過 `t_lint_wt_reap_kill_before_borrowed`:它用假的 kill 和假的 borrowed 記呼叫順序,兩段收尾順序都驗到,把順序改反會紅。
- 我也讀過 `t_evidence_pack_secret_scan_interrupt`、`t_evidence_pack_secret_scan_force`、`t_evidence_pack_secret_tmp_on_force`。這三支的註解與斷言有檢查程序和 `lumos-secret-scan-*` 目錄真的消失,有帶前置斷言證明現場成立。我沒實跑它們,結論只是讀碼。
- `t_lint_wt_reap_borrowed_dirs` 自己會清掉測試建的 `gctl-borrow-*`(d2、d4 手動 rmtree),沒留暫存。

## manifest 判定
1 條 claims 是併發類(threading/global,`scripts/lumos`:62052)。這個 repo 判範圍外,標誤報。`_SS_QUIET` 是單程序、單執行緒的開關,而且有 finally 還原。

## 圖譜固定席逐條答
我只讀到 `/private/tmp/claude-501/s/101637553636/scratchpad/scope6/r4-lens.txt`。那份檔列的節點有 guard-kill、pitfalls-code-loop、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、loop-convergence-recording、design-loop。

- **guard-kill 的 INVARIANT**(rc 優先序、`--json` 恰一行)
  - 不影響。這次動的是 `secret-scan`、`evidence-pack` 和 `_lint_spawn`,沒有碰 guard kill 的 rc 判定或 JSON 輸出。
  - `_lint_spawn` 的 preexec 只改訊號遮罩,不改 guard kill 的行為。
- **lumos-cli-read**(search 預設排除 superseded)
  - 不影響。搜尋濾網沒被動到。
- **bound-tests-gate**(code-loop check 對固定席綁定測試逐支真跑)
  - 不影響。測試索引仍在;我沒跑它綁的測試。
- **lumos-cli-lifecycle**(re-inject 只覆蓋 sentinel 之間)
  - 不影響。這份 diff 沒碰 re-inject。
- **測試假綠形態**(還原翻紅釘要配前置斷言)
  - 作者的新守衛測試有前置斷言:程序和目錄存在,才驗收尾後不見。
  - 順序測試記呼叫順序,不是只驗最後狀態。
- **design-loop**
  - 不影響。這次沒有設計審迴圈的行為變更。
- **其餘節點**(pitfalls-code-loop、loop-convergence-recording 與「超出上限只列名」的節點)
  - 沒讀到可驗的合約行,不影響。判斷依據是 diff 沒碰它們的程式。
- **「新增殘留算不出來」那一題**:無。依編排者說明,殘留索引差異是空的。

## 三問
1. **原問題的修復效果有何行為證據?** 有。
   - 證據包收到 SIGTERM 一次和兩次,暫存目錄和 gitleaks 群組都消失(上面第 1、2 項)。
   - 二分截斷成本實測近線性(第 4 項)。
   - 截斷時已放行的命中先被刪、真命中保留,20 萬筆輸入下實際成立。
2. **修補處的正常、錯誤與相鄰呼叫路徑仍成立?**
   - 單獨 `secret-scan --json` 的 SIGTERM 路徑成立(第 3 項)。
   - `_ss_touched` 加了 preexec,擋訊號的窗口仍由 `_lint_spawn_unmask` 收回。
3. **新發現的同一案例修前修後各是什麼?** 沒有新發現。

## 未驗範圍
- 沒有另開修前版本 `9234b8737` 重跑,所以「回歸與否」都標「修後成立、回歸未判定」。
- `lumos-lintproj-*` 殘骸清掃(`_isolated_worktree_sweep`)這次 diff 沒有它,它在修前就有,我只確認 diff 沒動它,沒查它會不會掃到別的程序正在用的目錄。
- 沒有實跑作者的 5 支守衛測試。
- 沒量派工掛鉤的外層逾時加舊版退路總時間。`evidence-pack` 不在掛鉤路徑,掛鉤只讀已寫好的證據包。
- 沒用真 gitleaks 驗速度,假 gitleaks 只是模擬卡住。
- 沒測連續 `secret-scan` 的大量命中(100 萬筆以上)對記憶體的影響,那段是修補前就有的程式。

最高嚴重度:clean
