severity: minor

我只讀了 diff 與 `scripts/lumos` 的鄰居函式,沒跑測試、沒建暫存檔。

## 1. 分層與依賴方向:對齊
- 新碼放在 `scripts/lumos` 同一段 `_so_`/`_sd_` 區,依賴方向跟鄰居一樣。
  - `_so_report` 末尾多算 `out["restate"] = _sd_restate(...)`,跟同一個函式上一行的 `_sd_view` 同形(`scripts/lumos:20685` 起)。
  - `_so_print` 呼叫 `_sd_print_restate`,跟 `_so_print_items` 轉進 `_sd_print` 同方向(`scripts/lumos:20842`)。
  - `_so_gate_line` 多接 `_sd_restate_hint`,跟 `_sd_gate_hint` 接法相同(`scripts/lumos:21947`)。
- 讀〈用自己的話重述〉節用既有的 `_h2_section_lines`,跟 `_so_quote_section` 讀〈需求原話〉同一個共用函式(`scripts/lumos:19510`、`scripts/lumos:15237`)。節標題的 regex 命名(`_SD_RS_H2_RE`)也跟 `_SO_QUOTE_H2_RE`、`_SO_PROP_H2_RE`、`_SO_CLAIM_H2_RE` 同形(`scripts/lumos:19294-19296`)。
- 記回答沒另開通道:`--answer` 走既有 `_so_answer_target`,只在最前面多一個分支。回傳三元組格式 `(題號, [[值]], [附行])` 與既有路徑一致,附行用既有的 `_sd_asked_line`。
- 題號格式只擴充 `_SO_QHEAD_PAT` 的 `[vd]` → `[vdg]`,沿用「題號前綴進 regex」的做法(`scripts/lumos:19458`),沒另寫解析器。
- 沒有跨層直呼。

## 2. 命名與錯誤處理:大致對齊,一處小差異
- 對齊的部分:
  - 函式名用 `_sd_restate*`、`_sd_basis_*`,常數用 `_SD_BASIS`、`_SD_RS_*`。
  - 錯誤處理沿用既有:收件走 `_sd_shape` 回字串原因,舊清單缺欄位時 `_sd_row_ok` 用 `r.get(k, "")` 容忍。
  - 印出沿用 `_so_show`、`_sd_line`、`_so_print_capped`、`_CHOICE_OPEN`。
  - 新增欄位 `basis`、`changed` 跟 `same_as` 同樣放進 `texts`/`_sd_row`/`_sd_jsonable` 三處,沒漏。
  - 測試命名 `t_spec_restate_*`、`t_spec_decisions_basis_*` 對得上 `t_spec_decisions_*` 的慣例。
- 小差異見下面第 1 條發現。

## 3. 第二種做法:沒有
- 沒有新的 DI、狀態管理或 HTTP client。
- 沒有自創工具函式去取代鄰居已有的功能:
  - 節讀取、題號雜湊(`_choice_sha`)、全形轉換(`_SD_FULL`)、`_sd_answers` 回答對帳都重用既有的。
  - 重述的「確認狀態」從既有 `_sd_answers` 算出來,沒另存一份。
  - `_sd_basis_label` 引用既有的 `_SO_STATE_ZH` 詞彙來標分類,沒另造一套。

## 發現

severity: minor
blocking: 否
引句:「if qid.startswith("g-"):      # 舊版重述的題號:重述改過就是新的一題」
依據: file: `scripts/lumos:20921`(`_so_answer_target`),同類見 `_sd_asked` 裡的 `if i.startswith("g-"):`(`scripts/lumos:21345` 附近)
說明:既有碼從不用題號的前綴字面值分流。`d-`、`v-` 的辨認只出現在 `_SO_QHEAD_PAT` 的 regex 與 `_sd_find_group` 的資料查找。這次在兩處(`_so_answer_target`、`_sd_asked`)改用 `startswith("g-")` 的字面分流。結構沒變,只是「題的種類」從資料或 regex 判,變成多了散在兩處的前綴字串判斷。之後再加一種題號前綴時,要記得改這兩處。

⚠ 一個交編排者決定的點,我沒硬判:新碼用 `rep.get("restate")`(`scripts/lumos:20923`、`scripts/lumos:21798`、`scripts/lumos:21822`、`scripts/lumos:20868`),鄰居對 `rep["decisions"]` 一律直接下標。`_so_report` 每次都會設 `restate`(可能是 None),`.get` 並非必要。這屬防禦式寫法的風格差異,我沒列為發現。

不對齊共 1 條,其中 major 0 條
