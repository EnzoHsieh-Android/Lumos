severity: major

我只讀了 `/Users/enzo/harness/lumos-toolchain-gradle-nowatch/scripts/lumos`(下稱 `lumos`)裡對照用的片段。

**1. 分層與依賴方向:基本對齊。**
- 新機制放在 `_kill_run`(`lumos:30090`)的 `run_env` 組裝處,在 `_choice_shard_scrub_env()`(`lumos:94581`)和 `extra_env` 蓋上去(`lumos:30108`)之後。這跟鄰居的層次一致。
- `cmd_guard_kill` 呼叫 `_kill_run`,不跨層。
- `_kill_forced_watch` 放在 `cmd_guard_kill` 裡、建工作樹之前判斷。位置跟「平台不在 config」那段(`lumos:30774`)相同,依賴方向沒問題。
- 沒有跨層直呼。

**2. 命名與錯誤處理:主要對齊,有一處待判。**
- 錯誤回報走 `_kill_err_all(results, plist, plat, 理由)`(`lumos:28678`)。這跟 `lumos:30774`、`lumos:30810`、`lumos:30815` 三處一致,不是 `return 2`。
- 另一種鄰居是 C# 開跑前檢查 `_choice_cs_precheck`(`lumos:30650`、呼叫點 `lumos:89488`)。它印多行原因,寫「沒跑,計劃與治理帳都沒動」,不記 error 列。
- 專案裡本來就有兩種「開跑前檢查」的回報方式,計劃選了 `_kill_err_all` 那一種。對 guard kill 的 results 來說這是對的。

severity: minor
blocking: 否
對照 file: `scripts/lumos:30084`
引句:「新增模組層計數 `_KILL_NOWATCH`(整數,初值 0)」
- 鄰居的模組層狀態是 `_KILL_RUN_LIVE`、`_KILL_WT_LIVE`,命名都以 `_LIVE` 結尾,放在 `_kill_run` 上方,值是 dict,附一行註解。
- 新名稱 `_KILL_NOWATCH` 沒有 `_LIVE`/`_ACTIVE` 這類後綴,讀不出它是「期間計數」。
- 動詞的方向也不同:鄰居的名稱描述「活著的東西」,這個描述的是「效果」。

⚠ 交編排者:`_choice_cs_precheck` 是「不記 error 列、直接印出不跑」。計劃選記 error 是合理的,因為 guard kill 的 rc 優先序是 INVARIANT。這一點我不判不一致,但計劃沒寫為什麼不走那一種。

**3. 第二種做法:有兩處。**

severity: major
blocking: 是
對照 file: `scripts/lumos:30101`
引句:「用「殺傷力驗證進行中」一個開關,不逐個呼叫端加參數、也不看工作目錄」
- 專案裡「殺傷力驗證期間要給子程序額外環境」的既有做法,是呼叫端經 `extra_env` 傳入。`_choice_cs_run` 在 `lumos:30309` 就是這樣做的,`_kill_run` 的註解 `lumos:30101` 也明寫這個參數的用途。
- 專案裡沒有「整數計數加 try/finally 當執行期間開關」的先例。我 grep 了 `global _…`,只有快取和登記表類,沒有期間計數。
- 計劃自己承認這是新做法,用「鏡像核對漏了兩處」當理由。
- 它是專案裡第二種把環境送進 `_kill_run` 的路:一條走參數,一條走隱含的模組狀態。
- 建議有二:
  - 在 `_kill_run` 前面加一個單一入口,用參數預設 `nowatch=True`,只有合約測試閘等少數呼叫端傳 `False`;或
  - 計劃明寫為什麼這個狀態不用既有的 `_KILL_RUN_LIVE` 登記表來表示。比如在 `cmd_guard_kill` 的 finally 清掉。

severity: major
blocking: 是
對照 file: `scripts/lumos:30606`
引句:「若 `run_cmd` 整串字面(含引號裡,例如 `sh -c "./gradlew --watch-fs test"`)找 `--watch-fs`(前後不接英數或連字號,所以 `--no-watch-fs` 不算)」
- 專案已有一套「在 run_cmd 原始字串上找選項整詞」的做法,不切詞、不解析 shell。
- 它的邊界常數是 `_CHOICE_CS_OPT_L`/`_CHOICE_CS_OPT_R`(`lumos:30606`),掃描函式是 `_choice_cs_cmd_problem` 裡的 `has()`(`lumos:30612`)。
- 計劃另寫一支 `_kill_forced_watch`,邊界自己定義:「前後不接英數或連字號」。
- 這跟既有邊界不同:既有的收底線,且前界額外排除 `~`。於是同一個專案裡有兩套邊界規則。
- 計劃的〈依據來源〉沒有任何一列說明為什麼不重用 `_CHOICE_CS_OPT_L`/`_R`。
- 計劃的 PRIOR-ART 行只列了 `run_env` 與 `_kill_err_all`,漏了這套現成的字面掃描。
- 建議:重用那兩個常數,或把 `has()` 抽出共用;至少在計劃寫明為什麼邊界要不同。

**4. 落點:大致合理。**
- 主要落點 `Systems/guard-kill` 合理。它是 `cmd_guard_kill`、`_kill_run` 的家,有兩條 INVARIANT。「記 error 不放行」跟 rc 優先序直接相關,寫進那一篇對。
- 「同步舊句」要求在 `Systems/規格閘` 補一句指向 guard-kill。這是指標行,不複寫,可以。
- 計劃把「改合約測試閘不動」的邊界寫在 `Projects/殺傷力驗證編譯快取誤判_計劃`,不另開。這是同層鄰居的既有做法,沒問題。
- 計劃沒提:新的 `_kill_forced_watch` 會讓 guard-kill 那篇的 rc 優先序多一種「驗前擋」來源,可能要判斷是否補一條 INVARIANT。我不判,交編排者。

不對齊共 3 條,其中 major 2 條
