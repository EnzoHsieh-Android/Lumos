severity: major

我在臨時 clone 裡改壞了 16 處實作,其中 12 處測試會翻紅,4 處照綠。這 4 處是下面的 F1、F2、F3、F4。

## Finding

### F1 父程序訊號遮罩沒解除,測試看不出
severity: major
blocking: 是
引句:「check("工單 6 父程序開完也解除了", not ({"SIGTERM", "SIGINT", "SIGHUP"} & set(res.get("PARENT", "MISSING").split(","))), str(res))」
- 位置:`scripts/test_lumos.py` 的 `t_lint_spawn_child_mask_clean`(`_SPAWN_MASK_CHILD`)。
- 它只在最後一個呼叫 `_ss_touched` 之後量一次父程序的遮罩。`_ss_touched` 自己會再擋一次、再解除一次,把前面 `_lint_spawn` 漏掉的遮罩一起清乾淨。
- 重現:
  - 把 `scripts/lumos` 的 `_lint_spawn` finally 裡的 `_lint_spawn_unmask(sigs)`(`scripts/lumos:49258`)改成 `pass`。
  - 跑 `python3.14 scripts/test_lumos.py -k t_lint_spawn_child_mask`。
  - 結果:`5 passed, 0 failed`,沒有任何一條紅。
- 失敗場景:`_lint_spawn` 開完程序後,父程序一直擋著 SIGTERM、SIGINT、SIGHUP,中斷處理器收不到訊號。
- 另兩處的解除沒有單獨驗過:argv 版、shell 版各自開完程序後的父程序遮罩,沒有各量一次。
- 對照:子程序側解除(preexec)的三條路(argv、shell、`_ss_touched`)各改壞一次,都翻紅(P1、P2、P3)。

### F2 `--evidence` 路徑段超長那半斷言沒有走到那一段
severity: major
blocking: 是
引句:「check("工單 5 --evidence 路徑段超長 → missing", code == "missing", str(code))」
- 位置:`t_evidence_too_long_segment_reason`。
- `_evp_repo()` 沒建 `governance/review-reports`。逐段 lstat 在第一段 `governance` 就回 `FileNotFoundError`,走到 `missing`,300 字元那一段根本沒被碰到。
- 重現:
  - 把 `scripts/lumos` 的 `_repo_walk_lstat` 裡的 `if e.errno == errno.ENAMETOOLONG: return True, None`(`scripts/lumos:81982` 附近)整段拿掉,只留 `return False, None`。
  - 跑 `-k t_evidence_too_long`。
  - 結果:只有 spec-freeze 那條翻紅(原因句變成「計劃路徑上有符號連結」)。`--evidence` 那條照綠,而 `--evidence` 與 spec-freeze 共用這支函式。
- 失敗場景:有人改壞超長路徑段的歸類,派工詞的 `--evidence` 側會說成「symlink」,測試抓不到。
- 這是驗收條款(工單第 5 項)的一半。

### F3 `_SS_QUIET` 離開時沒設回原值,測試看不出
severity: minor
blocking: 否
引句:「進出都把 _SS_QUIET 設回原值(證據包在同一個程序裡叫)。」
- 重現:
  - 把 `scripts/lumos` 的 `_ss_json_run` finally 裡的 `_SS_QUIET = prev`(`scripts/lumos:61995`)改成 `_SS_QUIET = True`。
  - 跑 `-k t_secret_scan_json`,結果 `42 passed`。
  - 再跑 `-k t_evidence_pack_s`,結果 `99 passed`。
  - 整套 `-k secret_scan` 跑到 900 秒逾時,沒跑完,所以這條沒有更廣範圍的結果。
- `scripts/test_lumos.py` 裡完全沒有 `_SS_QUIET` 這個字。
- 失敗場景:同一程序先跑 `--json` 再跑一般模式,後者的輸出與記帳全部被靜音。證據包目前呼叫之後沒有別的秘密掃描,所以現況沒有實際傷害,降為 minor。

### F4 其他缺口(都是覆蓋可以更完整)
severity: minor
blocking: 否
引句:「check("S19 設定 {label} → 當 on、一條警告講明」」
- 設定檔「git 讀不出」那條警告分支:把 `if st != "ok":` 改成 `if False:`,跑 `-k t_lens_evidence_pack_gate_off`,結果 `18 passed`。
- 截斷二分搜尋的邊界:
  - 把 `<= cap` 改成 `< cap`,`-k t_evidence_pack` 結果 `181 passed`。
  - 把容許量改成 `cap-40000`,`-k t_evidence_pack_cut` 結果 `8 passed`。
  - `t_evidence_pack_cut_keeps_most` 只驗「至少九成」,沒有剛好等於 1 MB 的案例。
- 命中沒有指紋(`fingerprint` 為 null)的情形:`_ss_json_hits` 會輸出 null,`_evidence_secret_source` 與去重鍵也會處理 null。新測試每筆 hit 都帶 `secret:` 指紋,這條路沒走到。
- `hits[].line` 在 `g["start"]` 不是整數時輸出 0,沒有測試。
- `_evidence_secret_source` 說 `KeyboardInterrupt` 不接、往上走,沒有對應測試。同檔的 `lint` 來源有,秘密掃描來源沒有。

## 改壞後會翻紅的(保護有效)
- `_ss_record_passed` 靜音出口:紅 4 條。
- `_ss_record_unchecked` 靜音出口:紅 7 條。
- `_ss_record` 靜音出口:紅 8 條。
- `_ss_state_save` 靜音出口:紅 2 條。
- `_ss_say` 靜音出口:紅 9 條。
- timeout 對映(`"timeout" if (e.timed_out or e.slow) else "error"`):紅。
- 指紋去重鍵:紅。
- 指紋排序鍵:紅。
- 密鑰 2001 筆截斷(`> _EVIDENCE_SECRET_MAX + 1`):紅。
- 開關讀 head 那一版:紅。
- preexec 解遮罩三條路(argv、shell、`_ss_touched`):各紅。
- 另兩項(`t_evidence_pack_out_write_guards`、`t_evidence_pack_run_returns_reg` 等)我沒各自改壞跑過,不下結論。

## 其他檢查
- `pthread_sigmask` 平台守衛:`t_lint_spawn_child_mask_clean` 用 `raise _SrcOnly`,沒有 `return`,符合要求。
- 規格預期值表 S17、S18 的每個輸入都有造出來,斷言也驗到狀態、帳不變、欄位集合。
- 預期值表以外,下面幾項我沒實跑:
  - `evidence_pack.gate` 在 `_evidence_pack_config(root, None)` 的預設。
  - 證據包 `--out` 在 spec-freeze 端的共用寫入檢查。這條只有 `_review_reports_write` 直接呼叫的測試,沒有 spec-freeze 端的案例。
- SIGTERM 一次、兩次的子程序真的消失:既有的 `t_evidence_pack_sigterm_reaps` 驗程序與暫存目錄。新增的只是補一條殘骸說明文字的斷言(`".lumos/lintbase-*" in se` 之類)。

## manifest(1 條 claims)
- `scripts/lumos:61989`,併發類:誤報。這個 repo 判範圍外,而且 `_SS_QUIET` 是單程序單緒的模組開關。

## 圖譜固定席
- 這次沒有附固定席節點(鏡頭計算逾時),派工詞說不用自己補算。我沒有逐條判節點。

## 清理
- 臨時 clone 與我造成的 14 個 `gctl-run-*` 紅燈現場都已用字面路徑刪掉。
- 臨時目錄的 `/var/folders/.../T/` 底下還有約 330 個 `gctl-run-*`,是別的會談的,我沒動。

最高嚴重度:major(F1、F2)
