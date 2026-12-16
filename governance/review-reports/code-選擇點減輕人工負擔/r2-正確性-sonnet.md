severity: minor

審完修補。原問題的行為證據、「使用者原話」抽成共用之後的行為、推送閘多出來的型別濾網,都沒找到錯。只留一條文件措辭的小問題。

核對結果:

- **共用判法(`_plan_src_user_said`)**:計劃〈依據來源〉那邊行為沒變。
  - `_PLAN_SRC_USER_RE` 只有三個群組,引號分兩種寫法(全形「」與半形雙引號)二選一。
  - 舊寫法取群組 2 之後第一個不是 None 的,新寫法取 `group(2) or group(3) or ""`,兩者等價。
  - 引號內是空字串、半形引號、日期不合都走同一個結果。
  - 超長文字:舊的計劃那邊就沒有長度上限,新的一樣沒有。選擇點那邊照舊截在 `_CHOICE_SAID_MAX`。
  - 我跑了 `-k t_choice_user_said` 的 3 個案例,全過,包含新加的「裁」那一條。

- **推送閘型別濾網**:真的寫出來的人裁事件不會被誤濾。
  - 我對照了 `_situation_rule_event_parts` 與 `_situation_rule_event_sub` 會寫的每個欄位和 `_GOV_FIELD_TYPES`。
  - `consent`、`kill_verdict`、`recipe_id` 是字串,`gap_layer` 與 `parent_listed` 允許 None。
  - `gap_via` 永遠是字串,舊格式的 seg/row 事件也都對得上。
  - 這個濾網跟 `_choice_push_ledger` 讀 choice-kill 帳的那道同一套。
  - 新測試 `t_choice_clause_ok_sources` 的夾具少了 `consent`、`imports` 這些欄位,形狀比真的事件簡單。濾網只查有出現的欄位,所以不影響判斷。

- **測試改壞會不會紅**:
  - 三條推送閘的改壞(推送閘改讀工作目錄、不看來源欄、不濾型別)都有對應的案例會紅。
  - `t_choice_ask_merge` 的夾具原本是先加空白再拿掉,等於沒改。現在改成真的多一個連續空白,「不收斂空白」這個改壞會讓它紅。
  - `t_choice_layer_mention_notes` 把次數讓丁排最前,「只照路徑排序」會讓它紅。
  - `t_choice_clause_waive_rejects` 的 S99 原本是 `S19`,現在寫成 `S99`。
  - 跑了 `t_choice_clause_ok_sources`、`t_choice_ask_merge`、`t_choice_clause_waive`(含 rejects)、`t_choice_layer_mention_notes`、`t_choice_watch_items`,全綠。`t_choice_watch_items_edges` 沒單獨跑。

- **文件改字**:`choice-clause:Projects/<計劃名>#S<n>` 在程式、說明、手冊 06、SKILL 與舊計劃之間一致。`_CHOICE_CLAUSE_SPEC_RE` 本來就收任何字串,所以這是寫法上的說明,不是行為變更。

### 1 計劃本文與錯誤訊息還留著舊寫法 `choice-clause:<計劃>#S<n>`
severity: minor
blocking: 否
引句:「整條放行 choice-clause:Projects/<計劃名>#S<n>),不跟 --list/--ack/--all 或其他指紋一起用」
依據: file: `docs/lumos-toolchain-knowledge/Projects/選擇點減輕人工負擔_計劃.md:91`

1. 這輪把使用者會看到的訊息、`--help`、手冊 06、SKILL 和舊計劃都改成要帶 `Projects/` 的寫法。
2. 選擇點減輕人工負擔_計劃的〈範圍〉第 1 條仍寫 `lumos lint-waive choice-clause:<計劃>#S<n>`。
3. 程式裡 `_lint_waive_clause` 在定位寫法不對時印的訊息,前半也還是 `{_CHOICE_CLAUSE_PREFIX}<計劃>#S<n>`。後半有補範例,所以不算誤導。
4. 只照計劃第 1 條或那句訊息的前半去寫的人,可能漏掉 `Projects/` 而找不到計劃。
5. 這是措辭與精度問題,不影響行為。

最高等級:minor
