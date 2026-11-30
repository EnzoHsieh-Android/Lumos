severity: clean

**測試結果**
- 派工詞指定的 `python3.14 scripts/test_lumos.py -k situation_rule` 在 `/Users/enzo/orca/workspaces/lumos-toolchain/shearwater` 選中 0 個測試,被判失敗。原因是這個 worktree 在另一個分支,沒有這組測試。
- 我改在 ab7f1a8fa 的臨時 clone 跑(`/tmp/lumos-seat-work/code-選擇點表第五批/通才-sonnet/wt`),結果是 276 passed、0 failed。最慢的 `t_situation_rule_import_flag_rejects` 與 `t_situation_rule_android_run_cmd_check` 超時餘裕只有 3 倍(63.0 秒、60.8 秒,上限 180 秒),只是提示。
- 同一個 clone 上另外跑的子集全過:`choice_samples_batch5` 57 passed、`choice_batch5` 8 passed、`choice_points_batch5` 31 passed、`choice_rule_shape` 36 passed。
- 我在這幾次測試之間改過 clone 內的 `api.yml`,每次改完都還原。situation_rule 那次在變異期間同時跑,但它全過,不受影響。

**原有鏡頭**
1. 逐行與被刪掉的行為:修補只刪掉並換掉 docstring 文字(「從出處欄讀」改成「固定常數 `_CB5_IDS` 跟表取交集」,「S1 六列」改成「八列」)與一個 `_CB5_S5_MARKS` 元組結尾。沒有行為上的刪除。計劃預期值表 S1 確實是八列,`_CB5_IDS` 在 `scripts/test_lumos.py:149843` 定義,docstring 與實況一致。
2. 跨檔追蹤:`scripts/lumos` 在修補前後沒變。`_choice_also` 呼叫 `_situation_rule_import_path`,`_situation_rule_has_import` 也呼叫它,兩處都完好。除 `t_choice_samples_batch5` 外,沒有別的測試或規則包自檢用行號讀 `choice-batch5.kt`。樣本新增行沒有改變別批測試的結果。
3. 重用與簡化:新樣本行與 `_CB5_S5_MARKS` 沒有重做專案已有的東西,也沒有死碼。
4. 效率:`t_choice_samples_batch5` 耗時 0.1 秒,沒有重複計算。
5. 慣例:兩份 CLAUDE.md 沒有逐字可引的違反。

**修的深度(重點)**
我寫了一支變異腳本(`/tmp/lumos-seat-work/code-選擇點表第五批/通才-sonnet/mut.py`),在我自己的 clone 裡把 `api.yml` 的名稱錨定逐條放鬆再跑 `choice_samples_batch5`,每次跑完還原:
- 放鬆的錨點有 `^doWork$`、`^OnConflictStrategy$`、`^inclusive$`、`^popUpTo$`、`^(popBackStack|popUpTo)$`、`^launchSingleTop$`、`^rememberSaveable$`、`^Result$`、`^ExistingWorkPolicy$`、`^ExistingPeriodicWorkPolicy$`,以及 `retry`、`failure`、`REPLACE`、`KEEP` 的結尾錨與 `regex: '^=$'`。
- 這 15 個變異全部翻紅(各 2 條紅),而且紅的是被放鬆那一類的樣本列。所以樣本補行是在守整類名稱錨定,不是只守被點名的那幾條。
- `rememberSaveable(k1 == 0) {` 標 HIT,能守住具名引數判斷的 `^=$` 錨點:放鬆它,這一行就紅。

**回答三問**
1. 原問題(名稱錨定被放鬆時樣本抓不到)的修復有行為證據:上面 15 個變異全紅。修前沒有這些近似名稱行,我沒另外在修前版本重跑,所以「修前不紅」是依樣本內容推得,這點未判定。
2. 修補處的正常、錯誤與相鄰路徑都成立:樣本 HIT/MISS 全中,四組相關子集全過。
3. 新同案例的修前與修後對照:沒有新發現,不適用。

**未驗範圍**
- 完整套件沒跑(依慣例交給推送前的閘)。
- 型別名限定若寫成完整套件名(如 `androidx.room.OnConflictStrategy.REPLACE`),錨點 `nthChild: 1` 取的是 `androidx` 而不是型別名,規則不會中。這是設計上漏判的寫法,我沒有去核對計劃〈天花板〉有沒有列出,所以不算 finding。
- S11 的實編(manual)沒驗。

最嚴重 severity:clean;blocking 共 0 條
