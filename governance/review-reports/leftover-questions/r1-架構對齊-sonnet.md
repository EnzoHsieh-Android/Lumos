severity: major

**1. 分層與依賴方向:大致對齊,有一處鄰居沒跟著改**
- 提醒仍放在 `_so_gate_line`(`scripts/lumos:23061`),由規格閘呼叫(`scripts/lumos:19196`),讀原話用既有的 `_so_quotes`(`scripts/lumos:20527`),新舊計劃照舊用 `_plan_sources_is_new` 加 `_so_since`。沒有跨層。
- 骨架只動 `_PROJECT_BODY_SKELETON`(`scripts/lumos:44235`),節名與規格閘讀的節一致,符合該常數註解的慣例。
- 不對齊的地方是同層的 `_so_trace_origin`,見 F2。

**2. 命名與錯誤處理:對齊**
- 新提醒沿用 `[spec-gate] 細節出處:` 開頭與「只提示不擋」的尾句;例外仍由 `_so_gate_line` 的 `try` 接住,只印一行(`scripts/lumos:23074`)。
- 測試名 `t_spec_origin_empty_quote_*`、`t_new_project_quote_section*` 跟 `scripts/lumos_tests/test_133_spec_origin.py:1197`、`scripts/lumos_tests/test_002_set_condition.py:61` 的取名方式一致。
- 骨架提示句寫成散文、不寫成會被讀成已填的格式,符合 `t_csharp_lab_fixes2_new_project`(`scripts/lumos_tests/test_126_evidence_pack.py:1921`)守的規矩。
- 新節名與「AI 先定」的用詞跟既有寫法不同,併在 F1。

**3. 第二種做法:不對齊**
`## 其餘決定` 是在正文另開一份帶下文的決定清單,跟 `pending_questions` 的功能重疊,見 F1。`governance/spec-decisions/` 的清單和 `spec-origin` 的「其餘」,手冊新文字已明寫不寫進這一節(第 5 點)。「不知道,你先弄」走既有的 `--asked` 登記路,沒有新造做法。

**4. 落點:對齊**
- `Systems/lumos-cli-write` 有〈建檔骨架對齊紀律〉一節,骨架改動寫這裡合理。
- `Systems/細節出處檢查` 的邊界寫明規格閘呼叫它、只印字(`docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:105`),`_so_gate_line` 寫這裡合理。
- ⚠ `Systems/情境出題` 的負責範圍是量測與需求風險面表,不含 SKILL 手冊的問人規則。範圍 4 只說「更新成現況」,沒有既有做法可硬判,不列 finding。

### F1 `## 其餘決定` 是待決問題之外的第二份決定清單
severity: major
blocking: 是 — 同一種資料(決定與它的下文)多了第二個存放處、第二套狀態詞,而且是正文純文字。
引句:「一件一筆、單獨看得懂,每筆寫下文」
佐證 file:
- `scripts/lumos:15435`:`PQ_STATUSES = ("待查", "自答", "待人", "延後", "已決", "已驗")`。
- `scripts/lumos:16226`:自答必附 `source`,延後必附 `reason`,由指令與 lint 把關。
- `skills/lumos-project-notes/SKILL.md:44`:手冊第 2 點本來就要求「有安全預設的自己答並寫出處」。
- `skills/lumos-project-notes/SKILL.md:46`:手冊第 4 點要求題目寫進開頭欄位、不寫正文。
- `docs/lumos-toolchain-knowledge/Systems/情境出題.md:46`:「正文那一節只放給人看的說明」。
- `docs/lumos-toolchain-knowledge/Projects/後端工程提問與證據擴充_計劃.md:110`:當初撤掉正文解析,改把結構化資料放開頭欄位。

三種下文幾乎一一對得上既有狀態:「排下一批問」對「待人」,「AI 先定」對「自答」,「不做」對「延後」加理由。計劃的〈依據來源〉只說「主人要它留在清單上、工具不讀」,沒有交代為什麼不用 `pending_questions`。

另外,計劃筆記列 AI 自己定的事,既有的節名是 `## 這份計劃裡 AI 自己補的決定`(例:`docs/lumos-toolchain-knowledge/Projects/標明細節是誰說的_計劃.md:64`)。「其餘」這個詞 `spec-origin` 的輸出也已經在用。

可行的收法有兩種:沒問到的決定用 `question-add` 記、以既有狀態表示下文;或保留這一節,但在計劃寫明它跟待決問題怎麼分、為什麼需要分開,並讓下文用詞對齊既有狀態。

### F2 「有沒有原話」在兩支相鄰讀者會變成兩種判準
severity: minor
blocking: 否 — 結構對,只影響 `spec-trace` 多印的出處欄。
引句:「只改 `_so_gate_line` 印哪一句;不影響判門、回傳碼與留痕。」
佐證 file:
- `scripts/lumos:23065`:`_so_gate_line` 現在用「有沒有這個標題」判。
- `scripts/lumos:23082`:`_so_trace_origin` 用同一個判法。

計劃只把前者改成看算數的原話。骨架從此自帶空的〈需求原話〉,所以每份新計劃跑 `spec-trace` 都會多出出處欄。〈回退〉一節把「條款追溯多印出處欄」寫成退回後才有的事,但照這份做法,不退回也會發生。要嘛兩支共用一個判法,要嘛在計劃寫明 `spec-trace` 刻意維持看標題。

不對齊共 2 條,其中 major 1 條。
