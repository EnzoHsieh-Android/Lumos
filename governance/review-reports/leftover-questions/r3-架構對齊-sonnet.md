severity: major

**1. 分層與依賴方向:對齊。**
- 提醒句仍改在 `_so_gate_line`(`scripts/lumos:23061`)和 `_so_print`(`scripts/lumos:21746`)。它們呼叫同一族的讀法 `_so_quote_section`(`scripts/lumos:20480`),呼叫方向沒有變,也不碰判門和回傳碼。
- 骨架只動 `_PROJECT_BODY_SKELETON` 這個常數(`scripts/lumos:44235`)。
- 問人的規則仍寫在 `skills/lumos-project-notes/SKILL.md:42-47`,工具沒有新增跨層呼叫。

**2. 命名與錯誤處理:對齊。**
- 提醒句沿用「算數」「不算數」的說法,跟 `_so_print` 一致。
- 骨架提示句比照鄰居,不寫成會被讀成已填的格式;`t_csharp_lab_fixes2_new_project`(`scripts/lumos_tests/test_126_evidence_pack.py:1921`)守的就是這點。
- 測試名 `t_new_project_*`、`t_spec_origin_*` 與 `test_133_spec_origin.py` 的既有命名同形。

**3. 第二種做法:不對齊**,見 F1、F2、F3。
- ⚠ 自己定的題在 `source` 寫「AI 定:」加內容,不另列一條。原定義裡「有安全預設」本來就算 `自答`,前綴寫法在預期值表的來源欄也用過。只是 `source` 原本放出處,現在兼放決定內容,計劃的〈實務隱患〉已自己寫明。

**4. 落點:大致合理。**
- `Systems/lumos-cli-write` 收骨架和待決問題欄位,對得上它的〈建檔骨架對齊紀律〉與〈待決問題的兩支寫入指令〉兩節。
- `Systems/細節出處檢查` 收提醒句和 d2 的註記,也對。
- ⚠ 「問人的規則」要補進 `Systems/情境出題` 的負責範圍。那篇現在的範圍是量測與風險面表,而問人的裁定(d1、d2)記在 `Systems/細節出處檢查`。兩邊都沒有明確的既有的家,所以不硬判。

### F1 `待查` 被拿來表示「要問人、還沒輪到」,跟原本「待人」的定義不合
severity: major
blocking: 是 — 同一件事(等人回答)多出第二種記法
引句:「還沒問的 `待查`;問出去、等回答的 `待人`」
- 佐證 file: `docs/lumos-toolchain-knowledge/Projects/後端工程提問與證據擴充_計劃.md:234` 寫狀態本身說明誰在答:待人是人,自答是 AI。同檔第 236 行寫,只有人定得了的才標待人,跟問出去了沒有無關。
- 佐證 file: `scripts/lumos:48424` 初始化建第一份計劃時,還沒問任何人就用 `status="待人"`。
- 佐證 file: `scripts/lumos:43277` `question-add` 的預設是 `待查`。照新寫法,「剛記下、AI 還沒查」和「確定要問人、排下一批」分不出來。
- 對齊的做法:要人答的一律 `待人`,問過沒有另外用題目文字裡的選項與建議答案分辨。如果要改狀態的定義,就在計劃裡明講是改定義,並一起改初始化那一處。

### F2 `--asked` 題目檔的 `now` 被改成「建議答案」
severity: major
blocking: 是 — 既有介面欄位多了第二種意思,工具印出和記下的話會跟實際不符
引句:「題目檔不寫 `id`、`now` 寫建議答案的代號」
- 佐證 file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:73` 定義 `now` 是現在的做法是哪一個,都不是就寫空字串。
- 佐證 file: `scripts/lumos:22063` `_sa_answer` 用選的代號是否等於 `now` 決定記「照這樣」還是「另有說法」,並印「照現在的做法」或「跟現在的做法不同,要改」。
- 後果:新需求還沒有「現在的做法」。人選了非建議的選項,會被記成要改掉某個現行行為;之後列決定時,05 手冊第 100 行附近「人說過不要這樣」那一段可能把它撈出來。
- 對齊的做法:`now` 照原定義寫空字串。建議答案寫在題目文字裡,或者明講這份要改 `now` 的定義並同步改 05 手冊。

### F3 AI 自己定的決定多了第二份清單,沒交代跟既有「列沒講定的決定」的關係
severity: major
blocking: 是 — 同功能的兩套記錄互不相認,人可能被同一件事問兩次,也可能看到兩種狀態
引句:「沒問到的也照第 4 點記,並在回覆裡列給人看」
- 佐證 file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:85-98` 既有機制是請沒參與的 AI 列出「AI 自己選了一種做法」的地方,存成 `governance/spec-decisions/<計劃名>.before.json`。依據空的就算 AI 定的,先問五題,其餘只講幾題,不整份丟給人看。
- 佐證 file: `scripts/lumos:22406` `_sd_material` 只從需求原話判斷哪些問過了,不讀 `pending_questions`。
- 計劃新增的是由出題的 AI 自己列、記在 `pending_questions`、整份列在回覆裡給人看。〈做法〉和〈不做〉都沒寫兩份怎麼分工、同一件事以哪份為準。〈給後面兩份的接點〉還把 `pending_questions` 定成找 AI 定的決定的地方。
- 對齊的做法:在手冊加一句分工,例如記過的題在列決定那一步怎麼認成同一件、整份列出跟「其餘只講幾題」哪個適用。

不對齊共 3 條,其中 major 3 條

(本次只讀了 repo,沒有建臨時目錄或開任何程序。)
