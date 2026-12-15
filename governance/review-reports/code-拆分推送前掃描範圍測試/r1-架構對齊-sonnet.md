severity: minor

### 症狀段寫的拆後秒數跟摘要行的區間對不上
severity: minor
blocking: 否
引句:「拆成 t_prepush_range_scan 與 t_prepush_range_scan_refs 兩支,各約 90 到 100 秒」
依據: file: `docs/lumos-toolchain-knowledge/Issues/兩支推送掛鉤測試貼近逾時上限.md:22`(補丁中症狀段另寫「拆後本機 98.9 秒與 87.0 秒」,耗時表也記 87.0,第二支落在 90 到 100 之外)

### Issue 標題與內文數量
severity: minor
blocking: 否
引句:「2026-12-15 第三支同族:`t_prepush_range_scan` 在 PR 333 的 CI 同一片連兩次」
依據: file: `docs/lumos-toolchain-knowledge/Issues/兩支推送掛鉤測試貼近逾時上限.md:1`(檔名與標題寫「兩支」,內文現已三支,摘要與症狀段分開講,但標題沒跟著動)

**問 1:斷言沒少、各自獨立。**
- 我用腳本把 `check("…"` 的字面抽出來,修前 `t_prepush_range_scan`(`/private/tmp/claude-501/s/101637553636/scratchpad/old.py:31376` 起)是 6 條。拆後兩支合起來也是 6 條,逐條 diff 完全相同。
- `t_prepush_range_scan` 留 main-direct 的兩條(`scripts/test_lumos.py:31400`)。`t_prepush_range_scan_refs`(`:31428`)放新 ref、刪除、空 stdin、tag 四條。
- 兩條都在函式主體內,會執行。
- 各支都自己呼叫 `_pprs_helpers()`,每個情境用自己的 `tempfile.TemporaryDirectory()`,沒有共用狀態,能獨立跑。
- 測試靠 `t_` 前綴發現(`:44`、`:1838`),新名字有被收進去。
- 我沒有實跑 `-k t_prepush_range_scan`,以上是靜態比對。

**問 2:命名與輔助一致,沒有另寫一套。**
- `_pprs_helpers` 回傳 `(lumos_real, setup_lumos, run_pp, g)` 四個值。程式碼其實是三個小工具加一個路徑,docstring 寫「三個小工具 → (…)」,講法略鬆,但沒有誤導。
- 巢狀函式原樣搬出,沒有改動邏輯。
- 它跟 `_fp_repo`、`_fp_hook`(`:31482`、`:31514`)是不同形狀:`_fp_*` 會建遠端 bare repo,這裡沒有遠端。所以不算該重用而沒重用。
- 底線開頭的模組層輔助、`t_` 加後綴的測試名,都符合本檔慣例。
- 說明文字有交代拆分理由並回指 Issue,與鄰居 `t_prepush_new_branch_block_range` 的「搬到…判準不變」寫法同型。
- 沒發現引入第二種做法。

**問 3:耗時表手改合規,Issue 摘要欄位齊。**
- 耗時表是純資料,`scripts/lumos:46895` 註明「表錯只會分得不平均、不會漏跑」。
- `_read_durations_table`(`:82169`)只負責讀,規定沒有「只能由刷新指令寫」。刷新指令不會把表拉小,所以改名拆分時手動換列合理。
- 新增兩列照字母序插入,位置正確。
- 摘要 PITFALL 行有 `[出處:]`、`[根因:]`、`[修法:]`、`[防回歸:]`,必有鍵齊全。
- 防回歸說的「收尾印最慢五支與餘裕、不足 3 倍標 ⚠」,在 `scripts/test_lumos.py:50849` 與 `:52648` 查得到。
- 症狀段的數字自洽:六次、每次約 30 秒,合計約 180 秒,對得上本機 172 到 180 秒。表中舊值 66 秒也與修前表一致。
- 唯一不齊的是上面第一條 minor:87.0 不在「90 到 100 秒」內。

不對齊共 2 條,其中 major 0 條
