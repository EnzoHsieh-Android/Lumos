severity: major

# 設計審 r3:正確性席(sonnet)

整份 spec 我逐節讀完,函式與常數也都對照程式查過。`_lint_new_tools`、`_lint_new_changed_files`、`_situation_rule_force_exit`、`_isolated_worktree`、`_stack_changed_ok` 都在,行為跟 spec 描述的現況一致。`_lint_sarif_claims`、`_lint_is_project_cmd`、`_lint_shape_advisories` 目前不存在,spec 說它們是新增,所以不算缺。下面是我找到的、照字面實作會判錯的輸入。

## Finding 1:只刪 `.cs`、沒改別的 `.cs` 的推送,整專案命令根本不跑

severity: major
blocking: 是。照字面做,「刪掉一支檔害別檔編不過」這個最典型的整專案編譯錯誤會被判成沒事。

- spec 段落:範圍 2「一條整專案命令只在要掃的檔裡有它那個副檔名時才跑」。〈用詞〉把「要掃的檔」定義成 `head_files` 的鍵。
- 引句:「一條整專案命令只在要掃的檔裡有它那個副檔名時才跑。」
- 具體輸入:一個提交只刪除 `Lib/Helper.cs`,`App/Program.cs` 還在呼叫 `Helper.Do()`。
- 具體錯誤結果:
  - 刪除的檔不在 `head_files` 裡,也不在 `pairs` 裡,所以整專案命令不跑。
  - 閘回 `no-files`(沒有要掃的檔),放行,但現在那一版其實編不過(CS0103)。
  - 這正是範圍 2「連帶的編譯錯誤」想抓的情境,只是改成了刪檔。
  - 〈不做〉裡沒列這種情況。
- 佐證:
  - file: `scripts/lumos:46751-46787`(`_lint_new_changed_files` 內)。`elif code == "D"` 直接 `i += 2`,而且 docstring 寫「刪除的檔不收」。
  - file: `scripts/lumos:47225-47260`(`_lint_new_tools` 內)。`code_pairs` 空了就在 `no-files` 早退。
- 修法方向:整專案命令的觸發條件要納入「改動前那版有、現在沒有的 `.cs`」,也就是被刪的檔。

## Finding 2:連帶編譯錯誤排除測試路徑,常見的 `src/` 加 `tests/` 專案改簽章會漏

severity: major
blocking: 是。連帶編譯錯誤這個機制在標準 .NET 目錄結構下會判乾淨,而 `dotnet build` 其實是紅的。

- spec 段落:範圍 2「連帶的編譯錯誤」那兩條,以及〈不做〉第一條。
- 引句:「落在「不是這次改到、但副檔名相同、照既有口徑不算測試檔」的檔的結果」
- 具體輸入:
  - 提交只改 `src/Shop/Calc.cs`,把 `Add(int,int)` 改名為 `Sum`。
  - `tests/Shop.Tests/CalcTests.cs` 沒改,它呼叫 `Add`。
  - 測試專案在方案裡。
- 具體錯誤結果:
  - 兩邊的涵蓋清單都有 `CalcTests.cs`,報告裡也有 `CS0117` error。
  - 但它被「不算測試檔」的口徑濾掉了。
  - 判定是 clean,CI 與編譯卻會紅。
  - 排除測試檔的理由是「不掃測試檔的風格告警」,對編譯 error 不成立:error 不管檔案是不是測試都該擋。
- 佐證:file: `scripts/lumos:44013`。`_PITFALL_DIFF_TEST_PAT` 含 `(?:^|/)tests?/`,所以 `tests/…/CalcTests.cs` 和 `test/…` 都被當測試檔。
- 修法方向:第 ② 組的 error 比對不套測試路徑過濾。

## Finding 3:同副檔名宣告兩條整專案命令時,`uncovered` 沒說是逐命令還是全域

severity: major
blocking: 是。兩種讀法都會做錯:要嘛永遠判沒檢查到,要嘛吞掉別條命令已經報出來的新告警。

- spec 段落:範圍 3「對每一支要掃的檔(只看這條命令那個副檔名的)」,以及「記進 `uncovered` 的檔,兩邊的告警都不進比對」。
- 引句:「記進 `uncovered` 的檔,兩邊的告警都不進比對。」
- 具體輸入:
  - `.lumos/lint-project.json` 是 `{"cs": ["…--project Backend.sln…", "…--project Tools.sln…"]}`。這個形狀合法,範圍 1 允許每個副檔名有一串命令。
  - 提交改 `Backend/A.cs`,加一條新告警。
- 具體錯誤結果:
  - Backend 命令的報告涵蓋 `A.cs` 且有那條新告警。
  - Tools 命令的涵蓋清單沒有 `A.cs`,所以「現在那一邊沒看過它」成立,`A.cs` 進 `uncovered`。
  - 若 `uncovered` 是全域集合,Backend 報出的新告警會被丟掉,放行。
  - 若是逐命令的集合,每次推送都會有一條命令把它判成沒檢查到。
  - spec 沒定「檔被任一條命令涵蓋就算涵蓋」,也沒說告警丟棄只限那條命令。
- 修法方向:涵蓋要對「所有整專案命令的涵蓋清單聯集」判,或明寫逐命令且丟棄只限該命令的告警。

## Finding 4:第二個終止訊號走 `os._exit`,收不到整專案命令的程序群組

severity: major
blocking: 是。spec 寫「收程序的保證是整組強殺」,第二個訊號這條路不成立,而且 S5 只測第一個訊號。

- spec 段落:範圍 2「中斷」「收尾」,以及〈實務隱患〉資源。
- 引句:「收程序的保證是整組強殺,不靠命令自己關常駐程序。」
- 具體輸入:整專案命令建置中,工具對話逾時,連送兩次 SIGTERM(或 Ctrl-C 兩次)。
- 具體錯誤結果:
  - 第二個訊號進 `_situation_rule_force_exit`,它只殺 `_KILL_RUN_LIVE` 裡登記的程序,然後 `os._exit`,不跑 `finally`。
  - 整專案命令是 `_lint_spawn` 開出來的,不在 `_KILL_RUN_LIVE`。spec 沒要求登記它,加 `log_path` 也沒改這點。
  - 結果是 MSBuild 與 csc 整組程序活著,繼續寫那棵之後才被清掃的樹。
  - 〈資源〉只提到 SIGKILL 時建置程序不會被收,沒提這條路。
- 佐證:
  - file: `scripts/lumos:80171-80175`。`for proc in list(_KILL_RUN_LIVE.values()): _kill_proc_group(proc)`,接著是 `os._exit(st.force_rc)`。
  - file: `scripts/lumos:46232-46242`。`_lint_spawn` 只呼叫 `_lint_wt_register`,沒有登記進 `_KILL_RUN_LIVE`。
- 修法方向:開程序後登記進 `_KILL_RUN_LIVE`,收尾時拿掉,並加一條第二個訊號的測試。

## Finding 5:改動前那版有語法錯誤時,同專案的分析器告警整批消失,現在那版的舊告警會全算新增

severity: minor
blocking: 否。前提是改動前那一版本身編不過,而範圍起點通常是主線、通常能編;誤擋可以逐筆放行。

- spec 段落:範圍 2「改動前那一邊沒有任何 `*.sarif`」那條只處理整份報告缺席,沒處理報告在、內容不完整的情況。
- 引句:「改動前那一邊沒有任何 `*.sarif`:現在那一邊有涵蓋清單 → 不記 `env`」
- 實測(dotnet 9,自建專案):
  - 專案有 `CS0168`、`CA1822` 等告警,另有一檔語法錯誤 `void G( { }`。
  - 報告只剩 `CS1026` 一條 error,所有 `CS` 警告與 `CA*` 都沒有。
  - 乾淨版本有 8 條告警。語意錯誤(未定義變數)時分析器仍會跑,只有語法錯誤會這樣。
- 具體錯誤結果:改動前那版含語法錯誤、現在那版修好並改了同專案的檔時,現在那版所有舊告警都是新增,會誤擋。涵蓋清單兩邊都有,所以不會落到 `uncovered`。
- 修法方向:改動前那版的報告含 error 級時,對該專案不比 warning,或記沒檢查到。

## Finding 6:涵蓋核對的「改動前那一邊」沒說改名要對回舊路徑

severity: minor
blocking: 否。說明不精確,改名檔的最壞結果是狀態變 `not-checked`,不是漏擋,也不是誤擋。

- spec 段落:範圍 3,「改動前那一邊沒看過它」與「有舊路徑」。
- 引句:「它在改動前就存在(有舊路徑)、起點不是空樹、而改動前那一邊沒看過它」
- 問題:改名檔 `Old.cs` 改成 `New.cs` 時,改動前那邊的涵蓋清單只有 `Old.cs`。字面比 `New.cs` 會判成沒看過,不是「沒改名的檔」。建議明寫用 `pairs` 把現在路徑換回舊路徑再查,像範圍 2「對檔」那樣。

## Finding 7:`level` 欄位的取得方式沒定義

severity: minor
blocking: 否。實作者能從 SARIF 補出來,是文件精度問題。

- spec 段落:範圍 2「讀報告」與「連帶的編譯錯誤」,涉及 `skip_levels` 與 `error` 級過濾。
- 引句:「整專案命令傳 `skip_levels=("note", "none")`:這兩級的結果不收(範圍 5)」
- 問題:現行 `_lint_run_and_parse` 的 claim 字典只有 `file`、`line`、`end_line`、`source`、`rule`、`message`,沒有 `level`。spec 沒說新增 `level` 鍵、缺 `level` 時預設值(SARIF 規格預設是 `warning`)、或 1.0 版 `level` 的對映。這會讓 `skip_levels` 與 error 過濾各自猜。
- 佐證:file: `scripts/lumos:46367-46385`,claim 字典沒有 `level`。

## 各節與守衛面結論

- 白話、為什麼、實測、用詞、轉接指令與注入檔:已讀,除上面幾條外無 finding。
- 範圍 8(`threading` 型樣):
  - 已讀,無 finding。我用 `re.I` 的樣式推演過,S9 四個案例都符合預期。
  - 副作用:完整寫成 `System.Threading.Interlocked.Increment(…)` 這種寫法不再觸發併發題。這是 spec 的刻意取捨,不構成失敗場景。
- 範圍 9、10 與依據來源:已讀,無 finding。`_unseen_lint_seen` 現行靠 `_lint_new_cmd_targets` 判斷,spec 改法可行。
- 守衛面(多擋或漏擋):
  - 漏擋:Finding 1、2、3。
  - 多擋:Finding 5。
  - 沒有整專案宣告檔的專案:檔案命令路徑不變,我查證 `_lint_new_run_cmds` 與 `_lint_new_run_one` 沒被 spec 動到,這點成立。
  - 資源與回滾:除了 Finding 4,其餘沒找到會判錯的輸入。

## 計劃牽連節點的判斷

- `Systems/pitfalls-code-loop`:不影響既有合約。它只新增 `uncovered` 與 `suppressed_new` 兩個判定鍵,而且不進 `_LINT_NEW_COUNTED_KINDS`。
- `Systems/pitfalls-lint-adapter`:不影響。新增轉接指令,不動既有 adapter。
- `Systems/lint-declaration-health`:不影響。只多一條驗證與 N2 提醒,既有宣告不受影響。
- `Systems/linter精選目錄`:純文件同步,不影響行為。

最嚴重 severity 是 major,blocking 共 4 條(Finding 1 到 4)。
