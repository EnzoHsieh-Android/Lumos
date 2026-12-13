severity: minor

我沒找到 blocker 或 major。下面只有一條 minor。我跑了十幾個實驗,找不到能走到錯誤行為的輸入。

## 發現

### F1. `--json` 的 `scanned/nothing` 在有放行命中時被記成「部分沒檢查」,詳情寫「沒看到:已放行的命中 N 筆」
severity: minor
blocking: 否
引句:「_EVIDENCE_SECRET_UNSEEN_WORDS = (("utf16", "UTF-16 檔 {n} 支"), ("nul", "含 NUL 的檔 {n} 支"), ("unread", "太大或讀不到的檔 {n} 支"),」

- 位置:`scripts/lumos` 的 `_evidence_secret_unseen_bits`(約第 83995 行)和 `_evidence_secret_source`。
- 這條不是依賴「沒帶規則依據的筆記」的推測,是我實跑的結果。
- 重現:測試倉放行一個命中的指紋,再跑 `lumos evidence-pack main..feat --out …`。
  - 產出的 `sources` 裡,secret-scan 是 `state: partial`,`detail: 掃完,0 筆命中;沒看到:已放行的命中 1 筆`。
  - 同一筆命中其實已完整列在 `waived: true` 的條目裡,掃描沒有漏看。
  - 結果是只要有放行檔蓋掉的命中,這個來源就永遠不會是「有檢查」。規格第 47 行把 `waived` 定義成 `unseen` 的一欄,所以這是照規格實作,偏差只在措辭「沒看到」。
- 歸因:未判定。這是原設計的措辭問題,我沒有對修前版本做對照。
- 證據:input = 放行 `secret:9a096b2e5710b52d`;expected = 該筆在 waived 小節、狀態不被降級或詳情不寫「沒看到」;case_source = 我自造的測試倉;after 命令與結果如上;before 未驗。

## 已驗主張(都是在修後版本 9234b8737 用同一個自造測試倉跑的,修前版本沒跑)

- `secret-scan --json`:
  - 離開碼恆 0,用法錯(範圍解不出、`--push-remote` 沒配對)回 2、不印物件。
  - 單一路徑 `scanned` 與 `error`(假 gitleaks 離開碼 7、版本字串讀不出)、`too-old`(版本 7.0.0、離開碼 126)判對。
  - `nothing`、`off`、`skipped-env`、`not-installed`、`timeout` 我只讀了程式,沒各跑一次。
  - 靜音:掃描當下沒有新檔進 repo,放行檔壞掉時也只印一行 JSON、`hits` 照列。
- 靜音出口:我 grep 了 secret-scan 區段(約第 60800 到 62300 行)裡所有 `print`、`_gate_event_or_warn`、`_say_block`、`_write_bytes_atomic`。每個出口都在 `_ss_say`、`_ss_say_head`、`_ss_record*`、`_ss_state_save` 的靜音判斷之後,或是在用法錯那幾個 stderr 句子上(用法錯本來就要印)。
- 放行命中:`_ss_group(..., waived=True)` 的判斷式正確。有指紋且在放行檔裡才收,算不出指紋的不收。
- 二分截斷:
  - 邊界案例:3 萬筆 lint、2000 筆中文長檔名密鑰加 5000 筆 lint 加 3000 筆 pitfalls 等,整份都 ≤ 1048576 位元組,切的順序也對。
  - 變異:把二分改成「第一個放得進就停」,`t_evidence_pack_cut_keeps_most` 與 `t_evidence_pack_cut_exact_cap` 都紅,測試抓得到。
- 訊號遮罩:實跑 `_lint_spawn`(參數清單版與 shell 版),子程序裡 `pthread_sigmask` 查到的被擋集合是空的,父程序也是空的。把 `SIG_UNBLOCK` 那行拿掉,守衛測試紅 3 筆。
- 超長 `--out`:把最後一段的暫存尾巴預留拿掉,`out_too_long` 測試紅 6 筆。
- 作者列的守衛測試我跑了這幾組,都過:`t_secret_scan_json_unseen`(23)、`t_evidence_pack_out_too_long`(12)、`t_lint_wt_reap_borrowed_dirs`(7)、`t_evidence_pack_secret_tmp_on_force`(5)、`t_evidence_pack_secret_dedup`(2)。
- `_evidence_pack_config` 讀分岔點版本:`_trusted_decl_ref` 回傳的 `no-base`、`no-mainline`、`no-common-ancestor`、`git-failed` 都有處置,說明字句表也涵蓋。

## 未驗範圍

- `scripts/lumos` 寫入 `_lint_wt_reap` 時,第一個動作是刪借用資料夾、之後才收工具群組。我只看了呼叫鏈,沒造競態。正常結束與強制結束兩條路徑上工具都已先被收掉,所以我沒當成問題。
- 修前版本 e583c8c64 的對照只做了讀程式,沒另 clone 跑,所以所有「修好了」的主張只有修後證據。
- 密鑰條目超過 2000 筆時,`_evidence_cap_secrets` 依檔名排序截尾,可能留下已放行的、丟掉還沒放行的。要先放行 2000 筆以上才會碰到,我沒造這個案例。
- 完整派工鏡頭 70 秒的範圍我只讀了固定席名單。

## manifest 判定

- `scripts/lumos:62051` 併發題「共享狀態有沒有鎖保護」:誤報。這裡的 `global _SS_QUIET` 是單執行緒的模組旗標,進出用 try/finally 還原,不是共享可變狀態;併發題在這個 repo 判範圍外。

## 圖譜固定席

- `guard-kill`、`pitfalls-code-loop`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`loop-convergence-recording`、`design-loop`:這份 diff 沒碰 guard-kill 的離開碼優先序與 `--json` 純度(那是 guard kill 自己的 JSON),也沒碰 search 排除規則、bound-tests 的綁定測試、re-inject、處置閘第五步;不影響。`_lint_spawn` 裡只多了 `preexec_fn`,不改回傳與登記語意。
- 「新增殘留」那題:答無。編排者已查 `residual-index.json` 沒有新增。

最高嚴重度:minor
