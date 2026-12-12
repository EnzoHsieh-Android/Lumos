severity: major

## 逐節結果

- 前言、〈白話〉、〈為什麼〉、PRIOR-ART:已讀,無 finding。
- 〈範圍〉1(證據包產生):有 finding 1、6。
- 〈範圍〉2(派工詞):有 finding 2、3。
- 〈範圍〉3(依據判讀):有 finding 7。處置提示的文字(minor 附理由放行、major 重現不到列 refuted-set)我對照 `_mr_applicable`、`_mr_major_errs` 讀過,與既有規則一致。
- 〈範圍〉4:有 finding 5。
- 〈範圍〉5:有 finding 4。
- 〈範圍〉6:有 finding 1、5。
- 〈範圍〉7、驗收條款內部交叉引用(S1~S24 與〈範圍〉編號):已核對,無壞引用。
- 預期值表:已讀,無 finding。
- 〈實務隱患〉:對外送出和金流的答法站得住。自我治理有 finding 8。資源那條有 finding 1。
- 〈回退〉、〈已裁〉、〈不做〉、〈舊否決比對〉、〈依據來源〉、REVISIT:已讀,無 finding。
- 圖譜固定席判讀:
  - `Systems/hook逾時預算`、`Issues/hook卸載殘留註冊`:不影響。計劃只引用 `HOOK_BUDGET` 的 60 秒與 0.7 倍內層(約 42 秒)這個事實,這點與程式相符,不改 `merge-claude-settings.py`。
  - `Systems/lumos-cli-lifecycle` 的 re-inject INVARIANT:不影響,沒碰 sentinel 與 CLAUDE.md 注入。
  - `Systems/bound-tests-gate`、`Systems/測試假綠形態`:不影響。新增測試是新條款綁新測試,沒動既有合約綁定。S11 要「同帳帶不帶 `basis_items` 判定相同」,這剛好是「現場走得到」的前置斷言型寫法。
  - `Systems/lumos-cli-read`:不影響。
  - `Systems/codex-harness`:不破壞既有合約,但有一個缺口,併入 finding 2(Codex 席拿不到證據包)。
  - `Systems/csharp規則包`:不影響。計劃寫明只跑專案自己宣告的命令,不預設接 Semgrep。

## findings

**1. 〈範圍〉6 指定用 `_lint_new_verdict` 的 `--worktree` 模式跑只看改動的掃描,但那個模式做不到**
severity: major
blocking: 是 實作者照做,Semgrep(d7)與 SIGTERM 收尾條款(S3、S6、S22)都無法達成,會做出一個永遠沒有 lint 證據的證據包。

1. 位置:〈範圍〉6 第二個子彈,以及〈實務隱患〉資源那條。
2. 問題:
   - `worktree=True` 走 `_lint_new_wt_verdict`,只看工作樹上「未提交、修改時間不早於回合起點」的檔。證據包要審的是已提交的 `<base>..<head>`,這個模式會回 `no-files`(「這一回合沒有碰過、還沒提交的程式碼檔」)。
   - 這個模式的自動執行白名單寫死,只允許 `ast-grep scan`,且 config 要在工具鏈根的 `configs/ast-grep/` 底下。專案宣告的 semgrep 命令會進 `wt_rejected`,不會被跑。
   - 它還要求 `.lumos/lint.json` 在 HEAD 且乾淨,而計劃同時說宣告可以寫在 `.lumos/lint-project.json`。
   - 範圍模式的 `_lint_new_verdict(repo_root, diff_range)` 才吃 base..head。SIGTERM 收尾(`_lint_wt_begin`、`_lint_wt_end`)是 `lint-new --worktree` 的 CLI 自己裝的,不隨 `_lint_new_verdict` 附帶,evidence-pack 得自己裝,計劃沒寫。
3. 引句:「在暫存工作樹跑、登記子程序群組、裝 SIGTERM 處理,被結束時收掉子程序與暫存檔」
4. 佐證:
   - file: `scripts/lumos:46735` 說明 `_lint_wt_pairs` 只收「這一回合碰過」的檔。
   - file: `scripts/lumos:46473` 的 `_lint_wt_allow` 只放行 `ast-grep scan`。
   - file: `scripts/lumos:46856` 判 `no-files`。
   - file: `scripts/lumos:46095` 的 `_lint_new_cli_worktree` 自己呼叫 `_lint_wt_begin`。

**2. 派工詞的 `LUMOS-EVIDENCE:` 行要靠 `dispatch-lens-hook.py` 解析,計劃完全沒列這支掛鉤,落點只寫 dispatch-lens**
severity: major
blocking: 是 照計劃只改 `scripts/lumos`,S7、S8 的行為在真實派工路徑上不會發生,Codex 席也拿不到證據包。

1. 位置:〈範圍〉2、S7、S8、〈實務隱患〉。
2. 問題:
   - `lumos dispatch-lens` 看不到派工詞,派工詞只有掛鉤讀得到。`main()` 只認 `LUMOS-IMPACT` 與 `LUMOS-SPEC` 兩種標記(`MARKER_RE`、`SPEC_RE`),其餘行忽略。
   - 要讓 S7 發生,必須改掛鉤:新增標記正規式、新增 `--evidence <路徑>#<sha>` 之類的旗標、傳給 `dispatch-lens`。計劃沒有這個旗標,也沒寫它怎麼傳。
   - 掛鉤是複製進使用者目錄的,兩邊版本錯開是常態。現有的退路(`_opt_flags = ("--role-cards", "--arch-target")`,遇到 rc2 空輸出就拿掉旗標重叫)不包含新旗標。新掛鉤配舊 lumos 會連圖譜段一起丟。
   - 失敗分支只轉 `role_text` 與 `arch_text`(`_extra_text`)。圖譜段 rc≠0 或逾時(rc2 空範圍、rc4 base 不在主線、rc5 逾時)時,證據包段與「證據包沒附上」說明都出不去,而大範圍恰恰最常逾時。
   - `cmd_dispatch_lens` 入口的 `if not role_cards and not arch_target` 直接走 `_dispatch_lens_graph`,只給證據包旗標時不會進 `_lens_emit_with_extra`。
   - Codex 路徑(`--claim`,SubagentStart)完全不讀派工詞標記。
3. 引句:「派工詞有 `LUMOS-EVIDENCE:` 那一行時,`lumos dispatch-lens` 讀那份檔、比對 sha256,把證據包段排在最前」
4. 佐證:
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:29` 與 `:30` 只有兩種標記正規式。
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:553` 組 argv。
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:569` 到 `:586` 是舊 lumos 拿掉選配旗標重叫的白名單。
   - file: `scripts/hooks/claude/dispatch-lens-hook.py:411` 的 `_extra_text` 只讀 `role_text`、`arch_text`。
   - file: `scripts/lumos:78170` 是入口的分支判斷。

**3. 「鏡頭快取照舊只存圖譜段」與「圖譜段上限縮小後尾端必答題不被截」兩句互斥**
severity: major
blocking: 是 實作者要嘛改快取格式(計劃說不改),要嘛拿已截好的文字再截一次而把必答題切掉,S10 會紅或寫成空殼。

1. 位置:〈範圍〉2 字數段、S10。
2. 問題:
   - 快取寫的是 `_dispatch_lens_graph` 算完的 `out["text"]`。它已經用 `_lens_text_cap(_text, tail=_asks)` 以完整 24000 字截過,並且把 `_asks`(`_LENS_DISP_ASK`、`_LENS_RESIDUAL_ASK`)接在尾端。快取只存合併後的文字,不存 `_asks` 清單。
   - 快取命中時走的是 `_lens_text_cap(_lens_visible(cached["text"]))`,沒帶 tail。計劃要的「圖譜段上限 = 24000 減證據包段實際用掉的字數」若在輸出時對這段文字再截一次,尾端的必答題會被截掉。
   - 角色段與目標架構段(`role_text`、`arch_text`)是接在後面、不在這個總量裡的。計劃宣稱的「整段總量不超過 `_LENS_TEXT_MAX`」目前就不成立,計劃沒說角色與架構段算不算進去。
3. 引句:「圖譜段照舊用 `_lens_text_cap` 的尾端保留,必答題不被截」
4. 佐證:
   - file: `scripts/lumos:78479` 到 `:78488` 把已截的 `_full` 寫進快取。
   - file: `scripts/lumos:78346` 是命中時的重截,沒有 tail。
   - file: `scripts/lumos:77403` 是 `_lens_text_cap` 定義。
   - file: `scripts/lumos:78190` 的 `_lens_emit_with_extra` 對角色與架構段沒有任何字數限制。

**4. S19 要讀「生效日前後各 90 天」,但 `gov --stats` 的資料窗口與欄位對映都做不到**
severity: major
blocking: 是 RETIRE-IF 要拿「上線前三個月」當對照,照 S19 實作出來,前一段在判定時點必然是「—」。

1. 位置:〈範圍〉5、S19、RETIRE-IF。
2. 問題:
   - `cmd_gov` 先用 `cutoff = today - since_days`(預設 `--since 90`)濾掉所有列,再交給 stats。上線滿三個月時,前 90 天整段早已在 cutoff 之外。計劃沒說要放大窗口或另讀帳。
   - canary 的 mapper 只輸出一組固定欄位,不含 `tokens`。新增的 `false_positives` 也不在裡面,所以 S24 的「依來源分」也讀不到。計劃只寫「登記進 `_GOV_FIELD_TYPES`」,那只是型別守門,不會把欄位帶進統計列。
   - `--tokens` 是選填。實帳 4526 筆席位列裡只有 1667 筆帶 tokens,中位數的樣本與「誰記了」有關。
3. 引句:「lumos 應以 `_REVIEW_BASIS_SINCE` 分前後各 90 天兩段印每席 token 中位數與折入數」
4. 佐證:
   - file: `scripts/lumos:19743` 的 cutoff 由 `since_days` 算出。
   - file: `scripts/lumos:19889` 在進 stats 前先濾列。
   - file: `scripts/lumos:19863` 到 `:19879` 是 canary mapper,沒有 `tokens`。
   - file: `scripts/lumos:93550` 是 `--since` 預設 90。
   - file: `docs/.canary-log.jsonl` 實測席位列 4526、帶 tokens 者 1667。

**5. 證據包呼叫 `secret-scan` 時,計劃只加 `--json`,沒處理它每次都寫治理帳與印人話輸出的副作用**
severity: minor
blocking: 否 不會讓證據包錯,但會把每次產證據包都記成一筆推送閘事件,污染 `gov --stats` 裡閘的數字。

1. 位置:〈範圍〉6 第一個子彈。
2. 問題:
   - 在 `csharp-sec-b`,`_ss_scan` 命中時會 `_ss_record(... "blocked"/"warned", hard=mode=="block")`,沒命中時記 `passed`,不分手動或推送前模式。
   - 它也印人話並回 rc1(命中)。照計劃「加 `--json`」直接實作,每次產證據包會寫一筆 hard 的 blocked 事件到治理帳。
   - 計劃寫「`secret-scan` 自己在推送前的判法不動」,但沒說證據包這條呼叫要不要記帳。
3. 引句:「替它加結構化輸出(新增 `--json`,只印規則、檔、行、提交前 8 碼與指紋),證據包讀這個」
4. 佐證:file: `csharp-sec-b:scripts/lumos:60839`(`_ss_record`)、`:60849`(`_ss_record_passed`)、`:61170` 附近的 `_ss_record(repo_root, "blocked"/"warned", ...)`。

**6. S1 要求證據包內含「產生時間」,但 `--out` 又規定「已存在而內容不同就拒絕」,同一範圍重跑必被拒**
severity: minor
blocking: 否 只是無法在同一個檔名上重產,但派工詞與帳都綁檔名與 sha256,等於必須換 rN 名稱重派。

1. 位置:〈範圍〉1、S1、S4。
2. 問題:
   - 裝完漏裝的掃描工具後重跑同一範圍,內容只差產生時間,就會被「內容不同」擋掉。
   - 計劃沒說產生時間要不要寫進檔,也沒給 `--force` 或覆蓋規則。
3. 引句:「證據包應除產生時間外逐位元相同」
4. 引句:「檔已存在而且內容不同就拒絕(同 spec-freeze)」
5. 佐證:file: `scripts/lumos:79464` 的 `cmd_spec_freeze` 以 `out_conflict` 擋內容不同的既有檔。

**7. 〈範圍〉3 的 `file:` 依據要判「head 版樹」與「這次改動新增或修改的行」,但記帳沒有可用的範圍來源**
severity: minor
blocking: 否 判讀本身不進任何閘(d6),頂多提示不準,但實作者得自己猜範圍。

1. 位置:〈範圍〉3、S14。
2. 問題:
   - `canary record` 的參數裡沒有範圍或 head 欄,只有 `--snapshot`(凍結 patch)與新增的 `--evidence`。
   - 沒帶 `--evidence` 時計劃說其他三種依據照判,但 `file:` 沒有範圍可比。
   - 修正輪(delta 輪)的 snapshot 只含增量。先前輪次新增的行會被當成「改動以外的既有程式」,對照檔依據就退化成「指到分支上任何一行」,正是 S14 要擋的。
3. 引句:「`file:` 要指 head 版樹裡存在的檔、行號在檔長內,而且那一行不是這次改動新增或修改的行」
4. 佐證:file: `scripts/lumos:93575` 到 `:93651` 的 `canary record` 參數表沒有 range 或 head。

**8. RETIRE-IF 的「折入數少三成」會被機制本身推低,偏差方向與計劃自己在別處批評的相同**
severity: minor
blocking: 否 只會讓撤除判斷失準,不會讓系統出錯。

1. 位置:RETIRE-IF、〈範圍〉3 處理提示。
2. 問題:
   - 計劃的處理提示叫編排者把沒依據的 minor「附理由放行」,放行的不算折入。機制運作正常的話,每輪折入數就會下降,而折入數降三成正是撤除條件之一。
   - token 對照也沒有校正改動大小。計劃〈白話〉自己說成本跟改動大小走。
3. 引句:「上線滿三個月後,每席 token 中位數沒有比上線前三個月低,或每個迴圈折入數的中位數比上線前三個月少三成以上」
4. 佐證:file: `scripts/lumos:41495` 附近 `_minor_release_check` 說明 minor 放行是既有、不計折入的去向。

總結:最嚴重等級 major,blocking 共 4 條
