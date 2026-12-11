severity: major

審查範圍是 `e54b2e80b`,對照 `d983f6a1f`。我只能找到一個會翻紅的問題。其餘我追的程式路徑和用真 gitleaks 8.30.1 跑的情境都沒找到錯。

### C1 時間用完發生在「算要掃哪些提交」那一步時,被標成 git 壞掉而不是逾時,而且新測試 `t_secret_scan_push_state_shared` 因此翻紅
severity: major
blocking: 是
引句:「raise _SsNotScanned("git 列不出設定過的遠端,算不出要掃哪些提交")」

位置:`scripts/lumos:59241`、`:59251`、`:59263`、`:59288`,都在 `_ss_scope` 和它呼叫的 `_ss_remote_trust`、`_ss_shallow_tips` 裡。

- **壞在哪**:`_ss_scope` 用的 `_lens_git_dl` 在截止時間已過時回 `None`。這四處 raise 都沒帶 `timed_out=True`。同一份差異裡的 `_ss_count` 有補 `timed_out=time.monotonic() >= deadline`,所以兩邊處理不一致。
- **後果**:同一次推送的後面幾個 ref 剩餘時間很少時:
  1. 訊息把「時間用完」講成 git 壞掉。
  2. 治理帳記 `reason: not-scanned`,不記 timeout。
  3. 狀態檔的 `timed_out` 不會變 true,所以不會觸發「前一個 ref 已逾時」那條早退。
  4. 訊息裡沒有「上限 N 秒」。
- **重現(未改 repo)**:設定 `.lumos/config.json` 為 `{"secret_scan":{"gate":"block","budget_sec":6}}`,提交後建一支狀態檔 `{"tips": [], "used": 5.9995, "timed_out": false}`。再跑下面這條,被推的那一筆要是帶這份設定的提交。
  - `python3.14 scripts/lumos secret-scan --diff 0000000000000000000000000000000000000000..<該提交> --push-remote origin --pushed-ref refs/heads/zz --push-state <狀態檔> --repo <repo>`
  - 輸出第一行是 `擋下:秘密掃描——沒掃:git 列不出設定過的遠端,算不出要掃哪些提交`。狀態檔寫回 `"timed_out": false`。
- **測試也翻紅**:`env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k secret_scan` 跑出 516 過 1 敗。敗的是 `t_secret_scan_push_state_shared`,斷言是「S74 第三個 ref 能用的時間不超過 3 秒…」,輸出是 `lim is None`,訊息是「git 列不出設定過的遠端」或「git 查不出本機有沒有這條分支的追蹤分支」。單獨加 `--serial` 再跑也敗。這個測試假設前兩個 ref 各只用 1.5 秒多,這台機器上每個 ref 實際更久,第三個 ref 剩的秒數不夠 git 呼叫跑完。
- **兩種處理**:要嘛這四處照 `_ss_count` 補上逾時判斷,要嘛測試改成不靠牆鐘餘裕。

### C2 設計說明筆記沒跟著落地改成現況
severity: minor
blocking: 否
引句:「這一篇在設計階段先開,設計在 [[Projects/秘密掃描與套件弱點接進推送前_計劃]]」

位置:`docs/lumos-toolchain-knowledge/Systems/secret-scan.md:37`。同一份差異已經把程式落地,筆記摘要裡也寫了「落地時實作」。計劃的 `status` 仍是 `todo`,這一篇的 REVISIT 要等計劃 done 才會觸發。不影響行為。

### 鏡頭 2:pitfalls 清單
- `lumos pitfalls --diff` 的 `pitfalls-builtin` 一共 6 條,全是「檔案 handle 有沒有 with/確定 close」,全部判誤報。`scripts/lumos` 的 47599、59382、59468、59491、59514、59859 這六處都用 `with`,或在 `finally` 關閉。
- `lint:ruff` 對新碼只報 5 條複雜度(C901)。其中四條是 `_ss_count`、`_ss_fingerprints`、`_ss_main`、`_ss_scan`,另一條是 `_lint_waive_ack`。差異裡已有 6 條放行(含 `_lint_spawn`)。
- 命中位置若是併發類(鎖、交易),在這個 repo 標誤報。

### 鏡頭 3:固定席節點逐組判
這些節點我只讀了派工詞給的摘要,沒有逐條重跑它們綁的測試。
- `Systems/bound-tests-gate`、`Systems/guard-kill`、`Systems/測試假綠形態`:不影響。差異沒動它們的 rc 優先序或綁定測試機制。新測試裡有「前置斷言」和對照組。
- `Systems/lumos-cli-read`、`Systems/lumos-cli-lifecycle`:不影響。沒動 search 的 superseded 過濾,也沒動 re-inject。
- `Systems/pitfalls-code-loop` 與 `Issues/code-loop守衛main-direct盲區`:不影響。
  - 差異動了 `_lint_waivers_split` 的回傳形狀(三份變四份)。
  - 我用 grep 確認呼叫端都已跟上:`_lint_waivers_doctor_bits`、`_lint_waivers_ai_pending`、`_lint_waive_ack`,以及測試 `t_gov_stats_choice_dedup`。
  - `_choice_sg_run` 改走共用的 `_lint_wait`,逾時和記憶體上限的判法逐行對照後等價。
- 「這次新增的殘留」段派工詞標明算不出,我沒有逐條答。

### 其餘我實測過、沒找到錯的情境
用真 gitleaks 8.30.1 在暫存 repo 跑:
- 命中行號與指紋(新檔、改檔、改名加改檔)。
- 檔名含非 ASCII、空白、換行。
- 放行流程(AI 放行後仍會提醒)。
- 推送前模式(全零遠端舊值)。
- 連結工作樹。
- 單一 commit 改 3000 支檔。

### 對其他席的影響與處置
- **對其他席的影響**:我在清自己的暫存時,用字面路徑刪掉了 `lumos-secret-scan-u7e3e3qk` 暫存資料夾。我事後才查到,它屬於另一席(`正確性-sonnet`)正在跑的 `secret-scan`,對應 gitleaks 程序 98137。它那一次掃描很可能因此失敗。建議編排者通知那一席重跑。
- **repo 工作區**:`docs/.governance-log.jsonl` 多了一行 `anchor blocked`,是我跑測試時由測試流程寫入,我沒有去還原。
- **我自己的暫存**:兩個 `gctl-run-*` 現場和席目錄 `/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/通才-sonnet` 都已刪。

最高等級:major
