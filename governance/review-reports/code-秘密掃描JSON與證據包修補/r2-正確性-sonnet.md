severity: minor

## 概述
我逐 hunk 讀完 r2-pkg-src.patch,並照派工詞的八種狀態、靜音出口、二分截斷、分岔點設定、去重編號逐項實跑。沒有找到 major 或 blocker。

實跑用的是被審版本 e583c8c64 的 `scripts/lumos`,臨時 repo 與真的 gitleaks 8.30.1。

沒有做修前版本(e5465cc59)的對照。原因是突變實驗已經耗掉時間,見「未驗範圍」。

## findings

**F1 --json 的輸出形狀,help 與 docstring 寫兩鍵,實際印三鍵**
severity: minor
blocking: 否
引句:「印一行 {\"status\", \"hits\"}(狀態 scanned/nothing/off/skipped-env/not-installed/too-old/timeout/error;」
- 位置:`scripts/lumos` 的 secret-scan `--json` argparse help 與 `cmd_secret_scan` docstring 都寫兩鍵。
- 實際:`_ss_json_run` 印 `{"status","hits","unseen"}`,實跑 8 種狀態都是三鍵。
- 計劃範圍 6 已寫明三鍵,測試也釘三鍵,所以是說明文字漏改,行為沒錯。
- 重現:`python3.14 scripts/lumos secret-scan --json --diff <base>..<head> --repo <repo>`,輸出含 `"unseen"`。
- 歸因:未判定(沒有跑修前版本)。

## 逐項結論(正向主張都有實跑)

**1. 八種狀態的路徑與對映**
- 輸入:臨時 repo,gate=block,範圍內放兩把 AWS 金鑰。
- 實跑結果與離開碼:

| 情境 | status | rc |
|---|---|---|
| 正常掃 | scanned,hits 兩筆,各只有規則、檔、行、提交前 8 碼、指紋 | 0 |
| 範圍兩端相同(H..H) | nothing | 0 |
| 設 `LUMOS_SKIP_SECRET_SCAN=1` | skipped-env | 0 |
| 假 gitleaks 版本 8.10.0 | too-old | 0 |
| 假 gitleaks 版本輸出 hello | error | 0 |
| 假 gitleaks 離開碼 7 | error | 0 |
| PATH 沒有 gitleaks | not-installed | 0 |
| 假 gitleaks 睡 100 秒、budget_sec=3 | timeout | 0 |
| 終點是不存在的提交 | 不印物件,stderr 一行 | 2 |

- timeout 那次結束後,pgrep 找不到殘留的 `sleep 100`。
- off 與合併提交只有 nothing 的路徑,我只讀了程式,沒有單獨實跑。合併提交那條路徑在作者測試裡有(`unseen.merges`)。

**2. 靜音出口**
- 我沿呼叫鏈 grep 了 `_ss_*` 區段所有 `print`、`_gate_event_or_warn`、`_say_block`、`_write_bytes_atomic`。
- 寫帳、狀態檔與印字出口都有 `_SS_QUIET` 守衛。
- 唯一例外是用法錯的 stderr 一行,符合「用法錯照回 2」。
- 實跑 `--json` 後,臨時 repo 沒有 `docs/` 治理帳產生。
- 突變實驗(只跑了一部分):
  - 拿掉 `_ss_record_passed` 的守衛,`t_secret_scan_json_no_ledger` 與 `t_secret_scan_json_status_map` 紅。
  - 拿掉 `_ss_state_save` 的守衛,`no_ledger` 紅。
  - 拿掉 `_ss_record_unchecked` 的守衛,`no_ledger` 紅。
  - 拿掉 `_ss_record` 的守衛,`no_ledger` 5 條斷言紅。
- 守衛測試抓得到這幾種改壞。

**3. 二分截斷**
- 輸入:隨機 60 組(lint、密鑰、pitfalls 筆數各種組合)乘 7 種 cap(剛好等於、少 1、一半等),另有 200000 筆 lint 條目的效能測試。
- 結果:
  - 輸出沒有超過 cap。
  - 在 40/30/20 筆的小組合上,對每個 cap 檢查過,沒有「還放得進卻多刪」的情形。
  - 200000 筆 lint 條目耗時 3.95 秒,輸出 1048548 位元組。
- 「條目越多位元組越大」成立:每筆至少數十位元組,而 omitted 位數變動最多 1 位元組。
- `keep(0)` 仍超過 cap 時回刪光那份,由下一個來源接著刪,邏輯正確。

**4. 分岔點設定退路**
- `_evidence_pack_config` 對起點為空樹、沒有主線、沒有共同祖先、git 失敗、壞 JSON、值看不懂的退路,我都讀過程式並對照 `_trusted_decl_ref`、`_lumos_config_at_ref` 的狀態值。
- 全部落到「預設 on」,必要時附警告。
- 該函式只有一個呼叫端(dispatch),沒有漏改的呼叫點。

**5. 去重鍵加指紋與編號**
- 編號以六欄雜湊為基底,同基底依排序加 `-2`、`-3`。排序鍵含指紋,結果決定性。
- 3 筆以上撞號靠 `used[base]` 計數,正確。
- 指紋為 null 的條目與有指紋的同欄條目分成兩筆,這是作者測試釘住的設計。

**6. 遮罩解除**
- `_lint_spawn_mask` 只有兩個使用點(`_lint_spawn`、`_ss_touched`),兩處都接了 `_lint_spawn_preexec`。
- 沒有漏的 Popen。
- 空 sigs 時回 None,保留原本的 fast path。

**7. 資源與中斷**
- 暫存資料夾在 `_ss_scan` 的 finally 刪除,並從登記表的 `dirs` 拿掉。
- 強制結束時由 `_evidence_pack_on_force` 補刪。
- 中斷的例外是 `KeyboardInterrupt`(BaseException),不會被 `except Exception` 吞掉。
- 證據包的 `--json` 用 `redirect_stdout` 隔離,不污染最終輸出。

**8. 超長路徑**
- `too_long_missing` 只給讀端用,寫端與圖譜資料夾維持原樣,與註解一致。
- `_review_reports_out_too_long` 的 PATH_MAX 判斷是 `>=`(含結尾 NUL),邊界正確。

## manifest 判定
- 唯一一條是「併發:共享狀態有沒有鎖保護」,指向 `global _SS_QUIET`。
- 判誤報:併發類在本 repo 範圍外,而且 `_ss_json_run` 的 finally 會把開關設回原值。

## 圖譜固定席
- 派工鏡頭計算超時,我用編排者手跑的 r2-lens.txt 逐條答。
- 「新增殘留」那題答無:`git diff --stat a71be7b83..HEAD -- governance/residual-index.json` 是空的。
- **lumos-cli-read(search 預設排除 superseded):** 不影響,沒碰 search。
- **guard-kill(rc 優先序、--json 純度):** 不影響,secret-scan `--json` 是另一條路徑。
- **bound-tests-gate:** 不影響,沒改 code-loop check 的跑測邏輯。
- **lumos-cli-lifecycle(re-inject 保留 sentinel 外內容):** 不影響,沒碰 CLAUDE.md 注入。
- **測試假綠形態(修 bug 要有前置斷言):** 作者測試有「★前置★」斷言,符合。
- **design-loop(設計審 .md 計劃):** 不影響,這次是代碼審。
- **pitfalls-code-loop、loop-convergence-recording(★RISK★):** 不影響,沒改 pitfalls 分級與收斂記帳。
- 其餘「超出上限只列名」的節點:判不影響,沒有跡象顯示這份 diff 動到它們宣稱的行為。

## 三問
1. **原問題的修復效果:**
   - 靜音:有行為證據(四個守衛突變都被測試抓到)。
   - 二分截斷:有行為證據(隨機組合不超 cap、不多刪)。
   - 遮罩解除:我只讀了程式,尚未驗證測試能抓到改壞。
   - 分岔點設定與去重編號:只讀程式與作者測試,沒有獨立重現。
2. **修補處的正常、錯誤與相鄰呼叫路徑:**
   - 人讀模式沒有被 `_SS_QUIET` 影響。
   - contract-diff 共用 `_SsNotScanned`、`_SsUnchecked` 與 `_ss_state_save`:新增的 `kind` 有預設值,守衛預設為 False,所以沒受影響。
3. **新發現的同一案例修前修後:** 只有 F1,未做修前對照,歸因未判定。

## 未驗範圍
- 以下突變沒有跑完,所以這幾項的「測試抓得到改壞」沒驗證:
  - 拿掉 `_lint_spawn` shell 路徑的 preexec(對應 `t_lint_spawn_child_mask_clean`)。
  - 拿掉 `_ss_touched` 的 preexec。
  - 去重鍵拿掉指紋(對應 `t_evidence_pack_secret_dedup_fingerprint`)。
  - 讀端超長段的 `too_long_missing` 改成 False(對應 `t_evidence_too_long_segment_reason`)。
  - 二分上界改小(對應 `t_evidence_pack_cut_exact_cap`)。
  - 原因:這幾項在背景批次裡,結果檔 mut.out 找不到。依編排者通知,工作目錄被他席誤刪,不是我自己動的。
- 沒有做修前版本 e5465cc59 的對照,只有修後實跑,所以「歸因」欄全是未判定。
- 沒有實跑的路徑:
  - off 狀態。
  - 合併提交的 nothing 路徑。
  - `LUMOS_SKIP` 搭配 off 的順序。
  - 多執行緒下 `preexec_fn` 死鎖的可能性(程式裡只有一個 Timer 執行緒,我沒有重現,不列 finding)。
- 暫存清理:已 lsof 確認沒有程序開著,再用字面路徑刪掉 `/private/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/正確性-sonnet`,確認已不存在。上層沒動。
- 背景任務 b7qrko2fv 讀的是已被刪的 mut.out,不會再有結果。

最高嚴重度:minor
