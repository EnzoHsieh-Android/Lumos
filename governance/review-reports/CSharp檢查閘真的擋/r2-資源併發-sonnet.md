severity: major

審的是 `r2-snapshot.md` 現在的內容。程式現況對照 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`。實驗是在我自己的臨時目錄跑的,用明確的程序編號,沒有用 pkill,臨時目錄已刪。

白話:這份設計把「收尾」寫得很完整,但漏了三個時間點。一是取出樹的那一刻,二是收到終止訊號時丟出的例外是哪一種,三是被中斷的取樹動作留下的登記。這三處都會讓閘悄悄放行,或留下清不掉的殘骸。

## Finding 1:取出樹的時間既沒算進預算,也沒設上限

severity: major
blocking: 是。不改的話,實作者會把「預算不足就擋」做成只管建置、不管取出,取出卡住時推送也會無限等。

- spec 段落:範圍 2「時間」與「取出」兩條,以及〈實務隱患〉效能那條。
- 引句:「時間:每一邊開跑前都看剩餘預算,不足 `per_cmd_floor_sec` 就不跑、整條記 `budget`(擋)。」
- 問題:預算檢查在取出樹之前。取出本身沒有逾時,耗時也不從預算扣。
- 具體時序:預算 300 秒、保底 30 秒。第一邊開跑前剩 60 秒,檢查通過。取出花了 55 秒,剩 5 秒才開建置。沿用 `_lint_new_run_one` 的算法 `timeout=max(1, int(budget_end - monotonic()))`,建置只被給 5 秒(最低 1 秒),必然逾時,記成 `env` 而自動放行。這正是 spec 自己說的「不要用必然逾時的值去跑」,結果卻從「擋」變成「放行」。
- 無上限的部分:`git worktree add` 是不帶 timeout 的 `subprocess.run`。取出若卡住,例如 index.lock、網路磁碟、smudge 過濾器,推送會一直等,整組強殺也管不到它,因為還沒進入建置。
- S4 的測試只用「睡很久的假建置工具」造時序,沒有任何一列涵蓋取出慢。
- 佐證:file: `scripts/lumos:29033`(無 timeout 的 `subprocess.run`),以及 file: `scripts/lumos:47300`(`_lint_new_run_one` 往下,`max(1, int(budget_end - _time.monotonic()))`)。
- 建議:取出之後、開程序之前再看一次剩餘預算,不足保底就記 `budget`。取出也要給逾時,逾時記 `env` 並整組收掉。

## Finding 2:取樹被中斷會留下鎖住的登記,`--force` 與 `prune` 都收不掉

severity: major
blocking: 是。S2 與 S5 承諾「沒有殘留的工作樹登記」,這條中斷路徑照 spec 實作會破約,而且之後清不掉。

- spec 段落:範圍 2「收尾」與〈實務隱患〉資源那條。
- 引句:「跑整專案命令期間把 SIGTERM、SIGHUP 換成「丟出例外走同一條 finally」的處理器,離開時還原」
- 實驗(自建 3 萬檔的版本庫):
  - 對 `git worktree add` 送 SIGKILL。
  - 結果:`.git/worktrees/wt/locked` 內容是 `initializing`。
  - 接著跑 `git worktree prune`,登記還在。
  - 再跑單一 `worktree remove --force`,回 `fatal: cannot remove a locked working tree`。
  - 必須 `remove -f -f` 才收得掉。
- 這條路徑為什麼會發生:
  - 新處理器在取樹的 `subprocess.run` 裡丟出例外。
  - Python 的 `subprocess.run` 遇到例外會對子程序 `kill()`,也就是 SIGKILL,等同上面的實驗。
  - `_isolated_worktree` 的 `except BaseException` 只刪暫存資料夾,不處理登記。
  - finally 與 `_isolated_worktree_sweep` 都只用單一 `--force`。
  - 所以這個登記永遠不會被清,每次中斷多一筆鎖住的登記。
  - 取出每次推送做兩次,窗口不小(我的 3 萬檔樣本取出要 4.2 秒)。
- 佐證:
  - file: `scripts/lumos:29031` 與 `scripts/lumos:29040-29055`:單一 `--force`,樹沒建成功時不 prune。
  - file: `scripts/lumos:29057-29078`:sweep 同樣是單一 `--force`。
- 建議:建樹中途被中斷時,補一次 `worktree remove -f -f` 與 `prune`。S5 加一列「在取樹階段送 SIGTERM」。

## Finding 3:處理器丟出的例外沒指定型別,S5 也沒驗離開碼,終止訊號可能變成放行

severity: major
blocking: 是。字面實作可能讓 SIGTERM 變成「這次放行、推送照過」。

- spec 段落:範圍 2「收尾」,以及 S5 與預期值表 S5。
- 引句:「任何例外(含 Ctrl-C)都先整組殺掉還在跑的命令,再讓工作樹收掉。」
- 問題:「丟出例外」沒說丟什麼。推送路徑上的 `_codeloop_lint_new_step` 有 `except Exception`,會呼叫 `_gate_failopen`(原因寫「新增告警閘出例外,這次放行」)後回 `None`。
- 時序:hook 逾時送 SIGTERM,處理器丟了一個普通 `Exception` 子類。finally 收完,例外被這個 `except Exception` 吞掉,記一筆放行,接著跑後面的閘。程序最後 rc 0,推送通過。
- 對照:既有的 `_situation_rule_signals` 丟的是 `KeyboardInterrupt`(`BaseException`),不會被吞。S5 只驗「程序不在、登記不在、暫存不在」,沒驗離開碼非 0,所以上述錯誤實作也會綠。
- 另外,spec 沒說為什麼不直接重用 `_situation_rule_signals`。它已有兩段式:第二個訊號 `os._exit`,並收 `_KILL_RUN_LIVE`。新處理器要自己重做一套。
- 佐證:file: `scripts/lumos:86872-86878`(`_codeloop_lint_new_step` 的 `except Exception`)與 file: `scripts/lumos:80194-80236`(`_situation_rule_signals`)。
- 建議:寫明丟 `KeyboardInterrupt`(或直接重用 `_situation_rule_signals`)。S5 加「離開碼非 0、不寫放行帳」。

## Finding 4:SIGTERM 到 SIGKILL 的寬限只有約 1 到 2 秒,收尾做不完時留下整棵樹

severity: minor
blocking: 否。殘骸一天後由清掃收掉,屬可自癒。

- spec 段落:S5(預期值表同列)。
- 引句:「2 秒內假建置工具的程序不存在;`git worktree list` 一筆;暫存資料夾不在」
- 問題:S5 用小樹驗收,真實專案的收尾時間會超過寬限。
- 實測:4.8 萬檔(3 萬已追蹤加 1.8 萬 `obj` 檔)的樹,`worktree remove --force` 約 1.9 秒、`rm -rf` 約 1.8 秒,合計約 3.7 秒。
- 寬限依據:節點 `Systems/hook逾時預算` 寫 Claude Code 逾時送 SIGTERM、約 1 到 2 秒內收掉。
- 後果:整組強殺這步很快完成,孤兒程序不會留。但整棵樹與建置輸出會留在暫存區,直到下次整專案命令的清掃(超過一天)才收。
- 佐證:file: `scripts/lumos:29057-29078`(清掃門檻為一天)。
- 建議:S5 改用大樹驗收,並在〈實務隱患〉誠實寫出殘留上限。

## Finding 5:命令正常結束時不整組收,只有逾時與例外才收

severity: minor
blocking: 否。
⚠ 我在本機 SDK 9 沒重現,屬假設。

- spec 段落:範圍 2「收尾」末句。
- 引句:「收程序的保證是整組強殺,不靠命令自己關常駐程序。」
- 問題:這句保證只在逾時與例外兩條路成立。正常結束時沒有整組收,而 `communicate` 回來只代表 leader 結束。
- 實驗(SDK 9.0.117):用 spec 的旗標建一個含 `.cshtml` 的 Web 專案,正常結束後沒有 VBCSCompiler、rzc、MSBuild 殘留。
- 風險:專案若釘舊 SDK,或在 csproj 掛 `npm`、`dotnet-watch` 之類的 target,孫程序可能留在剛被刪掉的樹上。
- 佐證:file: `scripts/lumos:46290-46310`(`_lint_run_and_parse` 只在逾時與例外才 `_kill_proc_group`)。
- 建議:finally 不論正常或例外都對群組補一次 killpg(`ProcessLookupError` 忽略即可)。

## Finding 6:報告與紀錄檔沒有大小上限,記憶體峰值發生在樹還沒收之前

severity: minor
blocking: 否。spec 已明講取捨(推送閘不套上限)。

- spec 段落:範圍 2「記 env 的情況」末句,以及〈實務隱患〉資源第二條。
- 引句:「報告不套大小上限(`_LINT_SARIF_MAX_BYTES` 只管回合結束檢查;推送前閘套上限會讓大型專案超限就自動放行)。」
- 兩個沒補的缺口:
  - 現有註解已量到 60 萬條告警約吃 2GB。這時 Python 被系統強殺(OOM),樹與登記都留著,等同 Finding 4 的殘骸。
  - `log_path` 檔的大小沒上限(RLIMIT_FSIZE 只掛在 argv 路徑),「最後一行非空白文字」該怎麼讀也沒寫。整檔讀進記憶體的實作會再多吃一份。
- 佐證:file: `scripts/lumos:46303-46312`(8 倍記憶體的註解與只對工作樹模式套上限)。
- 建議:寫明從檔尾讀固定大小,不整檔讀。

## Finding 7:暫存區可能是記憶體型磁碟,spec 沒講暫存位置的假設

severity: minor
blocking: 否。
⚠ 我沒驗消費端環境。

- spec 段落:〈實務隱患〉資源「一次只有一棵樹」。
- 引句:「資源:一次只有一棵樹;建置輸出在那棵樹裡、隨暫存資料夾一起刪。」
- 問題:取出與建置輸出都放在 `tempfile.mkdtemp` 預設位置。Linux 的 `/tmp` 常是 tmpfs,整棵樹加 `obj/bin` 會吃記憶體。
- 說明:空間不足的後果落在 `env` 自動放行,不會誤擋。
- 佐證:file: `scripts/lumos:29022`(`tempfile.mkdtemp(prefix=prefix)` 用預設暫存位置)。
- 建議:至少在〈實務隱患〉註明「峰值=一棵樹加建置輸出,放在 TMPDIR」。

## 已查證、無 finding 的項目

- 兩個會談同時推同一版本庫:六個程序各做八輪 `worktree add`、`remove`、`prune`,零失敗、零殘留。git 會替每棵樹產生獨立名稱,且新增中的登記有 `locked: initializing` 保護,不會被別人的 `prune` 誤清。
- 建置工具逾時整組殺:用 `shell=True` 加 `start_new_session` 開 `dotnet build`,在 0.5、1.0、1.5、2.0 秒各送 `killpg`,殺完沒有 dotnet 或 MSBuild 殘留。
- 清掃會不會掃到別人正在用的樹:依據是頂層資料夾的 mtime 超過一天才刪(`scripts/lumos:29057-29078`),正常推送不會活過一天。
- 時間預算在兩邊之間怎麼分:spec 已明講「單邊超過一半 → 第二邊逾時 → 自動放行」,屬已知取捨,不另列。
- spec 其餘各節(白話、為什麼、實測、用詞、不做、依據來源、回退、審計修正紀錄)已讀,對本席的資源與併發面無 finding。

## 計劃牽連的節點

- `Systems/pitfalls-lint-adapter`:節點寫 runner 沿用 `Popen(shell=True,start_new_session=True)` 加 killpg 整組,新設計沿用,不影響。節點沒有 INVARIANT 合約。
- `Systems/pitfalls-code-loop`:合約 0 條,新增判定欄位不破壞既有行為,不影響。
- `Systems/lint-declaration-health`:合約 0 條,只新增整專案宣告檔的驗證,不影響。
- `Systems/linter精選目錄`:計劃只改它的文字(文件同步),不改行為,不影響。

## 補充

spec 的「沿用既有的共用隔離工作樹」是 Finding 2、3 的共同來源。guard kill 與修正關卡目前沒踩到,只因為它們沒有「在取樹階段被丟例外」的路徑。這份計劃是第一個會在取樹階段丟例外的呼叫端。

總結:最嚴重是 major,blocking 共 3 條(Finding 1、2、3),另有 4 條 minor。
