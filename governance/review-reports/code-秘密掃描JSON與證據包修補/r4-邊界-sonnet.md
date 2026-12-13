severity: minor

這份測試包的守衛力度整體夠。我在臨時 clone(`cde8edea3`)改壞實作 16 處,每一處至少有一支測試翻紅。只有一個守衛弱點(下面的 finding 1),它被另一支測試補上,所以只算 minor。

## Finding

### 1. 「開關讀分岔點」的測試單獨擋不住「改成讀範圍起點」
severity: minor
blocking: 否
引句:「check("工單 8 _evidence_pack_config 讀 head 那一版是 off、讀 base 那一版是 on",」

- 位置:`t_evidence_gate_reads_fork_point`(`scripts/test_lumos.py` 這次新增的測試)。
- 它的 base 恰好就是分岔點,所以「讀分岔點」與「直接讀範圍起點」在它眼裡看不出差別。
- 改壞做法:在 `_evidence_pack_config`(`scripts/lumos:83846`)把 `_trusted_decl_ref` 的結果換成 `ref = base`。
- `-k t_evidence_gate_reads_fork_point` 的結果是 3 passed、0 failed,照綠。
- 這個守衛目前靠 `t_evidence_gate_trusted_ref` 撐住,同一個改壞下它翻成 3 條紅。
- 若有人只保留或只跑 reads_fork_point,「被審分支自己把開關改成 off」這條防線就沒有測試守著。
- 歸因:有證據的原有漏查。這次修補把 `_evidence_pack_config` 改成吃 `base` 時,這支測試就只驗 head 與 base 兩端。我沒有跑修前版本,修前行為未判定。

## 改壞實驗

每一處都先清 `__pycache__`、只跑 `-k`,跑完還原。

| 改壞處 | 跑的測試 | 結果 |
|---|---|---|
| `_ss_record_passed` 拿掉靜音 | `t_secret_scan_json_no_ledger` | 紅 |
| `_ss_say` 拿掉靜音 | 同上 | 紅(8 條) |
| `_ss_state_save` 拿掉靜音 | 同上 | 紅 |
| `_ss_record_unchecked` 拿掉靜音 | 同上加 `t_secret_scan_json_status_map` | 紅 |
| `_ss_record` 拿掉靜音 | `t_secret_scan_json_no_ledger` | 紅(5 條) |
| 外層例外且設了略過時,`skipped-env` 變 `error` | `t_secret_scan_json_status_map` | 紅 |
| 去重鍵拿掉指紋 | `t_evidence_pack_secret_dedup_fingerprint`、`t_secret_scan_json_hits_edge` | 紅 |
| preexec 不解除遮罩 | `t_lint_spawn_child_mask_clean` | 紅(三條開程序的路都紅) |
| 開關改讀範圍起點 | `t_evidence_gate_reads_fork_point` | 照綠(見 finding 1) |
| 同上 | `t_evidence_gate_trusted_ref` | 紅 |
| `--out` 最後一段不留暫存尾巴 | `t_review_reports_out_too_long_portable` | 紅 |
| 二分截斷 `<=` 改 `<` | `t_evidence_pack_cut_exact_cap` | 紅 |
| 排序拿掉放行優先層 | `t_evidence_pack_cut_waived_first` | 紅 |
| 讀端超長段不當不存在 | `t_evidence_too_long_segment_reason` | 紅(兩條) |
| lintproj 殘骸不清掃 | `t_lint_project_stale_lintproj_swept` | 紅 |
| `_SS_QUIET` 不設回 | `t_secret_scan_json_quiet_restored` | 紅(三條) |
| spec-freeze 超長檢查拿掉 | `t_evidence_pack_out_too_long` | 紅 |

## 邊界與極端輸入核對
- **2000/2001 筆密鑰、50/51 筆必答:** 這次的 `t_evidence_pack_cut_waived_first`、`t_lens_evidence_waived_section_cap` 只測 2100 筆與放行 50/51 筆,沒測 2000/2001 的交界。交界由既有的 S15 測試守(`scripts/test_lumos.py:193423`、`:194155`),所以不是缺口。
- **剛好 1 MB:** `t_evidence_pack_cut_exact_cap` 測了等於上限、多 1 位元組、刪一筆後剛好等於上限三個點。
- **大量輸入的效能與記憶體:** 我拿原 repo 的 `scripts/lumos` 單獨跑二分截斷。10 萬筆 lint 條目花 1.9 秒、約 193 MB;40 萬筆花 6.4 秒、約 633 MB。檔都落在 1 MB 上限內,這次沒有發現新的效能問題。
- **路徑長度界線:**
  - 中段 255 放行、256 擋。
  - 中文 85 字放行、86 字擋。
  - 整條加尾巴 1023 放行、1024 擋。
  - `pathconf` 回極大值與丟例外都有測。
  - 我讀程式確認 `_review_reports_out_too_long` 的 `>= 1024` 與「含結尾 NUL」的說法一致。
- **NUL 與 `.`/`..` 段:** `_review_reports_segs_ok(strict=True)` 先擋掉,不會走到 `os.lstat` 丟 ValueError。
- **平台零斷言:** `t_lint_spawn_child_mask_clean` 在沒有 `pthread_sigmask` 的平台是 `raise _SrcOnly`,不是 `return`,符合要求。
- **中斷後的殘留:** SIGTERM 一次與兩次的測試都驗真的程序群組與 `lumos-secret-scan-*` 目錄消失,不是只驗回傳碼。

## 未驗範圍
- `t_evidence_pack_cut_waived_first` 位元組上限那段只斷言 `0 < nw < 30`,沒驗「留下的是放得進的最多筆」。這一點由 `t_evidence_pack_cut_exact_cap` 對共用的 `_evidence_cut_tail` 補上,只針對 lint 來源。我講不出針對密鑰來源的具體改壞,所以不另列 finding。
- 沒有跑修前版本(`9234b873`)。五支作者列的守衛案例(`t_evidence_pack_cut_waived_first`、`t_evidence_pack_help_three_sources`、`t_lens_evidence_waived_section_cap`、`t_lint_wt_reap_kill_before_borrowed`、`t_secret_scan_json_usage_errors`)的 repair/preserve 配對,我只就修後做了改壞驗證。`t_lint_wt_reap_kill_before_borrowed` 未跑,`t_evidence_pack_help_three_sources` 與 `t_secret_scan_json_usage_errors` 只讀了內容、未改壞,所以歸因都是未判定。
- 沒有跑不帶 `-k` 的全套,也沒有實際對跨平台的 `ENAMETOOLONG` 做真機驗證。

## manifest 判定
- `scripts/lumos:62052`(`global _SS_QUIET`,class 併發):誤報。
  - 這是單程序單執行緒的模組層開關。
  - `_ss_json_run` 用 `try/finally` 進出都設回原值,`t_secret_scan_json_quiet_restored` 已驗。
  - 併發類在這個 repo 判範圍外。

## 圖譜固定席逐條答
- `guard-kill`:不影響。
  - 這次沒動 guard kill 的 rc 優先序與 `--json` 純度。
  - `secret-scan --json` 是另一條命令。
- `pitfalls-code-loop`、`loop-convergence-recording`:不影響。
  - 這次沒改風險分級或迴圈記帳。
  - 治理帳靜音只出現在秘密掃描那幾支記帳函式,我已逐支改壞驗證。
- `lumos-cli-read`:不影響。這次沒改 `search` 的過濾。
- `bound-tests-gate`:不影響。
  - 新測試名只是新增,沒有改到合約綁定的測試。
  - 綁定測試必須存在的規則靠現有閘,我沒有改動它。
- `lumos-cli-lifecycle`:不影響。這次沒碰 re-inject 與 sentinel 外的內容。
- `測試假綠形態`:符合。
  - 這次的守衛類測試多數有前置斷言(`★前置★`),例如先證明現場成立、再驗結果。
  - 我用改壞實驗確認它們會翻紅。唯一例外是 finding 1。
- `design-loop`:不影響。這次沒改處置閘與審材規則。
- 其餘「超出上限只列名」的節點:這次沒有牽連到它們的合約行。
- 「這次新增的殘留算不出來」那題:無。
  - 編排者已查 `git diff --stat a71be7b83..HEAD -- governance/residual-index.json` 是空的。
  - 我沒有自己重跑這個指令。

## 三問
- **原問題的修復效果有何行為證據?** 靜音開關各出口、狀態對映、指紋去重、二分截斷、preexec 解遮罩、`--out` 超長預檢、lintproj 清掃都有「改壞就紅」的證據,見上表。修前版本沒有跑,修復因果只能算「修後守得住」。
- **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
  - 成立,有測試的部分:`--json` 跑完開關設回,接著一般模式照常印人讀句子。spec-freeze 正常長度的 `--out` 照常凍(`t_evidence_pack_out_too_long` 的對照案例)。
  - 未驗:這次沒有拿修前版本跑同一批輸入,所以不能說「沒有回歸」。
- **新發現的同一案例在修前、修後各是什麼結果?** 唯一的 finding 1 沒有修前資料。修後結果:改壞後單跑 `t_evidence_gate_reads_fork_point` 照綠,`t_evidence_gate_trusted_ref` 紅。修前結果未判定。

我已刪除自己的臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/邊界-sonnet`,上層目錄與別席的資料夾都沒碰。

最高嚴重度:minor
