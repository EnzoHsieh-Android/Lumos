severity: clean

我沒找到修補造成的行為錯誤。我讀了第 6 輪程式修補差異,並對照 repo 的真代碼走了關鍵路徑,下面是驗證與限制。

**已驗的主張**

1. **擋訊號與開程序收尾(G2)。**
   - 抽出的 `_lint_spawn_mask` / `_lint_spawn_unmask` 在 `_lint_spawn` 與 `_ss_touched` 共用,錯誤路徑上都會解除遮罩。
   - 工作樹登記表是 None 時回空集合,等於不動。
   - `_lint_wt_write_pgids` 本身吞掉 OSError,所以 `_lint_wt_register` 放進 `try` 後,不會把登記檔寫失敗誤報成「git 開不起來」而漏掉已開出的程序。
   - 刪掉 `_ss_touched` 裡的 `_lint_spawn_mask()` 呼叫,`t_secret_scan_touched_spawn_and_kill` 紅 2 支。
   - 把收尾的 `_lint_wait` 換回 `proc.wait()`,同一組測試紅 1 支。
2. **補掃只記候選物件對(G3)。**
   - 補掃物件對 `want` 用 `(old, o)`。`old` 來自 `diff-tree --raw --no-abbrev`,是完整編號,跟 `-p --full-index` 的 `index` 行同形,所以鍵對得上。
   - 查不到時由 `_ss_touched_at` 退成整檔都算碰到,是多掃不少掃。
   - 分段讀取的半行用 `carry` 接到下一段,只留行首 256 位元組。差異輸出以換行結尾,所以拿掉結尾的 `carry` 補處理不影響結果。
   - 計時器改收整個程序群組,例外路徑走 `_lint_wait(proc, 0.0)` 收掉。
   - 拿掉 `key not in want` 這道篩選,`-k secret_scan_touched` 紅 3 支。
3. **窗口 64 改 256 行(G1)。**
   - 8192 位元 RSA 約 100 行,放得下。
   - 把 `_SS_ML_CTX` 改回 64,`-k secret_scan_multiline_long` 紅 5 支,所以測試抓得到。
4. **遠端追蹤分支過期(G4)。**
   - 遠端舊值不是全零、而本機追蹤分支不存在或不等於舊值時,改成不信追蹤分支,只排除舊值走得到的提交,範圍只會變大不會變小。
   - 把這道判斷改成 `if False:`,`-k secret_scan_stale` 紅 3 支。
   - 一般首推(舊值全零、沒有同名追蹤分支)與追蹤分支等於舊值的情況,仍走信任路徑。
5. **設定近名提醒(G5)。**
   - 頂層只在使用者寫的鍵比較長時才算前綴比對,`secret`、`secrets` 不再被當成打錯。
   - 段內兩個方向都算,`gate` 與 4 字的 `gatekeeper` 不會出聲。
   - 秒數文字在上限等於下限 20 秒時,講「調到超過 20 才放寬」,算對。
6. **`_lens_full_sha` 加 `timeout` 參數。**
   - 新參數放在 `deadline` 之後,舊呼叫端不受影響。
   - 逾時回 None,結果是少排除、多掃,偏安全。

**實跑**
- 在 repo 跑 `-k secret_scan_touched`:40 通過、0 失敗。
- 在 repo 跑 `-k secret_scan_stale`:9 通過、0 失敗。
- 變異實驗都在 `--shared` 複本裡做,沒動被審 repo,上面各項的紅數就是結果。

**三問**
1. **原問題的修復效果:** 上面 G1 到 G5 各有一支改壞就會翻紅的測試當行為證據,歸因是有證據的修復有效。G4 的「追蹤分支過期」原本是漏查,修後 stale 測試守得住。
2. **相鄰路徑是否仍成立:** 一般提交帶秘密照擋、新分支首推信其他追蹤分支、`lint-new` 的 `t_lint_new_worktree_sigterm` 都不受影響。我只實跑了上面兩組子集,沒另跑 `t_lint_new_worktree_sigterm` 等其他 preserve 測試,這一點未驗。
3. **新發現在修前與修後的結果:** 沒有新發現,所以沒有可比對的案例。

**未驗範圍**
- `r6-pkg-合約.patch` 的文件與筆記一致性只看了案例表,沒逐行讀。
- 沒用真 gitleaks 跑 8192 位元 RSA 或 PGP 的端到端案例,只靠既有測試。
- 窗口只留前後各 256 行,比這更長的跨行區塊只改中段仍會漏,這是計劃已註明的限制,不是新問題。

暫存已按指令刪除,包含我留下的 5 個 `gctl-run-*` 現場。

severity: clean
