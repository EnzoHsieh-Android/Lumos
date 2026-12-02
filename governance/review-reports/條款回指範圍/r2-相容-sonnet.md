severity: minor

## K1 只剝條款路徑的 `_SCOPE_TAG_RE` 連反引號裡的字也剝,跟「只讀看得見的文字」不一致
severity: minor
blocking: 否(沒有既有計劃的指紋會變;影響限於引句比對與人裁偵測的精度)
引句:「另寫一支 `_SCOPE_TAG_RE`(寬鬆形狀,見〈用詞〉),連同它前面的空白一起剝」
1. `_clause_body_of(keep_code=True)` 刻意不剝反引號裡的字。`_clause_sha`、`_kt_sit_plan_clauses` 的出處引句、情境題的人裁寫帳(`clause_text`)都吃這一份。file: `scripts/lumos:13921`
2. 計劃的剝法是對整段 body 套 `_SCOPE_TAG_RE.sub`,所以反引號裡「寫給人看」的 `[scope:9]` 也被剝掉。範圍回指的讀取只認看得見的字,兩邊口徑不同。`INV_TAG_RE` 現在對 `[test:…]` 也是這樣做,是先例,但 `[scope:…]` 常出現在談這個機制的條款句子裡。
3. 例子是本計劃自己的條款。S3「當條款寫 `[scope:9]` 而範圍沒有第 9 項」,body 會變成「當條款寫 `` 而範圍…」。S14 的 `[scope:企業戶]` 同樣。
   - 情境題或人裁照計劃原文逐字引這一句,會對不上 `_kt_sit_plan_clauses` 回的版本。
   - 有人把反引號裡的 `[scope:9]` 改成 `[scope:8]`,`_clause_sha` 不變。`_spec_gate_ruled_ids` 因此仍認這條人裁條款「沒改過字」。
4. `_clause_block_sha` 先過 `_strip_inline_markup` 才剝,反引號內容已先消失,不受影響。
5. 剝除建議只作用在看得見的片段,用 `_inline_hidden` 的 span 避開反引號。測試要加「反引號裡的 `[scope:9]` 改字,`_clause_sha` 要變」。
6. 存量:我在 `docs/lumos-toolchain-knowledge` 全文搜尋 `[scope:` / `[scope：`,除本計劃外零筆。所以沒有既有條款的指紋會因此改變。

## K2 範圍覆蓋對新計劃的「不適用」是靜默放行,而且存量多數計劃的寫法會掉進去
severity: minor
blocking: 否(計劃〈天花板〉第 2 點已承認,但沒量化,也沒影響撤除條件的讀法)
引句:「找不到有頂層編號項的範圍節、或範圍節的頂層編號行少於頂層非空行的一半(混雜條列)」
1. 我用計劃的判法掃 `Projects/*_計劃.md`(390 份):
   - 有條款定義行的 254 份,範圍節判成不適用的有 175 份(約 69%)。
   - 判成可檢查的 77 份,另有 2 份是 `###` 重新起算造成重複編號。
   - 所以新計劃只要照存量最常見的寫法(做/不做散文、條列夾標籤、`1.標題`、`### 1.` 標題),`—` 就是綠的。
2. 其他一步繞過的寫法都成立:
   - 全部範圍項寫 `[noclause:不需要條款]`,理由只要 4 個字以上有實字。
   - 一條條款寫 `[scope:1,2,3,4,5,6]` 蓋全部範圍項,回指個數沒有上限。
   - 把 `## 範圍` 改成 `## 範圍與做法` 之類,節名要精確,不適用。
3. 影響〈RETIRE-IF〉的讀法。「新計劃的範圍覆蓋一次都沒擋過」在七成計劃一開始就是不適用的情況下,幾乎必然成立,不代表機制沒用。
4. 建議至少在新計劃有條款、卻因結構判不適用時,印成 ⚠(同〈用詞〉的新計劃判法),別只印 `—`。治理帳不用記。撤除條件也要加一個分母:「適用而且判到的新計劃份數」。
5. 本計劃的「第一個有頂層編號項的節」規則,在存量裡沒有「範圍有幾項編號、做法才是主編號」的實例(我掃了,0 份),所以不是現實問題。

## K3 推送前的原因標記與其他標記混在一起時,標題與建議文字講錯,fail-open 的說法也跟兄弟檢查不符
severity: minor
blocking: 否(只影響訊息與分級行,擋不擋的結論是對的)
引句:「擋下原因帶專屬標記 `_SCOPE_PUSH_TAG`,`_spec_gate_push_bad_head` 認它印」
1. 新計劃常常同時缺〈依據來源〉與範圍覆蓋,兩種原因會同時進 `bad`。`_spec_gate_push_bad_head` 目前的分支順序是:選擇點、帳、`src == len(bad)`、`if src`、預期值表、其餘。file: `scripts/lumos:17409`
2. 計劃只提到「認它印 N 份新計劃的範圍覆蓋不合格」,沒寫混合時怎麼辦。照現在的結構:
   - 範圍覆蓋加依據來源:落進 `if src:`,標題寫成「另有風險低計劃的留痕與測試或風險高計劃的預期值表簽核」,把範圍覆蓋講成留痕問題。
   - 範圍覆蓋加預期值表原因:落進 `any EXPECTED` 分支,同樣講錯。
3. `_spec_gate_push_check` 現在是 `bad = src_bad + bad + _choice_push_round(...)`,在「風險分級 light」判斷之前併入。計劃沒講範圍覆蓋的原因放哪。放在這之後,會出現「分級 light」之後才印 ✗ 的矛盾。file: `scripts/lumos:17490`
4. 計劃寫「讀不到計劃文字時放行並印一行(同其他推送前檢查的 fail-open)」。照抄選法的 `_spec_gate_push_sources`(`scripts/lumos:17361`)與預期值表那道(`scripts/lumos:17381`)讀不到時是加進 `bad` 擋下,不是放行。這句描述不實,實作者會不知道該跟哪邊。
5. 建議在 S6 補一條混合標記的測試,例如同時缺〈依據來源〉與範圍覆蓋,標題要分開講。把 fail-open 與 fail-closed 擇一寫明。

## K4 選擇點路二的「候選計劃」沒定義,存量已有 55 份計劃在範圍項帶 `[[Systems/…]]`
severity: minor
blocking: 否(只是提示行,不改分層與擋不擋)
引句:「路二:改到的檔在 homes 裡的每一個家節點,比對候選計劃各範圍項整項文字(含子項)裡的 `[[Systems/<家>]]` 連結。」
1. 「候選計劃」沒說是全部計劃還是進行中的。我掃存量,範圍或做法節的項目裡已經帶 `[[Systems/…]]` 的計劃有 55 份,狀態分布是 doing 26、done 24、todo 3、superseded 2。
2. 實作者若取全部計劃,選擇點存活行會指向已結案的舊計劃。上限 3 項只是截斷,不挑對象。
3. 實作者若取進行中,又得決定是 `status: doing`,還是 `_choice_guard` 那邊的 `_plan_live`(`scripts/lumos:80140` 附近,含推送範圍改到的計劃)。兩者範圍不同,S9 沒有測。
4. 建議寫明跟 `_choice_guard` 同一個集合,並補一條「已結案計劃不列」的測試。這跟〈天花板〉第 3 點(一對多)是兩回事。

## K5 範圍項帶 `[[Systems/<家>]]` 與 `[noclause:理由]` 會牽動既有的門判定與條款區塊指紋
severity: minor
blocking: 否(出口是補回或重跑規格閘;但文件第 6 項會主動教作者這樣寫)
引句:「範圍項可帶 `[[Systems/<家>]]` 讓選擇點能指回」
1. `_door_linked_signals` 讀 `_plan_system_links(note, text=text, systems_only=False)`,包含正文所有 `[[連結]]`。連到帶 ★IRREVERSIBLE★、★CHECKPOINT★ 或 `risk/` 標籤的節點,門判定訊號 2 就會命中。file: `scripts/lumos:14154`
2. `_clause_block_sha` 把這些連結與原因算進去(`link|…` 那幾行),所以:
   - 照新文件在既有風險低計劃的範圍項補一個這類家節點的連結,門可能從低翻成高。
   - 就算沒翻,區塊指紋也變,舊的風險低留痕在推送前判過期。
3. 計劃的 S1 預期值表只驗了補 `[scope:]` 與 `[noclause:]` 兩種編輯不動指紋,沒驗補 `[[Systems/…]]`。
4. `[noclause:理由]` 的理由字會被門的關鍵字掃描讀到。範圍項那一行不屬於不做清單或已排除行,理由裡寫「不涉及付款」之類,會命中金流詞。
5. 建議在文件與預期值表註明:補 `[[Systems/…]]` 或寫理由,可能讓留痕過期或門判高,要重跑規格閘。另外加一條對應的測試。

## K6 標記的變體與沒收尾的括號會悄悄失效,訊息指向錯的地方;新舊版本並存沒有提示
severity: minor
blocking: 否
引句:「辨認與剝除共用同一支寬鬆形狀 `\[scope[:：][^\]]*\]`(冒號全半形都認)」
1. `[Scope:2]`、`[scope :2]`、全形方括號都不匹配這支正則。`[keeps]` 有 `_KEEPS_VARIANT_RE` 與「疑似變體」提醒,`[scope:]` 沒有。作者看到的是「範圍項 N 沒有任何條款回指」,而不是「第幾行的標記寫歪了」。
2. `[^\]]*` 遇到沒收尾的 `[scope:2 …` 會一路吃到後面第一個 `]`。例如 `… [scope:2 [test:t_a]` 會連 `[test:t_a` 一起被剝進指紋計算。綁定本身另有 `TEST_REF_RE` 讀,所以測試仍綁得到;只有指紋與 `_clause_body_of` 的結果受影響。
3. `_DOOR_RULE_VERSION` 沒動,是合理的:不影響門判定。但另一台還沒更新 lumos 的機器,讀到帶 `[scope:]` 的計劃會算出不同的 `_clause_sha`。舊計劃的風險低留痕與人裁在那台被判過期。現有的「留痕用的是較新的版本,先更新 lumos」提示只在版本號不同時出現(`scripts/lumos:16775`),這裡沒有。〈回退〉只談了還原提交,沒談兩版並存。

已讀,無 finding:
- 合約行與 `INV_TAG_RE`:`[scope:…]` 不進 `INV_TAG_RE` 的決定成立。`_door_rule_fingerprint` 不含 `INV_TAG_RE`,不用 bump。`t_drift_code_review_r2_regressions` 的 `_guard_formal_line … is None` 斷言在 `scripts/test_lumos.py:88137`,正則進了 `INV_TAG_RE` 它會紅,守得住。
- 被門規則版本釘住的函式:`_h2_section_lines`、`_note_lines`、`_strip_inline_markup` 都在 `_NOGO_SKIP_LOGIC_FUNCS`(`scripts/test_lumos.py:79393`)。計劃用現有參數自己切節、不改簽名,不會觸發釘子測試。
- `_spec_gate_front` 的呼叫端:只有 `cmd_spec_gate`(`scripts/lumos:16426`),新增一道提早返回不會影響別的呼叫端。
- 存量裡的 `[scope:`:全圖譜除本計劃外零筆。生效日在測試總檔預設 `9999-12-31`,沿用 `LUMOS_PLAN_SOURCES_SINCE` 的 `setdefault`(`scripts/test_lumos.py:160`)。
- 新計劃判法:`_plan_effective_day` 取 `created` 與第一次進 git 較晚者、淺複製只看 `created`,不能靠倒填 `created` 繞過。`_plan_sources_is_new` 在 `scripts/lumos` 的呼叫端只有三處(`4812`、`15186`、`17364`),加選填參數不影響它們。
- `clause_bindings` 加 `scope` 欄:`scripts/test_lumos.py` 裡沒有拿整列字典做全等比對的斷言。`cmd_spec_trace` 的 `--json` 本來就只挑四個欄位,加欄要用 `b.get("scope", [])`,計劃已寫。
- 本計劃自己的範圍項 1 到 6 都有回指或 `[noclause:]`,自洽。

我讀的是計劃快照,跟 06ba22561 提交裡的檔逐字相同。程式讀的是 `/Users/enzo/harness/lumos-scope-trace/scripts/lumos`。我做了統計與一次 `spec-gate --no-run`,只在複本裡操作,複本與臨時目錄已用字面絕對路徑刪除。
