severity: major

已讀全份修訂稿。45 份判低、0 份命中,和 264 份全部、49 份命中這兩個數字,我用修訂稿的計數法重跑都對得上。其他節的結論在各條 finding 之後。

**1. 〈範圍 2〉數字條款算法:`INV_TAG_RE` 不認得 `[scope:]`,但修訂稿說它認得**

引句:「以及 `INV_TAG_RE` 認得的 `[鍵:…]` 標記,如 `[test:]`、`[manual:]`、`[scope:]`」

severity: major
blocking: 是——照字面實作,每條帶 `[scope:N]` 的條款會白得一個數字,規則密集訊號會誤報。

- **問題**:`INV_TAG_RE` 只認 `test|audit|kill|src|git|residual`、`manual`、`keeps`。`[scope:N]` 另由 `_SCOPE_TAG_RE` 處理,所以剝不掉。未知鍵(如 `[since:2026-12-05]`)也剝不掉。
- **影響**:`- [S12] [scope:1] 回 2` 的數字是 `['1','2']`,算一條。這份計劃自己每條條款都帶 `[scope:N]`,範圍覆蓋生效後新計劃也一樣。
- **實驗**:
  - 把 `[scope:1]` 加進判低 45 份的每條條款。命中從 0 份變 2 份,改剝 scope 後回到 0 份。
  - 修訂稿自己的條款,照寫的算法數出 6 條;先剝 scope 則是 3 條。
  - `[since:2026-12-05] [confirmed:2026-12-06] 回 2` 數成 7 個數字。
- **為何 S6 抓不到**:S6 的 `[manual:2026-10-23 跑 3 次]` 案例走的是 `manual` 鍵,對 `[scope:]` 沒有守衛。0/45 和 49 這兩個估算在 scope 標記普及前算的,上線後的命中率會偏高。
- **佐證**:
  - file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:6115-6116`(`_INV_TAG_KEYS` 與 `INV_TAG_RE`)
  - file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:14000,14011`(`_SCOPE_TAG_RE` 與 `_scope_marks_strip`,已有現成的剝除函式)
  - 腳本在 `/tmp/lumos-seat-work/design-規格閘四個卡點修補/邊界-sonnet/exp5.py` 與 `exp4.py`

**2. 〈範圍 2〉與〈範圍 2 事件〉:擋下事件的種類在呼叫端會被蓋成輕量審那一種**

引句:「另立種類,不混進 `nogo-light-review-missing` 的計數;寫法同 `_nogo_light_block_event`,hard 為真」

severity: major
blocking: 是——照字面實作會破壞修訂稿自己寫的「不混計數」合約,2026-12-15 到期的回頭條件數字會被污染。

- **問題**:`_spec_gate_push_one` 與推送前掃描(`_spec_gate_push_scan`)拿到 `_spec_gate_push_light` 或 `_spec_gate_push_nogo_only` 回的任何非 None 原因字串,都無條件呼叫 `_nogo_light_block_event`。
- **影響**:規則密集的擋下若只是這兩支函式回原因字串,事件就記成 `nogo-light-review-missing`。若在函式裡另寫 `dense-review-missing`,同一次擋下會記兩筆。
- **缺口**:修訂稿只說「兩支函式要改」,沒說這兩處呼叫端要依擋下原因分流。
- **次要**:`_nogo_light_block_event` 用 `why[len(prel)+1:]` 取原因,規則密集的訊息必須以 `<prel>:` 開頭,修訂稿沒規定。
- **佐證**:
  - file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:17734`
  - file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:17886`
  - file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:17685-17691`

**3. 〈範圍 2〉推送前:「-std 編號,或原編號帶輪次」的選擇邏輯不在 `_nogo_full_review_gate` 裡**

引句:「命中就走 `_nogo_full_review_gate`(-std 編號,或原編號帶輪次)判」

severity: minor
blocking: 否——只是會長出第三份重複邏輯,S7 的 -std 案例仍能過。

- **問題**:現行「先試 `-std`,再看原編號有帶輪次才試原編號」寫在 `_spec_gate_push_light` 內(`std_id`、`own`、`mine`)。`_nogo_full_review_gate` 只吃一個 `lid`。
- **影響**:規則密集的兩個新呼叫點要再抄一份,或抽出共用函式,修訂稿都沒說。只照 S7 實作,原編號帶輪次那條出口會漏,而這份計劃自己的設計審正是記在原編號。
- **另一處**:`_nogo_full_review_gate` 的擋下話寫死「逐行看被略過的那幾行」。規則密集沒有被略過的行,訊息會誤導。修訂稿沒給規則密集擋下訊息的字面。
- **佐證**:file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:17660-17670`

**4. 〈範圍 2〉預期值表列數算法:幾個寫法會算偏**

引句:「扣掉分隔列(只含 `|`、`-`、`:`、空白的行)與每段表的表頭(緊接在分隔列上一行的那列)」

severity: minor
blocking: 否——偏差方向和量都小,0/45 估算不受影響(判低的 45 份只有兩份有表,14 與 8 列)。

照修訂稿字面實跑(`_h2_section_lines` 取節):
- **佔位列吃掉真資料列**:`| - | - | - | - |` 這種佔位列整列只含 `|`、`-`、空白,被當成分隔列,它上面那列真資料被當成表頭。2 列真資料只算 1 列。
- **HTML 註解裡的表照算**:跨行 `<!-- … -->` 內的表格列算進去,`_h2_section_lines` 不會跳過。作者註解掉的舊草稿表,仍會讓規則密集命中。
- **表頭與分隔列隔空行**:表頭不是「緊接」,被當資料列多算 1。
- **沒有分隔列的表**:全部列都照算,沒有扣表頭。
- **圍欄裡的表**:0 列,符合預期。
- **縮排 4 格的表**:0 列,符合預期。
- **一列資料的段**:25 段算 25 列,命中。

佐證:實驗 `/tmp/lumos-seat-work/design-規格閘四個卡點修補/邊界-sonnet/exp6.py`

**5. 〈範圍 2〉數字條款算法:行首清單編號的剝法沒寫死**

引句:「先拿掉行首的清單編號(`1.`、`-`、`a.`、`一、`這類前綴)」

severity: minor
blocking: 否——只影響用多層或括號編號的計劃,多算一個數字,方向偏多審。

- `_CLAUSE_LEAD_RE` 認得的定義行前綴比這個舉例寬:`10)`、`1.2.`、`- [ ]`、`①`、`三、`、`| [S1] |`、`> - `。
- 只照舉例實作(例如只剝 `\d+\.`),`1.2. [S3]` 會剩 `2.`,多算一個數字。
- 建議直接剝到 `_CLAUSE_LEAD_RE` 匹配結束處,而不是另寫一套前綴規則。
- 佐證:file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:13968`

**6. 〈範圍 2〉數字條款算法:貼著英文單位的數字不算,和「貼中文照數」不對稱**

引句:「前後只排除 ASCII 英文字母、數字、底線——貼著中文的數字照數」

severity: minor
blocking: 否——這是已接受的字面計數取捨,只是〈實務隱患〉沒列這一類。

- **實測**:`- [S14] 100ms 內回 30s` 數出 0 個數字。「retry 3 times within 30s」只算 1 個。
- **影響**:英文單位貼數字(`100ms`、`30s`、`5x`、`500KB`)正是公式類條款常見寫法,也是工具要顧的英文。校準 0/45 用的是中文為主的本 repo 計劃,看不出這個落差。
- 可補一句進〈實務隱患〉,或改成只排除「前面是字母數字底線」。

**7. 〈範圍 2〉生效日:常數取「實作提交當天」,和既有慣例及新鮮度守衛不一致**

引句:「常數是實作提交當天的日期,實作時寫死成 YYYY-MM-DD;計劃日期等於生效日算生效」

severity: minor
blocking: 否——只影響實作到合併之間才建立的計劃。

- 既有 `t_high_risk_since_fresh` 與 `t_cap_world_since_parseable_and_fresh` 要求最後改常數的提交日嚴格早於常數日(同日不算)。慣例是合併日隔天,逼人在拖延合併時改常數。
- 修訂稿的常數取提交當天,又沒列新鮮度守衛。若照鄰居抄守衛,同日會紅。若不抄,實作到合併之間建立的計劃會被默默回溯要求完整設計審,和「既有計劃不回溯」矛盾。
- 這份計劃自己 `created: 2026-12-05`,實作當天落在生效日上,也會被要求。
- 佐證:
  - file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/test_lumos.py:107450-107501`
  - file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:14626`

**8. 〈範圍 4〉`low-after-impl` 事件:記在函式哪一處沒限定**

引句:「同一支擋下時記一筆治理事件(gate=spec-gate、kind=low-after-impl、nodes 是這份計劃,hard 為真,走 `_gate_event`」

severity: minor
blocking: 否——S16 與回頭條件都明講是「沒過的全是已綠」,實作者多半會放對。

- `_spec_gate_low_not_red` 有兩條擋下路徑,最後同一個 `return 1`:已綠(`if greens:`)與其他原因(註解裡的 (c))。
- 「這支擋下」若實作成函式結尾統一記,(c) 的其他原因也會記成 `low-after-impl`。
- 回頭條件要數的是「實作後才跑」的份數,這會讓數字偏高。事件應放在 `if greens:` 區塊、沒有相符留痕之後。
- 佐證:file: `/Users/enzo/harness/lumos-specgate-fixes/scripts/lumos:16915-16941`

**第 1 輪處置清單的核對**

- **G4(整節表格列)**:修了,見第 4 條的小偏差。
- **G5(數字算法)**:修了一半,見第 1、5、6 條。
- **G10(`dense-review-missing`、`low-after-impl` 的 `hard` 為真)**:文字上修了,實作銜接見第 2、8 條。
- **G11(不比內容指紋)**:`_nogo_review_unbound` 只比快照被略過行,方向正確。
- **G14(常數與 `setdefault`)**:`_expected_since` 的寫法(env 不是合法日期就退回常數)能接住哨兵值 `9999-12-31`,測試開頭的 `setdefault` 寫法與鄰居一致,沒問題。新鮮度守衛見第 7 條。

**第 2 版新段落的其他核對**

- 各節交叉引用(〈落點〉〈誤報估算〉〈實務隱患〉S1–S20)目標都存在。
- 範圍 4 的「照最後一行改 `plan_risk: high`」目標存在。
- 範圍 4 的 `templates.md` §5 原句、`SKILL.md` 的「新檔換成空殼、不要移走」,現況都對得上。
- 範圍 3 的 `_gov_row` 白名單與事件型別表是兩處,都有。
- 事件種類沒有登記表要同步(`grep` 只找到一處字面值)。

**實務隱患鏡頭(逐類)**

- **空輸入與單一輸入**:無。沒有 `## 預期值表` 節算 0 列,沒有條款算 0 條,不會崩。
- **超大輸入(效能)**:有,但不是新類。
  - `INV_TAG_RE` 遇到不收尾的 `[test:` 是平方時間:同一行 `[test:`×30000(約 180KB)要 40 秒。
  - 現行 `clause_bindings` 對同一輸入已經同樣平方(5000 次 0.52 秒對 0.49 秒),新算法等於再多算一次。
  - 8000 條、3 萬列的正常大計劃只花 0.6 秒。
  - 單人、AI 依序操作的使用情境下不報 finding,留給編排者判。
- **深層巢狀**:無。巢狀方括號只是剝不乾淨,多算,和〈實務隱患〉自述一致。
- **界線上的值**:20 列、5 條的比較(`>=`)和 S6 的 19/4 一致,沒發現越界。
- **寫法怪的輸入**:見第 4、5、6 條。全形數字、中文數字不算,已寫進〈實務隱患〉。
- **生效日邊界**:見第 7 條。環境變數不是日期時退回常數,哨兵值有效。
- **併發**:不審,依工作規則。

**總結**:最嚴重 severity 是 major,blocking 共 2 條(第 1、2 條)。
