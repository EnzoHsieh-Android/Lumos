severity: major
model: claude-sonnet-5-6

**F1. 「只提醒不擋」跟實作相反:測試把這兩道提醒變成 CI 硬擋**
severity: major
blocking: 是
- spec 段落:〈不做〉第一條、〈範圍〉、〈實務隱患〉誤報(「提醒不擋,誤報不會卡住人」)。
- `t_skill_health_doctor_section` 直接斷言本 repo 的 `lines == []`。`lines` 包含超標和填值不一致兩類。
- 我在臨時複本的 `skills/vue-idioms/SKILL.md` 末尾加 9,000 個字,跑 `-k skill_health`,結果 59 passed、1 failed。失敗訊息是「這個 repo 的技能檔沒有超標、填值說法一致  vue-idioms 的入口頁約 15,467 token,超過上限 5,000」。
- 走到哪裡壞:手冊長大、新增一支超過 5,000 的技能,或出現 spec 自己承認會有的合理差異(誤報),PR 的全套 CI 就紅,合不進去。
- 同一支測試還要求 `sorted(limits) == sorted(bigger)`。把某支拆到 5,000 以下卻沒刪上限那一列,也會紅。
- 維護的人照 spec 會以為可以先放著。實際只能改手冊、改 `scripts/lumos` 裡的 `_SKILL_TOKEN_LIMITS`,或改測試(還要重新簽章)。spec 沒寫任何一條路。
- 兩條出路要在 spec 裡選一條:承認本 repo 會擋,並寫明怎麼調上限、怎麼放行誤報;或把那兩條斷言拿掉。
- 引句:「不擋提交、不擋推送、不寫治理帳:先看準不準。」
- file: `scripts/test_lumos.py`(`t_skill_health_doctor_section` 結尾兩個 check)

**F2. 回頭看與撤除條件的數法到時候數不到**
severity: major
blocking: 是
- spec 段落:開頭的 RETIRE-IF 與 REVISIT。
- 數法靠改手冊的人在提交訊息寫「體檢 S24」,但沒有任何地方叫人這樣寫。S24 印出的建議只講怎麼拆、怎麼統一。技能檔和 CLAUDE.md 也沒有這條。
- 專案的提交規則還要求標題不寫內部代號,照規則寫的人反而不會寫 S24。
- F1 那條路上,人是被 CI 測試紅叫去改的,看到的是測試名,不是「體檢 S24」。
- `git log --grep '體檢 S24'` 目前 0 筆。
- 「看體檢輸出」也做不到:提醒不寫帳,輸出沒有留存。
- 走到哪裡壞:2027-03-31 數出 0 次,照 RETIRE-IF 把其實有作用的機制拆掉。
- 引句:「看這兩道提醒三個月來促成幾次修改、誤報幾次(數法:因提醒而改手冊的提交」
- file: `scripts/lumos`(S24 段的 `warn_soft` advice 字串)

**F3. 部分回退的說明少列了會紅的東西**
severity: minor
blocking: 否
- spec 段落:〈回退〉「只想拿掉檢查」那一句。
- 只刪體檢段、章名輸出和測試,還會留下:
  - `Systems/lumos-cli-read` 的兩條 WHY,帶 `[test:t_skill_health_*]`,會指到不存在的測試。
  - 同篇的 RULE(估 token 係數)。
  - `Systems/loop-convergence-recording` 的 WHY,帶 `[test:t_loop_next_names_chapter]`。
- `t_loop_next_design_no_chapter` 要不要刪沒講。改測試總檔要重簽,也沒講。
- 走到哪裡壞:照做之後推送被筆記測試綁定擋下。
- 引句:「只想拿掉檢查、留著手冊用字的話,只刪體檢那一段、章名輸出和它們的測試。」

**F4. 章裡的節名改了沒有東西會紅**
severity: minor
blocking: 否
- spec 段落:S6。
- `_CL_PHASE_CHAPTERS` 的後半句寫死了節名〈停手與護欄〉和〈收尾順序〉。
- `t_loop_next_names_chapter` 只用正則抓 `.md` 檔名,驗檔案在不在,不驗節名。
- 走到哪裡壞:章內節改名後,`loop next` 繼續印舊節名,測試全綠。目前兩個節名都存在。
- 引句:「輸出 應 講出這一步要讀的章,章的檔案真的存在」
- file: `scripts/lumos`(`_CL_PHASE_CHAPTERS`)

**逐節結果**
- 白話、PRIOR-ART、需求原話、條款 S2 到 S5、預期值表、上限怎麼定、手冊改字比對、審計修正紀錄、依據來源:已讀,除上列外無 finding。
- 交叉引用:`Projects/技能檔矛盾清理與拆檔_計劃`、`Systems/loop-convergence-recording`、`Verification/2026-12-23_技能檔第二段拆檔逐條比對` 都存在。
- lands_in 兩篇:現況描述跟程式大致相符(上限放寬的九支跟常數表一致),缺口只有 F1,兩篇都沒寫本 repo 會被測試擋。
- 機讀輸出多的 `chapter` 欄:在 `scripts`、`governance`、`.github` 搜過,沒找到測試以外的讀者。
- 體檢段號:沒找到寫死段數或最後一段編號的文件、測試或守衛。
- 本 repo 目前跑 S24:兩項都乾淨,9 支在放行清單。

**實務隱患**
- 併發:無。只讀檔,不寫帳。
- 大輸入:無新問題。只讀 `skills/` 下的手冊,量由本 repo 自己控制。我沒有另做超長行的效能實測。
- 回退:見 F3。
- 誤報:見 F1,誤報在本 repo 會擋住 CI。
- 守衛面:`chapter` 欄不影響閘的判定。實際的守衛面變化是 F1 那支測試。

實驗用的臨時目錄已刪,審查用的工作樹沒有被我改動。

最嚴重等級:major;blocking 2 條(F1、F2)。
