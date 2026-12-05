severity: minor

這輪資源與生命週期的審查只找到兩條 minor,沒有 major 以上。第二條是舊問題,改動前就有;修補只改了建樹被打斷的那一步。

## 三問

**問 1:原問題的修復效果有何行為證據?**
- 建樹被打斷會留下鎖住的登記,這點修補後確實收得掉。
  - 我在臨時 repo 裡把 `.git/worktrees/<名>/locked` 寫成 `initializing`。
  - 單一 `git worktree remove -f` 回「use 'remove -f -f' to override」,登記還在。
  - `git worktree prune` 也清不掉。
  - 改成 `remove -f -f` 才清掉,所以修補的做法正確。
- `python3.14 scripts/test_lumos.py -k t_cs_gate_project_interrupt_cleanup` 結果 14 passed、0 failed,耗時約 12 秒。涵蓋:
  - SIGTERM 與 SIGINT 在建置中途送出。
  - 幾毫秒內連到的兩個訊號算同一個。
  - 隔兩秒的第二個訊號以 130 離開。
  - 建樹被打斷。

**問 2:正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 檔案命令那條路(不帶 locless):
  - 我用修前與修後兩版的 `_lint_run_and_parse`,各餵 19 份 SARIF,涵蓋 v1、v2.1、訊息為字串、字典、None、缺欄位、串列、頂層非物件等形狀。
  - 兩版結果相同,只有兩個案例不同:
    - 修前會丟 TypeError 或 AttributeError(v2.1 訊息 `{"text": None}`、v1 訊息為串列),修後改成正常解析。
    - 修前頂層為串列時丟例外,修後回「跑不出結果」。
  - 修後沒有把檔案命令的行為改壞。
- 消毒 `_lint_show` / `_lint_show_item`:
  - 中文、全形標點「：｜」、「」、emoji、空白、逗號與分號、反斜線,都原樣印出。
  - 只有 U+202E、U+200B、ESC、tab、換行會轉成看得見的 `\uXXXX`。
  - 沒印壞。
- `lumos dotnet-sarif` 在本機 .NET 9 實跑,rc 0,產出 `.sarif`、`.covered` 與注入檔。結束後用 `ps` 看,沒有留下屬於它的程序。
- 十萬條 error 的報告:解析約 0.6 秒、過濾與差集不到 1 秒,最大記憶體約 650MB(含載入主程式)。時間與記憶體可接受,屬於前兩輪已放行的「超大報告整份載入」。

**問 3:新發現的同一案例在修前、修後各是什麼結果?**
兩條 finding 各自附了修前、修後的比對,見下。

## r1 收尾時收到第一個終止訊號,隔離工作樹與暫存資料夾會留下來

severity: minor
blocking: 否
引句:「                if wt.ok:                    _isolated_worktree_git_quiet(where, "remove", "--force", wt.path)                shutil.rmtree(parent, ignore_errors=True)   # 建樹失敗也清」

file: `scripts/lumos:29073`(`_isolated_worktree` 的 finally 收尾段)

失敗場景:
- 整專案命令正常跑完,離開 `with _isolated_worktree` 進入 finally,正在跑 `git worktree remove --force`。
- 這段仍在 `_lint_new_run_projects` 的 `_situation_rule_signals` 之內。
- 此時收到第一個 SIGTERM、SIGHUP 或 Ctrl-C,處理器丟 `KeyboardInterrupt`。
- `subprocess.run` 殺掉 git 後把例外往外丟。`_isolated_worktree_git_quiet` 只接 `OSError`,例外從 finally 中途穿出去。
- 後面的 `shutil.rmtree(parent)` 與 `prune` 都沒跑到。整棵樹連 obj/bin 與工作樹登記都留著,要等下一次閘執行時的一天後清殘骸才收掉。
- 第二個訊號本來就會 `os._exit`,不會再拋 `KeyboardInterrupt`,所以收尾期只有「第一個訊號剛好落在收尾期間」這一種漏法。

重現(臨時 repo,30000 個檔):
```
with lm._situation_rule_signals(hint="h", force_msg="f", force_rc=130, debounce=2.0):
    with lm._isolated_worktree(repo, "", prefix="lumos-lintproj-") as wt:
        threading.Thread(target=fire).start()   # fire: 等 0.05 到 0.3 秒後對自己送 SIGTERM
```
- 修後版(7c46de2eeb):三個延遲(0.05、0.15、0.3 秒)都印出 KeyboardInterrupt,三個資料夾都留下,各約 28000 個檔,登記也還在。
- 修前版(dde928c498):延遲 0.15 秒也留下一個資料夾,行為相同。
- 目前的測試只在建置中途與建樹那一步打斷,沒有測「收尾期間的第一個訊號」。

歸因:有證據的原有漏查。修前版同樣留下資料夾,這次只改了建樹被打斷那一段。

## r2 `dotnet-sarif` 報告資料夾裡有舊報告時,把建置失敗當成成功

severity: minor
blocking: 否
引句:「        n = sum(1 for name in os.listdir(out_abs) if name.endswith(".sarif"))」

file: `scripts/lumos:70592`(`cmd_dotnet_sarif`)

失敗場景:
- 用人工方式把 `lumos dotnet-sarif --out-dir <會重複使用的資料夾>` 跑第二次,資料夾裡留著上次的 `.sarif`。
- 這次 `dotnet build` 完全失敗(例如 `--project nope.csproj`),只剩上次的 `.sarif`。
- 程式只數資料夾裡有幾份 `.sarif`,不看是不是這次產生的,所以回 0。說明文字寫的「跑完一份報告都沒有才回 2」就落空了。
- 實測:對已有一份 `.sarif` 的資料夾跑 `--project nope.csproj`,dotnet 輸出 MSB1009,rc 卻是 0。
- 閘自己每條命令、每一邊都會 `mkdir` 全新的 `sarif-<邊>-<n>`,不受影響。受影響的只有手動使用,或在同一條宣告命令裡串兩次 `dotnet-sarif` 共用 `{LINT_SARIF_DIR}`。

歸因:有證據的原有漏查。這段在 r3 修補差異中沒有被碰到,修前版有同一行。

## 固定席節點(lens 檔的逐條必答)

- `guard-kill`、`lumos-cli-read`、`bound-tests-gate`、`lumos-cli-lifecycle`、`design-loop` 這五個節點的合約:
  - 這份 diff 只動 lint 新增告警閘、`_isolated_worktree` 的收尾輔助,以及新指令與說明,沒有碰這些合約的程式路徑,我判不影響。
  - guard kill 共用 `_isolated_worktree`,所以我確認兩件事:一般離開路徑的行為不變,只是把三個 `subprocess.run` 換成 `_isolated_worktree_git_quiet`,多了「git 叫不起來時吞掉 `OSError`」;例外路徑多了 `-f -f` 與 `prune`,只在建樹被中斷時才跑。
  - 我沒有跑這些節點綁定的測試,所以對這幾個合約的結論僅限程式面閱讀。
- 殘留(residual-ask)那一段:
  - lens 檔寫明「算不出來」。
  - 這份 diff 的產品碼與我讀到的範圍內,沒有看到換編號重問的問答。我沒有核對 `governance/residual-index.json`,這部分未判定。

## pitfalls manifest

四條 `\bopen\s*\(`(`scripts/lumos` 46882、47720、47775、70594 行)判誤報。
- 我只對照了 `cmd_dotnet_sarif` 與整專案新增段。
- 兩處 `open` 都在 `with` 區塊裡:`_lint_project_run_one` 讀報告(`json.load` 在 `with open(...)` 內)、`cmd_dotnet_sarif` 寫注入檔。
- 其餘兩行(46882、47720)我沒有逐行對上,如果它們不在這兩處,請另行確認。

## 未驗範圍

- 沒有用真實 Razor 或多專案方案驗證常駐編譯伺服器的殘留。我只測了單一 console 專案,結束後沒有殘留程序。
- 沒有對「改動前」與「現在」兩邊的錯誤身分對不起來、或碰巧相同的情況做實測。這屬於正確性席的範圍。
- 時間預算那段只讀了程式。基準那邊可以吃到「預算減 29 秒」,現在那邊再被記成必然擋下的 budget。這屬於前兩輪已放行的「剩餘時間小於改動前耗時仍開跑」,我沒有新增具體場景。

臨時目錄已清:我留下的四個 `lumos-lintproj-*` 暫存資料夾與 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/資源-sonnet` 都已刪除。沒有改 `/Users/enzo/harness/lumos-csharp-port` 的任何檔。
