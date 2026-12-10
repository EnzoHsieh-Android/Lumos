severity: minor

## Findings

1. 設定檔裡一個平台合法、另一個打錯時,整個建議退回通用說法
severity: minor
   blocking: no
   file: `scripts/lumos`(`_lint_stack_advice` 新增的 `_platform_decl_cfg(repo_root)` 呼叫)
   失敗場景:設定是 `{"platforms":{"a":{"profile":"csharp-xunit"},"b":{"profile":"node-vitst"}}}`,或平台 b 的值不是物件。`_platform_decl_cfg` 要求每個平台都合法,不合法就回 None,於是 `_lint_stack_advice` 回「如 eslint / detekt / ruff…」。修前只略過壞的那個平台,仍會給 C# 的建議。
   我在修後版本跑過:這兩種設定都得到通用說法,`{"test_profile":"csharp-xunit","platforms":{}}` 則正常給 C# 建議。
   這跟程式註解、測試宣稱的「打錯就不猜」一致,所以多半是有意的修正;但「對的那一半也丟掉」沒有測試覆蓋,也沒在筆記裡記。
   歸因:未判定。修前和修後在同一個提交裡,沒有中間點可以單獨驗證。我只跑了修後,沒對修前版本重跑同一案例。
   引句:「cfg = _platform_decl_cfg(repo_root)」

2. engine 寫成 "PostgreSQL 16"、"PostgreSQL16" 或 "Postgres SQL" 時,真正的 PostgreSQL 專案被歸成「沒檢查到」回 3
severity: minor
   blocking: no
   file: `scripts/lumos`(`_pa_validate` 的 `_PA_PG_SPELLINGS` 判斷)
   失敗場景:這幾個值去空白轉小寫後不在 `{"postgresql","postgres","pg","pgsql"}` 裡(我跑過確認)。它們落到 `engine-not-checked`,訊息還叫人「不要為了過檢查改成 postgresql」。這跟修補要解決的問題同類,只是拼法沒收進清單。
   其餘邊界都符合預期:"PG"、"PGSQL"、"postgresql\t"、全形空白加 postgresql 都判格式錯回 2;"pgvector" 沒被誤收,仍回 3。
   歸因:有證據的原有漏查。修前所有非 "postgresql" 的值都歸回 3,修補只縮小了範圍,不是新引入。
   引句:「_PA_PG_SPELLINGS = frozenset({"postgresql", "postgres", "pg", "pgsql"})」

## 三問

1. 原問題修好了嗎?
   - claim:PostgreSQL 的別種拼法判格式錯回 2。
   - input:測試用的 "PostgreSQL"、"postgres"、"postgresql "、" Postgres ",加上我自己試的 "PG"、tab、全形空白。
   - expected:rc 2,錯誤碼 `engine-unsupported`,訊息教人寫成 postgresql。
   - case_source:`t_csharp_lab_fixes_batch1`。
   - after:在 `5b57bfa0` 跑 `python3.14 scripts/test_lumos.py -k t_csharp_lab_fixes_batch`,64 passed、0 failed。
   - before:未跑。
   - 歸因:未判定。測試通過不能單獨證明問題已解決;我只用手算確認了 `_PA_PG_SPELLINGS` 的比對結果。

2. 修補處的正常、錯誤與相鄰路徑還成立嗎?
   - claim:`engine-unsupported` 與 `engine-not-checked` 共用不會讓呼叫端出錯。
   - 證據:`_pa_need` 看到任何 error 級發現就回 2,`engine-not-checked` 只由 `_pa_not_checked` 認。
   - 證據:`_pa_check_cmd` 的結束碼寫成「有 error 回 2,否則有沒檢查到回 3,否則 0」。
   - 結論:新的格式錯分支不會被誤判成 3,也不會讓 budget 或 profile 給錯的結束碼。
   - before:未跑,歸因未判定。
   - `_pa_need` 的日期寫法改動語意不變,沒有退步。
   - `_pa_validate` 的 `elif eng != "postgresql"` 在新分支之後,真小寫 "postgresql" 不受影響。
   - 「`_platform_decl_cfg` 會丟的例外」:新呼叫端接了 ValueError、OSError、TypeError、RecursionError,跟 `_platform_declares` 完全一樣。

3. 新發現同一案例在修前、修後各是什麼結果?
   - finding 1:修後已跑,得到通用說法;修前未跑,未判定。
   - finding 2:修前修後同樣回 3,是原有漏查。

## 新測試的殺傷力

只讀碼推論,沒有實際改壞一次。

- 文件掃描測試是逐行檢查「perf-assume 且回 2」那行有沒有「回 3」,拿掉任一份文件的「回 3」應會翻紅。
- engine 迴圈會抓到拿掉新分支的情形。
- lint 的「設定壞掉或平台名打錯」測試會抓到改回 `load_platforms`。
- 沒翻到其他合理改壞而測試照綠的情形。

## 未驗範圍

- 沒對修前版本重跑任何案例。
- 沒做實際改壞的變異驗證。
- 沒跑全套測試。

總結:最高嚴重度 minor
