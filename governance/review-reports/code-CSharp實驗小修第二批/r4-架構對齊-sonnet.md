severity: clean

我讀了 r4 全部 patch 和 r4 修補差異。修補只動標籤文字、對應測試和說明筆記。主線合併的部分沒有看到跟這條分支衝突的地方。

**1. 分層與依賴方向:對齊。**
- 標籤字串還放在原處 `_REQUIREMENT_LABEL`(`scripts/lumos:41616`)。三個呼叫端沒變:loop next 的應派行(`scripts/lumos:26970`)和 pitfalls 的分級說明(`scripts/lumos:72303`)用同一張表,`scripts/lumos:72299` 的註解也明寫「照 `_REQUIREMENT_LABEL`,不另寫一份」。
- 新增的 `DOTNET_OUTPUT_DIRS` 和 `DOTNET_PROJECT_EXTS` 是模組層級常數,放在 `scripts/test_quality_scan.py:26-29`,緊貼既有的 `EXCLUDED`,寫法一樣。只有 `discover` 用到它們。`scripts/test_quality_semgrep.py` 沒有自己的走訪或排除邏輯,不用同步。
- 新增的斷言放在同一支 `t_csharp_lab_fixes2_requirement_label` 裡,沿用 `m_lbl`,也沿用 `check(...)` 的既有寫法。

**2. 命名與錯誤處理:對齊。**
- 新字串「必派;缺席會提醒,處置閘不擋」跟既有標籤同格式:分號分隔、不帶括號。
- 禁用詞斷言用的詞組,逐字等於 `t_tier_lint_only_matches_codeloop_check` 的那組(`scripts/test_lumos.py:17250` 的「另外判」「只提醒」「沒有人判」「原有的告警」)。
- 我另外 grep 了「缺席只提醒」,沒有別處寫死舊字串:
  - `scripts/test_lumos.py` 的測試期望已一併改成新字串。
  - 只剩 `Projects/併發與效能表態要合約背書_計劃.md:45` 的散文用到,那是計劃筆記內文,不是程式或測試的檢查對象。
- `Systems/派工鏡頭.md` 的 WHY 行有指到 `t_tier_lint_only_matches_codeloop_check`,同時保留 `[test:]`,格式對齊。
- `scripts/test_quality_semgrep.py` 的 `except FileNotFoundError` 放在更寬的 `except (OSError, …)` 之前,輸出格式跟同檔其他 `entry.update(status=..., reason=...)` 一樣。

**3. 第二種做法:沒有。**
- 判斷是否為 .NET 專案,用 `any(n.endswith(DOTNET_PROJECT_EXTS) …)` 看同層檔名。檔裡原本沒有 .NET 專案檔的判斷,所以沒有既有做法可對。
- 排除目錄的過濾仍在 `dirs[:] = sorted(...)` 同一行式裡,跟原本結構一樣,沒有另開一套走訪。
- 禁用詞斷言是在測試裡再列一份詞,但它的用意是直接擋標籤,跟原測試檢查的是 pitfalls 整段輸出不同。詞組要同步兩處,這是維護成本,不算引入第二種做法,所以不列為 finding。
- 修補差異裡沒有新的 git 查詢、測試名比對、結果檔讀取、平台判斷、輸出跳脫,也沒有改模組全域變數的測試手法。

不對齊共 0 條,其中 major 0 條
