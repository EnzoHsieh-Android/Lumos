severity: minor

## 五問

1. 這是第二種寫法,該用 `_nh_git`。同一區的測試要下 git 指令,一律走 `_nh_git(root, …)`(`/Users/enzo/harness/lumos-evidence-base/scripts/test_lumos.py:78274`)。用法例子:`_evp_head`(199004)、`_evp_repo` 的 `_nh_git(root, "branch", "-M", "main")`(199029),以及 `t_lens_evidence_pack_accepts_narrower` 裡的 `_nh_git(root, "checkout", "-qb", "s2", a)`(199371)。`t_lens_evidence_pack_missing_note` 全函式裡只有修補加的這一行直接用 `subprocess.run(["git","-C",…])`。`_nh_git` 也已經包了 `-C str(root)` 和 `capture_output`。唯一差別是它不帶 `check=True`,所以建分支失敗時不會立刻報錯。
2. 一致,沒有同一件事兩種講法。新說明「base 不必在主線上,但要跟主線找得到分岔點」,跟 `HELP_WHEN["evidence-pack"]` 的「只要跟主線找得到分岔點」同一個意思。`_EVIDENCE_PACK_RANGE_WHY` 的各條也是「算不出範圍起點跟主線的分岔點」。派工鏡頭自己的說明(`lumos:107782`)仍寫「base 必須在主線歷史上」,那是另一個指令,而且規則本來就不同,不算打架。
3. 這是專案裡第一個繞過 `_trusted_decl_ref` 直呼 `_lens_trusted_ref` 的呼叫端。其他呼叫端(`lumos:49620`、80122、81962、88166、89737、96140、96270)全走 `_trusted_decl_ref`,只有 `_trusted_decl_ref` 自己(79804)呼叫底層那支。作者的理由成立:`_trusted_decl_ref` 會把原因碼轉成說明文字,沒主線時還會退回讀起點(或給 None)。證據包要的是分岔點本身,第三格要用它判斷起點在不在主線上,還要用 `no-common-ancestor` 分出淺層複製。`_lens_trusted_ref` 本來就回 (版本, 原因碼),所以這是用它設計好的介面,不是重寫一套。原因碼表 `_EVIDENCE_PACK_RANGE_WHY` 是照 `_TRUSTED_REF_WHY_*` 的放法另立一份,註解也說明了為什麼不重用 `_TRUSTED_REF_WHY_EVIDENCE`。
4. 專案裡已有同樣的做法:`_lens_evidence_doc` 回 `(code, doc, _got)` 三格,`_lens_evidence_read` 是在它外面再多回一格給組字函式用,這裡延續同一種寫法。`_lens_evidence_text(doc, narrow=None)` 的選填參數預設不改輸出,註解也寫明「不給時逐字相同」,所以舊呼叫端不受影響。祖先判斷沿用既有的 `_lens_git(root, "merge-base", "--is-ancestor", …)`(`lumos:86250`),形狀檢查用既有的 `_LENS_SHA_RE`(85683),都沒有自己重寫。`_lens_evidence_narrow_lines` 是從原本內嵌的字串抽出來的小函式,沒有跟既有工具重複。
5. 一致。新那條 `PITFALL:` 帶 `[出處:]`、`[根因:]`、`[修法:]`、`[test:]`,符合 PITFALL 必有的鍵(出處、根因,加 test/repro/防回歸三選一),順序也跟同一篇既有的 PITFALL 行相同。`[出處:代碼審 code-證據包起點不必在主線 第一輪正確性席]` 的寫法,和第 34 行的 `[出處:代碼審 code-CSharp問題單輸出批 r2]` 同一類。

## a1 新測試用裸 subprocess.run 開分支,沒走既有的 _nh_git
severity: minor
blocking: 否 同區已有現成輔助,只是寫法不統一,不影響測試判定。
引句:「subprocess.run(["git", "-C", str(root), "branch", "evp-s14-mid", h1], check=True, capture_output=True)」
- 既有做法在哪(file: `/Users/enzo/harness/lumos-evidence-base/scripts/test_lumos.py:78274`):`_nh_git(root, "branch", …)` 已包好 `-C`、`capture_output`。同區 `_evp_repo`(199029)和 `t_lens_evidence_pack_accepts_narrower`(199371)都這樣用。這份 diff 在同一函式的 199996 行改成裸 `subprocess.run`,是同一件事的第二種寫法。建議改成 `_nh_git(root, "branch", "evp-s14-mid", h1)`。要保留建失敗就報錯的行為,可以在後面加一道斷言檢查 returncode。

整份看下來,除了 a1 沒有其他要列的。第 3 問的繞過是用底層函式本來的設計,理由成立,不另列。
