severity: major

審查對象是 `r1-snapshot.md`,以下逐條列出。

## 逐節結果
- 〈名詞〉〈不做〉〈回退〉:已讀,無 finding。
- 〈依據來源〉:已讀,無 finding。交叉引用 `Projects/殺傷力驗證編譯快取誤判_計劃`、`Projects/Android流程與搶票功能_調研`、`Projects/選擇點變異加速_計劃`、`Issues/選擇點在Gradle檔案監看開著時把該殺的壞法判成存活`、`Systems/guard-kill` 在 `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/docs/lumos-toolchain-knowledge/` 下都存在。
- 〈做法〉第一層:`_kill_run` 的 `run_env` 在 `extra_env` 之後才接 `GRADLE_OPTS`,可行。詳見末尾實務隱患鏡頭。
- 〈做法〉第二層、〈接上逐支流程〉、〈弱證據理由抽成一支〉、〈接上合併快篩〉:有 finding,見下。

## F1 第二層會把「同一個壞法接著跑第二次」的合法 UP-TO-DATE 誤判成沒重編

severity: major
blocking: 是。實作者照做會做出壞系統:選擇點多支測試的存活與殺掉幾乎全被降成 `no_result`。

spec 段落:〈做法〉「接上逐支流程」與「接上合併快篩」。

引句:
「輸出任何一行(去掉行尾空白)完全等於 `> Task <模組路徑>:compile<變體><語言> UP-TO-DATE`」

問題:這條判讀只看輸出,沒有區分「這次輸入真的沒變」與「Gradle 沿用舊輸出」。Gradle 的任務歷史只存最近一次執行的輸入,所以只要同一個壞法連跑第二次,壞法版編譯就合法地是 UP-TO-DATE。

查證:
- file: `scripts/lumos:32826`:`_kill_merge_chunks` 把同 group、同 file/old/new 的配方併成一個壞法,一個壞法對應多支測試。
- file: `scripts/lumos:30838-30955`:`cmd_guard_kill` 對每條配方各做一次「套壞法 → `_kill_run` → `_kill_revert`」。還原之後沒有編譯。
- file: `scripts/lumos:30850`:基準只在 `cmd not in baselines` 時才量,而且是快取。

會壞的輸入:
1. 同一壞法有兩支綁定測試 T1、T2,走合併快篩或準備物件(基準先量齊)。T1 那次編了壞法版。還原後 T2 再套同一個壞法,`compileKotlin` 輸入與上一次執行完全相同,Gradle 印 `UP-TO-DATE`。第二層回真,T2 那列被標弱證據。
2. 合併快篩 `fail`、`unclean` 或 `pass` 後有補跑的路徑(`_kill_merge_screen` 回 `"single"`、`merge_solo`)。快篩那次已編過壞法版,交回逐支的第一支必然 UP-TO-DATE,於是被標弱。
3. `run_cmd` 沒有 `{method}`(整套一起跑)時,所有測試共用同一條 `cmd`。同組第二支起一律 UP-TO-DATE。

後果:`_choice_kill_judge`(`scripts/lumos:91675`)裡,帶弱證據的 `killed` 不算強殺,帶弱證據的 `survived` 也歸「弱證據」,兩者最終都是 `no_result`。結果是該採信的殺掉與存活被丟掉。

spec 的理由「沒重編時,紅也不是壞法造成的」只在監看漏事件時成立。在這個輸入下它是錯的,因為紅就是壞法造成的,只是上一次已經編好。

因此 S5、S6 用「判讀回真」直接推出弱證據不成立。spec 沒有提供「這次輸入相對上一次執行確實沒變」的區分條件。

## F2 合併快篩改判 unclean 時,斷路器計數沒有定義

severity: minor
blocking: 否。實作者要自己猜一個布林值,但不會做出錯誤的資料流。

spec 段落:〈接上合併快篩〉。

引句:
「斷路器照沒跑乾淨計數」

問題:`_choice_merge_classify` 回傳三元組 `(類, 原因, 計不計斷路器)`。`pass` 的第三欄是 False。spec 在 classify 回 `pass` 之後才改判,卻沒說第三欄要改成 True。
- 若維持 False,`_kill_merge_breaker`(`scripts/lumos`)走「不計不歸零」。
- 若改成 True,連續 5 次就會 `_kill_merge_trip` 停用該平台的合併。
- 另外,`kind=="pass"` 的歸零分支是否在改判前執行,spec 也沒寫,兩種順序會得到不同的 `mg.streak`。

F1 成立時,「編譯已是最新」會頻繁出現,所以這個選擇會直接決定斷路器是否常跳開。

## F3 語言對應表漏掉 Android 的 Java 編譯任務與 KMP 的 Kotlin 任務

severity: minor
blocking: 否。這是漏判,只剩第一層,不會判錯。

spec 段落:〈做法〉第二層「語言」。

引句:
「被改檔 `.kt` 看 `Kotlin`、`.java` 看 `Java`,其餘副檔名整個回 False。」

問題:
- Android 的 Java 編譯任務叫 `compile<變體>JavaWithJavac`,例如 `compileDebugJavaWithJavac`。它不等於 `compile<變體>Java`,Android 的 `.java` 壞法永遠判不出。
- KMP 的任務是 `compileKotlinJvm`、`compileDebugKotlinAndroid`,不以 `Kotlin` 結尾,也判不出。
- 〈已知看不到的情形〉只列了 `projectDir` 與 `-q`,沒列這兩種。

## F4 「任一行比對就算」會在多變體或多 flavor 時誤判

severity: minor
blocking: 否。誤判只讓結果降為弱,不會放過壞法。

spec 段落:〈做法〉第二層,對應 S4 的「別的模組」只排除了跨模組。

引句:
「而且變體只由英數組成、不含 `Test`」

問題:
1. 任一行就回真,沒有要求「被改檔所屬的那個變體」。壞法在 `src/debug` 時,`:m:test` 會同時印 `compileReleaseKotlin UP-TO-DATE`(release 本來就沒變),而 `compileDebugKotlin` 其實重編了。這樣會誤判回真。
2. flavor 名含 `Test`(例如 `compileLoadTestDebugKotlin`)會被誤排除,變成漏判。

## F5 `weak` 布林值在收尾蓋章處是第三份獨立邏輯,spec 只提理由清單

severity: minor
blocking: 否。實作者若只抽理由清單,結果列會出現 `weak_why` 非空但 `weak=False`。

spec 段落:〈做法〉「弱證據理由抽成一支」。

引句:
「抽成 `_kill_weak_whys(mk, node_dirty, res)` 兩處共用」

查證:file: `scripts/lumos:30986`。`res["weak"] = bool(mk["ws"] or mk["flaky"] or node_dirty or res.get("_mtime_unsure"))` 與 30987 的理由清單分開寫。`_kill_merge_emit`(`scripts/lumos:32926`)也只設 `_mtime_unsure`,走同一個收尾。

問題:S5 要求「weak 為 true」,所以 `weak` 這一行必須改成 `bool(_kill_weak_whys(...))` 或同義寫法。spec 沒明講。`_KillHooks.flush` 的 `mk` 來自 `self.marks[-1]`,收尾來自 `marks[mi]`。抽函式時兩個呼叫端必須各自傳自己的 `mk`,spec 沒寫,多半不會改到既有行為,但要在抽函式時一併守住。

## F6 專案根推定在 `cd <子目錄> && ./gradlew` 時會偏移

severity: minor
blocking: 否。漏判,不是誤判。

spec 段落:〈做法〉第二層「對每個 Gradle 段:`-p` 值空 → 根 = `run_dir`」。

查證:file: `scripts/lumos:91734` 註解明寫 `_gradle_task_list` 接受 `cd app && ./gradlew test`。
- `_gradle_task_list` 只回傳 `-p` 值,不處理 `cd`。
- 實際 Gradle 根是 `run_dir/app`,但判讀用 `run_dir`,算出的模組路徑多一層(`:app:core` 對 `:core`),比不上任務行,漏判。
- 同理,模組目錄沒有建置檔(根專案用 `subprojects {}` 套外掛)時,會被推成根專案,模組路徑 `""`。這時若根專案自己也有 `:compileKotlin UP-TO-DATE` 而模組實際已重編,會誤判回真。

## 實務隱患鏡頭(此功能碰哪些風險類)

- 效能:spec 只講關監看讓建置多掃檔。F1 讓更多結果落成 `no_result` 或重跑,選擇點耗時與重跑量會被放大。已讀,屬 F1 的附帶後果。
- 外部系統相容(`GRADLE_OPTS`):spec 已實測 Gradle 8.13。〈回退〉與 RETIRE-IF 沒提「最低支援的 Gradle 版本」要重驗。使用者環境有舊版時,`-D` 方式能否生效沒查,⚠ 判不準。
- 資安、並行、資料遺失:無,因為這次只動子程序環境變數與輸出判讀,不碰檔案寫入、權限或網路。
- `--json` 純度:spec 把提醒限定在 stderr,並把 `_build_stale` 加進 `scripts/lumos:31013` 的濾除清單,符合 INVARIANT `t_guard_kill_json_purity`。
- rc 優先序:`_build_stale` 只影響 `weak`,不改 `verdict`,survived 仍 rc1、killed 仍 rc0,不破壞 INVARIANT `t_guard_kill_rc_precedence`。

## 固定席判定:`Systems/guard-kill`
- INVARIANT rc 優先序(survived→1、drifted/abort/error→2,弱證據不放行執行錯誤):不影響。理由:新增旁路欄只進 `weak`,不改 `verdict`,rc 判定只看 `verdict`。
- INVARIANT `--json` 成功時 stdout 恰一行 JSON:不影響。理由:實務隱患鏡頭已確認 spec 有把 `_build_stale` 加進 31013 的濾除清單,且提醒走 stderr,實作時濾除清單必須同步改。
- 行為層面:F1 不破壞上述兩條合約,但會破壞「殺傷力驗證結果可採信」的實質行為。

最嚴重 severity:major。blocking 共 1 條(F1)。
