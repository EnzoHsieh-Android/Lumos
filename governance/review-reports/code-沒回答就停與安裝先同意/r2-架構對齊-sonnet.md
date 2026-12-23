severity: clean

**1. 分層與依賴方向:對齊**
- 新常數 `_CHOICE_ASK_WAIT` 夾在 `_CHOICE_OPEN` 與 `_CHOICE_CLAUSE_NO_OK` 之間(`scripts/lumos:110271-110273`),跟鄰居同區。
- `_sd_` / `_so_` 那幾處照引用 `_CHOICE_OPEN` 的方式直接引用它(`scripts/lumos:21668`、`21704`、`21730`、`21800`)。這符合 `Systems/細節出處檢查.md`〈邊界〉說的「這句跟選擇點共用同一組常數」。
- 問人規則的全文放在一處:`skills/lumos-project-notes/SKILL.md:47`。`commands/05-設計審查迴圈.md:72`、`06-代碼審與推送.md:25`、`lumos-code-loop/tiers.md:10`、`choice-points.md:13`、`lumos-design-loop/SKILL.md:14` 是短述後指回去。
- 安裝規則的全文放在 `skills/lumos-project-notes/reference.md:710-714`。同檔 `:1225`、`SKILL.md:96`、`lumos-android-evidence/SKILL.md:42`、`lumos-code-loop/reference.md:315` 都指到「工具缺席」。
- ⚠ 兩份 target-arch 範本(`target-arch-android-template.md:7`、`target-arch-csharp-template.md:17`)只寫了「沒人回答就停下來等」,沒有附指路。這是範本裡的一句就地提醒,沒有另寫一份全文,我不列為 finding。

**2. 命名與錯誤處理:對齊**
- `_CHOICE_ASK_WAIT` 沿用 `_CHOICE_` 前綴,行尾註解指到決策節點,只改印出的字。
- `android-e2e-run.sh:318`、`:348` 仍走既有的 `say` / `die`,補充說明照鄰行放在全形括號裡。
- `E2E_CHECKS_FIX["no_evidence"]`(`scripts/lumos:61645`)維持「動作、動作、重跑」的一句處方寫法。
- 安裝同意那句在 `scripts/lumos:61645`、`86108`、`86142` 各寫一次字面值,沒有抽成常數。三處句型不完全相同,鄰居 `E2E_CHECKS_FIX` 也是直接重複字面值(`:61647-61648`),所以不列。

**3. 第二種做法:沒有引入**
- 兩條 `WHY:` 行帶 `[出處:] [因:] [代價:] [test:]`,跟同篇既有行一樣(`Systems/細節出處檢查.md:51-62`、`Systems/test-tool-hints.md:24`)。
- `decisions:` 的欄位是既有的那一套。跨節點用 `[[Systems/細節出處檢查]] 決策 d1` 指過去,沒有把決策抄第二份。
- 手冊互指用的是既有的「`檔名`〈節名〉第 N 點/步」寫法。
- 沒有新增閘、回傳碼分支或設定開關。

我沒有跑測試,也沒有建暫存目錄,所以沒有東西要清。

不對齊共 0 條,其中 major 0 條
