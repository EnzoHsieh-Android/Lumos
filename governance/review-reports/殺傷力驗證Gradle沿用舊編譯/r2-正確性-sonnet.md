severity: major

## Findings

**1. 測試指令自己用前綴賦值設 GRADLE_OPTS 時,關監看被整個蓋掉,而且完全沒有錯誤(〈做法〉硬開監看那條、〈實務隱患〉第 2 條)**

severity: major
blocking: 是 — 防護靜默失效,等於回到會誤判的狀態,spec 自己的〈依據來源〉第 3 列說「偷偷放行等於回到會誤判的狀態」。

引句:「在 `run_cmd` 整串字面(含引號裡,例如 `sh -c "./gradlew --watch-fs test"`)找 `--watch-fs`」

- 失敗場景:平台的 run_cmd 是 `GRADLE_OPTS=-Xmx2g ./gradlew :app:testDebugUnitTest --tests {method}`,`export GRADLE_OPTS=...; ./gradlew ...` 或 `env GRADLE_OPTS=... ./gradlew ...` 也一樣。
- 這些寫法沒有 `--watch-fs`,也沒有 `-Dorg.gradle.vfs.watch=true`,所以 `_kill_forced_watch` 回空字串。
- `_kill_run` 用 `subprocess.Popen(cmd, shell=True, env=run_env)` 啟動。shell 內的前綴賦值會取代環境裡的 GRADLE_OPTS,所以注入的 `-Dorg.gradle.vfs.watch=false` 在 Gradle 看到的 GRADLE_OPTS 裡不存在。
- 結果是監看照開,而且不報錯、不告警,舊的誤判會原樣回來。
- 佐證:`scripts/lumos:30112` 是 `Popen(cmd, shell=True, ... env=run_env)`;`scripts/lumos:31648` 的 `_choice_compile_cmd` 與 `_choice_merge_cmd` 都保留 run_cmd 的前綴字串。
- spec 的預期值表 S4 第二列自己用了 `GRADLE_OPTS=x ./gradlew -Dorg.gradle.vfs.watch=true test`,表示知道這種前綴寫法存在。
- 〈實務隱患〉只講「包裝腳本或變數展開」看不到,沒寫「指令自己設 GRADLE_OPTS 會讓環境變數那道也失效」。它還說「只剩環境變數那一道」,在這個場景下這句不成立。
- 缺口是:run_cmd 字面含 `GRADLE_OPTS=`(或 `GRADLE_OPTS` 的 export 或 env 賦值)時,spec 沒有規則。要嘛判成工具關不掉而記錯誤,要嘛把關監看那段接進去。

**2. 驗收條款只驗「環境變數被設了」,不驗「漏判消失」;修法的有效性證據只有 6 次關監看全對(〈問題與最小解〉、〈驗收條款〉S1–S4)** ⚠

severity: minor
blocking: 否 — 使用者已裁「先修再說」,且 spec 承認根因未明;屬證據強度問題,不是實作會做錯。

引句:「最小純 Kotlin 專案開監看約 80 次漏 2 次(都在最早幾輪),關監看 6 次全對」

- 漏判率約 2.5%,關監看只跑 6 次,在「關監看沒有效」的假設下全對的機率約 86%。
- 2026-12-11 那組「開、關各一次」也不能區分。
- S1–S4 全是斷言子程序的環境變數或錯誤列,沒有任何條款或〈回退〉之外的觀察項會在漏判仍發生時變紅。
- REVISIT 與 RETIRE-IF 只追耗時,不追「關監看後還有沒有漏判」,所以修法無效時沒有訊號。
- 這是不是真修,取決於 Gradle 在關監看時改用檔案時間與大小判斷變動。spec 沒量過這條假設在「同大小、同秒內改寫」時成不成立。
- 〈依據來源〉實測只在 Gradle 8.13。優先序(環境壓過專案與家目錄設定)沒在其他版本驗過,而 spec 要求支援的最低 Gradle 版本是什麼也沒寫。

**3. 驗收條款與預期值表使用未定義的「打開這個選項」(S1、S2、預期值表 S1、S2 列)**

severity: minor
blocking: 否 — 只是措辭不一致,測試作者會自行解讀成「計數大於 0」。

引句:「同一支函式不打開這個選項時,子程序看到的 GRADLE_OPTS 應 跟環境原值相同」

- 〈做法〉只有模組層計數 `_KILL_NOWATCH`,沒有 `_kill_run` 的參數或選項。
- 綁定測試 `t_kill_run_disables_gradle_watch` 沒寫是要直接設全域計數,還是經 `cmd_guard_kill`。
- 這會影響測試是否隔離:全域計數沒在 finally 還原就會污染後面的測試。

**4. 硬開監看的字面規則會誤判「後面又關掉」的寫法,也沒涵蓋屬性值大小寫(〈做法〉第 3 條)** ⚠

severity: minor
blocking: 否 — 對使用者影響是多擋或漏擋極少數寫法,且 spec 已承認字面判斷有界線。

引句:「找 `--watch-fs`(前後不接英數或連字號,所以 `--no-watch-fs` 不算)或 `-Dorg.gradle.vfs.watch=true`(後面不接英數)」

- 誤擋:`./gradlew --watch-fs ... --no-watch-fs`(Gradle 以最後一個為準,實際是關)或 `-Dorg.gradle.vfs.watch=true -Dorg.gradle.vfs.watch=false` 會被判成硬開,整組配方記錯誤。
- 漏擋:`-Dorg.gradle.vfs.watch=TRUE` 或 `=True` 不符合字面 `=true`。Gradle 是否對大小寫不敏感我沒驗,所以判不準,標 ⚠。
- 由於 `cmd_guard_kill` 對命中就整組 `_kill_err_all`,誤擋的後果是整個平台無法驗證。已既有用 `--watch-fs` 的專案,推送閘讀到 error 會變 rc 2,spec 沒討論這個上線衝擊。

## 逐節與逐項核對

- 〈名詞〉、〈PRIOR-ART〉、〈RETIRE-IF〉、〈依據來源〉、〈不做〉、〈回退〉:已讀,無 finding(除上列)。
- 計數位置:file: `scripts/lumos:30767` 的 `try: for plat, plist in groups.items():` 已涵蓋 `return 2`(缺 run_cmd)與 `continue` 路徑。`prep_only` 的 `continue`、`_KillHalt` 例外與提前結束,只要 finally 減回就都涵蓋。已讀,無 finding。
- 九處呼叫端:file: `scripts/lumos:30850`、`30912`(逐支基準與壞法)、`31606`(覆蓋分析)、`31737` 與 `31750`(合批編譯,`self.runner=_kill_run`)、`32094` 與 `32284`(感染觀測)、`32487`(red_rerun)、`32755`(合併基準)、`32812`(量單支)、`32958`(合併快篩)。數字與 spec 一致。
- 沒有漏掉的直接 `subprocess` 測試呼叫:`scripts/lumos:29975` 到 `33100` 的 Popen 只在 `30112` 一處。
- 其他 `_kill_run` 呼叫端 `scripts/lumos:51146`(專案層程式檢查)、`85590`(冒煙探針)、`85848`(合約測試閘)都不在 `cmd_guard_kill` 內被呼叫。已讀,無 finding。
- choice-kill 是否同一程序呼叫 `cmd_guard_kill`:是,file: `scripts/lumos:92995` 與 `93101`。分片子程序各自有獨立計數,不互相污染。計數不是執行緒安全,但 `cmd_guard_kill` 內只有主執行緒跑測試(`94545` 的監看執行緒不開測試程序,`85951` 的並行執行緒只在合約測試閘),所以沒有跨執行緒誤吃。
- 錯誤列流向:file: `scripts/lumos:91675` 的 `_choice_kill_judge` 把 `error` 判成 `no_result`,原因取 `fail_excerpt` 或 `detail`,所以「工具關不掉」會進帳。與 spec 的宣稱相符。
- 錯誤列接法:`_kill_err_all` 在 file: `scripts/lumos:28678`,與「平台不在 config」同一條路徑。已讀,無 finding。
- 交叉引用:`[[Projects/殺傷力驗證編譯快取誤判_計劃]]` 的「不改合約測試閘…」在 file: `docs/lumos-toolchain-knowledge/Projects/殺傷力驗證編譯快取誤判_計劃.md:36`。Systems/guard-kill 的「兩處共用改動」在 `Systems/guard-kill.md:95`。Systems/規格閘 的 scrub 行在 `Systems/規格閘.md:160`。Android 調研筆記存在。

## 固定席(guard-kill 合約)逐條判

- INVARIANT rc 優先序(survived→1、drifted/abort/error→2):不影響。新增的是 `verdict=error` 列,走既有優先序,沒有新增 rc 路徑。
- INVARIANT `--json` rc 0/1 恰好一行 JSON:不影響。新路徑不印任何東西,只寫 results;全組錯誤的 rc 2 早退屬該合約已收窄的範圍外。
- 規格閘 `_kill_run` 環境一律用 `_choice_shard_scrub_env`:不衝突。注入發生在 `run_env = _choice_shard_scrub_env()` 之後,不會帶回 `LUMOS_CHOICE_SHARD*`。

## 實務隱患鏡頭

- 併發:無新增,因為計數只在主執行緒的 `cmd_guard_kill` 期間變動,分片是獨立程序。但計數是模組全域,若日後有人在同程序用執行緒並行跑 `cmd_guard_kill` 與合約測試閘,後者會誤吃關監看。
- 效能:spec 已列(每次多掃檔)。無新 finding。
- 資源:無。只多一個環境變數字串,沒有新程序或檔案。
- 回滾:revert 即可,spec 已寫。
- 可靠性:見 finding 1(靜默失效)與 finding 2(有效性未證)。

最嚴重 severity: major;blocking 共 1 條。
