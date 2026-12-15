severity: minor

審查範圍是 4ea70904 到 e4633359。三個指定測試和 `test_test_quality_scan.py` 都過(3 passed;2 passed;14 passed;38 tests OK)。我另外改壞兩處,確認測試會翻紅(見第三問)。

## Finding 1

severity: minor
blocking: 否
引句:「if seg.islower() and seg.endswith('tests'):」
file: `scripts/test_quality_scan.py` 的 `dir_name_is_test`(修後版第 387–394 行)。

失敗場景:全小寫、以 tests 結尾的名字都被當成測試目錄。
- 輸入是 `contests/src/app.ts`,例如 TS 專案裡的賽事功能目錄,裡面是正式碼。
- `lumos test-quality-scan contests --json` 把 `app.ts` 列成候選,狀態是 `unsupported`,rc=2。
- `protests`、`attests`、`latests` 同樣中招。
- 單數的 `contest`、`attest` 沒事。
- 這是 r1 修掉的「子串比對把正式碼當測試」,用「以 tests 結尾」換了個形狀又出現。

歸因:有證據的修復回歸。
- 修前 4ea70904:`contests` 回 `no_tests`。
- 修後 e4633359:`contests` 列出 `app.ts`。
- 命令:`python3.14 <該版>/test_quality_scan.py w/contests --json`。修前版用 `git show 4ea70904f2b9179e8a9fe016063d64cdb0c0b2c9:scripts/test_quality_scan.py` 取出。
- `dir_name_is_test('contests')`、`protests`、`attests`、`latests` 修後都回 True。
- 單元測試的反例清單只有單數 `contest`、`attest`,所以抓不到。

## Finding 2

severity: minor
blocking: 否
引句:「if any(w.lower() in ('test', 'tests') for w in DIR_NAME_WORD.findall(seg)):」
file: `scripts/test_quality_scan.py` 的 `dir_name_is_test`(同一函式)。

失敗場景:
- 只要駝峰切出來有一個詞是 Test,整個目錄就算測試目錄。`TestData`、`TestResults`、`TestUtils` 因此全中。
- 輸入是 `TestData/src/app.ts`,會被列成測試候選。小寫的 `testdata` 照舊不算,同一個意思兩種結果,前後不一致。
- `TestProject1` 要算測試是作者的刻意設計,這是它的副作用。

歸因:有證據的修復回歸。
- 修前:`TestData` 回 `no_tests`。
- 修後:列出 `app.ts`。
- 命令同 Finding 1。

## Finding 3

severity: minor
blocking: 否
引句:「刪暫存在收掉所有程序群組之後(_KILL_RUN_LIVE 先收)」
file: `scripts/lumos:48376`(`_lint_wt_on_term`)與 `scripts/lumos:48317`(`_lint_wt_reap`)。

失敗場景:
- 推送閘跑在工作樹模式,整專案命令用 `_kill_run` 跑 `( lumos dotnet-sarif … )`,這時收到 SIGTERM。
- 處理器只收 `reg["procs"]`,不收 `_KILL_RUN_LIVE`,然後刪掉 `borrowed_dirs`,再 `os._exit(3)`。
- 結果是建置程序群組還活著,它的 `lumos-dotnet-tmp-*` 先被刪了。輸出卻寫「已收掉檢查工具」。
- 這跟 H3 同一個根因(先刪暫存、程序還活著),但 r3 修補只改了證據包的強制結束路徑。

歸因:有證據的原有漏查。
- 修前後這段程式都沒改,兩版行為相同。
- 重現:載入 `scripts/lumos`,呼叫 `_lint_wt_begin(None, handler=False)`,在執行緒裡跑 `_kill_run("sleep 25; : dotnet", priv, 60, nowatch=False)`,再把 `os._exit` 換成會丟例外的函式,呼叫 `_lint_wt_on_term(15, None)`。
- 結果:`tmp before` 有 `lumos-dotnet-tmp-*`;`tmp after handler` 是 `[]`;`proc still alive after handler: [(pid, True)]`。

## Finding 4

severity: minor
blocking: 否
引句:「_LINT_WT_REG["borrowed_dirs"].add(tmp)」
file: `scripts/lumos:30914-30921`(`_dotnet_child_tmp`)、`scripts/lumos:90486`(`_situation_rule_force_exit`)。

失敗場景:
- 暫存目錄只在 `_LINT_WT_REG` 不是 None 時才登記進 `borrowed_dirs`。
- guard kill、choice-kill 等非工作樹模式的 `_kill_run` 跑 dotnet 命令時,第二個終止訊號走 `os._exit`,`finally` 不跑,沒有任何東西會刪 `lumos-dotnet-tmp-*`。
- 這是 r1 問題單要收的「中斷路徑留殘骸」,只補了工作樹模式。

歸因:有證據的原有漏查,兩版都有。
- 重現:子程序載入 `scripts/lumos`,在執行緒跑 `_kill_run("sleep 25; : dotnet", priv, 60, nowatch=False)`,主執行緒呼叫真的 `_situation_rule_force_exit`(未改 `os._exit`,`_LINT_WT_REG` 為 None)。
- 結果:rc=130,`ls priv` 剩 `lumos-dotnet-tmp-7o2vrj9h`。

## 審查三問

**1. 原問題的修復效果有何行為證據?**
- H2:外層逾時會 SIGKILL 整個群組,把 `lumos dotnet-sarif` 的 `finally` 也殺掉。修後外層也給專屬暫存目錄並整棵刪,私有暫存區不剩 `lumos-dotnet-tmp-*`。
- 我把 `_dotnet_child_tmp` 的條件改回只認 dotnet 後重跑 `t_dotnet_child_tmpdir_sarif_outer_timeout`,兩條斷言都翻紅,殘留目錄是 `lumos-dotnet-tmp-jfvxo13r`。
- 我自己寫的獨立探針(`mut` 版本)也在 `left` 看到殘留。
- H1:`APITests`、`MyAppUITests`、`Acme.UITests`、`XMLTests`、`unittests`、`apitests`、`e2etests`、`TestProject1` 的單元測試都過。三種 csproj 宣告各自成立,一般類別庫、`IsTestProject` false、宣告超過 64KB、讀不到的專案檔都回 `no_tests` 且不當掉。
- 效能:255 字元的名字拆詞約 2e-5 秒到 6e-5 秒,沒有回溯問題。
- H3:`t_evidence_pack_force_kills_before_reap` 過,記錄顯示先收兩種程序群組、後刪暫存。我沒另做變異驗證這一支,只讀過它的判準是「刪暫存的位置在所有收群組之後」。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 正常路徑:`_kill_run` 正常結束、逾時、KeyboardInterrupt 都在 `finally` 刪暫存。
- `dotnet-sarifx`、`my-dotnet-sarif`、`dotnet-sarif.txt` 不算 dotnet-sarif;一般命令不給暫存目錄。
- 暫存目錄來自 `mkdtemp`,刪除不會碰到使用者自己的 TMPDIR。
- 相鄰路徑有兩個破口:Finding 3 的 SIGTERM 路徑,和 Finding 4 的非工作樹強制結束路徑。
- 預先算好的殘留資料是「算不出來」。我只在修補差異看到 `.governance-log` 的新增列(fix-check、delguard、canary、design-loop),沒有 residual-ask 列,所以沒有可逐條答的合約。
- 固定席筆記(guard-kill、test-quality-scan、證據包)裡我讀到的 WHY 與 PITFALL 沒有被破壞。

**3. 新發現的同一案例在修前、修後各是什麼結果?**
- Finding 1 和 2 是修後才有:`contests` 與 `TestData`,修前 `no_tests`、修後被列成候選。
- Finding 3 和 4 修前修後相同,是原有漏查。

我不是用作者的測試證明沒有回歸,四條都是自己跑出來的。我的暫存目錄與兩份測試留下的 `gctl-run-*` 已用字面路徑刪除。

總結:整份最高等級 minor