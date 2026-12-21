severity: minor

三問都沒有「第二種做法」,也沒有跨層直呼。r2 修補把可貼那一行、父條款候選、自動帶、跳脫、截斷、存活分流都收回寫回指令與既有函式。我找到三處小的不一致。

## 1. 分層與依賴方向:對齊
- 〈AI 草擬〉現在直接呼叫寫回指令的函式:
  - 候選走 `_situation_rule_point_cands`(`scripts/lumos:105720`)。
  - 自動帶走 `_situation_rule_auto_ok`(`scripts/lumos:105737`)。
  - 候選清單走 `_situation_rule_cand_list`(`scripts/lumos:105654`)。
  - 可貼那一行走 `_situation_rule_insert`(`scripts/lumos:96109`)。
- 寫回指令自己的 `_situation_rule_point_parent`(`scripts/lumos:105742`)和 `_situation_rule_parent_auto`(`scripts/lumos:105782`)也改叫同一組。所以候選算法、自動帶判準、條款號算法只剩一套。
- 存活分流現在走 `_choice_human_split`(`scripts/lumos:104972`)。`_choice_draft_split` 只多分出待複核和「引句讀不到」兩類。
- 存活列抽成 `_choice_survived_rows`(`scripts/lumos:99115`),〈要人處理的〉和〈AI 草擬〉共用。
- 草稿放在 choice 顯示層,往下呼叫 situation-rule 層的函式。這個方向在 r2 之前就有(舊版已叫 `_situation_rule_cands_reach`),沒有新增反向依賴。共用函式放在 `_situation_rule_cands_scope` 旁邊,位置合既有分層。
- 每種最多 5 份改用 `_CHOICE_ASK_TOP`(`scripts/lumos:104899`),不再另設 `_CHOICE_DRAFT_TOP`。

## 2. 命名與錯誤處理:大致對齊,有兩處小差異
- 前綴 `_choice_draft_*` 和 `_situation_rule_*` 都延續既有慣例,新函式 docstring 也寫了計劃出處。
- 跳脫統一走 `_kill_esc`,shell 引號統一走 `_sh_quote`(現在連 `--test` 也包)。這和既有寫法一致。
- `_choice_draft_clause` 拿掉了 `okc.ok` 外面的 try/except,這反而對齊鄰居。`_choice_human_clauses` 的 `okc.ok(*key)`(`scripts/lumos:105121`、`scripts/lumos:105328`)本來就沒包,例外由 `_choice_draft_clause_all` 每份一層的 try/except 接住。
- 差異見 A1 與 A2。

## A1 沒有候選時的原因句另寫了一張狀態對照表
severity: minor
blocking: 否
patch 新增 `_choice_draft_nocand(st, extra)`,把 `none`、`no-clause`、`truncated` 等狀態轉成白話。寫回指令對同一批狀態已經有一套訊息:`_situation_rule_no_source`(`scripts/lumos:105763`)和 `_situation_rule_parent_auto`(`scripts/lumos:105782`)。草稿這邊字面不同、只有一半狀態有對應,之後改狀態語意要改兩處。結構上候選和狀態來源是共用的,只有措辭是第二份,所以判 minor。
引句:「def _choice_draft_nocand(st, extra):」
依據: file: `scripts/lumos:105763`

## A2 引句出處判讀:改叫低一層的函式,比對也是手寫
severity: minor
blocking: 否
`_choice_draft_origin` 直接呼叫底層讀取器 `_so_quote_section(text, _SO_QUOTE_H2_RE, "Q")`,再自己寫 `q in _so_flat(r["text"])` 比對。既有的對外入口是 `_so_quotes(text)`(`scripts/lumos:19557`),它包了同一個讀取器,另外處理「同意 P1」。其他四個呼叫端都走它(`scripts/lumos:20608`、`scripts/lumos:20912`、`scripts/lumos:21733`、`scripts/lumos:21744`)。引句落點的比對在 `_SoText.span` 也有現成的一份(`scripts/lumos:19630`)。這裡取到的 `text` 欄位兩邊相同,行為沒有分歧,只是少了一層入口。
引句:「_has, quotes, _bad = _so_quote_section(text, _SO_QUOTE_H2_RE, "Q")」
依據: file: `scripts/lumos:19557`

## A3 截斷共用函式沒收乾淨,還剩一處行內寫法
severity: minor
blocking: 否
`_choice_layer_show`(`scripts/lumos:101650`)已經取代四處區域 `show`,包括 `_choice_layer_text`、`_choice_ask_question`、`_choice_human_row` 和草稿原有的 `_choice_draft_show`。但 `scripts/lumos:105402` 還留著同一個 `_kill_esc(str(...))[:_CHOICE_LAYER_SHOW]` 行內寫法,沒改叫它。patch 沒動到那一行。
引句:「return _kill_esc(str(s or ""))[:_CHOICE_LAYER_SHOW]」
依據: file: `scripts/lumos:105402`

## 3. 第二種做法
沒有新增另一套候選算法、條款號算法、跳脫或原話判讀。唯一接近的是 A1 的措辭表。A2 是在既有讀取器上少包一層,不是另一套解析。

不對齊共 3 條,其中 major 0 條
