severity: minor

整體做法與鄰居一致,沒有引入第二種做法;有六處命名、記帳、接線上的差異,都屬 minor。有一處落點(SKILL.md 沒有家)我判不準,標 ⚠ 交編排者。

**問 1:分層與依賴方向。對齊。**
- 新增的 `_dense_signal` 與 `_dense_review_key` 是純函式,放在 `_expected_*` 與 `_nogo_*` 一族旁。
- 取表走 `_expected_table_lines`(`scripts/lumos:14891`),數條款走 `_clause_rows_noindex`(`scripts/lumos:14780` 前後),和鄰居同一條路。
- 推送前出口沿用 `_spec_gate_push_light`(`scripts/lumos:17644`)、`_nogo_light_gate`(`scripts/lumos:17506`)、`_nogo_full_review_gate`、`_nogo_light_cmd`(`scripts/lumos:16219`)。
- 簽核只動 `_cmd_signoff_expected`(`scripts/lumos:18332`),沒有跨層直呼。
- 唯一要留意的是第二把鍵要穿過四個函式的簽名,見發現 5。

**問 2:命名與錯誤處理。大致對齊,有兩處差異。**
- 擋下訊息與 rc 的寫法:`print(..., file=sys.stderr)` 加 `return 2`,跟 `scripts/lumos:18348` 一致。
- 記帳失敗不改判定:跟 `_nogo_light_block_event`(`scripts/lumos:17685`)一致。
- 事件 kind 用小寫連字號(`low-after-impl`):跟 `nogo-light-review-missing`、`expected-unsigned` 一致。
- 差異見發現 2、3、4、6。

**問 3:第二種做法。沒有。**
- 理由集合:「為什麼要輕量審」沿用同一個 `_spec_gate_push_light`,只把單一理由改成理由集合,沒有另寫一套判斷。
- 找節與數表:沒有另寫找節或數表格列的邏輯,用的是既有的 `_expected_table_lines`。
- 生效日:`_plan_effective_day` 加環境變數覆寫,跟 `_expected_since`(`scripts/lumos:14758`)、`_scope_cover_since`(`scripts/lumos:15402`)同一種寫法。
- `voluntary` 與 `origin`:`origin`(`scripts/lumos:18366`)記的是誰簽,`voluntary` 記的是這份簽核是不是必簽的,語意正交,不算重複。但區分事件變體的鄰居慣例是用 kind 或 `scope`(`scripts/lumos:19470`),見發現 2。

**問 4:落點。**
- 對齊:`Systems/規格閘` 有寫負責範圍、管 `scripts/lumos`,放密集訊號、自願簽、補法合理。
- 對齊:`Systems/lumos-cli-write` 管 `scripts/lumos`,放 new / append 擋下說明合理。
- 對齊:`Systems/每輪修補差異派工` 的 about_code 列了 `skills/lumos-design-loop/templates.md`,放 §5 與〈規格閘指定的輕量審〉合理。
- 不對齊或判不準:`Systems/design-loop` 的 about_code 只有 `scripts/lumos`。計劃把 SKILL.md 先判門段那句寫成落在這篇,但那支檔沒有任何系統節點列為家,見 ⚠ 與發現 6。

**發現**

1. 事件欄位登記沒接電(`voluntary`、`dense`)
   - 內容:`voluntary` 是新欄位,但事件欄位型別表(`scripts/lumos:19302`)與 gov 投影白名單(`scripts/lumos:19425`)只認 `origin`。鄰居每加一個事件欄位都在這兩處登記。計劃把它丟給「實作時要看」(〈實務隱患〉第 3 點)。
   - 引句:「`gov --stats` 一類統計若數 expected-signed,會把自願簽也算進去,實作時要看那幾支要不要分開數」
severity: minor
   - blocking: 否

2. 區分自願簽的方式不是既有慣例
   - 內容:專案區分同一事件的變體,用的是不同 kind(`expected-signed` 對 `expected-unsigned`),或 `(kind, scope)` 組合(`scripts/lumos:19470`)。計劃改用同 kind 加布林欄位。
   - 影響:同 kind 加布林的做法,計劃自己也承認讀帳的人分不出來。
   - 不是第二種做法,因為 `voluntary` 與 `origin` 語意不同。
severity: minor
   - blocking: 否
   - 引句:「自願簽的事件跟必簽的同一個 kind,讀帳的人分不出時以 voluntary 欄位為準」

3. 新事件沒寫 hard 旗標
   - 內容:`low-after-impl` 是擋下(rc 1)時記的。鄰居的擋下事件都寫 `hard=True`(`scripts/lumos:17688` 的 `nogo-light-review-missing`)。`hard=False` 會落入 `_GOV_LOCAL_PAIRS` 一類的本機帳分流(`scripts/lumos:1635`)。這會讓〈回頭條件〉要數的事件不在版控帳。
   - 計劃只寫了 gate 與 kind,沒寫 hard,也沒寫用 `_gate_event` 還是 `_append_governance_log`。
severity: minor
   - blocking: 否
   - 引句:「同一支擋下時記一筆治理事件(gate=spec-gate、kind=low-after-impl、nodes 是這份計劃)」

4. 版本與門檻合成一個 dict
   - 內容:鄰居的版本常數是單一整數(`_DOOR_RULE_VERSION = 17`、`_SMALL_CHANGE_RULE_VERSION = 1`、`_DOOR_SCAN_LOGIC_VERSION = 8`),門檻另放(例如 `_FACT_RECHECK_DEFAULT_DAYS`)。計劃把版本、列數門檻、條款數門檻塞進同一個 `_DENSE_RULE` dict。
   - 計劃沒提「有沒有像 `t_door_rule_version_pin` 那樣釘住輸入」。
   - 這是寫法差異,不是新機制,所以不判 major。
severity: minor
   - blocking: 否
   - 引句:「寫成一份常數 `_DENSE_RULE = {"version": 1, "table_rows": 20, "numeric_clauses": 5}`,改了就升 version」

5. 第二把鍵要改四個 `_nogo_*` 函式的簽名
   - 內容:`_nogo_review_unbound` 現在直接比 `rows != nogo_skipped`(`scripts/lumos:17487`),`_spec_gate_push_light` 開頭是 `if not nogo_skipped: return None`(`scripts/lumos:17656`)。加第二把鍵要同時改這兩處,並穿過 `_nogo_light_gate`、`_nogo_seat_ok`、`_nogo_full_review_gate`。
   - 影響:名字是 `_nogo_*`,參數卻要同時裝不做清單的行與密集指紋,命名會失準。
   - 計劃已說要穿過,結構上沒有跨層,只是改動面大、要注意命名。
severity: minor
   - blocking: 否
   - 引句:「第二把鍵要穿過它的呼叫端 `_nogo_light_gate`、`_nogo_seat_ok` 與 `_nogo_full_review_gate`」

6. 新環境變數沒說測試總開關
   - 內容:鄰居的生效日環境變數,在 `scripts/test_lumos.py:159-161` 都用 `setdefault(…, "9999-12-31")` 讓既有測試停在生效前。計劃只寫「供測試覆寫」,沒寫總開關。漏了會讓既有規格閘與推送前測試在生效日之後被新規則影響。
   - 引句:「環境變數 `LUMOS_DENSE_REVIEW_SINCE` 供測試覆寫(同 `_expected_since` 的寫法)」
severity: minor
   - blocking: 否

**⚠ 交編排者:SKILL.md 的家(判不準)**
- `skills/lumos-design-loop/SKILL.md` 沒有任何系統節點的 about_code 列它。我用 grep 查過 `Systems/` 與 `Projects/`,只有 `Systems/每輪修補差異派工.md:11` 列了同目錄的 `templates.md`。
- 計劃把 SKILL.md 先判門段那句歸到 `Systems/design-loop`,但那篇的 about_code 只有 `scripts/lumos`。依 CLAUDE.md 鐵則 5(每支檔要有家)與「改到的每支檔都得先有家」,這是專案本身的舊帳,不是這份設計新造的。
- 鄰居本身就不一致,我不硬判。需要請編排者裁:是把 SKILL.md 補進某篇的 about_code(例如 `Systems/design-loop`),還是把那句落點改寫到已有家的節點。

不對齊共 6 條,其中 major 0 條。
