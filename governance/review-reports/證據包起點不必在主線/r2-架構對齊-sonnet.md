severity: minor

## 四問

1. 設計大致重用既有做法,沒有另寫一套,但有兩處沒交代清楚。
   - 核證據包範圍:設計改的是既有的 `_evidence_pack_range`(`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:90012`),沒有另開新函式。記帳那頭的 `_review_basis_pack_range`(`scripts/lumos:24741`)早就是「祖先判斷回 0 才算、回 1 記 range_mismatch、其他記 git_failed」。設計〈範圍〉3 讓派工端向它看齊,方向一致。
   - 但記帳端把 git 失敗另記 `git_failed`。設計寫「回 1 或 git 失敗都照舊記 `range_mismatch`」,跟記帳端分法不同,而且沒說為什麼。派工端的失敗碼集合 `_LENS_EVIDENCE_FAIL_CODES`(`scripts/lumos:87839`)沒有 `git_failed`。
   - 算分岔點:直接叫 `_lens_trusted_ref`(`scripts/lumos:79676`),這是既有那一支,理由成立。它回的原因碼就是設計要的,外包的 `_trusted_decl_ref`(`scripts/lumos:79699`)只回說明文字。`_evidence_pack_config`(`scripts/lumos:89615`)已經是走 `_trusted_decl_ref` 的呼叫端,兩邊分工合理。
   - 判淺層:用既有 `_git_is_shallow`(`scripts/lumos:13196`),沒有另寫。但既有呼叫端都傳 `timeout=`:`scripts/lumos:75380` 傳 20 並接 `TimeoutExpired`,`scripts/lumos:12310` 傳剩餘預算並轉成自己的逾時例外。設計沒寫逾時怎麼處理。不傳的話,這個呼叫會是唯一沒有上限的。
   - 擋下時印說明與失敗值:沿用 `_evidence_pack_range` 的 `fail(code, msg, rc)` 與既有的 `base_not_mainline`,沒有新增失敗值。
2. 證據包段由 `_lens_evidence_text(doc)`(`scripts/lumos:87946`)組成。開頭是 `_LENS_EVIDENCE_HEAD`,外來字串經 `_lens_evidence_name` 跳脫,工具寫死的指示句放在注入框外。
   - 設計「開頭說明後面多一行」的位置對得上,而且是工具寫死的字。
   - 但這支只收 `doc`,沒有派工範圍。要判斷「比派工範圍窄」得多傳參數,或由 `_lens_evidence_read`(`scripts/lumos:87899`)多回一個值。設計沒寫。
   - 短編號若取自 doc 裡的 base 和 head 字串,算外來字串,要過 `_lens_evidence_name`。取自解析後的完整提交編號就不必。設計沒指定。
   - 產證據包時的「提醒:」行,對得上既有慣例(`scripts/lumos:88053` 附近的 `print(f"提醒:{w}", file=sys.stderr)`)。
3. 同類的「原因碼對說明文字」是模組層常數字典,鍵是原因碼:`_TRUSTED_REF_WHY`、`_TRUSTED_REF_WHY_ROLE`(`scripts/lumos:79664-79672`)、`_TRUSTED_REF_WHY_EVIDENCE`(`scripts/lumos:89597`),另有 `_SKIP`、`_SRCSET` 兩份。設計只說「四句另寫」,沒說放在哪。若就地內嵌在 `_evidence_pack_range` 裡,會是第二種放法。另外「淺層」不是 `_lens_trusted_ref` 的原因碼,得多一個鍵。
4. 命名沒有完全一致。
   - 證據包本體的測試是 `t_evidence_pack_*`,派工端附證據包的測試是 `t_lens_evidence_pack_*`(例:`t_lens_evidence_pack_first`、`t_lens_evidence_pack_gate_off`)。
   - 設計的 `t_evidence_pack_branch_base_lens_attaches` 和 `t_evidence_pack_lens_accepts_narrower_pack` 都在測派工端,卻用 `t_evidence_pack_` 開頭,跟既有分法不同。
   - 改寫既有 `t_evidence_pack_range_edges` 是對的,現有斷言正是要翻的行為。

## a1 派工端的範圍不符說明句沒列入同步
severity: minor
blocking: 否 說明句變得不準確,不影響行為判定
引句:「`_lens_evidence_read`,同一個家)從「檔頭兩端等於派工範圍兩端」放寬成「終點相同,而且起點相同、或派工範圍的起點是證據包起點的祖先」」
- 既有做法在哪:`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87849` 的 `range_mismatch` 說明寫「base、head 跟這次派工的範圍不同」。`t_lens_evidence_pack_missing_note` 守這張表的鍵集合。
- 設計哪裡不一樣:〈範圍〉4 的說明同步清單沒有列這一句。放寬後它會講錯。
- 建議:把 `_LENS_EVIDENCE_FAIL_REASONS["range_mismatch"]` 加進同步清單,改成「終點不同,或起點不在派工範圍內」。

## a2 擋下四句沒指定放哪,且淺層不在既有原因碼裡
severity: minor
blocking: 否 只是放法不一致,還沒寫程式
引句:「擋下的說明四句另寫,不用既有那份講「開關退回預設」的說明文字」
- 既有做法在哪:`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79664`、`:79669`、`:89597`、`:95864`、`:95979` 都是以 `_lens_trusted_ref` 原因碼為鍵的常數字典。
- 設計哪裡不一樣:不用 `_TRUSTED_REF_WHY_EVIDENCE` 的理由成立,那份寫的是開關退回預設。但另寫的四句沒指定形式。
- 建議:再加一份同形狀的常數字典,鍵用 `no-mainline`、`no-common-ancestor`、`git-failed`,淺層另設一個鍵。失敗訊息從字典取,不要在 `_evidence_pack_range` 裡內嵌四個字串。

## a3 淺層判斷沒寫逾時處理
severity: minor
blocking: 否 既有呼叫端有現成寫法可照抄
引句:「`git merge-base` 回 1 時先用既有的 `_git_is_shallow` 看是不是淺層複製」
- 既有做法在哪:`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:75380` 傳 `timeout=20` 並接 `_sp.TimeoutExpired`;`scripts/lumos:12310` 傳剩餘預算。
- 設計哪裡不一樣:沒寫傳不傳 `timeout`、逾時算什麼。
- 建議:照 `:75380` 的寫法傳 `timeout` 並接 `TimeoutExpired`,逾時歸「git 失敗」那一句,不要讓它擋住或沒上限。

## a4 派工端放寬時把 git 失敗併進 range_mismatch,跟記帳端分法不同
severity: minor
blocking: 否 理由未寫明,但後果只是原因碼比較粗
引句:「祖先判斷回 1 或 git 失敗都照舊記 `range_mismatch`、不附」
- 既有做法在哪:`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:24751` 回 1 記 `range_mismatch`,其他記 `git_failed`。派工端現有碼集(`:87839`)沒有 `git_failed`。
- 設計哪裡不一樣:兩個讀取端對同一種 git 失敗給出不同原因碼。
- 建議:二選一。要嘛在設計裡寫明「派工端失敗碼是封閉集合,不新增」作為理由;要嘛兩端對齊。

## a5 開頭多一行的資料來源與傳參沒定
severity: minor
blocking: 否 屬實作細節,沒有跨層直呼
引句:「這份證據包只涵蓋哪一段(兩端短編號)、比派工範圍窄、新增告警那一欄拿它的起點那版當比較基準」
- 既有做法在哪:`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87946` 的 `_lens_evidence_text(doc)` 只收 doc。外來字串走 `_lens_evidence_name`(`:87874`)。
- 設計哪裡不一樣:「比派工範圍窄」要知道派工範圍,現有簽名給不了。短編號從哪取也沒寫。
- 建議:寫明由 `_lens_evidence_read` 回出已解析的完整編號,再傳給 `_lens_evidence_text`。短編號用解析後的編號,或過 `_lens_evidence_name`,不要直接印 doc 裡的字串。

## a6 測試命名與派工端既有前綴不一致
severity: minor
blocking: 否 只是命名
引句:「[test:t_evidence_pack_lens_accepts_narrower_pack]」
- 既有做法在哪:`/Users/enzo/harness/lumos-evidence-base/scripts/test_lumos.py:199050` 的 `t_lens_evidence_pack_first`、`:199424` 的 `t_lens_evidence_pack_gate_off` 等,派工端一律 `t_lens_evidence_pack_*`。
- 設計哪裡不一樣:S5 的 `t_evidence_pack_branch_base_lens_attaches` 和 S7、S8 的 `t_evidence_pack_lens_accepts_narrower_pack` 都在測派工端,卻用證據包本體的 `t_evidence_pack_` 前綴。
- 建議:改成 `t_lens_evidence_pack_branch_base_attaches`、`t_lens_evidence_pack_accepts_narrower`。
