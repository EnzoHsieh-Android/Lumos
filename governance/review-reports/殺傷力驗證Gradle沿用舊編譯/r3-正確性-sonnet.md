severity: major

我逐節讀完 spec,開檔核對了每個被引用的函式、參數和常數。`_kill_run` 的呼叫端我用 grep 全數列出,和 spec 的清單逐一對過。S4 的每一列我用 Python 照「三條規則」的字面實跑。

結論:三條規則的預期值全部對得上,`_kill_run` 的九處預設和四處明講關也沒有分錯類。不過 spec 對 `_cs_trx_run` 的轉傳方式沒寫清楚,照字面實作會讓既有測試替身炸掉。

1. `_cs_trx_run` 把 `nowatch` 無條件轉給 `_kill_run`,會讓既有測試替身丟 TypeError(〈做法〉第二點)
severity: major
blocking: 是,照字面實作,現有綁定測試與選擇點 C# 的測試會直接紅,而 spec 沒交代轉傳要有條件。
引句:「原樣轉給 `_kill_run`,合約測試閘那次呼叫傳 False,選擇點的 C# 跑法吃預設」
- 失敗場景:實作寫成 `_kill_run(cmd, cwd, timeout, keep_re=keep_re, extra_env=env, nowatch=nowatch, **kw)`。選擇點的 C# 跑法吃預設 True,這個參數會被實際傳給每一個換掉 `_kill_run` 的測試替身。
- file: `scripts/test_lumos.py:187278` 的 `bare_kr(cmd, cwd, timeout, keep_re=None, extra_env=None)`,不收 `nowatch`,會丟 TypeError。
- file: `scripts/test_lumos.py:187296` 的 `to_kr` 簽名相同,同樣會丟 TypeError。
- file: `scripts/test_lumos.py:180398` 的 `fake_kr` 內層 `run` 簽名也相同,走 `_ChoiceCsRun.run` 會丟 TypeError。
- 現有慣例在 `scripts/lumos:30307`:`kw = {} if started is None else {"started": started}`。這個設計就是為了讓替身不必吃新參數,測試 `scripts/test_lumos.py:187289` 還特地驗「替身沒有這個參數也不炸」。
- spec 只列 `t_cs_choice_run_env` 的說明文字要改,沒要求改這幾支替身,也沒寫「只在 False 時才傳」。
- 能過的做法是 `nowatch` 為預設 True 時不放進 kw,只在 False 時傳,和 `started` 一樣。這一句要寫進〈做法〉,並補一個替身不收 `nowatch` 的案例。
- 四處 `nowatch=False` 的呼叫端不受影響。綁定測試路徑上的替身 `kr_spy`、`boom_kr` 都收 `**kw`,冒煙探針和程式檢查沒有固定簽名的替身。

2. 「三處」與「四處」的數目前後不一(〈依據來源〉第五列對〈做法〉)
severity: minor
blocking: 否,只是文字不一致,程式行為以〈做法〉列的四個呼叫點為準。
引句:「參數預設開、三處沒改壞程式的呼叫明講關」
- 〈做法〉寫的是「傳 `nowatch=False` 的四處」,實際是程式檢查、冒煙探針、合約測試閘一般路徑、合約測試閘 C# 路徑。
- 〈依據來源〉那列和〈問題與最小解〉的「這幾處」是第 1 輪之前的三處說法,沒跟著第 2 輪補進 C# 路徑更新。
- 實作者若照「三處」寫,可能漏掉 `_cs_trx_run` 的 False,而 S3 的 C# 那列會抓到。

3. S5 的次數擋不住「修法其實沒效」的情況(〈驗收條款〉S5)
severity: minor
blocking: 否,S5 是人工驗收,不會讓程式做錯事,只是驗收力道不足。
引句:「最小專案至少 80 次、實驗專案原案例至少 10 次」
- 〈問題與最小解〉自己算過:漏抓率約 2.5% 時 6 次全對有約 86% 的機率,所以證不了什麼。
- 同一套算法套在 80 次:0.975^80 ≈ 13%,修法完全無效也有約 13% 的機率全過。
- 實驗專案的 10 次和 5 次更弱,spec 自己提過漏抓「都在最早幾輪」,表示事件不獨立,連次數都不好用。
- 這幾組只能當冒煙。真正的有效性判斷靠 RETIRE-IF 那條 200 筆對照,S5 的「全部判殺掉」不應被當成修法有效的證據。

4. 規則②的「值」邊界沒定義,帶引號的 false 會被擋(〈做法〉工具關不掉)
severity: minor
blocking: 否,判錯方向只會多擋,spec 已承認。
引句:「值不是 `false`(不分大小寫;這個屬性名只套後界」
- 我照字面實作做了一版比對:`-Dorg.gradle.vfs.watch=false` 通過,`=TRUE` 被擋,和 S4 一致。
- 但 `GRADLE_OPTS='-Dorg.gradle.vfs.watch=true' ./gradlew test` 被擋是對的;若把 `=false` 寫在單引號或雙引號裡,取到的值會是 `'false'` 這種帶引號的字串,取決於比對怎麼切值邊界。
- spec 沒說值怎麼切,實作者可能把合法的 `"false"` 擋掉。建議寫明用整詞後界 `(?![A-Za-z0-9_-])` 判 `false`。

已讀,無 finding:
- 名詞、PRIOR-ART、RETIRE-IF 的算式。0.975^6≈86%、0.975^200<1% 都對得上。
- 依據來源與回退。
- 規則③的實跑:`JAVA_OPTS=-Xmx1g GRADLE_OPTS=-Xmx1g` 被擋,只寫 `GRADLE_OPTS=-Xmx2g ... --no-watch-fs` 照常跑,和 S4 一致。
- 規則①:`--no-watch-fs` 因為前界不收 `-`,不會被誤判。
- 九處預設的清點:`cmd_guard_kill` 兩處,加 `_KillPrep._analyze`、compile 的 `self.runner`、infect 的 `self.runner`、`red_rerun`、`_kill_merge_base_run`、`_kill_measure_singles`、`_kill_merge_screen`,共九處,沒有漏的呼叫端。`_lint_spawn` 確實不走 `_kill_run`。
- 修正關卡:它在 HEAD 的新工作樹上跑合約測試閘,沒有改壞程式,不算殺傷力那一類。
- 錯誤列的統計鍵:`_choice_kill_judge` 對 `error` 回 no_result,理由字串裡的統計鍵是 `error`,spec 這句屬實(`scripts/lumos:91121`、`91747`)。

引用核對:spec 引用的 `_kill_run`、`_cs_trx_run`、`cmd_guard_kill`、`_kill_err_all`、`_choice_kill_judge`、`_run_bound_tests`、`_lint_project_run_one`、`_bound_tests_filter_probe`、`_KillCompileCore`、`_InfectPrep`、`_CHOICE_CS_OPT_L/R` 全部存在,語意與 spec 敘述相符。`scripts/lumos:30609` 的邊界常數是模組層,在 `cmd_guard_kill` 執行時已定義。

固定席判定:
- Systems/guard-kill,★INVARIANT★ rc 優先序:不影響。新增的 error 列走既有 `error→rc2`,沒有新增回傳碼,也沒有放行路徑。
- Systems/guard-kill,★INVARIANT★ `--json` 純度:不影響。新增診斷只寫進 detail 欄,不新增 stdout 輸出。
- Systems/guard-kill 的 WHY 行「一般的破壞測試指令與 Kotlin 平台…不變」:會被本計劃改變,spec 已列為「同步舊句」,不算破壞。
- Systems/規格閘,`_kill_run` 環境一律用 `_choice_shard_scrub_env`:不影響。關監看只在 scrub 之後、`extra_env` 之後才改 `JAVA_OPTS` 和 `GRADLE_OPTS`,不碰 `LUMOS_CHOICE_SHARD*`。

實務隱患鏡頭:
- 效能:每次建置多一次掃檔,spec 已列。
- 相容:`JAVA_OPTS` 也被 sbt 之類的工具讀,多一個 `-D` 不影響行為。Maestro 的 JVM 啟動腳本讀 `JAVA_OPTS`,同樣只是多一個無害的 `-D`。
- 版本:`-D` 在環境變數有效只在 Gradle 8.13 實測,spec 已寫並掛 REVISIT。
- 併發:選擇點分片各自開 Gradle,關監看讓每片各自重掃,沒有共用狀態,無新增問題。
- 資安:`run_cmd` 來自專案設定檔,屬使用者信任範圍,新增的環境變數只加固定字串,無注入面。
- 資料與隱私:不涉及。
- 下游工具:Gradle 以外的工具多收到兩個不認得的環境變數,Python、npm、dotnet 都不讀,無影響。

最嚴重 severity:major,blocking 共 1 條。

相關檔案:`/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos`、`/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/test_lumos.py`。
