severity: minor

**1. 分層與依賴方向:對齊。**
- `_choice_cmp_op` 放在 `_choice_hint_lines` 和 `_choice_boundary_hint` 之間(`scripts/lumos:91154`),跟 `_choice_int_lit`(`:91167` 附近)這類小函式同一區。
- 它只被 `_choice_hint_lines`(`:91148`)和 `_choice_boundary_hint`(`:91187`)兩個鄰居呼叫,沒有跨層直呼。這是把原本 `_choice_boundary_hint` 裡切運算子的程式抽出來共用,不是新增一套解析。
- 相等類換句沿用既有的覆寫形狀。`_CHOICE_HINT_INFECTED`、`_CHOICE_HINT_UNREACHED`(`:91122-91123`)本來就放在 `scripts/lumos`,覆寫掉 `check.py` 的 `CHOICE_KILL_HINTS`(`configs/ast-grep/kotlin-android/check.py:1478`)。新的 `_CHOICE_HINT_EQ`(`:91126`)位置和用法都一樣。
- 運算子表還是 `_CHOICE_CMP`(`:91131`)。
- `_impact_unconfirmed_homes` 讀 about_code 走的是既有入口 `_impact_home_map`(`:80259`)加 `_nodehome_key`,跟 `_impact_confirmed_homes`(`:80339`)同路。它沒有自己掃 `about_code` 欄位。
- 印出函式 `_impact_print_unconfirmed_homes` 只由 `cmd_impact` 的兩條人讀路徑呼叫,印在 JSON 路徑之外。
- `no-contract` 在 `_bound_tests_for_diff`(`:86623`)回傳,在 `_BOUND_ZERO_REASONS`(`:87751`)登記。它沿用 `st in _BOUND_ZERO_REASONS`(`:87832`)的通用印法,和 `no-pins`、`no-bound` 同一條路。`cmd_loop_fix_check` 的放行清單(`:26306`)也一併加了。

**2. 命名與錯誤處理:對齊。**
- 狀態值 `no-contract` 是小寫連字號,跟 `no-pins`、`no-bound`、`no-vault`(`:86599`、`:86638`)同形。
- 零覆蓋訊息是一句給人看的話,不是代號,格式跟鄰居一致。
- 新函式前綴都是 `_impact_`、`_choice_`,docstring 是中文。
- 段落標題 `── … ──`(`:80378`)跟 `:81014`、`:81020` 同格式,輸出走 stdout,路徑和節點名過 `_kill_esc`,跟既有輸出一致。
- `_choice_cmp_op` 切不出來就回空字串,和原本 `_choice_boundary_hint` 的 `return ""` 同一種處理。

**3. 第二種做法:沒有。**
- 沒有另一套讀 about_code 的方式、另一套運算子解析、另一套提示來源。
- 下面兩條小偏差都在同一套機制裡,不到 major。

不對齊的發現:

1. 分流門檻重寫了一份,語意有細微差。
   - `_impact_unconfirmed_homes` 自己再寫一次旋鈕判斷、`len(mine) >= _impact_about_max()` 和 `env.notes.get(n) is not None` 過濾,然後再呼叫 `_impact_confirmed_homes`。
   - 大檔判斷的時機不同:新碼是過濾掉缺節點之後才數,既有的 `_impact_confirmed_homes`(`:80339-80342`)是過濾前就數。
   - 結構沒走偏,但同一條「大檔」規則有兩種數法。
severity: minor
   blocking: 否
   引句:「mine = [n for n in _impact_home_map(env)[0].get(_nodehome_key(rel_file), []) if env.notes.get(n) is not None]」
   - 佐證 file: `scripts/lumos:80366`(對照 `scripts/lumos:80339-80342`)

2. 相等運算子集合另立一份常數。
   - `_CHOICE_EQ_OPS` 是 `_CHOICE_CMP` 鍵集合的子集,另外寫死一份,沒有從表上推。
   - 同類的運算子集合在 `_CHOICE_PREC`(`:91106`)和 `_CHOICE_OP_RE` 也各寫一份,所以這是專案現有慣例,只是又多一份要同步。
severity: minor
   blocking: 否
   引句:「_CHOICE_EQ_OPS = ("==", "!=", "===", "!==")」
   - 佐證 file: `scripts/lumos:91127`(對照 `scripts/lumos:91131`)

3. 狀態清單散落處沒同步。
   - `no-contract` 已加進程式內的三處(`:26306`、`:87538`、`:87751`)。
   - `skills/lumos-project-notes/reference.md:82` 的帳類別清單還是舊的(`no-pins / no-bound`),`_BOUND_ZERO_REASONS` 註解(`:87752`)的「三種零覆蓋」也沒改。
   - 這份 diff 沒碰 `skills/`,屬於散落同步沒補,結構沒走偏。
severity: minor
   blocking: 否
   引句:「status ∈ green / red / unfilterable / skipped / no-config / no-vault / no-pins / no-contract /」
   - 佐證 file: `skills/lumos-project-notes/reference.md:82`(對照 `scripts/lumos:87538`、`scripts/lumos:87752`)

不對齊共 3 條,其中 major 0 條。沒有判不準要標 ⚠ 的項目。

我沒有建臨時目錄,也沒有改任何檔,所以不需要刪檔。
