severity: major

- r2 C1:已解決
- r2 B1:已解決
- r2 B2:已解決
- r2 B3:已解決
- r2 I1:已解決(舊計劃 `選擇點存活回指條款_計劃.md` 第 242 行「或那條是 manual」與第 277 行「第 3 層,`where` 是 manual 條款 S9」的原文都對得上)
- r2 I3:已解決
- r2 I4:已解決
- r2 I2:只解決一半,見下面最後一條 minor。

---

severity: major
blocking: 是
- 段落:〈範圍〉6(`_bind_name_problem` 多擋三種)。
- 問題:新的反引號檢查整串套用,平台前綴也算在內。多平台專案裡 `android:`顯示 空狀態`` 這種「平台前綴加反引號名」,會被判成「含反引號但不是頭尾一對包住整串」而擋下。
- 走到哪壞在哪:`_bind_name_problem` 的 platform 是 None 時,guard settle 與沒帶 `--platform` 的 guard bind 都會傳整串進來(`scripts/lumos:28096`、`scripts/lumos:28426`)。
  - 改動前:`_test_name_ok` 不擋反引號,`_split_test_ref_ex` 先切前綴再拆反引號(`scripts/lumos:7138`、`scripts/lumos:7160`),所以放行。
  - 改動後:`_unwrap_backticks("android:`x y`")` 因為 `s[0]` 不是反引號而原樣回傳,新規則判擋下。
  - 這是 guard bind 與 guard settle 對既有輸入的退步。S7 預期值表只驗無前綴的名稱,抓不到。
- 引句:「`_bind_name_problem` 本身多擋三種(全庫一支,guard bind 與 guard settle 跟著擋)」
- file: `scripts/lumos:28402`

severity: major
blocking: 是
- 段落:〈範圍〉6(去空白後的名稱往下傳)。
- 問題:spec 只說「兩個呼叫端之後的插入、找既有條款、判平台」用去空白後的名稱。實際上 `--test` 的原始值在 `_situation_rule_args_problem` 之外還被用了很多處。
- 走到哪壞在哪:
  - `--seg` 路:`cmd_situation_rule` 把原始 `test` 傳給 `_situation_rule_kill`、`_situation_rule_show`、`_situation_rule_commit`(`scripts/lumos:96432` 以下)。
  - `--point` 路:`_situation_rule_point` 把原始 `test` 傳給 `_situation_rule_kill`、`_situation_rule_point_show`、`_situation_rule_commit`、`_situation_rule_point_record`,最後還用 `_choice_test_key(…, _kill_method_name(test, …))` 記帳(`scripts/lumos:96364`)。
  - 照字面只改 `_situation_rule_check` 與 `_situation_rule_point_check` 裡的名稱,輸入 ` alphaCase ` 時:
    - 檢查階段認得既有條款;
    - 新條款在 `_situation_rule_commit` 用原值插入;
    - 治理帳事件與 choice-kill 的 `killing_test` 記的是未去空白的名稱;
    - 殺傷力用帶空白的名稱組跑測試指令。
  - 同一支測試在計劃、帳與殺傷力裡的寫法分裂。
  - 這跟 `clause = (clause or "").strip()` 已在兩個入口先做的慣例不一致。
- 結論:去空白要在 `cmd_situation_rule` 與 `_situation_rule_point` 入口做一次,`args_problem` 只負責擋。spec 的 S7 只驗「找得到既有條款」,驗不到這條。
- 引句:「兩個呼叫端之後的插入、找既有條款、判平台都用這個名稱」
- file: `scripts/lumos:96378`

severity: minor
blocking: 否
- 段落:〈範圍〉8 手冊與家節點同步。
- 問題:spec 要同步的 `[[Systems/棧別提問表態閘]]` 「講寫回指令 `--test` 規則的那幾行」不存在。
  - 該節點只在第 87、172 行把 `--test` 當旗標名出現,沒有寫名稱規則(grep 空白、反引號、管線都沒有)。
  - 現行的規則只存在於 `_situation_rule_args_problem` 的擋下訊息。
  - `situation-rule --help` 的 `--test` 說明(`scripts/lumos:99751`)也只寫「綁的測試名(要已經寫好、提交)」,沒有規則可改。
  - 實作者會找不到要改的行。
- 沒列到的真正會變假的地方:
  - `Systems/test-profile-multiplatform.md:81`、`:87` 寫「名稱規則一支 `_test_name_ok`」與 guard bind 收句子名,現在 `_bind_name_problem` 另擋 `|` 與反引號形狀。
  - `guard bind` 的 help(`scripts/lumos:99661`)寫「名稱照 _test_name_ok,句子名可以」。
  - 這兩處不在 spec 範圍內。
- 引句:「[[Systems/棧別提問表態閘]] 講寫回指令 `--test` 規則的那幾行」
- file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:81`

severity: minor
blocking: 否
- 段落:〈範圍〉8(skills 手冊)。
- 問題:第八條 WHY 收窄成「第 2 層依據有提交說明就先問人」,但 spec 只要 `skills/lumos-code-loop/SKILL.md` 改第 3 層一句。
  - `SKILL.md:16` 寫「第 2 層照計劃正文補條款與邊界測試」。
  - `skills/lumos-project-notes/commands/06-代碼審與推送.md:27`(推送被擋那一列)也寫「第 2 層照正文補條款與邊界測試(同一支指令,一樣掛成子條款)」。
  - 這兩句沒有「依據是提交說明時先問人」,讀手冊的 AI 會照舊直接補。
  - 06 第 23 列的第 2 層出處有列入範圍,第 27 列與 SKILL 的第 2 層句沒有。
- 引句:「`skills/lumos-code-loop/SKILL.md` 第 3 層處置那一句」
- file: `skills/lumos-code-loop/SKILL.md:16`

severity: minor
blocking: 否
- 段落:〈範圍〉7 與第八條 WHY 的指路(對應 r2 I2 殘留)。
- 問題:第八條 WHY 的目的是讓所有引用 2026-11-24 裁定的地方都指到收窄,但還漏一份。
  - `docs/lumos-toolchain-knowledge/Projects/選擇點對應需求路線_計劃.md:34` 寫「正文寫了、條款沒收 → 照計劃正文補子條款與邊界測試,不用問人」。
  - 同一份第 32 行與第 118 行的依據表標「2026-11-24 使用者確認」。
  - 這份是第 1 步計劃的上層路線,spec 的指路清單(兩份舊計劃)沒有它。
  - 實作後它還在說第 2 層一律不用問人。
- 引句:「[[Projects/選擇點存活寫回成子條款_計劃]] 引同一條裁定的 WHY 兩行與預期值表那一列加同一個指路」
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點對應需求路線_計劃.md:34`

總結:最嚴重為 major,blocking 2 條(guard bind/settle 的平台前綴加反引號退步、寫回指令去空白名稱只傳到檢查階段)。
