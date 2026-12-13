severity: minor

## 三問

**1. 分層與依賴方向:基本對齊。**
- 新的 `_situation_rule_point_seg`、`_situation_rule_point_gap`、`_situation_rule_cands_*`、`_situation_rule_point_parent` 和 `_situation_rule_point_pick`,都接在 `_situation_rule_point_check` 底下,沒有繞過既有入口。
- 讀帳用 `_gov_vc_gate_events`、`_choice_ledger_aux`、`_choice_guard` 和 `_choice_seg_fill`,組 `sc` 的方式與 `scripts/lumos:86464` 同一套。
- 讀計劃用 `_clause_rows_noindex`、`_scope_items` 和 `_impact_home_map`/`_home_systems`,沒有另造底層。
- 寫計劃仍走既有的 `_situation_rule_commit` 與 `_situation_rule_locked_write`。
- `_spec_trace_parents` 照 `_spec_trace_scope`(`scripts/lumos:16167` 一帶的寫法)做成「例外不讓 spec-trace 崩」。
- 人讀版的錯誤句型,與 `_spec_trace_scope_lines`(`scripts/lumos:18890`)的「範圍欄不可得(…)」相同,也用 `_scope_show` 消毒。
- ⚠ 一處放置:`_clause_parents`、`_clause_top_parent`、`_clause_lazy_line` 和 `_list_item_col` 掛在 `_clause_*` 的名字下,卻定義在人裁寫回區塊(約 `scripts/lumos:84061-84110`)。`_clause_*` 這一族的本家在 `scripts/lumos:14735-17074`。反向被 spec-trace(`scripts/lumos:18861`)和範圍提示呼叫。這是單檔,沒有真的跨層,我不判不一致。

**2. 命名與錯誤處理:大致對齊,有幾處小偏差。**
- 終端輸出都走 `_kill_esc` 或 `_scope_show`。
- 回報錯誤用 `_situation_rule_say`,回碼 2,訊息尾巴都帶「計劃沒動」,和鄰居一致。
- `_SR_*` 常數有前例(`scripts/lumos:84565` 的 `_SR_HEAD_PACKAGE`)。
- `_GOV_FIELD_TYPES` 的登記方式、帶 `type(None)` 的寫法,與 `scripts/lumos:20068` 附近一致。
- 偏差見 F1、F3。
- ⚠ 測試夾具前綴 `_sub_` 太泛。`scripts/test_lumos.py:114627` 已有不相關的 `_sub_block`。既有夾具用 `_ckl_`、`_csr_`、`_ck_` 這類具體縮寫。純命名,不列為發現。

**3. 第二種做法:沒有 major,有 5 條 minor。**
- 沒有發現「兩套行為會分岔」的重複函式。
- 有幾處同功能小工具另起一份,見下。

### F1 條款號排序鍵另寫成具名函式,同檔既有的是行內寫法
severity: minor
blocking: 否
引句:「return int(cid[1:]) if cid[1:].isdigit() else 0」
既有做法:
- `scripts/lumos:15437` 有完全相同的行內表達式 `key=lambda x: int(x[1:]) if x[1:].isdigit() else 0`。
- `scripts/lumos:84175`、`16167`、`18883`、`89024` 等十幾處都用行內 `lambda c: int(c[1:])`,全檔沒有具名的條款號排序函式。
- 函式一族都叫 `_situation_rule_*`,`_sr_` 小寫前綴沒有前例。

為什麼算不一致:同一份 diff 裡,`_situation_rule_insert_sub` 排序用行內 lambda,`_situation_rule_cands_*` 排序卻用 `_sr_cid_key`。同一件事有兩種寫法。
歸因:這輪修補帶進來的。

### F2 分隔線正規式又多一份
severity: minor
blocking: 否
引句:「_THEMATIC_BREAK_RE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")」
既有做法:
- `scripts/lumos:15024`:`_nogo_skip_lines` 行內有字面相同的一條。
- `scripts/lumos:56947`:`_NOTELINES_RULE_RE` 是同功能的另一條,前導用 `\s{0,3}`、尾端用 `\s*`,輸入含 tab 時行為會分岔。

為什麼算不一致:同檔現在有三份分隔線判定。
作者的理由是 `_nogo_skip_lines` 被門規則版本釘住原始碼、不能改,所以抄一份。這是有意的取捨,所以只列 minor。
歸因:這輪修補帶進來的。
⚠ 要不要改成讓 `_nogo_skip_lines` 改用常數並升門規則版本,交編排者裁。

### F3 用字串內容當判斷條件
severity: minor
blocking: 否
引句:「+ ("或在那一項底下的條款定義行補上 [scope:N]" if extra == _SR_SCOPE_NO_CLAUSE else "或在計劃的範圍項補上這支檔的家節點連結")]}」
另一處引句:「say, scope = _situation_rule_say, label.startswith("計劃範圍")」
既有做法:
- 同一對函式 `_situation_rule_cands_reach` 用狀態碼 `"ok"/"none"/"truncated"/"bad"` 表達情況。
- 範圍欄的原因在 `_scope_noclause_reason`(`scripts/lumos:14656`)和 `reach_why` 這類欄位裡是資料,不拿訊息文字比對。

為什麼算不一致:
- `_situation_rule_cands_scope` 回 `"ok"` 加空候選加一句原因,呼叫端 `_situation_rule_point_parent` 再補一行 `st = "none" if st == "ok" and not cands else st`,把狀態改成 `"none"`。兩支候選函式對「沒有候選」的狀態詞不同。
- 呼叫端再用 `extra == _SR_SCOPE_NO_CLAUSE`(原因文字)和 `label.startswith("計劃範圍")`(標籤文字)分支。結構上已有 `_CHOICE_LANGS[lang].get("coverage")` 這個布林,不必靠文字判斷。

歸因:`_SR_SCOPE_NO_CLAUSE` 和 `extra ==` 比對是這輪修補帶進來的。`label.startswith` 是上一輪就有的。

### F4 「計劃#S<n>」的拆法又多一份,而且比既有的鬆
severity: minor
blocking: 否
引句:「i = c.find("#S")」
既有做法:`_kt_sit_spec_parse`(`scripts/lumos:82207`)拆的是同一個字串形狀。它用 `rsplit("#", 1)`,轉 NFC,去 `.md`,並用 `_KT_SIT_CID_RE.fullmatch` 驗條款編號。

為什麼算不一致:新的 `_choice_reach_clause_split` 取第一個 `#S`,不驗編號也不轉 NFC。遇到計劃名含 `#S` 或編號壞掉時,兩者解析結果會不同。
實際影響很小:呼叫端後面都再用 `cid in ids` 或 `v["clauses"]` 過濾,而且這是把原本三處行內拆法收成一支。歸 minor,只是兩份拆法都還在。
歸因:上一輪就有的,不在 r2-repair.patch 裡。

### F5 統計的數數與印出混在同一支渲染函式
severity: minor
blocking: 否
引句:「evs = [r for r in rows if r.get("gate") == _SITUATION_RULE_SOURCE and r.get("point")]」
既有做法:
- `_render_gov_choice`(`scripts/lumos:19554` 起)先用 `_gov_choice_counts(rows)` 彙整成 `c`。
- `_render_gov_choice_compile(c)` 只吃彙整結果、只負責印。
- 同檔的 `after`、`waive` 等計數也是在彙整階段(`scripts/lumos:19534`)算。

為什麼算不一致:新的 `_render_gov_choice_ruled(rows)` 自己重新過濾事件、數 `Counter`,數數和印出混在一起,沒走 `_gov_choice_counts`。
歸因:上一輪就有的。

## ⚠ 判不準,交編排者
- 頂層寫回(`_situation_rule_insert`)跳過最後一條緊接縮排行,規則是「縮排行就跳」。子條款(`_situation_rule_block_end`)改用「懶續行加縮排欄」的規則。兩者在空行後的縮排行上行為不同。
- 作者已在 `_clause_lazy_line` 的 docstring 註明刻意不動既有那條,理由是改了會動到既有不帶父條款的寫入位置。我認定這是有交代的取捨,不列為發現。
- 若編排者認為仍屬兩套規則,可以升為 major 討論。

不對齊共 5 條,其中 major 0 條
