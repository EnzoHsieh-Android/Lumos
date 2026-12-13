severity: major

以下是對 r2 修訂稿的審查。我逐節讀完,也核對了 `scripts/lumos` 的程式現況,並在 `/tmp/lumos-seat-work/殺傷力驗證Gradle沿用舊編譯/邊界-sonnet/` 下跑了小實驗(本機沒有 gradle,只用 shell 和 python 驗證)。

**1.** 〈做法〉「殺傷力驗證進行中就關監看」與〈實務隱患〉最後一條
severity: major
blocking: 是——關監看只靠 `run_env` 一道,run_cmd 自己給 GRADLE_OPTS 就整道被蓋掉,而判硬開的小函式不會發現,壞法仍會被判成存活,正是本計劃要擋的誤判。
問題:工具把 `GRADLE_OPTS` 放進子程序環境,但 run_cmd 是交給 shell 執行的。run_cmd 內的 `GRADLE_OPTS=-Xmx2g ./gradlew test`、`export GRADLE_OPTS=...; ./gradlew test`,都會在 shell 內把 `GRADLE_OPTS` 整個換掉,工具附加的 `-Dorg.gradle.vfs.watch=false` 就沒了。`_kill_forced_watch` 只找 `--watch-fs` 和 `-Dorg.gradle.vfs.watch=true` 兩個字面,上面兩條指令都不會命中,於是照常跑、不報錯、監看維持原狀。
〈實務隱患〉只承認「包裝腳本、變數展開」看不到,並說「只剩環境變數那一道」。它沒提到:直接寫在 run_cmd 字面上的 `GRADLE_OPTS=` 賦值,會讓環境變數那一道也失效。S4 第二列的範例 `GRADLE_OPTS=x ./gradlew ...` 就用了這種寫法,可見作者見過卻沒把它當一種硬開。
引句:「找到就回「測試指令自己打開了 Gradle 檔案監看」」(此句只涵蓋兩個字面。逐字原文請以凍結檔為準,必要時我可補)
重現:
- `GRADLE_OPTS='-Dorg.gradle.vfs.watch=false' sh -c 'GRADLE_OPTS=-Xmx2g env | grep GRADLE_OPTS'`,輸出 `GRADLE_OPTS=-Xmx2g`。
- python 原型照〈做法〉的規則掃 `'GRADLE_OPTS=-Xmx2g ./gradlew test'` 與 `'export GRADLE_OPTS=-Xmx2g; ./gradlew test'`,兩者都回空字串(判為沒有硬開)。
file: `scripts/lumos:30090`:`_kill_run` 以 `subprocess.Popen(cmd, shell=True, env=run_env)` 啟動,run_cmd 的 shell 賦值一定壓過 `run_env`。

**2.** 〈做法〉「硬開監看就不跑」的比對規則
severity: minor
blocking: 否——只影響少見的寫法,而且第 1 條修好時順手收斂即可。
問題:規則是字面比對 `-Dorg.gradle.vfs.watch=true`,等於區分大小寫。python 原型下 `-Dorg.gradle.vfs.watch=True` 和 `=TRUE` 都漏判。⚠ Gradle 是否把 `True` 當真,我沒有本機 gradle 可實測。
另有一項:shell 引號或拆字寫法 `-D'org.gradle.vfs.watch=true'`、`--wat""ch-fs` 也漏判。
〈做法〉聲稱「含引號裡」都找得到,實際只涵蓋整段字面完整出現在引號內的情況。〈實務隱患〉只列了包裝腳本與變數展開,沒列這一類。
重現:python 原型,上述四個輸入都回空字串。

**3.** 〈做法〉「硬開監看就不跑」與〈驗收條款〉S4
severity: minor
blocking: 否——是邊界語意不清與誤報,不會產生錯誤的存活判定。
問題:
- S4 寫「含 --watch-fs ……時不跑;含 --no-watch-fs ……時照常跑」,兩者同時出現時沒有規定。`./gradlew --watch-fs --no-watch-fs test` 在 Gradle 是後者生效、其實已關監看,但規則會判成硬開並整組記錯誤。
- `echo "--watch-fs is off"; ./gradlew test` 也會被判為硬開。這和「含引號裡也看」是同一個取捨,但〈實務隱患〉沒有寫出誤報這個方向。
- 反向的 `-Dorg.gradle.vfs.watch=false -Dorg.gradle.vfs.watch=true`,只要後面出現 true 就報錯,方向正確。
重現:python 原型,第一、二個輸入都回 `--watch-fs`。

**4.** 〈驗收條款〉S1、S3 與〈做法〉的銜接
severity: minor
blocking: 否——測試能寫,但條款的輸入條件對不上做法,實作時會各自詮釋。
問題:
- S1 寫「同一支函式不打開這個選項時,子程序看到的 GRADLE_OPTS 應跟環境原值相同」,預期值表也有「打開選項/不打開選項」。但〈做法〉只有模組層計數 `_KILL_NOWATCH` 加 `cmd_guard_kill` 的 finally 減回,`_kill_run` 沒有任何「選項」參數。「打開」其實等於「計數大於 0」,文內沒有定義。
- S3 的「再叫跑測試的函式」沒指名是哪支函式。
- S1 要求「恰好是 -Dorg.gradle.vfs.watch=false」,而〈做法〉只寫了「原值沒有或是空字串」。原值是純空白時,照〈做法〉會得到前導空白,與「恰好」不符,條款沒覆蓋這個邊界。
file: `scripts/lumos:30090-30133`:`_kill_run` 現行簽名只有 `extra_env`,沒有開關參數。

**5.** 已讀其餘各節(名詞、問題與最小解、PRIOR-ART/RETIRE-IF、依據來源、不做、預期值表其餘列、回退、審計修正紀錄)
已讀,無 finding。我核對過的項目:
- 〈做法〉列的九處呼叫端與程式一致:`cmd_guard_kill` 兩處 `scripts/lumos:30850` 與 `30912`,`_KillCovBase.red_rerun` 32479,`_kill_merge_base_run` 32750,`_kill_measure_singles` 32778,`_kill_merge_screen` 32936,`_KillCompileCore.compile` 31606,`_KillPrep` 32487,`_InfectPrep._call` 32274。
- 計數的對稱:`_InfectPrep` 是再叫一次 `cmd_guard_kill`(`scripts/lumos:93101`),屬巢狀呼叫,加一減一對稱。例外會經 `_KillHalt` 或 `KeyboardInterrupt` 走 finally,不會漏減。
- 「`_isolated_worktree` 三個呼叫端」成立:`scripts/lumos:25420`、`30804`、`51185`。
- 合約測試閘、過濾探針、專案層程式檢查走同一支 `_kill_run`,但不在 `cmd_guard_kill` 期間內,不受影響。
- 模組層計數與執行緒:`_bt_run_workers` 的執行緒只用來等子程序,沒有在同一程序裡同時開 `cmd_guard_kill` 與合約測試閘,所以沒有跨執行緒汙染。

**實務隱患鏡頭**
- 平行與計數競爭:無。計數只在 `cmd_guard_kill` 所在的執行緒增減,分片子程序各有自己的計數,初值 0。
- 資源與效能:spec 已列(多一次掃檔),基準與壞法都關監看,逾時上限是基準的倍數,相對一致,無新增問題。
- 資安:無。`GRADLE_OPTS` 附加的是固定字串,run_cmd 來自專案設定,工具沒有新增對外輸入。
- 相容:非 Gradle 指令只多收到一個無關變數;`GRADLE_OPTS` 含引號或換行時,附加在尾端不改變原本的解析方式,沒有新的失敗模式。
- 靜默誤判(本計劃的核心風險):見第 1 條。

最嚴重 severity: major,blocking 共 1 條。
