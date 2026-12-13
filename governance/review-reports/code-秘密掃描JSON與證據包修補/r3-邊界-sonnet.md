severity: minor

我逐支讀了測試包 diff,並在臨時 clone(修後 9234b8737)對實作改壞 15 處,各跑對應的 `-k` 子集。15 處全部翻紅,沒有找到 major 或 blocker。有三處測試缺口是 minor。

## 改壞實驗

每處改壞後都先清 `__pycache__`、跑完用 `git -C` 還原。基準線:`-k secret_scan_json` 是 76 passed、0 failed。

| 改壞處 | 跑的 `-k` | 結果 |
|---|---|---|
| `_ss_json_run` 靜音開關改成 False | `secret_scan_json` | 紅,S17 各狀態的「帳不變」與「不寫狀態檔」全紅 |
| `_ss_state_save` 拿掉靜音判斷 | `t_secret_scan_json_no_ledger` | 紅,「--json 不寫掃描狀態檔」 |
| `_ss_record_passed` 拿掉靜音判斷 | 同上 | 紅,nothing 狀態的帳變動 |
| `_ss_say` 拿掉靜音判斷 | 同上 | 紅,8 條斷言 |
| `_ss_record` 拿掉靜音判斷 | 同上 | 紅,5 條斷言 |
| 126 的對映從 too-old 改成 error | `t_secret_scan_json_status_map` | 紅 |
| `_SsNotScanned` 的 kind 不看 slow | 同上 | 紅 |
| 去重鍵拿掉指紋 | `t_evidence_pack_secret_dedup_fingerprint` | 紅,2 條斷言 |
| 截斷二分的 `<=` 改成 `<` | `t_evidence_pack_cut` | 紅,「刪 1 筆後剛好等於上限」 |
| preexec 改成不解除遮罩 | `t_lint_spawn_child_mask_clean` | 紅,ARGV、SHELL、TOUCHED 三條都紅 |
| 開關改讀 `base`,不走 `_trusted_decl_ref` | `evidence_gate` | 紅,3 條斷言 |
| `_review_reports_write` 拿掉 `resolve().relative_to` | `t_evidence_pack_out_write_guards` | 紅,捷徑逃出 repo 外時外面真的寫出檔 |
| 讀端 `too_long_missing` 改成不生效 | `t_evidence_too_long_segment_reason` | 紅,原因句變成「符號連結」 |
| `unseen` 只在 scanned 帶出 | `t_secret_scan_json_unseen` | 紅,只有合併提交時 `merges` 變 0 |
| `commit` 的 `[:8]` 改成 `[:9]` | `secret_scan_json` | 紅 |
| lintproj 工作樹開樹時不帶 `sweep_repo` | `t_lint_project_stale_lintproj_swept` | 紅 |

沒有平台零斷言的問題:`t_lint_spawn_child_mask_clean` 在沒有 `pthread_sigmask` 的平台是 `raise _SrcOnly`,不是 `return`。

## 發現

### 已放行命中的必答上限(50/51)沒有測試
severity: minor
blocking: 否
引句:「check("子 條目:沒放行的一筆、放行的一筆標 waived", got == [(hit["fingerprint"], False), (wv["fingerprint"], True)], str(items))」
- 位置:`scripts/lumos` 的 `_lens_evidence_text`,迴圈同時套用 `group[:_LENS_EVIDENCE_MUST_MAX]` 與「另有 N 筆」。
- 缺口:`t_lens_evidence_pack_pitfalls` 一帶的 S15 只測 `sec` 組的 50/51。`t_evidence_pack_secret_waived_listed` 的 waived 組只有 1 筆。
- 合理的改壞:只讓 waived 組不受上限或不印「另有」,測試仍全綠。上限本身是共用迴圈,所以這是未防護的邊界,不是現行錯誤。
- 歸因:未判定。這個測試缺口修前也有,我沒有在修前版本跑同一案例。

### `--json` 的另兩條用法錯路徑沒測
severity: minor
blocking: 否
引句:「rc, out, err = _ss_json_run(root, "--diff", "nope")」
- 位置:`scripts/lumos` 的 `cmd_secret_scan`。
- 缺口:S17 只測了範圍形狀不對與起點解不出提交,都回 2。`--push-remote`、`--pushed-ref` 只給一個、`--push-state` 沒配 `--push-remote`、找不到 git repo 這三條也回 2,但沒有測。
- 合理的改壞:這三條任一條改成印物件或回 0,測試仍全綠。
- 歸因:未判定,修前沒有同一案例。

### 密鑰 id 的尾碼順序依賴指紋排序
severity: minor
blocking: 否
引句:「check("範圍 6 兩筆編號不同、第二筆帶 -2,順序照指紋排(輸入順序不影響)", len(set(ids)) == 2 and ids[1] == ids[0] + "-2"」
- 位置:`scripts/lumos` 的 `_evidence_pack_items`。
- 失敗場景:同行同規則的兩把密鑰,指紋較小的拿 `E…`,較大的拿 `E…-2`。其中一把被放行或消失後,另一把的 id 會從 `-2` 變回 `E…`。審查席引用的 id 跨輪會漂,這輪測試沒有釘穩定性。
- 歸因:未判定。測試只釘單輪的固定排序,我沒有跑跨輪案例。

## manifest 判定
`scripts/lumos:62051`(`global _SS_QUIET`,class 併發)判**誤報**。這是模組層單程序開關,沒有執行緒共享,而且在 `finally` 還原。測試也覆蓋原本 True、原本 False、`KeyboardInterrupt` 三種。併發類在這個 repo 範圍外。

## 圖譜固定席
- **guard-kill、lumos-cli-read、lumos-cli-lifecycle、design-loop:**不影響。這次沒碰 guard kill 的 rc 優先序與 `--json` 純淨性,也沒碰 search 濾網、re-inject 的 sentinel、設計審處置閘。
- **`secret-scan --json` 是另一個命令:**它的 rc 恆 0,和 guard-kill 的 rc 契約無關。
- **bound-tests-gate:**綁定的測試名在 `test_lumos.py` 都還在,我沒有讀到被改壞的跡象。
- **測試假綠形態:**「還原翻紅釘要配前置斷言」這條有守住。`t_evidence_pack_run_returns_reg`、`t_lint_new_tools_registers_work`、`t_evidence_pack_secret_tmp_on_force` 都有「★前置★」斷言。
- **pitfalls-code-loop、loop-convergence-recording:**不影響。
- **新增殘留:**答「無」,編排者已確認 `residual-index.json` 沒有差異。

## 三問
1. **原問題的修復效果:**上表 15 處改壞全紅,等於各修補有行為證據。沒有修前版本的對照跑,所以「修前紅、修後綠」沒有驗。
2. **修補處的正常、錯誤與相鄰呼叫路徑:**
   - 九個邊界驗過仍成立:正常長度的 spec-freeze `--out` 照常凍結、`_SS_QUIET` 原值還原、`KeyboardInterrupt` 往上丟、剛好等於上限(1 MB)不刪、中文 85/86 字的位元組邊界、整條路徑 1023/1024 位元組邊界、2000/2001 筆密鑰、真 gitleaks 的 UTF-16 路徑,以及 50/51 筆必答(僅密鑰組)。
   - 已確認 `_review_reports_out_too_long` 在 `--out` 為 `/` 時不崩。
3. **新發現同一案例的修前與修後:**上面三條發現都是測試缺口,沒有找到修補造成的回歸。我沒有跑修前版本,所以歸因都標未判定。

## 未驗範圍
- 沒有切到修前版本 e583c8c64 跑同一批案例。
- 第 4 項本案特定鏡頭挑了 8 處以上,全部紅。但「路徑段超長原因句」只測了 `_repo_walk_lstat` 的讀端;寫端 `too_long_missing=False` 預設值沒有單獨改壞。
- 沒有跑大型輸入(10 萬筆以上)的記憶體量測;`t_evidence_pack_cut_keeps_most` 已涵蓋 6 萬與 10 萬筆的時間。

我只刪了自己那層 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/邊界-sonnet`,刪完 `資源-sonnet` 仍在。

最高嚴重度:minor
