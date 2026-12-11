severity: clean

我在 r2 的程式修補差異裡沒找到新的錯誤。本輪沒有 finding。

## 已驗主張(附證據)

**1. 原問題的修復效果**
- 我在固定版本 3eb2f654d 的工作樹跑了三組測試,全過:
  - `-k evidence_xz`:165 過 0 敗。
  - `-k gov_stats_loop_close`:3 過 0 敗。
  - `-k loop_close_kinds`:9 過 0 敗。
- 這三組涵蓋 behavior-cases 的 G1 到 G6,各條都有對應的新測試。
- 我另外逐行讀過修補的程式差異:
  - `_golden_rows_parse` 是三個呼叫端共用的解析。回放完整性檢查略過解不出來的列。回放重算遇到這種列判 golden 損壞。壓縮指令判判定輪遇到這種列拒壓。三處的結果和原本各自的寫法一致。元素不是字串的列原本在回放重算會丟 TypeError,現在改判損壞。
  - `_replay_blob_is_xz` 只讀 blob 開頭 6 位元組,然後 kill、關掉 git,不整份讀進來。blob 不是 40 到 64 位十六進位字串、git 叫不起來(OSError)時都當成「不是 xz」。這個結果只影響訊息措辭,不影響判紅。
  - `_evidence_xz_one` 改成原檔逐塊讀,同一趟算指紋並餵給壓縮器。旁邊已有 .xz 時不建壓縮器。指紋不符照舊回 rc2 且不寫任何檔。壓縮、驗證、原子寫入、落盤、讀回驗、刪原檔的順序沒變。
  - 旁邊本來就有的 .xz 在落盤或讀回失敗時不會被刪。只有這次新寫的 .xz 才會被刪。
- 治理統計把 `evidence-xz` 事件排除在結案分母外,其他不算關門的事件(例如重凍)算法不動。`_loop_gov_mark` 寫出的 `design-loop` 事件種類,只有該統計用「沒有 converged 就算人裁放行」的邏輯,沒有別的讀者受影響。

**2. 修補處的正常、錯誤、相鄰呼叫路徑**
- 原檔存在或不存在、旁邊 .xz 存在或不存在、兩份都在、兩份都不在,我逐一對照過分支。`_evidence_xz_sibling(p) is not None` 和修前的 `not has_raw` 判法等價。
- 失敗路徑:
  - 讀原檔出 OSError 或 MemoryError 時回 rc1,沒有動任何檔。
  - 「沒壓完:」(rc1,已動手但失敗)和「擋下:」(rc2,規則拒收)現在能從訊息開頭分開。
- 排除卷證資料夾的凍結 pathspec,我在 repo 實跑了 `git diff f8849f0e0..HEAD --stat -- ':/' ':(top,exclude)governance/review-reports/'`。它能正常運作,輸出 16 個檔,不含卷證資料夾。

**3. 同一案例在修前與修後**
- 我沒有另外建立能在修前翻紅的重現。理由是沒有找到 finding,新測試的修前紅燈是作者的主張,我沒獨立驗過。
- 歸因:未判定,因為沒有 finding 可歸因。

## 未驗範圍
- 沒有跑 `-k loop_replay`、`-k loop_next`、`-k gov_stats` 的完整子集,也沒有跑全套(不准)。
- 沒有對 200 MiB 以上的大檔實測記憶體峰值和耗時。
- 沒有逐條判 pitfalls 清單的 claims。
- 圖譜固定席節點(含 `guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle` 等 ★INVARIANT★)只看了標題,沒有逐條比對。差異動的是壓縮、回放、統計三塊,沒碰這些節點宣稱的 guard kill、綁定測試閘、reinject。
- 「這次新增的殘留」段說算不出來,我沒有去翻殘留索引和治理帳。
- 小提醒(未升等級,沒有重現):回放的壓縮檔 blob 提示只看 `git_blob` 是不是 xz 檔頭,不看目前原檔在不在。凍結時記的是 .xz blob、之後有人又放回被改過的原檔時,提示會說「記的是壓縮檔」。判紅結果本身正確,只有訊息措辭可能不準。

最高等級:clean
