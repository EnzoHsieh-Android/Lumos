severity: clean

**1. 分層與依賴方向:對齊**

- 新常數 `_CHOICE_ASK_WAIT` 放在 `scripts/lumos:110274`,夾在 `_CHOICE_OPEN`(110273)與 `_CHOICE_CLAUSE_NO_OK`(110275)之間。`_so_`、`_sd_` 函式引用它,跟它們既有引用 `_CHOICE_OPEN` 的方向一樣(例如 `scripts/lumos:20543`、`21561`),沒有新的依賴方向。
- 「沒人回答就停」的全文單源在 `skills/lumos-project-notes/SKILL.md:47`,依據指向 `Systems/細節出處檢查` 決策 d1。`skills/lumos-design-loop/SKILL.md:14`、`skills/lumos-code-loop/tiers.md:10` 與 `commands/05-設計審查迴圈.md:72` 寫短述並指回單源。`commands/06-代碼審與推送.md:30` 與兩支 `target-arch-*-template.md` 只有一句結論,沒有重抄全文。
- 「同意才裝」的全文單源在 `skills/lumos-project-notes/reference.md:710` 的「工具缺席」。`SKILL.md:96`、`reference.md:1225`、`skills/lumos-code-loop/reference.md:315`、`skills/lumos-android-evidence/SKILL.md:42` 都寫短述再指過去。

**2. 命名與錯誤處理:對齊**

- 命名沿用 `_CHOICE_*` 前綴,行尾註解寫裁定出處,位置與寫法跟同區常數一致。
- 既有句子的接法是用 `;` 接在原提示後,或放進原括號裡(`scripts/lumos:20548`、`21571`、`21670`、`21706`),沒有改任何回傳碼。
- 修補新增的那一行(`_sa_answer`,`scripts/lumos:20811` 附近)用 `print` 加四格縮排,跟緊鄰的「計劃改過了」那行一樣。
- `_choice_push_ask_lines` 的提示列(`scripts/lumos:110687`)縮排八格、以冒號收尾,跟同區的標頭行一樣(`110690`,以及 `_choice_push_clause_lines` 的「引的條款讀不到 N 行:」)。
- `android-e2e-run.sh` 的字只接在既有 `say`、`die` 訊息內,沒有新增輸出管道。
- 兩篇筆記的 WHY 行帶 `[出處:]`、`[因:]`、`[代價:]`、`[test:]`,跟 `Systems/test-tool-hints.md` 鄰行寫法一致。

**3. 第二種做法:沒有引入**

- 規則仍走「手冊條文加提示字」,沒有加閘、設定或新的判定路徑。
- `out[:0] = [...]` 這種插到開頭的寫法,檔內原本就有(`scripts/lumos:4719`)。
- 「先列出來、人同意才裝」在 `scripts/lumos` 裡是直接寫字串、沒抽成常數。原本那兩句「不會替你裝」的建議語就是各自直接寫的,所以沒有偏離鄰居。

本次只做靜態對照,照派工詞沒有跑測試,也沒有建立暫存目錄,所以沒有東西要刪。

不對齊共 0 條,其中 major 0 條
