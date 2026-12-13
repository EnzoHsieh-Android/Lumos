severity: major

我把全文逐節讀完,並對照 `scripts/lumos` 查證。我用 python3.14 以 importlib 載入程式做過小實驗,確認縮排的定義行(含 tab、`10.` 開頭)本來就被 `clause_bindings` 認得,所以 S7 的「規格閘認得縮排條款」這個宣稱成立。

## 逐節結論

- 〈白話〉〈為什麼〉〈用詞〉:有 F4、F5、F8、F3 的問題。
- 〈範圍〉1、2:有 F3、F5、F8 的問題。
- 〈範圍〉3:已讀,無 finding。`--parent` 跟 `--seg` 互斥、值格式的判法與現有旗標檢查一致。
- 〈範圍〉4、5:有 F1、F4、F7 的問題。
- 〈範圍〉6:有 F6、F7 的問題。
- 〈範圍〉7:已讀,無 finding。`cmd_spec_trace` 存在,`parent` 是加欄位,舊讀者不受影響。
- 〈範圍〉8:已讀,無 finding。`_CHOICE_PUSH_FIX` 兩句與手冊第 22 列存在。
- 〈範圍〉9:有 F2 的問題。
- 〈範圍〉10:已讀,無 finding。
- 〈不做〉〈驗收條款〉〈預期值表〉的交叉引用:都找得到目標。
- 〈回退〉〈實務隱患〉:有 F3 的問題。
- 〈依據來源〉:已讀,無 finding。

## F1
severity: major
blocking: 是——自動帶出的父條款可能掛錯條,而且不經人指定。

〈範圍〉4 沒帶 `--parent` 時,「候選恰好一條」就自動採用。但 reach 事件的 `reach_clauses` 超過 4096 位元組會被尾端截斷,並記 `reach_clauses_truncated: true`。清單是依計劃路徑、條款號排序後截尾,所以這份計劃的條款可能只剩一條,或整份被截掉。

壞的輸入:一個被很多條款測試經過的熱行,reach 清單被截斷。這份計劃的 S1、S2 都經過它,但清單只留到 S1。工具判成「唯一候選 S1」就自動把子條款掛上去,實際應該擋下請人選。

spec 全文沒提到 truncated 旗標。截斷時至少要視為「候選不完整」,改走擋下的路。

引句:「有效、經過條款、父條款候選恰好一條 → 自動用它」

file: `scripts/lumos:2306` `_gate_event_fit_drop` 超過 4096 就從尾端丟 `reach_clauses` 並記 `_truncated`。
file: `scripts/lumos:88201` reach 事件走 `list_key="reach_clauses"` 寫帳。
file: `scripts/lumos:87867` 現有讀者 `_choice_reach_text` 已經有處理 `reach_clauses_truncated`。

## F2
severity: minor
blocking: 否——只是事實宣稱有誤,實作不會因此做壞。

〈範圍〉9 說 C# 的覆蓋回指由別份計劃記同一種 reach 事件,S6 第二段也據此驗收。實際上 C# 平台不支援逐測試覆蓋:`coverage: true` 在 C# 只印提醒並被移出 `cov_plats`,不會產生 reach 事件。C# 專案永遠是「帳上沒有覆蓋回指」,自動帶出在 C# 走不到。S6 第二段只能靠手造帳事件來測,不代表真實流程。

引句:「C# 專案的覆蓋回指由 [[Projects/CSharp選擇點回指_計劃]] 記同一種 reach 事件」

file: `scripts/lumos:90372` C# 設 `coverage: true` 時只印「這個平台不支援逐測試覆蓋」,並把它從 `cov_plats` 拿掉。
file: `docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:152` 逐測試覆蓋那一段對 C# 不做。

## F3
severity: minor
blocking: 否——失敗時是拒寫(fail-closed),有 `--parent none` 可以繞。

〈範圍〉2 的「內容區塊尾」只算連續非空行,但 `_clause_parents` 允許空行不打斷上層。兩者不一致,會讓插入後的自驗永遠不過。

壞的輸入:`- [S1] …`,接一個空行,再接 `    - [S5] …`(縮 4 格,鬆散清單配 4 格縮排很常見)。帶 `--parent S1` 時,新條款插在空行之前、縮 2 格。插入後 S5 往上找最近一條縮排比它小的定義行,變成新條款 S6(縮 2),S5 的上層從 S1 變 S6。自驗「已有條款的上層與插入前相同」不過,整個寫回被拒。

spec 沒有為這個路徑定義拒絕原因,實作者只能照自驗失敗的泛用訊息回。〈實務隱患〉只講「插在空行之前」,沒講它會撞自驗。

引句:「父條款底下隔著空行再接縮排內容時,新子條款插在空行之前(內容區塊尾只算連續的行)」
引句:「插入前已有的每一條條款,條款指紋(`_clause_sha`)、綁的測試與上層都跟插入前相同」

file: `scripts/lumos:84038` 現有插入只認緊接的縮排續行,遇空行就停。

## F4
severity: minor
blocking: 否——只會多擋、不會寫錯。

〈用詞〉「父條款候選」只把候選換成上層一次。`_clause_parents` 本身支援任意深度,〈不做〉只說工具不新增兩層以上。

壞的輸入:計劃裡已有手寫的三層 S1、S2、S3,reach 經過 S3。

- 候選換成 S2,S2 本身有上層,被〈範圍〉2 拒絕(「S2 是 S1 的子條款」),唯一答案 S1 沒被自動採用。
- reach 經過 S3 與 S1 時,候選成了 {S2, S1} 兩條,被判成「兩條以上」擋下,其實同屬一條鏈。

另外候選沒有套用〈範圍〉2 的合格條件(在〈驗收條款〉節、是清單項、不含 tab)。候選是表格列條款時會先被選中,再在試插時被拒。

引句:「候選本身有上層的換成它的上層;去重後照條款號排序」

## F5
severity: minor
blocking: 否——只是字面與實作可能不一致,不會寫錯計劃。

〈用詞〉的上層判法,與〈範圍〉1 的堆疊實作,在中間夾了「縮排比 P 小或相等的散文行」時結果不同。

壞的輸入:`- [S1]`(縮 0)、`  - [S2]`(縮 2)、一行縮 2 的散文、`    - [S3]`(縮 4)。

- 字面:S3 最近的較小縮排定義行是 S2,但 S2 與 S3 之間有縮排不大於 2 的散文,條件不成立,「找不到就是頂層條款」。
- 堆疊:散文行只彈出縮排 ≥ 2 的 S2,S1 仍在堆疊上,S3 的上層是 S1。

預期值表 S1 的案例都沒覆蓋這種輸入。

引句:「找不到就是頂層條款。只看行的位置與縮排」
引句:「一趟由上往下、用堆疊,線性時間」

## F6
severity: minor
blocking: 否——是撤除條件量不到,不影響功能。

RETIRE-IF 第二項要數「解不出唯一父條款而擋下之後改用 `--parent none`」。但擋下時計劃與治理帳都不動,沒有任何事件,這個比例無法從帳量出。

第一項也有缺口。`--parent none` 與「沒有覆蓋回指所以寫頂層」兩者都寫出沒有 `parent` 欄的事件,分不出「大家都用 none」。

另外,記帳失敗後重跑會走「既有條款重用」那條路,事件變成 `parent_src: existing`,原本的 `flag` 或 `reach` 來源就丟了,自動帶出與人指定的比例會被稀釋。

引句:「之後改用 `--parent none` 的超過一半」
引句:「擋下時計劃與帳都沒動,出口印在訊息裡」

## F7
severity: minor
blocking: 否——是遺漏的欄位定義,補上即可。

兩處遺漏:

1. 治理帳讀取器有 `_GOV_FIELD_TYPES` 型別表,註解明寫「新增欄位時一起補進來,而且要核對各帳寫端會寫的值(含 null)」。〈範圍〉6 的 `parent`、`parent_src`、`parent_on_reach` 沒提到要登記。`parent_on_reach` 可能是 null,登記時得寫成 bool 加 NoneType。
2. `parent_on_reach` 在兩種情況沒定義:
   - reach 自動帶出時,值是 true、null 還是不帶,spec 沒講。
   - `--parent S<n>` 搭配「候選零條」(reach 經過的條款都在別份計劃)時,算 false 還是 null。〈範圍〉4 的「算得出候選而且不含」對空清單有歧義。

引句:「自己帶的父條款在不在父條款候選裡:true、false,沒有候選可比時 null」

file: `scripts/lumos:20030` 註解要求新增欄位時補進 `_GOV_FIELD_TYPES`,表本身在 `scripts/lumos:20031`。

## F8
severity: minor
blocking: 否——不影響工具自己的讀取,只影響 Markdown 渲染。

〈用詞〉只給了 `- ` 縮 2、`1. ` 縮 3 兩個例子。`10. [S10]` 的內容欄是 4,`-   [S1]`(多個空白)的內容欄也不是 2。

照 `1. ` 套用,子條款縮 3 或 2,`_clause_parents`(只看縮排)與自驗都會過,但依 CommonMark 它不是 `10. ` 清單項的內容。條款超過 9 條又用數字清單時會踩到。

引句:「縮排到父條款清單記號之後的內容欄(父條款 `- [S3] …` 頂格時子條款縮 2 格,`1. [S3] …` 時縮 3 格)」

## 實務隱患逐類

- 併發:無新增風險。寫入仍在 `_vault_write_lock` 內重讀、重算編號、重驗父條款;「自動帶出的父條款不在鎖內重算」之外,工作目錄髒了會被 `_situation_rule_dirty` 擋。
- 效能:無。`_clause_parents` 一趟線性,自驗多算一次 `clause_bindings`,量級與現有插入相同。reach 判定多一次 `_choice_seg_fill`(git grep 加雜湊)只在 `--point` 路徑,有 `_CHOICE_CLI_SCAN_TIMEOUT` 限時。
- 回退:〈回退〉三條成立。還原後舊程式讀縮排條款沒問題(已實測縮排定義行被認得),新增的治理帳欄位舊讀者不認,但不在型別表內也不會被擋。
- 冪等:`_situation_rule_point_done` 在父條款判斷之前,同一個 `--point` 重跑不受 `--parent` 影響,這點正確。

引用到的現有節點:`Systems/規格閘`(指紋與預期值表)、`Systems/guard-kill`(2 條 INVARIANT 是 rc 優先序與 `--json` 純度)、`Systems/棧別提問表態閘`。這份設計都不影響它們宣稱的行為,因為只改 `situation-rule` 的插入位置與帳欄位,沒碰 guard-kill 的 rc 與 JSON 輸出。

最嚴重 severity 是 major,blocking 共 1 條(F1)。
