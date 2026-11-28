severity: clean

三問都已逐項對照,沒有發現跟既有做法不一樣的地方。

①分層與依賴方向:對齊。
- 新增項目放進同一張 `TIMEOUT_OVERRIDE` 表,沒有另開一張表,也沒有改全域 `TEST_TIMEOUT_SEC`。
- 讀取端 `scripts/test_lumos.py:50424` 與 `:50494` 本來就用 `TIMEOUT_OVERRIDE.get(name, TEST_TIMEOUT_SEC)`,新鍵直接被吃到。
- 筆記只動測試假綠形態這個家節點,沒有碰別人的檔。
- 對照:patch 第 57–62 行,表內既有的 `t_ci_wait` 與 `t_prepush_docs_and_light_run_subset`。

②命名與錯誤處理:對齊。
- 鍵名用測試函式名 `t_m2_cluster_gate`,跟 `t_ci_wait`、`t_prepush_docs_and_light_run_subset` 同一種寫法。
- 註解放在鍵上一行,句式是「本機約 Ns;CI 機器慢約一倍,PR #N … 超過 180s 被砍(斷言全過)」,跟 `t_prepush_...` 那條相同。
- 值 360 跟 `t_prepush_...` 一樣。
- PITFALL 行縮排兩格,跟 patch 第 31、32 行相同。
- 必有鍵 `[出處:]` `[根因:]` 齊全,另有 `[修法:]`。
- 第三個必有鍵用 `[防回歸:]`,而 patch 第 31、32 行鄰居用 `[test:]`。CLAUDE.md 規定三者選一,檔內也有其他 `防回歸:` 用例(grep 計到 3 處),所以不算不一致。
- 其中提到的「餘裕不足 3 倍」標示,在 `scripts/test_lumos.py:50496` 確實存在。

③第二種做法:沒有。
- 沒有拉高全域上限,沒有另開一張表,沒有在測試內另做逾時處理。
- 修法欄寫明「同 t_prepush_docs_and_light_run_subset 的做法,不拉高全域上限」,正是沿用既有做法。

已讀,無 finding。

不對齊共 0 條,其中 major 0 條
最嚴重:clean
blocking 條數:0
