severity: major

三問都以 `scripts/lumos` 為對照。以下對照的行號,是我在 repo 分支頂端用 `grep` 找到的。

### 另寫了一套改動行解析,既有的 `_notelines_parse_hunks` 就能用
severity: major
blocking: 是
引句:「照 hunk 標頭的行數跳過內容行(內容以 +++ 開頭的行不會被當成檔頭)」
依據: file: `scripts/lumos:58715`

- `_review_basis_diff_lines` 是第二套「照 `@@` 計數解析 `git diff --unified=0`」的程式。
- 既有的 `_notelines_parse_hunks`(約 58727 行)已經照 `@@` 計數走,連「`+++ x` 內容行不當檔頭」這個坑也處理了。它回傳每段的新行號與被加的行,可以直接推出新增或修改的行號。
- 既有的消費者是 `_kt_sit_hunks`(46485 行起),它先用 `_ns_diff` 取 diff,再交給 `_notelines_parse_hunks`。
- 新碼自己呼叫 `git diff`,沒帶 `_ns_diff` 釘住的參數,也就是 `_NS_DIFF_ARGS` 的 `--inter-hunk-context=0` 與 `--diff-algorithm=myers`。
- 新碼取路徑時用 `p[2:] if p.startswith(b"b/")`,依賴 `a/`、`b/` 前綴。`_ns_diff` 釘住了前綴,新碼沒釘。
- 計劃與程式註解都沒有說明為什麼不用既有那支。

### 另寫了一套 head 樹讀檔與大小上限
severity: major
blocking: 是
引句:「先 cat-file -s 判大小,超過 5 MB 回 "file_too_large";git 失敗回 None。依物件快取。」
依據: file: `scripts/lumos:55807`

- `_review_basis_ls` 與 `_review_basis_blob_lines` 手寫了 `ls-tree`、`cat-file -s`、`cat-file blob` 這個流程。
- 既有的 `_e2e_tree_blob`(55807 行)已經是「ls-tree 看在不在、先問大小再讀、區分暫時讀不出」。
- 問大小另有 `_nodehome_cat_sizes`(57715 行)。
- 新碼有一個合理的額外需求:要看模式,擋掉符號連結與子模組。但「問大小」那段可以直接重用。
- 計劃只寫「沿用 `_nodehome_git` 的逾時」,沒有解釋為什麼不用這兩支。

### 另立了一套截止時間機制
severity: major
blocking: 是
引句:「self.deadline = time.monotonic() + budget」
依據: file: `scripts/lumos:81425`

- `_ReviewBasisCtx.left()` 與 `git()` 自己算「剩餘預算並夾進單次逾時」,過期就丟 `_ReviewBasisBudget`。
- 既有的 `_git_timeout(deadline, cap)`(81425 行)與 `_secev_git_left`(10599 行)已經做同一件事:單次逾時取 cap 與剩餘秒數的較小者,沒時間就丟例外。
- `_secev_git_left` 的 docstring 還特別記了「原本在新碼複製了六處(r3 架構對齊席 A4)」。
- 這邊是第七種寫法。
- 要換的只是例外型別與 60 秒總預算。截止時間可以用 `time.monotonic()+60` 傳進既有函式。

### 證據包讀取複製了 `_lens_evidence_read` 的前半
severity: major
blocking: 是
引句:「讀檔三步照派工端(_lens_evidence_load:只收 governance/review-reports/ 底下」
依據: file: `scripts/lumos:83646`

- 重用的部分:`_lens_evidence_load` 與 `_sha256_bytes`,這兩支新碼都有呼叫。
- 複製的部分:`_review_basis_pack` 把 `_lens_evidence_read` 的 `rpartition("#")`、sha 正則、比對 sha、`json.loads`、dict 檢查、`format` 檢查整段又寫了一遍,只有範圍核對那一尾不同。
- 作者說明了範圍核對不同,這個理由是真的。
- 但相同的前半可以抽成「讀、驗 sha、解析、驗格式」的共用函式,兩邊各自接範圍核對。
- 新碼多回傳了讀進來的 sha,還多接了 `RecursionError`。
- 這條是 major 還是 minor,我不確定,交編排者裁。

### 開關讀法與同一份資料的 `evidence_pack` 開關不同
severity: minor
blocking: 否
引句:「讀工作目錄的 .lumos/config.json」
依據: file: `scripts/lumos:85241`

- `_review_basis_config` 照 `_note_lint_config`(13578 行)的樣子,讀工作樹的 `.lumos/config.json`。
- 它的同伴 `_evidence_pack_config` 處理同一份證據包資料,卻特地改讀可信那一版。原因是被審分支能自己把開關關掉(見該函式的 docstring)。
- 同一個函式 `_review_basis_after` 裡,兩種讀法並存:`show` 走可信版本,`review_basis.gate` 走工作樹。
- 這個開關只管留帳與提示、不擋,所以不算 major。但「照哪一個鄰居」的選擇值得說明。

### 印給人照貼的指令自己 import `shlex`
severity: minor
blocking: 否
引句:「where = shlex.quote(str(canary_log)) if canary_log else "docs/.canary-log.jsonl"」
依據: file: `scripts/lumos:468`

- 既有 `_sh_quote`(468 行)就是這個用途。
- 全檔也有不少地方直接用 `_shlex.quote`,所以這兩種寫法都有鄰居。
- 另外 `canary_log=None` 的預設與寫死的 `docs/.canary-log.jsonl` 退路,跟 `_render_gov_stats` docstring 寫的「鄰居慣例不給預設」不同,不過 `escapes=None` 也有預設。

### 原因代碼分兩張表,`bad_shape` 放在派工端那張
severity: minor
blocking: 否
引句:「bad_shape:記帳依據判讀核證據包形狀用(那份計劃範圍 2)」
依據: file: `scripts/lumos:83646`

- 判讀端專用的 `bad_shape` 被併進 `_LENS_EVIDENCE_FAIL_CODES`,但派工端從不會產生它。
- `git_failed` 與 `budget` 另放在 `_REVIEW_BASIS_REASONS`,註解明講「不併進來」。
- 同一類原因代碼,放法不一致。

---

### 問 1:分層與依賴方向
- **放的位置:對齊。**
  - 新函式集中放在 `_finding_seat_write_block` 後面、`cmd_canary` 前面,與鄰居同區。
  - `cmd_canary` 的接線也對:先跑 `_finding_seat_write_block`(22619 行),擋人的檢查過了才判讀,在 `_jsonl_append_verified` 之前寫欄位,寫帳之後再印提示。
  - 沒有跨層直呼,依賴方向單向(`cmd_canary` → `_review_basis_*` → 既有 git 與讀檔函式)。
- **不對齊的是上面三條「另寫」:** 改動行解析、head 樹讀檔、截止時間。

### 問 2:命名與錯誤處理
- **對齊的部分:**
  - 常數都用 `_REVIEW_BASIS_` 前綴,並且都有註解。
  - 生效日的環境變數寫法、首筆帳判定、推遲時留 `warned` 事件,都跟 `_finding_seat_since_key` 與 `_finding_seat_required_block` 一致。
  - 事件名 `review-basis-since-overridden`、`review-basis-off` 的格式,跟 `finding-seat-since-overridden` 一致。
  - 訊息開頭是「提醒:」,輸出消毒用 `_esc_clean` 與 `_kill_esc`,欄位型別登記也走 `_GOV_FIELD_TYPES` 與 `_gov_event_types_ok`。
  - 寬接例外的位置也合理:判讀內部整段接一次,`cmd_canary` 外層再接一次。
- **不對齊的部分:** 上面三條 minor。

### 問 3:第二種做法
- **另寫但站得住的:** 範圍核對(base 要是 head 的祖先),理由屬實。
- **另寫但不成立的:** 改動行解析、head 樹讀檔、截止時間(各自對照既有函式,見上),以及證據包讀取的前半。
- **有重用的:** `_nodehome_git`、`_lens_git`、`_lens_evidence_load`、`_report_severity_lines`、`_visible_lines`、`_fence_regions`、`_report_reader`、`_clause_rows_noindex`、`_fix_dispatch_base`、`_gate_event_or_warn`。

### 文件
- **對齊:**
  - 三段手冊文字落點正確:SKILL 第 6 步、templates §3 輸出格式、06 表格的新一列。
  - 五條圖譜摘要行的前綴與必有欄位都齊,`[出處:]` 與 `[因:]` 寫法與鄰居一致,`[test:]` 也有附。
  - 落在 `loop-convergence-recording` 與 `reversibility-governance-ledger` 兩篇,跟計劃的 `lands_in` 相符。
- **小處:** 「載體記帳印的密鑰去向清單不列已放行」那條,`[出處:]` 寫「2026-12-15 實作前對照程式訂正,AI 代裁、待人複核」。這跟其他條都指向計劃或審查席的寫法不同,不過已誠實標明。

不對齊共 6 條,其中 major 4 條

LUMOS-SEAT 派工詞尾端沒有「lumos 自動附加」的固定席,沒有額外逐條答的席位。鎖檔我沒有動,全程只讀。
