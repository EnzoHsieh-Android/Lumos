severity: minor

## 結論

這一輪修補沒有找到能走過守衛的洞。有一條縱深防禦類的推論,標 minor。本席只做了讀碼與跑現有測試,沒有另寫實驗。

## 發現

### C1 壓縮指令判「最新一輪還在引用」是逐字比對路徑,大小寫不同的寫法會漏掉
severity: minor
blocking: 否
引句:「return [r for r in rows if any(isinstance(r.get(k), str) and nfc(r[k]) == rel for k in _EVIDENCE_XZ_PATH_KEYS)]」
- 位置:`scripts/lumos:1670` 的 `_evidence_xz_refs`,被 `_evidence_xz_scope` 用來擋「最新一輪引用它」和「判定輪引用它」。
- 攻擊路徑(推論,沒實跑):
  - 誰:在大小寫不分的檔案系統(macOS 預設)上照常操作的使用者或 AI。
  - 從哪:某一輪的 `canary record --snapshot` 把路徑打成與舊輪不同的大小寫。`_ledger_rel_path` 只做 `resolve()`,不統一大小寫。
  - 送什麼:對舊輪那份快照下 `lumos loop evidence-xz`,參數大小寫與舊輪帳列一致。
  - 拿到什麼:最新一輪的帳列字串不等於 `rel`,所以「最新一輪引用拒壓」沒觸發。實際上是同一個檔,於是最新一輪還在讀的快照被壓掉。
- 後果有限:讀側在原檔不在時會讀 `.xz` 並照指紋驗,不會讓閘誤過。這一步只是破壞了「最新一輪原檔不壓」的規則。判定輪那條擋法同理。
- 歸因:未判定。比對寫法在修補前後同為 `nfc(r[k]) == rel`,這次修補沒動它,像是原有漏查;但我沒在修前版跑,證據不足。兩版查證命令也沒跑,因為需要大小寫不分的檔案系統與手造帳列。

## 已驗主張(配對案例)

**repair 側(第 1 輪各組)**
- 在凍結樹(HEAD 3eb2f654d)跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k evidence_xz`,結果 165 passed、0 failed。涵蓋 G1 到 G6 的新測試,以及壓縮指令的收與拒、解壓炸彈、讀側 `_prov`、處置閘同判定等既有測試。這只證明現有測試通過,不證明問題已解決。
- 修前版沒另外跑,各組的「修前紅」未判定。

**preserve 側**
- 讀碼確認 `_evidence_xz_one` 的順序沒變:記憶體驗證、原子寫入、落盤、磁碟讀回驗、刪原檔、記事件。任何一步失敗,原檔都在。
- 改成逐塊壓縮後,指紋是邊讀邊算,壓縮的位元組與算指紋的位元組是同一份。讀檔中途被改,最後的解回指紋對不上 `want`,不會寫入錯的 `.xz`。
- 壓縮中途按 Ctrl-C:`except Exception` 不攔 `KeyboardInterrupt`,此時還沒寫任何檔。寫入階段的暫存檔由 `_write_bytes_atomic` 的 `except BaseException` 清掉。
- 在 `unlink(p)` 與 `_loop_gov_mark` 之間被中斷:只剩 `.xz`,重跑印「已壓過」。沒有守衛被走過。
- 原檔與 `.xz` 並存、`.xz` 被換成內容不同但解得開的檔:`_xz_matches()` 照帳上指紋驗,不符就回 rc2,兩份都不動。
- 讀側 `_snapshot_read` 現在經 `_evidence_xz_sibling`,判法與原本的 `lexists` 相同:原檔在就只讀原檔。
- `_golden_rows_parse` 三處共用:元素不是字串或不是物件的列一律判 None。壓縮指令對這種列拒壓,回放判 golden 損壞,完整性檢查略過它。原本第 ③ 步的 `except ValueError` 接不到 `TypeError`,現在不會崩。
- `_replay_blob_is_xz`:blob 先用 `[0-9a-f]{40,64}` 驗過,再交給 `git cat-file blob`,沒有選項注入。`Popen` 在 `with` 內讀 6 位元組後 `kill`,由 `__exit__` 回收。
- 新增的訊息:`_evidence_xz_failed` 經 `_out_clean`。`_EVIDENCE_XZ_JUDGE_HINT` 是常數,不含外來文字。
- 技能文件與訊息裡的凍結指令是常數 `_EVIDENCE_FREEZE_DIFF_CMD`。pathspec 帶引號,`<merge-base>` 是佔位符,照貼不會執行不可信的東西。
- 三類逐項:
  - ①提示注入:已看,無新增路徑。
  - ②讀寫與執行越界:已看,無。寫入路徑都經 `_spec_freeze_out_parts` 與 `_write_refusal_reason`(符號連結、非一般檔、nlink)。
  - ③一步繞過:只有 C1。

**未驗範圍**
- 沒在大小寫不分的檔案系統上實跑 C1。
- 沒跑 `-k loop_replay`、`-k gov_stats`、`-k loop_next` 的 preserve 子集。
- `LUMOS_SKIP_*` 沒實跑。
- 修前版(bb3fa69b8)沒另開 worktree 對照。

最高等級:minor
