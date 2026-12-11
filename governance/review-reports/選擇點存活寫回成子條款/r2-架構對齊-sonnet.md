severity: minor

沒有 major。這份設計的骨架跟既有人裁寫回那一族對得上,只有幾處命名、順序與收尾沒對齊的 minor。

## 四問

**1. 分層與依賴方向:對齊。**
- 新增的 `_situation_rule_point_gap`、`_situation_rule_point_parent`、`_situation_rule_point_seg` 都放在 `_situation_rule_point_*` 這一族,掛在 `_situation_rule_point_check` 裡,回傳「狀態物件或離開碼」。對照:file: `scripts/lumos:91141`、file: `scripts/lumos:91232`。
- 人裁寫回呼叫選擇點帳(`_choice_range`、`_choice_kill_scan`、`_choice_ledger_index`、`_choice_record`)的方向,既有就是這樣。對照:file: `scripts/lumos:91090`、file: `scripts/lumos:91122`。
- `_situation_rule_insert` 加選用參數,跟既有的 `ruled`、`seg`、`row` 同一種做法,回傳形狀 `(新全文, 編號, 原因)` 也一樣。對照:file: `scripts/lumos:84018`。
- 抽 `_choice_reach_clause_split` 屬於 `_choice_reach_*` 命名族,方向正確。
- `--parent`、`--gap` 與 `--seg` 互斥,放在入口,跟既有的 `--point` 互斥檢查同一處。對照:file: `scripts/lumos:91301`。
- 不對齊的細節:值檢查的位置與兩道新檢查的順序,見 A3、A4。

**2. 命名與錯誤處理:大致對齊,有 minor。**
- 對齊:函式名、旗標名、`sr_` 的 dest 慣例、離開碼 0/1/2、拒絕時「計劃與治理帳都不動」、第 4 層指向 `lint-waive` 的措辭。
- 不對齊:帳欄位 `parent_src`、`gap_src` 的 `_src` 縮寫,見 A5。
- 不對齊:`--parent`、`--gap` 的值檢查位置與訊息收尾,見 A3。
- 既有欄位對照:`via`、`origin`、`layer`(整數)、`clause_id`。對照:file: `scripts/lumos:20031`、file: `scripts/lumos:84441`。

**3. 第二種做法:沒有 major,有三處 minor。**
- `_list_item_col` 對 `_NOGO_ITEM_RE`(A1)。
- 還漏一處「計劃#條款號」的行內拆法(A2)。
- spec-trace 的上層欄、統計另起一行,沒照既有附帶欄位的做法(A6)。
- 判讀層的讀法與既有一致:用 `_choice_seg_fill` 回的 `(狀態, reach, 有效)`,跟 `_choice_scope_route1`、`_choice_layer_plans` 一樣。對照:file: `scripts/lumos:88789`、file: `scripts/lumos:88830`。
- `_situation_rule_point_seg` 是第五處自己組現場(`rr`、`at_sha`、`guard`、`aux`、`blobs`)。對照:file: `scripts/lumos:86264`、file: `scripts/lumos:90320`、file: `scripts/lumos:90963`。既有四處各自內嵌,沒有共用的組裝函式可對,所以只標 ⚠,見下。

**4. 落點:對齊。**
- `Systems/規格閘` 已經有 `situation-rule --point` 的 WHY(`規格閘.md` 第 74 行)、選擇點的 `_choice_*` 讀帳規則(第 117 行)和 `choice-kill` 的 PITFALL。
- 前幾份同一塊的計劃都落在規格閘:`條款回指範圍_計劃` 只落規格閘,`選擇點存活回指條款_計劃`、`改動選擇點都要有需求守住_計劃` 另加 `guard-kill`。
- 這份不動殺傷力,只落規格閘合理。
- 〈不做〉寫「不拆」是照現況。規格閘有 317 行、163 行摘要,但前幾份計劃也都這樣寫進去。
- 小提醒:範圍 9 要改的 `skills/lumos-code-loop/SKILL.md` 與 `06-代碼審與推送.md` 的家在別篇(`pitfalls-code-loop` 等),落點沒提。這是文件,不是程式檔,不算 finding。

## Findings

**A1**
severity: minor
blocking: 否
`_list_item_col` 另寫一套清單記號與內容欄的判法,鄰居 `_nogo_skip_lines` 已有同功能,見 file: `scripts/lumos:14894` 與 file: `scripts/lumos:15025`。
- 稿子的理由是 `_NOGO_ITEM_RE` 只收行首 0 到 3 格、被版本釘住。但版本釘只釘原始碼雜湊,不擋「去掉行首空白後呼叫它」。
- 稿子寫「內容欄算法……相同」,其實不同:`_nogo_skip_lines` 用 `fullwidth=True`,`_list_item_col` 用不帶 fullwidth 的 `_ns_indent`。
- 兩份實作一出生就分歧,靠 S10 的九個樣本守,守不到縮排寬度這一項。
- 建議:標記判斷複用 `_NOGO_ITEM_RE`,內容欄只留一處算法;或把「為什麼不同」改寫準確。
引句:「記號集合與內容欄算法跟 `_nogo_skip_lines` 讀〈不做〉清單的那一套相同」

**A2**
severity: minor
blocking: 否
稿子抽 `_choice_reach_clause_split` 來統一「計劃#條款號」的拆法,但只列兩處改叫它。實際還有第三處行內拆法,在 `_choice_layer_item_md`,用 `str(c).partition("#")`。對照:file: `scripts/lumos:88974`。抽完會變成「一個共用函式加一處自己拆」,又是兩套。
- 建議:一併改叫它,或寫明這處為什麼不改。
引句:「既有 `_choice_scope_route1`、`_choice_layer_plans` 兩處行內拆法改叫它(行為不變)」

**A3**
severity: minor
blocking: 否
旗標「值」的檢查放入口,跟既有做法不同。
- 既有的值檢查都在被呼叫端:`--point` 格式在 `_situation_rule_point_target` 的 `_choice_loc_parse`;`--clause`、`--test`、`--consent` 在 `_situation_rule_args_problem`。對照:file: `scripts/lumos:91090`、file: `scripts/lumos:84127`、file: `scripts/lumos:91154`。入口只放互斥檢查。
- 結果是同一族的旗標檢查分散在入口與被呼叫端兩處。
- 新訊息(範圍 4 的第 3、4 層擋下等)沒有照既有慣例收尾「;計劃沒動」。對照:file: `scripts/lumos:84127`。
- 建議:值檢查併進 `_situation_rule_args_problem`,或寫明為什麼放入口。
引句:「值的檢查放在 `cmd_situation_rule` 入口、跟既有的互斥檢查同一處,在讀計劃與跑殺傷力之前」

**A4**
severity: minor
blocking: 否
新兩道在 `_situation_rule_point_check` 的順序沒釘死。
- 既有順序(docstring 與程式一致):定位 → 計劃 → 旗標 → 冪等 → 工作目錄乾淨 → 平台 → 已存在或試插。便宜的擋在前,貴的在後。對照:file: `scripts/lumos:91141`。
- 稿子只說缺口那一道「在冪等檢查之後」。但它要先知道「條款文字與測試已存在」才能略過,而 `existing` 現在是在平台解析之後才算。
- 缺口那一道要讀守的測試、建圖譜,時限上限是 `_CHOICE_CLI_SCAN_TIMEOUT`(300 秒),比 dirty 與平台檢查貴很多。放在它們前面或後面,稿子沒講。
- 建議:寫明新兩道插在 `existing` 之後、試插之前,並同步改 docstring 的順序描述。
引句:「在冪等檢查之後、決定父條款之前;條款文字與測試已存在而重用既有條款時不過這一道」

**A5**
severity: minor
blocking: 否
帳欄位命名跟既有不同。
- 既有「怎麼來的」欄叫 `via`(choice-kill)、`origin`(人或 AI);帳欄位都寫全字,縮寫只用在 `fp`、`sha` 這類。`_src` 是新縮寫。
- 存「條款編號」的既有欄叫 `clause_id`,`parent` 沒有 `_id`。
- `gap` 的 `spec-missing`、`body-only` 是第 1、2 層的第二套名字。既有判讀帳用整數 `layer`,另有 `_CHOICE_LAYER_NAMES`。
- 這些對 `_GOV_FIELD_TYPES` 一律是全域鍵,所以命名一旦定了就難改。對照:file: `scripts/lumos:20031`。
- 建議:改成 `parent_via`、`gap_via`,或寫明 `_src` 的理由。
引句:「`parent_src`(字串,這份上線後每一筆都帶)」

**A6**
severity: minor
blocking: 否
附帶資訊欄沒照既有做法。
- spec-trace 的範圍欄由獨立的 `_spec_trace_scope` 算,整個包 try/except,出錯印「範圍欄不可得」,不讓 spec-trace 崩。對照:file: `scripts/lumos:18855`。稿子的 `parent` 欄沒講錯誤處理。
- 統計另起一行:`_render_gov_choice` 之下既有的新行都拆成 `_render_gov_choice_<主題>` 小函式(compile、layers、infect)。對照:file: `scripts/lumos:19582`、file: `scripts/lumos:19599`。稿子沒講這行放哪個函式。
- 建議:上層欄比照範圍欄的包法,統計行另開 `_render_gov_choice_<主題>`。
引句:「`--json` 的 `bindings` 每條多一個 `parent` 鍵(頂層是 null)」

## ⚠ 交編排者(判不準,不算 finding)

- `_situation_rule_insert` 會同時有兩套「這條條款到哪結束」的判法:舊的是「緊接的縮排續行」(只看行首是不是空白或 tab),新的是「內容區塊」(縮排寬度、跨空行)。稿子明講為了「不帶 parent 時輸出一字不改」而並存,但沒有撤除條件。鄰居本身沒有可對照的統一做法。對照:file: `scripts/lumos:84018`。
- 父條款與缺口這兩個值怎麼進鎖內寫入、補記事件,稿子沒說。是加進 `meta`(既有的 `seg`、`row` 就是這樣走)還是另加參數,看不出來。S5 提到「`_situation_rule_commit` 帶 parent」,偏向另加參數。對照:file: `scripts/lumos:84484`、file: `scripts/lumos:84509`。
- `_situation_rule_point_seg` 是第五處自己組覆蓋回指現場的地方,既有四處也都各自內嵌,沒有共用的組裝函式可對。稿子選擇只抽「行內拆法」不抽「組現場」,可接受,但之後會有五份相似的組法。

不對齊共 6 條,其中 major 0 條
