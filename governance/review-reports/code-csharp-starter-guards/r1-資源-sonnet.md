severity: minor

我是資源鏡頭。沒有找到會擋住合併的問題,下面三條都是小問題。重現都用測試檔裡的假 `dotnet`,在我自己的複本裡跑,沒有跑真的 `dotnet`。

### F1 連送兩次中斷訊號後,dotnet 的專屬暫存目錄永久留下

severity: minor
blocking: 否
引句:「_DN_KILL_HINT = "收到中斷:正在收掉 dotnet 與暫存工作樹;再送一次就強制結束(留下的工作樹一天後會被清掉)"」
file: `scripts/lumos:37390`
依據: repro: 假 dotnet 的 restore 睡 40 秒,跑 `lumos vuln-scan`(TMPDIR 指到私有目錄),對它先送 SIGHUP 再送 SIGTERM
```
rc 130
強制結束:這道檢查沒跑完,這次不算檢查過
left in TMPDIR: ['lumos-dotnet-gate-j0g5tz06', 'lumos-git-trace-lo48mcjl', 'lumos-dotnet-tmp-gwp2gjl0']
```

1. 輸入:`dotnet` 正在跑時收到第二個訊號。例如關終端時 SIGHUP 之後接 SIGTERM,或按兩次 Ctrl-C 且間隔超過 2 秒。
2. 路徑:`_situation_rule_force_exit` 直接 `os._exit`,`_kill_run` 的 `finally` 不會執行。
3. `_dotnet_child_tmp` 只在 `_LINT_WT_REG` 不是 None 時登記這個目錄。這兩道閘不在那個模式,也沒有設 `st.on_force`。
4. 結果:`lumos-dotnet-tmp-*` 留下。全檔沒有任何清掃認這個前綴;一天後的清殘骸只認 `lumos-dotnet-gate-`。
5. 影響:每次強制中止多一份 dotnet 暫存,只能等系統清暫存目錄。提示訊息也只提到工作樹。

### F2 dotnet 的輸出整份寫到磁碟,再整份讀進記憶體,沒有上限

severity: minor
blocking: 否
引句:「輸出寫進檔再讀:共用的跑法只留 256KB。」
file: `scripts/lumos:76408`
依據: repro: 假 dotnet 在 `test` 時多印約 1.8 億字元,跑 `lumos dotnet-checks`,量子程序的記憶體尖峰
```
mb 0   rc 3 2.6 peak child RSS MB 599
mb 200 rc 3 3.2 peak child RSS MB 1108
```

1. 輸入:守門測試起程式時大量寫記錄,例如背景服務在重試迴圈裡一直印。
2. 路徑:`run.dotnet` 用 `>` 把輸出導到檔案,`_dn_read` 一次 `f.read()` 整份讀回。
3. `why()` 還會再切行,另做一份清單。`g.trx` 也用 `ET.parse` 整份解析。
4. 結果:記憶體隨輸出量線性長,上例多用約 500MB。磁碟寫入只受時間上限限制。
5. ⚠ 真的 `dotnet test` 預設會轉出多少測試主機的記錄,我沒有驗(不准跑 `dotnet`)。

### F3 起點檢查先還原所有專案,一個慢專案就讓守門測試完全沒啟動

severity: minor
blocking: 否
引句:「info = _dc_info(run, projs)」
file: `scripts/lumos:76670`
依據: repro: `src/Aaa` 的 restore 睡 30 秒,另有一個網站和一份帶紅的守門測試,`budget_sec` 設 6
```
rc 3 8.7
C# 起點檢查:沒查到——3 項,這次不擋。
  - src/Aaa/Aaa.csproj:時間到了,沒跑完
  - src/App/App.csproj:時間到了,沒跑完
  - tests/App.Tests/App.Tests.csproj:時間到了,沒跑完
['--version', 'restore']
```

1. 輸入:大方案,或排在前面的某個專案還原很慢,跟守門測試無關。
2. 路徑:`_dc_info` 照檔名順序還原並問完所有專案,之後才輪到 `_dc_guards`。時間在前段用完,後面每次 `run.dotnet` 都直接回「逾時」。
3. 結果:本機回 3 放行,本來會紅的守門測試一次都沒跑。雲端帶 `--ci` 回 1,會擋下,但看不到那筆紅。
4. 本機放行「沒查到」是計劃寫明的行為。這裡的問題只在順序:沒有守門測試的專案也能吃掉守門測試的時間。

### 查過、沒有列為發現的

- **逾時與 Ctrl-C:** 第一個訊號會轉成 `KeyboardInterrupt`,走 `_kill_run` 收程序群組、`_isolated_worktree` 的 `finally` 刪工作樹。這是讀碼判的。
- **漏洞閘部分沒查到:** 120 秒內只查完部分專案時,本機回 0,帳記 `passed`(實跑得 `('passed', 1, 2)`,即查到 1、沒查到 2)。這符合 `docs/lumos-toolchain-knowledge/Projects/CSharp新專案起點就擋得住_計劃.md` 第 102 行,所以不列。要知道的是:專案按固定順序查,排後面的專案在本機每次都輪不到。
- **常駐程序:** 建置節點與編譯伺服器由 `_kill_run` 的環境變數關掉。使用者自己開了 `DOTNET_CLI_USE_MSBUILD_SERVER=1` 時會不會留下常駐程序,⚠ 沒驗。
- **大方案的預算:** 起點檢查會對每個非測試專案目錄各建一次壞程式,成本隨目錄數線性長。真 `dotnet` 下 300 秒夠不夠,⚠ 沒量。

### 證據包

- 誤報: E29f3b3239ff3 理由:寫壞程式的檔用 `with` 開,一定會關,內容是固定的小字串。
- 誤報: Ebcfc45369866 理由:檔案控制代碼用 `with` 開,一定會關;整份讀進記憶體的問題另列在 F2。

### 固定席筆記

- **`bound-tests-gate`、`guard-kill` 的合約:** 這一包沒改 `_kill_run` 和 `_situation_rule_signals`,只是呼叫它們。合約測試閘的行為與 guard kill 的離開碼、`--json` 不受影響。
- **`lumos-cli-lifecycle`(重注入保留 sentinel 外內容)、`lumos-cli-read`(search 排除 superseded):** 這一包沒碰那兩條路。
- **`測試假綠形態`:** 那條合約講的是修 bug 的還原翻紅測試。這次是新功能,不適用。
- **`pitfalls-code-loop`、`測試執行器`:** 在資源面沒看到影響。
- **其餘只列名的節點:** 我沒有逐篇開。

我的暫存目錄 `/tmp/lumos-seat-work/code-csharp-starter-guards/資源-sonnet` 已刪除。

最高等級:minor
