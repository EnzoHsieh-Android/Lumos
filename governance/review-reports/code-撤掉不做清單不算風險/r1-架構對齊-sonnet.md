severity: minor

背景指令已跑完,它的輸出我寫報告前就讀過了,結論不變,以下是完整報告。

**第一問(分層與依賴方向):大致對齊,一處不對齊。**
- `_spec_gate_push_unreadable` 放在 `_plan_live` 與 `_spec_gate_push_scan` 之間(`scripts/lumos:18609`),只依賴 `env`,只由掃描那一圈呼叫(`scripts/lumos:18661`)。這跟同族「逐圈檢查回傳原因字串,由呼叫端收進 `bad`」的做法一樣(`scripts/lumos:18722` 的 `_expected_push_one`)。
- `_spec_gate_push_ctx`、`_spec_gate_ledger_index` 的位置與呼叫方向沒變(`scripts/lumos:18443`、`18461`)。
- 不對齊的是改名後的 `_LIST_ITEM_RE` 位置,見 F1。

**第二問(命名與錯誤處理):對齊。**
- `_spec_gate_push_ctx`、`_spec_gate_push_unreadable` 沿用同族的 `_spec_gate_push_*` 前綴。`_LIST_ITEM_RE`、`_repo_spec_arg` 是中性名字。
- 讀不成文字時回傳 `{prel}:讀不成文字(類別名)…`,跟 `scripts/lumos:18405`、`18700`、`18730` 的寫法一致。
- 這條原因不帶分類標籤,跟 `_spec_gate_push_stale` 一樣(`scripts/lumos:18405`)。被拿掉的舊函式原本也不帶。

**第三問(第二種做法、殘留包裝):沒有引入第二種做法,有小殘留。**
- 同族各圈本來就各自就地 try、read_text、except(`scripts/lumos:16621`、`18697`、`18727`),沒有現成的共用「讀計劃或擋下」函式。`_spec_gate_load` 是指令入口用的,會直接印訊息(`scripts/lumos:17501`),這裡不能拿來用。所以 `_spec_gate_push_unreadable` 不算另寫一套。
- 拿掉的參數(`only`、`lid`、`std`、`cur_sha_override`、`g3_sha_override`、`events`、`gov_err`、`bad`)沒看到留下死參數。
- 單一呼叫端的殘留見 F2。
- ⚠ 交編排者,不列入計數:`_spec_gate_push_ctx` 現在也只剩 `_spec_gate_push_scan` 一個呼叫端(`scripts/lumos:18626`)。它仍把讀帳的 `OSError` 收成 `err` 欄位,掃描那一圈之後還往這個 dict 掛快取,我判它仍有用途。`_light_gate_fails` 同樣只剩一個呼叫端,但它是有自己測試的獨立判定式,不建議動。

### F1 改名後的清單項正則仍留在門判定常數區

severity: minor
blocking: 否
依據: file: `scripts/lumos:99815`

引句:「清單項目:標記後一定要有空白」

`_NOGO_ITEM_RE` 原本放在門判定常數區(`scripts/lumos:15343`),是因為它屬於不做清單的門規則。這次改成中性的 `_LIST_ITEM_RE`,門規則指紋也不再收它。它現在唯一的使用者是八萬多行外的 `_list_item_col`(`scripts/lumos:99819`)。

同檔的做法是讓專用正則緊貼使用它的函式,例如 `_THEMATIC_BREAK_RE` 就定義在 `_list_item_col` 正上方(`scripts/lumos:99815`)。留在原處,接手的人會以為它仍是門判定的一部分。建議搬到 `_THEMATIC_BREAK_RE` 旁邊。

### F2 `_repo_spec_arg` 拆完只剩一個呼叫端

severity: minor
blocking: 否
依據: file: `scripts/lumos:17183`

引句:「def _repo_spec_arg(env, rel):」

這支原本有兩個呼叫端:推送擋下訊息裡的處置閘指令,以及 `_design_loop_cmd`。推送那一端拿掉後,只剩 `_design_loop_cmd` 一處呼叫(`scripts/lumos:17183`)。而 `_design_loop_cmd` 自己也只剩風險高「接著走」一個呼叫端(`scripts/lumos:18050`),形成兩層各用一次的包裝。

建議把 `_repo_spec_arg` 併進 `_design_loop_cmd`。`_design_loop_cmd` 有自己的引號測試,可以保留。

不對齊共 2 條,其中 major 0 條
