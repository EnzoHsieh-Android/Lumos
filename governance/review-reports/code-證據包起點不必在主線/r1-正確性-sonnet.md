severity: minor

## c1 `evidence-pack` 的 `pack_range` 參數說明還寫「起點必須在主線歷史上」
severity: minor
blocking: 否 說明文字與新行為相反,會誤導使用者,但不會讓程式做出錯的事。
引句:「範圍,恰好 <base>..<head>,跟那一輪凍結 patch 相同(代碼審是 merge-base..HEAD 的完整範圍);base 必須在主線歷史上」
- `lumos evidence-pack -h` 印出的 `pack_range` 說明仍寫起點必須在主線上。改後起點只要跟主線找得到分岔點就放行。
- 計劃〈範圍〉4 明列要同步「`evidence-pack` 的指令說明」。`HELP_WHEN["evidence-pack"]` 改了,`add_parser` 之後這一行 `p.add_argument("pack_range", help=…)` 沒改。這一行在 patch 裡只是上下文行。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:107802`

## c2 `_lens_evidence_read` 的檔頭起點形狀檢查沒有被測試單獨守住
severity: minor
blocking: 否 拿掉這道檢查後行為仍然正確,只是少了一層防護,測試也看不出來。
引句:「not all(isinstance(x, str) and _LENS_SHA_RE.match(x) for x in (db, dh)) or dh != h」
- 我在複製出來的程式裡把這段改成只剩 `dh != h`,再跑 `-k t_lens_evidence_pack_accepts_narrower`。
- 只有「檔頭 base 不是字串」那條斷言變紅,錯誤是 `internal`。
- 「base 是 `-x`」那條沒紅。原因是 git 把 `-x` 當選項,`merge-base --is-ancestor` 回非 0,照樣記 `range_mismatch`。
- 所以「手造檔頭不會變成 git 參數」這個設計意圖,只有 `isinstance` 那一半被守住;`_LENS_SHA_RE` 那一半是多餘的防線。
- 另外 `_LENS_SHA_RE` 結尾是 `$`,能放過「完整編號加換行」。後面的 git 呼叫會失敗,結果仍是 `range_mismatch`,所以沒有實際壞處。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:88011`、`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:85683`

## 已查過、無發現
- **呼叫端**:`_lens_evidence_read` 只有 `_dispatch_lens_evidence` 一處呼叫,已改成三格。測試的呼叫端也都解三格。`_evidence_pack_range` 只有 `_evidence_pack_run` 一處呼叫,已改成三格。記帳端 `_review_basis_pack` 用自己的範圍核對,沒被牽動。
- **`_evidence_pack_range` 各分支**:
  - 起點比主線新:分岔點是主線頂端,放行並印提醒。
  - 起點就是分岔點:第三格回 None,不印提醒。
  - 起點在不相干的孤兒分支:rc4。
  - 起點是空樹:`_git_commit_exists` 先擋。
  - 本機沒有主線:rc4,訊息講「找不到」。
  - 淺層複製:`merge-base` 回 1 時才查 `_git_is_shallow(timeout=20)`,逾時歸 `git-failed`,沒有沒接住的例外。
  - `fork == b` 兩邊都是完整編號,比較成立。
  - 空範圍的判斷排在分岔點之後,先後順序與計劃一致。
- **提醒行**:只在 `rc == 0` 之後印。範圍被擋、輸出位置被擋、寫檔失敗都走不到。
- **`_lens_evidence_read` 各分支**:終點不同、檔頭起點等於終點、派工起點不是證據包起點的祖先、證據包起點不是終點的祖先,都記 `range_mismatch`。git 逾時或失敗(`_lens_git` 回 None)也歸 `range_mismatch`,沒有新增失敗值。
- **變異測試(都確實變紅)**:
  - 拿掉 `(db, dh)` 那組祖先判斷:`t_lens_evidence_pack_accepts_narrower` 的「另一條分支上的 Z」斷言紅。
  - 拿掉 `db == dh` 檢查:同一個測試的「檔頭 base 等於終點」斷言紅。
  - 拿掉淺層判斷:`t_evidence_pack_shallow_says_shallow` 的 S9 斷言紅。
- **新舊版本互讀**:證據包檔格式沒變。舊版讀新版寫的檔,只在兩端相同時能附,其餘走 `range_mismatch`,與舊版行為一致。新版讀舊版寫的檔不受影響。
- **資源**:`_lens_evidence_read` 多 2 次 git(單次逾時 20 秒,已有上限),`_evidence_pack_range` 多一次 `merge-base`。這是單人依序操作,沒有熱路徑問題。新 git 呼叫不吃 deadline,但原本的 `_lens_full_sha` 也不吃,屬既有形狀。
- **說明與行為**:`HELP_WHEN`、`--evidence` 說明、`range_mismatch` 原因句、`Systems/證據包`、手冊都與程式相符。唯一漏掉的是 c1。
- **圖譜固定席節點**:派工詞說這次沒附固定席節點(鏡頭計算超時),所以沒有節點可逐條判。
