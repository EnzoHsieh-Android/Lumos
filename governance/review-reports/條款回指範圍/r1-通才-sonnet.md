severity: major

## G1 `[scope:…]` 收進 `INV_TAG_RE` 會把合約行裡既有的原文標籤剝掉,弄翻一支現有測試
severity: major
blocking: 是(照字面實作會讓既有測試翻紅,合約行比對的語意也變了)
引句:「`[scope:…]` 收進 `INV_TAG_RE` 的方括號家族」
1. 現況:`t_drift_code_review_r2_regressions` ①(`scripts/test_lumos.py:88136`)明寫「原文結尾的 [scope:…] 是原文,不算這句的正式行」。輸入是合約行 `KEY:★INVARIANT★ 大額退費要人工核可 [scope:企業戶] [test:t_refund]`,預期 `_guard_formal_line(...)` 回 None。
2. 照計劃把 `scope:…` 加進 `INV_TAG_RE` 後,`_guard_formal_line`(`scripts/lumos:26097`、`26103`)兩邊都用 `INV_TAG_RE.sub` 剝標籤。`[scope:企業戶]` 被剝掉,這行就會被認成正式行,回傳行索引而不是 None。測試翻紅。
3. 該函式的 docstring 記著代碼審 r3 的決定:剝掉全部 `[鍵:值]` 會誤剝原文自帶的標籤,所以只剝工具接上去的幾種。計劃〈實務隱患〉只說「合約行裡字面寫的 `[scope:…]` 也會被剝」,把它當可接受的代價,沒提到這支測試與這個決定。
4. 計劃另要求 `[scope:]`、`[scope:a]` 這類不合格寫法要被規格閘認出來列為寫錯。所以 `scope:` 若放進 `INV_TAG_RE`,又不能只收數字寫法,兩個要求互相衝突。
5. 建議:範圍回指不進共用的 `INV_TAG_RE`。條款路徑另寫一支只收 `scope:\d+(,\d+)*` 的剝除,放在 `_clause_body_of`、`_clause_sha` 與 `_clause_block_sha` 裡。合約行維持不剝。

## G2 `_SCOPE_COVER_SINCE` 沒有環境變數覆寫,過了 2026-12-15 現有測試與 S4 的測試會自己翻紅
severity: major
blocking: 是(定時炸彈,到期日一過全套轉紅)
引句:「生效日用這份自己的常數 `_SCOPE_COVER_SINCE = "2026-12-15"`」
1. 計劃〈用詞〉說 `_plan_sources_is_new`「現在寫死讀 `_PLAN_SOURCES_SINCE`」。實際不是:`scripts/lumos:15118` 呼叫 `_plan_sources_since()`(`14780`),它讀 `LUMOS_PLAN_SOURCES_SINCE`。測試總檔 `scripts/test_lumos.py:160` 把這個變數預設成 `9999-12-31`,現有測試因此全停在「舊計劃」語意。
2. 新生效日只是一個裸常數,沒有對應的環境變數,測試總檔也不會把它壓成 9999。
3. 日期過了 2026-12-15 之後:
   - 測試用暫存 repo 新建的計劃,第一次進 git 的日期是「今天」,`_plan_effective_day` 取較晚者,判成「新計劃」。
   - 任何現有的規格閘、推送前測試,只要夾帶有 `[SN]` 條款加頂層編號 `## 範圍`(都沒標 `[scope:]`)的夾具,就從原本的 0 變成 ✗ rc 1。
   - 計劃自己的 S4 測試 `t_spec_gate_scope_coverage_old_plan_hint` 也會翻紅。預期值表把「舊計劃」描述成「生效日前已有規格閘帳」,可是 `_plan_sources_is_new` 根本不看規格閘帳,只看 created 與 git 首次進入日期。
4. 另一個風險:實作者若照「寫死讀」的字面,把新參數的預設改成 `_PLAN_SOURCES_SINCE`,既有的環境變數覆寫就丟了,〈依據來源〉的現有測試會壞。
5. 建議:`_SCOPE_COVER_SINCE` 比照 `_plan_sources_since()` 加一個 `LUMOS_SCOPE_COVER_SINCE` 覆寫,測試總檔預設 9999-12-31。`_plan_sources_is_new` 的新參數預設要保留 `_plan_sources_since()`。

## G3 `scope` 欄只加在 `clause_bindings` 的最終列,spec-trace 的 JSON 遇到重複、被遮蔽或非定義條款會 KeyError
severity: major
blocking: 是(spec-trace 在最需要診斷的計劃上崩潰)
引句:「JSON 的每條綁定多一欄 `scope`(整數陣列,改 `bindings` 挑欄位的那個元組)」
1. `scripts/lumos:15810` 的 `clause_bindings` 有四種字典:`undefined`、`shadowed`、`duplicate`,以及最後那種有 `refs` 與 `manual` 的列。前三種是各自用字面量寫的,不經過最後那列的組裝。
2. 計劃只說「每條定義行的結果多一欄 `scope`」。只動最後那列的話,`cmd_spec_trace` 的 `{k: b[k] for k in ("state","refs","manual","line","scope")}`(`scripts/lumos:17556`)遇到另外三種列就 KeyError。
3. 具體情境:計劃裡有兩行都寫 `[S2]` 當定義(duplicate),或有一行「見 [S3]」的引用(undefined)。`lumos spec-trace <計劃> --json` 在加了 scope 欄之後崩潰。
4. S7 與預期值表的 `--json` 列只驗乾淨的計劃,守不住這個情境。
5. 建議:`scope` 欄要在四種字典都補(預設 `[]`),或在 spec-trace 用 `b.get("scope", [])`。另外補一支含 duplicate 與 undefined 條款的 `--json` 測試。

## G4 選擇點範圍提示需要的資料,`cmd_choice_points` 手上沒有,計劃指的來源也不在那裡
severity: minor
blocking: 否(能實作,但字面照做會多算一遍或接錯地方)
引句:「路二的候選計劃取 `_choice_guard` 已算出的進行中計劃;`_impact_home_map` 回傳 `(homes, own)`,取第一個。」
1. `cmd_choice_points`(`scripts/lumos:79908`)本身不呼叫 `_choice_guard`。guard 只在 `_choice_ledger_status`(`79796`)內部算,算完不回傳。
2. 覆蓋分類也一樣:`_choice_seg_fill` 的結果(含 `reach_clauses`)在 `_choice_reach_fill`(`79835`)裡轉成字串後丟棄,`reach_out` 只收字串。
3. 計劃的路一要「經過的條款清單」,但不在 `cmd_choice_points` 手上。實作者得改 `_choice_ledger_status` 與 `_choice_reach_fill` 的回傳,或在 `cmd_choice_points` 重算一遍 guard 與 blobs(很貴)。計劃〈範圍〉5 完全沒列這兩支。
4. 沒讀版本的說明:路一查 `[scope:]` 該讀 `at_sha` 版本的計劃文字還是工作目錄的?計劃沒講。
5. choice-kill 的存活清單(`scripts/lumos:82430`)每個存活只印一行,沒有「為什麼」那一行。「在為什麼那一行之後印」對它不適用,計劃只說「同樣多印這一行」。
6. 建議:把「`_choice_ledger_status` 與 `_choice_reach_fill` 要把 guard 與 seg 結果帶出來」補進〈範圍〉5,並寫明計劃文字讀哪個版本。

## G5 推送前新增的擋下原因沒有自己的標頭與尾段,訊息會講錯
severity: minor
blocking: 否(擋下行為正確,指引文字錯)
引句:「新計劃不合就擋,訊息附改法,接進推送前那份擋下原因清單。」
1. `_spec_gate_push_bad_head`(`scripts/lumos:17400` 前後)與 `_spec_gate_push_bad_tail` 靠 tag 前綴分類:`_SOURCES_PUSH_TAG`、`_CHOICE_PUSH_TAG`、`_EXPECTED_PUSH_TAG`,其餘一律當成「風險低計劃沒過」。
2. 範圍覆蓋的原因若沒有新 tag 也沒有對應的標頭與尾段,單獨出現時標頭會寫「N 份風險低計劃沒過(風險低不派審…)」,尾段會寫「把條款的測試做綠再推;留痕過期就重跑」。這兩句對範圍覆蓋失敗都是錯的指引。
3. S6 只驗「擋下」,不驗訊息,守不住這點。
4. 建議:仿 `_SOURCES_PUSH_TAG` 加 `_SCOPE_PUSH_TAG`,並在 head 與 tail 各補一支。

## G6 範圍覆蓋(〈範圍〉2)沒有「適用過濾」,對非計劃筆記也會判新舊與擋
severity: minor
blocking: 否
引句:「`_spec_gate_front` 在條款綁定之後、預期值表之前加一支 `_spec_gate_scope_part`」
1. 〈範圍〉3 的推送前有講「加適用過濾」,但〈範圍〉2 的規格閘版沒講。〈依據來源〉那一道會先過 `_plan_sources_applies`(`scripts/lumos:14793`:`Projects/` 底下、`_計劃.md`、`type: project`)。
2. `lumos spec-gate` 能對任何有 `[SN]` 的節點跑,例如 `_調研.md`。這種筆記 `created` 在生效日之後、又有頂層編號的 `## 範圍` 時,會被當新計劃擋下,出口卻是改「不是計劃」的筆記。
3. 建議:規格閘版也套 `_plan_sources_applies` 判斷。

## G7 計劃宣稱「補標後人裁身分指紋不變」,但預期值表與 S1 只驗兩個指紋
severity: minor
blocking: 否
引句:「存量計劃補標時,風險低留痕、人裁身分、存活判讀依據指紋都不變。」
1. 人裁身分靠 `_clause_sha`(`scripts/lumos:13932`,`keep_code=True`)。它只剝標籤、整段 `.strip()`,不壓內部空白。
2. `[scope:2]` 若放在條款句子中間,例如 `x [scope:2] y`,剝掉後變成 `x  y`(兩個空格),跟沒標記的原句 sha 不同。人裁寫回帳的 `clause_sha` 就對不上,人裁條款失效。放在行尾 `[test:]` 旁邊時不受影響。
3. 計劃寫「定義行任意位置」都合法,但預期值表 S1 只列 `_clause_body_of` 與 `_clause_block_sha` 兩個值,沒有 `_clause_sha`。
4. 建議:剝除時一併吞掉前導空白,並在 S1 補一列 `_clause_sha` 的中段標記案例。

## G8 預期值表與條款對不上,多條條款共用一支測試
severity: minor
blocking: 否
引句:「| S3 | 條款帶 `[scope:0]` 或 `[scope:a]` | ✗,列為寫錯的範圍回指 | 用詞 範圍回指的不合格寫法 |」
1. S3 的條款只講「`[scope:9]` 不存在要擋」,表裡 `[scope:0]`、`[scope:a]` 這一列沒有任何條款或測試對應。同理,S5 的「同時有 範圍 與 做法」列也不在 S5 條款字面內。
2. S2 與 S3 共用 `t_spec_gate_scope_coverage_blocks_new`,S8 與 S9 共用 `t_choice_points_scope_hint`。高風險計劃允許共用,但一支測試要同時守表裡五六列,實作時容易只守一半。S2 區塊含 ✓、重複編號、無字理由三種獨立路徑。
3. 建議:把重複編號、理由不合格、`[scope:0]` 與「兩節並存」拆成各自的條款。

## 計劃自己的驗證
已讀,無 finding:這份計劃的 `[scope:N]` 與 `[noclause:]` 自測可以通過。
- S1–S9 的定義行都帶 `[scope:1..5]`,範圍 1 到 5 都被指到。
- 範圍 6 的行上有 `[noclause:只改系統筆記與技能說明的措辭]`,理由超過 4 個字且含實字。
- 範圍節是頂層編號,子項都縮排。
- 反引號內的 `` `[scope:N]` `` 與 `` `[noclause:理由]` `` 括號配對完整,不會被誤讀成標記。

用實驗跑過的部分只有靜態查證,沒有跑測試。
