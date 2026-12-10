severity: clean

這一輪修補的程式碼和測試,寫法都和 `scripts/lumos` 與 `scripts/test_lumos.py` 的既有做法一致。我沒找到 major 或 minor。

**1. 分層與依賴方向:對齊。**
- `_lint_stack_advice` 改走 `_platform_decl_cfg`,這是誠實層與選擇點判「有沒有宣告」的共用入口,見 `scripts/lumos:6645`。它不再自己 `json.loads` 一份設定,也不碰 `load_platforms`。`load_platforms` 沒設定或平台名打錯時會退回 C# 預設,見 `scripts/lumos:6664` 的 docstring 與 `scripts/lumos:6700` 起。改完後依賴方向和 `_platform_declares` 相同。
- `_PA_PG_SPELLINGS` 放在 `_PA_ENGINE_NOT_CHECKED` 旁邊,和同區其他 `_PA_*` 常數同層。它只被 `_pa_validate` 讀,沒有繞過 `_pa_validate` / `_pa_need` 這條既有入口。
- `_INIT_ONBOARD_HINT` 不併進 `_CHOICE_LANGS`。理由是前者只是給人看的指路字串,後者是選擇點的執行設定。`_stack_scan_skip` 與 `_dotnet_output_dir` 的分工也是同一種理由,都已寫成註解,這是有依據的分層。

**2. 命名與錯誤處理:對齊。**
- `_lint_stack_advice` 接的例外是 `(ValueError, OSError, TypeError, RecursionError)`,與 `scripts/lumos:6664` 起的 `_platform_declares` 一模一樣。讀不了、沒宣告、平台名打錯,都退回 `_LINT_STACK_ADVICE_GENERIC`。
- engine 別種拼法沿用既有 code `engine-unsupported`,級別是 `error`,所以 `perf-assume check` 回 2。真的別家資料庫仍走 `_PA_ENGINE_NOT_CHECKED`,回 3。兩條分支和鄰近的 `engine-unsupported` 缺值那一條(`scripts/lumos:50938`)用同一個 `add("error", ...)` 呼叫形狀。
- 常數命名 `_PA_` 前綴與同組一致。
- 日期寫法改成 `_dt.datetime.now(_dt.timezone.utc).astimezone().date()`。`scripts/lumos` 裡同寫法出現在 4510、4865、4918、5241、35261、35416、35510 等行,perf-assume 一帶也沒有第二種寫法。這與派工詞說的「同檔多數寫法」相符。檔裡另有 `datetime.now().astimezone()` 的寫法,例如 `scripts/lumos:1291` 與 `scripts/lumos:1443`,所以兩種寫法本來就並存。只有 `scripts/lumos:51110` 屬 perf-assume,這一處對齊了多數寫法。

**3. 第二種做法:沒有。**
- 沒有新的自創工具函式。拼法判斷是 `eng.strip().lower() in frozenset`,沒有另寫正規化函式。
- 新測試讀技能文件的寫法是 `Path(GRAPHCTL).resolve().parent.parent / "skills" / ...`,與 `scripts/test_lumos.py:4875`、`scripts/test_lumos.py:15895`、`scripts/test_lumos.py:18467` 相同。
- 新測試重用既有輔助 `_pa_check`、`_doctor_f_section`、`_lint_hint_repo`、`_tqg_step`、`_lng_declare`,沒有另造新輔助。

不對齊共 0 條,其中 major 0 條
