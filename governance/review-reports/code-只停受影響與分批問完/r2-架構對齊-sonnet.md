severity: clean

我是 Claude Sonnet 5.6（`claude-sonnet-5-6`）。

**1. 分層與依賴方向：對齊**
- 新常數 `_CHOICE_ASK_NEXT`（`scripts/lumos:110455`）緊接在 `_CHOICE_OPEN`、`_CHOICE_ASK_WAIT`（`scripts/lumos:110453-110454`）後面，同一層、同樣只放提示字。
- `_so_print_rest`（`scripts/lumos:20529`）加了選填的 `note` 參數。兩個呼叫端在 `scripts/lumos:20549` 和 `scripts/lumos:21572` 傳常數進去，沒有另開第二支印字函式。
- 不需要帶這句的 `_so_print_degraded`（`scripts/lumos:20553-20554`）照舊不傳。
- `_choice_human_asks`（`scripts/lumos:110661`）和 `_choice_push_ask_lines`（`scripts/lumos:110871`）直接在原本的「其餘 N 題」那一行插入常數，沒有新增跨層呼叫。

**2. 命名與錯誤處理：對齊**
- `_CHOICE_ASK_NEXT` 沿用 `_CHOICE_ASK_*` 的命名，行尾註解指向決策編號，寫法跟 `scripts/lumos:110448`、`110454` 相同。
- 輸出仍用 `print`，以分號串接子句，跟同一行原有的寫法一致。這次沒有新增錯誤處理路徑。
- 指令說明表裡 `spec-origin`、`choice-points` 兩條（`scripts/lumos:114225` 起）照鄰近條目的做法手寫全文，沒有改成拼接常數。
- 測試沿用既有的整行比對與 `check(...)`（`scripts/test_lumos.py:230225-230233`、`230301-230307`、`231009`）。
- 決策 d2 的欄位組成跟 d1 相同。新的 `WHY:` 行在 `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md`，帶有 `[出處:]`、`[因:]`、`[代價:]`、`[test:]`，跟鄰行一致。

**3. 第二種做法：沒有引入**
- 完整規則的單一來源仍是 `skills/lumos-project-notes/SKILL.md:47`（〈2. 動手前〉新需求第 5 點）。
- 改到的手冊大多只寫一句短版，再指回該節或指回 05 手冊。例如 `skills/lumos-project-notes/commands/05-設計審查迴圈.md:71`、`:97`，以及 `skills/lumos-code-loop/choice-points.md:13`。
- `05-設計審查迴圈.md:72` 重寫了「只停受影響的部分／判不出就停」幾句，比其他處詳細，但後面附了指回來源的括號。修前那一行本來就是「短述規則再指回」的寫法，所以我不列為不對齊。
  - 提醒：「判不出」那句還標著待主人複核。如果之後改字，這一行要跟 `SKILL.md:47`、`_CHOICE_ASK_WAIT`、相關測試一起改。
- 程式端的兩句提示各只有一個常數，各印出點都引用它，沒有各自寫一份字串。

這次只做靜態對照，沒有跑測試，也沒有改任何 repo 檔案。審查鏡頭的固定席節點因計算超時沒有附上，我照派工詞沒有補算。

不對齊共 0 條,其中 major 0 條
