severity: minor

**1. 分層與依賴方向:大致對齊,有兩處小落差(A1、A2)**
- 新常數 `_ASK_WAIT` 放在 `_CHOICE_OPEN` 與 `_CHOICE_CLAUSE_NO_OK` 中間(`scripts/lumos:110220-110222`)。它跟鄰居一樣是模組層的提示字常數,由 `_so_`、`_sd_`、`_choice_` 各處組字時引用,依賴方向沒變,也沒有改任何回傳碼。
- 問人規則的全文在 `skills/lumos-project-notes/SKILL.md:47`,決策記在 `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:73`。其他手冊多半是一句摘要加「規則在某檔某節」,跟既有的手冊互指寫法一致。
- 裝工具規則的全文在 `skills/lumos-project-notes/reference.md:710` 的「工具缺席」。`skills/lumos-project-notes/SKILL.md:96` 與 `skills/lumos-code-loop/reference.md:315` 都指過去。

**2. 命名與錯誤處理:提示字寫法對齊,常數命名有一處落差(A3)**
- 新字用全形分號或括號接在既有提示後面,跟 `scripts/lumos:20547`、`:110420` 一帶的鄰居一樣。
- 常數旁的行尾註解附出處,跟 `scripts/lumos:110215-110216` 的寫法一樣。
- 沒有新增任何錯誤處理路徑。
- 圖譜新增的 WHY 行帶 `[出處:]`、`[因:]`、`[代價:]`、`[test:]`,`decisions` 欄位的鍵也齊,跟同篇既有寫法一致。

**3. 第二種做法:沒有引入**
只改文字,沒有新閘、新指令或新的資料格式。人同意才裝是沿用原本的「工具缺席」那一段改寫,沒有另開一套機制(`skills/lumos-project-notes/reference.md:710-714`)。

### A1 裝工具的裁決記在別篇節點,管那段提示字的節點沒有紀錄
severity: minor
blocking: no
依據: file: `docs/lumos-toolchain-knowledge/Systems/test-tool-hints.md:6`
引句:「提示字在 [[Systems/test-tool-hints]] 那一段」

- 這份 diff 改了 `_test_tools_brief` 印出的建議抬頭,這段由 `test-tool-hints` 管,它的職責寫著「也不替專案安裝或改任何東西」。
- 「畫面測試工具人同意才裝」的裁決卻併進 `細節出處檢查` 的 d1。那篇的職責是 spec-origin,d1 只單向指向 `test-tool-hints`。
- 被審的 patch 沒有改到 `test-tool-hints.md`。
- 專案的做法是改了程式要寫說明,就寫進那支檔的家。之後有人查 `test-tool-hints` 的決策,會看不到這條。
- 建議在 `test-tool-hints` 補一行 WHY 或 SEE 指回 d1。

### A2 Android 驗收手冊重述裝工具規則,沒有指回單一來源
severity: minor
blocking: no
依據: file: `skills/lumos-android-evidence/SKILL.md:42`
引句:「缺 Maestro 或截圖工具(或要升級)時,先列出工具名稱、來源、版本、會改到什麼,人同意才裝」

- 同一份 diff 裡,另外兩處重述(`lumos-code-loop/reference.md:315`、`lumos-project-notes/SKILL.md:96`)都指向 `reference.md` 的「工具缺席」。
- 只有這裡自己寫一份,沒有指路,也沒有帶「無人值守也一樣」。日後改規則容易漏掉這一處。
- 建議句尾加上指向「工具缺席」的指路。

### A3 ⚠ 新常數的命名前綴跟同區鄰居不一樣
severity: minor
blocking: no
依據: file: `scripts/lumos:110220`
引句:「_ASK_WAIT = "一般專案沒人回答就停下來等,標記不等於可以動工"」

- 同一區的常數全是 `_CHOICE_*`(`scripts/lumos:110215-110224`)。同樣跨 `_so_`、`_sd_` 共用的 `_CHOICE_OPEN` 也沿用這個前綴。
- `_ASK_WAIT` 是這區唯一的例外。標 ⚠ 是因為它確實不只給選擇點用,也可以解讀成刻意不掛 `_CHOICE_`。

不對齊共 3 條,其中 major 0 條
