severity: major

我只讀了程式碼和筆記,沒有實跑,也沒有改任何檔。

## 1. 分層與依賴方向:大致對齊

- **`_clause_parents` 放條款讀法這層:對齊。** 它跟 `_clause_rows_noindex`、`_expected_clause_sets` 同一層,吃 `_clause_rows_noindex` 的結果,唯讀、純函式。
  - file: `scripts/lumos:15375`、`scripts/lumos:15382`
- **`_situation_rule_point_parent` 放人裁 `--point` 那一段:對齊。** 這段本來就直接呼叫 `_choice_*` 讀端的函式(`_situation_rule_point_target` 呼叫 `_choice_range`、`_choice_kill_scan`)。再呼叫 `_choice_seg_fill` 與 `_choice_reach_valid` 不算跨層。
  - file: `scripts/lumos:91090`
- **`_situation_rule_insert` 加選用參數 `parent`:對齊。** 現有簽名 `(text, clause, test, ruled=None, seg=None, row=None)`,尾端再加一個關鍵字參數合乎既有寫法。
  - file: `scripts/lumos:84018`
- **鎖內重驗:對齊。** `_situation_rule_locked_write` 已經用 `meta` 傳 `seg`/`row` 給 `_situation_rule_insert`,`parent` 走同一條路就行。
  - file: `scripts/lumos:84484`
- **設計沒講清楚的地方:試插要帶 `parent`。**
  - 現有 `_situation_rule_point_check` 在殺傷力之前用 `_situation_rule_insert(text, clause, test)` 試插,算出確認畫面要印的 `cid0`。
  - 設計把 `_situation_rule_point_parent` 描述成獨立一步,沒說它的結果要餵進這次試插。不餵的話,`cid0` 和確認畫面的位置會跟實際寫入對不上。
  - file: `scripts/lumos:91141`(試插在 `91168` 前後)

## 2. 命名與錯誤處理:對齊,有兩處小缺漏

- **旗標與離開碼:對齊。** 設計沿用 `_situation_rule_say`(印「擋下:…」到 stderr,回 2)。`--parent` 與 `--seg` 互斥的檢查跟 `--point` 的互斥檢查同位置。
  - file: `scripts/lumos:84078`、`scripts/lumos:91301`
- **argparse 命名:對齊。** dest 用 `sr_parent`,跟 `sr_point` 同一排。
  - file: `scripts/lumos:94583`
- **事件欄位:對齊。** 新欄位用 snake_case,跟鄰居 `clause_id`、`test_name` 同形。「頂層不帶、子條款才帶」這種條件展開,跟 `**({"point": …} if … else {})` 的寫法一致。
  - file: `scripts/lumos:20177`、`scripts/lumos:84441`
- **缺漏一:`_situation_rule_point_parent` 沒寫回傳形狀。** 鄰居 `_situation_rule_point_check` 回「狀態物件或 rc」,`_situation_rule_point_target` 回「tuple 或 rc」。設計只寫輸出訊息,沒寫回傳形狀。
- **缺漏二:`--parent` 的值檢查沒講放哪。** 「值不是 `S<數字>` 也不是 `none` → 離開碼 2」沒說放在 `cmd_situation_rule` 入口(跟互斥檢查一起),還是放在 `_situation_rule_args_problem`。

## 3. 第二種做法:有一處 major

**①縮排與上層判法:另寫了一套(major)。**

- 專案已經有統一的縮排寬度函式。
  - `_ns_indent(ln)` 用 `expandtabs(4)`,函式說明寫「判續行的都用這一支」。
  - 設計〈用詞〉的「縮排寬度」(tab 補到 4 的倍數)算法一樣,卻重新定義一遍,也沒提 `_ns_indent`。
  - file: `scripts/lumos:57990`
- 專案也已經有「清單記號 + 內容欄」的判法。
  - `_nogo_skip_lines` 用 `_NOGO_ITEM_RE`(`- * +` 與 `1.` `1)` 開頭)判清單項。
  - 它再用 `_ns_indent(re.sub(r"\S"," ",ln[:m.end()-1])+"x")` 算「內容起點」,要求續行縮到那一欄之後。這跟設計的「縮到清單記號之後的內容欄」是同一個東西。
  - 設計的清單記號集合(`- * +`、`1. 1)`)與 `_NOGO_ITEM_RE` 幾乎一字不差,卻沒說重用。
  - file: `scripts/lumos:14894`、`scripts/lumos:15003`、`scripts/lumos:15022-15025`
- 設計的 PRIOR-ART 只拿 `_scope_items` 當既有做法。但 `_scope_items` 只用 `ln[0].isspace()` 判子項,沒有寬度,不是同一套算法。
  - file: `scripts/lumos:16046`
- 設計新的「內容區塊尾」(縮排寬度大於父條款的連續行)另外有一套,而 `_situation_rule_insert` 現有的續行判法是 `lines[after][:1] in (" ", "\t")`。同一個函式裡會並存兩套續行判法。
  - file: `scripts/lumos:84040`
- 後果:之後改縮排規則(例如加全形空白、tab 停點)要同時改 `_ns_indent`、`_nogo_skip_lines` 與 `_clause_parents` 三處。
- 建議:`_clause_parents` 的寬度用 `_ns_indent`,清單記號與內容欄抽用 `_nogo_skip_lines` 那組寫法(或共用一個小函式)。

**②從 `reach_clauses` 拆計劃與條款號:設計沒說重用(minor)。**

- `_choice_scope_route1` 用 `c.split("#S")[0] + ".md"` 與 `"S" + c.split("#S",1)[1]`。`_choice_layer_plans` 用 `c.split("#S")[0] + ".md"`。已經是兩份行內拆法,沒有共用函式。
  - file: `scripts/lumos:88840`、`scripts/lumos:88892`
- 設計「父條款候選」會是第三份。這不算引入新做法,但應該明講抽一個共用拆法,或至少照同一個形狀寫。

**③清單記號與內容欄的現成正則:有,設計沒用(併入①)。**

- `_NOGO_ITEM_RE`(`scripts/lumos:14894`)與 `_CLAUSE_LEAD_RE`(`scripts/lumos:14578`)都是現成的。
- `_CLAUSE_LEAD_RE` 認的記號比設計的「清單項」寬很多(`> # |` 勾選框等),設計的「清單項」收窄版是新判準,理由有寫,但沒說跟 `_NOGO_ITEM_RE` 的關係。

**④讀覆蓋回指需要的守的測試(guard):設計沒交代來源(minor)。**

- `_choice_seg_fill` 要 `sc` 有 `rr`、`at_sha`、`guard`、`aux`。
  - file: `scripts/lumos:88789`
- 選擇點路徑現在的檢查流程拿不全:
  - `_situation_rule_point_target` 算了 `rng`,卻沒回傳。
  - 它沒呼叫 `_choice_guard`。
  - `_situation_rule_point_events` 只回人裁與 choice-kill 事件,沒有 `_choice_ledger_aux` 的結果。
  - file: `scripts/lumos:91090`、`scripts/lumos:91069`
- 其他呼叫端各自組 `sc`(`scripts/lumos:86264`、`88775`、`90319`、`90963`)。設計只說「現在的守的測試算不出來 → 離開碼 2」,沒講 `guard`、`aux` 從哪來。接手的人很可能再抄出第五份 `sc` 組法。
- 另外,`_choice_guard` 要建記憶體圖譜,這一步放進殺傷力之前的檢查,耗時要交代(⚠ 交編排者)。
  - file: `scripts/lumos:86928`

## 4. 落點:部分合理,有一個 ⚠

- **`Systems/規格閘` 合理。**
  - 它的負責範圍已經列了 spec-trace、gov 選擇點段、choice 與範圍。
  - 帶 `--point` 的人裁寫回的 WHY 也已經在它那裡。
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:6`、`規格閘.md:74`
  - 條款讀法(`_clause_parents`)本來也屬它。
- **`Systems/guard-kill` 不太合(minor)。**
  - 它的「不負責」寫著「挑哪些行產生壞法、治理帳的判定紀錄」。
  - 設計〈範圍〉9 明講殺傷力一行都不改,只是 C# 驗收各跑一次。
  - 這份的寫回邏輯沒有任何一塊落在它的負責範圍內,掛 lands_in 只因為「C# 驗收」。
  - file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:8`
- **`Systems/棧別提問表態閘` 勉強(minor)。**
  - 它管的是情境題路徑的 `situation-rule`(`棧別提問表態閘.md:86`、`170`)。
  - 這份只動 `--point` 路徑,而 `--point` 的 WHY 已在規格閘。
  - 手冊 06 與 `_CHOICE_PUSH_FIX` 的提示句也不是它的負責範圍。
  - 建議 lands_in 收成規格閘一篇,其他兩篇只在需要時寫連結。
- **⚠ 規格閘已經很大。**
  - 檔案 172,544 位元組,三篇裡最大;guard-kill 是 90,133,棧別提問表態閘是 70,494。
  - 專案沒有獨立的選擇點或人裁寫回 Systems 節點可分流,我不判該不該拆,交編排者。

## Findings

**A1**
severity: major
blocking: 是
`_clause_parents` 與「內容區塊尾」另寫了縮排寬度、清單記號與內容欄的判法,沒重用 `_ns_indent`(`scripts/lumos:57990`)與 `_nogo_skip_lines`、`_NOGO_ITEM_RE`(`scripts/lumos:15003`、`14894`)。
引句:「縮排寬度**:一行開頭連續的空白換算成的欄數;半形空白算 1,tab 補到下一個 4 的倍數(CommonMark 的 tab 停點)」

**A2**
severity: minor
blocking: 否
從 `reach_clauses` 拆「計劃#條款號」會是第三份行內拆法(另兩份在 `scripts/lumos:88840`、`88892`),設計沒說抽共用或照同一形狀。
引句:「有效而且分類是「經過條款」的覆蓋回指裡,計劃等於 `--plan`、在計劃現在的內容裡仍是定義行的條款」

**A3**
severity: minor
blocking: 否
讀覆蓋回指要的 `guard`、`aux`、`rng` 在選擇點路徑的檢查流程裡拿不到(`_situation_rule_point_target` 沒回 `rng`,`scripts/lumos:91090`),設計沒交代怎麼組 `sc`;各呼叫端現在各組一份。
引句:「覆蓋回指過期(無效)、分類是覆蓋不明、或現在的守的測試算不出來 → 離開碼 2」

**A4**
severity: minor
blocking: 否
`_situation_rule_point_parent` 沒寫回傳形狀,也沒說它的結果要餵進 `_situation_rule_point_check` 的試插(`scripts/lumos:91168`)與確認畫面的 `cid0`。鄰居的形狀是「狀態物件或 rc」。
引句:「`--point` 路徑決定父條款(新函式 `_situation_rule_point_parent`,在殺傷力之前、冪等檢查與「條款已存在」判斷之後)」

**A5**
severity: minor
blocking: 否
lands_in 的 `Systems/guard-kill` 與 `Systems/棧別提問表態閘` 跟這份實際改動不對位(殺傷力一行不改;`--point` 的 WHY 已在規格閘)。
引句:「C# 走同一條路,不另寫:`--point` 路徑本來就照那一行的語言挑壞法、照 `--test` 的平台跑」

⚠ 交編排者:規格閘 172KB 是否該拆(專案無既有分流節點可對照);`_choice_guard` 放進殺傷力之前的檢查的耗時沒量。

不對齊共 5 條,其中 major 1 條
