severity: major

## F1 〈預期值表〉另開一支逐列讀法,跟 `_so_table` 與 `_expected_table_lines` 重複
severity: major
blocking: 是

引句:「讀表是逐列讀,不用整張表的成敗:規格閘、出處報告、選擇點都叫同一支。它讀那一節所有的表格列(空一行之後的也讀)」

- **鄰居現況**:`_so_targets` 已經用 `_so_table` 逐列讀同一節。格數不對或條款不存在只記那一列,其他列照讀,所以「不用整張表的成敗」現在就做得到。
- **實際差別**:`_so_table` 底下的 `_expected_table_lines` 只取第一段行號相連的表。
- **照字面做的結果**:同一節會有三種讀法:
  - 閘的 `_expected_table`:表外的表格列算錯,高風險計劃直接擋。
  - 舊計劃的出處報告:`_so_table`,只讀第一張表。
  - 新計劃:第三支,讀所有表格列。
- **會撞到的地方**:高風險計劃裡空一行之後的列,同一次 spec-gate 一邊印表格不合,一邊把它算進來源欄統計。簽核指紋也不含這種列。
- **另一個洞**:設計沒講第二段表的表頭與分隔列怎麼認。照「所有的表格列」做,會把它們當成資料列。
- **最小修法**:給 `_expected_table_lines` 或 `_so_table` 加一個「讀所有段」的選項,由 `_so_targets` 呼叫,不另寫一支。同時寫明表外列在新計劃上,跟閘的表格檢查哪邊算數。
- file: `scripts/lumos:20878`
- file: `scripts/lumos:20905`
- file: `scripts/lumos:17225`
- file: `scripts/lumos:17266`

## F2 宣稱用現有讀判讀檔的那一支讀被推版本,但現有那支讀不了提交
severity: minor
blocking: 否

引句:「判讀的檔從被推的那個版本讀(推送前),或工作目錄(平常),用現有讀判讀檔的那一支。」

- **現況**:`_sd_load(rr, rel, kind)` 只讀工作目錄的檔,沒有提交參數。`_sd_view` 的 `tip` 只用在算程式改動,讀清單仍走 `_sd_docs` 讀工作目錄。
- **推送端的鄰居**:`_ChoiceClauseOk` 讀計劃文字、`_choice_push_waivers` 讀放行檔,都照 `at_sha`。`_so_confirmed_clauses(text)` 目前只收文字,拿不到 rr 與版本。
- **風險**:實作者照字面做,要嘛讀到工作目錄的判讀,要嘛另寫一支讀提交的讀者,變成第二套解析與驗形。
- **最小修法**:寫明把 `_sd_load` 的「取位元組」與「驗形」拆開,兩端共用驗形。取提交內容沿用推送端現有的讀法。`_so_confirmed_clauses` 的參數由呼叫端傳進判讀內容。
- file: `scripts/lumos:22769`
- file: `scripts/lumos:22882`
- file: `scripts/lumos:21730`
- file: `scripts/lumos:116738`

## F3 逐列看說沿用列決定那一套,但清單種類、答案外層與分份欄位都對不上
severity: minor
blocking: 否

引句:「清單的存法、編號、分份、14 天清掉、收件核對,用列決定現有的那一套」

- **清單種類**:`_sd_list` 只認 `kind` 在 `_SD_KIND_ZH`(before、after)裡的清單。
  - 不加 `rows`,`--part` 與 `--record` 會回清單不在了。
  - 加進去,`_sd_docs` 與健檢的檔名比對會把 `.rows.json` 當列決定的清單讀,而它的形狀過不了 `_sd_load`。
- **答案外層**:`_sd_unpack` 只認 `items`、`none`、`part`。新形狀 `{"rows":…,"left":…}` 會整份被拒。
- **分份欄位**:鄰居分份時,答案必須帶 `part`。新形狀沒有這一欄,也沒說少一筆是跟整份清單比,還是跟那一份比。
- **最小修法**:寫明 `--record` 先看清單種類再分流,`rows` 不進 `_SD_KIND_ZH`。答案形狀補 `part`,比對範圍是那一份。
- file: `scripts/lumos:22617`
- file: `scripts/lumos:22298`
- file: `scripts/lumos:22791`
- file: `scripts/lumos:22676`

## F4 「算數的條款」重新定義撤除判法,沒指向既有的判法
severity: minor
blocking: 否

引句:「算數的條款:條款定義行,扣掉撤除的(有 `[manual:]`、沒綁測試、而且每個都以」

- **現況**:撤除判法已有 `_ns_tr_retired`(作廢),以及 `_ns_tr_manual_clauses` 與 `_choice_plan_view` 共用的已撤除開頭判法。推送端的計劃視圖本來就算好 `clauses`、`manual`、`bound`。
- **缺口**:設計只用散文重述,〈做法〉列的沿用清單也沒有這幾支。照字面做容易抄出第三份。⚠ 函式怎麼切在〈留給實作〉,所以只列 minor。
- **最小修法**:寫明從 `_choice_plan_view` 的結果加 `_ns_tr_retired` 算,只新增扣範本尖括號字那一步。
- file: `scripts/lumos:71059`
- file: `scripts/lumos:113408`

## F5 lands_in 漏了計劃骨架的家
severity: minor
blocking: 否

引句:「骨架在〈驗收條款〉後加〈預期值表〉(表頭、分隔列與一段散文提示)」

- **現況**:計劃骨架自帶〈需求原話〉那條 WHY 寫在 `Systems/lumos-cli-write`。範圍 6 同樣改骨架,lands_in 只列了細節出處檢查與規格閘。
- **最小修法**:lands_in 加 `Systems/lumos-cli-write`,或寫明骨架的現況改記在哪一篇。⚠
- file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-write.md:161`

## 四問逐答

**1. 分層與依賴方向:大致一致。**
- 判定放在出處核對旁,規格閘經 `_so_gate_line` 那一層呼叫,選擇點經 `_so_confirmed_clauses` 呼叫,新舊由呼叫端用 `_plan_sources_is_new` 算好傳入,方向跟鄰居相同。
  - file: `scripts/lumos:23232`
  - file: `scripts/lumos:116738`
  - file: `scripts/lumos:17670`
- 沒看到跨層直呼。唯一缺口是推送端讀判讀檔(F2)。

**2. 命名與錯誤處理:大致一致。**
- 題號 `t-`、`r-`、`l-` 比照 `v-`、`d-`、`g-`。file: `scripts/lumos:121765`
- 生效日與環境變數覆寫、覆寫時講一次,比照 `_scope_cover_since`。file: `scripts/lumos:17739`
- 規格閘附加段出錯只印一行、回傳碼不變,比照 `_so_gate_line`。file: `scripts/lumos:23232`
- 不算擋下的事件進版控帳,且 `_gov_vc_fp_seen` 按 kind 與指紋去重,現有機制可用。file: `scripts/lumos:3085`
- `.rows.json` 讀不懂時不覆蓋,跟 `_sd_record` 整份換掉不同,但設計已寫明理由,不列。file: `scripts/lumos:22721`
- 不對齊在答案外層與 `part` 欄(F3)。

**3. 第二種做法:有一處,就是逐列讀表(F1)。**
- `--reply/--why`:`spec-origin` 與選擇點判讀沒有現成的「回應一筆點名」指令可沿用。`--answer --quote` 是記人的原話,語意不同;`choice-layer --withdraw --reason` 是撤回。所以不算重複。
  - file: `scripts/lumos:121765`
  - file: `scripts/lumos:114759`
- 改過就要重看:用內容雜湊當編號,跟 `_sd_row` 的 `d-` 編號、判讀帶依據指紋同一路,不算新做法。
  - file: `scripts/lumos:22651`
  - file: `scripts/lumos:114599`
- 另有兩處可能長出第二份的地方:F2 的提交版讀者、F4 的撤除判法。

**4. 落點:兩篇本身合理。**
- 細節出處檢查管 spec-origin 與列決定。file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:6`
- 規格閘管預期值表與推送前選擇點。file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:6`
- 範圍 6 的骨架漏了一篇(F5)。

實驗沒有開臨時目錄,也沒改任何檔。

不對齊共 5 條,其中 major 1 條;最嚴重等級 major,blocking 共 1 條。
