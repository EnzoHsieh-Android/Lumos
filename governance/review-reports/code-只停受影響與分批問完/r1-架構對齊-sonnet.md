severity: minor
模型:Claude Sonnet 5.6(`claude-sonnet-5-6`)

severity: minor

**第一問:分層與依賴方向 — 對齊**
- 新常數 `_CHOICE_ASK_NEXT` 放在 `scripts/lumos:110455`,緊接同族的 `_CHOICE_ASK_TOP`(`:110448`)與 `_CHOICE_ASK_WAIT`(`:110454`)。
- `_so_` 與 `_sd_` 的印字函式引用 `_CHOICE_*` 常數(`scripts/lumos:20549`、`:21572`),跟原本引用 `_CHOICE_OPEN`、`_CHOICE_ASK_WAIT` 的方向相同。
- `_choice_human_asks`(`:110649`)與 `_choice_push_ask_lines`(`:110864`)在原本的「其餘 N 題」那一行內插入常數,沒有新增呼叫層。
- `_so_print_rest`(`:20529`)只多一個有預設值的 `note` 參數。沒帶的呼叫端(舊符號那一段)行為照舊。

**第二問:命名與錯誤處理 — 對齊**
- 命名沿用 `_CHOICE_ASK_*`。
- 行尾註解沿用「誰裁、指哪篇哪條決策」的寫法(`scripts/lumos:110454-110455`)。
- 仍是只印提示、不改回傳碼。
- 決策 d2 的欄位齊全,跟 d1 同形(`docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:84` 起)。新增的 WHY 行也帶 `[出處:]` `[因:]` `[代價:]` `[test:]`,跟鄰居一樣。
- 測試照鄰居的做法把整句字面寫進斷言,例如 `scripts/test_lumos.py` 的 `t_spec_decisions_units_view`。

**第三問:有沒有第二種做法 — 大致對齊,一處指路不一致**
- 程式端沒有自創第二套工具。提示句抽成一個常數,四個印字點共用。
- 手冊的既有做法是「簡短重述,再指回 `lumos-project-notes` 的 `SKILL.md` 新需求第 5 點」。`skills/lumos-design-loop/SKILL.md:14`、`skills/lumos-code-loop/tiers.md:10`、`05-設計審查迴圈.md:72` 都照這樣寫。
- 唯一的例外是下面 A1。

### A1 分批規則在子手冊第 1 步另寫了一份,沒有指回單一來源
severity: minor
blocking: no
依據: file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:71`
引句:「會影響程式的題都問完、答完,才寫受影響的部分,不影響程式的只列出來、不擋動工。」
- 這句幾乎逐字重寫了 `skills/lumos-project-notes/SKILL.md:47`(新需求第 5 點)的分批規則,第 1 步本身沒有「規則在哪」的指路。
- 緊鄰的第 2 步(`:72`)有指回第 5 點,但那個指路掛在「沒人回答要停」這件事後面,讀者不一定知道分批規則也以那裡為準。
- `:97` 再用「同〈怎麼問人〉第 1 步」指到這份副本。之後第 5 點改了分批條件,這裡容易漏改。
- 建議在第 1 步句尾補上同一句指路。
- ⚠ 這算不算「第二份規則」有判斷空間。子手冊本來就會在操作步驟裡重述規則,我只把缺指路算成 minor。

不對齊共 1 條,其中 major 0 條。

(本席沒有建立臨時目錄,所以沒有需要清的東西;repo 只讀未改。)
