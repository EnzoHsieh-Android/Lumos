severity: minor

本席只看「跟專案既有做法是否一致」，找到 1 條，屬於自寫了一支既有工具已有的切分函式。

## 三問

**1. 分層與依賴方向：對齊。**
- 依賴是單向的：`run.py` 用 `tasks.py`、`fixtures.py`，這兩支再用 `scripts/`。`score.py` 用 `scenario_probe` 與 `tasks`。沒有反向依賴。
- 借 `scripts/` 私有工具的寫法跟鄰居一樣（`governance/eval/ablation_lumos_first.py:28-31`）。原子寫入、git 環境清洗、Wilson 區間、收程序群組都沿用既有那一份（`scripts/scenario_probe.py:105`、`:612`、`:912`，`scripts/test_quality.py:48`）。
- 修補把程序清單 `LIVE` 搬到 `tasks.py`，`run.py` 取用，方向仍是 run→tasks。
- `run_group` 沒有重用 `scripts/test_quality.py:68` 的 `run_capture_command`。那支在函式裡掛訊號處理，只能在主執行緒呼叫，而這裡是執行緒池，所以不算第二種做法。

**2. 命名與錯誤處理：大致對齊。**
- 失敗以 `SystemExit` 或例外往外丟、日誌用 `print`、停止旗標用 `threading.Event`，跟 `ablation_lumos_first.py` 的 `_run_locked_batch` 一致。
- `setup_arms.py` 與 `sabotage.py` 直接讀 `sys.argv`。`governance/eval` 裡多數腳本用 `argparse`，但也有兩支直接讀 `sys.argv`，鄰居本身不一致，不列。
- `selftest.py` 自帶小執行器、函式叫 `t_*`，形狀同 `scripts/test_lumos.py`。`governance/eval/test_*.py` 則多用 unittest。兩種既有寫法並存，⚠ 交編排者，不硬判。

**3. 第二種做法：一處小的重複，見下。**

## 發現 1：筆記開頭欄位另寫了一套切法

severity: minor
blocking: 否
引句:「head, _, body = text.partition("\n---\n")」

- **位置**：`governance/eval/skills-no-regression/tasks.py` 的 `split_head`。
- **既有做法**：`scripts/lumos:544` 的 `split_frontmatter`。`score.py` 已經用 `_load_lumos()` 借 lumos 的函式，`tasks.py` 可以照做。
- **不一致在哪**：既有函式用 `strip() == "---"` 認結尾線，新函式只認一模一樣的 `\n---\n`。
- **失敗場景**：筆記結尾分隔線帶一個行尾空白（`--- `），受測者只改正文。`split_head` 會認為開頭欄位有變，`split_frontmatter` 認為沒變。這時如果沒跑過改欄位的指令，「開頭欄位用指令改」會被判沒做到。
- **實際影響**：自製小專案的筆記是自己寫的，目前看不出會踩到。所以這條只是兩套切法並存的問題。
- **歸因**：有證據的修復回歸（指這個重複是修補帶進來的）。
  - `git show 402de135:…/tasks.py` 沒有 `split_head`，那版的判法是看 `r.ev["head_edits"]`。
  - `c439362a8` 才出現 `split_head`。
- **同一案例兩版結果**：
  - 修後：在臨時目錄 clone `c439362a8`，餵上述兩段文字。`split_head` 回「開頭有變」為 True，`split_frontmatter` 回 False。
  - 修前：沒有這支函式，同一案例在舊判法下的結果沒跑，未判定。

## 修補鏡頭三問

1. **原問題修好的行為證據**：本席沒有逐組重現 G1–G7，未判定。只確認到兩版 `selftest.py` 在臨時 clone 裡用 `python3.14 -B` 跑都是「0 個沒過」。修後版多出的 `t_second_signal_also_kills_grading_command`、`t_background_grandchild_does_not_hold_the_run`、`t_regrade_leaves_voided_copies_and_rejects_empty_batch` 也都過。測試通過本身不能證明問題已解決。
2. **修補處的正常、錯誤與相鄰路徑**：上述自測涵蓋的中斷、逾時、重判路徑在修後版通過。真實模型場次沒跑（不准呼叫 `claude`），`setup_arms.py` 的匯出也沒單獨跑，這兩處未驗。
3. **新發現在修前、修後的結果**：見發現 1。

## 圖譜鏡頭

- **測試假綠形態**：`scripts/test_lumos.py` 在這個範圍只確認到新掛點 `t_skills_no_regression_selftest`。它要求 `ok t_` 多於 30 行，空跑不會過。它不是修 bug 的還原翻紅釘，那條合約不受影響。
- **test-quality-handbook、測試執行器、arch-alignment-lens**：不影響，只是在測試總檔多掛一支測試函式。
- **授權與歸屬**：不影響，新檔放在 `governance/eval/`，不是 vendored 工具檔。
- **bound-tests-gate、canary-audit、guard-kill**：不影響，這次沒動 `scripts/lumos` 或掛鉤。
- **超出上限只列名的節點**：同樣理由，不影響。
- **新增殘留**：`871231f4a..c439362a8` 沒動 `governance/residual-index.json`。`docs/.governance-log.jsonl` 新增 11 行，其中沒有 `residual-ask`，所以沒有要逐條答的殘留。
- **表態記錄**：沒有 `tension` 題。

本席的臨時目錄已刪除，repo 沒有改動。

不對齊共 1 條，其中 major 0 條。
