severity: major

# 審查報告:CSharp選擇點回指 r1,資源併發席

先說結論:這份設計讓 C# 的壞法驗證沿用 Kotlin 的跑法(`_kill_run`)。逾時整組殺的邏輯本身可行,但 C# 有兩個 Kotlin 沒有的資源問題,spec 都歸成「不影響判定」或只寫成文件建議。

- **壞法編譯的殘留程序**:建置程序殺不乾淨,會讓下一個壞法在舊的壞版 dll 上判定。
- **掛住測試的傾印檔**:每個掛住的壞法可寫出 5.7GB,工具沒有擋。

下面實驗都在 `/tmp/lumos-seat-work/CSharp選擇點回指/資源併發-sonnet` 自建 .NET 9 小方案跑,離開前已刪。

## 逐條 finding

### F1 〈實務隱患・外部呼叫〉「殘留程序只影響殘留,不影響判定」不成立:殺不乾淨的建置程序會讓下一個壞法用到舊的壞版 dll

severity: major

blocking: 是。照 spec 字面實作(只在文件寫「可設 `MSBUILDDISABLENODEREUSE=1`」),逾時或合批編譯預算耗盡後的下一個壞法會在舊的壞版 dll 上判定,守衛會把沒驗的當成驗過。

spec 段落:〈實務隱患〉外部呼叫、〈範圍〉6、〈回退〉。

- 引句:「dotnet 的常駐建置伺服器不在程序群組裡、收不到:只影響殘留程序,不影響判定;文件講明可設 `MSBUILDDISABLENODEREUSE=1` 與 `-p:UseSharedCompilation=false`。」
- 引句:「併發:已排除:這一層不新增任何共用可變狀態」

**實驗時序**
1. 先在別的程序群組留下一次多專案建置(`dotnet build -m:2`)。這會留下可重用的 MSBuild 節點,它們的群組是舊的、父程序是 1。
2. 把原始檔改成 `V=2`,開新群組跑 `dotnet build`,1.5 秒後用 `os.killpg(SIGKILL)` 整組殺,等同 `_kill_run` 逾時路徑。
3. 殺完後 1 秒把原文寫回(對應 `_kill_wait_new_second` 後的還原)。
4. 殺完 2 秒,`obj/Debug/net9.0/Lib.dll` 被寫了一次,hash 是 `8ce4ff9e`(壞版內容),修改時間 18:02:59,比還原後的原始檔(18:02:58)新。寫它的是舊群組裡倖存的節點或編譯伺服器。
5. 接著再跑一次 `dotnet build`:沒有重編,dll 仍是 `8ce4ff9e`。乾淨基準的 hash 是 `c33b299b`。

**後果**
- 下一個壞法(或基準)拿壞版 dll 跑測試:要嘛把存活的壞法誤判成殺掉(沒驗當成驗過),要嘛把基準判成紅。
- 觸發面比 spec 想的寬:
  - 逾時整組殺(上限 `max(5×基準耗時, floor 20s)`)。
  - 合批編譯的 `cap()` 最低只剩 1 秒(`_CHOICE_COMPILE_MIN_CAP`),預算快用完時一次編譯會在中途被殺。
- 殘留程序也不是只有殘留:正常結束的 `_kill_run` 不做任何收尾,節點與編譯伺服器留到閒置逾時。我實測 `VBCSCompiler` 與 `MSBuild.dll /nodemode:1` 都在,且屬於已退出的 shell 的群組,後面的整組殺碰不到它們。

**對照實驗**
- 同樣的序列,設 `MSBUILDDISABLENODEREUSE=1` 加 `-p:UseSharedCompilation=false`:殺掉後 dll 沒有被寫、hash 維持 `c33b299b`,下一次建置正常重編(mtime 更新、hash 回到原值)。
- 兩個設定我沒有分開驗,不確定只開其中一個夠不夠。

**佐證**
- file: `scripts/lumos:29151-29195`:`_kill_run` 只 `killpg` 自己開的群組,正常結束不收尾。
- file: `scripts/lumos:29201-29230`:`_kill_wait_new_second` 與 `_kill_after_write` 擋的是「寫入同一秒」,擋不了殺掉之後才發生的寫入。
- file: `scripts/lumos:86042`:`_choice_shard_scrub_env` 是所有測試與建置程序共用的環境入口,是強制注入環境變數的現成位置。

**修法方向**
- 不能只靠文件。C# 平台在 `_kill_run` 的環境強制注入 `MSBUILDDISABLENODEREUSE=1`、`UseSharedCompilation=false`。
- 或比照 S6 加第三道開跑前檢查。
- 另加驗收條款:逾時殺掉後,下一次建置必須看到還原後的原始內容。

### F2 〈範圍〉8、〈實務隱患〉:掛住測試的傾印檔只靠文件建議,沒有開跑前檢查,磁碟與逾時雙重風險

severity: major

blocking: 是。S6 對兩個旗標做了開跑前擋下,對 `--blame-hang-*` 卻只寫成文件。照 spec 字面實作,使用者只加 `--blame-hang-timeout` 就會一個掛住壞法寫 5.7GB。

**實驗**
`dotnet test --blame-hang-timeout 8s`(不加 `--blame-hang-dump-type none`),掛住的測試:
- 傾印檔 `TestResults/<guid>/dotnet_<pid>_..._hangdump.dmp` 實測 6,098,194,760 位元組(約 5.7GB),在專案資料夾的 `TestResults/` 底下,即隔離工作樹裡。
- 整個指令 21.9 秒才結束;傾印檔本身寫了約 14 秒。

**後果**
1. **磁碟**:每個掛住的壞法新建一個 guid 目錄,直到整棵樹收掉才一起刪。spec 的 91 筆實測有 2 筆掛住,約 11GB;真實專案掛住更多就線性增長。
2. **逾時搶時間**:壞法逾時是 `max(b_elapsed×5, floor)`,warm 基準只有 1 到 10 秒時就是 20 到 50 秒(floor 預設 20)。blame 8 秒加傾印 14 秒已經 22 秒,`_kill_run` 會在傾印寫到一半時 SIGKILL,留下不完整的幾 GB 檔。
3. **強殺殘留**:lumos 本身被 SIGKILL 時整棵 `/tmp/lumos-kill-*` 留到一天後的清殘骸。choice-kill 走 `recipes_override` 才會 sweep(`scripts/lumos:29427`),`_ISOLATED_WT_STALE_SEC` 是 86400。

**修法方向**
- C# 開跑前檢查加一道:`run_cmd` 含 `--blame`(任何形式)但沒有 `--blame-hang-dump-type none` 就擋下。
- 或工具自己每個壞法跑完刪 `TestResults/`。
- 驗收條款補一條對應的 `[test:]`。

### F3 〈實務隱患・效能〉冷建置「基準那一次會吃掉」沒有退路定義;預算與上限互相卡住

severity: major

blocking: 是。spec 把它推給實機驗收才量,但時序已經可以從程式推出,而且壞在「一律 no_result」這個方向。實作者會照 Kotlin 的預算寫,在大一點的 C# 專案上永遠算不出結果。

spec 段落:〈實務隱患〉效能、〈範圍〉6 合批編譯預設開。

- 引句:「C# 冷建置比逐支跑慢得多(隔離工作樹沒有 `bin/`、`obj/`),基準那一次會吃掉;真實專案的數字在實機驗收量。」

**程式時序**
1. 每個平台組都建新工作樹,所以每次都是冷的(含 `dotnet restore`,離線環境還要看 `~/.nuget` 有沒有快取)。
2. 合批編譯預設開後,冷建置先由「原樹對照組」`dotnet build` 吃掉。它的上限是 `min(cbudget, remaining, full)`:
   - `cbudget = max_seconds × 0.25`,預設 1800 秒時就是 450 秒。
   - `full = max(600, floor)`。
   - 對照組、所有批次、至多 8 個單獨確認共用同一份 450 秒。
3. 冷建置超過上限時,`compile()` 回逾時,spec 沿用的邏輯是 `cstate=env`,整個平台的合批編譯關掉。失效開放,沒問題。
4. 但接著基準 `dotnet test` 還是要在同一棵冷樹上跑(`_kill_measure_singles` 與 `cmd_guard_kill` 的基準上限都是固定 `max(600, floor)`)。
5. 基準逾時時,每個壞法被記成 `abort: baseline 非綠`,最後 `no_result`,推送前全部要人處置。

**另一個方向:基準被冷建置撐大**
- 沒有走合批編譯(`run_cmd` 推不出編譯指令時),基準 `b_elapsed` 含冷建置。
- 壞法逾時 = `max(b_elapsed×5, floor)`:冷基準 90 秒時,每個掛住的壞法要等 450 秒。
- 預設 1800 秒總時限,4 個掛住的壞法就吃光。spec 的 91 筆實測有 2 筆掛住。

**spec 需補**
- 冷樹先做一次不計時的 restore,或把冷建置的耗時從 `b_elapsed` 扣掉。
- 冷建置超過預算時的明確降級(例如這一組整組記「建置環境不就緒」而不是逐壞法 abort)。
- 補一條驗收條款,用假的慢 `dotnet` 腳本驗這條路。

### F4 〈範圍〉2:兩個語言各掃一次,沒有規定時限怎麼分

severity: minor

blocking: 否。結果不會判錯,最多讓推送前閘多等,最壞約兩倍的掃描時限。

spec 段落:〈範圍〉2、〈實務隱患〉效能。

- 引句:「各語言各自讀自己的型錄、各自呼叫一次語法樹工具(一次呼叫只帶一個規則包)、結果併成同一份清單。」

**佐證**
- file: `scripts/lumos:82111`:`_choice_scan(repo_root, texts, timeout)` 在函式內用整個 `timeout` 另起 `deadline`。
- file: `scripts/lumos:82782`:呼叫端把同一個 `scan_timeout`(整個剩餘時限)傳進去。
- file: `scripts/lumos:82102`:`_choice_sg_version` 每次呼叫另取 `min(timeout, 30)`。

照 spec 字面各呼叫一次、都傳同一個 `scan_timeout`,第二次會再拿到完整時限。Kotlin 檔掃到整批失敗再逐檔退回、再吃滿時限時,C# 那一次仍有完整時限。`pick_timeout`(15 秒)也沒說兩個語言合用還是各一份。

**修法方向**
spec 加一句:兩個語言共用一個 deadline,第二次呼叫傳「剩餘時限」。

### F5 〈範圍〉6 S12 保底:`error MSB` 與截斷的保留樣式沒對齊

severity: minor

blocking: 否。方向是 fail toward 人工處置(no_result),不是誤判殺掉。

**不一致處**
- S12 保底判「壞法編不過」的條件是含 `error CS<數字>` 或 `error MSB<數字>`。
- 截斷時保留中段的樣式只寫 `): error CS`(`_CHOICE_COMPILE_KEEP_RE` 的 C# 版)。
- 逐支階段的 `_kill_run` 呼叫沒帶 `keep_re`:file: `scripts/lumos:29470` 一帶的逐支 `_kill_run` 只轉給 `_kill_cap` 的預設值。
- 結果:輸出超過 256KB 被截斷(大量 nullable 警告很容易)時,落在被砍中段的 `error MSB`/`error CS` 行會消失,保底失靈。

**修法方向**
- 補一句 C# 逐支階段也帶保留樣式,並含 `MSB`。
- 或明寫保底只在輸出未截斷時有效。

## 其他項目

- **逾時整組殺**:已查證可行。`dotnet test` 的 testhost 與本次的 MSBuild 子程序都在 leader 的新 session 群組裡,我實測 60 秒逾時殺掉後 `ps` 該群組空。殘留的只有 F1 描述的「別的群組裡的重用節點」。
- **「鎖住隔離工作樹讓它收不掉」**:在 macOS 與 Linux 上不成立。殘留的節點與編譯伺服器不影響 `git worktree remove` 與 `rmtree`,我實測節點存活時資料夾仍可刪。`_isolated_worktree` 的收尾沒問題;真正的問題是 F1 的寫入競爭,以及閒置期間程序殘留,與刪不刪得掉無關。
- **增量編譯(修改時間同一秒、大小相同)**:已讀,除了 F1 沒有別的 finding。現有 `_kill_wait_new_second` 與 `_kill_after_write` 把每次寫入都錯開到不同秒,而且寫不開時回 `_CHOICE_COMPILE_UNVERIFIED` 不判。spec 不改這一段,C# 沿用即可。
- **基準那一次的逾時**:見 F3。固定 `max(600, floor)`。
- **輸出上限**:除了 F5,已讀無 finding(上限 256KB、頭尾各半的做法與語言無關)。
- **兩個會談同時跑**:各自的隔離樹路徑不同(`mkdtemp`),寫入互不干擾。F1 的寫入競爭只發生在自己那棵樹裡,另一個會談不受影響,但 spec 說「不新增任何共用可變狀態」不精確:編譯伺服器與 MSBuild 節點、`~/.nuget/packages` 是跨會談共用的。這只是措辭問題,不單獨成條。

## 圖譜鏡頭:對照牽連節點

- **`Systems/guard-kill`**(守衛面):摘要欄的 `KEY:★INVARIANT★ guard kill rc 優先序:弱證據(unattributed/timeout)不放行執行錯誤` 與「baseline 前置防假殺」。
  - 判「會影響」。F1 的壞版 dll 殘留會讓「baseline 前置防假殺」失效:基準本身可能跑在上一個壞法的 dll 上,弱證據分類也無法補救。
  - 驗收條款需補一條對應的 `[test:]`。
- **`Systems/kotlin規則包`**:spec 把語言表抽出來、Kotlin 列的值原封搬進去。
  - 判「不影響」:Kotlin 路徑的 `_kill_run`、`_kill_cap`、預算與時限不動,F1 到 F3 只發生在 C# 平台。
  - 前提是 C# 的環境變數與開跑前檢查只作用於 C# 平台。

最嚴重 severity 是 major,blocking 共 3 條(F1、F2、F3)。
