severity: minor

## F1 — 新測試輔助函式 `_hk_plan` 幾乎重寫了既有的 `_sg_plan`

severity: minor
blocking: 否
引句:「def _hk_plan(kg, clauses, extra="", name="甲"):」
依據: 同一支測試檔已有 `_sg_plan(kg, name, clauses, rollback=_SG_ROLLBACK)`。它寫出的開頭欄位、`_SG_CREATED`、標題與回退節,都跟 `_hk_plan` 相同。`_hk_plan` 只多一行「## 驗收條款」標題,另有一個沒有任何呼叫端傳值的 `extra` 參數。
file: `scripts/test_lumos.py:211002`
file: `scripts/test_lumos.py:88359`

具體情境:我在臨時複本把 `_hk_plan` 的內容換成 `return _sg_plan(kg, "甲", clauses)`,再跑 `-k t_spec_gate_high_keeps`,結果 18 passed、0 failed。所以多出來的部分對這兩支測試沒有作用。之後有人改規格閘測試計劃的樣板(例如開頭欄位要多一欄),要記得兩處都改,接手的人也得猜該用哪一支。

我判 minor 不判 major:這只是測試檔裡的薄包裝,產品程式沒有多出第二套機制。

## 三問

### 1. 分層與依賴方向:對齊

- **記帳行數核對**
  - `_scope_lines_dispatch_block` 放在派工單解析那一區(`scripts/lumos:28779` 起,緊鄰 `_dispatch_seat_elems` 與 `_roster_dispatch_entries`),由 `cmd_canary` 在寫帳前呼叫。
  - 切席、取名、取材料、接路徑都沿用既有的 `_dispatch_seat_elems`、`_seat_check_names`、`_seat_check_materials`(`scripts/lumos:48401`、`48418`)和 `_under_root`(`scripts/lumos:18657`),卷證資料夾用 `_retro_dir`(`scripts/lumos:29944`)。
  - 擋下時走 `_gate_event_or_warn` 加 `return 2`,形狀跟同函式其他寫帳前的擋法一樣(`scripts/lumos:25777`、`26019`)。
- **規格閘**:`_spec_gate_high_keeps` 由 `_spec_gate_front` 呼叫,淺複製問既有的 `_plan_head`(`scripts/lumos:15740`)。`_keeps_missing` 與 `_spec_gate_repo_rel` 是把原本行內的寫法抽出來共用,風險低與風險高走同一支。
- **型錄自檢**:`_unverified_problems` 在 `main` 併進問題清單,沒有放進 `catalog_problems`(`configs/ast-grep/kotlin-android/check.py:528`),跟計劃寫的模組邊界一致。
- 沒有看到跨層直呼。

### 2. 命名與錯誤處理:對齊

- **命名**:`_..._block`、`_..._problems`、`_KEEPS_SHALLOW` 都照鄰居的慣例。
- **回傳方式**
  - `_spec_gate_high_keeps` 回 `(要印的行, 擋不擋)`,跟 `_spec_gate_twoway_static` 相同。
  - `_unverified_problems` 回 `[(編號, 原因)]`,跟 `situation_sample_problems` 相同(`check.py:796`)。
- **治理事件與統計**:事件 note 的寫法是「原因碼:數字 loop= … id=」,跟 `report-not-normalized` 那幾筆同形;`gov --stats` 只是多加一格。
- **讀派工單的容錯**:遇到一份壞掉的派工單,新函式整個放行;`_roster_dispatch_entries` 與 `_fix_dispatch_base`(`scripts/lumos:29298`)是跳過那一份繼續讀。這是計劃明寫的「判不出來一律放行」,用途不同,我不列為不一致。

### 3. 第二種做法:產品程式對齊,測試有一處重複(F1)

- `_newline_count` 是新的小工具。我搜到的既有數行寫法都是行內寫死(例:`_lint_wt_head_oversize` 的逐塊 `count(b"\n")`),沒有可以直接呼叫的同功能函式。
- 淺複製判斷在專案裡本來就有 `_git_is_shallow` 與 `_plan_head` 兩個入口,這次沿用後者,沒有新增第三種。
- 派工單沒附表態記錄,所以沒有 tension 題要查。

## 派工詞尾端的殘留提問

`49acc21a3..d3a13d120` 之間 `governance/residual-index.json` 沒有改動;`docs/.governance-log.jsonl` 多了 20 行,其中含 residual 字樣的是 0 行。依這兩處,我沒看到這次新增的殘留,所以沒有可逐條回答的問答。派工鏡頭自己那份清單因時間預算用完沒算出來,我只查了上述兩個檔。

我自己的臨時目錄已刪除,被審的工作目錄沒有改動。

不對齊共 1 條,其中 major 0 條。
