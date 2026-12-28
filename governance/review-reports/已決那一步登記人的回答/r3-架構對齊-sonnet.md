severity: minor

**1. 分層與依賴方向:對齊**

- 回答掛在 `question-set` 上,沿用現有「拿寫入鎖、讀一次、寫前重讀整份、原子寫入」的路徑。對照:`scripts/lumos:44219`(cmd_question_set)、`scripts/lumos:44133`(_pq_commit)、`scripts/lumos:42882`(atomic_write_verify)。
- 紀錄另存開頭欄位,現有讀端不改。
- 提醒放 `scripts/lumos:15015`(_lint_collect)的只提醒那一路。鄰居 `scripts/lumos:16370`(_nl_rule_pending_questions)掛在受專案開關控制的 `scripts/lumos:15385`(_lint_new_rules)。計劃寫明了不掛那裡的理由(不能被開關升成擋下),理由屬實。
- 代號仍交給 `scripts/lumos:22043`(_sa_codes),外層剝字、不放寬它,沒有反向依賴。

**2. 命名與錯誤處理:對齊**

- `question_answers` 跟 `pending_questions` 同一種命名,只登記進 `scripts/lumos:14895`(_KNOWN_FRONTMATTER_KEYS)。
- `--quote` 跟 `scripts/lumos:22178`(cmd_spec_origin)同名同義。這一版拿掉 `--who`,只是少一個旗標,沒有另立做法。
- 治理帳用指令名當閘名、要登記進 `scripts/lumos:24273`(_KNOWN_GATES)、經 `scripts/lumos:3222`(_gate_event_or_warn)、不擋的事件照 `scripts/lumos:3085`(_gov_routes_local)的規則進版控帳,都跟既有一致。

**3. 第二種做法:沒有引入,有一處要點名**

- 「現有讀開頭欄位的那支、現有加引號的那支」指得出來:`scripts/lumos:559`(parse_frontmatter)與 `scripts/lumos:42566`(fmt_list_item,底下是 `scripts/lumos:42542` 的 _yaml_quote)。我用含雙中括號與井號的紀錄實跑,讀回一字不差。
- 不沿用物件清單的理由查證屬實:
  - `scripts/lumos:16094`(pq_parse)寫死欄位名與待決題的鍵。
  - `scripts/lumos:41422`(parse_decisions)寫死 `decisions:`。
  - `scripts/lumos:16000`(_pq_scan)雖然收欄位名參數,但清單外的行套的是待決題鍵名規則,不能直接拿來用。
- 「一行字帶多個欄位、用比對式拆回」有前例:`scripts/lumos:22027`(_SA_LINES)與 `scripts/lumos:22030`(_sa_line_read)是固定句寫回、同一組範本讀回;`scripts/lumos:43762`(_stamp_parts)是一個字串拆三段。所以不算第二種做法。實作時建議照 _SA_LINES,寫與讀共用同一個範本常數。

### F1
severity: minor
blocking: 否(判準:結構對,只是沒點名「加一筆」用哪支,不是兩套做法)
引句:「用現有讀開頭欄位的那支讀、現有加引號的那支寫」

- 計劃只講了讀與加引號,沒講「往清單加一筆」用哪支。
- 最像鄰居的 `scripts/lumos:42652`(edit_fm_append)**不能用**。它用 `scripts/lumos:535`(link_target)去重,而 link_target 會在第一個 `#` 截斷。
- 實跑:紀錄 `Q7 2026-12-29 選 B 決策 #d2 …` 的比對鍵只剩 `Q7 2026-12-29 選 B 決策`。所以同一題、同一天、選同一個代號、換了決策或原話的第二筆,會被當成「已存在」而不寫。這違反「每次登記加在最後」。
- 既有該用的是 `scripts/lumos:44449`(_fm_list_insert,只插入不去重)。建議在計劃寫明用它,不要走 edit_fm_append。
- ⚠ 交編排者:這一條有一半是正確性問題,可轉給該席確認。我實跑的兩筆題號不同,各自寫得進去;「同題同天被吞」是從比對鍵推出來的,沒有另外跑。

**4. 落點:對齊**

- [[Systems/lumos-cli-write]] 已經是 `question-add`、`question-set` 與 `pending_questions` 寫法的家,範圍 1 到 4 寫進去合理,不必另開一篇。
- 範圍 5 列在 [[Systems/細節出處檢查]] 說得通,它管「人的回答」的出處,工具印的「人改口」提示(`scripts/lumos:21696`)也在它那一帶。
- 供參考,不列為不對齊:五處裡有推送前提示在 `scripts/lumos:19244`(_spec_gate_pending),屬規格閘。那篇的說明若因此要改,實作時順手寫回即可。

實驗目錄 `/tmp/lumos-seat-work/已決那一步登記人的回答/架構對齊-sonnet` 已刪,repo 沒有改動。

不對齊共 1 條。
