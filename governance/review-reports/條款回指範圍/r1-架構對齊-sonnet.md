severity: major

## A1 新生效日常數另立一套,沒走〈依據來源〉的環境變數覆寫,測試造不出「新計劃」,到期還會誤擋既有測試
severity: major
blocking: 是——引入第二種生效日做法,而且照字面實作會讓測試無法驗證擋下,到期後還會誤擋既有測試。
引句:「生效日用這份自己的常數 `_SCOPE_COVER_SINCE = "2026-12-15"`(上線後給兩週讓手上的計劃補標)」

1. 鄰居的做法是「常數加環境變數覆寫函式」。〈依據來源〉有 `_plan_sources_since()`,讀 `LUMOS_PLAN_SOURCES_SINCE`,覆寫生效時往 stderr 講一次。預期值表有 `_expected_since()`,讀 `LUMOS_HIGH_RISK_EVIDENCE_SINCE`。兩者都在 `scripts/lumos:14780` 與 `scripts/lumos:14552`。
2. 計劃只寫「`_plan_sources_is_new` 多收一個選填的生效日參數」。照這個寫法,呼叫端傳進去的是裸常數,環境變數覆寫就被繞過。
3. 測試總檔 `scripts/test_lumos.py:160` 預設 `LUMOS_PLAN_SOURCES_SINCE=9999-12-31`,讓既有測試停在生效前。
   - 驗收條款 S2、S3、S6 都要造一份「新計劃」。今天是 2026-12-01,早於 12-15,新計劃要靠測試的假日期才造得出來。
   - 沒有覆寫函式就造不出來,測試只能依賴真實日期。
   - 12-15 之後,既有的規格閘與推送前測試裡「有頂層編號範圍、條款沒標 `[scope:]`」的計劃會被新道擋下。總開關沒蓋住這一道,測試會在某天無預警變紅。
4. 建議:新增 `_scope_cover_since()` 與環境變數,測試總檔預設 9999-12-31,`_plan_sources_is_new` 的參數改成傳「取生效日的函式」或字串並保留環境變數路徑。

## A2 推送前新一道沒寫要接新的原因標記與標題、尾段分流,訊息會指錯原因
severity: major
blocking: 是——擋下原因會被標題與尾段講成別的原因,使用者照提示修不對地方。
引句:「接進推送前那份擋下原因清單。不寫治理帳」

1. 鄰居的形狀是每一類原因各帶一個標記。〈依據來源〉用 `_SOURCES_PUSH_TAG`(`scripts/lumos:17346`),選擇點用 `_CHOICE_PUSH_TAG`。
2. 標記有三處接線:
   - 標題:`_spec_gate_push_bad_head` 認標記來算「N 份新計劃的〈依據來源〉不合格」。
   - 尾段:`_spec_gate_push_bad_tail` 認標記來印對應建議。
   - 分流:`_spec_gate_push_bad_tail` 靠 `not x.startswith((_SOURCES_PUSH_TAG, _CHOICE_PUSH_TAG))` 決定要不要印「規格閘要紅、推送閘要綠,兩頭夾住」那一段。
3. 計劃只說「接進清單」,沒提新標記。
   - 沒標記的原因會落到標題的預設分支,印成「N 份風險低計劃沒過(風險低不派審…)」。
   - 尾段會印「把條款的測試做綠再推」。
   - 實際上是範圍項沒條款。輸入是新計劃範圍 3 沒有條款回指,預期是標題講範圍覆蓋、尾段講補 `[scope:N]` 或 `[noclause:]`,照計劃字面得到的是風險低與測試的訊息。
4. 驗收條款 S6 只驗「擋與不擋」,不驗訊息,所以這個錯抓不到。計劃要加一個 `_SCOPE_PUSH_TAG`,並寫明 `_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail` 兩處的修改。

## A3 範圍節讀取沒走〈依據來源〉的 `_plan_sources_uncomment`,也沒沿用預期值表的「節出現兩次」判法
severity: minor
blocking: 否——是兩個既有讀節做法的邊角差異,不致算錯主流程。
引句:「標題要精確,兩者擇一,都有時取先出現的」

1. 〈依據來源〉讀節前先過 `_plan_sources_uncomment`(`scripts/lumos:15076`),所以被 HTML 註解蓋住的行不算。計劃的範圍項讀取沒有這一步。
   - 輸入:`<!-- 3. 舊項 -->` 或整段被註解掉的編號行。
   - 預期:不算範圍項。
   - 照計劃會得到:被當成範圍項,條款沒指它就誤擋。
   - 這是 `_visible_lines` 刻意不偵測註解造成的。
2. 預期值表用 `heads` 判「節出現兩次」並擋(`scripts/lumos:14722`)。計劃對同一節出現兩次不算錯,只取先出現的那一節。這是第二種處理,計劃要寫理由,或沿用擋的做法。
3. `_h2_section_lines` 的 `h2_re` 同時認 `範圍|做法`、再用 `heads` 取先出現的標題行號,這條路本身沒問題。

## A4 選擇點範圍提示兩處接法沒講清楚,跟鄰居的取圖譜方式可能不一致
severity: minor
blocking: 否——取錯圖譜版本的風險可由實作時對齊鄰居修掉。
引句:「路二的候選計劃取 `_choice_guard` 已算出的進行中計劃;`_impact_home_map` 回傳 `(homes, own)`,取第一個。」

1. `_choice_guard` 回的 `live` 與 `tenv` 是被讀版本(B 版)的樹。鄰居在 `scripts/lumos:80173` 是對 `tenv` 呼叫 `_impact_home_map(tenv)`。
   - 計劃沒寫對哪個 env 取家對照,`cmd_choice_points` 手上是 `env`(工作目錄圖譜)。
   - 用錯 env 會讓 `live`(B 版計劃路徑)與 `homes`(工作目錄的家)對不上。
2. 「取第一個」要說清楚是 `homes`。它的值是 `{檔: [家那幾篇]}`,一支檔可能有多個家,範圍項那行的連結要跟「這支檔的全部家」比對,不是取一個家。

## 第四問:lands_in 只寫 Systems/規格閘
severity: minor
blocking: 否——選擇點部分該寫的家已在規格閘,缺的是其他三處程式落點。

1. 選擇點那一部分:`_choice_seg_fill`、`_choice_points_lines`、`cmd_choice_points`、`_choice_kill_survivor_list` 的家已經在 `Systems/規格閘`。這篇的負責範圍明寫了 choice-points、存活清單,正文也有 `_choice_kill_survivor_list`。不需要另列。
2. 缺的落點有兩處:
   - spec-trace:`cmd_spec_trace` 在所有 Systems 筆記裡找不到名字。提到 spec-trace 的有 design-loop、lumos-cli-read、節點範圍與索引守衛等篇,沒有明確的家。範圍 4 的 JSON 與人讀版輸出屬於這裡。建議計劃的 lands_in 補上實際管 spec-trace 輸出的那一篇,例如 `Systems/lumos-cli-read`,或確認規格閘管它。
   - `INV_TAG_RE` 與 `_clause_block_sha`:`INV_TAG_RE` 的使用說明散在 `Systems/存量漂移守衛`、`Systems/guard-kill`、`Systems/reversibility-governance-ledger`。範圍 1 動它,這幾篇的相關 KEY 與 PITFALL 提到「剝標記」的行為,落地時要確認是否補一句。

## 已讀,無 finding
- 標記形狀:`[scope:…]` 進 `INV_TAG_RE` 的方括號家族、只在定義行有效、反引號與圍欄內不算,跟 `[test:]`、`[manual:]`、`[keeps]` 一致。
- 指紋剝法:`_clause_block_sha` 另外比照 `_KEEPS_RE` 剝 `[scope:]`,跟 `[keeps]` 的先例一致。
- 規格閘新一道插在條款綁定與預期值表之間,形狀是印一行、回 1 或 None,跟 `_spec_gate_sources_part` 同形。
- 「只查這次改到的計劃」,不走 `_spec_gate_push_candidates`,用 `_spec_gate_touched_plans`,跟 `_spec_gate_push_sources` 一致。
- 新一道不寫治理帳是計劃明說的刻意差異,不另立結構。
- 這份沒另寫範圍節解析或家節點對照,都重用 `_h2_section_lines`、`_note_lines`、`_impact_home_map`、`_choice_guard`。

臨時目錄 `/tmp/lumos-seat-work/scope-dr/架構對齊-sonnet` 沒有建立過複本,已用字面絕對路徑刪除。
