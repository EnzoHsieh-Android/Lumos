severity: clean

我沒找到會讓機器資源被用光的洞。修補經我改壞對照後確實守得住,其餘鏡頭沒有問題。

**這輪沒有 finding。**

**已驗(修復與保留)**
- 修補內容:`_lint_spawn_mask` 在 SIGTERM 之外,再擋 SIGINT、SIGHUP 裡處理器是 Python 函式(`callable(signal.getsignal(s))`)的那幾個。擋住的訊號在 `_lint_wt_register(proc)` 登記完、`finally` 的 `_lint_spawn_unmask` 解除後才送到。所以處理器丟 `KeyboardInterrupt` 時,程序已經登記,收尾收得到它,不會變孤兒。
- 修補後那一包測試通過,`python3.14 scripts/test_lumos.py -k t_evidence_pack_spawn_window` 結果是 6 passed、0 failed。
- 改壞對照:我把新增的 `for s in (SIGINT, SIGHUP)` 區塊拿掉再跑,測試翻紅 2 條。
  - 紅的是 S8 空窗 SIGINT 與 SIGHUP 的「收尾後那支檢查工具程序不在了」,輸出是 `RESULT ki 1 alive`。
  - SIGTERM 那組仍綠,所以測試只對新增的那段敏感,也有前置斷言證明訊號真的落在空窗。
- 歸因:有證據的修復(改壞即紅,還原即綠)。修前版本我沒另外 clone 去跑,用「拿掉修補等於修前行為」對照,不是另跑 1a5a96ae。
- 相鄰路徑:
  - 遮罩只包 Popen 到登記那一小段。
  - 被擋的訊號在 `finally` 解除後才處理,此時程序已登記。
  - 訊號遮罩會被子程序繼承,但程式註解已明講收工具一律用 SIGKILL(`_kill_proc_group`),所以不影響收尾。
- 強制結束訊息改字:`_evidence_pack_on_force` 只收程序群組、不刪目錄。訊息說的「`.lumos/lintbase-*` 與 `lumos-lint-*.sarif` 留給一天後清殘骸」跟行為一致。

**資源鏡頭**
- 截斷規模:我造了 2 萬筆 lint、2 萬筆 pitfalls(中文長檔名)、3000 筆密鑰(超長檔名),跑 `_evidence_pack_build`。耗時 1.10 秒,峰值記憶體約 490 MB,輸出 1,044,599 位元組,沒有二次方問題。`_evidence_cut_tail` 一次估算要砍的筆數,重序列化只會跑幾輪。
- 掛鉤逾時加舊版重叫:
  - 外層逾時(`TimeoutExpired`)時 `r=None`,不重叫。
  - 重叫只在「rc2 且 stdout 空」時發生,那是舊版 lumos 不認旗標的立即失敗。
  - 重叫沒有扣掉第一次已花的時間,理論上最壞可到 2 倍 `_run_tmo`。這需要 rc2 空輸出前就耗掉大半預算,我沒找到實際會這樣的路徑,所以不報。

**manifest(`scripts/lumos` 的 `open(` 資源類)**
- 判誤報。
- 實際的 `open(` 是 `_lint_spawn` 裡的 `fh = open(out_path, "wb")` 與 `efh = open(err_path, "wb")`。
- 兩者都在 `finally` 裡關閉,`fh` 的 open 在 `try` 之前,失敗就沒有東西要關。`efh` 開在 `try` 內,也會被 `finally` 關閉。

**圖譜固定席**
- `lumos-cli-read`(search 預設排除 superseded 的合約)、`guard-kill`(rc 優先序與 JSON 純度)、`測試假綠形態`:這份 diff 沒動到這些路徑,不影響。
- `bound-tests-gate`、`design-loop`:diff 沒改它們宣稱的閘邏輯,不影響。
- `lumos-cli-lifecycle` 的 re-inject 合約(sentinel 之外 byte-equal):沒動到 re-inject,不影響。
- `pitfalls-code-loop`、`loop-convergence-recording`(RISK):沒動到,不影響。
- 「這次新增的殘留」那段派工鏡頭沒算出來,我也沒有另外去翻殘留索引,這段未驗。

**未驗範圍**
- 修前版本 1a5a96ae 的完整行為沒另外跑。
- 兩次連續 Ctrl-C 的端到端沒有重跑,只看了既有的 `t_evidence_pack_sigterm_reaps` 的設計。
- 殘留索引與治理帳的殘留問答未查。

最高嚴重度:clean
