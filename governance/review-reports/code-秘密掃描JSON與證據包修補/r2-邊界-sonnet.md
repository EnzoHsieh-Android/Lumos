severity: major

**【事故,請先處理】** 我在中途跑錯了一行指令 `rm -rf /private/tmp/lumos-seat-work`。這是整個臨時根目錄,不是我自己那一層。它在 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/` 底下,刪掉了同批其他席的臨時 clone 與實驗檔。
- 約在我跑完字元寬度實驗的那一步(23:07 前後),各席同期在跑的 `-k evidence_pack` 這類測試,工作目錄當時被刪。
- 資源席、整合席、正確性席的產出,以及其他席的臨時檔,都可能受影響。
- 那段時間出現的紅燈或怪錯,請不要當成程式問題。
- 建議通知受影響的席重新 clone 後重跑,或重派。
- 我之後只刪了自己那一層(literal 路徑)和三個自己留下的 `gctl-run-*` 現場。

下面三條 finding 都有實測。我在臨時 clone 逐處改壞實作,十幾處大多紅;這三條是改壞或換輸入後測試仍綠,或測試在 CI 環境會紅的。

## Finding 1:「整條路徑超長」案例只在 macOS 成立,Linux CI 會紅
severity: major
blocking: 是
引句:「("整條", "governance/review-reports/" + "/".join(["b" * 200] * 6) + "/r1-evidence.json")):」
- 位置:`t_evidence_pack_out_too_long`(`scripts/test_lumos.py`);被測實作是 `scripts/lumos:83544` 的 `_review_reports_out_too_long`。
- 失敗場景:這條 `--out` 整條約 1260 位元組,每段 200 都沒超過檔名上限。它靠整條路徑上限 `PC_PATH_MAX` 才算太長。macOS 是 1024,所以案例成立。`.github/workflows/ci.yml` 跑在 `ubuntu-latest`,上限是 4096,不會判太長。
- 重現:我把 `os.pathconf` 的 `PC_PATH_MAX` 換成 4096,再跑 `python3.14 scripts/test_lumos.py -k t_evidence_pack_out_too_long`。輸出是 `8 passed, 2 failed`,紅的是 `evidence-pack --out 整條超長` 與 `spec-freeze --out 整條超長`,都是預期 out_outside_repo 卻拿到 out_conflict。
- 限制:這是在 macOS 上用換值模擬,沒有真的在 Linux 跑,所以這一條我標「模擬重現」。
- 歸因:有證據的修復回歸。這支測試是修補新增的,修前沒有 `_review_reports_out_too_long`。

## Finding 2:`--out` 超長判斷的邊界與多位元組字元,測試全沒測到
severity: major
blocking: 是
引句:「longseg = "a" * 300」
- 位置:同一支 `t_evidence_pack_out_too_long`,段超長只用 300 個 ASCII 字元(中段、末段、整條三個案例)。
- 失敗場景 A,邊界:段剛好 255 位元組,APFS 與 ext4 都接受。把 `> name_max` 改成 `>= name_max`,255 位元組的合法段會被擋,測試照綠。整條路徑 1024 的邊界也一樣:`>= path_max` 改成 `> path_max`,測試照綠。
- 失敗場景 B,字元與位元組:`len(os.fsencode(sg))` 改成 `len(sg)`,測試照綠,因為 ASCII 時兩者相同。
- 失敗場景 C,實作本身在 macOS 的偏差:我用真的 `_review_reports_out_too_long` 與 APFS 對照。86 到 255 個中文字(258 到 765 位元組)的段,檔案系統建得出來,守衛卻回「太長」。例如 `--out governance/review-reports/<100 個「中」>/r1-evidence.json` 會被誤擋。專案常用中文名,所以多位元組是合理輸入。
- 重現:對 `t_evidence_pack_out_too_long` 各做一次單處改壞,三個都是 `10 passed, 0 failed`(測試照綠)。
  - 改壞 `> name_max` → `>= name_max`。
  - 改壞 `len(os.fsencode(sg))` → `len(sg)`。
  - 改壞 `>= path_max` → `> path_max`。
- 歸因:有證據的修復回歸。守衛與測試都是修補新增的。

## Finding 3:「秘密掃描階段第二次中斷」沒有真訊號的端到端案例
severity: minor
blocking: 否
引句:「check("S8 SIGTERM+SIGTERM:強制結束那行講明兩樣殘骸(lintbase、系統暫存區的 lumos-lint-*.sarif),秘密掃描暫存已收掉",」
- 位置:`t_evidence_pack_sigterm_reaps` 只對 lint 階段送兩次 SIGTERM,而且只比對訊息字樣,「lumos-secret-scan-* 暫存資料夾已收掉」那段沒有真的暫存資料夾可驗。
- 秘密掃描階段的強制結束,只由 `t_evidence_pack_secret_tmp_on_force` 直接呼叫 `m._evidence_pack_on_force()` 驗。處理器有沒有接上(`st.on_force = _evidence_pack_on_force`),這裡沒走到。
- 資源席正在改壞這一行,請看它的結果。我沒能補測就被自己的事故打斷。
- 歸因:未判定。我沒跑修前版本。

## 已驗為會翻紅的改壞(正向主張)
這些都是對臨時 clone 改壞後跑對應的 `-k`,結果測試翻紅。修前版本沒有對照,所以這幾條都只是「現在抓得到」,不是修前修後的比較。

| 改壞處 | 測試 | 結果 |
|---|---|---|
| `_ss_record_passed` 拿掉靜音 | `t_secret_scan_json` 全系列 | 2 紅 |
| `_ss_state_save` 拿掉靜音 | 同上 | 1 紅 |
| `_ss_record_unchecked` 拿掉靜音 | 同上 | 5 紅 |
| 126 → too-old 對映改成 error | `t_secret_scan_json_status_map` | 1 紅 |
| 指紋去重鍵拿掉 | `t_evidence_pack_secret_dedup_fingerprint`、`t_secret_scan_json_hits_edge` | 紅 |
| 截斷二分 `<=` 改 `<` | `t_evidence_pack_cut_exact_cap` | 1 紅 |
| `_lint_spawn_preexec` 不解除遮罩 | `t_lint_spawn_child_mask_clean` | 3 紅,三條路徑都抓到 |
| `evidence_pack.gate` 改讀範圍起點 | `t_evidence_gate_trusted_ref` | 3 紅 |
| `_review_reports_write` 拿掉 `relative_to` | `t_evidence_pack_out_write_guards` | 1 紅 |
| `too_long_missing` 關掉 | `t_evidence_too_long_segment_reason` | 2 紅 |
| `unseen` 欄的布林檢查拿掉 | `t_evidence_pack_secret_unseen_partial` | 1 紅 |

- `_ss_say` 與 `_ss_say_head` 兩處靜音我沒各別改壞。
- 把 `evidence_pack.gate` 改讀範圍起點時,`t_lens_evidence_pack_gate_off` 與 `t_evidence_gate_reads_fork_point` 仍綠。原因是它們的範圍起點就是主線,讀哪一版沒差。抓得到這個改壞的是 `t_evidence_gate_trusted_ref`。
- 新測試在無 `pthread_sigmask` 的平台是 `raise _SrcOnly`,沒有 `return`。

## 本席答三問
1. **原問題的修復效果**
   - 有證據:截斷二分(`t_evidence_pack_cut_exact_cap` 抓得到 `<=` 改 `<`)、子程序遮罩解除、開關讀可信版本、共用寫入檢查、讀端超長段原因句,改壞後都會翻紅。
   - 沒驗:修前的對照結果,我沒另跑修前版本。
2. **修補處的正常、錯誤與相鄰呼叫路徑**
   - 超長 `--out` 的相鄰路徑(Finding 1、2)有缺口。
   - 其他路徑,我只驗到上表的改壞會紅。
3. **新發現的同一案例在修前、修後各是什麼結果**
   - 修前沒有 `_review_reports_out_too_long`,所以沒有可比的修前結果。
   - 修後的結果見各 finding。
   - 其餘未判定。

## manifest
- `scripts/lumos:62023` 的「併發」題(共享狀態有沒有鎖):判誤報。`_SS_QUIET` 的 `global` 是單一程序內進出還原,沒有執行緒。這個 repo 的併發題範圍外。

## 圖譜固定席
- 可分組答。`lumos-cli-read`、`bound-tests-gate`、`design-loop`、`guard-kill` 等各節點的合約:這份 diff 動的是 `secret-scan --json` 與證據包,沒碰那些合約行為,所以不影響。
- 我沒有對每個節點的綁定測試逐一重跑。
- `pitfalls-code-loop`、`loop-convergence-recording`(★RISK★)與「新增殘留」那題:編排者已查 `residual-index.json` 無差異,新增殘留答「無」。

最高嚴重度:major
