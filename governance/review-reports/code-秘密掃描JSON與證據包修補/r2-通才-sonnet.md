severity: minor

我讀完 r2-pkg-src.patch 全文,逐一追了呼叫者,並在臨時 clone(e583c8c64)實跑了 `secret-scan --json`、`evidence-pack` 和 `_evidence_pack_build`。八個角度找下來,只剩兩條 minor,沒有 major 或 blocker。作者的守衛測試我沒有逐支重跑,也沒有另 clone 修前版本 e5465cc 比對。

## findings

### F1:`--out` 超長預檢有邊界漏洞,檔名 246 到 255 位元組會跑完整個收集才失敗
severity: minor
blocking: 否
引句:「    if any(len(os.fsencode(sg)) > name_max for sg in parts):」

位置在 `scripts/lumos` 的 `_review_reports_out_too_long`(r2-pkg-src.patch 第 813 行)。

- **原因:** 預檢只拿最終檔名跟 `name_max` 比。但實際寫檔走 `_write_bytes_atomic`(`scripts/lumos:35539`),暫存檔名是 `{name}.{pid}-{8hex}.tmp-wlf`,比最終名多約 20 位元組以上。
- **失敗場景:** 最終檔名 246 到 255 位元組時,預檢放行,最後一步才在建暫存檔時 ENAMETOOLONG。同樣的邊界也套用在整條路徑對 `path_max` 的比較上。
- **重現:** 在 t1 臨時 repo 跑 `lumos evidence-pack HEAD~1..HEAD --out governance/review-reports/y/<245 個 a>.json`(檔名共 250 位元組)。它先跑完整個收集(約 10 秒,真實專案會是分鐘級),最後印「…寫不進去」。空的 `governance/review-reports/y/` 目錄也留在 repo 裡,這是 mkdir 先於寫檔的結果。
- **歸因:** 未判定。我沒有跑修前版本,但修前沒有任何預檢,應該同樣晚失敗,屬原有缺口加修補不完整。
- **Issue 驗收:** 驗收條款說「超長 --out 在動手前擋」。極端超長(遠超 255)會被擋住,這條邊界帶沒有。
- **現有測試:** 守衛測試 `t_evidence_pack_out_too_long` 我沒讀。能抓到本條的案例,是檔名位元組落在 `name_max-~25` 到 `name_max` 之間。

### F2:`secret-scan --json` 的 argparse 說明文字仍寫 `{"status","hits"}`,實際輸出多了 `unseen`
severity: minor
blocking: 否
引句:「證據包用:印一行 {\"status\", \"hits\"}(狀態 scanned/nothing/off/skipped-env/not-installed/too-old/timeout/error;」

位置在 `main()` 的 `ssp.add_argument("--json")`。`cmd_secret_scan` 的 docstring 也只寫 `{"status", "hits"}`。實際輸出是 `{"status","hits","unseen"}`,我跑出來的結果已確認。計劃範圍 6(計劃第 47 行)已寫入 `unseen`,所以是程式內說明落後於計劃。照說明寫解析端的人會漏讀 `unseen`,拿到 `scanned` 就當成全看到。

## 已核對、正向成立的主張

以下每一條都在臨時 repo 實跑過,case_source 是我自造的 t1,不是作者的測試。

- **JSON 模式靜音且離開碼為 0:**
  - 輸入:`secret-scan --json --diff HEAD~1..HEAD`,t1 是 block 閘加一個 github-pat。
  - 預期:一行 JSON、rc 0、治理帳和狀態檔都沒被寫。
  - 結果:輸出 `status: scanned`、一筆命中,只帶規則、檔、行、提交前 8 碼和指紋;`git status` 乾淨;gate off 的 repo 回 `off`,rc 0。
  - 修前對照:未判定,沒跑修前版本。
- **證據包接上 secret-scan 來源:** `evidence-pack HEAD~1..HEAD` 在 t1 產出含 secret-scan 條目(帶 fingerprint、commit)的包,來源狀態為 checked,無殘留 `lumos-secret-scan-*` 暫存目錄。
- **截斷二分搜尋:** 我用 `_evidence_pack_build` 跑了以下輸入。
  - 3000 筆 lint 加 3000 筆 pitfalls,cap 200000,結果 199932 位元組,沒有過度刪除。
  - 同樣的條目,cap 50000,結果 49900 位元組。
  - 100 筆,cap 1500,結果 1426 位元組。
  - 單筆加 cap 200 時,依規格丟出「刪完仍超過」。
- **訊號遮罩:**
  - `_lint_spawn_preexec` 只在登記表有遮罩時才回非 None,非工作樹模式行為與原本一致。
  - 我用 python3.14 `-W error` 加執行緒實測:帶 `preexec_fn` 的 Popen 在多執行緒下沒有 DeprecationWarning,所以 `_ss_touched` 的新增沒有隱患。
  - `_lint_spawn_mask` 只有兩處呼叫(`_lint_spawn` 與 `_ss_touched`),兩處都補了解除。
- **`_SsUnchecked` 的 kind:** kind 預設值只會影響 contract-diff 的程式碼路徑,而那邊不讀 kind,所以呼叫端沒被弄壞。

未驗範圍:守衛測試的紅綠(別席負責)、CLI 以外的 hook 實際推送路徑、真正的 SIGTERM 與 SIGINT 中斷收尾實機、`evidence_pack.gate` 讀分岔點那版設定的各種 git 失敗態。

## 三問

1. **原問題的修復效果有何行為證據?** 截斷多刪、JSON 靜音與證據包的 secret 來源,實跑都成立。超長 `--out` 只有部分成立,見 F1。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - 相鄰呼叫路徑:contract-diff 共用的 `_SsUnchecked`、`_SsNotScanned` 沒被弄壞。
   - 正常路徑:`_repo_walk_lstat` 的 `too_long_missing` 預設 False,寫端和圖譜資料夾行為不變。
   - 錯誤路徑:`_lens_evidence_fail_text` 的 ValueError 被 `_dispatch_lens_evidence` 的 `except Exception` 收成一行提醒,不會拖垮圖譜段。
3. **新發現的同一案例在修前、修後各是什麼結果?** F1 和 F2 都是未判定,沒跑修前版本。

## pitfalls manifest

- 併發類 claim(`scripts/lumos:62023`,`global` 加共享狀態有沒有鎖保護)判**誤報、範圍外**。這個 repo 判併發類為範圍外,而且 `_SS_QUIET` 是單程序、單執行緒的進出開關,`_ss_json_run` 的 `finally` 會設回原值。

## 圖譜固定席

- `lumos-cli-read` 的 search 排除 superseded 不變量、`lumos-cli-lifecycle` 的 re-inject 不變量、`design-loop` 的處置閘不變量、`bound-tests-gate`、`測試假綠形態`:**不影響**。diff 沒碰 search、re-inject、處置閘、綁定測試的邏輯。
- `guard-kill` 的 rc 優先序與 `--json` 純度:**不影響**。修補的 JSON 在 `secret-scan` 這條路徑,不是 `guard kill`。
- `pitfalls-code-loop`(RISK)、`loop-convergence-recording`(RISK):**不影響**。這次只讀 pitfalls 來源,沒改它。
- 新增殘留段:派工詞已說明無新增殘留,答「無」。

最高嚴重度:minor
