severity: major

## i1 `reused_builds` 在 Kotlin 與關掉沿用時寫不寫、寫多少,設計沒定,兩種讀法都出事
severity: major
blocking: 是 照字面實作會讓既有的凍結守衛測試翻紅,或讓 S11 的斷言取不到值
- spec 段落:〈範圍〉3 留痕、〈範圍〉5、〈驗收條款〉S11、〈回退〉
引句:「每處壞法的 choice-kill 事件多一格整數 `reused_builds`」
- 設計一邊說「照 `single_runs` 同一種做法」,另一邊說「沒有沿用的壞法是 0」。`single_runs` 的做法是每筆 choice-kill 事件都無條件寫,包括 Kotlin 和人工指定的路徑。
- 設計一邊說〈範圍〉5 的 Kotlin「指令、呼叫次數、輸出都不變」,另一邊說〈回退〉「帳格式與判定沒變」。
- 讀法一,每筆都寫、沒沿用寫 0:Kotlin 的帳列會多出 `reused_builds: 0`。`test_lumos.py` 裡 `_MCN_EXPECT_CK_GOV`、`_MCN_EXPECT_RED_GOV`、`_MCN_EXPECT_COV_GOV` 等是逐鍵比對的凍結字面值,註解寫明「之後不准為了讓測試過而改」。這些列目前只有 `'single_runs': 1}` 而沒有新格,新格一多就整批紅。這也跟〈範圍〉5 的「不變」相抵觸。`--no-reuse-build` 或環境變數關掉之後,帳列同樣會多一格,不是「逐字回到改之前」。
- 讀法二,只在大於 0 或只在 C# 才寫:S11 要求「沒有沿用的壞法是 0」,測試若直接讀事件的 `reused_builds` 會得到 None。這又不是「同一種做法」。
- 設計要明講三件事:寫入條件(每筆、只 C#、或大於 0 才寫)、關掉時寫不寫、S11 驗的是原始帳列還是 gov 讀回後的值。同時要決定凍結字面值是改還是靠條件不寫來避開。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:217588`、`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:217862`、`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:217888`;file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:99298`(引擎對每個 choice-kill 壞法都傳 `single_runs`)、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:98251`

## i2 `reused_builds` 從跑法到帳列再到讀回的接線沒列,「照 single_runs」只是一句口號
severity: minor
blocking: 否 實作者照 `single_runs` 的樣子多半補得到,只是少了明文與型別表的守衛
- spec 段落:〈範圍〉3 留痕、〈依據來源〉「每處壞法記沿用了幾次」
引句:「照「逐支呼叫次數」(`single_runs`)同一種做法,每處壞法的 choice-kill 事件多一格整數」
- `single_runs` 實際經過這些地方,設計沒有一一點名:
  - `cmd_guard_kill` 給結果列標私有鍵 `_ran_solo`(35148)。
  - `on_row` 組列時帶出 `ran_solo`(35316)。
  - `--json` 輸出的剔除清單(35220)要加新的私有鍵。
  - 引擎收到列後累加(99497)。
  - 寫帳時傳參(99298),`_choice_event_extra` 的 `if x is not None` 寫入(98251)。
  - `_GOV_FIELD_TYPES` 的 `(int,)` 登記(23200),該表註解要求「新增欄位時一起補進來」。
  - gov 的 `ck` 欄位清單中,缺欄讀成 0 的那一行(23349)。
- 「沿用失敗改用原指令重跑的不算」要在列上區分,所以需要新的列層欄位,不能重用 `ran_solo`。設計沒說這個旗標放在哪一層。
- 另外,`reused_builds` 在程式裡沒有任何渲染或加總的讀端。`single_runs` 同樣沒有。設計只說「靠這一格」查,沒說 `gov --stats` 要不要顯示,可接受,但要寫明。
- 分片子程序各自寫帳,主程序不逐筆複製欄位(程式裡沒有別處碰 `single_runs`),所以分片模式下這格不會不見。這一點已驗過,無問題。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35148`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35220`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35316`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:23200`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:23349`

## i3 新旗標會動到的位置與既有測試,〈範圍〉2、6 沒列全
severity: minor
blocking: 否 這是落地時會立刻紅的測試,不是靜默錯誤
- spec 段落:〈範圍〉2 關掉的寫法、〈範圍〉6 說明同步
引句:「在 `_choice_kill_body` 讀合併快篩開關的同一處讀一次,當參數往下傳到 `cmd_guard_kill`」
- `--no-merge` 在程式裡的出現處:
  - argparse 定義(107468)與分派 `args.ck_no_merge`(104009)。
  - `cmd_choice_kill` 簽名,以及位置參數元組(101934)。
  - `_choice_kill_main` 的位置參數(102002),`_choice_kill_body`(102014)。
  - 分片的 `opts` 字典(102071)與 `_choice_shard_cmd` 的旗標元組(101684)。
  - `_choice_kill_args` 與 `_choice_reach_only_clash`:`--no-infect`、`--no-compile-check` 沒有進這個清單,所以 `--no-reuse-build` 可以不進,但設計沒說。
- 既有測試有寫死的形狀:`_choice_kill_main(*[None] * 14)` 寫死 14 個位置參數(181415、181904),多加一個就 TypeError。`_choice_shard_cmd` 的旗標逐項驗證表(178787)也要加一項。這兩處測試都在〈範圍〉6 與測試清單之外。
- README 與 `docs/command-reference.md`、`docs/指令參考.md` 沒有逐旗標列出 `choice-kill` 的旗標,不用同步。只有 `skills/lumos-project-notes/commands/06-代碼審與推送.md:23` 列旗標,設計已涵蓋。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:181415`、`/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:178787`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:101934`、`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:102071`

## 已查過、無發現
- 舊計劃的 2027-02-08 REVISIT 確實存在,內容是「決定要不要做合併快篩、逐測試覆蓋、感染觀測的 dotnet 版」,新段落的說法成立。
- run 事件有 `secs`、`ran`、`mutant_lines`、`changed` 這些欄位,可以算每個壞法的秒數。「壞法數」該取哪一個欄位,設計沒講,只是措辭問題。
- `_DOTNET_CMD_RE`、`_CHOICE_CS_OPT_R`、`_CHOICE_STOP_ON`、`_choice_cs_mut_timeout`、`_choice_cs_halt` 都存在。
- `LUMOS_KILL_TIMEOUT_FLOOR`、測試用的 `_CSR_DOTNET`、`CSR_STATE`、`CSR_DOTNET_LOG`、行為設定檔 `beh.json`(測試裡是 `CSR_BEH` 指的路徑)都存在。
- 〈範圍〉6 的搜尋:
  - 用「不改寫」「不另跑」「跑的只有」「no-build」「自己建置」「每個壞法」搜過筆記、手冊、README 與 docs。
  - 落地後會過期而清單沒列的句子沒有新增。
  - 其他筆記(例如 Gradle 問題單的「不自己加旗標」)講的是 Gradle,不受影響。
  - `skills/csharp-idioms/SKILL.md:623` 的「--no-build 也擋」仍成立。
- 舊版工具讀到多一格的新帳不會出錯:型別表只迭代已登記的鍵,`ck` 欄位清單只取已知鍵。
- 環境變數經 `_choice_shard_scrub_env` 只去掉 `LUMOS_CHOICE_SHARD` 開頭的變數,所以 `LUMOS_SKIP_CHOICE_CS_REUSE` 會傳到分片子程序。旗標的傳遞則要靠 `_choice_shard_cmd`,設計已寫。
