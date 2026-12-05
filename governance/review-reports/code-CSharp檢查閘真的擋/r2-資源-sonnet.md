severity: minor

審查範圍是主審包 `r2-pkgA-lumos.patch`(程式本體),只看資源與生命週期這個鏡頭。

## Findings

### r1 整專案命令的輸出沒有上限,整份讀進記憶體
severity: minor
blocking: 否
引句:「_rc, tail, _elapsed, timed_out = _kill_run("( " + cmd + " ) </dev/null", tree, max(1, int(budget_end - time.monotonic())))」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:29158-29186`(`_kill_run` 把輸出寫進暫存檔,結束後 `buf.read()` 整份讀成字串才交給 `_kill_cap` 截斷)

- **失敗場景:** 專案在 `.lumos/lint-project.json` 宣告了不帶 `-v q` 的建置命令,輸出很大。截斷發生在整份讀進記憶體之後,所以記憶體跟輸出大小成正比,逾時前磁碟也會一路增長。
- **實測:** 我用 `_kill_run("head -c 600000000 /dev/zero | tr '\0' 'a'", "/tmp", 120)` 模擬 600MB 輸出。回傳的尾段 262178 字元,耗時 26.8 秒,程序峰值 RSS 約 1.25GB。
- **轉接指令不受影響:** `lumos dotnet-sarif` 固定帶 `-v q`,正常寫法碰不到。
- **這個破口的範圍:** 這是 `_kill_run` 原本的行為,這次修補沒有改它。
- **作者放行的項目:** 上一輪放行的「超大報告整份載入」指的是 SARIF 報告,不含命令輸出,所以我仍列出。
- **為什麼不升級:** 觸發需要使用者自己宣告很吵的命令,我不認為值得升級。
- 歸因:未判定(傾向「有證據的原有漏查」)。修前版本沒另跑,但 `_kill_run` 在修補前後相同,修補只是多了一個呼叫端。

## 其餘資源面逐項走查,沒有發現問題

- **第一個中斷訊號:**
  - 在 `_lint_project_run_one` 的 `_kill_run` 中,`KeyboardInterrupt` 會殺整個程序群組。
  - 之後 `_isolated_worktree` 的 finally 依序執行 `remove --force`、`rmtree(parent)`、`prune`。報告資料夾在 `wt.scratch` 裡,會跟著整個資料夾刪掉。
  - 外層 `_lint_new_tools` 的 `finally` 收掉 `lintbase-` 資料夾,`_lint_new_verdict_or_exit` 印一行後以 130 離開。
- **中斷落在建樹那一步:** `except BaseException` 會先 `remove -f -f`、再 `rmtree`、再 `prune`。這涵蓋 git 剛建好但還沒登記進 `_KILL_WT_LIVE` 的空檔。
- **第二個中斷訊號:**
  - 走 `_situation_rule_force_exit`:收 `_KILL_RUN_LIVE` 的程序群組,印出殘留的工作樹路徑,然後 `os._exit(130)`。
  - 工作樹與 scratch 留給一天後的殘骸清掃,清掃由 `sweep_repo=repo_root` 觸發。
  - 這是程式與訊息已明講的設計。
- **時間預算:**
  - 取出之前先查 `per_cmd_floor_sec`,取出之後每條命令開跑前再查一次,所以不會用必然逾時的值去跑。
  - 改動前那邊逾時會把該命令標成 dead,現在那邊就不再跑,不會被判成 budget 而擋下。
  - 改動前耗掉大半預算、現在那邊剩不到保底時會記成 budget(擋)。上一輪已放行的是「剩餘時間小於改動前耗時仍開跑」,這是另一個分支,行為一致。
- **磁碟峰值:** 兩邊循序處理,同時只有一棵樹加一份建置輸出。
- **各路徑的 `None` 與 `KeyError`:**
  - `_lint_project_side` 在預算不足、建樹失敗、mkdir 失敗、`run_one` 回 None 時都先標 `dead`。
  - 所以 `_lint_project_settle_ran` 與 `_lint_project_cross` 裡的 `sides["head"]` 與 `sides["base"]["n_sarif"]` 對活著的命令一定存在,我找不到會走到 `KeyError` 的路徑。
- **測試:** `python3.14 scripts/test_lumos.py -k t_cs_gate_project` 跑出 120 passed、0 failed。

## 三問答覆

**① 原問題的修復效果有何行為證據?**
- claim:被中斷時收乾淨。
- input:`t_cs_gate_project_interrupt_cleanup` 與我讀碼走查的第一個訊號、建樹中斷路徑。
- expected:工作樹、scratch 與登記都收掉,離開碼 130。
- case_source:作者測試加我的讀碼。
- before:未跑,沒取修前版本重跑。
- after:通過。
- comparison:無法比。
- attribution:未判定。通過不能證明修前有問題,修前證據缺。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- claim:`_isolated_worktree` 的 finally 改用 `_isolated_worktree_git_quiet` 後,guard kill 與修正關卡兩個相鄰呼叫端沒有被改壞。
- 證據:這兩個呼叫端我沒獨立驗證,只看到 `_isolated_worktree_git_quiet` 吞 `OSError` 與原本的 `subprocess.run` 差在 git 叫不起來時不丟例外。
- 結論:這個差別不影響收尾順序,但我沒跑相關測試。
- attribution:未判定。

**③ 新發現的同一案例在修前、修後各是什麼結果?**
- claim:r1 的輸出上限問題。
- input:600MB 命令輸出,經 `_kill_run`。
- expected:記憶體不隨輸出大小線性增長。
- case_source:我自己的實驗,結果見 r1。
- before:未另跑,但 `_kill_run` 修補前後相同,推定一樣。
- after:峰值 RSS 約 1.25GB。
- comparison:推定相同。
- attribution:未判定(傾向原有漏查)。

## 圖譜鏡頭(固定席節點)

- **`Systems/guard-kill` 的兩條 INVARIANT:**
  - 這兩條是 rc 優先序與 `--json` 純度。
  - 這次改動動到 `_isolated_worktree`,但只改收尾用的 git 呼叫,沒碰 rc 判定與輸出路徑。
  - 唯一的差別是 git 叫不起來時不丟例外,所以我判不影響。
- **`Systems/pitfalls-code-loop`(RISK):** 風險掃描的併發型樣改窄不在我的鏡頭範圍,我沒逐條核對。
- **`Systems/lumos-cli-read`:** 這次沒有改 search 的過濾邏輯,不影響。
- **`Systems/bound-tests-gate`:** 這次沒有改合約測試閘的判定,不影響。
- **`Systems/lumos-cli-lifecycle`:** 這次沒有改 re-inject,不影響。
- **`Systems/design-loop`:** 這次沒有改處置閘,不影響。
- **`Systems/reversibility-governance-ledger` 與 `Systems/loop-convergence-recording`(皆為 RISK 節點):** 只列名,我判不影響,但沒有逐條核對內容。
- **「超出上限只列名」的各篇:** 沒有逐篇讀。
- **殘留合約:** 鏡頭檔寫「這次新增的殘留算不出來」,我沒有翻 `governance/residual-index.json`,所以這一條未驗。

## 未驗範圍

- 真實 dotnet 與 `lumos dotnet-sarif` 的行為。
- 修前版本 a550acc2 的任何重跑。
- 殘留索引。
- 併發與多會談,依派工詞列為範圍外。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/資源-sonnet` 已用指定的那一行字面指令刪除。
