severity: major

## 三問

**1. 分層與依賴方向:大致對齊,只有一處跨層。**
- 寫計劃走既有的 `_situation_rule_locked_write` 到 `_situation_rule_insert`,在原有入口加 `parent=` 參數,沒有繞過鎖和原子寫。file: `scripts/lumos:84178`。
- 記帳走 `_situation_rule_event_parts` 到 `_situation_rule_event_sub`,欄位登記進 `_GOV_FIELD_TYPES`。可為 null 的欄位寫成 `(int, type(None))`,跟同表 `row` 欄的 `(str, type(None))` 同寫法。統計走 `cmd_gov` 的列建構和 `_render_gov_choice_ruled`,跟 `_render_gov_choice_compile` 同一手法。
- 讀帳用 `_gov_vc_gate_events` 加 `_choice_ledger_aux`、手組 `sc` 再呼叫 `_choice_seg_fill`。這跟 `_choice_reach_fill`、`_choice_push_segs` 和選擇點存活清單那段的做法一致。file: `scripts/lumos:86461`、`scripts/lumos:91171`、`scripts/lumos:90525`。
- 不對齊的是 `_situation_rule_cands_scope`:它自己重寫了「檔的家節點對到哪些範圍項」,同檔已有 `_choice_scope_route2`(見 F1)。

**2. 命名與錯誤處理:對齊。**
- 擋下一律走 `_situation_rule_say` 並回 rc 2,句尾是「;計劃沒動」,跟 `_situation_rule_args_problem` 同句式。file: `scripts/lumos:84246`。
- 候選函式回「物件或 int」,呼叫端用 `isinstance(x, int)` 判斷,跟 `_situation_rule_point_check` 同一做法。
- 印到終端的外來文字都包了 `_kill_esc`。spec-trace 的 `_spec_trace_parents` 照 `_spec_trace_scope` 的寫法,任何例外都不讓指令崩,印的時候走 `_scope_show`。file: `scripts/lumos:18890`。
- 小偏差見 F3、F4、F6、F7。

**3. 第二種做法:有一處實質重複(F1),其餘是小重複。**
- `_choice_reach_clause_split` 抽成共用,並把 `_choice_scope_route1`、`_choice_layer_plans`、`_choice_layer_item_md` 改成呼叫它,這是對的做法。
- 但 `_situation_rule_cands_scope` 沒有同樣處理(見 F1)。
- 逐項查過、沒發現第二套的:
  - 圍欄判定用既有的 `_h2_section_lines(spans=)`。
  - 取計劃條款定義行用 `_clause_rows_noindex`。
  - 算縮排用 `_ns_indent`。
  - 條款指紋用 `_clause_sha`。
  - 家節點用 `_impact_home_map` 和 `_home_systems`。
  - 讀帳用 `_gov_vc_gate_events`。
  - 截斷顯示用 `_kill_esc` 加切片。
- 沒有自創逗號清單拆分或路徑正規化。

### F1 父條款候選的「家節點對範圍項」另寫了一份,跟範圍提示路二各算各的
severity: major
blocking: 是
引句:「nos = [it["no"] for it in items if {link_target(lk) for lk in WIKILINK_RE.findall(it["text"])} & mine]」
既有做法: `scripts/lumos:89056`(`_choice_scope_route2`)。它用同一條「`link_target` 正規化後的範圍項連結,跟 `_home_systems` 取得的家節點集合相交」規則。
為什麼不一致:
- 同一條規則現在有兩份。choice-points 印的「範圍項:…」提示走路二,寫回挑父條款走新的一份。
- 家節點的來源不同:路二用 `_impact_home_map(guard["tenv"])`(被讀版本的樹),新的用 `_impact_home_map(env)`。
- 之後有人改別名或錨點處理,只改一邊,人看到的提示跟工具自動帶的父條款就會對不上。
- 同一份 diff 對 `_choice_reach_clause_split` 做了共用抽出,這裡卻沒有,做法不一致。
- 改法:抽一個「範圍項清單加家節點集合,回範圍項號」的小函式,兩邊共用。

### F2 清單項內容欄的算法抄了 `_nogo_skip_lines` 一份,少了分隔線排除
severity: minor
blocking: 否
引句:「return _ns_indent(lead + re.sub(r"\S", " ", body[:m.end() - 1]) + "x", fullwidth=True)」
既有做法: `scripts/lumos:15003` 起的 `_nogo_skip_lines` 內有同一條算式,但前面多一道 `^ {0,3}([-*_])(?:[ \t]*\1){2,}` 排除分隔線。
為什麼不一致:
- 新函式只共用 `_NOGO_ITEM_RE`,沒排除分隔線。`* * *` 在不做清單算分隔線,在 `_list_item_col` 算清單項。
- 它會影響 `_clause_parents` 的 `prev_para` 和懶續行判定。
- 不直接改 `_nogo_skip_lines`,是因為 `_DOOR_RULE_VERSION` 釘了原始碼。這個原因說得通,但兩份算法已分岔。

### F3 條款編號的正規式出現第三份,多了位數上限
severity: minor
blocking: 否
引句:「_SR_PARENT_RE = re.compile(r"S[1-9][0-9]{0,5}")」
既有做法: `scripts/lumos:15240`(`_EXPECTED_CLAUSE_RE`)和 `scripts/lumos:82220`(`_KT_SIT_CID_RE`),兩支都是 `S[1-9][0-9]*`,而且都是「S<n> 編號」的既有認法。
為什麼不一致:
- 第三份帶了 `{0,5}` 上限,7 位數以上的編號只有這裡會拒。
- 結構沒錯,但接手的人要猜為什麼這裡跟另兩處不同。

### F4 缺口名稱重複了 `_CHOICE_LAYER_NAMES` 第 1、2 層的字樣
severity: minor
blocking: 否
引句:「_SR_GAP_NAMES = {"spec-missing": "規格沒寫", "body-only": "正文寫了、條款沒收"}」
既有做法: `scripts/lumos:88658`(`_CHOICE_LAYER_NAMES`)。
為什麼不一致:
- 同樣兩個字樣另存一份。`_SR_GAPS` 已經把缺口對應到層,名稱本來可以用 `_CHOICE_LAYER_NAMES[_SR_GAPS[gap]]` 取。
- 同一個 diff 裡的確認畫面已經用 `_CHOICE_LAYER_NAMES[layer]`。

### F5 續行判定在 `_situation_rule_insert` 裡有兩套
severity: minor
blocking: 否
引句:「lazy = seen and _clause_lazy_line(ln, prev_para, i in defs)」
既有做法: `scripts/lumos:84199` 一帶,頂層插入的 `while after < len(lines) and ... lines[after][:1] in (" ", "\t")`:緊接的縮排行就算續行。
為什麼不一致:
- 新的 `_clause_lazy_line` 的 docstring 說跟舊的「同一種認法」,實際不同:舊的不看上一行是不是清單項,新的要上一行是清單項或懶續行。
- 同一個函式裡,`--parent none` 走舊規則,有父條款走新規則。
- 邊界情形(最後一條不是清單項,例如表格列或標題)兩邊會插在不同位置。
- ⚠ 判不準:舊規則本身只在頂層用,可能是刻意不套 CommonMark;交編排者裁。

### F6 第一次在 argparse 用 `epilog` 放長說明
severity: minor
blocking: 否
引句:「"AI 代跑帶它寫回的筆數會在 lumos gov --stats 單獨統計。"」
既有做法: 整個 `scripts/lumos` 沒有別處用 `epilog`。子指令的說明走 `description="什麼時候用:" + HELP_WHEN[...]`(例如 `scripts/lumos:95457`)加各旗標的 `help=`。
為什麼不一致:
- 引入新的說明放法。`situation-rule` 的 `HELP_WHEN` 也同時加了一句,說明分在兩處。
- 擋下訊息教人去看 `--help 的〈需求缺口〉`,所以這段不能放進 `HELP_WHEN`(那裡鄰居都是一句話)。
- 功能上說得通,但算新做法。

### F7 ⚠ 印計劃條款文字用的消毒強度,跟計劃文字的既有慣例不同
severity: minor
blocking: 否
引句:「return _kill_esc(_clause_body_of(line).strip())[:_SR_PARENT_SHOW] if line else ""」
既有做法: `scripts/lumos:16110`(`_scope_show`)的 docstring 說印計劃文字用 `_kill_esc(hidden=True, wide=True)`。同函式的 `_situation_rule_point_show` 印使用者給的條款文字是一般 `_kill_esc`。
為什麼不一致:
- 這裡印的是從計劃檔讀回來的條款原文(父條款本文),比較像 `_scope_show` 那一類。
- 隱形字元在終端機畫面上不會跳脫。
- 鄰居本身兩種都有,沒有單一慣例,所以標 ⚠ 交編排者。

不對齊共 7 條,其中 major 1 條

我沒有刪臨時目錄,因為這次沒有建任何臨時檔。指定的鎖檔路徑也不存在,所以沒有鎖要處理。
