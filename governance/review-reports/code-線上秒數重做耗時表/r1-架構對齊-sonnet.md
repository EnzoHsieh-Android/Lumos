severity: minor

### F1
severity: minor
blocking: no
引句:「    if not _durations_write_table(table_path, {k: round(statistics.median(v), 3) for k, v in seen.items()}):」

依據:
- **結論:線上那條路少了舊路的「表是空的就擋」，可能寫出一張執行器讀不進的表。**
- **位置:** `scripts/lumos` 的 `_test_durations_from_ci`、`_durations_ci_one`。舊路 `_test_durations_refresh_locked` 有 `if not table` 這道擋；讀表的 `_read_durations_table` 不接受空的 `tests`。
- **什麼輸入會出事:** 各份摘要的 `shard`、`failed` 都正常，但 `secs` 是 `{}`。
- **實測:** 在暫存資料夾放假的 `gh`，用 `--repo` 指向那裡跑 `--ci 2`。結果離開碼 0，印「✓ … 現在 0 支」，寫出 `"tests": {}`。真的耗時表沒被動到，暫存資料夾已刪。
- **後果:** 之後每一份分片都會因表格式不對而擋下。`_duration_ok` 說明裡那句「刷新寫得出來的表，執行器一定讀得進」就不成立了。
- **單一份是空的也會照收:** 那一份的測試會靜靜從表裡消失，正是 `_durations_ci_one` 說明說要防的「缺一塊」。
- **發生機率:** 正常的執行器幾乎不會交出空的 `secs`，要摘要格式改壞才會碰到，所以列 minor。
- **建議:** 在 `_durations_ci_one` 裡，`secs` 是空的就丟 `ValueError`。

### F2
severity: minor
blocking: no
引句:「    """一趟線上檢查各台交出的結果摘要(shard-sum-*.json)→ {測試: 秒數}。少一份、重複、讀不懂、有紅的都丟 ValueError:」

依據:
- **結論:同一種摘要檔現在有兩套讀法，寬嚴不一樣。**
- **現成的那套:** `scripts/ci_all_green.py` 的 `_read_summary` 與 `once_problems`。同樣是掃 `**/shard-sum-*.json`、解析「第幾份/共幾份」、查重複、缺份、總份數不一致。
- **差在哪:** 舊的要求 `failed` 是整數；新的只看真假值，`null` 也會過。
- **會出什麼事:** 之後摘要格式改了，兩邊要各改一次，漏改一邊不會有人發現。新測試 `t_test_durations_refresh_from_ci` 用的是手寫的假摘要，不是執行器真的產出的檔（`t_ci_shard_summary_upload` 有沒有間接守住欄位名，我沒查）。
- **先例:** `_read_durations_table` 的說明記著，架構對齊席上次就點過「兩邊各寫一套、嚴格度不同」。
- **建議:** 依賴方向是 `ci_all_green.py` 載入 `lumos`，所以共用的讀檔函式要放在 `lumos`，讓 `ci_all_green.py` 回頭用它。這次不改也可以。

### F3
severity: minor
blocking: no
引句:「    "test-durations": "CI 各份測試又不平均時、或每月一次:拿主線線上檢查的秒數重做耗時表(refresh --ci;分片照耗時分的依據)。",」

依據:
- **結論:「只在工具鏈本體用」只寫在技能文件，指令本身和內建說明都沒講。**
- **現況:** `HELP_WHEN` 兩句和 `--ci` 的參數說明會出現在消費專案裡。程式沒有用現成的 `_is_toolchain_repo` 判斷。流程檔名 `ci.yml` 和分支名 `main` 也是寫死的。
- **什麼輸入會怎樣（讀程式推的，沒實跑）:** 消費專案剛好有 `ci.yml`、但不交摘要時，會最多連打 30 次下載，每趟印「只改文件的那趟不跑全套，或超過保留天數」，最後說只有 0 趟。原因講錯了，會誤導人。舊表不會壞。
- **建議:** 說明裡加「工具鏈來源 repo 專用」，或不是本體就直接擋下。

## 三問的答案

**① 分層與依賴方向:大致對齊。**
- 線上那條路沿用同一個指令入口、同一把刷新鎖、同一個 `.lumos/` 位置。
- 寫表抽成 `_durations_write_table`，新舊兩條路共用。
- `lumos` 沒有反過來依賴 `scripts/` 裡的其他腳本。
- 脈絡寫進原本那篇家筆記。

**② 命名與錯誤處理:對齊，只有 F1 一處缺口。**
- 擋下訊息都是「擋下:…」印到標準錯誤。
- 取不到或湊不齊回 2，寫不進去回 1，跟舊路一致。
- 函式名沿用 `_durations_*` 前綴。
- `gh` 不在、逾時、輸出讀不懂都有接住。
- 小地方：上一層 `test-durations` 指令的說明仍只寫「把執行器記下的各支實測秒數合進」，沒提 `--ci`。

**③ 有沒有第二種做法:只有讀摘要檔這一項（F2）。**
- **抓線上資料:** 用現成的 `_ci_gh`。下載寫法跟 `scripts/cloud_run.py` 的 `download` 同一路。
- **原子寫入:** 用現成的 `_write_lf`。
- **鎖:** 用現成的 `_excl_lock_try`。
- **暫存資料夾:** 用 `mkdtemp` 加 `finally` 裡的 `rmtree`，repo 裡這種寫法和 `TemporaryDirectory` 都常見，不算第二種。
- **沒重用的:** `_ci_list_runs` 是照提交編號查的，這裡要照分支查最近幾趟，另寫 `_durations_ci_ids` 合理。
