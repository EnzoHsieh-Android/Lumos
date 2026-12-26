severity: major

**1. 分層與依賴方向:對齊**
- 改動都落在原本的位置:骨架常數 `_PROJECT_BODY_SKELETON`(`scripts/lumos:44235`)、規格閘那一行 `_so_gate_line`(`scripts/lumos:23061`)、報告 `_so_print`(`scripts/lumos:21746`)、代號回答 `_sa_answer`(`scripts/lumos:22063`)。
- 呼叫關係不變,規格閘仍只呼叫它印字,不影響判門與回傳碼(`scripts/lumos:19196`)。
- 改用 `_so_quote_section`(`scripts/lumos:20480`)是同層的既有下層函式,`_so_quotes` 本身就在呼叫它,不算跨層。
- 手冊規則寫在 `SKILL.md`〈2. 動手前〉,子手冊只放指路,跟 `skills/lumos-project-notes/commands/05-設計審查迴圈.md:71` 現在的寫法一樣。

**2. 命名與錯誤處理:對齊**
- 新提醒沿用 `[spec-gate] 細節出處:` 這一路的句式。「另有 N 筆不算數」跟既有的「另有 N 項沒查」同形。
- 測試名 `t_new_project_*`、`t_spec_origin_*` 跟 `scripts/lumos_tests/test_002_set_condition.py:61`、`test_133_spec_origin.py` 一致。
- 骨架提示句寫成散文,符合 `_PROJECT_BODY_SKELETON` 上方註解的規矩(`scripts/lumos:44233` 附近)。

**3. 第二種做法:部分不對齊(F1、F2)**
- 對齊的部分:
  - `自答` 表示 AI 在答,`待人` 表示人在答,跟原定義一致(`docs/lumos-toolchain-knowledge/Projects/後端工程提問與證據擴充_計劃.md:234`)。
  - 阻塞題用決策紀錄加 `已決` 結案,也是既有做法。
  - 人的原話進〈需求原話〉、題目狀態只記下文,跟既有分工相同:原話、狀態、決策各放各處。
- ⚠ `spec-origin --decisions` 已經有一套「列出沒問過的決定、追蹤沒人回答」的流程(`skills/lumos-project-notes/commands/05-設計審查迴圈.md:85`)。那一套由沒參與的 AI 列,這份由出題的 AI 自己列,時機和來源不同,我不判成第二套。快照沒有講兩邊的清單怎麼對。

**4. 落點:對齊**
- 骨架進 `lumos-cli-write`、提醒與代號回答進 `細節出處檢查`、手冊的出題行為進 `情境出題`,三篇都對得上。
- ⚠ `情境出題` 的負責範圍寫的是量測與風險面表內容源(`docs/lumos-toolchain-knowledge/Systems/情境出題.md:6`),沒有包含「問幾題、沒問到的怎麼記」。快照只說更新成現況,落地時建議順手補上這一行。鄰居沒有明確做法可對,不列為一條。

### F1 「不做」借用 `延後` 來記,等於多一種結掉題目的方式
severity: major
blocking: 是 — 同一個狀態被拿來表示相反的意思,結案也多出第二條路
引句:「不做:`--status 延後 --reason "不做:<理由>"`」
佐證 file: `docs/lumos-toolchain-knowledge/Projects/後端工程提問與證據擴充_計劃.md:232` 定義 `延後` 要附理由。`scripts/lumos:16226` 把它跟 `已決`、`已驗` 分開,指向決策的只有後兩者。
- `延後` 在現有定義裡是還沒結、以後再說。庫裡現有的理由例如「等示範跑完再定」。我搜了圖譜,沒有任何一題的理由以「不做」開頭。
- 既有的「決定不做」是記一筆決策(寫明不選什麼),再把題目標 `已決`。
- 照快照的寫法,「決定不做」和「晚點再說」只能靠理由開頭的兩個字分辨,工具分不出來。
- `scripts/lumos:16232` 只擋不可逆的題被 `自答`,不擋 `延後`。AI 因此可以用「不做」自己結掉不可逆的題,繞過「不可逆要人決定」這條既有分工。
- 要對齊的話,「不做」走決策加 `已決`,不可逆的題留 `待人`;或明講 `延後` 只表示以後再說。

### F2 `自答` 的 `source` 欄從「出處」變成放決定內容
severity: minor
blocking: 否 — 狀態和欄位結構沒變,只是欄位用法跟原定義不一致
引句:「AI 先定:`--status 自答 --source "AI 定:<定成什麼>;沒選 <另一個做法>"`」
佐證 file: `docs/lumos-toolchain-knowledge/Projects/後端工程提問與證據擴充_計劃.md:232` 定義 `自答` 附的是「出處:(檔與函式、節點連結或指令)」。同檔第 243 行的既有慣例是「不選的方案」寫進決策的 `why_chosen`。
- 快照把「定成什麼、沒選什麼」塞進 `source`,還讓下一張卡把「AI 定:」開頭當標記來讀。
- 同一份快照裡,阻塞題的「你先弄」走 `decision-add`,非阻塞題走 `source`。同一類決定因此有兩個存放處。
- 量不大時可以接受,但計劃或手冊該寫明:`source` 在「AI 定」的情況下改放決定內容,這是對原定義的擴充。

我沒有在 `/tmp/lumos-seat-work/` 建任何東西,所以沒有要清的目錄;repo 也沒有改動。

不對齊共 2 條,其中 major 1 條
