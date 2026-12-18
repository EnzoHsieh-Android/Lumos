severity: clean

這份修補和整份 diff 我都看過,沒找到會做出錯行為的問題。

## 已查過、無發現

**修補鏡頭(鏡頭 1)**
- 新案例守得住「檔頭兩端要是完整提交編號」的形狀檢查。我在臨時複製裡做了兩種改壞,`-k t_lens_evidence_pack_missing_note` 都紅(「檔頭起點是分支名」案例斷言失敗)。
  - 把形狀檢查整個拿掉:紅。
  - 只驗終點一端:紅。
- 新案例多建的 `evp-s14-mid` 分支沒有影響同一支測試後面的案例。拿掉檢查那次,後面的「剛好 1048576 位元組」等案例照常通過;單獨紅的只有新案例本身。
- 筆記新加的那條坑(證據包.md 的 PITFALL)說的是事實:舊案例選 git 本來就會拒絕的字串,拿掉形狀檢查測試會照綠;新案例改成 git 解得開的分支名。
- `pack_range` 的說明文字、`range_mismatch` 的原因句、`--evidence` 的說明,都和程式實際行為對得上。

**整份正確性(鏡頭 2)**
- `_lens_evidence_read` 的每個分支都讀過:
  - 兩端相同,第三格回 None。
  - 終點不同,記 `range_mismatch`。
  - 起點等於終點,記 `range_mismatch`。
  - 派工起點不是證據包起點的祖先(證據包比派工範圍寬、或在另一條分支上),記 `range_mismatch`。
  - 證據包起點不是終點的祖先(反向範圍),記 `range_mismatch`。
  - 檔頭起點不是完整編號,記 `range_mismatch`。
  - git 逾時或失敗,`_lens_git` 回 None,記 `range_mismatch`。
- 我另外對祖先判斷的兩條各別拿掉、以及拿掉 `db == dh` 判斷,各跑 `-k t_lens_evidence`,全部紅(有 `t_lens_evidence_pack_accepts_narrower`)。
- 回傳格數改成三格後,呼叫端都跟上了。搜過一次:`_dispatch_lens_evidence` 和測試裡的呼叫(約 199923、199927、200756、200758、200782 行)都用三格接。記帳端的 `_review_basis_pack` 走另一條路,不受影響。
- `_evidence_pack_range` 的 `no-base`、`no-mainline`、`no-common-ancestor`、`git-failed` 和淺層複製都有對應出口,失敗值仍是封閉集合(`base_not_mainline`)。
  - 起點是空樹或不存在的提交,會先被 `_git_commit_exists` 擋成 `git_failed`。
  - 把淺層分支拿掉,`t_evidence_pack_shallow_says_shallow` 紅。
  - 把第三格固定回分岔點(起點在主線上也回),`t_evidence_pack_branch_base_allowed` 紅。

**資料狀態五問(鏡頭 3)**
- 新舊互讀:舊證據包兩端相同時走原路,輸出逐字相同(S8)。窄範圍是新增能力,舊版 lumos 讀它只會記 `range_mismatch`,是安全的失敗方向。
- 寫到一半:提醒行只在寫檔成功(`rc == 0`)後才印。
- 衍生資料、時間、不可逆:檔頭兩端是純字串,讀端自己重新驗形狀與祖先,沒有信任檔頭。

**資源(鏡頭 4)**
- 新加的 git 呼叫都有逾時上限:`_lens_git` 預設 20 秒,淺層判斷 `_git_is_shallow` 帶 `timeout=20` 並接住 `TimeoutExpired`。失敗都歸成 `range_mismatch` 或 `git-failed`,沒有未接住的例外。

**已知取捨,不算發現**
- 「證據包起點與派工起點在不同分支」和「反向範圍」這兩種,證據包可以產出,但派工端一律擋成 `range_mismatch`。「反向範圍」從前就能在主線起點上產出,不是新增。
- 派工範圍如果直接是分支起點,`dispatch-lens` 本身仍會擋成 `base_not_mainline` rc4。這是計劃已明寫的取捨,手冊也寫了要用分岔點起算的派工範圍。

**圖譜固定席節點(鏡頭 7)**
- 這次沒有附固定席節點(鏡頭計算超時),沒有逐條可答,所以沒有「破壞節點合約」的判定,也沒有「這次新增的殘留」可答。

我在 `/tmp` 的臨時目錄和測試留下的 `gctl-run-8q7ib67l` 都已刪除。
