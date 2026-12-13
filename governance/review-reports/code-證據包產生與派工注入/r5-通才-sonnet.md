severity: clean

這輪沒有發現會出錯的地方。第 4 點的八個角度我都走過,沒有合格的 finding。

## 三問

**① 原問題(r4 資源 R1:開工具程序到登記完成之間收到 SIGINT 或 SIGHUP,程序沒人收)修好了嗎?修好了,有行為證據。**
- claim:`_lint_spawn_mask` 現在除了 SIGTERM,也擋處理器是 Python 函式的 SIGINT 與 SIGHUP。
- input:`t_evidence_pack_spawn_window_signals`。子程序把 `Popen._execute_child` 換成「開完立刻對自己送訊號」,三個訊號的處理器都丟 KeyboardInterrupt。
- expected:收尾後那支 `sleep 30` 不在,也就是 `RESULT ki 1 gone`。
- case_source:r5-behavior-cases.json 的 G1 repair。
- after(0cdf553ff,`python3.14 scripts/test_lumos.py -k t_evidence_pack_spawn_window_signals`):6 passed、0 failed。三個訊號都是 `ki 1 gone`。
- 改壞對照:我在 after 的臨時 clone 裡刪掉新增的 `for s in (signal.SIGINT, signal.SIGHUP)` 那四行,清了 `__pycache__` 再跑。結果是 4 passed、2 failed,SIGINT 與 SIGHUP 的「收尾後程序不在了」翻紅,輸出是 `RESULT ki 1 alive`。SIGTERM 兩條仍綠。所以這支測試確實守得住 SIGINT、SIGHUP,前置斷言也證明訊號有落在空窗。
- before(1a5a96ade):我沒另外跑。改壞對照等於重現修前的遮罩(只擋 SIGTERM),所以修前的行為是間接證明。
- comparison/attribution:有證據的修復。

**② 修補處的正常、錯誤與相鄰呼叫路徑還成立嗎?成立,有幾處未驗。**
- 正常路徑:`_lint_spawn_unmask` 在 `finally`,所以登記完才放開,擋住的訊號這時才送到。這時程序已登記,由 `_lint_wt_end` 收。
- 相鄰呼叫端:`_ss_touched`(`scripts/lumos:61359`)共用同一個 mask/unmask,`register` 在 `try`、`unmask` 在 `finally`,同樣成立。
- 副作用:被擋的遮罩會被子程序繼承,工具現在也收不到 SIGINT、SIGHUP。收尾一律走 `_kill_proc_group` 的 SIGKILL,docstring 已寫明這個邊界,SIGTERM 原本就是這樣,所以不影響收尾。
- 預設值:`signal.getsignal(SIGINT)` 預設是 Python 函式,所以工作樹模式下一律會擋 SIGINT。解除後 Ctrl-C 照樣送到,只是延後。
- 未驗:SIGTERM 收尾的 preserve 案例(`t_evidence_pack_sigterm_reaps`、`t_lint_new_worktree_sigterm`、`t_secret_scan_interrupt_kills_tool`)我沒跑。這次改動沒碰 SIGTERM 路徑,但這條屬於未判定。
- 其他 G2 案例(gate off 壞標記、編號格式、排序):我讀過程式與測試修補,邏輯正確。`_evidence_pack_hash` 的六欄、`_evidence_sort_key` 的整數排序、`fullmatch` 都對得上。這幾條我沒另跑,算讀碼判定。

**③ 新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現。

## 八個角度的結論
- 逐行與被刪行為:`_read_nofollow_capped` 把原本 `spec-freeze` 的讀檔搬出來,補了 fdopen 失敗時關 fd。`_spec_freeze_lstat` 變成包裝層,回傳形狀不變。
- `_review_reports_segs_ok` 的 strict 只加在讀端,寫端不變。
- 跨檔追蹤:`_lens_emit_with_extra` 的 prefix 預設 None,舊呼叫端行為不變。掛鉤的 `ev_at` 在 argv 只追加時索引穩定,舊版 lumos 退路的移除正確。
- `_lint_new_tools` 設 `_LINT_WT_REG["work"]`:跟 `scripts/lumos:47543` 和 `:50490` 的既有慣例一致。我找不到會讓兩處同時持有 `work` 而互蓋的呼叫路徑。
- 重用、簡化、效率、修的深度、慣例:沒有能指到具體行與代價的項目。

## manifest 判定
`scripts/lumos:82503` 的 `open(` 是誤報。那行是 `os.open` 加 `os.fdopen`,fdopen 失敗時有 `os.close(fd)`,正常走 `with fh`。

## 圖譜固定席(逐條答)
- lumos-cli-read、guard-kill:兩個節點的 INVARIANT 分別管 search 預設濾網與 guard kill 的 rc、JSON 純淨。diff 沒碰這兩處,不影響。
- 測試假綠形態:「還原翻紅釘要配前置斷言」。新測試有「★前置★ 空窗 X:真的開了程序、訊號送到」的前置斷言,我也實際翻紅驗過,符合。
- bound-tests-gate、design-loop:合約管綁定測試與處置閘。diff 動到掛鉤與 `scripts/lumos`,但沒改閘的判定邏輯,不影響。
- lumos-cli-lifecycle:re-inject 只動 sentinel 內,不碰這次的改動,不影響。
- pitfalls-code-loop、loop-convergence-recording(RISK 節點):不影響。證據包只用 `pitfalls --no-lint` 的唯讀輸出。
- 殘留段「算不出來」:我翻了 diff 包,沒有 `governance/residual-index.json` 或 `docs/.governance-log.jsonl` 的改動。這次沒有新增殘留要答,也沒有換編號或改字重問的情形。

## 未驗範圍
- 沒跑全套,也沒跑 preserve 的三支 SIGTERM 測試。
- 併發類在這個 repo 判範圍外,所以我沒追多執行緒呼叫 `_lint_spawn` 時遮罩只對呼叫執行緒生效這一點。
- 我沒讀 `r5-repair-docs.patch`,文件包由別席審。

臨時目錄與測試留下的 `gctl-run-*` 現場都已刪除。

最高嚴重度:clean
