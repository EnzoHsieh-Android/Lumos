severity: minor

三個問題都沒有發現第二種做法或跨層直呼。有兩處小疏漏,都不擋。

## A1 改名 diff_range 與既有範圍命名一致,但 PITFALL 內寫的「同族先例」不精確
severity: minor
blocking: 否
引句:「欄位改名 diff_range(同族先例 diff_image、棧別表態的 diff_range),不放寬守衛」
file: `scripts/lumos:44625`

- 專案裡「git 範圍」的參數與變數,幾乎都叫 `diff_range`。例如 `cmd_lint_new`、`cmd_test_guard`、`cmd_note_shape`、`_diff_range_ends`、`_vendored_range_states`。所以新欄位名跟專案慣例一致,沒有引入第二種命名。
- `diff_image` 是截圖差異圖的路徑(`scripts/lumos:48360`),語意不同,算不上「同族先例」。
- 我沒在 `scripts/lumos` 找到其他把 `diff_range` 當治理事件 `extra` 欄位名的先例。
- 這是筆記用語不夠精確,不是程式問題。

## A2 筆記殘留舊欄位名 `diff`,測試的「沒帶 --diff 就不帶欄」斷言變弱
severity: minor
blocking: 否
引句:「lint-waive choice: 加 --diff、放行事件記 diff [出處:[[Projects/實驗回饋小修第二批_計劃]] 範圍 1、4]」
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:139`

- 這份 patch 沒動規格閘.md 第 139 行的 WHY,它仍寫「放行事件記 diff」,跟程式新欄位 `diff_range` 不一致。這句屬於「線索」,不是合約,但留著會誤導下一個讀的人。
- `scripts/test_lumos.py` 裡的斷言是 `all("diff" not in e for e in ev2[1:])`。欄位改名後,它就算有人誤寫了 `diff_range` 也不會紅,等於沒在驗。應改成檢查 `diff_range`。
- 這屬於測試品質與筆記同步,不是「寫法與既有不一致」。

## 另外兩個問題的結論(不列 finding)

- **`list(dict.fromkeys([...]))` 去重**:`scripts/lumos` 裡已有 79 處 `dict.fromkeys`,例如第 5273、8071 行,其中 5273 行就是 `list(dict.fromkeys(...))` 的保序去重。這是既有慣用法,沒有引入第二種做法。
- **`_under_root(None, mp)` 的用法**:函式文件明寫「root 是 None 就照原樣」。這正是設計好的分支,用來表示「照目前目錄」。`t_nogo_shared_helpers_used` 的斷言②也明確驗了 `_under_root(None, "a") == Path("a")`。
- 這個改法讓「絕對路徑照用、相對接 root」的判斷只留在 `_under_root`,符合守衛要求,也沒有跨層直呼。
- 行為等價:候選順序仍是「目前目錄、再派工單目錄」,絕對路徑兩個候選相同、去重後剩一個,跟原邏輯一致。
