severity: minor

### F1 實驗用了非標準庫 Pillow,README 沒寫需要它
severity: minor
blocking: 否
引句:「from PIL import Image, ImageChops」
依據: file: `governance/eval/route-benchmark/README.md:18`
file: `governance/eval/design-check-compare-2026-12/judge.py:9`

- **跟鄰居哪裡不一樣:** 我掃過 `governance/eval/` 下其他 `.py` 的 import,沒有別的實驗用第三方 Python 套件。本份有三支用了 Pillow:`judge.py:9`、`perfect.py:8`、`selftest.py:10`。需要外部工具的鄰居會在 README 寫明,例如 `route-benchmark/README.md:18`。本份 README 全文沒提 Pillow,也沒提版本。
- **具體場景:** 只照 README「重算分數」那四行跑,不受影響,因為 `score.py`、`table.py`、`drift.py` 沒用到 Pillow。要跑表裡列的 `selftest.py`,或重跑 `evaluate.py`,在沒裝 Pillow 的機器上會直接 `ImportError`。
- **不算第二種做法:** 圖譜已有用 PIL 做量測儀器的先例(`docs/lumos-toolchain-knowledge/Projects/Maestro截圖基準比對_調研.md:32`)。同一行寫明要進 lumos 本體得改成純 Python,而本實驗沒有進本體。
- **修法:** README 補一行需要 Pillow。

### 三問逐答

**1. 分層與依賴方向:對齊,只有 F1。**
- `git grep` 在實驗資料夾外只找到 `.lumos/lint-waivers.json` 和兩篇圖譜筆記提到它,沒有正式程式引用。
- 實驗程式也沒有引用 `scripts/` 或別的實驗。
- 第三方依賴是 Pillow(見 F1)。Android 的 Gradle 依賴限在實驗自己的小專案內(`governance/eval/design-check-compare-2026-12/android/app/build.gradle.kts`)。`route-benchmark/cases/kotlin.toml` 與 `projects/` 是同類的自帶小專案。

**2. 命名與錯誤處理:沒有要列的不一致。**
- 資料夾命名 `<主題>-2026-12`,跟 `leftover-questions-2026-12`、`risk-words-2026-12` 一致。
- README、`results/`、`selftest.py` 的擺法跟 `skills-no-regression/` 一致。
- 出錯時用 `raise SystemExit("中文說明")` 停下。
- 命令列參數直接拆 `sys.argv`,鄰居兩種寫法都有(有的用 `argparse`),不列。
- 封存用 `seals/*.json`,鄰居有 `SEAL.txt`(`leftover-questions-2026-12`)和 `results/pins.json`(`skills-no-regression`),本來就不只一種,不列。

**3. 第二種做法:沒有要列的。**
- `judge.same` 在 Python 重寫了 Maestro 的比圖算法(逐點色差 10%、門檻 99.5,對照 `docs/lumos-toolchain-knowledge/Projects/Maestro截圖基準比對_調研.md:25`)。`scripts/lumos` 裡我只搜到叫用 toolkit `visual-check.sh` 的路徑,沒看到可以直接引用的比圖函式。這是離線判定用的實驗儀器,沒接任何指令,不會讓接手的人在兩套之間猜。
- Android 側直接用 Roborazzi 自己的比對,沒有另寫。
- `.lumos/lint-waivers.json` 用的是既有的豁免機制。

**表態記錄:** 沒有 `status=tension` 的題,無需查四欄。

我沒有建臨時目錄,所以沒有刪任何東西。

不對齊共 1 條,其中 major 0 條。
