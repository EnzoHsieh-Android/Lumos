severity: major

**F1. 證據包呼叫的新增告警閘 `--worktree` 模式看不到 base..head 範圍,宣告的掃描命令也進不了白名單**
severity: major
blocking: 是 — 照字面實作,Semgrep 這個來源永遠記成沒檢查或零筆,S22 與 S6 的前提不成立。

1. 位置:〈範圍〉6 第二點、〈範圍〉1、S6、S22。
2. 問題:
   - 計劃要求 `evidence-pack <base>..<head>` 呼叫 `_lint_new_verdict` 的 `--worktree` 模式。
   - 該模式比的是工作樹對 HEAD,只看「這一回合碰過、還沒提交」的檔。
   - 輸入是已提交的範圍時,它回 `no-files`,理由是「沒有碰過、還沒提交的程式碼檔」。
   - 它的自動執行白名單寫死只收 `ast-grep scan ...`。專案宣告的 Semgrep 命令會被記成 `wt_rejected`,整體變成 `not-checked`,理由是「留給推送前閘」。
   - 判定範圍的 `--diff` 模式走另一條路,這條路沒有 `_LINT_WT_REG` 的子程序群組登記與 SIGTERM 收尾。所以 S6 說的「沿用」收尾,只有在不能用於範圍的模式才存在。
3. 重現:對任何已提交的範圍呼叫 `_lint_new_verdict(repo, None, worktree=True, since=...)`。它只讀工作樹,`diff_range` 參數被忽略。
4. 計劃沒寫:要另寫一條範圍模式的收尾與登記,或把白名單開給宣告命令。

引句:「用 `--worktree` 那種模式:在暫存工作樹跑、登記子程序群組、裝 SIGTERM 處理」

佐證:
- file: `scripts/lumos:46830` — `_lint_new_wt_verdict` 回 no-files 的訊息,與只看碰過檔的邏輯。
- file: `scripts/lumos:46473` — `_lint_wt_allow` 第一個詞不是 ast-grep 就拒絕。
- file: `scripts/lumos:48677` — `_lint_new_verdict` 的 `worktree=True` 直接轉去 `_lint_new_wt_verdict`,`diff_range` 不用。
- file: `scripts/lumos:46604` — `_LINT_WT_REG` 只在工作樹模式設定。

**F2. 「圖譜段上限改成總量減證據包段」做不到:快取裡的圖譜段已截到 24000 字,必答題已併入字串**
severity: major
blocking: 是 — 照 S10 實作會讓圖譜段的必答題被截,或總量超限。

1. 位置:〈範圍〉2、S10。
2. 問題:
   - 派工鏡頭快取與輸出的 `text` 已經是 `_lens_text_cap(_text, tail=_asks)` 的成品,最大 `_LENS_TEXT_MAX`,必答題接在尾端。
   - 快取命中時,現行程式是對整個 `text` 用 `tail=()` 再截一次(`scripts/lumos:78346`),不知道哪幾行是必答題。
   - 計劃要「圖譜段用 `_lens_text_cap` 的尾端保留、必答題不被截」,而且上限只剩 24000 減掉證據包實際用量。要這樣做,快取得分開存文字與 asks,快取格式要改。計劃的快取沒有這項改動,〈範圍〉2 還特別說「鏡頭快取照舊只存圖譜段」。
   - 計劃說整段總量不超過 `_LENS_TEXT_MAX`。但 `_lens_emit_with_extra` 還會再附 `role_text` 與 `arch_text`,這兩段不在算式裡。
   - `_lens_emit_with_extra` 現在是把 extra 接在圖譜輸出之後。「前置」要改人讀與 JSON 兩種路徑的拼法,而且 JSON 路徑只在 `rc==0` 才併入 `text`,rc 非 0 時證據包只在獨立欄位,計劃沒交代。

引句:「圖譜段的上限改成 `_LENS_TEXT_MAX` 減掉證據包段實際用掉的字數,整段總量不超過 `_LENS_TEXT_MAX`」

佐證:
- file: `scripts/lumos:78346` — 快取命中時用 `tail=()` 重截。
- file: `scripts/lumos:78479` — 截斷時 `tail=_asks`,成品存進快取。
- file: `scripts/lumos:78190` — `_lens_emit_with_extra` 先印原輸出再接 extra,且 `extra and rc == 0` 才併入 JSON `text`。

**F3. `file:` 依據與 `E` 編號的判法需要「這次改動範圍」與證據包內容,但 `canary record` 沒有範圍來源,證據包也沒規定記 base/head**
severity: major
blocking: 是 — S14 與 S12 在實作時沒有確定輸入。

1. 位置:〈範圍〉3、S12、S14,以及〈範圍〉1 的證據包欄位表。
2. 問題:
   - S14 要判「那一行是不是這次改動新增或修改的」,這需要 base..head。`canary record` 現有旗標沒有範圍參數(`--report`、`--snapshot`、`--spec`、`--reviewed` 都不是範圍)。
   - 計劃說沒帶 `--evidence` 時仍「照判其他三種依據」,此時連證據包也沒有。
   - 帶了 `--evidence` 時,證據包欄位只列來源、規則、檔、行、切片、編號、來源狀態、產生時間,沒說要記 base 與 head 的 sha。
   - 純刪除的改動中,被刪的行不在 head 版樹裡,`file:` 依據指不到,審查員只剩 E、`rule:`、`repro:` 三條路。這與「指改動以外既有程式」的目的相容,但計劃沒寫這種輸入的預期。
   - 若實作者自行從帳上的別處猜範圍,可能與派工範圍不同。

引句:「`file:` 要指 head 版樹裡存在的檔、行號在檔長內,而且那一行不是這次改動新增或修改的行」

引句:「生效後、`review_basis` 開著而記帳沒帶 `--evidence` 時,照判其他三種依據」

佐證:
- file: `scripts/lumos:93585` — `canary record` 的旗標清單,範圍不在其中。

**F4. S1 說證據包含產生時間、重跑才逐位元相同,但 `--out` 對內容不同的既有檔一律拒絕,重跑被擋**
severity: minor
blocking: 否 — 能靠先刪檔繞過,但計劃寫的流程與實際行為矛盾。

1. 位置:〈範圍〉1、S1、S4。
2. 問題:
   - 證據包裡有產生時間,所以同範圍重跑的內容必然不同。
   - 檔已存在且內容不同就拒絕,所以同一個 `rN-evidence.json` 重跑一定被擋。
   - 逾時的「沒檢查」狀態,唯一補救是重跑。補救要先刪掉卷證檔,或改用新的 N。
   - `spec-freeze` 的內容由提交決定、是確定的,不會遇到這個問題。「同 spec-freeze」不適用。

引句:「檔已存在而且內容不同就拒絕(同 spec-freeze)」

引句:「證據包應除產生時間外逐位元相同」

另外,「編號依出現順序加 `-2`、`-3`」沒規定來源輸出的排序。工具輸出順序不穩時,S1 的穩定性不成立。

**F5. `LUMOS-EVIDENCE:` 的掛鉤端介面與失敗原因代碼沒定義**
severity: minor
blocking: 否 — 實作者要自己補,計劃落地清單沒列到這些檔。

1. 位置:〈範圍〉2、S7、S8。
2. 問題:
   - 派工詞的標記是掛鉤讀的,不是 `lumos dispatch-lens` 讀的。掛鉤現有的標記正規式是 `^LUMOS-SPEC:\s*(\S+)\s*$` 這類,再轉成 CLI 旗標。
   - 計劃沒說要改 `dispatch-lens-hook.py`(也沒說 Codex 版)、沒說新旗標名。
   - 「證據包沒附上」與原因,依現行的 `_dispatch_lens_fail` 慣例必須是固定字彙代碼。`_LENS_FAIL_CODES` 目前沒有證據包相關代碼。
   - `<路徑>#<sha256>` 在 `\S+` 下遇到含空白的路徑會被截斷。

引句:「派工詞有 `LUMOS-EVIDENCE:` 那一行時,`lumos dispatch-lens` 讀那份檔、比對 sha256」

佐證:
- file: `scripts/hooks/claude/dispatch-lens-hook.py:30` — 標記正規式的現行寫法。
- file: `scripts/lumos:78275` — 失敗代碼是固定集合,新增要登記。

**F6. `gov --stats` 的誤報筆數沒有跟 token 一樣去重**
severity: minor
blocking: 否 — 只影響統計失準。

1. 位置:〈範圍〉4、〈範圍〉5、S24。
2. 問題:
   - 同一席同一份報告會記兩筆帳(留痕一筆,當載體再一筆),兩筆都帶 `--report`。
   - 依〈範圍〉4,每筆記帳都從報告讀出 `誤報:` 並寫進自己的 `false_positives`。所以同一條誤報被寫兩次。
   - 〈範圍〉5 只對 token 與折入數用「席名加報告 sha256」去重,誤報沒有。S24 的「3 筆」在這個輸入下會變成 6。

引句:「同一席同一份報告記了兩筆(留痕一筆、當載體一筆)時照 `_review_yield_round` 的做法以「席名加報告 sha256」去重」

佐證:
- file: `scripts/lumos:20364` — `_review_yield_round` 以 `(auditor, report_sha256)` 去重。

**F7. 密鑰命中的「有去向」標準前後不同:一處要求報成發現或寫 `誤報:` 行,另一處只問報告有沒有「提到」編號**
severity: minor
blocking: 否 — 只印不擋,影響收貨核對的準確度。

1. 位置:〈範圍〉4、S18。
2. 問題:
   - 派工詞的必答小節說每筆要「報成發現」或「寫 `誤報:` 行」。
   - 載體記帳印的清單是「沒有任何報告提到」。引句行、圍欄內、`依據:` 行出現同一編號,算不算提到,計劃沒定。
   - 〈範圍〉4 對 `誤報:` 另有「行首開頭、不在圍欄與引句行裡才算」的規則,但「提到」沒有對應的規則。
   - 實作者對同一輸入可以做出兩種結果。

引句:「把證據包裡沒有任何報告提到的密鑰命中編號印成一份清單」

**其餘已讀,無 finding**
- 範圍 1 的範圍檢查碼:`dispatch-lens` 的 empty_range 回 2、base_not_mainline 回 4,與計劃一致(`scripts/lumos:78325`)。已讀,無 finding。
- `_GOV_FIELD_TYPES`、`_report_reader`、`_FINDING_SEAT_SINCE` 與 `LUMOS_FINDING_SEAT_SINCE` 覆寫、`report-normalize --items`、`pitfalls --json`、`impact --json`、`HOOK_BUDGET`:都存在。已讀,無 finding。
- 〈不做〉、〈回退〉、〈依據來源〉、〈舊否決比對〉、〈審計修正紀錄〉:已讀,無 finding。
- 實務隱患的風險類:
  - 金流:計劃的「已排除」站得住。
  - 對外送出:密鑰不附切片,站得住。
  - 正式環境不可逆:帳欄不進閘,站得住。
  - 自我治理:閘不改,站得住。
  - 資源:只有 F1 處(範圍模式沒有收尾)不成立。
- 零筆證據、檔名含中文、同行多來源、行號 0:這些輸入的預期值,計劃有寫或已在驗收表涵蓋。
- 設計審固定席節點判讀:
  - `lumos-cli-lifecycle` 的 re-inject 不變量:本計劃不碰 CLAUDE.md 的 sentinel 區,不影響。
  - `design-loop` 的處置閘第五步:本計劃不改處置閘,不影響。
  - `bound-tests-gate`:新增條款的測試名由計劃綁定,既有綁定機制不變,不影響。
  - `測試假綠形態`:S6 這類睡眠命令加 SIGTERM 的測試需要前置斷言證明命令真的在跑,計劃沒寫,實作時要補,但不構成破壞。
  - `Issues/hook卸載殘留註冊`:F5 若改了掛鉤註冊面,要照該事故節點的卸載清單同步,計劃目前沒列。

總結:最嚴重等級 major,blocking 共 3 條
