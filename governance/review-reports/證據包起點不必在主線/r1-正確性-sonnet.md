severity: major

## c1 預期值表 S5 要求證據包段含「終點編號」,照現有程式推不出來
severity: major
blocking: 是 因為實作者照表寫測試或實作,會驗一個程式永遠不產生的字串,只能硬改證據包段的文字格式,而這份設計明講不動格式。

- spec 位置:〈預期值表〉S5,「預期」欄。
- 具體輸入:S1 的 repo 加圖譜,先對 B..C 產出證據包,再執行 `lumos dispatch-lens B..C --json --evidence=…`。
- 照字面會怎樣:第一組要求 `evidence_text` 含證據包檔頭的終點編號,也就是 C 的完整編號。
- 查到的佐證:
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87933`(`_lens_evidence_text`)只組四樣東西:`_LENS_EVIDENCE_HEAD` 固定句、來源狀態列、密鑰命中小節、其他證據小節。
  - 每筆條目只印 `id source rule file:line`,沒有任何一處印 doc 的 `base` 或 `head`。
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87853`(`_LENS_EVIDENCE_HEAD`)也沒有提交編號。
  - 條目 id 是欄位雜湊,不是 head 編號。
  - 所以 S5 第一組的斷言推不出來。真正能判斷「有帶證據包段」的特徵是含 `[證據包]` 字樣、或含 `來源狀態:`。
- 其餘部分我對過,成立:
  - `_dispatch_lens_graph` 在 base 不在主線時回 4 並印 `{"lens_fail":"base_not_mainline"}`。
  - `_cmd_dispatch_lens_impl` 先算 `ev_text`,再經 `_lens_emit_with_extra(prefix=…)` 與 `_lens_merge_prefix`,在 rc 非 0 時仍把 `evidence_text` 放進 JSON。
  - 對照組成立:`_evidence_pack_config` 走 `_trusted_decl_ref`,讀的是 merge-base(B, main) 也就是 A 那版,A 寫 off 時 `ev_text` 回空字串。
  - 對照組要注意:此時 `not ev_text` 為真,直接走 `_dispatch_lens_graph`,輸出沒有 `evidence_text` 這個鍵(不是空值)。測試要寫成「不帶或為空」。

## c2 S3 要求「其餘斷言不動」,改完的既有測試會因同一個輸出檔衝突而紅
severity: minor
blocking: 否 實作者跑測試就會看到紅,不會做出壞系統,只是 spec 的指示字面上不成立。

- spec 位置:範圍 S3 括號。
- 引句:「這兩條斷言照新規則改寫,其餘不動。」
- 具體輸入:file: `/Users/enzo/harness/lumos-evidence-base/scripts/test_lumos.py:198573-198583`(`t_evidence_pack_range_edges`)先建 `side` 分支提交,再跑 `side..head`。
- 照字面會怎樣:
  - 新規則下 `side..head` 會成功並寫出 `_EVP_OUT`。
  - 同一個測試後面的 `{base}..{head}` 也寫同一個 `_EVP_OUT`。檔頭 base 不同,內容就不同,`_evidence_pack_write` 走 `_spec_freeze_out_ok` 會回 `out_conflict`、rc 2。
  - 於是後面「只改 README → rc0、寫檔」那條斷言會紅。
- 修法:要嘛改寫時換輸出檔名或事後刪檔,要嘛 spec 把這點寫明。
- 另一處:現有測試裡 `side..side` 是同一個非主線提交。新規則下它會落到 `empty_range`、rc 2,spec 的「兩端同一個分支提交」改寫預期要與此一致。孤兒分支那組是新增的,現有測試沒有。

## c3 S6 綁的既有測試驗不到「標準錯誤不多出提醒」
severity: minor
blocking: 否 S4 的對照組(範圍 A..C)已另外覆蓋「起點在主線上不印提醒」,只是 S6 的 `[keeps]` 宣稱比綁定的測試強。

- spec 位置:S6 條款文字。
- 引句:「標準錯誤不應多出提醒」
- 查到的佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/test_lumos.py:198523-198547`(`t_evidence_pack_fields_no_snippet`)只檢查 rc 0、檔頭 base 與 head、條目鍵集合、`--json` 那一行。`r.stderr` 只出現在失敗訊息裡,沒有任何斷言檢查它。
- 影響:如果有人把提醒改成無條件印出,S6 綁的測試仍綠,只有 S4 的對照組會紅。
- 這個測試也不會被這次改動影響:起點在 main 上,走的是新舊兩種寫法都放行的路徑。

## 其餘各節
- 〈為什麼〉對三個來源讀哪一版設定的描述:
  - 秘密掃描:`_ss_main` 的 `_ss_settings(repo_root, tip, base, mainlines, …)` 確實用終點、起點、主線三版。
  - 新增告警:`_lint_new_verdict` 確實是「設定讀工作目錄,`gate` 讀起點與終點兩版」。
  - 風險提示那一條(目標架構、原始碼集宣告讀分岔點)我沒逐行驗證。
- 範圍 1 與 `_lens_trusted_ref`:
  - 起點在主線上時,merge-base(b, ml) 等於 b,放行結果與現在的 `--is-ancestor` 一致。
  - 起點是主線上較舊的提交時也一致。
  - 起點在本機未推送、比 upstream 新時,現在回 4,改後放行並印「不在主線」提醒。這算放寬,但不危險。
  - 原因碼 no-mainline、no-common-ancestor、git-failed 都與 spec 的 rc 4 與訊息分類相容。
  - 空樹會先被 `_git_commit_exists`(`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:13185`)擋成 `git_failed`,走不到 `_lens_trusted_ref` 的 no-base,與 spec 描述一致。
  - 判斷順序(算不出分岔點先於空範圍)可保持。
- 實務隱患:新增告警欄的比較基準問題 spec 已自己標出。若分支在起點前把 gate 設成 off,證據包會顯示「沒檢查」列而不是假乾淨,所以不會誤導審查席。已讀,無其他發現。
- 掛鉤(`/Users/enzo/harness/lumos-evidence-base/scripts/hooks/claude/dispatch-lens-hook.py:410-413`)在失敗分支本來就讀 `evidence_text`,「回 4 仍帶證據包段」的既有行為屬實。
- 影響節點:Systems/證據包 管 1 支檔、0 條合約,這份設計不破壞其合約。起點可信度只影響宣告版本的讀取,不影響任何放行判定,所以計劃連結的 Issues 節點判「不影響」。

最嚴重的等級:major,blocking 1 條(c1);minor 共 2 條(c2、c3),blocking 皆為否。
