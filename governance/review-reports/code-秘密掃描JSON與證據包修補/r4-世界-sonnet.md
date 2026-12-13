severity: clean

我沒找到會讓行為出錯、破壞合約或損壞資料的問題。這一席沒有 finding。

## 對照四個面
說明:下面每個「來源」都附網址,內容只當資料讀。

① 證據包截斷優先順序:合乎業界做法。
- GitHub code scanning 超過上限時「只留前 5,000 筆,依嚴重度排序」。本次改動把已放行的命中排在後面先刪、沒放行的真命中最後才刪,方向一致。
- 來源:https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/sarif-support-for-code-scanning
- 我在 cde8edea3 的臨時 clone 實跑 `_evidence_pack_build`,輸入是 300 筆密鑰命中(150 筆已放行、150 筆真命中)加一個 pitfalls 來源。
  - cap=20000 時,真命中留下 117 筆、已放行 0 筆,omitted=183。
  - cap=30000 時,真命中 150 筆全留、已放行留 24 筆。
  - cap=40000 時,真命中 150 筆全留、已放行留 77 筆。
  - 每個 cap 輸出的位元組都不超過 cap。
  - cap=20000 時,真命中仍被刪了 33 筆,是因為連已放行的刪光後還超過 cap,不是排序錯。
- 二分搜尋依賴「留越多、位元組越大」這個單調性。omitted 位數變少最多省 1 位元組,但多留一筆至少多上百位元組,所以單調性成立。

② 寫端路徑長度:固定上限偏保守但合理,沒有漏洞。
- 每段 255 位元組、整條 1024 位元組、再預留暫存檔尾巴,對 ext4 和 macOS 都安全。
- 我沒查到能證明這組上限在 macOS 或 Linux 上會寫不進去的反例。
- 已知的世界邊界都在這個專案範圍之外:Windows 的 260 字元限制(要 `core.longpaths`)和 eCryptfs 的 143 位元組檔名。
- 我沒有實跑這一面的函式,只讀了 `_review_reports_out_too_long` 的程式。

③ gitleaks:沒有對不上的地方。
- 官方 README 說 `--redact` 不帶值就是 100%,沒有值的寫法在新舊版都能用。
- `--baseline-path` 和 `.gitleaksignore` 會把放行的命中從報告整個拿掉,不顯示。本專案用自己的指紋(規則、檔、內容的 sha256 前 16 碼)比對放行檔,另外標 `waived`,不依賴 gitleaks 自己的 `Fingerprint` 欄位,所以不受它格式變動影響。
- README 沒寫 0 筆時 JSON 報告長什麼樣。`_ss_report` 只在離開碼是 7 時才讀報告,而且空清單或 `null` 都會 raise `_SsNotScanned`,偏向「沒掃到」這一側,是安全方向。
- 來源:https://github.com/gitleaks/gitleaks/blob/master/README.md

④ 子程序訊號遮罩與 `preexec_fn`:Python 3.14 文件的說法與程式碼的假設一致。
- Popen 沒有重設訊號遮罩的參數,`restore_signals` 只處理 SIGPIPE、SIGXFZ、SIGXFSZ 這幾個被忽略的訊號。
- 文件警告 `preexec_fn` 在有執行緒時「可能在 exec 前死鎖」。本次的 `run()` 在 fork 前就 `import signal`,子程序那側只呼叫 `pthread_sigmask` 和已匯入的 `resource.setrlimit`,沒有在子程序裡 import,避開了 import lock 這個常見死鎖點。
- 子程序的 pending 訊號集合在 fork 時是空的,解除遮罩不會補送父程序擋住的訊號,與程式註解的說法一致。
- 來源:https://docs.python.org/3.14/library/subprocess.html

## 已知但不報的世界邊界
- `shell=True` 那個分支以前沒有 `preexec_fn`,現在工作樹模式下一律有。文件說 Linux 在「安全時」才用 vfork,有 `preexec_fn` 就不走 vfork。這只是在 Linux 上多一次完整 fork 的成本,我給不出具體失敗場景,不報。
- 截斷後來源狀態列的 `omitted` 不分真命中和已放行,但 `detail` 有寫「掃完,N 筆命中」,讀者可以自己對出真命中被刪了幾筆。這不算缺陷。

## manifest 判定
唯一一條 claim 是 `scripts/lumos:62052` 的「併發:共享狀態有沒有鎖保護」。這個 repo 把併發類判為範圍外,而且這次差異沒有新增執行緒共享狀態,判誤報。

## 圖譜固定席
`guard-kill`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop`、`pitfalls-code-loop`、`loop-convergence-recording` 這幾篇筆記宣稱的合約行或風險,我逐條判下來都不影響。
- 這次改動沒碰 guard kill 的離開碼優先序與 `--json` 純度,也沒碰 search 的 superseded 過濾、re-inject 的 sentinel 範圍、處置閘第五步與測試綁定檢查。
- 唯一動到的相鄰處是 `_lint_wt_reap` 先收工具群組再刪暫存,這是補強,不是破壞。
- 我只讀了編排者附的 `r4-lens.txt`,沒有逐篇打開這些筆記,所以這一段是依筆記摘要判的。
- 「這次新增的殘留」那題答「無」。依編排者查的 `git diff --stat a71be7b83..HEAD -- governance/residual-index.json` 為空,這條分支沒有新增殘留。

## 修補三問
1. 原問題的修復效果:截斷優先順序的行為證據就是上面那組實跑。真命中在已放行之後才刪,位元組不超過 cap。修前版本我沒有另外 clone 比對,歸因未判定。
2. 修補處的正常、錯誤與相鄰路徑:`_lint_wt_reap` 的新順序是先 `_kill_proc_group`、再 `_lint_wt_reap_borrowed`、再刪暫存,與 `_evidence_pack_on_force` 一致。我只讀了程式,沒跑 `t_lint_wt_reap_kill_before_borrowed` 等守衛測試。
3. 新發現的同一案例在修前、修後各是什麼結果:沒有新發現,不適用。

## 未驗範圍
- 沒有在修前版本 9234b8737 跑對照,所以「修復」的歸因全部是未判定。
- 沒有跑任何守衛測試。
- 沒有實跑 `_review_reports_out_too_long` 和 `_ss_report`。
- 沒有裝 gitleaks 實跑 JSON 報告。
- 沒有查 macOS APFS 對檔名長度是算位元組還是字元的官方說法;因為程式取較保守的位元組上限,這不影響結論。
- 查過的詞:SARIF 上限與截斷優先順序、`gitleaks --redact`、`--baseline-path`、`Fingerprint`、`preexec_fn`、`restore_signals`、vfork。

我的臨時目錄已刪(只刪了自己那一層,沒碰上層)。

最高嚴重度:clean
