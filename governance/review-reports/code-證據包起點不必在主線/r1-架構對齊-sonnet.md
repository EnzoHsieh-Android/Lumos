severity: clean

## 四問

1. **直呼 `_lens_trusted_ref`**:成立。
   - 讀碼找到的呼叫端:`_lens_trusted_ref`(`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79776`)原本只被 `_trusted_decl_ref`(`:79799`)呼叫。`_trusted_decl_ref` 的外部呼叫端有 `:49620`、`:80122`、`:81962`、`:88166`、`:89737`、`:96140`、`:96270`,全都走包一層的那支。
   - 所以這是專案裡第一個直呼底層的外部呼叫端,但不算引入第二種做法。
   - 作者的理由成立:`_trusted_decl_ref` 回的是 `(版本, 說明文字)`,不回原因碼。這裡要分辨 no-common-ancestor 和其他失敗,才能決定要不要改查淺層。從文字反推原因碼更糟。
   - `_lens_trusted_ref` 的 docstring 寫「怎麼處置統一在 `_trusted_decl_ref`」,與此處直呼有點出入。這只是文字上的小出入,不是做法衝突。
   - 這裡「回傳是擋下」而不是「退回預設」,跟那幾支「讀宣告」的語意不同,理由也站得住。

2. **`_EVIDENCE_PACK_RANGE_WHY` 與淺層判法**:
   - 形狀一致。它也是原因碼對中文說明的 dict,放在使用它的函式前面。鍵沿用 `_lens_trusted_ref` 的 no-mainline、no-common-ancestor、git-failed,另加 shallow。
   - 既有的 `_TRUSTED_REF_WHY`、`_TRUSTED_REF_WHY_ROLE`、`_TRUSTED_REF_WHY_EVIDENCE`(`:89719`)、`_TRUSTED_REF_WHY_SKIP`(`:96059`)、`_TRUSTED_REF_WHY_SRCSET`(`:96174`)也是這種形狀。
   - 作者說明了不重用 `_TRUSTED_REF_WHY_EVIDENCE` 的理由:那份講「開關退回預設」,不適用於擋下。這成立。
   - 淺層判法與既有寫法一致。`_git_is_shallow(root, timeout=20)` 搭配 `except subprocess.TimeoutExpired` 的寫法,跟 `_drift_born_env_err`(`:75480`)完全相同,連 `import subprocess as _sp` 的寫法也一樣。

3. **三格回傳、`narrow` 參數、祖先判斷**:
   - 專案內已有同類做法。`_lens_evidence_doc` 回三格 `(code, doc, got)`。`_review_basis_pack`(`:24753`)也回三格,多的那格同樣給下游用。三格是既有的一種做法。
   - `_lens_evidence_text` 加選填參數,不給時輸出逐字不變,測試 `:199392` 有驗。
   - `_lens_evidence_narrow_lines` 是小的組字函式,沒有重造任何既有工具。
   - 祖先判斷用的是 `_lens_git(root, "merge-base", "--is-ancestor", ...)`,檔內已有十幾處同樣用法(例如 `:61854`、`:85739`、`:24750` 用的 `ctx.git_rc`)。
   - 形狀檢查用既有的 `_LENS_SHA_RE`。記帳端 `_review_basis_pack_range` 刻意用 40 碼 `fullmatch`,但註解已寫明那是計劃範圍 2 的取捨,派工端沿用 `_LENS_SHA_RE` 與派工端其他呼叫一致。
   - 失敗代碼沒有新增,一律歸到既有的 `range_mismatch`,只改了 `_LENS_EVIDENCE_FAIL_REASONS` 的措辭。

4. **測試輔助**:同一種寫法。
   - `_evp_side_repo`(`test_lumos.py:199242`)包 `_evp_repo(cfg=cfg)`,再用 `_nh_git` 和 `_evp_change` 建分支提交,沒有重造既有輔助。
   - `_evp_tips` 是新增的 stderr 篩選小函式,同區原本沒有對應的,不重複。
   - 測試裡的 `_evp_pack`、`_evp_doc`、`_nh_git` 都是沿用,沒有另寫一套。

整份 diff 沒有跨層直呼,也沒有自寫既有的小工具。

LUMOS-LENS 這次沒附固定席節點,所以沒有節點可逐條對照。
