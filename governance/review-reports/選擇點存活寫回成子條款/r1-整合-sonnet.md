severity: major

我是三個月後接手的人,預設這份文件跟現實對不上。逐節讀完後,有兩條會讓實作者做出壞系統,另有幾條小問題。

## F1
severity: major
blocking: 是——不改,實作者會把「C# 也能自動帶父條款」當成已交付,實際上 C# 永遠走不到自動帶出。

位置:〈範圍〉9、〈驗收條款〉S6 後半、〈預期值表〉S6 第二案。

引句:「C# 專案的覆蓋回指由 [[Projects/CSharp選擇點回指_計劃]] 記同一種 reach 事件」

這句話不成立。choice-kill 只在平台有逐測試覆蓋時才記 reach 事件,C# 這一列明確沒有:

- file: `scripts/lumos:86531` 語言表 csharp 那列寫 `"coverage": False`,註解是「逐測試覆蓋靠 Gradle 的啟動腳本與 JaCoCo:這個平台寫 coverage: true 也不做」。
- file: `scripts/lumos:90371-90373` `cov_plats` 要同時滿足平台設了 `coverage` 與語言表的 `coverage` 為真。C# 的行永遠不進覆蓋流程,也就永遠不會呼叫 `reach_done`。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:85` 〈用詞〉寫明「逐測試覆蓋……三者都照 Gradle 寫」。

後果:

- 真實的 C# 專案帳上不會有任何 reach 事件。沒帶 `--parent` 時,每次都落進「沒有可用的覆蓋回指,寫成最後一條」,等於舊行為。
- S6 的「覆蓋回指經過恰好一條條款時自動寫成子條款」只能靠測試手塞一筆帳來滿足,測試綠了也不代表 C# 真的能用。
- 路線計劃第 3 步②要的「寫回成經過那條的子條款」,C# 只剩人明講 `--parent S<n>` 一條路。這要寫進文件,不能含糊。

## F2
severity: major
blocking: 是——不改,實作者會讓父條款候選在 reach 清單被截斷時靜默選錯,或誤報「零候選」。

位置:〈用詞〉父條款候選、〈範圍〉4 的「恰好一條」與「候選零條」兩種情形。

引句:「有效、經過條款、父條款候選恰好一條 → 自動用它」

spec 把帳上的 `reach_clauses` 當成完整清單,但寫端會把它截短:

- file: `scripts/lumos:2282` `_gate_event_fit` 在整行超過 4096 位元組時從尾端丟 `reach_clauses`,並記 `reach_clauses_truncated: true`。
- file: `scripts/lumos:88201` reach 事件寫入時同時帶 `reach_n`。
- file: `scripts/lumos:87867` 既有的顯示程式會對截斷印「…」,spec 的候選計算完全沒看這個旗標。

重現:一個被幾十條條款(跨多份進行中計劃)經過的行,帳上只留排序在前的幾條。

- 排序是先計劃路徑、再條款號。`--plan` 的條款可能 S1 留下、S5 被丟,工具判成「恰好一條」,靜默把子條款掛到 S1。
- 本計劃排在後面時,它的條款全被丟,工具判成「零候選,經過的條款都在別份計劃」,誤導人換 `--plan`。

這違反 spec 自己「寧可機械擋不要默默換行為」的原則。需要補規則:`reach_clauses_truncated` 為真,或 `reach_n` 大於清單長度時,視同「覆蓋不明」,擋下並要求 `--parent`。

## F3
severity: minor
blocking: 否——不影響這次要建的功能,只是撤除條件日後量不出來。

位置:RETIRE-IF 與 REVISIT:2027-03-15。

引句:「「解不出唯一父條款而擋下」之後改用 `--parent none` 的超過一半」

〈範圍〉6 的欄位量不出這個比例:

- 擋下時 rc 2,計劃與帳都不動,不留事件。
- 頂層寫回「不出現這三欄」。所以「明講 `--parent none`」和「沒有覆蓋回指所以預設頂層」在帳上長得一樣。
- RETIRE-IF 的「帶 `parent` 的不到一成」可以數,但分母混進了 C#。F1 說明 C# 永遠沒有覆蓋回指,等於把 C# 的頂層寫回算進「沒人用」。

建議:頂層事件也記一個來源欄(`none_flag` 或 `no_reach`),或在撤除條件裡明說只用現有欄位能算的那一半。

## F4
severity: minor
blocking: 否——只是統計口徑,不影響寫回行為。

位置:〈範圍〉6 的 `gov --stats` 那句、S8。

引句:「M = 帶 point 而且帶 `parent` 的人裁事件數」

- N(寫回規格)現行是 choice-kill 的 killed 事件,且只算「同鍵之前有 survived」的。 file: `scripts/lumos:19520`。
- M 數的是 situation-rule 事件,兩者是不同母體。「N(其中 M)」不保證 M 小於等於 N,可能印出「寫回規格 1(其中寫成子條款 2)」。
- `parent_src: existing` 的事件沒有寫任何新條款,只是重用既有條款,卻也算進「寫成子條款」。

建議:M 排除 `existing`,並改成獨立一行,不用「其中」。

## F5
severity: minor
blocking: 否——漏的是慣例同步項,不改只會讓後人踩到守衛測試或漏欄位檢查。

位置:〈範圍〉6、〈範圍〉8 的同步清單。

〈範圍〉6 沒列要把 `parent`、`parent_src`、`parent_on_reach` 補進 `_GOV_FIELD_TYPES`。

- file: `scripts/lumos:20024-20030` 該表上方註解寫著「新增欄位時一起補進來,而且要核對各帳寫端會寫的值」。
- file: `scripts/test_lumos.py:141063` `t_gov_situation_field_types` 的判準來源就是這段註解。
- 統計列會讀 `parent`(S8),型別不對的偽造行會讓 mapper 吃到非字串。

另外 `lumos --help` 的 situation-rule 說明與 argparse 定義(`scripts/lumos:93787`、`94568` 附近)也沒列入〈範圍〉8 的同步清單。

〈依據來源〉表沒有 `spec-trace` 的「上層」欄位與 `--json` 的 `parent` 鍵(〈範圍〉7)這一列,也沒有「插完自驗:上層與插入前相同」這一列。機制比表多。

## F6
severity: minor
blocking: 否——只影響手寫舊計劃的邊界案例,工具會擋下並給出口,沒有壞資料。

位置:〈用詞〉縮排寬度、條款的上層、父條款候選;〈範圍〉2 的內容欄寬度。

引句:「候選本身有上層的換成它的上層;去重後照條款號排序。」

三個邊界 spec 沒定:

1. 手寫三層(`- [S1]`、`  - [S2]`、`    - [S3]`)且 reach 只經過 S3 時,候選換成 S2,但 S2 本身有上層 S1。範圍 2 會以「S2 是 S1 的子條款」擋下。「自動帶」變成必擋。
2. 內容欄寬度只列 `- `→2、`1. `→3。`10. [S10]` 要 4 格,`-   [S1]`(多個空白)在 CommonMark 的內容欄是 4。
3. `_clause_parents` 只看「縮排大於 P」,縮 1 格也算子條款,但〈依據來源〉引的 CommonMark 規則是「要縮到內容欄」。兩邊口徑不同。

這個 repo 目前沒有縮排的條款:`grep` 圖譜 `Projects/*.md` 命中 0 份。遷移風險低,但文件該明說:舊計劃手寫的縮排條款會從此被認成子條款,影響候選收斂與 `spec-trace` 輸出。

## 逐節結論

- 白話、為什麼、PRIOR-ART、RETIRE-IF 兩條:已讀。引的 Doorstop、sphinx-needs(list2need)網頁都連得上,內容支持敘述,另查到 Doorstop 頁面有 publish 段。
  - 兩條交叉引用的圖譜節點都存在,轉述也對得上。例如使用者 2026-11-23 的引句在路線計劃第 30 行逐字存在,「覆蓋只當第一道篩」在存活回指條款計劃第 50 行。
  - 只有上述 F3 問題。
- 〈用詞〉:已讀。F6 的三個邊界,另 F2 影響「父條款候選」的定義。
- 〈範圍〉1、2、3:已讀,無獨立 finding。我實際跑過現有程式碼:縮排的條款行會被 `clause_bindings` 認成定義行,`[test:] [scope:1,3]` 的順序能被讀成範圍回指,條款指紋與區塊指紋(`_clause_sha`、`_clause_block_sha`)都不吃縮排。這支持〈回退〉第 1、3 點的說法。
- 〈範圍〉4:F1、F2。確認過「冪等檢查、條款已存在判斷在父條款解析之前」與現有 `_situation_rule_point_check` 的順序一致。
- 〈範圍〉5:已讀,F4 涉及 `existing` 計數。
- 〈範圍〉6:F3、F4、F5。
- 〈範圍〉7、8:F5。`_CHOICE_PUSH_FIX`(第 1、2 層)、choice-kill 存活收尾句、手冊第 22 列都存在。
- 〈範圍〉9:F1。
- 〈範圍〉10、〈不做〉:已讀,無 finding。
- 〈驗收條款〉、〈預期值表〉:S6 見 F1,S8 見 F4,其他已讀無 finding。
- 〈回退〉:已讀。第 1 點(舊程式照讀縮排條款、不認三欄)屬實;第 2 點「先關」只對 situation-rule 指令成立;第 3 點(搬動後指紋不變)屬實。無 finding。
- 〈依據來源〉:見 F5 的缺列。已有的列,出處都支持依據。

## 實務隱患逐類

- 併發:無新問題。計劃寫入在鎖內重讀並重驗父條款,自動帶出不在鎖內重算,spec 已明講。
- 效能與資源:要多讀一次治理帳,並建立守的測試與 cov_sha 的現場。這件事 spec 只在「算不出來」時提到,沒講額外耗時。`_clause_parents` 是線性,正確。
- 回滾:見〈回退〉,成立。
- 遷移:舊事件與新事件並存沒問題。手寫縮排舊條款見 F6。

## 受牽連節點

- `Systems/guard-kill`(兩條 INVARIANT:rc 優先序、`--json` 輸出):不影響。這份只在 situation-rule 呼叫前後加上父條款解析,不改 `cmd_guard_kill` 的 rc 或 JSON 輸出。
- `Systems/規格閘`:會影響。需要補 WHY(spec 已列),其中人裁事件的帶 point 排除條款(`scripts/lumos:15432` 的 `if e.get("point"): continue`)不受影響。
- `Systems/棧別提問表態閘`:不影響行為,只是提示句與手冊的落點節點。

最嚴重 severity:major,blocking 共 2 條(F1、F2)。
