severity: major

整體判讀:規格把整專案建置的資源收尾,押在「正常結束時 `_isolated_worktree` 的 finally 會跑」。推送這條路(`lint-new --diff`)被 SIGTERM、SIGHUP 或強殺時,finally 不會跑。Ctrl-C 時 finally 會跑,卻沒人收建置程序。時間預算在兩次建置之間也沒分配。

## 逐節判讀

### 〈白話〉〈為什麼〉〈實測〉〈用詞〉
已讀,無 finding。

### Z1:範圍 2,兩邊建置的時間預算
severity: major
blocking: 是。照字面實作,大專案會讓整專案命令永遠自動放行,守衛名存實亡。
引句:「時間預算的規則跟檔案命令相同」

規格說預算規則「跟檔案命令相同」,只在整條命令開跑前判 `budget`,逾時記 `env`。但整專案命令要依序建兩次(改動前、改動後),規格沒有說兩邊怎麼分預算。

具體時序:
1. 總預算 300 秒,某方案單邊建置約 200 秒。
2. 改動前那邊開跑時剩 300 秒,跑完剩約 100 秒,沒有被擋。
3. 改動後那邊的逾時是 `max(1, int(budget_end - now))`,約 100 秒,建置逾時。
4. 結果記 `env`,自動放行並記帳。

後果:單邊建置超過約 150 秒的專案,每次推送都放行,守衛永遠不擋。更糟的是,預算耗盡時 `max(1,…)` 會給出 1 秒的逾時,等於必然逾時。這正是既有註解說「不要用一個必然逾時的值去跑它」要避免的事。

規格的〈效能〉段只提「跑到一半逾時的自動放行」,沒有處理每邊的保底與先後順序。

佐證:
- file: `scripts/lumos:47337` 的 `_lint_new_run_one` 傳 `timeout=max(1, int(budget_end - _time.monotonic()))`。
- file: `scripts/lumos:47309` 的 `_lint_new_run_cmds` 只在整條命令前判 `per_cmd_floor_sec`(預設 30)。

需要補的條款:
- 每邊開跑前各判一次保底。
- 規定先跑哪一邊。
- 規定第二邊保底不足時算 `budget`(擋)還是 `env`。

### Z2:範圍 2、〈實務隱患〉資源,中斷時的收尾
severity: major
blocking: 是。「結束後工作樹與暫存資料夾都收掉」只在正常結束或一般例外成立,規格卻把它寫成已具備。
引句:「結束後工作樹與暫存資料夾都收掉」

推送前的路徑是 `cmd_lint_new --diff` → `_lint_new_verdict` → `_lint_new_tools`,沒有裝 SIGTERM 處理器。

- 處理器只在工作樹模式的 `_lint_wt_begin` 裡裝(`scripts/lumos:45250-45260`)。
- 逾時、斷線、終端關閉送 SIGTERM 或 SIGHUP 時,Python 直接死。
- `_isolated_worktree` 的 finally(`scripts/lumos:29035-29055`)不跑。

後果,每項都是具體可見的:
1. 兩棵樹(含 `obj/`、`bin/`)留在系統暫存區。
2. 版本庫的 `.git/worktrees` 登記殘留。
3. 建置程序群組變孤兒,繼續在樹裡跑。

規格的唯一補救是「超過一天的殘骸清掃」,有兩個缺口:
- 清掃只在下一次整專案命令(`sweep_repo`)才執行,等待期間磁碟與登記一直占著。
- 清掃只殺資料夾,不殺孤兒程序。

規格也沒有為 `lint-new --diff` 加訊號處理。

佐證:
- 孤兒程序已實測。我用 `start_new_session=True` 開 `dotnet build`,然後讓父程序離開、不殺群組。群組內的 `sh`、`dotnet` 及其 `Exec` 子程序(`sleep 40`)在父程序離開後仍存活。這就是 `_lint_spawn` shell 模式的開法(`scripts/lumos:46232`)。
- 對照組:`os.killpg(pid, SIGKILL)` 能把整組殺乾淨。所以逾時那條路沒問題,問題只在「父程序先死」的路徑。

### Z3:範圍 2,Ctrl-C 與例外時建置群組不殺
severity: major
blocking: 是。Ctrl-C 是規格要求最壞時序之一,而且會把 `dotnet build` 留在已被刪的樹上繼續寫檔。
引句:「被強殺時的殘骸由 `_isolated_worktree` 的殘骸清掃」

`_lint_run_and_parse` 收到 `KeyboardInterrupt` 或任何例外時,只在 `_LINT_WT_REG is not None`(工作樹模式)才 `_kill_proc_group`。推送路徑不是工作樹模式。

時序:
1. 使用者在 `dotnet build` 期間按 Ctrl-C。
2. 建置程序在新 session,終端的 SIGINT 到不了它。
3. Python 端 `KeyboardInterrupt` 往外傳,`_isolated_worktree` 的 finally 跑 `worktree remove --force` 並 `rmtree`。
4. 建置還在跑,繼續往被刪的路徑寫檔。

⚠ 我判斷 .NET 的 `Directory.CreateDirectory` 會遞迴重建缺的上層資料夾,所以 `/tmp/lumos-lintproj-*/wt/obj/…` 可能重新長出,沒有 git 登記,要等一天後清掃。這點我沒實測。

規格的整專案路徑需要自己負責收群組(`except BaseException: _kill_proc_group`),或在 `_lint_new_run_project` 裡 try/finally 收掉。

佐證:file: `scripts/lumos:46297-46304`(`except BaseException:` 內的 `if _LINT_WT_REG is not None:`)。

### Z4:範圍 1,既有路徑與 `_lint_spawn` 的 stdin
severity: minor
blocking: 否。不改也不會做出壞系統,多半只是推送時偶發卡住。
引句:「那些呼叫端都在工作目錄跑,原樣送出會在工作目錄建一個字面叫」

shell 模式的 `Popen`(`scripts/lumos:46236`)沒給 `stdin=DEVNULL`。argv 模式有給。

- 整專案命令是長時間、跑完整建置、可能觸發互動(NuGet 憑證提供者、`dotnet` 首次體驗提示)的命令。
- 它會繼承 pre-push 掛鉤的 stdin,也就是 git 餵進來的 ref 清單管線。

規格新增的這條路應該明講 stdin 接 DEVNULL。我沒有實測會不會真的卡住,所以不升級。

### 〈實務隱患〉並行:兩個會談同時推
已讀,無 finding。

- 規格說兩邊暫存互不相干,我同意。
- 我實測 24 個並行 `git worktree add --detach <tmp>/N/wt`,全部成功。基本名都是 `wt`,git 自己會加編號。
- 一邊的 `prune` 只清「資料夾已不存在」的登記,不會誤清別人正在用的樹。
- 殘骸清掃只動超過 `_ISOLATED_WT_STALE_SEC`(86400 秒)的資料夾,不會掃到別人進行中的樹。

小提醒:清掃用 `base.glob(prefix+"*")` 掃整個系統暫存區,不分版本庫。它對別的版本庫留下的資料夾 `worktree remove` 會失敗,改走 `rmtree`,對方的登記要等對方自己 `prune`。規格若要宣稱「登記不殘留」,應註明這點。

### Z5:範圍 2、〈實務隱患〉資源,磁碟
severity: minor
blocking: 否。不會做出壞系統,但規格宣稱不完整。
引句:「每次推送多兩次整棵取出加兩次完整建置」

規格沒說兩邊的樹是巢狀同時存在(兩個 `with`),還是依序一邊用完先收。

- 巢狀:同時占兩棵完整樹加兩份 `obj/`、`bin/`,另有 `.lumos/lintbase-*` 的快照。
- 依序:峰值只有一棵。

兩個方案的差別規格沒講,也沒有磁碟不足的處理。磁碟滿時建置失敗會落到 `env`,等於放行,尚可接受。建議明寫依序收掉,把峰值降到一棵樹加一份 `obj/`、`bin/`。

### Z6:〈實務隱患〉資源,報告記憶體
severity: minor
blocking: 否。規格已承認並附理由,但低估了倍數與數量。
引句:「整份讀進記憶體解析,不套上限」

- 規格寫上百個專案、「解析吃數百 MB」,沒有算兩邊。
- 既有註解寫「整份讀進來再解析約吃檔案大小 8 倍的記憶體(60 萬條約 2GB)」(`scripts/lumos:46310` 附近)。
- 兩邊都留在記憶體裡,每支檔還有 `claims` 清單加快照指紋。
- 規格沒有說明「逐檔解析、解析完立刻丟掉 `data`」。如果實作是把所有 `*.sarif` 先讀完再解析,峰值是全部加總。

建議明寫逐檔處理,且一邊完成後只留 claims。

### Z7:範圍 2,「範本命令關掉常駐程序」的覆蓋範圍
severity: minor
blocking: 否。
引句:「--no-incremental -nodeReuse:false -p:UseSharedCompilation=false --nologo -v q」

- 逾時整組殺是有效的。我實測 `killpg(SIGKILL)` 後群組內沒有殘留(`dotnet`、`sh`、`sleep`)。
- 規格的 `-nodeReuse:false -p:UseSharedCompilation=false` 只覆蓋 MSBuild 節點與 Roslyn 編譯伺服器。
- 它只靠範本命令保證。專案若宣告的是自己的 `dotnet build`(N2 只提醒不擋),不帶這兩個旗標,節點與編譯伺服器會逃出整組殺嗎?
  - ⚠ 節點多半仍在同一程序群組,整組殺能殺到。
  - ⚠ 我沒驗證「重用節點自己 `setsid`」的情況。我在本機看到過別個會談遺留的 `/nodeReuse:true` 節點,其 ppid 是 1。
- 規格該說清楚:整專案命令的收程序保證是「整個群組 SIGKILL」,而不是依賴旗標。

### Z8:範圍 2,`_lint_new_run_cmds` 與工作樹模式共用
severity: minor
blocking: 否。
引句:「`_lint_new_run_cmds` 先判是不是整專案命令,是就改叫新函式 `_lint_new_run_project`」

規格把分支排在 `_lint_new_run_cmds`(`scripts/lumos:47300`),但這支函式也被 `lint-new --worktree`(`scripts/lumos:45561`)呼叫。工作樹模式的白名單 `allowed` 不含整專案命令,所以目前不會誤跑。

- 規格寫「只在 `_lint_new_tools` 這條路」,與實作位置字面上不一致。
- `_lint_new_run_cmds` 沒有 `base_ref`、`head_ref` 參數,規格沒說怎麼傳進去。實作者要自己決定,可能順手改到工作樹路徑的簽名。

### 〈實務隱患〉守衛面
已讀。規格宣稱「宣告裡沒有 `{LINT_SARIF_DIR}` 的專案行為不變」,我同意。

- 判斷點在命令字串。
- 檔案命令的路徑沒有被改。

### Z9:〈實務隱患〉錯誤處理
severity: minor
blocking: 否。這是設計取捨,規格已承認「`env` 自動放行並記帳」,後果由 Z1 承接。
引句:「整專案命令開跑後的失敗都是 `env`(自動放行並記帳),不會變成擋下」

### 計劃牽連的節點
- `Systems/pitfalls-code-loop`:不影響其宣稱的行為。整專案路徑是新增分支,`_codeloop_lint_new_step` 照樣傳 `deadline`,介面不變。
- `Systems/pitfalls-lint-adapter`:不影響。需補寫兩個新佔位與解析搬遷,規格已列。
- `Systems/lint-declaration-health`:不影響。N1、N2 只提醒,不改退出碼。
- `Systems/linter精選目錄`:不影響其宣稱的行為,只是 C# 那列改成現況。

## 總結
最嚴重 severity 是 major,blocking 共 3 條(Z1、Z2、Z3):兩邊建置沒有分配時間預算、被 SIGTERM 或強殺時建置孤兒與暫存殘留、Ctrl-C 時建置群組沒人收。

我開的臨時目錄已用規定的字面指令 `rm -rf /tmp/lumos-seat-work/CSharp檢查閘真的擋/資源併發-sonnet` 刪掉,上層與別席資料夾未動。
